# Gulf SRE Job Intelligence

Production-grade AI application that finds Gulf-region SRE / Observability jobs matching a fixed candidate profile, ranks them automatically, and surfaces match explanations, skill gaps, resume tips, and cover letters.

> **Build mode:** One module at a time. See [`docs/MODULES.md`](docs/MODULES.md). Do not implement the next module until the current one is approved.

## What It Does

1. Collects jobs from Bayt, Naukrigulf, GulfTalent, Indeed, and company career pages  
2. Deduplicates and persists structured job records  
3. Extracts company, country, salary, skills, description, posted date  
4. Compares each job to the candidate resume / profile  
5. Produces a **match score** (e.g. 92%), explanation, missing skills, resume suggestions  
6. Generates a tailored cover letter  
7. Powers a daily dashboard and analytics (top skills, hiring country, salary, skill gaps, trends)

## Target Profile (seed)

| Area | Values |
|------|--------|
| Experience | 9+ years Observability Engineering |
| Stack | Dynatrace, Splunk Enterprise, Splunk Observability Cloud, AppDynamics, Grafana, Prometheus, OpenTelemetry, Linux, AWS, Terraform, Helm, Python |
| Practices | Incident Management, SRE, Monitoring, Production Support |
| Countries | UAE, Saudi Arabia, Qatar, Oman, Bahrain, Kuwait |
| Roles | Observability Engineer, SRE, Site Reliability Engineer, Platform Engineer, Cloud Operations Engineer, Monitoring Engineer, DevOps Engineer, Infrastructure Engineer |

## Stack

| Layer | Technology |
|-------|------------|
| Backend | Python, FastAPI, LangChain |
| Frontend | React (Vite) |
| Data | PostgreSQL + pgvector, Redis |
| AI | OpenAI API + Ollama |
| Jobs | Background scheduler |
| Ops | Docker, Docker Compose, Kubernetes, Terraform, GitHub Actions |

## Repository Layout

```
.
├── backend/                 # FastAPI application
│   ├── app/
│   │   ├── api/             # REST routers
│   │   ├── core/            # Config, security, logging
│   │   ├── models/          # SQLAlchemy models
│   │   ├── schemas/         # Pydantic schemas
│   │   ├── services/        # Business logic
│   │   ├── scrapers/        # Job source adapters
│   │   ├── ai/              # LangChain matching / generation
│   │   ├── tasks/           # Scheduler jobs
│   │   └── utils/
│   └── tests/
├── frontend/                # React UI
│   └── src/
│       ├── components/
│       ├── pages/
│       ├── hooks/
│       ├── services/
│       ├── types/
│       └── styles/
├── database/
│   └── migrations/          # Alembic SQL / versions
├── infrastructure/
│   ├── docker/
│   ├── kubernetes/
│   ├── terraform/
│   └── .github/workflows/   # CI/CD (Module 10)
├── docs/
│   ├── ARCHITECTURE.md
│   └── MODULES.md
├── docker-compose.yml
├── .env.example
└── README.md
```

## Architecture

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for component diagrams, data flow, and scoring model.

## Current Module

**Module 1 — Foundation** (awaiting approval)

Includes project skeleton, architecture docs, Docker Compose stubs, and environment template. Application runtime code lands in later modules.

## Quick Start (Module 1 skeleton)

```bash
cp .env.example .env
# Edit .env — set OPENAI_API_KEY if using OpenAI (optional until AI module)

docker compose config   # validate Compose file
docker compose up -d postgres redis
```

API, frontend, and Ollama services are declared but become fully operational in later modules.

## Environment

Copy `.env.example` → `.env`. Never commit real secrets.

## License

Private / proprietary unless otherwise stated.
