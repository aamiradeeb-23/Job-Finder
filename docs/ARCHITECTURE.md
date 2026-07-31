# Architecture — Gulf SRE Job Intelligence

## System Overview

Gulf SRE Job Intelligence is a production-grade job intelligence platform that collects Gulf-region SRE/Observability roles, deduplicates them, extracts structured fields, and ranks them against a fixed candidate profile using LLM + vector similarity.

```mermaid
flowchart TB
    subgraph Clients
        UI[React Frontend]
    end

    subgraph Edge
        GW[API Gateway / Nginx]
    end

    subgraph Backend["Backend (FastAPI)"]
        API[REST API + JWT Auth]
        SVC[Domain Services]
        AI[AI Layer<br/>LangChain]
        SCR[Scrapers]
        SCH[APScheduler / Celery Beat]
    end

    subgraph Data
        PG[(PostgreSQL + pgvector)]
        RD[(Redis)]
    end

    subgraph LLM["LLM Providers"]
        OAI[OpenAI API]
        OLL[Ollama Local]
    end

    subgraph Sources["Job Sources"]
        BAYT[Bayt]
        NG[Naukrigulf]
        GT[GulfTalent]
        IND[Indeed]
        CORP[Company Career Pages]
    end

    UI --> GW --> API
    API --> SVC
    SVC --> PG
    SVC --> RD
    SVC --> AI
    AI --> OAI
    AI --> OLL
    SCH --> SCR
    SCR --> Sources
    SCR --> SVC
    AI --> PG
```

## Component Responsibilities

| Layer | Responsibility |
|-------|----------------|
| **Frontend** | Dashboard, job list/detail, match explanations, cover letter UI, analytics charts |
| **API** | JWT auth, REST resources, request validation, error envelopes, structured logging |
| **Services** | Job CRUD, dedupe, matching orchestration, analytics aggregations |
| **Scrapers** | Source adapters with rate limits, retries, normalized job DTOs |
| **AI** | Skill extraction, match scoring, explanations, resume tips, cover letters, embeddings |
| **Scheduler** | Daily scrape + rematch + analytics refresh |
| **PostgreSQL** | Jobs, matches, users, analytics facts; pgvector for semantic search |
| **Redis** | Cache, rate limiting, task broker / locks |

## Data Flow — Daily Pipeline

```mermaid
sequenceDiagram
    participant S as Scheduler
    participant Sc as Scrapers
    participant Sv as Job Service
    participant DB as PostgreSQL
    participant AI as AI Layer
    participant R as Redis

    S->>Sc: Trigger daily scrape
    Sc->>Sc: Fetch Bayt / Naukrigulf / GulfTalent / Indeed / Careers
    Sc->>Sv: Normalized JobDTO[]
    Sv->>DB: Upsert + fingerprint dedupe
    Sv->>AI: Extract fields + embed description
    AI->>DB: Store skills, salary, country, embedding
    Sv->>AI: Score vs profile resume
    AI->>DB: Match score, reasons, gaps, suggestions
    Sv->>R: Invalidate dashboard cache
    S->>Sv: Refresh analytics snapshots
```

## Match Scoring Model

```
Match Score (0–100) =
  0.40 × Semantic similarity (resume ↔ job description via pgvector)
+ 0.35 × Skill overlap (profile skills ∩ job skills)
+ 0.15 × Role/title fit
+ 0.10 × Location fit (target GCC countries)
```

Weights are configurable via environment / settings. LLM generates human-readable **why**, **missing skills**, **resume improvements**, and **cover letter** after the numeric score is computed.

## Candidate Profile (v1 seed)

Fixed profile used for ranking (editable later via API):

- **Experience:** 9+ years Observability Engineering
- **Skills:** Dynatrace, Splunk Enterprise, Splunk Observability Cloud, AppDynamics, Grafana, Prometheus, OpenTelemetry, Linux, AWS, Terraform, Helm, Python, Incident Management, SRE, Monitoring, Production Support
- **Target countries:** UAE, Saudi Arabia, Qatar, Oman, Bahrain, Kuwait
- **Target roles:** Observability Engineer, SRE, Site Reliability Engineer, Platform Engineer, Cloud Operations Engineer, Monitoring Engineer, DevOps Engineer, Infrastructure Engineer

## Security & Ops

- JWT bearer auth on all non-health endpoints
- Secrets via env / K8s secrets / Terraform variables — never committed
- Structured JSON logging with request correlation IDs
- Centralized exception handlers → consistent error envelope
- Health / readiness probes for K8s
- CI: lint + unit tests on PR; CD: image build + deploy (later modules)

## Deployment Topologies

| Environment | Stack |
|-------------|-------|
| Local | Docker Compose (API, Frontend, Postgres+pgvector, Redis, Ollama optional) |
| Staging / Prod | Kubernetes (manifests) + Terraform (cloud infra) |

## Technology Choices

| Concern | Choice | Rationale |
|---------|--------|-----------|
| API | FastAPI | Async, typed, OpenAPI-first |
| ORM | SQLAlchemy 2.x + Alembic | Mature migrations, pgvector support |
| Vectors | pgvector | Keep embeddings next to relational data |
| Cache / broker | Redis | Dashboard cache + scheduler locks |
| AI | LangChain + OpenAI / Ollama | Provider-swappable LLM + embeddings |
| Frontend | React + Vite | Fast DX, modern UI |
| Scheduler | APScheduler (MVP) → Celery optional | Simple daily jobs without heavy infra |
| Tests | pytest + httpx | FastAPI-native testing |
| CI | GitHub Actions | Lint, test, build |
| IaC | Terraform + K8s YAML | Reproducible Gulf/cloud deploy |
