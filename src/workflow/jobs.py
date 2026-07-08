"""SQLite job CRUD and progress updates."""

from __future__ import annotations

import json
from datetime import datetime

import aiosqlite

from src.config.settings import settings
from src.core.state import JobState, JobStatus, ScrapeResult, ScrapeStatus

_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS jobs (
    job_id TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    total_urls INTEGER NOT NULL DEFAULT 0,
    completed_urls INTEGER NOT NULL DEFAULT 0,
    failed_urls INTEGER NOT NULL DEFAULT 0,
    urls TEXT NOT NULL DEFAULT '[]',
    results TEXT NOT NULL DEFAULT '[]',
    export_format TEXT NOT NULL DEFAULT 'xlsx',
    export_path TEXT,
    error TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
)
"""


def _dt_to_str(value: datetime) -> str:
    return value.isoformat()


def _str_to_dt(value: str) -> datetime:
    return datetime.fromisoformat(value)


def _state_to_row(state: JobState) -> tuple:
    return (
        state.job_id,
        state.status.value,
        state.total_urls,
        state.completed_urls,
        state.failed_urls,
        json.dumps(state.urls),
        json.dumps([r.model_dump(mode="json") for r in state.results]),
        state.export_format,
        state.export_path,
        state.error,
        _dt_to_str(state.created_at),
        _dt_to_str(state.updated_at),
    )


def _row_to_state(row: aiosqlite.Row) -> JobState:
    results_raw = json.loads(row["results"])
    results = [ScrapeResult.model_validate(item) for item in results_raw]

    return JobState(
        job_id=row["job_id"],
        status=JobStatus(row["status"]),
        total_urls=row["total_urls"],
        completed_urls=row["completed_urls"],
        failed_urls=row["failed_urls"],
        urls=json.loads(row["urls"]),
        results=results,
        export_format=row["export_format"],
        export_path=row["export_path"],
        error=row["error"],
        created_at=_str_to_dt(row["created_at"]),
        updated_at=_str_to_dt(row["updated_at"]),
    )


async def init_db() -> None:
    """Create jobs table if it does not exist."""
    settings.database_path.parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(settings.database_path) as db:
        await db.execute(_CREATE_TABLE_SQL)
        await db.commit()


async def create_job(state: JobState) -> None:
    async with aiosqlite.connect(settings.database_path) as db:
        await db.execute(
            """
            INSERT INTO jobs (
                job_id, status, total_urls, completed_urls, failed_urls,
                urls, results, export_format, export_path, error,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            _state_to_row(state),
        )
        await db.commit()


async def update_job(state: JobState) -> None:
    state.updated_at = datetime.utcnow()
    async with aiosqlite.connect(settings.database_path) as db:
        await db.execute(
            """
            UPDATE jobs SET
                status = ?,
                total_urls = ?,
                completed_urls = ?,
                failed_urls = ?,
                urls = ?,
                results = ?,
                export_format = ?,
                export_path = ?,
                error = ?,
                updated_at = ?
            WHERE job_id = ?
            """,
            (
                state.status.value,
                state.total_urls,
                state.completed_urls,
                state.failed_urls,
                json.dumps(state.urls),
                json.dumps([r.model_dump(mode="json") for r in state.results]),
                state.export_format,
                state.export_path,
                state.error,
                _dt_to_str(state.updated_at),
                state.job_id,
            ),
        )
        await db.commit()


async def get_job(job_id: str) -> JobState | None:
    async with aiosqlite.connect(settings.database_path) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM jobs WHERE job_id = ?",
            (job_id,),
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        return _row_to_state(row)
