# InternTrack — Final Internship Report

**Project Title:** InternTrack — Internship Project Management Portal  
**Program:** Cognifyz Technologies Full Stack Development Internship  
**Technology Stack:** Python 3.12 · Django 5.1 · Django REST Framework 3.15 · Bootstrap 5 · Vanilla JavaScript · SQLite / PostgreSQL-ready · Redis · Celery  
**Report Date:** 2026-12-19

---

## 1. Project Introduction

InternTrack is a full-stack web application and REST API portal built to help internship cohorts organize projects, manage tasks, submit deliverables with file attachments, detect deadline clashes against public holidays, and track activity in real time. It supports two distinct roles (**Student** and **Administrator**) with strict ownership boundaries and comprehensive operational monitoring.

---

## 2. Project Objectives

1. Demonstrate progressive full-stack mastery across all four Cognifyz internship levels (eight tasks).
2. Deliver clean server-side form handling, dual client/server validation, and session-backed confirmation workflows.
3. Provide a responsive, accessible, uncluttered interface built with Bootstrap 5, custom CSS, and Vanilla JavaScript DOM manipulation.
4. Expose a secure, paginated, searchable, throttled Django REST Framework API consumed directly by the frontend via the Fetch API.
5. Implement production-oriented backend features including custom request-logging middleware, Redis-ready caching with invalidation, Celery background tasks with graceful fallbacks, and external API integration.

---

## 3. Framework Adaptation Note

The Cognifyz specification mentions Node.js, Express, and EJS as an illustrative stack for Task 1. InternTrack intentionally uses **Python, Django views, URL routing, CSRF-protected forms, and Django templates** as an equivalent server-side rendering implementation to maintain architectural coherence across Levels 1–4.

---

## 4. Application Architecture

```
Browser (HTML5 + CSS3 + Bootstrap 5 + Vanilla JS Fetch/History API)
   │
   ▼
config/middleware.py (RequestLogMiddleware -> logs/interntrack.log + X-Request-Duration-Ms)
   │
   ▼
config/urls.py
   ├── accounts/       → Public pages, Contact, Auth, Profile, Settings, Roles
   ├── dashboard/      → Student Dashboard (History API tabs) & /manage/ Admin Console
   ├── projects/       → Project CRUD, owner scoping, progress annotation
   ├── tasks/          → Task CRUD, status updates, file submissions, signals
   ├── notifications/  → Notifications, ActivityLog, Cache utils, Celery tasks
   ├── integrations/   → Nager.Date Public Holidays API client & clash detection
   └── api/            → DRF ViewSets, serializers, throttling, /api/documentation/
   │
   ├── Database Layer  → SQLite (dev) / PostgreSQL (when POSTGRES_DB is set)
   ├── Cache Layer     → Redis (when REDIS_URL is set) / LocMemCache fallback
   └── Async Jobs      → Celery + Redis broker / inline fallback in notifications/jobs.py
```

---

## 5. Database Schema

| Model | App | Key Fields & Relationships | Indexes / Constraints |
| --- | --- | --- | --- |
| `auth.User` | Django Auth | `username`, `email`, `password` (PBKDF2 hash), `first_name`, `last_name`, `is_staff`, `is_active` | Django unique `username` |
| `StudentProfile` | `accounts` | `OneToOne(User)`, `phone`, `college`, `course`, `bio`, `notify_by_email`, timestamps | Auto-created via `post_save` |
| `ContactMessage` | `accounts` | `name`, `email`, `subject`, `message`, `created_at` | Ordered by `-created_at` |
| `Project` | `projects` | `FK(User owner)`, `title`, `description`, `status`, `hold_reason`, `start_date`, `due_date`, timestamps | Unique `(owner, title)`, index `(owner, status)`, `(due_date)` |
| `Task` | `tasks` | `FK(Project)`, `title`, `description`, `status`, `priority`, `priority_justification`, `due_date`, timestamps | Indexes `(project, status)`, `(due_date)`, `(priority)` |
| `Submission` | `tasks` | `FK(Task)`, `FK(User submitted_by)`, `notes`, `link`, `attachment`, `created_at` | Index `(submitted_by, -created_at)` |
| `Notification` | `notifications` | `FK(User)`, `title`, `body`, `code`, `is_read`, `created_at` | Indexes `(user, is_read)`, `(user, code)` |
| `ActivityLog` | `notifications` | `FK(User, null=True)`, `action`, `detail`, `created_at` | Indexes `(user, -created_at)`, `(action)` |

---

## 6. Module & Task-Wise Implementation Summary

- **Level 1 — Tasks 1 & 2:** See [docs/LEVEL_1.md](docs/LEVEL_1.md).
- **Level 2 — Tasks 3 & 4:** See [docs/LEVEL_2.md](docs/LEVEL_2.md).
- **Level 3 — Tasks 5 & 6:** See [docs/LEVEL_3.md](docs/LEVEL_3.md).
- **Level 4 — Tasks 7 & 8:** See [docs/LEVEL_4.md](docs/LEVEL_4.md).
- **Complete requirement-by-requirement traceability:** See [REQUIREMENTS_TRACEABILITY.md](REQUIREMENTS_TRACEABILITY.md).

---

## 7. API Endpoint Summary

All protected endpoints require Django `SessionAuthentication` (CSRF enforced for mutating requests) and return paginated JSON (`PAGE_SIZE=10`) with filtering, search, ordering, and rate limiting (`anon: 100/day`, `user: 2000/day`, `auth: 30/hour`, `external: 60/hour`). See [README.md](README.md) or `/api/documentation/` for the full endpoint table.

