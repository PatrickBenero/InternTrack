from notifications.models import ActivityLog, Notification


def log_activity(user, action, detail=""):
    ActivityLog.objects.create(user=user if getattr(user, "pk", None) else None, action=action, detail=detail)


def notify(user, title, body, code=""):
    """Return (notification, created). A code prevents duplicate reminders."""
    if code:
        return Notification.objects.get_or_create(
            user=user,
            code=code,
            defaults={"title": title, "body": body},
        )
    return Notification.objects.create(user=user, title=title, body=body, code=""), True
