from django.conf import settings
from django.db import models
from django.db.models import F, Q


class FriendRequest(models.Model):
    PENDING, ACCEPTED, REJECTED = "Pending", "Accepted", "Rejected"
    STATUS_CHOICES = [(PENDING, "Pending"), (ACCEPTED, "Accepted"), (REJECTED, "Rejected")]

    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_requests")
    receiver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="received_requests")
    request_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=PENDING)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["sender", "receiver"], name="unique_request_per_direction"),
            models.CheckConstraint(condition=~Q(sender=F("receiver")), name="no_self_friend_request"),
        ]
        ordering = ["-request_date"]

    def __str__(self):
        return f"{self.sender} -> {self.receiver} ({self.status})"
