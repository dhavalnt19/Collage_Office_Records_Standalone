"""Authenticated, consistent SQLite backups. No plaintext snapshot files are used for backup."""
import os
from contextlib import closing
import sqlite3
import tempfile
import threading
from datetime import datetime
from pathlib import Path

from cryptography.fernet import Fernet
from django.conf import settings
from django.utils.timezone import localtime

LOCK = threading.RLock()
OMIT = ("django_session", "records_staffbrowser", "records_duplicatereview")
REQUIRED = ("django_migrations", "auth_user", "records_student", "records_entry")

def check_db(db):
    if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise ValueError("SQLite integrity check failed")
    if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise ValueError("SQLite foreign key check failed")
    tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not set(REQUIRED).issubset(tables):
        raise ValueError("Archive does not contain a Collage Office database")
    return {
        "students": db.execute("SELECT count(*) FROM records_student").fetchone()[0],
        "registrations": db.execute("SELECT count(*) FROM records_entry").fetchone()[0],
    }

def snapshot(path):
    # A separate read-only connection observes committed data even during another transaction.
    source = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True, timeout=30)
    dest = sqlite3.connect(":memory:")
    try:
        source.backup(dest, pages=256, sleep=.05)
        for name in OMIT:
            dest.execute("DELETE FROM " + name)
        dest.commit()
        dest.execute("VACUUM")
        counts = check_db(dest)
        return dest.serialize(), counts
    finally:
        source.close()
        dest.close()

def decrypted(archive, key):
    db = sqlite3.connect(":memory:")
    try:
        db.deserialize(Fernet(key).decrypt(Path(archive).read_bytes()))
        check_db(db)
        return db
    except Exception:
        db.close()
        raise

def verify(archive, key):
    db = decrypted(archive, key)
    try:
        return check_db(db)
    finally:
        db.close()

def create_archive(path, directory, key):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    with LOCK:
        data, counts = snapshot(path)
        archive = directory / localtime().strftime("college-%Y%m%d-%H%M%S-%f.enc")
        fd, name = tempfile.mkstemp(prefix=".backup-", dir=directory)
        temp = Path(name)
        try:
            with os.fdopen(fd, "wb") as file:
                file.write(Fernet(key).encrypt(data))
                file.flush()
                os.fsync(file.fileno())
            if verify(temp, key) != counts:
                raise ValueError("Backup record counts differ")
            os.replace(temp, archive)
            return archive
        finally:
            temp.unlink(missing_ok=True)

def backup():
    from .models import Event, Maintenance
    from .views import cutoff, policy
    with LOCK:
        try:
            path = create_archive(settings.DATABASES["default"]["NAME"], settings.VAULT_DIR,
                                  os.environ["VAULT_KEY"].encode())
            Event.objects.create(action="Encrypted backup verified", detail=path.name)
            Maintenance.objects.update_or_create(pk=1, defaults={"last_backup": localtime(), "last_error": None})
        except Exception:
            Maintenance.objects.update_or_create(pk=1, defaults={"last_error": localtime()})
            raise
        # A rotation error must not invalidate an archive which already passed verification.
        for old in Path(settings.VAULT_DIR).glob("college-????????-??????-??????.enc"):
            try:
                stamp = datetime.strptime(old.name[8:16], "%Y%m%d").date()
                if stamp < cutoff(policy().backup_months):
                    old.unlink()
            except (ValueError, OSError):
                continue
        return path.name

def restore_to_new(archive, key, target):
    """Write a verified restore to a NEW path; never overwrite live data."""
    target = Path(target)
    if target.exists():
        raise FileExistsError("Destination already exists")
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    try:
        db = decrypted(archive, key)
        try:
            with closing(sqlite3.connect(target)) as out:
                db.backup(out)
                for name in OMIT:
                    out.execute("DELETE FROM " + name)
                out.commit()
                counts = check_db(out)
            return counts
        finally:
            db.close()
    except Exception:
        target.unlink(missing_ok=True)
        raise
