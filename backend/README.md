# Backend — Gulf SRE Job Intelligence

## Module 3: Database Schema

- SQLAlchemy 2.0 models (UUID PK + audit timestamps)
- Alembic migrations under `../database/migrations`
- pgvector embedding columns on `jobs` / `user_profiles`
- Repository pattern (`app/repositories/`)
- Seed: `python -m app.scripts.seed_db`

```bash
# Postgres up
docker compose up -d postgres redis

# Migrate
cd backend && alembic upgrade head

# Seed
python -m app.scripts.seed_db
```


## Run locally

```bash
# From repo root
cp .env.example .env
docker compose up -d postgres redis

cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Auth examples

```bash
# Register
curl -s -X POST http://localhost:8000/api/v1/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"sre@example.com","password":"SecurePass1!","full_name":"Gulf SRE"}'

# Login (bootstrap admin from ADMIN_EMAIL / ADMIN_PASSWORD)
curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"admin@example.com","password":"change-me"}'

# Me
curl -s http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer <token>"
```

## Tests

```bash
pytest -q
pytest --cov=app --cov-report=term-missing
```

## Docker

```bash
docker build -t gulf-sre-api ./backend
docker compose --profile full up -d api
```

## Out of scope (later modules)

Job models/migrations (3), job APIs (4), scrapers (5), AI matching (6), scheduler (7), analytics (8).
