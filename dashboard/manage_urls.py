from django.urls import path

from dashboard import manage_views

urlpatterns = [
    path("", manage_views.manage_home, name="manage_home"),
    path("users/", manage_views.manage_users, name="manage_users"),
    path("users/<int:pk>/active/", manage_views.manage_user_active, name="manage_user_active"),
    path("users/<int:pk>/role/", manage_views.manage_user_role, name="manage_user_role"),
    path("projects/", manage_views.manage_projects, name="manage_projects"),
    path("tasks/", manage_views.manage_tasks, name="manage_tasks"),
    path("submissions/", manage_views.manage_submissions, name="manage_submissions"),
    path("stats/", manage_views.manage_stats, name="manage_stats"),
    path("monitoring/", manage_views.manage_monitoring, name="manage_monitoring"),
    path("monitoring/reminders/", manage_views.manage_run_reminders, name="manage_run_reminders"),
]
