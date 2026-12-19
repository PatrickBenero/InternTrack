# Level 3 — Advanced Implementation Guide

## Overview
Level 3 implements the **Django REST Framework (DRF)** API layer, database models, authentication, password hashing, role-based access control, ownership enforcement, and PostgreSQL-ready configuration.

---

## Task 5: API Integration

| Requirement | Implementation |
| --- | --- |
| Django REST Framework | Configured in `config/settings.py` (`REST_FRAMEWORK`) and `api/` app |
| Serializers | `RegisterSerializer`, `MeSerializer`, `ProjectSerializer`, `TaskSerializer`, `NotificationSerializer`, `SubmissionSerializer` in `api/serializers.py` |
| API views / viewsets | `RegisterAPI`, `LoginAPI`, `LogoutAPI`, `MeAPI`, `ProjectViewSet`, `TaskViewSet`, `SubmissionViewSet`, `NotificationViewSet`, `HolidaysAPI` in `api/views.py` |
| CRUD operations | Full CRUD on `/api/projects/` and `/api/tasks/`; GET/POST/PATCH on `/api/submissions/` (preserving audit trail); list/retrieve + `mark_read` on `/api/notifications/` |
| HTTP status codes | `200 OK`, `201 Created`, `400 Bad Request`, `403 Forbidden`, `404 Not Found`, `429 Too Many Requests`, `500`, `502 Bad Gateway` |
| Pagination | `PageNumberPagination` with `PAGE_SIZE = 10` |
| Filtering & search | `DjangoFilterBackend`, `SearchFilter`, and `OrderingFilter` across projects, tasks, and submissions |
| JavaScript Fetch API | Shared `apiRequest()` helper in `static/js/app.js` with CSRF header, JSON parsing, loading indicators, and API error extraction |
| API documentation & tester | `/api/documentation/` (`templates/api/documentation.html`) with an interactive GET request tester |

## Task 6: Database Integration and Authentication

| Requirement | Implementation |
| --- | --- |
| Database models | `StudentProfile`, `ContactMessage` (`accounts`); `Project` (`projects`); `Task`, `Submission` (`tasks`); `Notification`, `ActivityLog` (`notifications`) |
| User registration | HTML (`/accounts/register/`) and API (`POST /api/auth/register/`) assigning users to the `Student` group and auto-creating `StudentProfile` via `post_save` signal |
| Secure login & logout | Django `LoginView` / `LogoutView` and `/api/auth/login/` / `/api/auth/logout/`, plus password change and reset flows |
| Password hashing | Django PBKDF2 password hashing verified via `user.check_password()` |
| Session authentication | `SessionAuthentication` for DRF + cookie-based Django sessions |
| Protected views & APIs | `@login_required`, `@admin_required` (`dashboard/decorators.py`), and DRF default `IsAuthenticated` permission |
| Role-based permissions | `Student` and `Administrator` Django Groups managed via `accounts/roles.py`, `setup_roles` command, and `post_migrate` signal |
| User ownership validation | `visible_projects()`, `visible_tasks()`, `visible_submissions()` and DRF queryset/serializer checks ensure students only see and modify their own records |
| PostgreSQL-ready config | `config/settings.py` switches automatically to `django.db.backends.postgresql` when `POSTGRES_DB` is set in environment variables (`psycopg[binary]` included in `requirements.txt`) |
