import os, tempfile, time
from cryptography.fernet import Fernet
with tempfile.TemporaryDirectory(prefix="collage-capacity-") as temp:
    os.environ.update(OFFICE_KEY="test-"+"x"*70,VAULT_KEY=Fernet.generate_key().decode(),COLLAGE_DATA_DIR=temp,DJANGO_SETTINGS_MODULE="office.standalone_settings")
    import django
    django.setup()
    from django.core.management import call_command
    from django.contrib.auth.models import User
    from django.test import Client
    from django.conf import settings
    from records.models import Student,Offering,Entry,localdate
    from records.sqlite_vault import backup,verify
    call_command("migrate",verbosity=0,interactive=False)
    u=User.objects.create_superuser("fixture-admin",password="Fixture-Test-2026!")
    course=Offering.objects.create(course="Test",batch="A",start=localdate(),end=localdate(),fee=0)
    people=Student.objects.bulk_create([Student(code=f"DEMO{i:05}",name=f"Fictional Student {i}", phone=f"000{i:07}") for i in range(7500)],batch_size=500)
    Entry.objects.bulk_create([Entry(student=s,offering=course,fee=0,threshold=40) for s in people],batch_size=500)
    client=Client(HTTP_HOST="127.0.0.1")
    client.force_login(u)
    t=time.perf_counter()
    r=client.get("/")
    assert r.status_code==200
    print(f"PASS: register loaded with 7,500 fictional registrations in {time.perf_counter()-t:.2f}s (Linux test environment only)")
    t=time.perf_counter()
    archive=backup()
    assert verify(settings.VAULT_DIR/archive,os.environ["VAULT_KEY"].encode())=={"students":7500,"registrations":7500}
    print(f"PASS: backup and restore verification with 7,500 students in {time.perf_counter()-t:.2f}s")
