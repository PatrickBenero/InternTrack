from accounts.roles import is_administrator


def shell(request):
    unread = 0
    admin = False
    user = getattr(request, "user", None)
    if getattr(user, "is_authenticated", False):
        try:
            unread = user.notifications.filter(is_read=False).count()
            admin = is_administrator(user)
        except Exception:
            unread = 0
            admin = False
    return {"unread_notifications": unread, "is_administrator": admin}
