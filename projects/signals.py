from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from notifications.cache_utils import invalidate_for_user
from notifications.services import log_activity
from projects.models import Project


@receiver(pre_save, sender=Project)
def remember_project_status(sender, instance, **kwargs):
    if not instance.pk:
        instance._previous_status = None
        return
    instance._previous_status = (
        Project.objects.filter(pk=instance.pk).values_list("status", flat=True).first()
    )


@receiver(post_save, sender=Project)
def after_project_save(sender, instance, created, **kwargs):
    invalidate_for_user(instance.owner_id)
    if created:
        log_activity(instance.owner, "project.created", instance.title)
        return
    previous = getattr(instance, "_previous_status", None)
    if previous and previous != instance.status:
        log_activity(
            instance.owner,
            "project.status",
            f"{instance.title}: {previous} -> {instance.status}",
        )
        from notifications.jobs import enqueue
        from notifications.celery_tasks import notify_project_status

        enqueue(notify_project_status, instance.id, instance.status)


@receiver(post_delete, sender=Project)
def after_project_delete(sender, instance, **kwargs):
    invalidate_for_user(instance.owner_id)
    log_activity(instance.owner, "project.deleted", instance.title)
