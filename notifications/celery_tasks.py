import logging
from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

logger = logging.getLogger("interntrack.jobs")


@shared_task(bind=True, max_retries=3)
def confirm_submission(self, submission_id):
    from tasks.models import Submission

    from notifications.models import ActivityLog
    from notifications.services import notify

    try:
        submission = Submission.objects.select_related("submitted_by", "submitted_by__profile", "task").get(
            pk=submission_id
        )
    except Submission.DoesNotExist:
        logger.error("Submission %s no longer exists", submission_id)
        return "missing"
    user = submission.submitted_by
    notify(
        user,
        "Submission received",
        f"We received your submission for {submission.task.title}.",
        code=f"submission:{submission.id}",
    )
    profile = getattr(user, "profile", None)
    if profile and profile.notify_by_email:
        try:
            send_mail(
                subject=f"Submission received: {submission.task.title}",
                message=f"Hello {user.get_full_name() or user.username},\n\nYour submission for {submission.task.title} was received.",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )
        except Exception:
            logger.exception("Email failed for submission %s", submission.id)
    ActivityLog.objects.create(
        user=user,
        action="celery.submission_confirmation",
        detail=f"submission={submission.id}",
    )
    return "sent"


@shared_task(bind=True, max_retries=3)
def notify_project_status(self, project_id, status):
    from projects.models import Project

    from notifications.models import ActivityLog
    from notifications.services import notify

    try:
        project = Project.objects.select_related("owner").get(pk=project_id)
    except Project.DoesNotExist:
        logger.error("Project %s no longer exists", project_id)
        return "missing"
    notify(
        project.owner,
        "Project status changed",
        f"{project.title} is now {status}.",
        code=f"project-status:{project.id}:{status}",
    )
    ActivityLog.objects.create(
        user=project.owner,
        action="celery.project_status",
        detail=f"project={project.id} status={status}",
    )
    return "sent"


@shared_task(bind=True, max_retries=3)
def remind_upcoming_deadlines(self):
    from tasks.models import Task

    from notifications.models import ActivityLog
    from notifications.services import notify

    today = timezone.localdate()
    soon = today + timedelta(days=2)
    due = (
        Task.objects.select_related("project__owner")
        .filter(due_date__gte=today, due_date__lte=soon)
        .exclude(status=Task.Status.COMPLETED)
    )
    sent = 0
    for task in due:
        code = f"deadline:{task.id}:{today.isoformat()}"
        _, created = notify(
            task.project.owner,
            "Deadline reminder",
            f"{task.title} is due on {task.due_date}.",
            code=code,
        )
        if created:
            sent += 1
    ActivityLog.objects.create(
        user=None,
        action="celery.deadline_reminders",
        detail=f"matched={due.count()} sent={sent}",
    )
    return sent
