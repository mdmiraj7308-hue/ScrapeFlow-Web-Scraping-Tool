"""Workflow nodes — pure steps: parse, scrape, export."""

from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path

import httpx

from src.config.settings import settings
from src.core.exporter import ExportError, export_results
from src.core.parser import ParseError, parse_file, parse_url
from src.core.state import JobState, JobStatus, ScrapeStatus
from src.core.tools import scrape_url
from src.workflow.jobs import update_job


async def parse_input_node(
    state: JobState,
    *,
    url: str | None = None,
    file_path: Path | None = None,
) -> JobState:
    state.status = JobStatus.PARSING
    state.updated_at = datetime.utcnow()

    try:
        if url is not None:
            urls = parse_url(url)
        elif file_path is not None:
            urls = parse_file(file_path)
        else:
            raise ParseError("No URL or file provided.")

        state.urls = urls
        state.total_urls = len(urls)
        state.completed_urls = 0
        state.failed_urls = 0
    except ParseError as exc:
        state.status = JobStatus.FAILED
        state.error = str(exc)

    return state


async def scrape_batch_node(state: JobState) -> JobState:
    if state.status == JobStatus.FAILED:
        return state

    state.status = JobStatus.SCRAPING
    state.updated_at = datetime.utcnow()

    async with httpx.AsyncClient(
        timeout=settings.scrape_timeout_seconds,
        headers={"User-Agent": settings.scrape_user_agent},
        follow_redirects=True,
    ) as client:
        for index, target_url in enumerate(state.urls):
            if index > 0 and settings.scrape_rate_limit_seconds > 0:
                await asyncio.sleep(settings.scrape_rate_limit_seconds)

            result = await scrape_url(target_url, client=client)
            state.results.append(result)
            state.completed_urls += 1
            if result.status == ScrapeStatus.FAILED:
                state.failed_urls += 1
            state.updated_at = datetime.utcnow()
            await update_job(state)

    return state


async def export_results_node(state: JobState) -> JobState:
    if state.status == JobStatus.FAILED:
        return state

    state.status = JobStatus.EXPORTING
    state.updated_at = datetime.utcnow()

    try:
        export_path = export_results(
            state.results,
            state.export_format,
            settings.exports_dir,
            state.job_id,
        )
        state.export_path = str(export_path)
        state.status = JobStatus.COMPLETED
    except ExportError as exc:
        state.status = JobStatus.FAILED
        state.error = str(exc)

    state.updated_at = datetime.utcnow()
    return state
