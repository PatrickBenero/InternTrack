from django.urls import path

from dashboard import views

urlpatterns = [
    path("dashboard/", views.student_dashboard, name="dashboard"),
]
