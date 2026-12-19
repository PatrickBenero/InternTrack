# Level 4 — Expert Implementation Guide

## Overview
Level 4 delivers external API integration, throttling/rate limiting, custom request-logging middleware, Redis-ready caching with invalidation, Celery background jobs, and operational monitoring.

---

## Task 7: Advanced API Usage

| Requirement | Implementation |
| --- | --- |
| External API integration | `integrations/services.py` consumes the Nager.Date Public Holidays API (`/PublicHolidays/{year}/{country}`), detects clashes with task due dates, and exposes both `/holidays/` and `/api/integrations/holidays/` |
| OAuth 2.0 explanation & config pattern | Documented in `templates/api/documentation.html` and below: Authorization Code + PKCE pattern using environment variables for client ID/secret (Nager.Date requires no API key) |
| Credentials via environment variables | Loaded via `python-dotenv` in `config/settings.py` (`.env.example` provides every variable with safe defaults) |
| Timeout handling | `requests.get(url, timeout=5)` catches `requests.Timeout` and returns a structured `HolidayResult(False, [], "The holiday service timed out.")` |
| External error handling | Catches `RequestException`, non-200 status codes, invalid JSON, and unexpected payload shapes; API returns HTTP `502 Bad Gateway` for upstream errors and `400 Bad Request` for invalid input |
| API rate limiting / DRF throttling | `AnonRateThrottle` (`100/day`), `UserRateThrottle` (`2000/day`), and `ScopedRateThrottle` (`auth`: `30/hour`, `external`: `60/hour`) configured in `config/settings.py` |

### OAuth 2.0 Architectural Note
InternTrack uses Django session authentication for first-party users and Nager.Date (a public, keyless REST API) for holiday clash checks. When integrating a third-party OAuth 2.0 provider (e.g., GitHub or Google Calendar), the recommended flow is **Authorization Code with PKCE**:
1. Store `OAUTH_CLIENT_ID`, `OAUTH_CLIENT_SECRET`, and `OAUTH_REDIRECT_URI` strictly in `.env` (never committed).
2. Redirect the user to the provider's authorization endpoint with `state` and `code_challenge`.
3. Exchange the returned `code` server-side over HTTPS with timeout protection and store tokens encrypted/scoped per user.
4. Refresh expired access tokens gracefully and handle `401`/`429` responses.

## Task 8: Advanced Server-Side Functionality

| Requirement | Implementation |
| --- | --- |
| Custom Django middleware | `config.middleware.RequestLogMiddleware` records HTTP method, path, status code, duration (ms), and username, and attaches `X-Request-Duration-Ms` response header |
| Request logging & error monitoring | Rotating file log at `logs/interntrack.log` (1 MB × 3 backups) + console logging + `process_exception()` traceback capture + custom 403/404/500 pages + `/manage/monitoring/` log tail viewer |
| Redis caching | `config/settings.py` enables Django's built-in `RedisCache` when `REDIS_URL` is configured, gracefully falling back to `LocMemCache` when unset or during tests |
| Cache expiration & invalidation | Dashboard snapshots cached 60s (`dashboard:student:<id>`, `dashboard:admin`), holidays cached 6h (`holidays:<country>:<year>`); `projects/signals.py` and `tasks/signals.py` automatically call `invalidate_for_user()` on save/delete |
| Celery configuration | `config/celery.py`, `config/__init__.py`, `CELERY_BEAT_SCHEDULE` in `config/settings.py` (daily `remind_upcoming_deadlines`), and graceful inline fallback via `notifications/jobs.py` when the broker is unavailable |
| Background tasks | `confirm_submission`, `notify_project_status`, and `remind_upcoming_deadlines` in `notifications/celery_tasks.py` |
| Notifications & deduplication | `notifications/services.py` uses unique `code` keys (`deadline:<task_id>:<date>`, `submission:<id>`) to prevent duplicate reminders |
