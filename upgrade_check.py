"""Offline upgrade check. Use only through Run-Test.cmd on a disposable account."""
import os, sys, json, hashlib, sqlite3, secrets, platform
from pathlib import Path
from contextlib import closing
from datetime import date
import launcher

def check(ok, message):
    if not ok:
        raise RuntimeError(message)

def digest(v):
    return hashlib.sha256(json.dumps(v,default=str,sort_keys=True).encode()).hexdigest()

def snapshot(db):
    check(db.execute("pragma integrity_check").fetchall()==[("ok",)],"Database integrity failed")
    check(not db.execute("pragma foreign_key_check").fetchall(),"Foreign key mismatch")
    tables=[r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name") if r[0].startswith('records_') or r[0]=='auth_user']
    result={}
    for name in tables:
        if name in ('records_staffbrowser','records_duplicatereview') or (name=='records_workspace' and not os.environ.get('FROM63')):
            continue
        check(name.replace('_','').isalnum(),'Unexpected table')
        rows=db.execute('SELECT * FROM "'+name+'" ORDER BY id').fetchall()
        result[name]=[len(rows),digest(rows)]
    return result

def run():
    stage=sys.argv[1]
    print(stage,platform.system(),platform.release(),platform.version(),platform.machine(),sys.version.split()[0],flush=True)
    check(stage in ('seed','upgrade','restart','fresh'),'Unknown stage')
    seed=stage=='seed'
    fresh=stage=='fresh'
    if fresh:
        launcher.DATA=launcher.ROOT/'FreshCheck'
        launcher.CONFIG=launcher.DATA/'installation.json'
    data=launcher.DATA
    marker=data/'fictional-rc63-check.json'
    dbfile=data/'office.sqlite3'
    if seed or fresh:
        check(not data.exists(),'Refusing an existing data directory')
    else:
        check(marker.is_file() and dbfile.exists() and launcher.CONFIG.exists(),'Missing test-only marker or data')
        expected=json.loads(marker.read_text())
        check(expected['identity']==digest([launcher.CONFIG.read_text(),(data/'recovery.key').read_text()]),'Installation credentials changed')
        with closing(sqlite3.connect(dbfile)) as db:
            check(snapshot(db)==expected['tables'],'Pre-launch data mismatch')
    with launcher.exclusive():
        config=launcher.configure()
        launcher.django_start()
        from django.db import connection,connections
        from django.core.management import call_command
        from django.test import Client
        from records.models import User,Student,Offering,Entry,Attempt,Version,Mapping,ImportRun,Event,OfficeControl,Policy
        from records.sqlite_vault import decrypted,create_archive,restore_to_new
        key=config['vault_key'].encode()
        directory=data/'backups'
        old=set(directory.glob('*.enc'))
        if stage=="upgrade":
            from unittest.mock import patch
            with patch("records.sqlite_vault.create_archive", side_effect=OSError("simulated backup failure")):
                try:
                    launcher.migrate()
                except OSError as exc:
                    check(str(exc)=="simulated backup failure","Unexpected migration exception")
                else:
                    raise RuntimeError("Backup failure did not block migration")
            with closing(sqlite3.connect(dbfile)) as db:
                check(snapshot(db)==expected["tables"], "Records changed after blocked migration")
            print("PASS failed backup blocks migration without changing records")
        launcher.migrate()
        call_command('check',verbosity=0)
        has_workspace='records_workspace' in connection.introspection.table_names()
        check(has_workspace == (not seed or bool(os.environ.get('FROM63'))),'Wrong application version or failed migration')
        if fresh:
            check(not User.objects.exists(),'Fresh account already exists')
            os.environ['COLLAGE_SETUP_TOKEN']=secrets.token_urlsafe(24)
            c=Client(HTTP_HOST='127.0.0.1')
            check(c.get('/first-setup/',{'token':os.environ['COLLAGE_SETUP_TOKEN']},follow=True).status_code==200,'Setup page failed')
            print('PASS empty database and setup page')
            connections.close_all()
            return
        if seed:
            day=date(2026,12,1)
            admin=User.objects.create_superuser('pilotadmin',password=secrets.token_urlsafe(24))
            teacher=User.objects.create_user('pilotfaculty',password=secrets.token_urlsafe(24))
            Policy.objects.create(pk=1,college='Pilot College',signer='Pilot Registrar')
            OfficeControl.objects.create(pk=1,portal_name='Fictional Pilot')
            Mapping.objects.create(name='Pilot mapping',columns={'name':'Name'})
            with __import__('django.db',fromlist=['transaction']).transaction.atomic():
                for i in range(5):
                    course=Offering.objects.create(course='Course '+str(i),batch='Dec',start=day,end=day,fee=1500)
                    course.faculty.add(teacher)
                    batch=ImportRun.objects.create(token='batch'+str(i),actor=admin,offering=course,total=100)
                    for j in range(100):
                        code='P%03d'%(100*i+j)
                        student=Student.objects.create(code=code,name='Fictional '+code,extra={'city':'દમણ','class':i})
                        state=['Active','Completed','Left','Applied','Declined'][j%5]
                        entry=Entry.objects.create(student=student,offering=course,source=batch,fee=1500,threshold=40,
                            status=state,method='UPI' if j%5<2 else '',paid_on=day if j%5<2 else None,
                            enrolled=day if j%5<3 else None,exit_date=day if j%5 in (1,2) else None,
                            removed=day if j%10==9 else None,certificate=2,receipt=3)
                        entry.assigned.add(teacher)
                        if j%5<2:
                            Attempt.objects.create(entry=entry,marks=70+j%30)
                        if j%10==0:
                            Version.objects.create(entry=entry,actor=admin,reason='Test',snapshot={'code':code})
                            Event.objects.create(actor=admin,entry=entry,action='Pilot event')
            if os.environ.get("FROM63"):
                from records.models import Workspace
                Workspace.objects.create(user=teacher, portrait="data:image/png;base64,iVBORw0KGgo=",preferences={"compact":True,"hidden":[2,3]})
            with closing(sqlite3.connect(dbfile)) as db:
                tables=snapshot(db)
            marker.write_text(json.dumps({'tables':tables,'identity':digest([launcher.CONFIG.read_text(),(data/'recovery.key').read_text()])}))
            print('PASS created fictional baseline', {k:v[0] for k,v in tables.items() if v[0]})
        else:
            with closing(sqlite3.connect(dbfile)) as db:
                now=snapshot(db)
            check(now==expected['tables'],'Record values changed during migration')
            archives=set(directory.glob('*.enc'))-old
            check(len(archives)==int(stage=='upgrade'),'Unexpected number of migration backups')
            for archive in archives:
                with closing(decrypted(archive,key)) as db:
                    check(snapshot(db)==now,'Pre-upgrade archive mismatch')
                    check(bool(db.execute("select 1 from sqlite_master where name='records_workspace'").fetchall())==bool(os.environ.get("FROM63")),'Backup created after upgrade')
            print('PASS matched',len(now),'original tables including IDs, settings and relationships')
            if stage=='restart':
                archive=create_archive(dbfile,directory,key)
                restored=data/'isolated-drill.sqlite3'
                restore_to_new(archive,key,restored)
                with closing(sqlite3.connect(restored)) as db:
                    check(snapshot(db)==now,'Restored values differ')
                print('PASS independent recovery and restart')
                for username in ('pilotadmin','pilotfaculty'):
                    c=Client(HTTP_HOST='127.0.0.1')
                    c.force_login(User.objects.get(username=username))
                    for route in ('/','/register/','/record/1/','/calendar/'):
                        check(c.get(route).status_code==200,'Route failed '+route)
                    check(c.get('/faculty/').status_code==(200 if username=='pilotadmin' else 403),'Role failure')
                print('PASS administrator and faculty requests')
        connections.close_all()
if __name__=='__main__':
    run()
