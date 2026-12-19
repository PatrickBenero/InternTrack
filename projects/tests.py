from datetime import date, timedelta

from django.test import TestCase
from django.urls import reverse

from accounts.factories import make_user
from projects.models import Project


class ProjectTests(TestCase):
    def setUp(self):
        self.alice = make_user("alice")
        self.bob = make_user("bob")
        self.admin = make_user("adminuser", admin=True)

    def test_project_create_and_conditional_hold_reason_validation(self):
        self.client.force_login(self.alice)
        bad = self.client.post(
            reverse("project_create"),
            {
                "title": "Hold Test",
                "description": "Testing hold validation",
                "status": Project.Status.ON_HOLD,
                "hold_reason": "",
                "start_date": "2026-01-10",
                "due_date": "2026-01-05",
            },
        )
        self.assertEqual(bad.status_code, 200)
        self.assertIn("hold_reason", bad.context["form"].errors)
        self.assertIn("due_date", bad.context["form"].errors)

        today = date.today()
        good = self.client.post(
            reverse("project_create"),
            {
                "title": "Portal Backend",
                "description": "Build the Django REST API",
                "status": Project.Status.ACTIVE,
                "hold_reason": "",
                "start_date": today.isoformat(),
                "due_date": (today + timedelta(days=14)).isoformat(),
            },
        )
        project = Project.objects.get(title="Portal Backend")
        self.assertRedirects(good, reverse("project_detail", args=[project.pk]))

    def test_project_ownership_isolation(self):
        project = Project.objects.create(
            owner=self.alice,
            title="Alice Only",
            description="Private project",
            status=Project.Status.ACTIVE,
        )
        self.client.force_login(self.bob)
        self.assertEqual(self.client.get(reverse("project_detail", args=[project.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("project_edit", args=[project.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("project_delete", args=[project.pk])).status_code, 404)

        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("project_detail", args=[project.pk])).status_code, 200)

    def test_project_list_search_and_delete(self):
        project = Project.objects.create(
            owner=self.alice,
            title="Alpha Tracker",
            description="Track alpha tasks",
            status=Project.Status.PLANNING,
        )
        self.client.force_login(self.alice)
        res = self.client.get(reverse("project_list"), {"q": "Alpha", "status": "planning"})
        self.assertContains(res, "Alpha Tracker")

        deleted = self.client.post(reverse("project_delete", args=[project.pk]))
        self.assertRedirects(deleted, reverse("project_list"))
        self.assertFalse(Project.objects.filter(pk=project.pk).exists())
