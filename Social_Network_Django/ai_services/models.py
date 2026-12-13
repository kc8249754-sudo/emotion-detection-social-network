from django.db import models


class MLModel(models.Model):
    EMOTION, SENTIMENT, CYBERBULLYING = "Emotion", "Sentiment", "Cyberbullying"
    TYPE_CHOICES = [(EMOTION, "Emotion"), (SENTIMENT, "Sentiment"), (CYBERBULLYING, "Cyberbullying")]
    STATUS_CHOICES = [("Active", "Active"), ("Inactive", "Inactive")]

    model_name = models.CharField(max_length=200)
    model_type = models.CharField(max_length=20, choices=TYPE_CHOICES, unique=True)
    model_file_path = models.CharField(max_length=500)
    evaluation_f1_score = models.FloatField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="Active")

    def __str__(self):
        return f"{self.model_type}: {self.model_name}"
