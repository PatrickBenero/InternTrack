from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

from api.views import api_documentation
from dashboard import views as dashboard_views
from integrations import views as integration_views
from notifications import views as notification_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path(
        "favicon.ico",
        RedirectView.as_view(url=f"/{settings.STATIC_URL.lstrip('/')}img/favicon.svg", permanent=False),
        name="favicon",
    ),
    path("", include("accounts.urls")),
    path("", include("dashboard.urls")),
    path("projects/", include("projects.urls")),
    path("tasks/", include("tasks.urls")),
    path("notifications/", include("notifications.urls")),
    path("activity/", notification_views.activity_list, name="activity_list"),
    path("holidays/", integration_views.holidays, name="holidays"),
    path("manage/", include("dashboard.manage_urls")),
    path("api/documentation/", api_documentation, name="api_docs"),
    path("api/", include("api.urls")),
    path("health/", dashboard_views.health, name="health"),
]

handler404 = "config.views.page_not_found"
handler403 = "config.views.permission_denied"
handler500 = "config.views.server_error"

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
