from django.contrib import admin

from tasks.models import Submission, Task


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "project", "status", "priority", "due_date")
    list_filter = ("status", "priority")
    search_fields = ("title", "project__title")


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ("task", "submitted_by", "created_at")
    search_fields = ("task__title", "submitted_by__username")
