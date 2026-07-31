# Module Roadmap — Approval Gates

Build proceeds **one module at a time**. Each module is delivered for review; implementation of the next module starts only after explicit approval.

| # | Module | Deliverables | Status |
|---|--------|--------------|--------|
| 1 | Foundation | Folder structure, README, architecture, Compose skeleton | **APPROVED** |
| 2 | Backend Core | FastAPI, JWT, logging, errors, health, Dockerfile, tests | **APPROVED** |
| **3** | **Database Schema** | SQLAlchemy 2 models, Alembic, pgvector, repos, seed, tests | **IN REVIEW** |
| 4 | Job Domain API | Job CRUD, schemas, dedupe service, REST endpoints | Pending |
| 5 | Scrapers | Base scraper + Bayt, Naukrigulf, GulfTalent, Indeed, careers | Pending |
| 6 | AI Matching | LangChain, OpenAI/Ollama, embeddings, match score, cover letter | Pending |
| 7 | Scheduler | Daily scrape + rematch + analytics refresh | Pending |
| 8 | Analytics API | Top skills, hiring country, salary, skill gap, trends | Pending |
| 9 | Frontend | Auth, dashboard, jobs, match detail, analytics, modern UI | Pending |
| 10 | Tests & CI | Expanded integration tests, GitHub Actions | Pending |
| 11 | Kubernetes | Deployments, services, ingress, secrets, HPA | Pending |
| 12 | Terraform | VPC/network, DB, Redis, cluster | Pending |

## Module 3 Acceptance Criteria

- [x] SQLAlchemy 2.0 models with UUID PKs + `created_at` / `updated_at`
- [x] Tables: companies, skills, jobs, user_profiles, job_matches, job_applications (+ M2M)
- [x] pgvector embedding columns (dialect-aware for tests)
- [x] Alembic migrations (`0001_initial_schema`, `0002_vector_indexes`)
- [x] Repository pattern for all entities
- [x] Seed data (skills, admin profile, sample jobs)
- [x] Unit tests for schema, repos, normalize, seed

## How to Approve

Reply with: **`Approve Module 3`** (or note requested changes).  
After approval, Module 4 (Job Domain API) begins.
