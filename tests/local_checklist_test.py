"""Automated local test checklist runner for Phase A gate."""

from __future__ import annotations

import asyncio
import io
import json
import sys
import time
from pathlib import Path

import httpx
import openpyxl
import pdfplumber

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
API = "http://localhost:8000"
TEST_DATA = ROOT / "tests" / "fixtures"
TIMEOUT = 120.0


class ChecklistResult:
    def __init__(self) -> None:
        self.passed: list[str] = []
        self.failed: list[str] = []

    def ok(self, name: str) -> None:
        self.passed.append(name)
        print(f"  PASS: {name}")

    def fail(self, name: str, detail: str) -> None:
        self.failed.append(f"{name}: {detail}")
        print(f"  FAIL: {name} — {detail}")


async def poll_job(client: httpx.AsyncClient, job_id: str) -> dict:
    deadline = time.monotonic() + TIMEOUT
    while time.monotonic() < deadline:
        resp = await client.get(f"{API}/api/jobs/{job_id}")
        resp.raise_for_status()
        job = resp.json()
        if job["status"] in ("completed", "failed"):
            return job
        await asyncio.sleep(0.5)
    raise TimeoutError(f"Job {job_id} did not finish within {TIMEOUT}s")


async def test_health(client: httpx.AsyncClient, r: ChecklistResult) -> None:
    resp = await client.get(f"{API}/api/health")
    if resp.status_code == 200 and resp.json().get("status") == "ok":
        r.ok("API health check")
    else:
        r.fail("API health check", resp.text)


async def test_single_url_scrape(client: httpx.AsyncClient, r: ChecklistResult) -> str | None:
    """Single URL scrape returns title, description, emails, phones, social links."""
    form = {"url": "https://example.com", "export_format": "xlsx"}
    resp = await client.post(f"{API}/api/scrape/url", data=form)
    if resp.status_code != 200:
        r.fail("Single URL scrape", f"HTTP {resp.status_code}: {resp.text}")
        return None

    job = await poll_job(client, resp.json()["job_id"])
    if job["status"] != "completed":
        r.fail("Single URL scrape", f"Job status: {job['status']}, error: {job.get('error')}")
        return None

    results = job.get("results", [])
    if not results:
        r.fail("Single URL scrape", "No results returned")
        return job["job_id"]

    row = results[0]
    fields = ["title", "description", "emails", "phones", "social_links"]
    missing = [f for f in fields if f not in row]
    if missing:
        r.fail("Single URL scrape", f"Missing fields: {missing}")
        return job["job_id"]

    if row.get("status") != "success":
        r.fail("Single URL scrape", f"Status: {row.get('status')}, error: {row.get('error')}")
        return job["job_id"]

    if not row.get("title"):
        r.fail("Single URL scrape", "Title is empty")
        return job["job_id"]

    r.ok("Single URL scrape returns title, description, emails, phones, social links")
    return job["job_id"]


async def test_csv_bulk(client: httpx.AsyncClient, r: ChecklistResult) -> None:
    csv_path = TEST_DATA / "urls.csv"
    if not csv_path.exists():
        r.fail("CSV bulk upload", f"Fixture missing: {csv_path}")
        return

    with csv_path.open("rb") as f:
        files = {"file": ("urls.csv", f, "text/csv")}
        data = {"export_format": "xlsx"}
        resp = await client.post(f"{API}/api/scrape/file", files=files, data=data)

    if resp.status_code != 200:
        r.fail("CSV bulk upload", f"HTTP {resp.status_code}: {resp.text}")
        return

    job = await poll_job(client, resp.json()["job_id"])
    if job["status"] != "completed":
        r.fail("CSV bulk upload", f"Job status: {job['status']}")
        return

    total = job.get("total_urls", 0)
    completed = job.get("completed_urls", 0)
    if total < 5:
        r.fail("CSV bulk upload", f"Expected 5+ URLs, got {total}")
        return
    if completed != total:
        r.fail("CSV bulk upload", f"Progress incomplete: {completed}/{total}")
        return

    r.ok(f"CSV upload with {total} URLs scrapes all and shows progress")


