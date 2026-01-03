# UI Change Log

## Teacher Dashboard V2 (PW-style theme)
- Polished the teacher dashboard experience with personalised greetings, richer assessment library cards, and preview panels so lists are easier to scan.
- Added `templates/schools/base-v2.html` and `templates/schools/dash-teacher-v2.html` for the lavender PW-style layout, while keeping the legacy template untouched for fallback.
- Added scoped styles `static/css/theme-v2.css` (design tokens + reset) and `static/css/teacher-dashboard-v2.css` (dashboard components under `.tdb-v2`).
- Updated the primary teacher dashboard flow to render the new template immediately after login; the original dashboard is still available on a dedicated legacy route.
- Introduced helper views/routes so both experiences share identical context data without duplicating business logic.

## Student Dashboard V2 (PW-style theme)
- Student `/schools/dashboard` now renders the PW-style experience with the same card layout, preview panels, and analytics as the teacher view.
- Added a legacy route (`/schools/student/dashboard/legacy`) so the original student dashboard remains available alongside the refreshed view.

## Accessing the dashboards
- **Default (new UI):** `/schools/dashboard` when logged in as a teacher now serves the V2 experience.
- **Explicit V2 link:** `/schools/teacher/dashboard/v2` also renders the new theme if you need a direct URL.
- **Legacy UI:** `/schools/teacher/dashboard/legacy` renders the original dashboard for comparison or rollback.

All forms, data hooks, and scripts remain unchanged across versions, so existing features continue to function in both UIs.




