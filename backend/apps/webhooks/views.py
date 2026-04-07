import json
from django.http import HttpResponse, HttpResponseForbidden, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from apps.core.services.github_service import GitHubWebhookService
from apps.analytics.tasks import process_github_event

@csrf_exempt
@require_POST
def github_webhook(request):
    signature = request.headers.get("X-Hub-Signature-256")
    if not GitHubWebhookService.verify_signature(request.body, signature):
        return HttpResponseForbidden("Invalid signature")

    event_type = request.headers.get("X-GitHub-Event")
    delivery_id = request.headers.get("X-GitHub-Delivery")
    
    if not event_type or not delivery_id:
        return HttpResponseBadRequest("Missing headers")

    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return HttpResponseBadRequest("Invalid JSON")

    # Ingest event
    event = GitHubWebhookService.ingest_event(delivery_id, event_type, payload)
    
    # Trigger async processing
    process_github_event.delay(event.id)
    
    return HttpResponse("OK", status=202)
