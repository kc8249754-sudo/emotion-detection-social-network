import tempfile

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.urls import reverse

from ai_services.models import MLModel
from ai_services.testing import build_stub_artifacts
from posts.models import Comment, Post, PostEmotion

User = get_user_model()
STUB = build_stub_artifacts()


@override_settings(AI_ARTIFACTS_DIR=STUB)
class AdminTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("admin1", "a@x.com", "Adm1n-Pass-77")
        self.u = User.objects.create_user("uma", "u@x.com", "pw", first_name="Uma")
        self.v = User.objects.create_user("vik", "v@x.com", "pw", first_name="Vik")
        self.safe = Post.objects.create(user=self.u, post_content="a nice day", cyberbullying_status="Safe", cyberbullying_score=0.05)
        self.bad = Post.objects.create(user=self.v, post_content="you are stupid loser", cyberbullying_status="Flagged", cyberbullying_score=0.93)
        PostEmotion.objects.create(post=self.bad, emotion_label="anger", emotion_score=0.8)
        Comment.objects.create(post=self.safe, user=self.v, comment_text="ok", sentiment_label="Neutral", sentiment_score=0.6)

    def login_admin(self):
        self.client.force_login(self.admin)

    def test_admin_login_page_only_for_staff(self):
        r = self.client.post(reverse("administration:login"), {"username": "uma", "password": "pw"})
        self.assertEqual(r.status_code, 200); self.assertFalse(r.wsgi_request.user.is_authenticated)
        r = self.client.post(reverse("administration:login"), {"username": "admin1", "password": "Adm1n-Pass-77"})
        self.assertRedirects(r, "/manage/", fetch_redirect_response=False)

    def test_dashboard_totals(self):
        self.login_admin()
        c = self.client.get(reverse("administration:dashboard")).context
        self.assertEqual((c["total_users"], c["total_posts"], c["total_comments"], c["flagged_posts"]), (2, 2, 1, 1))
        self.assertTrue(all(c["artifact_status"].values()))

    def test_regular_user_blocked_from_admin_area(self):
        self.client.force_login(self.u)
        for name in ("dashboard", "posts", "flagged", "users"):
            r = self.client.get(reverse(f"administration:{name}")); self.assertEqual(r.status_code, 302, name); self.assertIn("/manage/login/", r.url)
        r = self.client.post(reverse("administration:post_delete", args=[self.safe.pk])); self.assertEqual(r.status_code, 302)
        self.assertTrue(Post.objects.filter(pk=self.safe.pk).exists())
        self.client.logout(); self.assertEqual(self.client.get(reverse("administration:dashboard")).status_code, 302)

    def test_flagged_monitoring_lists_only_flagged_with_score(self):
        self.login_admin()
        r = self.client.get(reverse("administration:flagged"))
        self.assertEqual([p.pk for p in r.context["page"].object_list], [self.bad.pk])
        self.assertContains(r, "0.930")
        self.assertEqual(Post.objects.count(), 2)   # flagging never deletes automatically

    def test_post_detail_shows_emotions_and_result(self):
        self.login_admin()
        r = self.client.get(reverse("administration:post_detail", args=[self.bad.pk]))
        self.assertContains(r, "Anger"); self.assertContains(r, "Flagged"); self.assertContains(r, "0.930")

    def test_admin_can_delete_any_post_including_flagged(self):
        self.login_admin()
        self.client.post(reverse("administration:post_delete", args=[self.bad.pk]), {"from": "flagged"})
        self.client.post(reverse("administration:post_delete", args=[self.safe.pk]))
        self.assertEqual(Post.objects.count(), 0)
        self.assertEqual(Comment.objects.count(), 0)

    def test_user_search_activate_deactivate_and_login_block(self):
        self.login_admin()
        r = self.client.get(reverse("administration:users"), {"q": "uma"})
        self.assertEqual([u.username for u in r.context["page"].object_list], ["uma"])
        self.assertContains(self.client.get(reverse("administration:user_detail", args=[self.u.pk])), "uma")
        self.client.post(reverse("administration:user_deactivate", args=[self.u.pk]))
        self.u.refresh_from_db(); self.assertFalse(self.u.is_active)
        self.client.logout()
        r = self.client.post(reverse("accounts:login"), {"username": "uma", "password": "pw"})
        self.assertFalse(r.wsgi_request.user.is_authenticated)
        self.login_admin(); self.client.post(reverse("administration:user_activate", args=[self.u.pk]))
        self.u.refresh_from_db(); self.assertTrue(self.u.is_active)

    def test_admin_account_cannot_be_deactivated_via_user_management(self):
        self.login_admin()
        self.assertEqual(self.client.post(reverse("administration:user_deactivate", args=[self.admin.pk])).status_code, 404)

    def test_register_models_command_fills_ml_models_table(self):
        call_command("register_models")
        self.assertEqual(MLModel.objects.count(), 3)
        self.assertEqual(MLModel.objects.get(model_type="Emotion").model_name, "STUB emotion")


class CreateAdminCommandTests(TestCase):
    def test_creates_admin_from_env_without_hardcoded_password(self):
        import os
        env = {"DJANGO_ADMIN_USERNAME": "root1", "DJANGO_ADMIN_EMAIL": "r@x.com", "DJANGO_ADMIN_PASSWORD": "Str0ng-Admin-Pass"}
        old = {k: os.environ.get(k) for k in env}; os.environ.update(env)
        try:
            call_command("create_admin")
        finally:
            for k, v in old.items():
                os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        u = User.objects.get(username="root1"); self.assertTrue(u.is_staff and u.is_superuser); self.assertTrue(u.check_password("Str0ng-Admin-Pass"))

    def test_weak_password_rejected(self):
        import os
        os.environ.update({"DJANGO_ADMIN_USERNAME": "root2", "DJANGO_ADMIN_EMAIL": "r@x.com", "DJANGO_ADMIN_PASSWORD": "123"})
        try:
            with self.assertRaises(CommandError): call_command("create_admin")
        finally:
            for k in ("DJANGO_ADMIN_USERNAME", "DJANGO_ADMIN_EMAIL", "DJANGO_ADMIN_PASSWORD"): os.environ.pop(k, None)
