from config.celery import app
from apps.analytics.services.scoring_service import ScoringService

@app.task(name="apps.analytics.tasks.process_github_event")
def process_github_event(event_id):
    ScoringService.process_event(event_id)
