from datetime import date, timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from accounts.factories import make_user
from notifications.models import Notification
from projects.models import Project
from tasks.models import Submission, Task


class TaskAndSubmissionTests(TestCase):
    def setUp(self):
        self.user = make_user("intern1")
        self.other = make_user("intern2")
        self.project = Project.objects.create(
            owner=self.user,
            title="Capstone",
            description="Internship capstone",
            status=Project.Status.ACTIVE,
            due_date=date.today() + timedelta(days=10),
        )
        self.client.force_login(self.user)

    def test_high_priority_requires_justification_and_due_date_bound(self):
        bad = self.client.post(
            reverse("task_create"),
            {
                "project": self.project.pk,
                "title": "Urgent API",
                "description": "Ship endpoint",
                "status": Task.Status.TODO,
                "priority": Task.Priority.HIGH,
                "priority_justification": "",
                "due_date": (date.today() + timedelta(days=20)).isoformat(),
            },
        )
        self.assertEqual(bad.status_code, 200)
        self.assertIn("priority_justification", bad.context["form"].errors)
        self.assertIn("due_date", bad.context["form"].errors)

    def test_task_crud_status_and_submission_triggers_notification(self):
        res = self.client.post(
            reverse("task_create"),
            {
                "project": self.project.pk,
                "title": "Build Form Validation",
                "description": "Add JS and Django validation",
                "status": Task.Status.IN_PROGRESS,
                "priority": Task.Priority.HIGH,
                "priority_justification": "Blocks submission deadline",
                "due_date": (date.today() + timedelta(days=2)).isoformat(),
            },
        )
        task = Task.objects.get(title="Build Form Validation")
        self.assertRedirects(res, reverse("task_detail", args=[task.pk]))

        status_res = self.client.post(
            reverse("task_status", args=[task.pk]),
            {"status": Task.Status.IN_PROGRESS},
        )
        self.assertRedirects(status_res, reverse("task_detail", args=[task.pk]))

        upload = SimpleUploadedFile("notes.txt", b"Completed validation tests.", content_type="text/plain")
        sub_res = self.client.post(
            reverse("task_submit", args=[task.pk]),
            {
                "notes": "Implemented full client and server validation with tests.",
                "link": "https://example.com/demo",
                "attachment": upload,
            },
        )
        self.assertRedirects(sub_res, reverse("submission_list"))
        task.refresh_from_db()
        self.assertEqual(task.status, Task.Status.SUBMITTED)
        self.assertEqual(Submission.objects.filter(task=task).count(), 1)
        self.assertTrue(Notification.objects.filter(user=self.user, title="Submission received").exists())

        # Clean up uploaded file
        submission = Submission.objects.get(task=task)
        if submission.attachment:
            submission.attachment.delete(save=False)

    def test_task_delete_cascade_on_project_delete(self):
        Task.objects.create(project=self.project, title="Cascade Task", status=Task.Status.TODO)
        self.assertEqual(Task.objects.count(), 1)
        res = self.client.post(reverse("project_delete", args=[self.project.pk]))
        self.assertRedirects(res, reverse("project_list"))
        self.assertEqual(Task.objects.count(), 0)

    def test_other_user_cannot_view_task(self):
        task = Task.objects.create(project=self.project, title="Private Task")
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("task_detail", args=[task.pk])).status_code, 404)
