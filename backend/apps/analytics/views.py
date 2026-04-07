from rest_framework import viewsets, mixins
from rest_framework.decorators import action
from rest_framework.response import Response
from apps.core.models import Repository, Contributor, Event, Score
from .serializers import RepositorySerializer, ContributorSerializer, EventSerializer, ScoreSerializer

class RepositoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Repository.objects.all()
    serializer_class = RepositorySerializer

    @action(detail=True, methods=["get"])
    def health(self, request, pk=None):
        repo = self.get_object()
        score = Score.objects.filter(repository=repo).first()
        if not score:
            return Response({"error": "Score not calculated yet"}, status=404)
        serializer = ScoreSerializer(score)
        return Response(serializer.data)

class ContributorViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Contributor.objects.all()
    serializer_class = ContributorSerializer

    @action(detail=True, methods=["get"])
    def score(self, request, pk=None):
        contributor = self.get_object()
        score = Score.objects.filter(contributor=contributor).first()
        if not score:
            return Response({"error": "Score not calculated yet"}, status=404)
        serializer = ScoreSerializer(score)
        return Response(serializer.data)

class EventViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Event.objects.all().order_by("-created_at")
    serializer_class = EventSerializer

class ScoreViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Score.objects.all()
    serializer_class = ScoreSerializer
