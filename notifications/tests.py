from django.test import TestCase
from django.urls import reverse

from accounts.factories import make_user
from notifications.models import ActivityLog, Notification


class NotificationAndActivityTests(TestCase):
    def setUp(self):
        self.alice = make_user("notealice")
        self.bob = make_user("notebob")
        self.admin = make_user("noteadmin", admin=True)
        self.n1 = Notification.objects.create(user=self.alice, title="First", body="First body")
        self.n2 = Notification.objects.create(user=self.alice, title="Second", body="Second body")
        self.nb = Notification.objects.create(user=self.bob, title="Bob note", body="Bob body")
        ActivityLog.objects.create(user=self.alice, action="alice.action", detail="Alice detail")
        ActivityLog.objects.create(user=self.bob, action="bob.action", detail="Bob detail")

    def test_notification_list_and_mark_read_ownership(self):
        self.client.force_login(self.alice)
        res = self.client.get(reverse("notification_list"))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "First")
        self.assertNotContains(res, "Bob note")

        # Cannot mark another user's notification as read
        self.assertEqual(self.client.post(reverse("notification_read", args=[self.nb.pk])).status_code, 404)

        # Mark single notification read
        r1 = self.client.post(reverse("notification_read", args=[self.n1.pk]))
        self.assertRedirects(r1, reverse("notification_list"))
        self.n1.refresh_from_db()
        self.assertTrue(self.n1.is_read)

        # Mark all remaining read
        r2 = self.client.post(reverse("notification_read_all"))
        self.assertRedirects(r2, reverse("notification_list"))
        self.assertFalse(Notification.objects.filter(user=self.alice, is_read=False).exists())

    def test_activity_list_scoping(self):
        self.client.force_login(self.alice)
        res = self.client.get(reverse("activity_list"))
        self.assertContains(res, "alice.action")
        self.assertNotContains(res, "bob.action")

        self.client.force_login(self.admin)
        admin_res = self.client.get(reverse("activity_list"))
        self.assertContains(admin_res, "alice.action")
        self.assertContains(admin_res, "bob.action")
