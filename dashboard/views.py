from pathlib import Path

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render

from dashboard.services import build_student_dashboard


@login_required
def student_dashboard(request):
    stats = build_student_dashboard(request.user)
    view = request.GET.get("view", "overview")
    if view not in {"overview", "deadlines", "activity"}:
        view = "overview"
    return render(
        request,
        "dashboard/student.html",
        {"stats": stats, "active_view": view},
    )


def health(request):
    return JsonResponse({"status": "ok"})


def tail_log(limit=40):
    path = Path(settings.LOG_DIR) / "interntrack.log"
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    return lines[-limit:]
