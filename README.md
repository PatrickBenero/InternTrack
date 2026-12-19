# InternTrack — Internship Project Management Portal

InternTrack is a full-stack Django web application and REST API portal built for the **Cognifyz Technologies Full Stack Development Internship** (Levels 1–4, Tasks 1–8). It enables interns to manage projects, track tasks, submit validated deliverables, detect public holiday deadline clashes, and receive notifications, while administrators oversee users, metrics, caching, logs, and background jobs.

> **Task 1 Adaptation Note:** The original internship prompt mentions Node.js, Express, and EJS as an example stack for Task 1. InternTrack implements the equivalent server-side rendering workflow using **Python, Django views, URL routing, CSRF-protected forms, and Django templates** consistently across the entire application.

---

## Features by Internship Level

- **Level 1 (Tasks 1–2):** Structured HTML5 forms, GET/POST Django views, CSRF protection, client-side + server-side validation (email, phone, password complexity, confirm password), password visibility toggles, flash messages, and session-based confirmation receipts. See [docs/LEVEL_1.md](docs/LEVEL_1.md).
- **Level 2 (Tasks 3–4):** Responsive Bootstrap 5 + custom CSS UI, live password strength indicator, conditional form fields (`hold_reason`, `priority_justification`), dynamic quick-add task rows, inline status updates, debounced search/filtering, and History API dashboard tabs. See [docs/LEVEL_2.md](docs/LEVEL_2.md).
- **Level 3 (Tasks 5–6):** Django REST Framework CRUD API with pagination, filtering, search, ordering, Fetch API integration, PBKDF2 password hashing, session authentication, `Student` / `Administrator` roles, strict ownership isolation, and PostgreSQL-ready config. See [docs/LEVEL_3.md](docs/LEVEL_3.md).
- **Level 4 (Tasks 7–8):** External Nager.Date Public Holidays API integration with timeout/error handling and clash detection, OAuth 2.0 documentation, DRF rate limiting/throttling, custom request-logging middleware (`X-Request-Duration-Ms`), Redis-ready caching with signal invalidation, Celery background jobs with inline fallback, notifications, and admin monitoring. See [docs/LEVEL_4.md](docs/LEVEL_4.md).

---

## Technology Stack

- **Backend:** Python 3.12, Django 5.1, Django REST Framework 3.15, django-filter 25.1
- **Frontend:** HTML5, CSS3, Bootstrap 5.3.3, Vanilla JavaScript (Fetch API & History API)
- **Database:** SQLite (default dev) / PostgreSQL-ready (`psycopg[binary]`)
- **Caching & Background Jobs:** Redis 5.x & Celery 5.4 (graceful in-process fallback when Redis is unset/stopped)
- **External API:** Nager.Date Public Holidays API (`https://date.nager.at/api/v3`)

---

## Quick Setup (Windows PowerShell)

```powershell
# 1. Create and activate virtual environment (already created as .venv if continuing)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
python -m pip install -r requirements.txt

# 3. Optional: copy environment template (defaults work out of the box with SQLite & LocMemCache)
Copy-Item .env.example .env

# 4. Run migrations and verify roles
python manage.py migrate
python manage.py setup_roles

# 5. Create an administrator account
python manage.py createsuperuser

# 6. Start the development server
python manage.py runserver
```

Visit `http://127.0.0.1:8000/`.

### Optional: Running Celery Worker & Beat (with Redis)

```powershell
# In a separate terminal when Redis is running at CELERY_BROKER_URL
celery -A config worker -l info --pool=solo
celery -A config beat -l info
```

---

## API Overview

Interactive documentation and a live GET request tester are available at `/api/documentation/`.

| Methods | Endpoint | Auth | Notes |
| --- | --- | --- | --- |
| `POST` | `/api/auth/register/` | Public (`30/hour`) | Create Student account |
| `POST` | `/api/auth/login/` | Public (`30/hour`) | Start session |
| `POST` | `/api/auth/logout/` | Auth | End session |
| `GET, PATCH` | `/api/auth/me/` | Auth | Read/update current profile |
| `GET, POST` | `/api/projects/` | Auth | List/create projects (`?status=`, `?search=`, `?ordering=`) |
| `GET, PATCH, PUT, DELETE` | `/api/projects/<id>/` | Owner / Admin | Project detail & edits |
| `GET, POST` | `/api/tasks/` | Auth | List/create tasks (`?status=`, `?priority=`, `?project=`, `?search=`) |
| `GET, PATCH, PUT, DELETE` | `/api/tasks/<id>/` | Owner / Admin | Task detail & inline status updates |
| `GET, POST, PATCH` | `/api/submissions/` | Owner / Admin | Submit & view deliverables |
| `GET` | `/api/notifications/` | Auth | List notifications |
| `POST` | `/api/notifications/<id>/mark_read/` | Owner | Mark notification read |
| `GET` | `/api/integrations/holidays/?country=IN&year=2026` | Auth (`60/hour`) | Public holidays via Nager.Date |
| `GET` | `/health/` | Public | Health check JSON |

---

## Running Verification Tests

```powershell
python manage.py check
python manage.py makemigrations --check
python manage.py migrate --check
python manage.py test --verbosity=1
```

Latest verified test run: **27 tests passed (`OK`, 0 warnings)** across `accounts`, `projects`, `tasks`, `notifications`, `dashboard`, `integrations`, and `api`, plus **16/16 live `runserver` HTTP probes** passed (HTML pages, static CSS/JS, auth redirects, API 403, custom 404, and `X-Request-Duration-Ms`).

---

## GitHub Submission Instructions

`git` is not installed on `PATH` in the current Windows environment. After installing Git (https://git-scm.com/download/win), run:

```powershell
git init
git add .
git commit -m "Complete InternTrack Cognifyz full-stack internship project"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

Note: `.gitignore` already excludes `.venv/`, `db.sqlite3`, `.env`, `logs/*.log`, `media/`, `staticfiles/`, and `__pycache__/`.

---

## Project Documentation

- [PROJECT_PROGRESS.md](PROJECT_PROGRESS.md) — Continuation & completion log
- [REQUIREMENTS_TRACEABILITY.md](REQUIREMENTS_TRACEABILITY.md) — Requirement-to-file-to-test matrix
- [FINAL_INTERNSHIP_REPORT.md](FINAL_INTERNSHIP_REPORT.md) — Full internship report, schema, screenshots & demo checklists
- [docs/LEVEL_1.md](docs/LEVEL_1.md), [docs/LEVEL_2.md](docs/LEVEL_2.md), [docs/LEVEL_3.md](docs/LEVEL_3.md), [docs/LEVEL_4.md](docs/LEVEL_4.md)
