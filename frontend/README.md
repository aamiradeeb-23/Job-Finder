# Frontend — Gulf SRE Job Intelligence

React + Vite dashboard for live Gulf jobs, AI match scores, analytics, and application tracking.

## Screens

- **Live Jobs** — ranked list, country / search / min-match filters, save & apply
- **Analytics** — salary charts, hiring trends, skill gaps, top skills/countries
- **Recruiters** — hiring companies
- **Saved / Applied** — wishlist and application tracker

## Run

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open http://localhost:5173 — login with `ADMIN_EMAIL` / `ADMIN_PASSWORD` from backend `.env`.

Backend must be running on `VITE_API_BASE_URL` (default `http://localhost:8000`).
