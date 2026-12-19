# Level 2 — Intermediate Implementation Guide

## Overview
Level 2 builds a responsive, consistent interface using **Bootstrap 5** and custom CSS, plus complex client-side interactions with **Vanilla JavaScript DOM manipulation** and the **Browser History API**.

---

## Task 3: Advanced CSS and Responsive Design

| Requirement | Implementation |
| --- | --- |
| Professional interface | Cohesive light neutral palette (`#f6f7f9` canvas, `#ffffff` surfaces, `#1d4ed8` brand accent) in `static/css/interntrack.css` |
| Responsive navigation | Collapsible Bootstrap 5 navbar in `templates/base.html` with active route indicators and unread notification badge |
| Responsive dashboard | Grid-based stat cards and two-column panels in `templates/dashboard/student.html` and `templates/manage/home.html` |
| Bootstrap 5 + Custom CSS | Bootstrap 5.3.3 paired with CSS custom properties (`--it-*`) and reusable component classes (`.it-card`, `.it-stat-card`, `.it-badge`, `.it-table`) |
| Responsive forms & tables | `BootstrapFormMixin` (`accounts/forms.py`), `.table-responsive` wrappers on all data tables, mobile breakpoints in `interntrack.css` |
| CSS transitions & animations | Smooth hover/focus/border transitions (`160ms ease`), progress bar transitions, subtle `itFadeIn` panel reveal animation, toast notifications |

## Task 4: Complex Form Validation and DOM Manipulation

| Requirement | Implementation |
| --- | --- |
| Password strength indicators | `initPasswordStrength()` in `static/js/app.js` renders a live 4-level meter (Weak / Fair / Good / Strong) with missing-rule hints |
| Dynamic form fields | Quick-add task row builder on `templates/projects/detail.html` (`initDynamicQuickTasks()` in `static/js/app.js`) lets users add/remove multiple task rows dynamically and submit via `POST /api/tasks/` |
| Conditional form elements | `show_when` widget attribute (`ProjectForm.hold_reason` → `status:on_hold`; `TaskForm.priority_justification` → `priority:high`) toggled by `initConditionalFields()` and validated server-side |
| DOM manipulation | Toast notification region, password toggles, strength bar, dynamic task rows, inline status badge updates, live table re-rendering |
| Search and filtering | Server-side filters on Projects/Tasks/Submissions/Admin lists + debounced live Fetch API filtering in `initLiveTaskSearch()` (`templates/tasks/list.html`) |
| Dynamic task status updates | Inline status dropdown per row triggers `PATCH /api/tasks/<id>/` (`initInlineTaskStatus()`) with spinner, optimistic lock, badge update, and rollback on error |
| JavaScript History API routing | Student dashboard tabs (`?view=overview|deadlines|activity`) use `history.pushState` and `popstate` in `initDashboardTabs()`; live task filter syncs query params with `history.replaceState` |
