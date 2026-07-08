# ScrapeFlow — Web Scraping Tool

A full-stack web application that turns URLs into structured, exportable data. Paste a single link or upload a bulk file (CSV, Excel, PDF), and get back titles, descriptions, contact info, social links, and page content — delivered as an Excel or PDF report.

Built for researchers, marketers, and anyone who needs clean web data without writing scraper scripts.

---

## What It Does

1. **Input** — Provide one URL or upload a file containing many URLs.
2. **Scrape** — The backend fetches each page, extracts structured fields, and tracks progress in real time.
3. **Export** — Download a formatted `.xlsx` or `.pdf` report when the job completes.

Each scrape job runs asynchronously in the background. The UI polls for live status updates so you can watch results appear row by row.

---

## Features

| Feature | Description |
|---------|-------------|
| **Single URL scrape** | Paste any link and scrape it instantly |
| **Bulk file upload** | Upload CSV, Excel (`.xlsx`), or PDF files with hundreds of URLs |
| **Smart parsing** | Auto-detects URL columns in spreadsheets; extracts links from PDF text |
| **Rich extraction** | Title, meta description, emails, phone numbers, social profiles, and main page text |
| **Social link detection** | LinkedIn, Twitter/X, GitHub, Instagram, WhatsApp, and 10+ other platforms |
| **Live progress tracking** | Real-time job status, progress ring, and per-URL result table |
| **Dual export formats** | Download results as Excel (`.xlsx`) or PDF |
| **Failure isolation** | A failed URL does not stop the rest of the batch |
| **Persistent jobs** | Job state stored in SQLite — survives server restarts |
| **Rate limiting** | Configurable delay between requests to respect target sites |

---

## Tech Stack

### Backend

| Technology | Why |
|------------|-----|
| **Python 3.12** | Mature ecosystem for scraping and data processing |
| **FastAPI** | Async API with automatic OpenAPI docs and type validation |
| **httpx** | Async HTTP client for concurrent page fetching |
| **BeautifulSoup + lxml** | HTML parsing for metadata and link extraction |
| **trafilatura** | Clean main-text extraction from noisy page content |
| **pandas + openpyxl** | Spreadsheet parsing and Excel export |
| **pdfplumber + ReportLab** | PDF input parsing and PDF report generation |
| **aiosqlite** | Async SQLite for job persistence without extra infrastructure |
| **Pydantic Settings** | Typed configuration from environment variables |

### Frontend

| Technology | Why |
|------------|-----|
| **React 19 + TypeScript** | Component-based UI with type safety |
| **Vite** | Fast dev server and optimized production builds |
| **Tailwind CSS v4** | Utility-first styling with minimal CSS overhead |
| **Framer Motion** | Smooth animations for progress and transitions |
| **TanStack Table** | Sortable, responsive results table |
| **Axios** | HTTP client for API communication |
| **react-dropzone** | Drag-and-drop file upload |

### DevOps

| Technology | Why |
|------------|-----|
| **Docker** | Multi-stage build — compiles frontend, ships single production image |
| **docker-compose** | One-command local production simulation |
| **Render / Fly.io** | Cloud deployment with persistent disk for uploads and exports |

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      React Frontend                         │
│  UploadZone → WorkflowSteps → JobProgress → ResultsTable    │
│                    (polls every 1.5s)                       │
└──────────────────────────┬──────────────────────────────────┘
                           │ REST API
┌──────────────────────────▼──────────────────────────────────┐
│                   FastAPI (app.py)                          │
│  POST /api/scrape/url   POST /api/scrape/file               │
│  GET  /api/jobs/{id}    GET  /api/jobs/{id}/download        │
└──────────────────────────┬──────────────────────────────────┘
                           │ Background task
┌──────────────────────────▼──────────────────────────────────┐
│                  Workflow Pipeline                          │
│                                                             │
│   parse_input_node  →  scrape_batch_node  →  export_node    │
│   (CSV/XLSX/PDF)       (httpx + BS4)         (xlsx/pdf)    │
└──────────────────────────┬──────────────────────────────────┘
                           │
          ┌────────────────┼────────────────┐
          ▼                ▼                ▼
     SQLite DB        /data/uploads     /data/exports
    (job state)       (uploaded files)  (report files)
