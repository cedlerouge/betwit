import re
from datetime import timedelta
from io import StringIO
from unittest import mock

from django.contrib.auth.models import Permission
from django.core import mail
from django.core.cache import cache
from django.core.management import call_command
from django.db import connection
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from .emails import make_verification_token
from .models import User
from .services import delete_inactive_users, warn_inactive_users

PASSWORD = "essai-transforme-80"


class AccountTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def post(self, path, **data):
        return self.client.post(f"/api/{path}/", data, format="json")

    def register(self, **data):
        return self.post(
            "auth/register",
            **{"username": "Lea", "email": "lea@example.com", "password": PASSWORD, **data},
        )

    def test_register_then_verify(self):
        response = self.register()
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.data)
        self.assertFalse(self.client.get("/api/me/").data["email_verified"])

        token = re.search(r"token=(\S+)", mail.outbox[0].body)[1]
        self.assertEqual(self.post("auth/verify-email", token=token).status_code, 204)
        self.assertTrue(self.client.get("/api/me/").data["email_verified"])

    def test_resend_verification(self):
        self.register()
        self.post("auth/resend-verification")
        self.assertEqual(len(mail.outbox), 2)
        User.objects.update(email_verified=True)
        self.post("auth/resend-verification")
        self.assertEqual(len(mail.outbox), 2)

    def test_register_refusals(self):
        User.objects.create_user("Lea", "lea@example.com", PASSWORD)
        cases = [
            {"username": "lea", "email": "autre@example.com"},
            {"username": "autre", "email": "LEA@example.com"},
            {"username": "a@b", "email": "autre@example.com"},
            {"username": "site-pirate.com", "email": "autre@example.com"},
            {"username": "deux mots", "email": "autre@example.com"},
            {"username": "a" * 31, "email": "autre@example.com"},
            {"username": "autre", "email": "autre@example.com", "password": "12345678"},
            {"username": "autre", "email": "autre@example.com", "timezone": "Mars/Base"},
        ]
        for data in cases:
            with self.subTest(data=data):
                self.assertEqual(self.register(**data).status_code, 400)

    def test_cannot_register_as_verified_or_staff(self):
        self.register(email_verified=True, is_staff=True)
        user = User.objects.get()
        self.assertFalse(user.email_verified or user.is_staff)
        self.client.patch("/api/me/", {"email_verified": True}, format="json")
        user.refresh_from_db()
        self.assertFalse(user.email_verified)

    def test_failed_email_does_not_block_registration(self):
        with mock.patch("accounts.emails.send_mail", side_effect=OSError):
            with self.assertLogs("accounts.emails", "ERROR"):
                self.assertEqual(self.register().status_code, 201)

    def test_bad_or_expired_verification_token(self):
        user = User.objects.create_user("Lea", "lea@example.com", PASSWORD)
        token = make_verification_token(user)
        self.assertEqual(self.post("auth/verify-email", token=token + "x").status_code, 400)
        with self.settings(EMAIL_VERIFICATION_MAX_AGE=-1):
            self.assertEqual(self.post("auth/verify-email", token=token).status_code, 400)

    def test_login_by_username_or_email(self):
        User.objects.create_user("Lea", "lea@example.com", PASSWORD)
        for identifier in ("lea", "LEA@example.com"):
            response = self.post("auth/login", identifier=identifier, password=PASSWORD)
            self.assertEqual(response.status_code, 200)
        self.assertEqual(self.post("auth/logout").status_code, 204)
        self.assertEqual(self.client.get("/api/me/").status_code, 403)
        response = self.post("auth/login", identifier="lea", password="faux")
        self.assertEqual(response.status_code, 400)

    def test_login_is_throttled(self):
        codes = [
            self.post("auth/login", identifier="x", password="x").status_code for _ in range(11)
        ]
        self.assertEqual(codes, [400] * 10 + [429])

    def test_login_requires_csrf(self):
        client = APIClient(enforce_csrf_checks=True)
        User.objects.create_user("Lea", "lea@example.com", PASSWORD)
        data = {"identifier": "lea", "password": PASSWORD}
        response = client.post("/api/auth/login/", data, format="json")
        self.assertEqual(response.status_code, 403)
        client.get("/api/auth/csrf/")
        token = client.cookies["csrftoken"].value
        response = client.post("/api/auth/login/", data, format="json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 200)

    def test_password_reset(self):
        User.objects.create_user("Lea", "lea@example.com", PASSWORD)
        unknown = self.post("auth/password-reset", email="inconnu@example.com")
        self.assertEqual((unknown.status_code, len(mail.outbox)), (204, 0))
        self.post("auth/password-reset", email="lea@example.com")
        uid, token = re.search(r"uid=(\S+)&token=(\S+)", mail.outbox[0].body).groups()

        new = "melee-ouverte-2027"
        data = {"uid": uid, "token": token, "password": new}
        self.assertEqual(self.post("auth/password-reset/confirm", **data).status_code, 204)
        self.assertTrue(User.objects.get().check_password(new))
        self.assertTrue(User.objects.get().email_verified)
        self.assertEqual(self.post("auth/password-reset/confirm", **data).status_code, 400)
        data["uid"] = "%%%"
        self.assertEqual(self.post("auth/password-reset/confirm", **data).status_code, 400)

    def test_delete_account_requires_password(self):
        self.register()
        self.assertEqual(self.post("me/delete", password="faux").status_code, 400)
        self.assertEqual(self.post("me/delete", password=PASSWORD).status_code, 204)
        self.assertFalse(User.objects.exists())


class PurgeExpiredTests(TestCase):
    def test_only_expired_entries_are_deleted(self):
        cache.clear()
        cache.set("current", 1, timeout=3600)
        cache.set("expired", 1, timeout=3600)
        past = connection.ops.adapt_datetimefield_value(timezone.now() - timedelta(hours=2))
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE django_cache SET expires = %s WHERE cache_key LIKE %s", [past, "%expired"]
            )
            call_command("purge_expired", stdout=StringIO())
            cursor.execute("SELECT cache_key FROM django_cache")
            keys = [row[0] for row in cursor.fetchall()]
        self.assertEqual(keys, [":1:current"])


