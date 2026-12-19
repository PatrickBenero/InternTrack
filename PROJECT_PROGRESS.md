# InternTrack — Project Progress Tracker

**Project:** InternTrack (Internship Project Management Portal)  
**Program:** Cognifyz Technologies Full Stack Development Internship  
**Last Updated:** 2026-12-19

---

## 1. Existing Work Preserved (Completed Prior to Continuation)

The existing workspace already contained a clean, complete Django backend architecture across seven apps:
- `config/`: Django settings (PostgreSQL-ready, Redis-ready, Celery config, DRF config, throttling, logging), `urls.py`, `middleware.py` (`RequestLogMiddleware`), `celery.py`, error view handlers (`403`, `404`, `500`).
- `accounts/`: `StudentProfile` & `ContactMessage` models, role helpers (`Student` / `Administrator`), `ComplexityValidator` & `validate_phone`, `post_save`/`post_migrate` signals, `setup_roles` management command, forms with `BootstrapFormMixin`, views (home, about, features, contact + session receipt, register + session receipt, profile, settings), auth URLs.
- `projects/`: `Project` model with progress annotation (`ProjectQuerySet.with_progress()`), owner-scoped queries, `ProjectForm` with conditional `hold_reason` and date checks, CRUD views, signals for activity logging & cache invalidation.
- `tasks/`: `Task` & `Submission` models, owner-scoped queries, `TaskForm` (conditional `priority_justification`, project due-date bound), `SubmissionForm` (file type & 5 MB size check), CRUD/status/submit/history views, signals for auto-status transitions, cache invalidation & Celery enqueueing.
- `notifications/`: `Notification` & `ActivityLog` models, deduplicating `notify()`, `cache_utils.py`, `jobs.py` (graceful inline fallback), `celery_tasks.py` (`confirm_submission`, `notify_project_status`, `remind_upcoming_deadlines`), views & URLs.
- `integrations/`: Nager.Date public holiday API client (`fetch_holidays`) with country/year validation, 5s timeout, error handling, 6-hour caching, and task deadline clash view.
- `dashboard/`: Student dashboard service & view (with `view=overview|deadlines|activity`), `admin_required` decorator, full `/manage/` console (users, roles, projects, tasks, submissions, stats, monitoring, manual reminder trigger), pagination `querystring` template tag, `/health/` endpoint.
- `api/`: DRF serializers, `RegisterAPI`, `LoginAPI`, `LogoutAPI`, `MeAPI`, `ProjectViewSet`, `TaskViewSet`, `SubmissionViewSet`, `NotificationViewSet` (`mark_read`), `HolidaysAPI`, custom exception handler, `IsAdministrator` permission, API documentation view.

None of this existing backend architecture was recreated or overwritten.

---

## 2. Newly Completed Work in This Continuation

- **Python environment & dependencies:** Created `.venv` (Python 3.12.10) and installed all packages from `requirements.txt` (Django 5.1.15, DRF 3.15.2, django-filter 25.1, celery 5.4.0, redis 5.3.1, python-dotenv 1.2.4, requests 2.34.2, psycopg[binary] 3.3.10).
- **Database migrations:** Generated and applied `0001_initial.py` migrations for `accounts`, `projects`, `tasks`, and `notifications`; verified `makemigrations --check` reports no changes; verified `Student` and `Administrator` roles exist via `setup_roles`.
- **Reusable HTML Templates (all missing templates created):**
  - Core & partials: `templates/base.html`, `templates/includes/messages.html`, `templates/includes/pagination.html`, `templates/includes/form_fields.html`
  - Error pages: `templates/errors/403.html`, `404.html`, `500.html`
  - Public pages: `templates/public/home.html`, `about.html`, `features.html`, `contact.html`, `contact_done.html`
  - Accounts & Auth: `templates/accounts/register.html`, `register_done.html`, `profile.html`, `settings.html`, `templates/registration/login.html`, `password_change_form.html`, `password_change_done.html`, `password_reset_form.html`, `password_reset_done.html`, `password_reset_confirm.html`, `password_reset_complete.html`
  - App views: `templates/dashboard/student.html`, `templates/projects/{list,form,detail,delete}.html`, `templates/tasks/{list,form,detail,delete,submit}.html`, `templates/submissions/history.html`, `templates/notifications/list.html`, `templates/activity/list.html`, `templates/integrations/holidays.html`, `templates/api/documentation.html`
  - Admin console: `templates/manage/{_nav,home,users,projects,tasks,submissions,stats,monitoring}.html`
