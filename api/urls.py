from django.urls import include, path
from rest_framework.routers import DefaultRouter

from api.views import (
    HolidaysAPI,
    LoginAPI,
    LogoutAPI,
    MeAPI,
    NotificationViewSet,
    ProjectViewSet,
    RegisterAPI,
    SubmissionViewSet,
    TaskViewSet,
)

router = DefaultRouter()
router.register("projects", ProjectViewSet, basename="project")
router.register("tasks", TaskViewSet, basename="task")
router.register("submissions", SubmissionViewSet, basename="submission")
router.register("notifications", NotificationViewSet, basename="notification")

urlpatterns = [
    path("auth/register/", RegisterAPI.as_view(), name="api-register"),
    path("auth/login/", LoginAPI.as_view(), name="api-login"),
    path("auth/logout/", LogoutAPI.as_view(), name="api-logout"),
    path("auth/me/", MeAPI.as_view(), name="api-me"),
    path("integrations/holidays/", HolidaysAPI.as_view(), name="api-holidays"),
    path("", include(router.urls)),
]
