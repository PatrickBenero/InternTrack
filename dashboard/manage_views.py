from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import ContactMessage
from accounts.roles import ADMINISTRATOR, STUDENT
from dashboard.decorators import admin_required
from dashboard.services import build_admin_dashboard, probe_cache
from dashboard.views import tail_log
from notifications.celery_tasks import remind_upcoming_deadlines
from notifications.jobs import enqueue
from notifications.models import ActivityLog
from notifications.services import log_activity
from projects.models import Project
from tasks.models import Submission, Task

User = get_user_model()


@admin_required
def manage_home(request):
    stats = build_admin_dashboard()
    activity = ActivityLog.objects.select_related("user")[:8]
    return render(request, "manage/home.html", {"stats": stats, "activity": activity})


@admin_required
def manage_users(request):
    query = request.GET.get("q", "").strip()
    qs = User.objects.all().order_by("username")
    if query:
        qs = qs.filter(Q(username__icontains=query) | Q(email__icontains=query) | Q(first_name__icontains=query))
    page = Paginator(qs, 15).get_page(request.GET.get("page"))
    return render(request, "manage/users.html", {"page_obj": page, "users": page.object_list, "query": query})


@admin_required
@require_POST
def manage_user_active(request, pk):
    user = get_object_or_404(User, pk=pk)
    if user.pk == request.user.pk:
        messages.error(request, "You cannot change your own active status here.")
        return redirect("manage_users")
    user.is_active = not user.is_active
    user.save(update_fields=["is_active"])
    log_activity(request.user, "admin.user_active", f"{user.username} active={user.is_active}")
    messages.success(request, f"{user.username} is now {'active' if user.is_active else 'inactive'}.")
    return redirect("manage_users")


@admin_required
@require_POST
def manage_user_role(request, pk):
    user = get_object_or_404(User, pk=pk)
    role = request.POST.get("role")
    admin_group, _ = Group.objects.get_or_create(name=ADMINISTRATOR)
    student_group, _ = Group.objects.get_or_create(name=STUDENT)
    if role == "administrator":
        user.is_staff = True
        user.save(update_fields=["is_staff"])
        user.groups.add(admin_group)
        log_activity(request.user, "admin.role", f"{user.username} administrator")
        messages.success(request, f"{user.username} is now an administrator.")
    elif role == "student":
        if user.is_superuser or user.pk == request.user.pk:
            messages.error(request, "That account must remain an administrator.")
            return redirect("manage_users")
        user.is_staff = False
        user.save(update_fields=["is_staff"])
        user.groups.remove(admin_group)
        user.groups.add(student_group)
        log_activity(request.user, "admin.role", f"{user.username} student")
        messages.success(request, f"{user.username} is now a student.")
    else:
        messages.error(request, "Unknown role.")
    return redirect("manage_users")


@admin_required
def manage_projects(request):
    qs = Project.objects.select_related("owner").with_progress()
    query = request.GET.get("q", "").strip()
    if query:
        qs = qs.filter(Q(title__icontains=query) | Q(owner__username__icontains=query))
    page = Paginator(qs, 15).get_page(request.GET.get("page"))
    return render(request, "manage/projects.html", {"page_obj": page, "projects": page.object_list, "query": query})


@admin_required
def manage_tasks(request):
    qs = Task.objects.select_related("project", "project__owner")
    query = request.GET.get("q", "").strip()
    if query:
        qs = qs.filter(Q(title__icontains=query) | Q(project__title__icontains=query))
    page = Paginator(qs, 15).get_page(request.GET.get("page"))
    return render(request, "manage/tasks.html", {"page_obj": page, "tasks": page.object_list, "query": query})


@admin_required
def manage_submissions(request):
    qs = Submission.objects.select_related("task", "submitted_by")
    page = Paginator(qs, 15).get_page(request.GET.get("page"))
    return render(request, "manage/submissions.html", {"page_obj": page, "submissions": page.object_list})


@admin_required
def manage_stats(request):
    stats = build_admin_dashboard()
    return render(request, "manage/stats.html", {"stats": stats})


@admin_required
def manage_monitoring(request):
    cache_state = probe_cache()
    job_logs = ActivityLog.objects.filter(action__startswith="celery.")[:15]
    contacts = ContactMessage.objects.all()[:10]
    return render(
        request,
        "manage/monitoring.html",
        {
            "cache_state": cache_state,
            "log_lines": tail_log(),
            "job_logs": job_logs,
            "contacts": contacts,
        },
    )


@admin_required
@require_POST
def manage_run_reminders(request):
    result = enqueue(remind_upcoming_deadlines)
    value = getattr(result, "result", result)
    messages.success(request, f"Deadline reminder job finished with result: {value}.")
    return redirect("manage_monitoring")
