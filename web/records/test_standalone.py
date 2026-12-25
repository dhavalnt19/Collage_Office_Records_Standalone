import os
from unittest import skipUnless
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.models import User
from django.test import TestCase, Client, override_settings

@skipUnless(getattr(settings, "STANDALONE", False), "Standalone-only")
class StandaloneTests(TestCase):
    def test_no_sharing(self):
        user = User.objects.create_superuser("admin", password="test-only-long-password")
        self.client.force_login(user)
        for path in ("/sharing/", "/pair/"):
            self.assertEqual(self.client.get(path).status_code, 404)
        self.assertNotContains(self.client.get("/system/"), "Connect a faculty device")
        self.assertNotContains(self.client.get("/guide/"), "Connect a faculty computer")
        self.assertEqual(self.client.get("/health/", REMOTE_ADDR="192.168.1.33").status_code, 400)
        self.assertEqual(self.client.get("/health/", HTTP_HOST="evil.example").status_code, 400)
        self.assertEqual(self.client.get("/health/", HTTP_X_OFFICE_GATEWAY="staff").status_code, 400)
        self.assertEqual(self.client.get("/health/")["Referrer-Policy"], "same-origin")

    @patch.dict(os.environ, COLLAGE_SETUP_TOKEN="test-setup-secret")
    def test_first_setup(self):
        c = Client(enforce_csrf_checks=True)
        self.assertEqual(c.get("/first-setup/").status_code, 404)
        self.assertEqual(c.get("/first-setup/?token=wrong").status_code, 404)
        self.assertEqual(c.get("/first-setup/?token=test-setup-secret").status_code, 302)
        self.assertContains(c.get("/first-setup/"), "Create administrator")
        form = {"username": "officeadmin", "password": "Example-Only-2026!", "repeat_password": "Example-Only-2026!"}
        self.assertEqual(c.post("/first-setup/", form).status_code, 403)
        form["csrfmiddlewaretoken"] = c.cookies[settings.CSRF_COOKIE_NAME].value
        self.assertEqual(c.post("/first-setup/", form).url, "/login/")
        self.assertTrue(User.objects.get(username="officeadmin").is_superuser)
        self.assertEqual(c.get("/first-setup/?token=test-setup-secret").status_code, 404)
