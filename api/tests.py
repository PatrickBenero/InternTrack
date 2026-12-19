from unittest.mock import Mock, patch

from django.core.cache import cache
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from accounts.factories import make_user
from notifications.models import Notification
from projects.models import Project
from tasks.models import Task


class RestApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.alice = make_user("apialice")
        self.bob = make_user("apibob")
        self.client = APIClient()

    def test_protected_endpoints_reject_anonymous(self):
        for url in ("/api/projects/", "/api/tasks/", "/api/submissions/", "/api/notifications/", "/api/auth/me/", "/api/integrations/holidays/"):
            res = self.client.get(url)
            self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN, url)

    def test_auth_project_task_submission_and_ownership_crud(self):
        self.client.force_authenticate(user=self.alice)
        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.status_code, status.HTTP_200_OK)
        self.assertEqual(me.data["username"], "apialice")

        # Create project
        proj_res = self.client.post(
            "/api/projects/",
            {"title": "API Project", "description": "Created via DRF", "status": "active"},
            format="json",
        )
        self.assertEqual(proj_res.status_code, status.HTTP_201_CREATED)
        proj_id = proj_res.data["id"]

        # Create task
        task_res = self.client.post(
            "/api/tasks/",
            {"project": proj_id, "title": "API Task", "priority": "medium", "status": "todo"},
            format="json",
        )
        self.assertEqual(task_res.status_code, status.HTTP_201_CREATED)
        task_id = task_res.data["id"]

        # Patch status inline
        patch_res = self.client.patch(f"/api/tasks/{task_id}/", {"status": "in_progress"}, format="json")
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["status"], "in_progress")

        # Filter & search & pagination structure
        list_res = self.client.get("/api/tasks/?status=in_progress&search=API")
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(list_res.data["count"], 1)

        # Create submission
        sub_res = self.client.post(
            "/api/submissions/",
            {"task": task_id, "notes": "Delivered the full REST API task module."},
            format="json",
        )
        self.assertEqual(sub_res.status_code, status.HTTP_201_CREATED)

        # Mark notification read
        note = Notification.objects.get(user=self.alice)
        read_res = self.client.post(f"/api/notifications/{note.id}/mark_read/")
        self.assertEqual(read_res.status_code, status.HTTP_200_OK)
        self.assertTrue(read_res.data["is_read"])

        # Bob cannot access Alice's project or task
        self.client.force_authenticate(user=self.bob)
        self.assertEqual(self.client.get(f"/api/projects/{proj_id}/").status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.get(f"/api/tasks/{task_id}/").status_code, status.HTTP_404_NOT_FOUND)
        # Bob cannot create a task inside Alice's project
        forbidden_task = self.client.post(
            "/api/tasks/",
            {"project": proj_id, "title": "Hijack Task"},
            format="json",
        )
        self.assertEqual(forbidden_task.status_code, status.HTTP_400_BAD_REQUEST)

    @patch("integrations.services.requests.get")
    def test_holidays_api_endpoint(self, mock_get):
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = [{"date": "2026-01-26", "localName": "Republic Day", "name": "Republic Day"}]
        mock_get.return_value = mock_response

        self.client.force_authenticate(user=self.alice)
        bad = self.client.get("/api/integrations/holidays/?country=INVALID&year=2026")
        self.assertEqual(bad.status_code, status.HTTP_400_BAD_REQUEST)

        good = self.client.get("/api/integrations/holidays/?country=IN&year=2026")
        self.assertEqual(good.status_code, status.HTTP_200_OK)
        self.assertEqual(good.data["holidays"][0]["name"], "Republic Day")

    def test_api_register_login_patch_me_logout_and_pagination(self):
        reg = self.client.post(
            "/api/auth/register/",
            {
                "username": "apireguser",
                "email": "apireg@example.com",
                "password": "StrongPassword123",
                "first_name": "Api",
                "last_name": "User",
                "phone": "+91 9876543210",
            },
            format="json",
        )
        self.assertEqual(reg.status_code, status.HTTP_201_CREATED)

        bad_login = self.client.post(
            "/api/auth/login/",
            {"username": "apireguser", "password": "wrong"},
            format="json",
        )
        self.assertEqual(bad_login.status_code, status.HTTP_400_BAD_REQUEST)

        login_res = self.client.post(
            "/api/auth/login/",
            {"username": "apireguser", "password": "StrongPassword123"},
            format="json",
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)

        patch_me = self.client.patch("/api/auth/me/", {"college": "MIT"}, format="json")
        self.assertEqual(patch_me.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_me.data["college"], "MIT")

        # Create 12 projects to verify PAGE_SIZE=10 pagination
        for i in range(12):
            Project.objects.create(owner=self.alice, title=f"Proj {i}", description="Paging test")
        self.client.force_authenticate(user=self.alice)
        page1 = self.client.get("/api/projects/")
        self.assertEqual(page1.status_code, status.HTTP_200_OK)
        self.assertEqual(page1.data["count"], 12)
        self.assertEqual(len(page1.data["results"]), 10)
        self.assertIsNotNone(page1.data["next"])

        # Delete a project via API
        del_id = page1.data["results"][0]["id"]
        del_res = self.client.delete(f"/api/projects/{del_id}/")
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)

        # Logout
        logout_res = self.client.post("/api/auth/logout/")
        self.assertEqual(logout_res.status_code, status.HTTP_200_OK)

    def test_drf_throttling_enforced(self):
        from rest_framework.settings import api_settings
        from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle, UserRateThrottle

        self.assertIn(AnonRateThrottle, api_settings.DEFAULT_THROTTLE_CLASSES)
        self.assertIn(UserRateThrottle, api_settings.DEFAULT_THROTTLE_CLASSES)
        self.assertIn(ScopedRateThrottle, api_settings.DEFAULT_THROTTLE_CLASSES)
        self.assertEqual(api_settings.DEFAULT_THROTTLE_RATES["auth"], "30/hour")
        self.assertEqual(api_settings.DEFAULT_THROTTLE_RATES["external"], "60/hour")

        # Verify actual HTTP 429 response when auth scope limit is exceeded
        with patch.object(ScopedRateThrottle, "THROTTLE_RATES", {**ScopedRateThrottle.THROTTLE_RATES, "auth": "1/min"}):
            first = self.client.post("/api/auth/login/", {"username": "x", "password": "y"}, format="json")
            second = self.client.post("/api/auth/login/", {"username": "x", "password": "y"}, format="json")
            self.assertEqual(first.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertEqual(second.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
