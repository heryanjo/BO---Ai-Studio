import uuid

from django.conf import settings
from django.db import models


class Preferences(models.Model):
    name = models.CharField(max_length=80, default="AI Motion Studio")
    generation_enabled = models.BooleanField(default=True)
    thumbnail_days = models.PositiveSmallIntegerField(default=1)
    provider_model = models.CharField(max_length=100, blank=True)
    encrypted_key = models.TextField(blank=True)
    connection = models.CharField(max_length=120, default="Not tested")

    @classmethod
    def current(cls):
        return cls.objects.get_or_create(pk=1)[0]


class Prompt(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(max_length=100)
    category = models.CharField(max_length=80, blank=True)
    body = models.TextField()
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated", "-pk"]


class Generation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    request_id = models.UUIDField()
    provider = models.CharField(max_length=30, default="simulation")
    model_name = models.CharField(max_length=100, default="Kling AI")
    prompt = models.TextField()
    duration = models.PositiveSmallIntegerField()
    ratio = models.CharField(max_length=12)
    resolution = models.CharField(max_length=5, default="720p", blank=True)
    created = models.DateTimeField(auto_now_add=True, db_index=True)
    status = models.CharField(max_length=16, default="queued", db_index=True)
    thumbnail = models.BinaryField(null=True)
    thumb_expires = models.DateTimeField()
    error = models.CharField(max_length=180, blank=True)

    class Meta:
        ordering = ["-created"]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "request_id"], name="unique_generation_request"
            )
        ]
