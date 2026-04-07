from rest_framework import serializers
from apps.core.models import Repository, Contributor, Event, Score

class RepositorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Repository
        fields = "__all__"

class ContributorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contributor
        fields = "__all__"

class EventSerializer(serializers.ModelSerializer):
    repository_name = serializers.CharField(source="repository.full_name", read_only=True)
    sender_login = serializers.CharField(source="sender.login", read_only=True)
    
    class Meta:
        model = Event
        fields = ["id", "github_delivery_id", "event_type", "repository_name", "sender_login", "processed", "created_at"]

class ScoreSerializer(serializers.ModelSerializer):
    repository_name = serializers.CharField(source="repository.full_name", read_only=True)
    contributor_login = serializers.CharField(source="contributor.login", read_only=True)
    
    class Meta:
        model = Score
        fields = ["id", "repository_name", "contributor_login", "health_score", "intelligence_score", "metrics", "updated_at"]