---

## 8. Testing Report (Actual Executed Output)

Commands executed inside `.venv` (Python 3.12.10, Django 5.1.15):

1. `python manage.py check` → `System check identified no issues (0 silenced).` (`EXIT_CHECK=0`)
2. `python manage.py makemigrations --check` → `No changes detected` (`EXIT_MAKEMIG=0`)
3. `python manage.py migrate --check` → exit code `0` (all migrations applied)
4. `python manage.py test --verbosity=1` → **Ran 27 tests in 111.686s — OK (0 failures, 0 errors, 0 warnings)**.
   - `accounts.tests` (4 tests): public page rendering + `X-Request-Duration-Ms`, contact validation & one-time session receipt, registration complexity/phone/hashing & session receipt, auth redirects + profile/settings updates.
   - `projects.tests` (3 tests): conditional `hold_reason` & date bounds, ownership isolation (404 for other students, 200 for admin), search & delete.
   - `tasks.tests` (4 tests): conditional `priority_justification` & due-date bound, CRUD/status/submission upload auto-marking `SUBMITTED` + notification creation, cascade delete, ownership isolation.
   - `notifications.tests` (2 tests): notification mark-read/mark-all-read/ownership isolation (404 on other users), activity log scoping (student vs admin).
   - `dashboard.tests` (6 tests): dashboard caching & signal invalidation, Celery deadline reminder deduplication, admin role protection (403 for student, 200 for admin) + reminder run + `/health/`, student dashboard History API tabs, admin user active toggle & role switching, custom 404 page rendering.
   - `integrations.tests` (3 tests): invalid country/year validation, mocked Nager.Date fetch + caching + clash detection, timeout handling.
   - `api.tests` (5 tests): anonymous 403 enforcement, full authenticated CRUD + inline PATCH + filtering/search + submission + notification `mark_read` + ownership rejection, external holidays endpoint (400/200), API register/login/PATCH `me`/pagination (`PAGE_SIZE=10`)/delete/logout, DRF throttling classes & real HTTP `429 Too Many Requests` check.
5. **Live `runserver` HTTP probes (16/16 passed):** HTTP `200` on `/`, `/about/`, `/features/`, `/contact/`, `/accounts/login/`, `/accounts/register/`, `/api/documentation/`, `/health/`, `/static/css/interntrack.css`, `/static/js/app.js`; HTTP `302` redirect to `/accounts/login/?next=...` on `/dashboard/`, `/projects/`, `/tasks/`; HTTP `403` on `/api/projects/`, `/api/tasks/`; HTTP `404` on `/nonexistent-page/`; `X-Request-Duration-Ms` header verified on all Django responses.

> **Honest Limitation Note:** Automated tests ran against SQLite, `LocMemCache`, eager/inline Celery execution, and mocked Nager.Date HTTP calls. Real-browser interactive click-through of `static/js/app.js`, live external Redis/Celery/PostgreSQL services, live outbound Nager.Date requests, Git push, screenshots, and demo video recording have not been performed in this sandboxed environment.

---

## 9. Setup & Deployment Instructions

See [README.md](README.md) for Windows PowerShell setup commands and optional Redis/Celery startup instructions. To enable PostgreSQL and Redis in production, configure `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT`, `REDIS_URL`, `CELERY_BROKER_URL`, `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, and `DJANGO_ALLOWED_HOSTS` in `.env` (template in `.env.example`).

---

## 10. Screenshots Checklist (To Capture Manually)

No screenshots have been fabricated. Capture these screenshots after starting `python manage.py runserver`:
- [ ] Home page (`/`) — desktop & mobile viewport
- [ ] Contact form validation feedback & `/contact/received/` session receipt
- [ ] Registration page showing password visibility toggle & strength meter
- [ ] Student Dashboard (`/dashboard/`) across Overview, Upcoming Deadlines, and Recent Activity tabs
- [ ] Project form with **On hold** selected (showing conditional `hold_reason` field)
- [ ] Project detail page showing quick-add dynamic task rows
- [ ] Task list page showing live search filter and inline status dropdown update
- [ ] Task submission form & submission history
- [ ] Public Holidays page (`/holidays/`) showing clash alert or holiday table
- [ ] API Documentation page (`/api/documentation/`) with interactive GET tester response
- [ ] Administrator Monitoring page (`/manage/monitoring/`) showing cache probe, Celery job logs, and `logs/interntrack.log` tail

---

## 11. Demonstration Video Checklist

- [ ] Show project structure and Django app separation
- [ ] Register a new student account (demonstrate client validation, strength indicator, password toggle, session receipt)
- [ ] Create a project (show conditional `hold_reason` toggle) and add tasks dynamically via the quick-add API panel
- [ ] Update a task status inline on `/tasks/` and verify persistence after refresh
- [ ] Submit work with notes and attachment; show auto-status change to `Submitted` and new notification
- [ ] Switch Student Dashboard tabs and use browser Back/Forward buttons (History API)
- [ ] Check `/holidays/` for public holiday listing / deadline clash detection
- [ ] Open `/api/documentation/` and run live GET requests to `/health/`, `/api/projects/`, `/api/tasks/`
- [ ] Sign in as Administrator and show `/manage/` stats, user roles, and `/manage/monitoring/` logs & reminder job trigger
