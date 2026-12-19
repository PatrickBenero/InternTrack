import uuid

from django.contrib.auth import get_user_model
from django.db.models import Count
from django.utils import timezone

from notifications.cache_utils import (
    ADMIN_CACHE_KEY,
    safe_cache_get,
    safe_cache_set,
    student_cache_key,
)
from notifications.models import ActivityLog
from projects.models import Project
from tasks.models import Submission, Task

User = get_user_model()
CACHE_SECONDS = 60


def probe_cache():
    from django.conf import settings

    backend = settings.CACHES["default"]["BACKEND"]
    token = uuid.uuid4().hex
    try:
        from django.core.cache import cache

        cache.set("health:ping", token, 30)
        ok = cache.get("health:ping") == token
        cache.delete("health:ping")
        error = "" if ok else "Stored value did not match."
    except Exception as exc:
        ok = False
        error = str(exc)
    return {"backend": backend, "ok": ok, "error": error, "redis_url_set": bool(getattr(settings, "REDIS_URL", ""))}


def build_student_dashboard(user):
    key = student_cache_key(user.id)
    cached = safe_cache_get(key)
    if cached is not None:
        return cached
    projects = Project.objects.filter(owner=user)
    tasks = Task.objects.filter(project__owner=user)
    upcoming = list(
        tasks.exclude(status=Task.Status.COMPLETED)
        .exclude(due_date=None)
        .order_by("due_date")
        .values("id", "title", "due_date", "priority", "status")[:5]
    )
    data = {
        "project_count": projects.count(),
        "active_projects": projects.filter(status=Project.Status.ACTIVE).count(),
        "task_count": tasks.count(),
        "open_tasks": tasks.exclude(status=Task.Status.COMPLETED).count(),
        "submission_count": Submission.objects.filter(submitted_by=user).count(),
        "upcoming": upcoming,
        "recent_activity": list(
            ActivityLog.objects.filter(user=user).values("action", "detail", "created_at")[:6]
        ),
        "generated_at": timezone.now().isoformat(),
    }
    safe_cache_set(key, data, CACHE_SECONDS)
    return data


def build_admin_dashboard():
    cached = safe_cache_get(ADMIN_CACHE_KEY)
    if cached is not None:
        return cached
    project_rows = list(Project.objects.values("status").annotate(total=Count("id")).order_by("status"))
    task_rows = list(Task.objects.values("status").annotate(total=Count("id")).order_by("status"))
    data = {
        "students": User.objects.filter(is_staff=False, is_superuser=False).count(),
        "users": User.objects.count(),
        "projects": Project.objects.count(),
        "tasks": Task.objects.count(),
        "submissions": Submission.objects.count(),
        "unread_notifications": 0,
        "projects_by_status": project_rows,
        "tasks_by_status": task_rows,
        "generated_at": timezone.now().isoformat(),
    }
    from notifications.models import Notification

    data["unread_notifications"] = Notification.objects.filter(is_read=False).count()
    safe_cache_set(ADMIN_CACHE_KEY, data, CACHE_SECONDS)
    return data
