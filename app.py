"""FastAPI entry point — thin route layer; all logic lives in src/workflow."""

from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from src.config.settings import settings
from src.workflow import execute_job, get_job, init_db, start_job

settings.ensure_directories()

ALLOWED_EXPORT_FORMATS = frozenset({"xlsx", "pdf"})


def _validate_export_format(export_format: str) -> str:
    normalized = export_format.strip().lower()
    if normalized not in ALLOWED_EXPORT_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"export_format must be one of: {', '.join(sorted(ALLOWED_EXPORT_FORMATS))}",
        )
    return normalized


def _safe_upload_path(filename: str | None) -> Path:
    safe_name = Path(filename or "upload").name
    return settings.uploads_dir / f"{uuid.uuid4()}_{safe_name}"


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "app": settings.app_name}


@app.post("/api/scrape/url")
async def scrape_single_url(
    background_tasks: BackgroundTasks,
    url: str = Form(...),
    export_format: str = Form("xlsx"),
):
    export_format = _validate_export_format(export_format)
    job = await start_job(export_format=export_format)
    background_tasks.add_task(execute_job, job, url=url.strip())
    return job.to_public_dict()


@app.post("/api/scrape/file")
async def scrape_from_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    export_format: str = Form("xlsx"),
):
    export_format = _validate_export_format(export_format)
    upload_path = _safe_upload_path(file.filename)
    upload_path.write_bytes(await file.read())

    job = await start_job(export_format=export_format)
    background_tasks.add_task(execute_job, job, file_path=upload_path)
    return job.to_public_dict()


@app.get("/api/jobs/{job_id}")
async def get_job_status(job_id: str):
    job = await get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    return job.to_public_dict()


@app.get("/api/jobs/{job_id}/download")
async def download_export(job_id: str):
    job = await get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    if not job.export_path:
        raise HTTPException(status_code=404, detail="Export not ready.")

    export_file = Path(job.export_path)
    if not export_file.is_file():
        raise HTTPException(status_code=404, detail="Export file missing.")

    return FileResponse(
        path=export_file,
        filename=export_file.name,
        media_type="application/octet-stream",
    )


if settings.serve_static:
    static_dir = settings.static_dir.resolve()
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host=settings.host, port=settings.port, reload=settings.debug)
