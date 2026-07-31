# Module Roadmap — Approval Gates

Build proceeds **one module at a time**. Each module is delivered for review; implementation of the next module starts only after explicit approval.

| # | Module | Deliverables | Status |
|---|--------|--------------|--------|
| 1 | Foundation | Folder structure, README, architecture, Compose skeleton | **APPROVED** |
| 2 | Backend Core | FastAPI, JWT, logging, errors, health, Dockerfile, tests | **APPROVED** |
| 3 | Database Schema | SQLAlchemy 2 models, Alembic, pgvector, repos, seed, tests | **APPROVED** |
| 4 | Job Domain API | Job CRUD REST | Pending / partial |
| 5 | Scrapers | Playwright scrapers, dedupe, PostgreSQL ingest | **APPROVED** |
| **6** | **AI Resume Optimizer** | ATS score, missing keywords, tailored resume, cover letter, skills | **IN REVIEW** |
| 7 | Scheduler | Daily scrape + rematch + analytics refresh | Pending |
| 8 | Analytics API | Top skills, hiring country, salary, skill gap, trends | Pending |
| 9 | Frontend | Auth, dashboard, jobs, match detail, analytics, modern UI | Pending |
| 10 | Tests & CI | Expanded integration tests, GitHub Actions | Pending |
| 11 | Kubernetes | Deployments, services, ingress, secrets, HPA | Pending |
| 12 | Terraform | VPC/network, DB, Redis, cluster | Pending |

## Module 6 Acceptance Criteria

- [x] ATS score with transparent breakdown
- [x] Missing keywords extraction
- [x] Skill recommendations (priority-ranked)
- [x] Tailored resume generation (LangChain OpenAI/Ollama + deterministic fallback)
- [x] Cover letter generation
- [x] REST APIs under `/api/v1/resume/*`
- [x] Unit + API tests

## How to Approve

Reply with: **`Approve Module 6`** (or note requested changes).
