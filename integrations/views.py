from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone

from integrations.services import fetch_holidays
from tasks.queries import visible_tasks


@login_required
def holidays(request):
    year = request.GET.get("year") or timezone.localdate().year
    country = (request.GET.get("country") or settings.HOLIDAY_DEFAULT_COUNTRY).upper()
    result = fetch_holidays(year, country)
    holiday_dates = {item["date"] for item in result.holidays}
    clashes = []
    if result.ok:
        for task in visible_tasks(request.user).exclude(due_date=None):
            if task.due_date.isoformat() in holiday_dates:
                clashes.append(task)
    return render(
        request,
        "integrations/holidays.html",
        {
            "result": result,
            "year": year,
            "country": country,
            "clashes": clashes,
        },
    )
