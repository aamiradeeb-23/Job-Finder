# AI Resume Optimizer

Hybrid ATS + LLM resume optimization for Gulf SRE / Observability roles.

## Features

| Feature | Endpoint | Notes |
|---------|----------|-------|
| ATS score | `POST /api/v1/resume/ats-score` | Deterministic (always available) |
| Missing keywords | included in ATS + optimize | Bank + JD frequency extraction |
| Skill recommendations | included in ATS + optimize | Priority-ranked gaps |
| Tailored resume | `POST /api/v1/resume/optimize` | LangChain OpenAI/Ollama |
| Cover letter | `POST /api/v1/resume/cover-letter` | LangChain OpenAI/Ollama |

Set `"use_llm": false` for offline/deterministic mode (no API key required).

## Providers

```env
LLM_PROVIDER=openai   # or ollama
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2
```

## Example

```bash
curl -X POST http://localhost:8000/api/v1/resume/optimize \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "resume_text": "...",
    "job_title": "Observability Engineer",
    "company": "Emirates NBD",
    "job_description": "...",
    "use_llm": true
  }'
```

Or pass `"job_id": "<uuid>"` to optimize against a scraped/stored job.
