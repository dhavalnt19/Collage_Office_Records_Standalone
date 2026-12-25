"""Cooperative in-process replacement for the Docker vault scheduler."""
import logging
import time
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.db import connections
from django.utils.timezone import localtime

from .management.commands.vault import pending_backup, scheduled_backup_due
from .models import DuplicateReview, Event, Maintenance, Version
from .sqlite_vault import backup
from .views import cutoff, policy

def tick(daily=False):
    from django.contrib.auth.models import User
    if not User.objects.exists():
        return
    pending_backup(backup)
    if daily:
        DuplicateReview.objects.filter(at__lt=localtime() - timedelta(days=1)).delete()
        p = policy()
        if scheduled_backup_due(Path(settings.VAULT_DIR), localtime(), p.backup_hour):
            # Save and verify first; do not remove historical versions if backup fails.
            backup()
            Version.objects.filter(at__date__lt=cutoff(p.recovery_months)).delete()
            call_command("clearsessions")

def run(stop):
    next_daily = 0
    while not stop.is_set():
        try:
            now = time.monotonic()
            daily = now >= next_daily
            if daily:
                next_daily = now + 300
            tick(daily)
        except Exception:
            logging.exception("Local backup worker failed")
            try:
                Event.objects.create(action="Local backup failed")
                Maintenance.objects.update_or_create(pk=1, defaults={"last_error": localtime()})
            except Exception:
                logging.exception("Could not record failure")
        finally:
            connections.close_all()
        stop.wait(3)
