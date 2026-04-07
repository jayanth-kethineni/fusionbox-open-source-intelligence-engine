from django.db import models
from apps.core.models import Repository, Contributor, Event, Contribution, Score
from django.db.models import Count, Avg, F
from django.utils import timezone

class ScoringService:
    @staticmethod
    def process_event(event_id):
        event = Event.objects.get(id=event_id)
        if event.processed:
            return
        
        # Simple scoring logic
        points = 0
        if event.event_type == "push":
            points = 1
        elif event.event_type == "pull_request":
            action = event.payload.get("action")
            if action == "opened":
                points = 5
            elif action == "closed" and event.payload.get("pull_request", {}).get("merged"):
                points = 10
        elif event.event_type == "issues":
            if event.payload.get("action") == "opened":
                points = 2
        
        if points > 0 and event.sender:
            Contribution.objects.create(
                contributor=event.sender,
                repository=event.repository,
                event=event,
                contribution_type=event.event_type,
                points=points
            )
        
        event.processed = True
        event.save()
        
        # Update scores
        ScoringService.update_contributor_score(event.sender)
        ScoringService.update_repository_score(event.repository)

    @staticmethod
    def update_contributor_score(contributor):
        if not contributor:
            return
        
        total_points = Contribution.objects.filter(contributor=contributor).aggregate(total=models.Sum("points"))["total"] or 0
        
        score, _ = Score.objects.get_or_create(contributor=contributor)
        score.intelligence_score = float(total_points)
        score.metrics["total_contributions"] = Contribution.objects.filter(contributor=contributor).count()
        score.save()

    @staticmethod
    def update_repository_score(repository):
        if not repository:
            return
        
        total_events = Event.objects.filter(repository=repository).count()
        unique_contributors = Contributor.objects.filter(contributions__repository=repository).distinct().count()
        
        # Health score = (events * 0.4) + (contributors * 0.6) - simplified
        health_score = (total_events * 0.4) + (unique_contributors * 0.6)
        
        score, _ = Score.objects.get_or_create(repository=repository)
        score.health_score = float(health_score)
        score.metrics["total_events"] = total_events
        score.metrics["unique_contributors"] = unique_contributors
        score.save()
