"""Orchestrates parse → scrape → export and updates job progress."""

from __future__ import annotations

import uuid
from pathlib import Path

from src.core.state import JobState, JobStatus
from src.workflow.jobs import create_job, update_job
from src.workflow.nodes import export_results_node, parse_input_node, scrape_batch_node


async def _execute_pipeline(
    state: JobState,
    *,
    url: str | None = None,
    file_path: Path | None = None,
) -> JobState:
    state = await parse_input_node(state, url=url, file_path=file_path)
    await update_job(state)
    if state.status == JobStatus.FAILED:
        return state

    state = await scrape_batch_node(state)
    await update_job(state)

    state = await export_results_node(state)
    await update_job(state)
    return state


async def start_job(*, export_format: str = "xlsx") -> JobState:
    """Create a pending job record and return immediately for polling."""
    state = JobState(
        job_id=str(uuid.uuid4()),
        export_format=export_format,
        status=JobStatus.PENDING,
    )
    await create_job(state)
    return state


async def execute_job(
    state: JobState,
    *,
    url: str | None = None,
    file_path: Path | None = None,
) -> JobState:
    if url and file_path:
        raise ValueError("Provide either url or file_path, not both.")
    if not url and not file_path:
        raise ValueError("Either url or file_path is required.")
    return await _execute_pipeline(state, url=url, file_path=file_path)


async def run_job(
    *,
    url: str | None = None,
    file_path: Path | None = None,
    export_format: str = "xlsx",
) -> JobState:
    if url and file_path:
        raise ValueError("Provide either url or file_path, not both.")
    if not url and not file_path:
        raise ValueError("Either url or file_path is required.")

    state = await start_job(export_format=export_format)
    return await execute_job(state, url=url, file_path=file_path)
