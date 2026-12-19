from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from notifications.cache_utils import invalidate_for_user
from notifications.services import log_activity
from tasks.models import Submission, Task


@receiver(pre_save, sender=Task)
def remember_task_status(sender, instance, **kwargs):
    if not instance.pk:
        instance._previous_status = None
        return
    instance._previous_status = Task.objects.filter(pk=instance.pk).values_list("status", flat=True).first()


@receiver(post_save, sender=Task)
def after_task_save(sender, instance, created, **kwargs):
    invalidate_for_user(instance.project.owner_id)
    if created:
        log_activity(instance.project.owner, "task.created", f"{instance.title} ({instance.project.title})")
        return
    previous = getattr(instance, "_previous_status", None)
    if previous and previous != instance.status:
        log_activity(
            instance.project.owner,
            "task.status",
            f"{instance.title}: {previous} -> {instance.status}",
        )


@receiver(post_delete, sender=Task)
def after_task_delete(sender, instance, **kwargs):
    owner_id = getattr(getattr(instance, "project", None), "owner_id", None)
    if owner_id:
        invalidate_for_user(owner_id)
    log_activity(getattr(instance.project, "owner", None), "task.deleted", instance.title)


@receiver(post_save, sender=Submission)
def after_submission_save(sender, instance, created, **kwargs):
    if not created:
        return
    task = instance.task
    if task.status != Task.Status.COMPLETED:
        task.status = Task.Status.SUBMITTED
        task.save(update_fields=["status", "updated_at"])
    invalidate_for_user(instance.submitted_by_id)
    invalidate_for_user(task.project.owner_id)
    log_activity(instance.submitted_by, "submission.created", task.title)
    from notifications.celery_tasks import confirm_submission
    from notifications.jobs import enqueue

    enqueue(confirm_submission, instance.id)
