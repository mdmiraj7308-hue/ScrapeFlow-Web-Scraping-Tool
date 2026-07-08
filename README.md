# Web Scraping Tool

ChatDOC-inspired web app for scraping URLs from a single link or bulk file (CSV, XLSX, PDF) and exporting structured results to Excel or PDF.

## Local development

**Backend** (from project root):

```powershell
.\env\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app:app --reload --port 8000
```

**Frontend**:

```powershell
cd frontend
npm install
npm run dev
```

| Service | URL |
|---------|-----|
| React UI | http://localhost:5173 |
| FastAPI API | http://localhost:8000 |
| API docs | http://localhost:8000/docs |

## Production (Docker)

Build and run locally (simulates cloud):

```powershell
docker compose up --build
```

Open http://localhost:8000 — the API and UI are served from the same origin.

Smoke test:

```powershell
python tests/production_smoke_test.py http://localhost:8000
```

## Deploy to Render

1. Push this repo to GitHub.
2. In [Render Dashboard](https://dashboard.render.com/) → **New** → **Blueprint** → connect the repo.
3. Render reads `render.yaml` and creates the web service + persistent disk at `/data`.
4. After deploy, set `CORS_ORIGINS` to your live URL (e.g. `https://web-scraping-tool.onrender.com`).
5. Smoke test: `python tests/production_smoke_test.py https://your-app.onrender.com`

## Deploy to Fly.io

```powershell
fly auth login
fly launch --no-deploy
fly volumes create scrape_data --size 1 --region iad
fly secrets set CORS_ORIGINS=https://<your-app>.fly.dev
fly deploy
python tests/production_smoke_test.py https://<your-app>.fly.dev
```

## Environment variables

See `.env.example` for all options. Key production values:

| Variable | Production |
|----------|------------|
| `ENV` | `production` |
| `DATA_DIR` | `/data` |
| `CORS_ORIGINS` | Your public HTTPS URL |
| `PORT` | Set by platform (Render/Railway/Fly) |

## Project structure

```
app.py              # FastAPI entry (thin routes)
src/config/         # Settings from .env
src/core/           # Scraper, parser, exporter
src/workflow/       # Pipeline + job tracking
frontend/           # React + Vite UI
tests/              # Unit, integration, and smoke tests
```

## Tests

```powershell
# Unit tests (extraction logic)
python -m pytest tests/test_extraction.py -v

# Full local checklist (requires backend + frontend running)
python tests/local_checklist_test.py

# Production smoke test
python tests/production_smoke_test.py <BASE_URL>
```
