import os
from pathlib import Path
from typing import Annotated, Any

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: str = "development"
    app_name: str = "Web Scraping Tool"
    debug: bool = False

    host: str = "0.0.0.0"
    port: int = 8000

    cors_origins: Annotated[list[str], NoDecode] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Any) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    data_dir: Path = Path("data")
    uploads_dir: Path | None = None
    exports_dir: Path | None = None

    scrape_rate_limit_seconds: float = 1.0
    scrape_timeout_seconds: float = 30.0
    scrape_user_agent: str = (
        "Mozilla/5.0 (compatible; WebScrapingTool/1.0; +https://example.com/bot)"
    )
    max_urls_per_job: int = 500

    database_path: Path | None = None
    static_dir: Path = Path("frontend/dist")

    @model_validator(mode="after")
    def resolve_paths_and_port(self) -> "Settings":
        if "PORT" in os.environ:
            self.port = int(os.environ["PORT"])

        if self.uploads_dir is None:
            self.uploads_dir = self.data_dir / "uploads"
        if self.exports_dir is None:
            self.exports_dir = self.data_dir / "exports"
        if self.database_path is None:
            self.database_path = self.data_dir / "jobs.db"
        return self

    @property
    def is_production(self) -> bool:
        return self.env.strip().lower() == "production"

    @property
    def serve_static(self) -> bool:
        return self.is_production and self.static_dir.is_dir()

    def ensure_directories(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.exports_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()
