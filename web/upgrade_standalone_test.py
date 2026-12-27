"""Simulate the RC6.2.4 schema and exercise the installer's migration hook."""
import os
import tempfile
from pathlib import Path
from unittest.mock import patch
from cryptography.fernet import Fernet

with tempfile.TemporaryDirectory() as folder:
    os.environ.update(COLLAGE_DATA_DIR=folder, OFFICE_KEY="test-"+"z"*64,
                      VAULT_KEY=Fernet.generate_key().decode(),
                      DJANGO_SETTINGS_MODULE="office.standalone_settings")
    import django
    django.setup()
    from django.core.management import call_command
    from django.db import connection
    from records.models import Student, Entry, User, Offering, Workspace, localdate
    from records.views import policy
    from records.sqlite_vault import backup, decrypted
    import launcher
    launcher.DATA = Path(folder)
    call_command("migrate", verbosity=0, interactive=False)
    call_command("migrate", "records", "0010", verbosity=0, interactive=False)
    pupil = Student.objects.create(name="Test pupil", code="P-1")
    course = Offering.objects.create(course="Testing", batch="2026", start=localdate(), end=localdate(), fee=0)
    teacher = User.objects.create_user("test_teacher")
    entry = Entry.objects.create(student=pupil, offering=course, threshold=40, fee=0)
    entry.assigned.add(teacher)
    settings = policy()
    settings.college = "Test college"
    settings.save()
    with patch("records.sqlite_vault.create_archive", side_effect=OSError("storage failed")):
        try:
            launcher.migrate()
        except OSError:
            pass
        else:
            raise AssertionError("Missing backup did not block migration")
    assert "records_workspace" not in connection.introspection.table_names()
    launcher.migrate()
    key = os.environ["VAULT_KEY"].encode()
    old = next((launcher.DATA/"backups").glob("*.enc"))
    db = decrypted(old, key)
    assert db.execute("select name from records_student").fetchone()[0] == "Test pupil"
    assert not db.execute("select name from sqlite_master where name='records_workspace'").fetchone()
    db.close()
    assert Entry.objects.get(pk=entry.pk).assigned.filter(pk=teacher.pk).exists()
    assert policy().college == "Test college"
    Workspace.objects.create(user=teacher, preferences={"compact":True}, portrait="test image")
    backup()
    new = next(f for f in (launcher.DATA/"backups").glob("*.enc") if f != old)
    db = decrypted(new, key)
    assert db.execute("select portrait from records_workspace").fetchone()[0]=="test image"
    db.close()
    connection.close()
    print("PASS: blocked upgrade on backup failure, verified prior archive, retained records, assignments, settings, and backed up new workspace")
