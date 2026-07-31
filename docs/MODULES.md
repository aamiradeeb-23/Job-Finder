# Module Roadmap — Approval Gates

Build proceeds **one module at a time**. Each module is delivered for review; implementation of the next module starts only after explicit approval.

| # | Module | Deliverables | Status |
|---|--------|--------------|--------|
| **1** | **Foundation** | Folder structure, README, architecture diagram, Docker Compose skeleton, `.env.example`, `.gitignore`, module plan | **IN REVIEW** |
| 2 | Backend Core | FastAPI app factory, settings, logging, error handling, health, JWT auth skeleton, DB session | Pending |
| 3 | Database Schema | SQLAlchemy models, Alembic migrations, pgvector extension, seed profile | Pending |
| 4 | Job Domain API | Job CRUD, schemas, dedupe service, REST endpoints | Pending |
| 5 | Scrapers | Base scraper + Bayt, Naukrigulf, GulfTalent, Indeed, career-page adapters | Pending |
| 6 | AI Matching | LangChain, OpenAI/Ollama, embeddings, match score, explanations, gaps, cover letter | Pending |
| 7 | Scheduler | Daily scrape + rematch + analytics refresh | Pending |
| 8 | Analytics API | Top skills, hiring country, salary, skill gap, trends | Pending |
| 9 | Frontend | Auth, dashboard, jobs, match detail, analytics, modern UI | Pending |
| 10 | Tests & CI | Unit/integration tests, GitHub Actions | Pending |
| 11 | Kubernetes | Deployments, services, ingress, secrets, HPA | Pending |
| 12 | Terraform | VPC/network, DB, Redis, cluster (or equivalent cloud resources) | Pending |

## Module 1 Acceptance Criteria

- [x] Top-level folders: `backend/`, `frontend/`, `database/`, `infrastructure/`, `docs/`
- [x] Architecture documented with diagrams
- [x] Module roadmap with approval gates
- [x] Docker Compose skeleton for postgres (pgvector), redis, api, frontend, ollama
- [x] `.env.example` with all required knobs (no secrets)
- [x] Production `.gitignore`
- [x] README describes product, stack, how to run Module 1 skeleton

## How to Approve

Reply with: **`Approve Module 1`** (or note requested changes).  
After approval, Module 2 (Backend Core) begins.
