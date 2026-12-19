from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.factories import make_user
from accounts.models import ContactMessage

User = get_user_model()


class AccountsAndFormsTests(TestCase):
    def test_public_pages_render(self):
        for name in ("home", "about", "features", "contact", "api_docs", "login", "register"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200, f"Failed for {name}")
            self.assertIn("X-Request-Duration-Ms", response.headers)

    def test_contact_form_validation_and_session_receipt(self):
        bad = self.client.post(
            reverse("contact"),
            {"name": "A", "email": "not-an-email", "subject": "Hi", "message": "short"},
        )
        self.assertEqual(bad.status_code, 200)
        self.assertFormError(bad.context["form"], "name", "Enter your name.")
        self.assertFormError(bad.context["form"], "email", "Enter a valid email address.")
        self.assertFormError(bad.context["form"], "message", "Message must be at least 10 characters.")
        self.assertEqual(ContactMessage.objects.count(), 0)

        good = self.client.post(
            reverse("contact"),
            {
                "name": "Priya Sharma",
                "email": "priya@example.com",
                "subject": "Internship Query",
                "message": "I would like to confirm the submission guidelines.",
            },
            follow=True,
        )
        self.assertRedirects(good, reverse("contact_done"))
        self.assertEqual(ContactMessage.objects.count(), 1)
        self.assertContains(good, "Internship Query")

        # Session payload is popped after viewing once.
        again = self.client.get(reverse("contact_done"))
        self.assertRedirects(again, reverse("contact"))

    def test_registration_password_complexity_and_hashing(self):
        weak = self.client.post(
            reverse("register"),
            {
                "username": "weakuser",
                "first_name": "Weak",
                "last_name": "User",
                "email": "weak@example.com",
                "phone": "bad-phone",
                "password1": "lowercase123",
                "password2": "lowercase123",
            },
        )
        self.assertEqual(weak.status_code, 200)
        self.assertTrue(weak.context["form"].errors["phone"])
        self.assertTrue(weak.context["form"].errors["password2"])

        valid = self.client.post(
            reverse("register"),
            {
                "username": "newstudent",
                "first_name": "Asha",
                "last_name": "Verma",
                "email": "asha@example.com",
                "phone": "+91 9876543210",
                "password1": "StrongPass123",
                "password2": "StrongPass123",
            },
            follow=True,
        )
        self.assertRedirects(valid, reverse("register_done"))
        self.assertContains(valid, "newstudent")
        user = User.objects.get(username="newstudent")
        self.assertNotEqual(user.password, "StrongPass123")
        self.assertTrue(user.check_password("StrongPass123"))
        self.assertEqual(user.profile.phone, "+91 9876543210")
        self.assertTrue(user.groups.filter(name="Student").exists())

        # Session receipt is popped after first view and redirects to dashboard.
        again = self.client.get(reverse("register_done"))
        self.assertRedirects(again, reverse("dashboard"))

    def test_profile_and_settings_require_login(self):
        for name in ("profile", "settings", "dashboard"):
            res = self.client.get(reverse(name))
            self.assertEqual(res.status_code, 302)
            self.assertIn(reverse("login"), res["Location"])

        user = make_user("profileuser")
        self.client.force_login(user)
        res = self.client.post(
            reverse("profile"),
            {
                "first_name": "Updated",
                "last_name": "Student",
                "email": "updated@example.com",
                "phone": "+91 9988776655",
                "college": "State Tech",
                "course": "B.Tech CS",
                "bio": "Building InternTrack.",
            },
        )
        self.assertRedirects(res, reverse("profile"))
        user.refresh_from_db()
        self.assertEqual(user.first_name, "Updated")
        self.assertEqual(user.profile.college, "State Tech")

        sres = self.client.post(reverse("settings"), {"notify_by_email": ""})
        self.assertRedirects(sres, reverse("settings"))
        user.profile.refresh_from_db()
        self.assertFalse(user.profile.notify_by_email)