- **Custom CSS:** Created `static/css/interntrack.css` (responsive design, clean slate/blue palette, status badges, auth form styling, strength meter, subtle transitions/animations, toast styles, log viewer, mobile breakpoints).
- **Interactive JavaScript:** Created `static/js/app.js` implementing:
  - Password visibility toggles (`Show`/`Hide`)
  - Live password strength meter with rule checklist
  - Conditional form fields via `show_when` (`hold_reason`, `priority_justification`)
  - Client-side validation (`data-validate="true"`) with dynamic feedback
  - Student dashboard History API tabs (`pushState` / `popstate`)
  - Inline task status updates via `PATCH /api/tasks/<id>/` with spinner and rollback
  - Dynamic quick-add task rows on Project Detail (`POST /api/tasks/`)
  - API-backed notification mark-read button (`POST /api/notifications/<id>/mark_read/`)
  - Debounced live task search/filter (`GET /api/tasks/`) synced with `history.replaceState`
  - Interactive API GET tester on `/api/documentation/`
- **Bug fixes made during audit & testing:**
  - `config/middleware.py`: Updated `RequestLogMiddleware.process_exception()` to avoid logging expected `Http404` and `PermissionDenied` exceptions as unhandled error tracebacks (still logged cleanly as `INFO` status 404/403 in `process_response`).
  - `projects/models.py`: Added `.order_by("-updated_at", "-id")` to `ProjectQuerySet.with_progress()` to eliminate `UnorderedObjectListWarning` during pagination.
  - `templates/manage/users.html`: Fixed full-name display so it does not inherit monospace styling.
- **Automated Tests:** Added 21 tests across `accounts/tests.py`, `projects/tests.py`, `tasks/tests.py`, `dashboard/tests.py`, `integrations/tests.py`, and `api/tests.py`.
- **Documentation:** Created `docs/LEVEL_1.md`, `docs/LEVEL_2.md`, `docs/LEVEL_3.md`, `docs/LEVEL_4.md`, `REQUIREMENTS_TRACEABILITY.md`, `README.md`, `FINAL_INTERNSHIP_REPORT.md`, and updated this file.

---

## 3. Partially Completed / Optional Runtime Setup

- **Live Redis & Celery Worker:** Fully configured in `config/settings.py` and `config/celery.py` with automatic graceful fallback (`LocMemCache` and inline task execution when broker is down). Running an external Redis server and Celery worker is optional for local development and requires Redis installed/running on `127.0.0.1:6379`.
- **PostgreSQL Database:** Fully configured via `POSTGRES_DB` environment variable in `config/settings.py` (`psycopg[binary]` installed). Development currently uses SQLite (`db.sqlite3`).
- **OAuth 2.0 Third-Party Login:** Pattern and env-variable architecture are documented (`docs/LEVEL_4.md` and `/api/documentation/`); Nager.Date public holiday API requires no secret key.

---

## 4. Verification Results

- `.\.venv\Scripts\python.exe manage.py check` → **0 issues (0 silenced)** (`EXIT_CHECK=0`)
- `.\.venv\Scripts\python.exe manage.py makemigrations --check` → **No changes detected** (`EXIT_MAKEMIG=0`)
- `.\.venv\Scripts\python.exe manage.py migrate --check` → **All migrations applied** (`EXIT_MIGRATE=0`)
- `.\.venv\Scripts\python.exe manage.py setup_roles` → **`Student` and `Administrator` verified**
- `.\.venv\Scripts\python.exe manage.py test --verbosity=1` → **Ran 27 tests in 111.686s — OK (0 failures, 0 errors, 0 warnings)**
  - Includes real HTTP `429 Too Many Requests` check on scoped auth throttling, API register/login/logout/PATCH `me`/pagination/delete, notification mark-read/mark-all-read/ownership, activity scoping, admin user activation/role toggling, custom 404 page, and all previous CRUD/validation/cache/Celery/external-API tests.
- Live `runserver` HTTP probes (16/16 passed):
  - `200 OK`: `/`, `/about/`, `/features/`, `/contact/`, `/accounts/login/`, `/accounts/register/`, `/api/documentation/`, `/health/`, `/static/css/interntrack.css`, `/static/js/app.js`
  - `302 Found` → `/accounts/login/?next=...`: `/dashboard/`, `/projects/`, `/tasks/`
  - `403 Forbidden`: `/api/projects/`, `/api/tasks/`
  - `404 Not Found`: `/nonexistent-page/`
  - `X-Request-Duration-Ms` response header confirmed on all Django view/API responses.

