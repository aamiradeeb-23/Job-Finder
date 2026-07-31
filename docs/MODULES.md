# Module Roadmap — Approval Gates

Build proceeds **one module at a time**. Each module is delivered for review; implementation of the next module starts only after explicit approval.

| # | Module | Deliverables | Status |
|---|--------|--------------|--------|
| 1 | Foundation | Folder structure, README, architecture, Compose skeleton | **APPROVED** |
| 2 | Backend Core | FastAPI, JWT, logging, errors, health, Dockerfile, tests | **APPROVED** |
| 3 | Database Schema | SQLAlchemy 2 models, Alembic, pgvector, repos, seed, tests | **APPROVED** (implied by scrape request) |
| 4 | Job Domain API | Job CRUD REST (partial via scrapers ingest) | Partial |
| **5** | **Scrapers** | Playwright scrapers, dedupe, PostgreSQL ingest | **IN REVIEW** |
| 6 | AI Matching | LangChain, OpenAI/Ollama, embeddings, match score, cover letter | Pending |
| 7 | Scheduler | Daily scrape + rematch + analytics refresh | Pending |
| 8 | Analytics API | Top skills, hiring country, salary, skill gap, trends | Pending |
| 9 | Frontend | Auth, dashboard, jobs, match detail, analytics, modern UI | Pending |
| 10 | Tests & CI | Expanded integration tests, GitHub Actions | Pending |
| 11 | Kubernetes | Deployments, services, ingress, secrets, HPA | Pending |
| 12 | Terraform | VPC/network, DB, Redis, cluster | Pending |

## Module 5 Acceptance Criteria

- [x] Bayt, Naukrigulf, GulfTalent, Indeed, company careers scrapers
- [x] Playwright browser session for JS-rendered boards
- [x] Duplicate detection (source+external_id, content fingerprint, batch)
- [x] Normalized DTO → PostgreSQL via ingestion service
- [x] CLI + authenticated `POST /api/v1/scrapers/run`
- [x] Unit tests for parsers, parsing helpers, ingestion/dedupe

## How to Approve

Reply with: **`Approve Module 5`** (or note requested changes).  
After approval, Module 4 completion (Job REST CRUD) or Module 6 (AI Matching) can follow.
