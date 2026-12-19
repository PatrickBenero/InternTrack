# Level 1 — Beginner Implementation Guide

## Overview
Level 1 covers foundational HTML structure, server-side request handling, client/server form validation, feedback messages, and session-based temporary storage in **InternTrack**.

> **Framework Adaptation Note:** The original Cognifyz internship prompt mentions Node.js, Express, and EJS as an example for Task 1. InternTrack uses **Python, Django views, URL routing, and Django templates** as the architectural equivalent across all four levels so the codebase remains consistent, maintainable, and secure.

---

## Task 1: HTML Structure and Basic Server Interaction

| Requirement | Implementation |
| --- | --- |
| Structured HTML forms | `templates/public/contact.html`, `templates/accounts/register.html`, `templates/includes/form_fields.html` |
| Django views & URL routing | `accounts/views.py`, `accounts/urls.py`, `config/urls.py` |
| GET and POST requests | `@require_http_methods(["GET", "POST"])` on `contact`, `register`, `profile`, `settings_page`, project/task forms |
| Server-side form processing | `ContactForm`, `RegistrationForm`, `ProfileForm`, `SettingsForm` in `accounts/forms.py` |
| Django templates & dynamic rendering | Reusable `templates/base.html` extended by all public and authenticated templates |
| Success and error messages | Django `messages` framework rendered via `templates/includes/messages.html` |
| CSRF protection | `CsrfViewMiddleware` enabled in `config/settings.py` and `{% csrf_token %}` included in every POST form |

## Task 2: Basic Interaction and Server-Side Validation

| Requirement | Implementation |
| --- | --- |
| Client-side JavaScript validation | `initClientValidation()` in `static/js/app.js` bound to `form[data-validate='true']` |
| Server-side Django validation | `accounts/forms.py` (`clean_email`, `clean_name`, `clean_message`), `accounts/validators.py` (`ComplexityValidator`, `validate_phone`) |
| Email validation | HTML5 `type="email"`, JS regex check, Django `EmailField`, and case-insensitive uniqueness check on registration/profile |
| Password validation | Minimum 8 chars, Django default validators + custom `ComplexityValidator` (uppercase, lowercase, digit) |
| Confirm-password matching | Django `UserCreationForm` (`password1`/`password2`) + live JS mismatch check |
| Phone validation | `validate_phone()` regex (`\+?[0-9][0-9\-\s]{7,18}`) enforced in both JS and Django |
| Dynamic feedback | Inline `.invalid-feedback` elements updated on `blur`/`input` and server-side error rendering |
| Password visibility toggle | `initPasswordToggles()` in `static/js/app.js` adds an accessible Show/Hide button to every password input |
| Temporary session-based storage | `request.session["contact_submission"]` displayed & popped on `/contact/received/`; `request.session["registration_receipt"]` displayed & popped on `/accounts/register/complete/` |

## Key Routes
- `/` — Home page
- `/about/` — Architecture overview
- `/features/` — Feature summary by level
- `/contact/` — Contact form (`GET`/`POST`)
- `/contact/received/` — Session-backed confirmation receipt
- `/accounts/register/` — Registration form with full validation
- `/accounts/register/complete/` — Session-backed registration receipt
