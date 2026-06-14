# Online Complaint Management System

A production-ready, full-stack complaint management web application built with
**Python (Flask)** and **PostgreSQL**, following industry-standard project structure.

## Features

- **Two roles**: Admin and User (Employee), with Role-Based Access Control (RBAC)
- **Authentication**: Signup, Login, Logout, Forgot/Reset/Change Password (Flask-Login + bcrypt)
- **Complaints**: Create, view, edit (before processing), track status, comment, attach files
- **Status flow**: Open → In Progress → Resolved → Closed / Rejected
- **Admin**: Dashboard, view/filter/search/assign complaints, update status, add remarks,
  manage users (activate/deactivate), reports
- **Dashboard statistics**: totals by status, user count
- **Security**: bcrypt hashing, CSRF protection, rate limiting on login, input sanitization,
  SQLAlchemy ORM (SQL-injection safe), security headers, audit logs
- **File uploads**: PDF/JPG/JPEG/PNG only, max 5 MB, MIME validation, secure filenames
- **REST APIs**: authentication, complaints, users, dashboard stats
- **UI**: Bootstrap 5, responsive, sidebar, dashboard cards, data tables, search/filter,
  pagination, toast notifications, dark mode
- **Reports**: export complaints to Excel and PDF
- **Email notifications** on status changes (optional)

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python, Flask (application-factory pattern) |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Auth | Flask-Login, Flask-Bcrypt |
| Security | Flask-WTF (CSRF), Flask-Limiter (rate limiting) |
| Frontend | HTML, CSS, JavaScript, Bootstrap 5 |
| Reports | openpyxl (Excel), ReportLab (PDF) |
| Server | Gunicorn |

## Project Structure

```
cms/
├── app/
│   ├── __init__.py        # application factory, error handlers, security headers
│   ├── config.py          # environment-based configuration
│   ├── extensions.py      # db, login_manager, csrf, bcrypt, limiter
│   ├── models.py          # 7 tables (roles, users, complaints, comments, attachments, assignments, audit_logs)
│   ├── validators.py      # server-side validation
│   ├── utils.py           # file upload, audit log, email, RBAC decorator
│   ├── auth.py            # authentication blueprint
│   ├── main.py            # user-facing blueprint (dashboard, complaints)
│   ├── admin.py           # admin blueprint (manage, reports, exports)
│   ├── api.py             # REST API blueprint
│   ├── templates/         # Jinja2 + Bootstrap 5 templates
│   └── static/            # css, js, uploads
├── tests/                 # pytest test suite
├── init_db.py             # create tables + seed data
├── run.py                 # WSGI entry point
├── requirements.txt
├── Procfile
├── render.yaml            # Render Blueprint (auto-creates PostgreSQL)
├── runtime.txt            # pins Python 3.12.7
├── .env.example
└── README.md
```

## Database Tables

`roles`, `users`, `complaints`, `complaint_comments`, `complaint_attachments`,
`complaint_assignments`, `audit_logs`.

## Demo Credentials

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@cms.com | Admin@123 |
| User | deepak@cms.com | User@123 |

## Run Locally

1. Install PostgreSQL and create a database named `complaintdb`.
2. (Optional) Copy `.env.example` to `.env` and adjust `DATABASE_URL`.
3. Install dependencies and run:

```
pip install -r requirements.txt
python init_db.py     # create tables + sample data
python run.py         # start the server
```

4. Open http://localhost:5000

## Deploy on Render.com

The included `render.yaml` automatically provisions a free PostgreSQL database and
connects it. Create a **Blueprint** on Render pointing to this repository, click Apply,
and the app deploys with the database wired up. See `DEPLOYMENT_GUIDE.md` for details.

## Testing

```
pytest tests/
```

See `TESTING_REPORT.md` for the full test results.
