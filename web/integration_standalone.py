"""Real on-disk integration test. Creates and destroys fictional temporary data only."""
import os
import sqlite3
import tempfile
import threading
from pathlib import Path
from unittest.mock import patch
from urllib.request import urlopen, Request
from urllib.error import HTTPError

from cryptography.fernet import Fernet, InvalidToken

with tempfile.TemporaryDirectory(prefix="collage-standalone-test-") as temp:
    os.environ.update(OFFICE_KEY="test-only-" + "x"*70,
                      VAULT_KEY=Fernet.generate_key().decode(),
                      COLLAGE_DATA_DIR=temp, DJANGO_SETTINGS_MODULE="office.standalone_settings")
    import django
    django.setup()
    from django.conf import settings
    from django.core.management import call_command
    from django.contrib.auth.models import User
    from django.db import connection
    from django.test import Client
    from django.core.wsgi import get_wsgi_application
    from waitress import create_server
    from records.models import Student, Offering, Entry, DuplicateReview, localdate
    from records.sqlite_vault import backup, verify, restore_to_new
    from records.local_scheduler import tick

    call_command("migrate", interactive=False, verbosity=0)
    connection.cursor().execute("PRAGMA journal_mode=WAL")
    assert Entry.objects.count() == 0
    print("PASS: clean SQLite install, all migrations")
    password = "Fictional-Admin-2026!"
    admin = User.objects.create_superuser("tester", password=password)
    a = Student.objects.create(code="T1", name="Fictional User", phone="9123456789")
    b = Student.objects.create(code="T2", name="Fictional User", phone="9123456789")
    course = Offering.objects.create(course="Fixture", batch="A", start=localdate(), end=localdate(), fee=0)
    second = Offering.objects.create(course="Fixture 2", batch="A", start=localdate(), end=localdate(), fee=0)
    x = Entry.objects.create(student=a, offering=course, fee=0, threshold=40)
    y = Entry.objects.create(student=b, offering=course, fee=0, threshold=40)
    z = Entry.objects.create(student=b, offering=second, fee=0, threshold=40)
    client = Client(HTTP_HOST="127.0.0.1")
    assert client.post("/login/", {"username":"tester","password":password}).status_code == 302
    auth = dict(confirm="yes", reason="Fictional test", current=password)
    def review(op, ids, primary=None):
        res = client.post("/duplicates/review/", {"operation":op,"ids":ids,"primary":primary or ids[0]})
        assert res.status_code == 302 and res.url.startswith("/duplicates/review/"), res
        return res.url, int(res.url.rstrip("/").split("/")[-1])
    url, job = review("archive", [y.pk])
    client.post(url, auth)
    y.refresh_from_db()
    assert y.removed is None
    with patch("records.local_scheduler.backup", side_effect=OSError("simulated storage failure")):
        try:
            tick()
        except OSError:
            pass
    assert DuplicateReview.objects.get(pk=job).state == "failed"
    client.post(url, auth)
    y.refresh_from_db()
    assert y.removed is None
    print("PASS: failed backup blocks removal")
    url, job = review("archive", [y.pk])
    tick()
    state = DuplicateReview.objects.get(pk=job)
    assert state.state == "ready"
    archive = settings.VAULT_DIR / state.archive
    key = os.environ["VAULT_KEY"].encode()
    assert verify(archive, key) == {"students": 2, "registrations":3}
    client.post(url, auth)
    y.refresh_from_db()
    assert y.removed is not None
    print("PASS: real verified encrypted backup before duplicate removal")
    # The isolated restore excludes sessions and review approvals and contains the original live row.
    restore = Path(temp) / "drill.sqlite3"
    assert restore_to_new(archive, key, restore) == {"students":2,"registrations":3}
    with sqlite3.connect(restore) as restored:
        assert restored.execute("SELECT removed FROM records_entry WHERE id=?", (y.pk,)).fetchone()[0] is None
        assert restored.execute("SELECT COUNT(*) FROM django_session").fetchone()[0] == 0
        assert restored.execute("SELECT COUNT(*) FROM records_duplicatereview").fetchone()[0] == 0
    try:
        restore_to_new(archive, key, restore)
        raise AssertionError("Overwrote existing recovery target")
    except FileExistsError:
        pass
    try:
        verify(archive, Fernet.generate_key())
        raise AssertionError("Accepted wrong recovery key")
    except InvalidToken:
        pass
    corrupt = Path(temp) / "corrupt.enc"
    corrupt.write_bytes(archive.read_bytes()[:-30])
    try:
        verify(corrupt, key)
        raise AssertionError("Accepted corrupt archive")
    except InvalidToken:
        pass
    print("PASS: isolated restore, old data intact, wrong key/corruption/overwrite refused")
    # Merge after archive may be blocked by archived same-batch conflicts; use independent profiles.
    c = Student.objects.create(code="T3", name="Another Fiction", phone="9123333333")
    d = Student.objects.create(code="T4", name="Another Fiction", phone="9123333333")
    Entry.objects.create(student=c, offering=course, fee=0, threshold=40)
    moved = Entry.objects.create(student=d, offering=second, fee=0, threshold=40)
    url, job = review("merge", [c.pk,d.pk], c.pk)
    tick()
    assert DuplicateReview.objects.get(pk=job).state == "ready"
    client.post(url,auth); moved.refresh_from_db()
    assert moved.student_id == c.pk
    from records.models import ProfileMerge
    merge = ProfileMerge.objects.latest("pk")
    url, job = review("undo", [merge.primary_id, merge.source_id])
    tick()
    assert DuplicateReview.objects.get(pk=job).state == "ready"
    client.post(url,auth); moved.refresh_from_db()
    assert moved.student_id == d.pk
    print("PASS: real backup before merge and undo")
    assert client.get("/system/").status_code == 200
    assert client.post("/system/", {"op":"backup"}).status_code == 302
    assert client.post("/system/", {"op":"drill","archive":archive.name}).status_code == 302
    assert client.get("/sharing/").status_code == 404
    print("PASS: administrator backup/drill controls and sharing removed")
    server = create_server(get_wsgi_application(), host="127.0.0.1", port=0, threads=2)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    address = f"http://127.0.0.1:{server.effective_port}"
    try:
        assert urlopen(address+"/health/",timeout=5).read() == b"OK"
        assert b"Collage Office Records" in urlopen(address+"/login/",timeout=5).read()
        try:
            urlopen(Request(address+"/health/",headers={"Host":"other.example"}),timeout=5)
            raise AssertionError("Invalid Host accepted")
        except HTTPError as exc:
            assert exc.code == 400
    finally:
        server.accepting = False
        server.task_dispatcher.shutdown(timeout=5)
        server.close()
        connection.close()
    print("PASS: real loopback-only WSGI server, login page, invalid Host rejected")
print("ALL STANDALONE INTEGRATION CHECKS PASSED")
