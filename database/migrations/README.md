# Database

PostgreSQL + pgvector schema for Gulf SRE Job Intelligence.

## Layout

```
database/
├── init/
│   └── 01_extensions.sql      # docker-entrypoint: vector, uuid-ossp
└── migrations/                # Alembic script location
    ├── env.py
    ├── script.py.mako
    ├── README.md
    └── versions/
        ├── 0001_initial_schema.py
        └── 0002_vector_indexes.py
```

## Apply migrations

From `backend/`:

```bash
# Ensure DATABASE_URL points at Postgres (not SQLite)
alembic upgrade head
```

## Seed data

```bash
cd backend
python -m app.scripts.seed_db
```

Seeds:

- Admin user (from env)
- Candidate profile + skills (from `profile.seed.json`)
- Sample Gulf jobs (development / test only)

## Tables

| Table | Purpose |
|-------|---------|
| `users` | Auth accounts |
| `companies` | Employers |
| `skills` | Skill taxonomy |
| `jobs` | Job postings (+ embedding) |
| `job_skills` | Job ↔ skill M2M |
| `user_profiles` | Candidate profile (+ embedding) |
| `profile_skills` | Profile ↔ skill M2M |
| `job_matches` | Match scores / explanations |
| `job_applications` | Application tracker |
