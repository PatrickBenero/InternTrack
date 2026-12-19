STUDENT = "Student"
ADMINISTRATOR = "Administrator"


def is_administrator(user):
    if not getattr(user, "is_authenticated", False):
        return False
    if user.is_superuser or user.is_staff:
        return True
    cached = getattr(user, "_interntrack_admin_group", None)
    if cached is None:
        cached = user.groups.filter(name=ADMINISTRATOR).exists()
        setattr(user, "_interntrack_admin_group", cached)
    return cached
