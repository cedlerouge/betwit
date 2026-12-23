from django.core import mail
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.models import User

from .models import Circle, JoinRequest, Membership
from .services import create_circle


class CircleTests(TestCase):
    def setUp(self):
        cache.clear()
        self.owner, self.second, self.third, self.outsider = (
            User.objects.create_user(name, f"{name}@example.com", email_verified=True)
            for name in ("owner", "second", "third", "outsider")
        )
        self.circle = create_circle(self.owner, "Les Amis")
        for user in (self.second, self.third):
            Membership.objects.create(circle=self.circle, user=user)
        self.url = f"/api/circles/{self.circle.pk}/"
        self.invitation = f"/api/invitations/{self.circle.invite_code}/"

    def as_user(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def members(self):
        return [m.user for m in self.circle.memberships.select_related("user")]

    def test_create(self):
        client = self.as_user(self.outsider)
        response = client.post("/api/circles/", {"name": "Bleus"}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["is_owner"])
        self.assertIn("invite_code", response.data)
        self.assertEqual([m["username"] for m in response.data["members"]], ["outsider"])
        self.assertEqual(len(client.get("/api/circles/").data), 1)

    def test_email_must_be_verified(self):
        self.outsider.email_verified = False
        client = self.as_user(self.outsider)
        self.assertEqual(client.post("/api/circles/", {"name": "x"}).status_code, 403)
        self.assertEqual(client.post(self.invitation).status_code, 403)

    def test_join_needs_owner_approval(self):
        client = self.as_user(self.outsider)
        self.assertEqual(client.get(self.invitation).data["state"], "none")
        for _ in range(2):  # Une seconde demande ne crée pas de doublon
            self.assertEqual(client.post(self.invitation).status_code, 202)
        self.assertEqual(client.get(self.invitation).data["state"], "pending")
        (message,) = mail.outbox  # Un seul e-mail, au propriétaire
        self.assertEqual(message.to, ["owner@example.com"])
        self.assertIn("outsider", message.body)
        self.assertIn(f"/circles/{self.circle.pk}/requests", message.body)
        self.assertNotIn(self.outsider, self.members())
        self.assertEqual(client.get(self.url).status_code, 404)

        owner = self.as_user(self.owner)
        (pending,) = owner.get(self.url + "requests/").data
        self.assertEqual(pending["username"], "outsider")
        accept = f"{self.url}requests/{pending['id']}/"
        self.assertEqual(self.as_user(self.second).post(accept).status_code, 403)
        self.assertEqual(client.post(accept).status_code, 404)
        self.assertEqual(owner.post(accept).status_code, 204)
        self.assertIn(self.outsider, self.members())
        self.assertFalse(JoinRequest.objects.exists())
        self.assertEqual(client.post(self.invitation).status_code, 400)

    def test_refuse(self):
        join_request = JoinRequest.objects.create(circle=self.circle, user=self.outsider)
        url = f"{self.url}requests/{join_request.pk}/"
        self.assertEqual(self.as_user(self.owner).delete(url).status_code, 204)
        self.assertNotIn(self.outsider, self.members())
        self.assertFalse(JoinRequest.objects.exists())

    def test_join_requests_are_throttled(self):
        client = self.as_user(self.outsider)
        codes = [client.post(self.invitation).status_code for _ in range(11)]
        self.assertEqual(codes, [202] * 10 + [429])
        self.assertEqual(client.get(self.invitation).status_code, 200)

    def test_request_of_another_circle(self):
        other = create_circle(self.outsider, "Autre")
        join_request = JoinRequest.objects.create(circle=other, user=self.second)
        url = f"{self.url}requests/{join_request.pk}/"
        self.assertEqual(self.as_user(self.owner).post(url).status_code, 404)

    def test_owner_only_actions(self):
        member = self.as_user(self.second)
        self.assertNotIn("invite_code", member.get(self.url).data)
        self.assertEqual(member.patch(self.url, {"name": "x"}, format="json").status_code, 403)
        self.assertEqual(member.post(self.url + "invite-code/").status_code, 403)
        self.assertEqual(member.get(self.url + "requests/").status_code, 403)
        url = f"{self.url}members/{self.third.pk}/"
        self.assertEqual(member.delete(url).status_code, 403)
        self.assertEqual(self.as_user(self.owner).delete(url).status_code, 204)
        self.assertEqual(self.members(), [self.owner, self.second])

    def test_renewed_code_disables_the_old_link(self):
        owner = self.as_user(self.owner)
        self.assertEqual(owner.post(self.url + "invite-code/").status_code, 200)
        self.assertEqual(self.as_user(self.outsider).get(self.invitation).status_code, 404)

    def test_owner_leaving_hands_over_to_the_oldest_member(self):
        url = f"{self.url}members/{self.owner.pk}/"
        self.assertEqual(self.as_user(self.owner).delete(url).status_code, 204)
        self.circle.refresh_from_db()
        self.assertEqual(self.circle.owner, self.second)
        self.assertEqual(self.members(), [self.second, self.third])

    def test_last_member_leaving_deletes_the_circle(self):
        circle = create_circle(self.outsider, "Seul")
        url = f"/api/circles/{circle.pk}/members/{self.outsider.pk}/"
        self.as_user(self.outsider).delete(url)
        self.assertFalse(Circle.objects.filter(pk=circle.pk).exists())

    def test_deleted_account_hands_over(self):
        alone = create_circle(self.owner, "Seul")
        self.owner.delete()
        self.circle.refresh_from_db()
        self.assertEqual(self.circle.owner, self.second)
        self.assertEqual(self.members(), [self.second, self.third])
        self.assertFalse(Circle.objects.filter(pk=alone.pk).exists())

    def test_bulk_deletion_skips_deleted_heirs(self):
        User.objects.filter(pk__in=[self.owner.pk, self.second.pk]).delete()
        self.circle.refresh_from_db()
        self.assertEqual(self.circle.owner, self.third)

    def test_admin_bulk_deletion(self):
        admin = User.objects.create_superuser("admin", "admin@example.com", "x")
        self.client.force_login(admin)
        response = self.client.post(
            reverse("admin:accounts_user_changelist"),
            {"action": "delete_selected", "_selected_action": [self.owner.pk], "post": "yes"},
        )
        self.assertEqual(response.status_code, 302)
        self.circle.refresh_from_db()
        self.assertEqual(self.circle.owner, self.second)
