import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

User = get_user_model()
REG = {"username": "alice", "name": "Alice A", "email": "alice@example.com", "mobile": "9876543210",
       "password1": "S3cure-Pass-99", "password2": "S3cure-Pass-99"}


class AuthTests(TestCase):
    def test_registration_creates_user_profile_and_hashes_password(self):
        r = self.client.post(reverse("accounts:register"), REG)
        self.assertRedirects(r, reverse("posts:feed"))
        u = User.objects.get(username="alice")
        self.assertEqual((u.first_name, u.profile.mobile), ("Alice A", "9876543210"))
        self.assertNotEqual(u.password, REG["password1"]); self.assertTrue(u.password.startswith(("pbkdf2", "argon2", "scrypt")))

    def test_registration_validation(self):
        User.objects.create_user("alice", "alice@example.com", "x")
        bad = dict(REG, mobile="12ab", password2="different")
        r = self.client.post(reverse("accounts:register"), bad)
        self.assertEqual(r.status_code, 200)
        f = r.context["form"]
        for field in ("username", "email", "mobile", "password2"):
            self.assertIn(field, f.errors)

    def test_login_logout(self):
        User.objects.create_user("bob", "b@example.com", "S3cure-Pass-99")
        r = self.client.post(reverse("accounts:login"), {"username": "bob", "password": "S3cure-Pass-99"})
        self.assertRedirects(r, reverse("posts:feed"))
        self.assertEqual(self.client.post(reverse("accounts:logout")).status_code, 302)
        self.assertEqual(self.client.get(reverse("posts:feed")).status_code, 302)

    def test_wrong_password_rejected(self):
        User.objects.create_user("bob", "b@example.com", "S3cure-Pass-99")
        r = self.client.post(reverse("accounts:login"), {"username": "bob", "password": "nope"})
        self.assertEqual(r.status_code, 200); self.assertFalse(r.wsgi_request.user.is_authenticated)

    def test_deactivated_user_cannot_login(self):
        u = User.objects.create_user("carl", "c@example.com", "S3cure-Pass-99"); u.is_active = False; u.save()
        r = self.client.post(reverse("accounts:login"), {"username": "carl", "password": "S3cure-Pass-99"})
        self.assertEqual(r.status_code, 200); self.assertFalse(r.wsgi_request.user.is_authenticated)

    def test_protected_pages_require_login(self):
        for name in ("posts:feed", "accounts:profile", "accounts:profile_edit", "friends:search", "friends:requests", "friends:list"):
            r = self.client.get(reverse(name)); self.assertEqual(r.status_code, 302, name); self.assertIn("/accounts/login/", r.url)


class ProfileTests(TestCase):
    def setUp(self):
        self.u = User.objects.create_user("dina", "d@example.com", "S3cure-Pass-99", first_name="Dina")
        self.client.force_login(self.u)

    def test_view_and_update_profile(self):
        self.assertContains(self.client.get(reverse("accounts:profile")), "Dina")
        r = self.client.post(reverse("accounts:profile_edit"), {"name": "Dina D", "email": "new@example.com", "mobile": "+919876543210", "bio": "Hi there"})
        self.assertRedirects(r, reverse("accounts:profile"))
        self.u.refresh_from_db()
        self.assertEqual((self.u.first_name, self.u.email, self.u.profile.bio, self.u.profile.mobile), ("Dina D", "new@example.com", "Hi there", "+919876543210"))

    def test_profile_image_upload(self):
        gif = (b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;")
        with override_settings(MEDIA_ROOT=tempfile.mkdtemp()):
            r = self.client.post(reverse("accounts:profile_edit"), {"name": "Dina", "email": "d@example.com", "mobile": "9876543210",
                                 "bio": "", "profile_image": SimpleUploadedFile("a.gif", gif, content_type="image/gif")})
            self.assertEqual(r.status_code, 302); self.u.profile.refresh_from_db(); self.assertTrue(self.u.profile.profile_image)

    def test_duplicate_email_rejected(self):
        User.objects.create_user("other", "taken@example.com", "x")
        r = self.client.post(reverse("accounts:profile_edit"), {"name": "Dina", "email": "taken@example.com", "mobile": "9876543210", "bio": ""})
        self.assertEqual(r.status_code, 200); self.assertIn("email", r.context["form"].errors)

    def test_other_users_profile_posts_hidden_from_strangers(self):
        other = User.objects.create_user("eve", "e@example.com", "x")
        r = self.client.get(reverse("accounts:user_profile", args=["eve"]))
        self.assertContains(r, "visible to friends only")
