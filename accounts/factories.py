from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

from accounts.roles import ADMINISTRATOR, STUDENT

User = get_user_model()


def make_user(username="student", password="Secret123", email=None, staff=False, admin=False):
    user = User.objects.create_user(
        username=username,
        email=email or f"{username}@example.com",
        password=password,
        first_name="Test",
        last_name="User",
        is_staff=staff or admin,
    )
    student, _ = Group.objects.get_or_create(name=STUDENT)
    user.groups.add(student)
    if admin:
        group, _ = Group.objects.get_or_create(name=ADMINISTRATOR)
        user.groups.add(group)
    return user
