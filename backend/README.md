# Backend — Gulf SRE Job Intelligence

## Module 2: Backend Core

Production FastAPI service providing:

| Area | Implementation |
|------|----------------|
| App factory | `app/main.py` — lifespan, CORS, OpenAPI |
| Settings | `app/core/config.py` — pydantic-settings |
| Logging | JSON logs + `X-Correlation-ID` |
| Errors | Uniform `{ "error": { code, message, details, correlation_id } }` |
| Auth | JWT register / login / me (`python-jose` + bcrypt) |
| Health | `/api/v1/health/live`, `/ready` (DB + Redis) |
| Data | Async SQLAlchemy + Redis clients |
| Tests | pytest + httpx ASGI |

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
