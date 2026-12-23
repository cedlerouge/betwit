from django.core.cache import cache
from django.test import TestCase, override_settings


class ConfigTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_health(self):
        self.assertEqual(self.client.get("/api/health/").content, b"ok")

    @override_settings(LEGAL={"publisher": "seanops", "contact": "a@example.com"})
    def test_legal_is_public(self):
        self.assertEqual(self.client.get("/api/legal/").json()["publisher"], "seanops")

    def test_admin_login_is_throttled(self):
        data = {"username": "admin", "password": "faux"}
        codes = [self.client.post("/admin/login/", data).status_code for _ in range(11)]
        self.assertEqual(codes, [200] * 10 + [429])
