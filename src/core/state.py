from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class JobStatus(str, Enum):
    PENDING = "pending"
    PARSING = "parsing"
    SCRAPING = "scraping"
    EXPORTING = "exporting"
    COMPLETED = "completed"
    FAILED = "failed"


class ScrapeStatus(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"


class ScrapeResult(BaseModel):
    url: str
    title: str | None = None
    description: str | None = None
    emails: list[str] = Field(default_factory=list)
    phones: list[str] = Field(default_factory=list)
    social_links: dict[str, list[str]] = Field(default_factory=dict)
    main_text: str | None = None
    status: ScrapeStatus = ScrapeStatus.SUCCESS
    error: str | None = None
    scraped_at: datetime = Field(default_factory=datetime.utcnow)


class JobState(BaseModel):
    job_id: str
    status: JobStatus = JobStatus.PENDING
    total_urls: int = 0
    completed_urls: int = 0
    failed_urls: int = 0
    urls: list[str] = Field(default_factory=list)
    results: list[ScrapeResult] = Field(default_factory=list)
    export_format: str = "xlsx"
    export_path: str | None = None
    error: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    def to_public_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "status": self.status.value,
            "total_urls": self.total_urls,
            "completed_urls": self.completed_urls,
            "failed_urls": self.failed_urls,
            "export_format": self.export_format,
            "export_path": self.export_path,
            "error": self.error,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "results": [r.model_dump(mode="json") for r in self.results],
        }
