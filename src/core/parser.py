"""Parse single URLs and bulk files (CSV, Excel, PDF) into a deduplicated URL list."""

from __future__ import annotations

import re
from io import BytesIO
from pathlib import Path

import pandas as pd
import pdfplumber

from src.config.settings import settings
from src.core.tools import normalize_url

URL_COLUMN_NAMES = (
    "url",
    "urls",
    "link",
    "links",
    "website",
    "websites",
    "web",
    "site",
    "href",
    "webpage",
    "web_page",
    "page",
    "address",
)

URL_PATTERN = re.compile(r"https?://[^\s\"'<>()\[\]{}]+", re.IGNORECASE)
SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".pdf"}


class ParseError(ValueError):
    """Raised when input cannot be parsed into URLs."""


def _dedupe_preserve_order(urls: list[str]) -> list[str]:
    seen: set[str] = set()
    unique: list[str] = []
    for url in urls:
        key = url.lower()
        if key not in seen:
            seen.add(key)
            unique.append(url)
    return unique


def _apply_limit(urls: list[str]) -> list[str]:
    limit = settings.max_urls_per_job
    if len(urls) > limit:
        raise ParseError(
            f"Input contains {len(urls)} URLs, which exceeds the limit of {limit}."
        )
    return urls


def _clean_extracted_url(raw: str) -> str:
    return raw.rstrip(".,;:)\"'")


def _looks_like_url(value: str) -> bool:
    cleaned = value.strip()
    if not cleaned:
        return False
    if URL_PATTERN.match(cleaned):
        return True
    if "://" in cleaned:
        return True
    if "." in cleaned and " " not in cleaned and not cleaned.startswith("#"):
        return True
    return False


def _normalize_candidate(value: str) -> str | None:
    cleaned = _clean_extracted_url(value.strip())
    if not cleaned:
        return None
    try:
        return normalize_url(cleaned)
    except ValueError:
        return None


def _extract_urls_from_text(text: str) -> list[str]:
    urls: list[str] = []
    for match in URL_PATTERN.findall(text):
        normalized = _normalize_candidate(match)
        if normalized:
            urls.append(normalized)
    return urls


def _find_url_column(columns: list[str]) -> str | None:
    normalized = {col: col.strip().lower().replace(" ", "_") for col in columns}
    for candidate in URL_COLUMN_NAMES:
        for original, lowered in normalized.items():
            if lowered == candidate or lowered.endswith(f"_{candidate}"):
                return original
    return None


def _urls_from_dataframe(df: pd.DataFrame) -> list[str]:
    if df.empty:
        raise ParseError("File contains no rows.")

    url_column = _find_url_column([str(col) for col in df.columns])
    candidates: list[str] = []

    if url_column is not None:
        candidates.extend(str(value) for value in df[url_column] if not pd.isna(value))
    else:
        # Column names may be URLs when pandas treats the first row as a header.
        candidates.extend(str(col) for col in df.columns)
        stacked = df.astype(str).stack()
        candidates.extend(
            str(value)
            for value in stacked
            if str(value).strip() and str(value).lower() != "nan"
        )

    urls: list[str] = []
    for text in candidates:
        cleaned = text.strip()
        if not _looks_like_url(cleaned):
            continue
        normalized = _normalize_candidate(cleaned)
        if normalized:
            urls.append(normalized)

    if not urls:
        raise ParseError(
            "No valid URLs found. Add a column named 'url' or include full URLs in the file."
        )
    return urls


def _read_csv_dataframe(file_path: Path) -> pd.DataFrame:
    try:
        return pd.read_csv(file_path, dtype=str, keep_default_na=False)
    except Exception as exc:
        raise ParseError(f"Could not read CSV file: {exc}") from exc


def _read_csv_dataframe_bytes(content: bytes) -> pd.DataFrame:
    try:
        return pd.read_csv(BytesIO(content), dtype=str, keep_default_na=False)
    except Exception as exc:
        raise ParseError(f"Could not read CSV file: {exc}") from exc


