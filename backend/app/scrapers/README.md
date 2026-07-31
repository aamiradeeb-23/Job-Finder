# Job Scrapers

Collects Gulf-region SRE / Observability roles from:

| Source | Module | Engine |
|--------|--------|--------|
| Bayt | `bayt.py` | Playwright |
| Naukrigulf | `naukrigulf.py` | Playwright |
| GulfTalent | `gulftalent.py` | Playwright |
| Indeed (GCC domains) | `indeed.py` | Playwright |
| Company career pages | `careers.py` + `career_targets.json` | Playwright |

## Pipeline

```
Sources → NormalizedJobDTO → DedupeService → JobIngestionService → PostgreSQL
```

### Duplicate detection

1. `source + external_id`
2. Content fingerprint: `sha256(title|company|country)` (cross-source)
3. In-batch fingerprint collisions

Duplicates with new details are **updated**; identical batch repeats are **skipped**.

## Run

```bash
# Install browsers once
playwright install chromium

# Scrape + persist
cd backend
python -m app.scripts.run_scrapers

# One source only
python -m app.scripts.run_scrapers --source bayt --source indeed

# Scrape without DB writes
python -m app.scripts.run_scrapers --no-persist
```

### API

```bash
curl -X POST http://localhost:8000/api/v1/scrapers/run \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"sources":["bayt","indeed"],"persist":true}'
```

## Config

See `.env.example` (`SCRAPER_*` flags, rate limit, max pages/jobs).

Career targets: `app/scrapers/career_targets.json`.

## Notes

- Board HTML changes frequently; parsers use resilient CSS + JSON-LD fallbacks.
- Respect rate limits and site terms of use.
- Live scrapes may return empty if a board blocks automation; parsers are covered by unit tests with fixture HTML.
