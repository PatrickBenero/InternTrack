from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from accounts.roles import is_administrator
from projects.forms import project_choices_for
from tasks.forms import SubmissionForm, TaskForm
from tasks.models import Task
from tasks.queries import visible_submissions, visible_tasks


def _filtered_tasks(request):
    qs = visible_tasks(request.user)
    status = request.GET.get("status", "")
    priority = request.GET.get("priority", "")
    query = request.GET.get("q", "").strip()
    project_id = request.GET.get("project", "")
    if status in Task.Status.values:
        qs = qs.filter(status=status)
    if priority in Task.Priority.values:
        qs = qs.filter(priority=priority)
    if project_id.isdigit():
        qs = qs.filter(project_id=int(project_id))
    if query:
        qs = qs.filter(Q(title__icontains=query) | Q(description__icontains=query))
    return qs, {"status": status, "priority": priority, "query": query, "project": project_id}


@login_required
def task_list(request):
    qs, filters = _filtered_tasks(request)
    page = Paginator(qs, 10).get_page(request.GET.get("page"))
    return render(
        request,
        "tasks/list.html",
        {
            "page_obj": page,
            "tasks": page.object_list,
            "statuses": Task.Status.choices,
            "priorities": Task.Priority.choices,
            "projects": project_choices_for(request.user),
            **filters,
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def task_create(request):
    if not project_choices_for(request.user).exists():
        messages.info(request, "Create a project before adding tasks.")
        return redirect("project_create")
    initial = {}
    if request.GET.get("project", "").isdigit():
        initial["project"] = int(request.GET["project"])
    form = TaskForm(request.POST or None, user=request.user, initial=initial)
    if request.method == "POST" and form.is_valid():
        task = form.save()
        messages.success(request, "Task created.")
        return redirect("task_detail", pk=task.pk)
    return render(request, "tasks/form.html", {"form": form, "title": "Create task"})


@login_required
def task_detail(request, pk):
    task = get_object_or_404(visible_tasks(request.user), pk=pk)
    submissions = task.submissions.select_related("submitted_by")
    if not is_administrator(request.user) and task.project.owner_id != request.user.id:
        submissions = submissions.filter(submitted_by=request.user)
    return render(
        request,
        "tasks/detail.html",
        {"task": task, "submissions": submissions, "statuses": Task.Status.choices},
    )


@login_required
@require_http_methods(["GET", "POST"])
def task_edit(request, pk):
    task = get_object_or_404(visible_tasks(request.user), pk=pk)
    form = TaskForm(request.POST or None, user=request.user, instance=task)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Task updated.")
        return redirect("task_detail", pk=task.pk)
    return render(request, "tasks/form.html", {"form": form, "title": "Edit task", "task": task})


@login_required
@require_http_methods(["GET", "POST"])
def task_delete(request, pk):
    task = get_object_or_404(visible_tasks(request.user), pk=pk)
    if request.method == "POST":
        project_id = task.project_id
        task.delete()
        messages.success(request, "Task deleted.")
        return redirect("project_detail", pk=project_id)
    return render(request, "tasks/delete.html", {"task": task})


@login_required
@require_POST
def task_status(request, pk):
    task = get_object_or_404(visible_tasks(request.user), pk=pk)
    status = request.POST.get("status", "")
    if status not in Task.Status.values:
        messages.error(request, "Choose a valid status.")
    else:
        task.status = status
        task.save(update_fields=["status", "updated_at"])
        messages.success(request, "Task status updated.")
    return redirect("task_detail", pk=task.pk)


@login_required
@require_http_methods(["GET", "POST"])
def task_submit(request, pk):
    task = get_object_or_404(visible_tasks(request.user), pk=pk)
    if task.project.owner_id != request.user.id and not is_administrator(request.user):
        messages.error(request, "You can only submit work for your own tasks.")
        return redirect("task_list")
    form = SubmissionForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        submission = form.save(commit=False)
        submission.task = task
        submission.submitted_by = request.user
        submission.save()
        messages.success(request, "Submission received.")
        return redirect("submission_list")
    return render(request, "tasks/submit.html", {"form": form, "task": task})


@login_required
def submission_list(request):
    qs = visible_submissions(request.user)
    query = request.GET.get("q", "").strip()
    if query:
        qs = qs.filter(Q(notes__icontains=query) | Q(task__title__icontains=query))
    page = Paginator(qs, 10).get_page(request.GET.get("page"))
    return render(
        request,
        "submissions/history.html",
        {"page_obj": page, "submissions": page.object_list, "query": query},
    )