```

### Request Flow

```mermaid
sequenceDiagram
    participant UI as React UI
    participant API as FastAPI
    participant WF as Workflow Pipeline
    participant DB as SQLite
    participant Web as Target Websites

    UI->>API: POST /api/scrape/url or /file
    API->>DB: Create job (pending)
    API-->>UI: job_id
    API->>WF: execute_job (background)

    loop Poll every 1.5s
        UI->>API: GET /api/jobs/{id}
        API->>DB: Read job state
        API-->>UI: status + results
    end

    WF->>WF: Parse input → extract URL list
    loop For each URL
        WF->>Web: HTTP GET
        Web-->>WF: HTML
        WF->>DB: Update progress
    end
    WF->>WF: Export to xlsx or pdf
    WF->>DB: Mark completed

    UI->>API: GET /api/jobs/{id}/download
    API-->>UI: Report file
```

### Project Structure

```
app.py                  # FastAPI routes (thin layer)
src/
├── config/settings.py  # Environment-based configuration
├── core/
│   ├── parser.py       # CSV / XLSX / PDF → URL list
│   ├── tools.py        # HTTP fetch + field extraction
│   ├── exporter.py     # Results → Excel / PDF
│   └── state.py        # Job and result data models
└── workflow/
    ├── pipeline.py     # Orchestrates parse → scrape → export
    ├── nodes.py        # Individual pipeline steps
    └── jobs.py         # SQLite job CRUD
frontend/               # React + Vite SPA
tests/                  # Unit, integration, and smoke tests
```

---

## Getting Started

### Prerequisites

- Python 3.12+
- Node.js 20+
- (Optional) Docker for production simulation

### 1. Clone the repository

```powershell
git clone https://github.com/YOUR_USERNAME/Web-scraping.git
cd Web-scraping
```

### 2. Configure environment

```powershell
copy .env.example .env
```

Edit `.env` if needed — defaults work for local development.

### 3. Start the backend

```powershell
python -m venv env
.\env\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app:app --reload --port 8000
```

### 4. Start the frontend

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

### 5. Run with Docker (production mode)

```powershell
docker compose up --build
```

Open http://localhost:8000 — API and UI served from the same origin.

---

## How to Use

1. Open the UI at http://localhost:5173 (dev) or http://localhost:8000 (Docker).
2. Choose **Single URL** or **Bulk File** mode.
3. Paste a URL or drag-and-drop a `.csv`, `.xlsx`, or `.pdf` file.
4. Select export format: **Excel** or **PDF**.
5. Click **Start Scraping** and watch live progress.
6. When complete, click **Download** to get your report.

### Supported file formats

| Format | How URLs are found |
|--------|--------------------|
| `.csv` | Looks for a column named `url`, `link`, `website`, etc. |
| `.xlsx` | Same column detection as CSV |
| `.pdf` | Regex extraction of `http://` and `https://` links from text |

### Extracted fields

- Page title and meta description
- Email addresses
- Phone numbers (with false-positive filtering)
- Social media profile links (LinkedIn, GitHub, Twitter, etc.)
- Main page text content
- Per-URL status and error messages

---

## Deploy to Production

### Render (recommended)

1. Push this repo to GitHub.
2. In [Render Dashboard](https://dashboard.render.com/) → **New** → **Blueprint** → connect the repo.
3. Render reads `render.yaml` and creates the web service + persistent disk at `/data`.
4. Set `CORS_ORIGINS` to your live URL (e.g. `https://web-scraping-tool.onrender.com`).
5. Smoke test: `python tests/production_smoke_test.py https://your-app.onrender.com`

### Fly.io

```powershell
fly auth login
fly launch --no-deploy
fly volumes create scrape_data --size 1 --region iad
fly secrets set CORS_ORIGINS=https://<your-app>.fly.dev
fly deploy
python tests/production_smoke_test.py https://<your-app>.fly.dev
```

### Environment variables

See `.env.example` for all options.

| Variable | Local | Production |
|----------|-------|------------|
| `ENV` | `development` | `production` |
| `DATA_DIR` | `./data` | `/data` |
| `CORS_ORIGINS` | `http://localhost:5173` | Your public HTTPS URL |
| `PORT` | `8000` | Set by platform |
| `MAX_URLS_PER_JOB` | `500` | Adjust as needed |
| `SCRAPE_RATE_LIMIT_SECONDS` | `1.0` | Delay between requests |

---

## Tests

```powershell
# Unit tests (extraction logic)
python -m pytest tests/test_extraction.py -v

# Full local checklist (requires backend + frontend running)
python tests/local_checklist_test.py

# Production smoke test
python tests/production_smoke_test.py <BASE_URL>
```

---

## Usage Notice

This tool is intended for **educational and legitimate business use**. Always respect website terms of service and `robots.txt`. Use rate limiting and do not scrape sites that prohibit automated access.

## License

Released under the MIT License.

## Author

**Md Miraj Islam** — [GitHub](https://github.com/mdmiraj7308-hue) · [LinkedIn](https://linkedin.com/in/mdmirajislam/)
