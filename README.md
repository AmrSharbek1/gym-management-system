# Gym Management System

Backend API for a single-gym management system, built with Django, Django REST Framework, and PostgreSQL.

## Technology decisions

- Django 5.2
- Django REST Framework
- PostgreSQL
- `APIView` for endpoint implementation
- Split settings: base, development, production
- Domain-oriented Django apps

## Repository structure

```text
apps/
  accounts/
  trainees/
  trainers/
  subscriptions/
  payments/
  training_programs/
  core/
config/
  settings/
docs/
requirements/
```

## 1. Local setup

### Requirements

- Python 3.12+
- PostgreSQL 14+
- Git

### Clone and create a virtual environment

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd gym-management-system

python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements/development.txt
```

### Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and set a secure `DJANGO_SECRET_KEY` and your PostgreSQL credentials.

### Create the PostgreSQL database

Run these commands in PostgreSQL (adjust credentials to your local setup):

```sql
CREATE USER gym_user WITH PASSWORD 'change-this-password';
CREATE DATABASE gym_management OWNER gym_user;
```

### Apply migrations and create an administrator

```bash
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

API base path: `http://127.0.0.1:8000/api/v1/`

Django admin: `http://127.0.0.1:8000/admin/`

## 2. Important implementation notes

1. `accounts.User` is the custom user model. `AUTH_USER_MODEL` is configured before the first migration. Do not replace it after migrations have been applied.
2. The analysis describes four roles: `MANAGER`, `EMPLOYEE`, `TRAINER`, and `TRAINEE`. Manager and employee do not have separate profile tables.
3. Domain models are grouped by ownership:
   - `accounts`: users
   - `trainees`: trainee profiles
   - `trainers`: trainer profiles and trainer assignments
   - `subscriptions`: subscription types and subscription records
   - `payments`: payments and payment corrections
   - `training_programs`: program versions, training days, and exercises
   - `core`: shared infrastructure and audit log
4. Endpoint implementations are intentionally not included. Implement them from `docs/API_CONTRACT.md`.
5. The API contract does not finalize the token mechanism. Authentication classes and the login/token flow must be agreed before implementing authentication endpoints. Do not silently choose JWT or DRF TokenAuthentication.
6. Cross-app business transactions (for example, trainee registration with assignment, subscription, and payment) must be implemented in a service layer and wrapped in `transaction.atomic()`.
7. Do not commit `.env`, credentials, database dumps, or local virtual environments.

## 3. Team workflow

- `main`: stable code only.
- `develop`: shared integration branch.
- `feature/<app-or-task>`: one focused branch per task.
- Open Pull Requests into `develop`.
- Require review and passing checks before merging.
- Avoid editing the same model or migration files concurrently.
- Never rewrite shared migration history after it has been merged.

See:
- `docs/PROJECT_ARCHITECTURE.md`
- `docs/GIT_WORKFLOW.md`
- `docs/TEAM_TASKS.md`
- `docs/BACKEND_STYLE_GUIDE.md`

## 4. Before first feature implementation

- Review `docs/PROJECT_ANALYSIS.docx` and `docs/API_CONTRACT.md`.
- Confirm authentication/token strategy.
- Confirm any unresolved API contract decisions.
- Run `python manage.py check`.
- Create and review migrations together before merging them.
