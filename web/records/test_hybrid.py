from io import BytesIO
import base64
from django.test import TestCase, Client
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from .models import Workspace, User, Student, Offering, Entry, localdate


class HybridTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_superuser("admin")
        self.teacher = User.objects.create_user("faculty")
        self.client.force_login(self.owner)
        self.staff = Client()
        self.staff.force_login(self.teacher)
        self.url = f"/faculty/{self.teacher.pk}/photo/"

    def test_permissions(self):
        for path in (self.url, "/reports/", "/faculty/", "/duplicates/", "/system/", "/export/"):
            self.assertEqual(self.staff.get(path).status_code, 403, path)
        self.assertEqual(self.staff.post(self.url, {"action": "remove"}).status_code, 403)
        self.assertEqual(Client().get(self.url).status_code, 302)
        self.assertEqual(self.client.get(f"/faculty/{self.owner.pk}/photo/").status_code, 404)
        for path in ("/register/", "/"):
            o = Offering.objects.create(course="Unassigned", batch=path, start=localdate(), end=localdate(), fee=100)
            student = Student.objects.create(name="Private person", code=path)
            entry = Entry.objects.create(student=student, offering=o, fee=100, threshold=40)
            page = self.staff.get(path)
            self.assertNotContains(page, "Private person")
            self.assertNotContains(page, "Unassigned")
            self.assertEqual(self.staff.get(f"/record/{entry.pk}/").status_code, 404)
            self.assertNotContains(page, 'href="/reports/"')

    def test_preferences(self):
        self.assertEqual(self.client.post("/preferences/", {"w0": "900"}).status_code, 400)
        self.client.post("/preferences/", {"w2": "270", "compact": "on", "hide4": "on",
                                          "show_title": "on", "collapsed": "on"})
        self.assertNotContains(self.client.get("/"), 'id="reveal"')
        self.assertContains(self.staff.get("/"), 'id="reveal"')
        self.assertEqual(self.owner.workspace.preferences["hidden"], [4])
        self.assertContains(self.client.get("/register/"), "min-width:270px")
        self.assertContains(self.client.get("/"), "staff fold compact")
        self.assertEqual(self.client.post("/preferences/", {"action":"sidebar"}).status_code,204)
        self.assertContains(self.client.get("/"), "staff compact")
        self.assertContains(self.client.get("/register/"), "min-width:270px")

    def test_photos(self):
        self.staff.post("/preferences/", {"compact": "on"})
        buf = BytesIO()
        Image.new("RGB", (1000, 750), "blue").save(buf, "PNG")
        self.assertRedirects(self.client.post(self.url, {"photo": SimpleUploadedFile("p.png",buf.getvalue())}), "/faculty/")
        photo = Workspace.objects.get(user=self.teacher).portrait
        with Image.open(BytesIO(base64.b64decode(photo.split(",")[1]))) as im:
            self.assertEqual(im.size, (256, 256))
            self.assertEqual(im.format, "JPEG")
        self.assertContains(self.staff.get("/"), photo)
        self.assertNotContains(Client().get("/login/"), photo)
        self.staff.post("/preferences/", {"show_title":"on"})
        for data in (b"bad image", b"x"*2100000):
            self.assertContains(self.client.post(self.url, {"photo": SimpleUploadedFile("bad.jpg",data)}), "Choose a valid")
            self.assertEqual(Workspace.objects.get(user=self.teacher).portrait, photo)
        self.client.post(self.url, {"action": "remove"})
        obj = Workspace.objects.get(user=self.teacher)
        self.assertTrue(obj.preferences["show_title"])
        self.assertFalse(obj.portrait)