def _parse_csv_values(df: pd.DataFrame, *, retry_headerless: Path | bytes | None = None) -> list[str]:
    try:
        return _urls_from_dataframe(df)
    except ParseError:
        if retry_headerless is None:
            raise
        if isinstance(retry_headerless, Path):
            df = pd.read_csv(retry_headerless, header=None, dtype=str, keep_default_na=False)
        else:
            df = pd.read_csv(BytesIO(retry_headerless), header=None, dtype=str, keep_default_na=False)
        return _urls_from_dataframe(df)


def _parse_csv(file_path: Path) -> list[str]:
    df = _read_csv_dataframe(file_path)
    return _parse_csv_values(df, retry_headerless=file_path)


def _parse_excel(file_path: Path) -> list[str]:
    try:
        df = pd.read_excel(file_path, dtype=str, engine="openpyxl")
    except Exception as exc:
        raise ParseError(f"Could not read Excel file: {exc}") from exc
    try:
        return _urls_from_dataframe(df)
    except ParseError:
        df = pd.read_excel(file_path, header=None, dtype=str, engine="openpyxl")
        return _urls_from_dataframe(df)


def _parse_pdf(file_path: Path) -> list[str]:
    text_parts: list[str] = []
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                if page_text.strip():
                    text_parts.append(page_text)
    except Exception as exc:
        raise ParseError(f"Could not read PDF file: {exc}") from exc

    if not text_parts:
        raise ParseError("PDF contains no extractable text.")

    urls = _extract_urls_from_text("\n".join(text_parts))
    if not urls:
        raise ParseError("No URLs found in PDF text.")
    return urls


def parse_url(url: str) -> list[str]:
    """Parse and normalize a single URL input."""
    cleaned = url.strip()
    if not cleaned:
        raise ParseError("URL cannot be empty.")

    normalized = _normalize_candidate(cleaned)
    if not normalized:
        raise ParseError(f"Invalid URL: {url}")

    return _apply_limit([normalized])


def parse_file(file_path: Path | str) -> list[str]:
    """Parse a bulk input file into a deduplicated URL list."""
    path = Path(file_path)
    if not path.exists():
        raise ParseError(f"File not found: {path}")

    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ParseError(f"Unsupported file type '{suffix}'. Supported: {supported}")

    if suffix == ".csv":
        urls = _parse_csv(path)
    elif suffix == ".xlsx":
        urls = _parse_excel(path)
    elif suffix == ".pdf":
        urls = _parse_pdf(path)
    else:
        raise ParseError(f"Unsupported file type: {suffix}")

    return _apply_limit(_dedupe_preserve_order(urls))


def parse_file_bytes(content: bytes, filename: str) -> list[str]:
    """Parse uploaded file bytes using the filename extension for format detection."""
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ParseError(f"Unsupported file type '{suffix}'. Supported: {supported}")

    if suffix == ".csv":
        df = _read_csv_dataframe_bytes(content)
        urls = _parse_csv_values(df, retry_headerless=content)
    elif suffix == ".xlsx":
        try:
            df = pd.read_excel(BytesIO(content), dtype=str, engine="openpyxl")
        except Exception as exc:
            raise ParseError(f"Could not read Excel file: {exc}") from exc
        try:
            urls = _urls_from_dataframe(df)
        except ParseError:
            df = pd.read_excel(BytesIO(content), header=None, dtype=str, engine="openpyxl")
            urls = _urls_from_dataframe(df)
    elif suffix == ".pdf":
        text_parts: list[str] = []
        try:
            with pdfplumber.open(BytesIO(content)) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text() or ""
                    if page_text.strip():
                        text_parts.append(page_text)
        except Exception as exc:
            raise ParseError(f"Could not read PDF file: {exc}") from exc
        if not text_parts:
            raise ParseError("PDF contains no extractable text.")
        urls = _extract_urls_from_text("\n".join(text_parts))
        if not urls:
            raise ParseError("No URLs found in PDF text.")
    else:
        raise ParseError(f"Unsupported file type: {suffix}")

    return _apply_limit(_dedupe_preserve_order(urls))
