from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    SubjectListView,
    TutorProfileViewSet,
    LessonRequestViewSet,
    RegisterView,
    MeView,
)


router = DefaultRouter()
router.register(r"tutors", TutorProfileViewSet)
router.register(r"lesson-requests", LessonRequestViewSet)


urlpatterns = [
    path("", include(router.urls)),
    path("subjects/", SubjectListView.as_view(), name="subject-list"),
    path("auth/register/", RegisterView.as_view(), name="auth-register"),
    path("me/", MeView.as_view(), name="me"),
]
