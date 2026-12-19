from django.conf import settings
from django.db import models
from django.db.models import Count, Q


class ProjectQuerySet(models.QuerySet):
    def with_progress(self):
        return self.annotate(
            task_total=Count("tasks", distinct=True),
            task_done=Count("tasks", filter=Q(tasks__status="completed"), distinct=True),
        ).order_by("-updated_at", "-id")


class Project(models.Model):
    class Status(models.TextChoices):
        PLANNING = "planning", "Planning"
        ACTIVE = "active", "Active"
        ON_HOLD = "on_hold", "On hold"
        COMPLETED = "completed", "Completed"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="projects",
    )
    title = models.CharField(max_length=160)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PLANNING)
    hold_reason = models.CharField(max_length=255, blank=True)
    start_date = models.DateField(null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ProjectQuerySet.as_manager()

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(fields=["owner", "title"], name="unique_project_title_per_owner"),
        ]
        indexes = [
            models.Index(fields=["owner", "status"]),
            models.Index(fields=["due_date"]),
        ]

    def __str__(self):
        return self.title

    @property
    def progress_percent(self):
        total = getattr(self, "task_total", None)
        done = getattr(self, "task_done", None)
        if total is None:
            total = self.tasks.count()
            done = self.tasks.filter(status="completed").count()
        if not total:
            return 0
        return round(100 * done / total)
