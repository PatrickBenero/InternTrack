from datetime import date, timedelta

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from accounts.factories import make_user
from dashboard.services import build_student_dashboard
from notifications.cache_utils import student_cache_key
from notifications.celery_tasks import remind_upcoming_deadlines
from notifications.models import Notification
from projects.models import Project
from tasks.models import Task


class DashboardNotificationAndCeleryTests(TestCase):
    def setUp(self):
        cache.clear()
        self.student = make_user("dashstudent")
        self.admin = make_user("dashadmin", admin=True)

    def test_dashboard_cache_and_invalidation(self):
        stats_1 = build_student_dashboard(self.student)
        self.assertEqual(stats_1["project_count"], 0)
        self.assertIsNotNone(cache.get(student_cache_key(self.student.id)))

        Project.objects.create(owner=self.student, title="Cached Project", description="Desc")
        self.assertIsNone(cache.get(student_cache_key(self.student.id)))
        stats_2 = build_student_dashboard(self.student)
        self.assertEqual(stats_2["project_count"], 1)

    def test_deadline_reminder_task_deduplicates(self):
        project = Project.objects.create(owner=self.student, title="Soon Project", description="Desc")
        Task.objects.create(
            project=project,
            title="Due Tomorrow",
            due_date=date.today() + timedelta(days=1),
            status=Task.Status.IN_PROGRESS,
        )
        first = remind_upcoming_deadlines()
        second = remind_upcoming_deadlines()
        self.assertEqual(first, 1)
        self.assertEqual(second, 0)
        self.assertEqual(Notification.objects.filter(user=self.student).count(), 1)

    def test_admin_pages_forbidden_for_student_and_ok_for_admin(self):
        self.client.force_login(self.student)
        for name in ("manage_home", "manage_users", "manage_projects", "manage_tasks", "manage_stats", "manage_monitoring"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 403)

        self.client.force_login(self.admin)
        for name in ("manage_home", "manage_users", "manage_projects", "manage_tasks", "manage_submissions", "manage_stats", "manage_monitoring"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)

        run_res = self.client.post(reverse("manage_run_reminders"))
        self.assertRedirects(run_res, reverse("manage_monitoring"))
        self.assertEqual(self.client.get(reverse("health")).json(), {"status": "ok"})

    def test_student_dashboard_tabs_render(self):
        self.client.force_login(self.student)
        for view in ("overview", "deadlines", "activity"):
            res = self.client.get(reverse("dashboard"), {"view": view})
            self.assertEqual(res.status_code, 200)
            self.assertContains(res, f'data-tab-panel="{view}"')

    def test_admin_user_active_and_role_management(self):
        self.client.force_login(self.admin)
        toggle = self.client.post(reverse("manage_user_active", args=[self.student.pk]))
        self.assertRedirects(toggle, reverse("manage_users"))
        self.student.refresh_from_db()
        self.assertFalse(self.student.is_active)

        promote = self.client.post(reverse("manage_user_role", args=[self.student.pk]), {"role": "administrator"})
        self.assertRedirects(promote, reverse("manage_users"))
        self.student.refresh_from_db()
        self.assertTrue(self.student.is_staff)
        self.assertTrue(self.student.groups.filter(name="Administrator").exists())

        demote = self.client.post(reverse("manage_user_role", args=[self.student.pk]), {"role": "student"})
        self.assertRedirects(demote, reverse("manage_users"))
        self.student.refresh_from_db()
        self.assertFalse(self.student.is_staff)

    def test_custom_404_page_renders(self):
        res = self.client.get("/this-route-does-not-exist/")
        self.assertEqual(res.status_code, 404)
        self.assertContains(res, "404", status_code=404)
