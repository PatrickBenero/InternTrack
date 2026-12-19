from functools import wraps

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from accounts.roles import is_administrator


def admin_required(view):
    @login_required
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not is_administrator(request.user):
            return render(request, "errors/403.html", status=403)
        return view(request, *args, **kwargs)

    return wrapped
