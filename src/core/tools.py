"""Web scraper — httpx + BeautifulSoup + trafilatura."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin, urlparse, urlunparse

import httpx
import trafilatura
from bs4 import BeautifulSoup

from src.config.settings import settings
from src.core.state import ScrapeResult, ScrapeStatus

EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,4}\)?[\s.-]?)?\d{3,4}[\s.-]?\d{3,4}(?:[\s.-]?\d{1,6})?(?!\d)"
)
YEAR_RANGE_PATTERN = re.compile(r"^(?P<start>19\d{2}|20\d{2})[\s.-]+(?P<end>19\d{2}|20\d{2})$")
INVALID_EMAIL_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")
SHARE_URL_PATTERN = re.compile(r"/(share|sharer|intent|dialog|plugins)/", re.IGNORECASE)

SOCIAL_PLATFORMS: dict[str, tuple[str, ...]] = {
    "linkedin": ("linkedin.com",),
    "twitter": ("twitter.com", "x.com"),
    "facebook": ("facebook.com", "fb.com"),
    "instagram": ("instagram.com",),
    "youtube": ("youtube.com", "youtu.be"),
    "github": ("github.com",),
    "tiktok": ("tiktok.com",),
    "whatsapp": ("wa.me", "whatsapp.com", "api.whatsapp.com"),
    "telegram": ("t.me", "telegram.me", "telegram.org"),
    "pinterest": ("pinterest.com",),
    "discord": ("discord.gg", "discord.com"),
    "medium": ("medium.com",),
    "behance": ("behance.net",),
    "dribbble": ("dribbble.com",),
}


def normalize_url(url: str) -> str:
    """Ensure the URL has a scheme and normalized host/path."""
    cleaned = url.strip()
    if not cleaned:
        raise ValueError("URL cannot be empty")

    parsed = urlparse(cleaned if "://" in cleaned else f"https://{cleaned}")
    if not parsed.netloc:
        raise ValueError(f"Invalid URL: {url}")

    path = parsed.path or "/"
    normalized = parsed._replace(
        scheme=parsed.scheme.lower(),
        netloc=parsed.netloc.lower(),
        path=path,
        fragment="",
    )
    return urlunparse(normalized)


def _dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    unique: list[str] = []
    for item in items:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def _meta_content(soup: BeautifulSoup, *, name: str | None = None, prop: str | None = None) -> str | None:
    attrs: dict[str, str] = {}
    if name:
        attrs["name"] = name
    if prop:
        attrs["property"] = prop
    tag = soup.find("meta", attrs=attrs)
    if tag and tag.get("content"):
        value = tag["content"].strip()
        return value or None
    return None


def extract_title(soup: BeautifulSoup) -> str | None:
    """Extract title from og:title, <title>, or first h1."""
    for getter in (
        lambda: _meta_content(soup, prop="og:title"),
        lambda: soup.title.string.strip() if soup.title and soup.title.string else None,
        lambda: soup.find("h1").get_text(strip=True) if soup.find("h1") else None,
    ):
        value = getter()
        if value:
            return value
    return None


def extract_description(soup: BeautifulSoup) -> str | None:
    """Extract description from meta tags."""
    for getter in (
        lambda: _meta_content(soup, name="description"),
        lambda: _meta_content(soup, prop="og:description"),
        lambda: _meta_content(soup, name="twitter:description"),
    ):
        value = getter()
        if value:
            return value
    return None


def _is_valid_email(email: str) -> bool:
    lowered = email.lower()
    return not any(lowered.endswith(suffix) for suffix in INVALID_EMAIL_SUFFIXES)


def extract_emails(soup: BeautifulSoup, text: str) -> list[str]:
    """Extract emails from mailto links and page text."""
    found: list[str] = []

    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        if href.lower().startswith("mailto:"):
            email = href[7:].split("?")[0].strip()
            if email and _is_valid_email(email):
                found.append(email)

    for match in EMAIL_PATTERN.findall(text):
        if _is_valid_email(match):
            found.append(match)

    return _dedupe(found)


def _count_digits(value: str) -> int:
    return sum(1 for char in value if char.isdigit())


def _is_year_range(candidate: str) -> bool:
    """Reject date ranges like 2024-2025 that look like phone numbers."""
    compact = re.sub(r"[^\d]", "", candidate)
    if len(compact) == 8 and compact[:4].isdigit() and compact[4:].isdigit():
        start_year = int(compact[:4])
        end_year = int(compact[4:])
        if 1900 <= start_year <= 2100 and 1900 <= end_year <= 2100:
            return True

    normalized = re.sub(r"\s+", "", candidate)
    match = YEAR_RANGE_PATTERN.match(normalized)
    if match:
        start_year = int(match.group("start"))
        end_year = int(match.group("end"))
        return 1900 <= start_year <= 2100 and 1900 <= end_year <= 2100
    return False


def _is_valid_phone(candidate: str) -> bool:
    cleaned = candidate.strip()
    if not cleaned or _is_year_range(cleaned):
        return False

    digits = _count_digits(cleaned)
    if digits < 10 or digits > 15:
        return False

    if re.fullmatch(r"\d{4}[\s.-]?\d{4}", cleaned):
        return False

    return True


def extract_phones(soup: BeautifulSoup, text: str) -> list[str]:
    """Extract phone numbers from tel links, microdata, WhatsApp links, and validated text matches."""
    found: list[str] = []

    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        if href.lower().startswith("tel:"):
            phone = href[4:].split("?")[0].strip()
            if phone and _is_valid_phone(phone):
                found.append(phone)
            continue

        lowered = href.lower()
        if "whatsapp.com" in lowered or "wa.me" in lowered:
            parsed = urlparse(href)
            query_phone = re.search(r"[?&]phone=(\d+)", href)
            if query_phone and _is_valid_phone(query_phone.group(1)):
                found.append(f"+{query_phone.group(1)}")
                continue
            path_digits = re.sub(r"\D", "", parsed.path)
            if path_digits and _is_valid_phone(path_digits):
                found.append(f"+{path_digits}")

    for tag in soup.find_all(attrs={"itemprop": "telephone"}):
        phone = (tag.get("content") or tag.get_text(strip=True) or "").strip()
        if phone and _is_valid_phone(phone):
            found.append(phone)

    for match in PHONE_PATTERN.finditer(text):
        candidate = match.group(0).strip()
        if _is_valid_phone(candidate):
            found.append(candidate)

    return _dedupe(found)


def _is_share_url(url: str) -> bool:
    return bool(SHARE_URL_PATTERN.search(urlparse(url).path))


def _platform_for_url(url: str) -> str | None:
    host = urlparse(url).netloc.lower().removeprefix("www.")
    for platform, domains in SOCIAL_PLATFORMS.items():
        if any(host == domain or host.endswith(f".{domain}") for domain in domains):
            return platform
    return None


def _add_social_link(links: dict[str, list[str]], platform: str, url: str) -> None:
    if platform not in links:
        links[platform] = []
    if url not in links[platform]:
        links[platform].append(url)


def extract_social_links(soup: BeautifulSoup, base_url: str) -> dict[str, list[str]]:
    """Extract all social profile links found on the page."""
    links: dict[str, list[str]] = {}

    for anchor in soup.find_all("a", href=True):
        absolute = urljoin(base_url, anchor["href"].strip())
        if _is_share_url(absolute):
            continue
        platform = _platform_for_url(absolute)
        if platform:
            _add_social_link(links, platform, absolute)

    for link_tag in soup.find_all("link", href=True, rel=True):
        rel_values = link_tag.get("rel", [])
        if isinstance(rel_values, str):
            rel_values = [rel_values]
        if "me" not in {value.lower() for value in rel_values}:
            continue
        absolute = urljoin(base_url, link_tag["href"].strip())
        platform = _platform_for_url(absolute)
        if platform and not _is_share_url(absolute):
            _add_social_link(links, platform, absolute)

    for meta_tag in soup.find_all("meta", content=True):
        content = meta_tag.get("content", "").strip()
        if not content.startswith("http"):
            continue
        platform = _platform_for_url(content)
        if platform and not _is_share_url(content):
            _add_social_link(links, platform, content)

    page_text = soup.get_text(" ", strip=True)
    url_pattern = re.compile(r"https?://[^\s\"'<>]+", re.IGNORECASE)
    for match in url_pattern.findall(page_text):
        candidate = match.rstrip(".,;)")
        if _is_share_url(candidate):
            continue
        platform = _platform_for_url(candidate)
        if platform:
            _add_social_link(links, platform, candidate)

    return links


def _extract_structured_content(soup: BeautifulSoup) -> str | None:
    """Fallback: collect headings and paragraphs when trafilatura returns little text."""
    skip_parents = {"script", "style", "noscript", "nav", "footer", "header"}
    parts: list[str] = []

    for tag in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "blockquote"]):
        if tag.find_parent(skip_parents):
            continue
        text = tag.get_text(" ", strip=True)
        if len(text) >= 15 and text not in parts:
            parts.append(text)

    if parts:
        return "\n\n".join(parts)
    return None


def extract_main_text(html: str, url: str) -> str | None:
    """Extract readable main content with trafilatura and structured fallback."""
    soup = BeautifulSoup(html, "lxml")

    text = trafilatura.extract(
        html,
        url=url,
        include_comments=False,
        include_tables=True,
        include_links=True,
        favor_recall=True,
    )
    if text:
        text = text.strip()
    else:
        text = None

    structured = _extract_structured_content(soup)
    if structured:
        if text:
            if len(structured) > len(text):
                return structured
            return f"{text}\n\n{structured}" if structured not in text else text
        return structured

    return text


def extract_fields(html: str, url: str) -> dict[str, Any]:
    """
    Generic field extraction from HTML for a given URL.

    Returns title, description, emails, phones, social_links, and main_text.
    """
    soup = BeautifulSoup(html, "lxml")
    visible_text = soup.get_text(" ", strip=True)

    return {
        "url": url,
        "title": extract_title(soup),
        "description": extract_description(soup),
        "emails": extract_emails(soup, visible_text),
        "phones": extract_phones(soup, visible_text),
        "social_links": extract_social_links(soup, url),
        "main_text": extract_main_text(html, url),
    }


def _build_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        timeout=settings.scrape_timeout_seconds,
        headers={"User-Agent": settings.scrape_user_agent},
        follow_redirects=True,
    )


async def scrape_url(url: str, *, client: httpx.AsyncClient | None = None) -> ScrapeResult:
    """
    Fetch a URL and extract structured fields asynchronously.

    Pass a shared ``client`` when scraping batches to reuse connections.
    """
    scraped_at = datetime.now(timezone.utc)
    normalized_url = url.strip()

    try:
        normalized_url = normalize_url(normalized_url)
    except ValueError as exc:
        return ScrapeResult(
            url=url,
            status=ScrapeStatus.FAILED,
            error=str(exc),
            scraped_at=scraped_at,
        )

    owns_client = client is None
    http = client or _build_client()

    try:
        response = await http.get(normalized_url)
        response.raise_for_status()
        html = response.text
        fields = extract_fields(html, str(response.url))

        return ScrapeResult(
            url=normalized_url,
            title=fields["title"],
            description=fields["description"],
            emails=fields["emails"],
            phones=fields["phones"],
            social_links=fields["social_links"],
            main_text=fields["main_text"],
            status=ScrapeStatus.SUCCESS,
            scraped_at=scraped_at,
        )
    except httpx.HTTPStatusError as exc:
        return ScrapeResult(
            url=normalized_url,
            status=ScrapeStatus.FAILED,
            error=f"HTTP {exc.response.status_code}",
            scraped_at=scraped_at,
        )
    except httpx.RequestError as exc:
        return ScrapeResult(
            url=normalized_url,
            status=ScrapeStatus.FAILED,
            error=str(exc),
            scraped_at=scraped_at,
        )
    except Exception as exc:
        return ScrapeResult(
            url=normalized_url,
            status=ScrapeStatus.FAILED,
            error=str(exc),
            scraped_at=scraped_at,
        )
    finally:
        if owns_client:
            await http.aclose()