class InactiveAccountTests(TestCase):
    def player(self, name="Lea", days=731, **fields):
        seen = timezone.now() - timedelta(days=days)
        fields = {"last_login": seen, **fields}
        user = User.objects.create_user(name, f"{name}@example.com", PASSWORD)
        User.objects.filter(pk=user.pk).update(date_joined=seen, **fields)
        return user

    def warned(self, days):
        return timezone.now() - timedelta(days=days)

    def test_warned_once_then_deleted_after_the_notice(self):
        user = self.player()
        self.assertEqual(delete_inactive_users(), 0)
        self.assertEqual([warn_inactive_users(), warn_inactive_users()], [1, 0])
        self.assertEqual(mail.outbox[0].to, ["Lea@example.com"])
        self.assertEqual(delete_inactive_users(), 0)
        User.objects.update(inactivity_warned_at=self.warned(31))
        self.assertEqual(delete_inactive_users(), 1)
        self.assertFalse(User.objects.filter(pk=user.pk).exists())

    def test_never_logged_in_counts_from_registration(self):
        self.player(last_login=None)
        self.assertEqual(warn_inactive_users(), 1)

    def test_active_players_and_organisers_are_kept(self):
        self.player("actif", days=700, inactivity_warned_at=self.warned(100))
        self.player("orga", is_staff=True, inactivity_warned_at=self.warned(31))
        self.assertEqual([warn_inactive_users(), delete_inactive_users()], [0, 0])

    def test_player_who_came_back_is_warned_again(self):
        self.player(inactivity_warned_at=self.warned(900))
        self.assertEqual(delete_inactive_users(), 0)
        self.assertEqual(warn_inactive_users(), 1)

    def test_failed_email_does_not_start_the_notice(self):
        self.player()
        with (
            mock.patch("accounts.emails.send_mail", side_effect=OSError),
            self.assertLogs("accounts.emails", "ERROR"),
        ):
            self.assertEqual(warn_inactive_users(), 0)
        self.assertIsNone(User.objects.get().inactivity_warned_at)


class UserAdminTests(TestCase):
    def setUp(self):
        self.assistant = User.objects.create_user("aide", "aide@example.com", is_staff=True)
        self.assistant.user_permissions.set(
            Permission.objects.filter(content_type__app_label="accounts")
        )
        self.boss = User.objects.create_superuser("chef", "chef@example.com", PASSWORD)
        self.player = User.objects.create_user("lea", "lea@example.com", PASSWORD)

    def edit(self, user, **data):
        return self.client.post(
            reverse("admin:accounts_user_change", args=[user.pk]),
            {
                "username": user.username,
                "email": user.email,
                "timezone": "Europe/Paris",
                "date_joined_0": "01/01/2027",
                "date_joined_1": "10:00",
                "is_active": "on",
                **data,
            },
        )

    def test_assistant_moderates_players_without_giving_rights(self):
        self.client.force_login(self.assistant)
        response = self.edit(self.player, username="renomme", is_staff="on", is_superuser="on")
        self.assertEqual(response.status_code, 302)
        self.player.refresh_from_db()
        self.assertEqual(self.player.username, "renomme")
        self.assertFalse(self.player.is_staff or self.player.is_superuser)

    def test_assistant_cannot_touch_organisers(self):
        self.client.force_login(self.assistant)
        for user in (self.assistant, self.boss):
            self.assertEqual(self.edit(user, is_superuser="on").status_code, 403)
            for page in ("auth_user_password_change", "accounts_user_delete"):
                url = reverse(f"admin:{page}", args=[user.pk])
                self.assertEqual(self.client.post(url, {"post": "yes"}).status_code, 403)
        self.assertTrue(User.objects.get(username="chef").check_password(PASSWORD))

    def test_superuser_gives_rights(self):
        self.client.force_login(self.boss)
        self.edit(self.player, is_staff="on")
        self.player.refresh_from_db()
        self.assertTrue(self.player.is_staff)
