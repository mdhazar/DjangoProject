## TutorFinder Backend (Django + DRF)

Simple steps to run the API locally or with Docker, seed demo data, and run tests.

### Requirements

- Python 3.13
- PostgreSQL
- Docker

## Local setup (without Docker)

1. Clone and enter the project
2. Create virtualenv and install dependencies

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

3. Apply migrations and seed data

```bash
python manage.py migrate
python manage.py loaddata core/fixtures/seed.json
```

5. Create demo login passwords (fixture users have empty passwords by default)

```bash
python manage.py shell -c 'from django.contrib.auth import get_user_model; U=get_user_model();
u=U.objects.get(username="student1"); u.set_password("DemoStudent!123"); u.save(update_fields=["password"]);
u=U.objects.get(username="tutor1"); u.set_password("DemoTutor!123"); u.save(update_fields=["password"])'
```

### Demo accounts

- Student: `student1` / `DemoStudent!123`
- Tutor: `tutor1` / `DemoTutor!123`

6. Run the server

```bash
python manage.py runserver
```

- API: http://127.0.0.1:8000/api/
- Swagger UI: http://127.0.0.1:8000/api/docs/
- Redoc: http://127.0.0.1:8000/api/redoc/

## Run with Docker

1. Build and start

```bash
docker compose up --build
```

2. Seed data (first run)

```bash
docker compose exec web python manage.py loaddata core/fixtures/seed.json
docker compose exec web python manage.py shell -c 'from django.contrib.auth import get_user_model; U=get_user_model();
u=U.objects.get(username="student1"); u.set_password("DemoStudent!123"); u.save(update_fields=["password"]);
u=U.objects.get(username="tutor1"); u.set_password("DemoTutor!123"); u.save(update_fields=["password"])'
```

3. Access

- API: http://127.0.0.1:8000/api/
- Swagger UI: http://127.0.0.1:8000/api/docs/
- pgAdmin: http://127.0.0.1:5050 (email `admin@local`, password `admin`)

## Running tests

With Django test runner:

```bash
python manage.py test -v 2
```

With pytest:

```bash
DJANGO_SETTINGS_MODULE=TutorFinder.settings pytest -q
```

Specific tests:

```bash
python manage.py test core -v 2
python manage.py test core.tests.LessonRequestFlowTests -v 2
```

Coverage (pytest):

```bash
DJANGO_SETTINGS_MODULE=TutorFinder.settings coverage run -m pytest -q && coverage report -m
```

## Notes

- CORS allows `http://localhost:3000` by default.
- Default user model is `core.User`.
- JWT auth is enabled; include header `Authorization: Bearer <token>` in requests.
