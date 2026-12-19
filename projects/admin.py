from django.contrib import admin

from projects.models import Project


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "status", "due_date", "updated_at")
    list_filter = ("status",)
    search_fields = ("title", "owner__username")