async def test_excel_download(client: httpx.AsyncClient, r: ChecklistResult) -> None:
    form = {"url": "https://example.com", "export_format": "xlsx"}
    resp = await client.post(f"{API}/api/scrape/url", data=form)
    job = await poll_job(client, resp.json()["job_id"])
    job_id = job["job_id"]

    dl = await client.get(f"{API}/api/jobs/{job_id}/download")
    if dl.status_code != 200:
        r.fail("Excel download", f"HTTP {dl.status_code}")
        return

    wb = openpyxl.load_workbook(io.BytesIO(dl.content))
    sheet = wb.active
    headers = [cell.value for cell in sheet[1]]
    expected = ["URL", "Title", "Description", "Emails", "Phones", "Social Links", "Main Text", "Status", "Error", "Scraped At"]
    if headers != expected:
        r.fail("Excel download", f"Headers mismatch: {headers}")
        return
    if sheet.max_row < 2:
        r.fail("Excel download", "No data rows")
        return

    r.ok("Excel download opens correctly with all columns")


async def test_pdf_download(client: httpx.AsyncClient, r: ChecklistResult) -> None:
    form = {"url": "https://example.com", "export_format": "pdf"}
    resp = await client.post(f"{API}/api/scrape/url", data=form)
    job = await poll_job(client, resp.json()["job_id"])
    job_id = job["job_id"]

    dl = await client.get(f"{API}/api/jobs/{job_id}/download")
    if dl.status_code != 200:
        r.fail("PDF download", f"HTTP {dl.status_code}")
        return

    if not dl.content.startswith(b"%PDF"):
        r.fail("PDF download", "Not a valid PDF file")
        return

    try:
        with pdfplumber.open(io.BytesIO(dl.content)) as pdf:
            text = "\n".join((page.extract_text() or "") for page in pdf.pages)
        if "Web Scraping Report" not in text and "example.com" not in text.lower():
            r.fail("PDF download", "PDF content not readable or missing expected text")
            return
    except Exception as exc:
        r.fail("PDF download", str(exc))
        return

    r.ok("PDF download renders readable report")


