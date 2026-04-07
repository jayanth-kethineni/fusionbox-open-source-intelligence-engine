from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RepositoryViewSet, ContributorViewSet, EventViewSet, ScoreViewSet

router = DefaultRouter()
router.register(r"repos", RepositoryViewSet, basename="repo")
router.register(r"contributors", ContributorViewSet, basename="contributor")
router.register(r"events", EventViewSet, basename="event")
router.register(r"scores", ScoreViewSet, basename="score")

urlpatterns = [
    path("", include(router.urls)),
]
