import logging

from django.conf import settings

logger = logging.getLogger("interntrack.jobs")


def enqueue(task, *args, **kwargs):
    """Run through Celery. If the broker is down, run the task in-process and record that."""
    if getattr(settings, "CELERY_TASK_ALWAYS_EAGER", False):
        return task.apply(args=args, kwargs=kwargs)
    try:
        return task.delay(*args, **kwargs)
    except Exception:
        logger.exception("Celery broker unavailable; running %s inline", getattr(task, "name", task))
        return task.apply(args=args, kwargs=kwargs)
