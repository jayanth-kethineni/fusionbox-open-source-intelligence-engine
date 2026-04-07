from django.db import models
from django.contrib.auth.models import User as DjangoUser

class Repository(models.Model):
    github_id = models.BigIntegerField(unique=True, db_index=True)
    name = models.CharField(max_length=255)
    full_name = models.CharField(max_length=255, unique=True)
    owner_login = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    url = models.URLField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Repositories"
        indexes = [
            models.Index(fields=["full_name"]),
        ]

    def __str__(self):
        return self.full_name

class Contributor(models.Model):
    github_id = models.BigIntegerField(unique=True, db_index=True)
    login = models.CharField(max_length=255, unique=True)
    avatar_url = models.URLField(null=True, blank=True)
    html_url = models.URLField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.login

class Event(models.Model):
    EVENT_TYPES = [
        ("push", "Push"),
        ("pull_request", "Pull Request"),
        ("issues", "Issues"),
    ]
    
    github_delivery_id = models.CharField(max_length=255, unique=True, db_index=True)
    event_type = models.CharField(max_length=50, choices=EVENT_TYPES)
    repository = models.ForeignKey(Repository, on_delete=models.CASCADE, related_name="events")
    sender = models.ForeignKey(Contributor, on_delete=models.SET_NULL, null=True, related_name="events_sent")
    payload = models.JSONField()
    processed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["event_type", "created_at"]),
        ]

class Contribution(models.Model):
    contributor = models.ForeignKey(Contributor, on_delete=models.CASCADE, related_name="contributions")
    repository = models.ForeignKey(Repository, on_delete=models.CASCADE, related_name="contributions")
    event = models.OneToOneField(Event, on_delete=models.CASCADE, related_name="contribution")
    contribution_type = models.CharField(max_length=50)
    points = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["contributor", "repository"]),
        ]

class Score(models.Model):
    repository = models.ForeignKey(Repository, on_delete=models.CASCADE, related_name="scores", null=True, blank=True)
    contributor = models.ForeignKey(Contributor, on_delete=models.CASCADE, related_name="scores", null=True, blank=True)
    
    health_score = models.FloatField(default=0.0)  # For repos
    intelligence_score = models.FloatField(default=0.0)  # For contributors
    
    metrics = models.JSONField(default=dict)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["repository", "updated_at"]),
            models.Index(fields=["contributor", "updated_at"]),
        ]
