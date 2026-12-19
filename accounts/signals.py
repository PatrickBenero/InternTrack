from django.contrib.auth.models import Group
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model

from accounts.models import StudentProfile
from accounts.roles import ADMINISTRATOR, STUDENT

User = get_user_model()


def ensure_groups(sender, **kwargs):
    Group.objects.get_or_create(name=STUDENT)
    Group.objects.get_or_create(name=ADMINISTRATOR)


@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    if created:
        StudentProfile.objects.get_or_create(user=instance)
