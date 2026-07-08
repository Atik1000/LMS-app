# EduLMS — Django Learning Management System

A production-ready LMS that **sells online video courses**. Instructors upload
YouTube videos; only students who purchase a course can watch them. Videos are
hosted on YouTube (zero storage/bandwidth cost), and access is enforced on
**every** lesson request.

Built with **Django 5 + Bootstrap 5 + HTMX**, PostgreSQL-ready, WhiteNoise for
static files, class-based views, a service layer, model managers, and signals.

---

## ✨ Features

| Area | What's included |
|------|-----------------|
| **Auth** | Register, login (username *or* email), logout, forgot/reset password, email verification, profile, change password. Roles: **Super Admin / Instructor / Student**. |
| **Courses** | Full CRUD, categories, sections (modules), lessons. Rich fields: pricing, discount, level, language, requirements, outcomes, tags, SEO, featured, draft/published/archived. |
| **YouTube** | Paste any URL (`youtu.be/…`, `watch?v=…`, `/embed/…`, `/shorts/…`) → video ID auto-extracted; privacy-enhanced embed player. |
| **Video privacy** | `Public Preview` / `Only Purchased Students` / `Hidden`. Enrollment verified on every request — never trust the frontend. |
| **Enrollment** | Auto-created on payment approval. Tracks purchase/expiry date & status. |
| **Payments** | Gateway **abstraction** (`BaseGateway`) with a Manual gateway. Add bKash/Nagad/SSLCommerz later with zero schema changes. Manual flow: student submits Txn ID + screenshot → admin approves → auto-enroll. |
| **Orders & Coupons** | Order numbers, statuses (paid/pending/failed/refunded). Coupons: %/fixed, expiry, max-usage, minimum purchase. |
| **Progress** | Per-lesson completion, watch %, last-watched lesson, "Continue Learning", course completion. |
| **Certificates** | Auto-issued PDF (ReportLab) with student/course/instructor/date + **verification QR code**. Public verify page. |
| **Reviews** | Enrolled-only, star rating, admin approval. |
| **Notifications** | In-app + email on enrollment success, payment approved, course published, certificate earned. |
| **Admin dashboard** | Clean AdminLTE-style UI (custom, not Django admin). Stats, **Chart.js** charts (monthly revenue, registrations, course sales), CRUD, payment queue, reports. |
| **Reports** | Revenue, best-selling, completion rates + export to **CSV / Excel / PDF**. |
| **Public site** | Home, courses (filter/sort/search), course detail, about, contact, FAQ, privacy, terms. |

---

## 🏗️ Architecture

Reusable Django apps under `apps/`:

```
apps/
├── common/         # abstract base models, mixins, utils (YouTube parsing, slugs)
├── accounts/       # custom User + roles, Profile, auth flows
├── core/           # site settings (singleton), public pages, contact, FAQ, search
├── courses/        # Category, Course, Section, Lesson + access control
├── orders/         # Order, Coupon + order service
├── payments/       # Payment + gateway abstraction + payment service
├── students/       # Enrollment, LessonProgress, Wishlist, Review + services
├── certificates/   # Certificate + PDF/QR generation
├── notifications/  # Notification + service + signals
└── dashboard/      # admin/instructor dashboard, CRUD, reports & exports
```

**Patterns used:** Class-Based Views, Service Layer (`services.py`), Model Managers/QuerySets,
Signals (`signals.py`), reusable forms, mixins for role enforcement, pagination, and filters.

### Payment gateway abstraction (future-ready)
Adding a real gateway later:
1. Subclass `BaseGateway` in `apps/payments/gateways.py`, implement `initiate()` / `verify()`.
2. Register it in `GATEWAY_REGISTRY`.

No changes to models, orders, or enrollment code required. The same extension
point covers bKash, Nagad, SSLCommerz, subscriptions, etc.

---

## 🚀 Quick start

```bash
# 1. Create & activate a virtualenv
python3 -m venv venv
source venv/bin/activate            # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env                # edit as needed (SQLite works out of the box)

# 4. Migrate the database
python manage.py migrate

# 5. Seed demo data (courses, users, coupons, pages)
python manage.py seed_demo

# 6. Run
python manage.py runserver
```

Visit **http://127.0.0.1:8000/**

### Demo accounts (created by `seed_demo`)

| Role | Username | Password |
|------|----------|----------|
| Super Admin | `admin` | `admin12345` |
| Instructor | `instructor` | `teach12345` |
| Student | `student` | `learn12345` |

> Admin/Instructor dashboard: `/dashboard/` · Student portal: `/student/dashboard/` · Django admin: `/django-admin/`

---

## 🐘 PostgreSQL

Set these in `.env`:

```env
DB_ENGINE=postgres
DB_NAME=lms
DB_USER=postgres
DB_PASSWORD=yourpassword
DB_HOST=localhost
DB_PORT=5432
```

Then `python manage.py migrate`.

---

## 🔒 Security

- `LoginRequiredMixin` + custom `RoleRequiredMixin` / `AdminRequiredMixin` / `StaffAreaMixin`.
- **Every** lesson request calls `Lesson.can_access(user)` and re-verifies enrollment — direct URL access by non-purchasers returns a redirect to the buy page (never leaks the video).
- CSRF on all forms, HTTP-only cookies, clickjacking protection.
- Production hardening auto-enables when `DEBUG=False` (HSTS, secure cookies, SSL redirect).
- Instructors are scoped to their own courses/orders/payments in the dashboard.

---

## 🌐 Deployment (Phase 10)

The project is deploy-ready (Heroku/Render/Railway/VPS):

- **WhiteNoise** serves compressed, hashed static files — run `python manage.py collectstatic`.
- **Gunicorn** + `Procfile` included (`release` runs migrations).
- Set `DEBUG=False`, a strong `SECRET_KEY`, `ALLOWED_HOSTS`, and `CSRF_TRUSTED_ORIGINS`.

```bash
python manage.py collectstatic --noinput
gunicorn config.wsgi
```

---

## 🔭 Future-ready

The app boundaries and payment/gateway abstraction were designed so these can be
added **without major refactoring**: Live Classes, Zoom/Google Meet, Assignments,
Exams/MCQ, Coding Challenges, Discussion Forum, Messaging, Mobile App API,
Multi-Instructor, Affiliate System, and Subscription Plans.

---

## 🧪 Data model overview

`User` · `Profile` · `Category` · `Course` · `Section` · `Lesson` · `Enrollment` ·
`LessonProgress` · `Order` · `Coupon` · `Payment` · `Review` · `Wishlist` ·
`Certificate` · `Notification` · `SiteSetting` · `Page` · `FAQ` · `ContactMessage`
