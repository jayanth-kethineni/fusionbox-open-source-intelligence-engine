import hmac
import hashlib
from django.conf import settings
from apps.core.models import Repository, Contributor, Event

class GitHubWebhookService:
    @staticmethod
    def verify_signature(payload_body, signature_header):
        if not signature_header:
            return False
        
        sha_name, signature = signature_header.split("=")
        if sha_name != "sha256":
            return False
        
        mac = hmac.new(
            settings.GITHUB_WEBHOOK_SECRET.encode(),
            msg=payload_body,
            digestmod=hashlib.sha256
        )
        return hmac.compare_digest(mac.hexdigest(), signature)

    @staticmethod
    def ingest_event(delivery_id, event_type, payload):
        repo_data = payload.get("repository", {})
        sender_data = payload.get("sender", {})
        
        # Get or create repository
        repo, _ = Repository.objects.update_or_create(
            github_id=repo_data.get("id"),
            defaults={
                "name": repo_data.get("name"),
                "full_name": repo_data.get("full_name"),
                "owner_login": repo_data.get("owner", {}).get("login"),
                "description": repo_data.get("description"),
                "url": repo_data.get("html_url"),
            }
        )
        
        # Get or create contributor
        sender, _ = Contributor.objects.update_or_create(
            github_id=sender_data.get("id"),
            defaults={
                "login": sender_data.get("login"),
                "avatar_url": sender_data.get("avatar_url"),
                "html_url": sender_data.get("html_url"),
            }
        )
        
        # Create event
        event = Event.objects.create(
            github_delivery_id=delivery_id,
            event_type=event_type,
            repository=repo,
            sender=sender,
            payload=payload
        )
        
        return event
