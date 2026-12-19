from datetime import date
from unittest.mock import Mock, patch

import requests
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from accounts.factories import make_user
from integrations.services import fetch_holidays
from projects.models import Project
from tasks.models import Task


class ExternalHolidayIntegrationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = make_user("holidayuser")
        self.client.force_login(self.user)

    def test_validation_rejects_bad_country_or_year(self):
        self.assertFalse(fetch_holidays(2026, "IND").ok)
        self.assertFalse(fetch_holidays("not-a-year", "IN").ok)
        self.assertFalse(fetch_holidays(1990, "IN").ok)

    @patch("integrations.services.requests.get")
    def test_fetch_holidays_success_caching_and_clash_detection(self, mock_get):
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            {"date": "2026-08-15", "localName": "Independence Day", "name": "Independence Day"}
        ]
        mock_get.return_value = mock_response

        proj = Project.objects.create(owner=self.user, title="Aug Proj", description="Desc")
        Task.objects.create(project=proj, title="Holiday Task", due_date=date(2026, 8, 15))

        res = self.client.get(reverse("holidays"), {"country": "IN", "year": "2026"})
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Independence Day")
        self.assertContains(res, "Holiday Task")
        self.assertEqual(mock_get.call_count, 1)

        # Second call served from cache
        res2 = self.client.get(reverse("holidays"), {"country": "IN", "year": "2026"})
        self.assertEqual(res2.status_code, 200)
        self.assertEqual(mock_get.call_count, 1)

    @patch("integrations.services.requests.get", side_effect=requests.Timeout)
    def test_fetch_holidays_timeout_handling(self, _mock_get):
        result = fetch_holidays(2027, "US")
        self.assertFalse(result.ok)
        self.assertIn("timed out", result.error)

    @patch("integrations.services.requests.get")
    def test_fetch_holidays_204_handled_gracefully_and_cached(self, mock_get):
        mock_response = Mock()
        mock_response.status_code = 204
        mock_get.return_value = mock_response

        with self.assertLogs("interntrack.external", level="INFO") as cm:
            res = self.client.get(reverse("holidays"), {"country": "IN", "year": "2026"})

        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "No public holiday data is available")
        self.assertNotContains(res, "No task due dates clash")
        self.assertTrue(any("INFO" in line and "204" in line for line in cm.output))
        self.assertFalse(any("ERROR" in line for line in cm.output))
        self.assertEqual(mock_get.call_count, 1)

        # Cached on second call (including API response with notice)
        api_res = self.client.get("/api/integrations/holidays/?country=IN&year=2026")
        self.assertEqual(api_res.status_code, 200)
        self.assertEqual(api_res.data["holidays"], [])
        self.assertIn("No public holiday data is available", api_res.data["notice"])
        self.assertEqual(mock_get.call_count, 1)

    def test_favicon_route_avoids_404(self):
        res = self.client.get("/favicon.ico")
        self.assertEqual(res.status_code, 302)
        self.assertIn("img/favicon.svg", res["Location"])
