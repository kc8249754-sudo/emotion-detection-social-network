from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import FriendRequest
from .services import FriendError, are_friends, friend_ids, send_request

User = get_user_model()


class FriendTests(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("anna", "a@x.com", "pw", first_name="Anna")
        self.b = User.objects.create_user("ben", "b@x.com", "pw", first_name="Ben")
        self.c = User.objects.create_user("cara", "c@x.com", "pw", first_name="Cara")

    def test_search_by_name_excludes_self(self):
        self.client.force_login(self.a)
        r = self.client.get(reverse("friends:search"), {"q": "ben"})
        self.assertEqual([u.username for u, _ in r.context["results"]], ["ben"])
        self.assertEqual(self.client.get(reverse("friends:search"), {"q": "anna"}).context["results"], [])

    def test_send_request_and_no_self_or_duplicate(self):
        self.client.force_login(self.a)
        self.client.post(reverse("friends:send", args=[self.b.pk]))
        self.assertEqual(FriendRequest.objects.filter(sender=self.a, receiver=self.b, status="Pending").count(), 1)
        self.client.post(reverse("friends:send", args=[self.b.pk]))              # duplicate
        self.client.post(reverse("friends:send", args=[self.a.pk]))              # self
        self.assertEqual(FriendRequest.objects.count(), 1)
        with self.assertRaises(FriendError): send_request(self.a, self.a)
        with self.assertRaises(FriendError): send_request(self.b, self.a)        # reverse of a pending request

    def test_db_blocks_self_request_and_duplicates(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            FriendRequest.objects.create(sender=self.a, receiver=self.a)
        FriendRequest.objects.create(sender=self.a, receiver=self.b)
        with self.assertRaises(IntegrityError), transaction.atomic():
            FriendRequest.objects.create(sender=self.a, receiver=self.b)

    def test_accept_makes_mutual_friendship_and_lists(self):
        req = FriendRequest.objects.create(sender=self.a, receiver=self.b)
        self.client.force_login(self.b)
        self.assertContains(self.client.get(reverse("friends:requests")), "Anna")
        self.client.post(reverse("friends:accept", args=[req.pk]))
        self.assertTrue(are_friends(self.a, self.b) and are_friends(self.b, self.a))
        self.assertEqual(friend_ids(self.a), {self.b.id})
        self.assertContains(self.client.get(reverse("friends:list")), "Anna")
        self.client.force_login(self.a)
        self.assertContains(self.client.get(reverse("friends:list")), "Ben")

    def test_reject_then_resend_reuses_row(self):
        req = FriendRequest.objects.create(sender=self.a, receiver=self.b)
        self.client.force_login(self.b)
        self.client.post(reverse("friends:reject", args=[req.pk]))
        req.refresh_from_db(); self.assertEqual(req.status, "Rejected"); self.assertFalse(are_friends(self.a, self.b))
        send_request(self.a, self.b)
        req.refresh_from_db(); self.assertEqual(req.status, "Pending"); self.assertEqual(FriendRequest.objects.count(), 1)

    def test_only_receiver_can_respond(self):
        req = FriendRequest.objects.create(sender=self.a, receiver=self.b)
        self.client.force_login(self.c)
        self.client.post(reverse("friends:accept", args=[req.pk]))
        self.client.force_login(self.a)
        self.client.post(reverse("friends:accept", args=[req.pk]))
        req.refresh_from_db(); self.assertEqual(req.status, "Pending")

    def test_cannot_request_inactive_user_and_get_not_allowed(self):
        self.c.is_active = False; self.c.save(); self.client.force_login(self.a)
        self.assertEqual(self.client.post(reverse("friends:send", args=[self.c.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("friends:send", args=[self.b.pk])).status_code, 405)
