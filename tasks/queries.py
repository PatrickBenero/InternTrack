from accounts.roles import is_administrator
from tasks.models import Submission, Task


def visible_tasks(user):
    qs = Task.objects.select_related("project", "project__owner")
    if is_administrator(user):
        return qs
    return qs.filter(project__owner=user)


def visible_submissions(user):
    qs = Submission.objects.select_related("task", "task__project", "submitted_by")
    if is_administrator(user):
        return qs
    return qs.filter(submitted_by=user)