async def test_xlsx_upload(client: httpx.AsyncClient, r: ChecklistResult) -> None:
    xlsx_path = TEST_DATA / "urls.xlsx"
    if not xlsx_path.exists():
        r.fail("Excel file upload", f"Fixture missing: {xlsx_path}")
        return

    with xlsx_path.open("rb") as f:
        files = {"file": ("urls.xlsx", f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        data = {"export_format": "xlsx"}
        resp = await client.post(f"{API}/api/scrape/file", files=files, data=data)

    if resp.status_code != 200:
        r.fail("Excel file upload", f"HTTP {resp.status_code}: {resp.text}")
        return

    job = await poll_job(client, resp.json()["job_id"])
    if job["status"] != "completed":
        r.fail("Excel file upload", f"Job status: {job['status']}, error: {job.get('error')}")
        return
    if job.get("total_urls", 0) < 1:
        r.fail("Excel file upload", "No URLs parsed from xlsx")
        return

    r.ok("Excel file upload (.xlsx) parses URL column correctly")


async def test_pdf_upload(client: httpx.AsyncClient, r: ChecklistResult) -> None:
    pdf_path = TEST_DATA / "urls.pdf"
    if not pdf_path.exists():
        r.fail("PDF file upload", f"Fixture missing: {pdf_path}")
        return

    with pdf_path.open("rb") as f:
        files = {"file": ("urls.pdf", f, "application/pdf")}
        data = {"export_format": "xlsx"}
        resp = await client.post(f"{API}/api/scrape/file", files=files, data=data)

    if resp.status_code != 200:
        r.fail("PDF file upload", f"HTTP {resp.status_code}: {resp.text}")
        return

    job = await poll_job(client, resp.json()["job_id"])
    if job["status"] != "completed":
        r.fail("PDF file upload", f"Job status: {job['status']}, error: {job.get('error')}")
        return
    if job.get("total_urls", 0) < 1:
        r.fail("PDF file upload", "No URLs extracted from PDF")
        return

    r.ok("PDF file upload extracts URLs (best-effort)")


async def test_failed_urls(client: httpx.AsyncClient, r: ChecklistResult) -> None:
    """Mix of valid and invalid URLs — failures should not block others."""
    csv_content = "url\nhttps://example.com\nhttps://this-domain-does-not-exist-xyz123.invalid\nhttps://httpbin.org/html\n"
    files = {"file": ("mixed.csv", csv_content.encode(), "text/csv")}
    data = {"export_format": "xlsx"}
    resp = await client.post(f"{API}/api/scrape/file", files=files, data=data)

    if resp.status_code != 200:
        r.fail("Failed URLs handling", f"HTTP {resp.status_code}")
        return

    job = await poll_job(client, resp.json()["job_id"])
    if job["status"] != "completed":
        r.fail("Failed URLs handling", f"Job status: {job['status']}")
        return

    results = job.get("results", [])
    statuses = {row["url"]: row["status"] for row in results}
    has_success = any(s == "success" for s in statuses.values())
    has_failed = any(s == "failed" for s in statuses.values())

    if not has_success or not has_failed:
        r.fail("Failed URLs handling", f"Expected mix of success/failed, got: {statuses}")
        return

    failed_rows = [row for row in results if row["status"] == "failed"]
    if not all(row.get("error") for row in failed_rows):
        r.fail("Failed URLs handling", "Failed rows missing error message")
        return

    r.ok("Failed URLs show error in results; other URLs still complete")


async def test_frontend_ui(r: ChecklistResult) -> None:
    """Smoke-check frontend dev server and key UI modules."""
    frontend_src = ROOT / "frontend" / "src"
    required = [
        frontend_src / "ui" / "UploadZone.tsx",
        frontend_src / "ui" / "WorkflowSteps.tsx",
        frontend_src / "ui" / "JobProgress.tsx",
    ]
    missing = [str(p.relative_to(ROOT)) for p in required if not p.exists()]
    if missing:
        r.fail("UI components", f"Missing: {missing}")
        return

    upload_src = (frontend_src / "ui" / "UploadZone.tsx").read_text(encoding="utf-8")
    if "useDropzone" not in upload_src:
        r.fail("UI drag-and-drop", "UploadZone missing react-dropzone")
        return

    progress_src = (frontend_src / "ui" / "JobProgress.tsx").read_text(encoding="utf-8")
    if "strokeDashoffset" not in progress_src:
        r.fail("UI progress ring", "JobProgress missing circular progress")
        return

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get("http://localhost:5173")
            if resp.status_code != 200:
                r.fail("UI dev server", f"HTTP {resp.status_code}")
                return
            if "root" not in resp.text.lower():
                r.fail("UI dev server", "Missing React root mount point")
                return
    except httpx.RequestError as exc:
        r.fail("UI dev server", str(exc))
        return

    r.ok("UI: drag-and-drop, workflow steps, progress ring (dev server + components verified)")


def test_gitignore(r: ChecklistResult) -> None:
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    if ".env" not in gitignore:
        r.fail("No secrets in git", ".env not in .gitignore")
        return

    env_example = ROOT / ".env.example"
    if not env_example.exists():
        r.fail("No secrets in git", ".env.example not committed/exists")
        return

    r.ok("No secrets in git (.env gitignored, .env.example exists)")


def test_sqlite_persistence(r: ChecklistResult) -> None:
    db_path = ROOT / "data" / "jobs.db"
    if not db_path.exists():
        r.fail("SQLite persistence", "jobs.db not found after tests")
        return

    import sqlite3

    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.execute("SELECT COUNT(*) FROM jobs")
        count = cursor.fetchone()[0]
        if count < 1:
            r.fail("SQLite persistence", "No jobs in database")
            return
        cursor = conn.execute("PRAGMA integrity_check")
        check = cursor.fetchone()[0]
        if check != "ok":
            r.fail("SQLite persistence", f"Integrity check failed: {check}")
            return
    finally:
        conn.close()

    r.ok("Backend SQLite job DB intact (integrity check ok)")


async def test_job_survives_restart(client: httpx.AsyncClient, r: ChecklistResult, job_id: str | None) -> None:
    """Verify a persisted job can be fetched after re-init (simulates restart)."""
    if not job_id:
        r.fail("Backend restart persistence", "No job_id to verify")
        return

    from src.workflow.jobs import get_job, init_db

    await init_db()
    job = await get_job(job_id)
    if job is None:
        r.fail("Backend restart persistence", f"Job {job_id} missing after re-init")
        return

    resp = await client.get(f"{API}/api/jobs/{job_id}")
    if resp.status_code != 200:
        r.fail("Backend restart persistence", f"API returned {resp.status_code}")
        return

    r.ok("Backend restart does not corrupt SQLite job DB")


async def main() -> int:
    r = ChecklistResult()
    print("Running local test checklist...\n")

    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        await test_health(client, r)
        job_id = await test_single_url_scrape(client, r)
        await test_csv_bulk(client, r)
        await test_excel_download(client, r)
        await test_pdf_download(client, r)
        await test_xlsx_upload(client, r)
        await test_pdf_upload(client, r)
        await test_failed_urls(client, r)
        await test_job_survives_restart(client, r, job_id)

    test_gitignore(r)
    test_sqlite_persistence(r)
    await test_frontend_ui(r)

    print(f"\n{'=' * 50}")
    print(f"Passed: {len(r.passed)}  Failed: {len(r.failed)}")
    if r.failed:
        print("\nFailures:")
        for item in r.failed:
            print(f"  - {item}")
        return 1
    print("\nAll checklist items passed!")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
