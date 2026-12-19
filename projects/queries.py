from accounts.roles import is_administrator
from projects.models import Project


def visible_projects(user):
    qs = Project.objects.select_related("owner").with_progress()
    if is_administrator(user):
        return qs
    return qs.filter(owner=user)
