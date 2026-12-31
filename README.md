# Prison Management System

A Django + MySQL web application for managing prisoners, visit requests, medical requests,
complaints and staff duty schedules. Built for a college project / demo.

**Stack:** Python · Django 5.2 · Django ORM · MySQL · Django Templates · Bootstrap 5 · Bootstrap Icons · JavaScript
(Bootstrap, icons and the Roboto font are stored in `static/vendor/`, so the app works without internet.)

---

## 1. Requirements

* Python 3.10 or newer (`python --version`)
* MySQL Server 8.x (or XAMPP's MySQL/MariaDB) running on your computer

## 2. Create the MySQL database

```bash
mysql -u root -p
```
```sql
CREATE DATABASE prison_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'prison_user'@'localhost' IDENTIFIED BY 'ChangeThisPassword123!';
GRANT ALL PRIVILEGES ON prison_db.* TO 'prison_user'@'localhost';
GRANT ALL PRIVILEGES ON test_prison_db.* TO 'prison_user'@'localhost';   -- lets `manage.py test` create its test database
FLUSH PRIVILEGES;
EXIT;
```

## 3. Install and run

```bash
cd prison_management

python -m venv venv
venv\Scripts\activate            # Windows          (Mac/Linux: source venv/bin/activate)

pip install -r requirements.txt

copy .env.example .env           # Windows          (Mac/Linux: cp .env.example .env)
# open .env and set DB_PASSWORD (and TIME_ZONE) to your own values

python manage.py migrate         # creates all tables in MySQL
python manage.py seed_demo       # sample data + administrator account (optional but recommended)
python manage.py runserver
```

Open **http://127.0.0.1:8000/** and sign in.

`seed_demo` creates the administrator **admin / admin12345**. Change that password before showing the
project to anyone (`python manage.py changepassword admin`). To create your own administrator instead:
`python manage.py createsuperuser`.

> **`mysqlclient` will not install?** (common on Windows) Run
> `pip uninstall mysqlclient` then `pip install pymysql cryptography`. The project detects PyMySQL automatically.

## 4. What every page does

| Sidebar item | What you can do |
|---|---|
| **Dashboard** | Statistic cards (each opens the matching filtered list), recent activity, prisoners by status, next duties |
| **Prisoners** | Search by ID/name, filter by gender/status/offence/cell-block, 10 per page. Tick a row then **View Details**, or use the eye / pencil / bin icons. **Add Prisoner** with photo upload. **Reset** clears the filters |
| **View Complaints** | Record complaints, filter by status/type, open one to write a response and change its status |
| **Manage Medical Requests** | Add/edit requests, filter by status and priority, **Start** / **Complete** with one click |
| **Manage Visit Requests** | Add/edit requests, **Approve** / **Reject** / mark completed with one click |
| **Schedule Duties** | Week calendar (Mon–Sun, with previous/next week) or searchable list; add/edit/delete duties, night shifts supported |
| **Administrator + logout icon** (bottom of sidebar) | Shows who is signed in; the icon signs out |

Deleting always asks **"Are you sure…?"** first. Deleting a prisoner also deletes their visit, medical and complaint records
(and the photo file), and the confirmation says so.

Django's own admin is available at **/django-admin/** for inspecting the raw database tables.

## 5. Project structure

```
prison_management/
├── manage.py
├── .env.example            <- copy to .env (database password etc.; never share .env)
├── requirements.txt
├── prison_management/      <- settings.py (MySQL, media, login URLs), urls.py
├── core/                   <- dashboard, shared helpers (pagination, decorators, form styling), seed_demo command
├── accounts/               <- login / logout (Django's built-in authentication)
├── prisoners/              <- Prisoner model, form, views (CRUD + search + filters)
├── visits/                 <- VisitRequest  -> ForeignKey to Prisoner
├── medical/                <- MedicalRequest -> ForeignKey to Prisoner
├── complaints/             <- Complaint     -> ForeignKey to Prisoner
├── duties/                 <- DutySchedule
├── templates/              <- base.html (sidebar layout), login, dashboard, one folder per module, partials/
├── static/                 <- css/pms.css, js/pms.js, images/logo.svg, vendor/ (Bootstrap, icons, Roboto)
└── media/                  <- uploaded prisoner photos (created automatically)
```

**How the pieces connect:** a URL (`urls.py`) calls a view (`views.py`) which uses a model (`models.py`) and a form
(`forms.py`) and renders a template (`templates/…`). Every view is protected by `@admin_required`.

## 6. Database design

| Table | Key fields | Relationship |
|---|---|---|
| `auth_user` | Django's built-in users (administrators have `is_staff`) | – |
| `prisoners_prisoner` | prisoner_id (unique, auto `P001…`), names, date_of_birth, gender, photo, contacts, offence, sentence dates, status, cell_block, admission/release dates, notes | – |
| `visits_visitrequest` | visitor details, requested date/time, purpose, status, admin_notes | **prisoner → Prisoner** |
| `medical_medicalrequest` | request_date, medical_issue, priority, assigned_staff, status, notes | **prisoner → Prisoner** |
| `complaints_complaint` | complaint_id (unique, auto `C001…`), type, description, date_submitted, status, admin_response | **prisoner → Prisoner** |
| `duties_dutyschedule` | staff_name, duty_type, date, start/end time, location, notes | – |

*Age is calculated from the date of birth and never stored, so it cannot go out of date.*

## 7. Security features

* Django authentication: passwords are hashed by Django; no passwords are stored by our own code
* Only accounts with `is_staff` can sign in or open any page; everyone else is redirected to the login page or gets a 403
* CSRF protection on every form; logout, delete and status changes accept **POST only**
* Server-side validation on every form (dates, phone numbers, duplicate IDs, required fields)
* Photo uploads: real image check (Pillow), only JPG/PNG/WebP, 3 MB limit, random file names, old files removed when replaced
* Secrets (database password, secret key) come from `.env`, which is excluded by `.gitignore`

This is a college prototype. Before any real deployment set `DJANGO_DEBUG=False`, a long random `DJANGO_SECRET_KEY`,
serve media files through a web server, and use HTTPS.

## 8. Tests

```bash
python manage.py test
```
45 automated tests check login/logout and access control, prisoner add/edit/delete, photo upload and display, ID generation,
duplicate prevention, search, every filter, pagination, visit approve/reject, medical status changes, complaint responses
and the duty schedule.

## 9. Troubleshooting

| Message | Fix |
|---|---|
| `Access denied for user 'prison_user'` | `DB_PASSWORD` in `.env` differs from the password used in the `CREATE USER` command |
| `Can't connect to MySQL server` | MySQL is not running (start the MySQL service / XAMPP), or `DB_HOST`/`DB_PORT` are wrong |
| `Unknown database 'prison_db'` | Run the SQL in section 2 |
| Uploaded photos do not appear | Keep `DJANGO_DEBUG=True` when using `runserver`, and make sure the `media/` folder is writable |
| Dates/“today” look one day off | Set `TIME_ZONE` in `.env` to your own timezone |
