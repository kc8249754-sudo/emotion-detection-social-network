from django.conf import settings
from django.db import models


class Post(models.Model):
    SAFE, FLAGGED = "Safe", "Flagged"
    STATUS_CHOICES = [(SAFE, "Safe"), (FLAGGED, "Flagged")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="posts")
    post_content = models.TextField()
    image = models.ImageField(upload_to="posts/", blank=True, null=True)
    posted_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(auto_now=True)
    cyberbullying_status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=SAFE, db_index=True)
    cyberbullying_score = models.FloatField(null=True, blank=True)

    class Meta:
        ordering = ["-posted_date", "-id"]

    def __str__(self):
        return f"Post {self.pk} by {self.user}"


class PostEmotion(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="emotions")
    emotion_label = models.CharField(max_length=50)
    emotion_score = models.FloatField()

    class Meta:
        ordering = ["-emotion_score"]
        constraints = [models.UniqueConstraint(fields=["post", "emotion_label"], name="unique_emotion_per_post")]


class Comment(models.Model):
    POSITIVE, NEGATIVE, NEUTRAL = "Positive", "Negative", "Neutral"
    SENTIMENT_CHOICES = [(POSITIVE, "Positive"), (NEGATIVE, "Negative"), (NEUTRAL, "Neutral")]

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="comments")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="comments")
    comment_text = models.TextField()
    commented_date = models.DateTimeField(auto_now_add=True)
    sentiment_label = models.CharField(max_length=10, choices=SENTIMENT_CHOICES)
    sentiment_score = models.FloatField()

    class Meta:
        ordering = ["commented_date", "id"]


class PostReaction(models.Model):
    LIKE, DISLIKE = "Like", "Dislike"
    REACTION_CHOICES = [(LIKE, "Like"), (DISLIKE, "Dislike")]

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="reactions")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reactions")
    reaction_type = models.CharField(max_length=10, choices=REACTION_CHOICES)
    reacted_date = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["post", "user"], name="one_reaction_per_user_per_post")]