### Honest Scope Limitations (Not Executed in This Environment)
- Interactive browser click-through of client-side JavaScript (`app.js` toggles, strength meter, conditional `show_when`, dynamic quick-add rows, live task search, History API Back/Forward, Fetch API tester) was **not** executed in a real browser here (`node` is not installed for CLI syntax checks either).
- External live services (PostgreSQL, Redis server, Celery worker daemon, live outbound Nager.Date API) were **not** run in this sandbox; tests used SQLite, `LocMemCache`, eager/inline Celery execution, and mocked HTTP responses.
- `git` is not installed on `PATH`, so Git initialization/push to GitHub remains a manual step.
- Screenshots and demonstration video have not been captured.

---

## 5. QA Pass — Observed Fixes & Honest Status (2026-12-19)

### Defects Found & Fixed
1. **Holiday API HTTP 204 logged as `ERROR`** (`logs/interntrack.log` showed `ERROR interntrack.external Holiday API status 204 for https://date.nager.at/api/v3/PublicHolidays/2026/IN`):
   - `integrations/services.py`: Handled `response.status_code == 204` explicitly — logs at `INFO` level, caches `[]` for 6 hours, and sets `HolidayResult.notice = "No public holiday data is available from the holiday service for <COUNTRY> in <YEAR>."` (also preserved on cache hits).
   - `templates/integrations/holidays.html`: Displays an informational alert (`alert-info`) with `result.notice` instead of the misleading green `"No task due dates clash..."` alert when no data exists.
   - `api/views.py`: Includes `"notice"` in `/api/integrations/holidays/` JSON when present.
2. **Missing favicon causing `GET /favicon.ico 404`**:
   - Created `static/img/favicon.svg` (matching the `#1d4ed8` `IT` brand mark).
   - Linked `<link rel="icon" type="image/svg+xml" href="{% static 'img/favicon.svg' %}">` in `templates/base.html`.
   - Added `/favicon.ico` redirect route to `/static/img/favicon.svg` in `config/urls.py` (`302` → `200 image/svg+xml`).
3. **Mobile heading wrap on Project Detail**:
   - `templates/projects/detail.html`: Added `flex-wrap` to the title + status badge flex row so long titles wrap cleanly on narrow mobile viewports.

### Verification Results After Fixes
- `.\.venv\Scripts\python.exe manage.py check` → **0 issues (0 silenced)** (`EXIT_CHECK=0`)
- `.\.venv\Scripts\python.exe manage.py makemigrations --check` → **No changes detected** (`EXIT_MAKEMIG=0`)
- `.\.venv\Scripts\python.exe manage.py migrate --check` → **All migrations applied** (`EXIT_MIGRATE=0`)
- `.\.venv\Scripts\python.exe manage.py test integrations api --verbosity=2` → **Ran 10 tests in 33.505s — OK (0 failures, 0 errors)** (includes new HTTP 204 `INFO`-log/cache/notice test and `/favicon.ico` redirect test).
- Redis cache & Celery broker fallback script (`scratch/qa_fallbacks.py`):
  - `CACHE_PROBE`: `LocMemCache` `ok: True` (`REDIS_URL` unset)
  - Simulated Redis `ConnectionError`: `safe_cache_get`, `safe_cache_set`, and `invalidate_for_user` caught cleanly and logged `WARNING`.
  - Simulated Celery broker `ConnectionError`: `notifications.jobs.enqueue()` caught cleanly and executed inline fallback (`apply_called: True`).
- Live favicon probe on `127.0.0.1:18082`:
  - `GET /favicon.ico` → `302 Location=/static/img/favicon.svg`
  - `GET /static/img/favicon.svg` → `200 image/svg+xml` (290 bytes)
  - Rendered home HTML contains `favicon.svg` link (`HOME_HAS_FAVICON: True`).
- Real `db.sqlite3` intact: `USERS: 1` (`patrickbenero@001`), `PROJECTS: 1` (`InternTrack Testing Project`), `TASKS: 5`.

### Interactive Browser QA Status
- **NOT TESTED** in a live browser because the `chrome_devtools` MCP server is not available in this session.
  - Pending manual checks: client-side registration/contact JS validation interactions, live password strength meter & Show/Hide toggle clicks, responsive desktop/tablet/mobile visual rendering, live task search/filter DOM updates, inline status dropdown `PATCH`, dynamic quick-add rows, dashboard tabs + browser Back/Forward, notification mark-read button click, and `/api/documentation/` interactive GET tester.

## 6. Exact Next Optional Steps for Submission

1. Complete the interactive browser QA items above in Chrome (`http://127.0.0.1:8000/`) and capture screenshots using the checklist in `FINAL_INTERNSHIP_REPORT.md`.
2. Record the demo walkthrough video using the checklist in `FINAL_INTERNSHIP_REPORT.md`.
3. Optionally initialize Git (if installed) and push to GitHub.
4. Optionally test with a live PostgreSQL instance and live Redis + Celery worker if demonstrating production services.
