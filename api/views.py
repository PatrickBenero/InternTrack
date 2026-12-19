from django.contrib.auth import authenticate, login, logout
from django.shortcuts import render
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.roles import is_administrator
from api.serializers import (
    MeSerializer,
    NotificationSerializer,
    ProjectSerializer,
    RegisterSerializer,
    SubmissionSerializer,
    TaskSerializer,
)
from integrations.services import fetch_holidays
from notifications.models import Notification
from notifications.services import log_activity
from projects.models import Project
from tasks.models import Submission, Task


class RegisterAPI(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        log_activity(user, "account.registered", user.username)
        return Response(MeSerializer(user).data, status=status.HTTP_201_CREATED)


class LoginAPI(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        username = request.data.get("username", "")
        password = request.data.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is None or not user.is_active:
            return Response({"detail": "Invalid credentials."}, status=status.HTTP_400_BAD_REQUEST)
        login(request, user)
        log_activity(user, "account.login", user.username)
        return Response(MeSerializer(user).data)


class LogoutAPI(APIView):
    def post(self, request):
        log_activity(request.user, "account.logout", request.user.username)
        logout(request)
        return Response({"detail": "Logged out."})


class MeAPI(APIView):
    def get(self, request):
        return Response(MeSerializer(request.user).data)

    def patch(self, request):
        serializer = MeSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_activity(request.user, "profile.updated", request.user.username)
        return Response(serializer.data)


class ProjectViewSet(viewsets.ModelViewSet):
    serializer_class = ProjectSerializer
    filterset_fields = ["status"]
    search_fields = ["title", "description"]
    ordering_fields = ["created_at", "due_date", "title", "updated_at"]

    def get_queryset(self):
        qs = Project.objects.select_related("owner").with_progress()
        if is_administrator(self.request.user):
            return qs
        return qs.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class TaskViewSet(viewsets.ModelViewSet):
    serializer_class = TaskSerializer
    filterset_fields = ["status", "priority", "project"]
    search_fields = ["title", "description"]
    ordering_fields = ["due_date", "created_at", "priority"]

    def get_queryset(self):
        qs = Task.objects.select_related("project", "project__owner")
        if is_administrator(self.request.user):
            return qs
        return qs.filter(project__owner=self.request.user)


class SubmissionViewSet(viewsets.ModelViewSet):
    serializer_class = SubmissionSerializer
    http_method_names = ["get", "post", "patch", "head", "options"]
    filterset_fields = ["task"]
    search_fields = ["notes", "task__title"]

    def get_queryset(self):
        qs = Submission.objects.select_related("task", "task__project", "submitted_by")
        if is_administrator(self.request.user):
            return qs
        return qs.filter(submitted_by=self.request.user)

    def perform_create(self, serializer):
        serializer.save(submitted_by=self.request.user)


class NotificationViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = NotificationSerializer

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)

    @action(detail=True, methods=["post"])
    def mark_read(self, request, pk=None):
        item = self.get_object()
        item.is_read = True
        item.save(update_fields=["is_read"])
        return Response({"id": item.id, "is_read": True})


class HolidaysAPI(APIView):
    permission_classes = [IsAuthenticated]
    throttle_scope = "external"

    def get(self, request):
        from django.conf import settings
        from django.utils import timezone

        year = request.GET.get("year") or timezone.localdate().year
        country = request.GET.get("country") or settings.HOLIDAY_DEFAULT_COUNTRY
        result = fetch_holidays(year, country)
        if not result.ok:
            code = status.HTTP_400_BAD_REQUEST if "must" in result.error else status.HTTP_502_BAD_GATEWAY
            return Response({"detail": result.error}, status=code)
        payload = {"country": country.upper(), "year": int(year), "holidays": result.holidays}
        if result.notice:
            payload["notice"] = result.notice
        return Response(payload)


def api_documentation(request):
    return render(request, "api/documentation.html")
