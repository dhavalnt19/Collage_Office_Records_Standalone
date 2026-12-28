import json,base64,hashlib,tempfile
from pathlib import Path
from unittest.mock import patch, Mock
from django.test import TestCase, override_settings
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature
from .models import User, Student, Entry, Offering, Event, Version, localdate
from . import updates

class ReleaseTests(TestCase):
    def setUp(self):
        self.admin=User.objects.create_superuser("boss")
        self.client.force_login(self.admin)
        self.course=Offering.objects.create(course="Testing",batch="A",start=localdate(),end=localdate(),fee=100)
        self.rows=[Entry.objects.create(student=Student.objects.create(code=str(i),name=name),offering=self.course,threshold=40,fee=100) for i,name in enumerate(("Jane Hill","Samuel Lake","David Grey"))]
        self.items=[f"{e.pk}:0:0" for e in self.rows]
    def review(self):
        return self.client.post("/accept/",{"selection":self.items})
    def test_accept(self):
        r=self.review()
        self.assertEqual(len(r.context["valid"]),3)
        self.assertEqual(Entry.objects.filter(status="Active").count(),0)
        for _ in range(2):
            self.client.post("/accept/",{"ticket":r.context["ticket"]})
        self.assertEqual(Entry.objects.filter(status="Active",method="",enrolled=localdate(),revision=1).count(),3)
        self.assertEqual(Event.objects.filter(action="Active").count(),3)
        self.assertEqual(Version.objects.filter(reason="Active").count(),3)
    def test_changed(self):
        ticket=self.review().context["ticket"]
        Entry.objects.filter(pk=self.rows[0].pk).update(revision=1)
        Entry.objects.filter(pk=self.rows[1].pk).update(removed=localdate())
        self.client.post("/accept/",{"ticket":ticket})
        self.assertEqual(Entry.objects.get(status="Active").pk,self.rows[2].pk)
    def test_duplicates(self):
        Student.objects.update(name="Same Example",phone="9876543210")
        self.assertFalse(self.review().context["valid"])
    def test_reject(self):
        for data in ({"selection":["bad"]},{"selection":self.items*2},{"selection":[f"{i}:0:0" for i in range(1,27)]},{"ticket":"broken"}):
            self.assertEqual(self.client.post("/accept/",data).status_code,400)
        self.client.force_login(User.objects.create_user("staff"))
        self.assertEqual(self.review().status_code,403)
        self.assertEqual(self.client.post("/system/updates/",{"op":"check"}).status_code,403)
    def test_alumni(self):
        e=self.rows[0]
        e.status="Active";e.enrolled=localdate();e.save()
        e.attempt_set.create(marks=80)
        other=Offering.objects.create(course="Another",batch="B",start=localdate(),end=localdate(),fee=100)
        Entry.objects.create(student=e.student,offering=other,threshold=40,fee=0,status="Active",enrolled=localdate())
        url="/?status=Completed"
        self.assertEqual(self.client.get(url).context["total"],0)
        self.client.post(f"/record/{e.pk}/",{"action":"Completed","revision":0,"exit":str(localdate())})
        self.assertEqual(self.client.get(url).context["total"],1)
        self.client.post(f"/manage/{e.pk}/",{"op":"reopen","rev":1,"student_rev":0,"reason":"Test reopen"})
        self.assertEqual(self.client.get(url).context["total"],0)
        self.assertEqual(Entry.objects.filter(student=e.student,status="Active").count(),2)
    def test_hide_version(self):
        for path in ("/","/system/","/system/updates/","/register/","/settings/"):
            self.assertNotContains(self.client.get(path),"RC6.")
    def test_release_channel(self):
        values=[dict(tag_name=t,draft=False,prerelease=t.endswith("preview")) for t in ["v6.3.0-standalone-preview","v6.3.2-standalone-preview","v6.5.0-server"]]
        self.assertFalse(updates.candidate(values,False))
        self.assertEqual(updates.candidate(values,True),"v6.3.2-standalone-preview")
        values.append(dict(tag_name="v6.3.3-standalone",draft=False,prerelease=False))
        self.assertEqual(updates.candidate(values,False),"v6.3.3-standalone")
    def test_no_connection(self):
        with tempfile.TemporaryDirectory() as d,override_settings(DATA_DIR=Path(d)),patch.object(updates,"fetch",side_effect=OSError):
            self.client.post("/system/updates/",{"op":"check"})
            self.assertContains(self.client.get("/system/updates/"),"continue offline")
            self.assertFalse(updates.PENDING.is_set())
    def test_signature(self):
        key=Ed25519PrivateKey.generate()
        tag="v6.3.2-standalone"
        exe=b"MZ-fictional"
        meta=json.dumps(dict(tag=tag,asset="RecordBook-Setup.exe",repository=updates.REPO,sha256=hashlib.sha256(exe).hexdigest())).encode()
        sig=key.sign(meta)
        with tempfile.TemporaryDirectory() as d,override_settings(DATA_DIR=Path(d)),patch.object(updates,"KEY",Path(d)/"public"):
            updates.KEY.write_bytes(base64.b64encode(key.public_key().public_bytes_raw()))
            with patch.object(updates,"fetch",side_effect=[meta,sig,exe]):
                self.assertEqual(updates.stage(tag)[0].read_bytes(),exe)
            with patch.object(updates,"fetch",side_effect=[meta,sig,exe+b"x"]),self.assertRaises(ValueError):
                updates.stage(tag)
            with patch.object(updates,"fetch",side_effect=[meta,b"x"*64]),self.assertRaises(InvalidSignature):
                updates.stage(tag)
            with self.assertRaises(ValueError):
                updates.stage("v6.2.4-standalone-preview")
    def test_session_restore(self):
        self.assertEqual(self.client.get("/session-state/").status_code,204)
        self.client.logout()
        self.assertEqual(self.client.get("/session-state/").status_code,401)
    def test_window_reuse(self):
        from desktop_host import Window
        with patch("desktop_host.subprocess.Popen") as start:
            start.return_value.poll.return_value=None
            win=Window(Mock(),Mock())
            win.show("http://127.0.0.1:1234/")
            win.show("http://127.0.0.1:1234/")
            start.assert_called_once()
            start.return_value.stdin.write.assert_called_with("SHOW\n")
            win.close()
            start.return_value.stdin.write.assert_called_with("EXIT\n")
