from django.conf import settings
from django.db import models


class Profile(models.Model):
    """Extra user fields. Built-in User supplies username, password hash, email, first_name (= name),
    date_joined (= registered_date) and is_active (= status Active / Inactive)."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    mobile = models.CharField(max_length=15, blank=True)
    profile_image = models.ImageField(upload_to="profiles/", blank=True, null=True)
    bio = models.CharField(max_length=300, blank=True)

    def __str__(self):
        return f"Profile({self.user.username})"

    @property
    def status(self):
        return "Active" if self.user.is_active else "Inactive"

    @property
    def display_name(self):
        return self.user.get_full_name() or self.user.username
