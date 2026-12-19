from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand

from accounts.roles import ADMINISTRATOR, STUDENT


class Command(BaseCommand):
    help = "Create the Student and Administrator groups."

    def handle(self, *args, **options):
        for name in (STUDENT, ADMINISTRATOR):
            _, created = Group.objects.get_or_create(name=name)
            state = "created" if created else "already exists"
            self.stdout.write(f"{name}: {state}")
