"""Unit tests for phone and social link extraction."""

from __future__ import annotations

import sys
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.core.tools import (  # noqa: E402
    extract_phones,
    extract_social_links,
    _is_valid_phone,
)


def test_rejects_year_ranges_as_phones() -> None:
    assert not _is_valid_phone("2024-2025")
    assert not _is_valid_phone("2019-2021")
    assert not _is_valid_phone("2019-2013")


def test_accepts_real_phone_numbers() -> None:
    assert _is_valid_phone("+1 (555) 123-4567")
    assert _is_valid_phone("+880 1712-345678")
    assert _is_valid_phone("01712-345678")


def test_extract_phones_ignores_experience_years() -> None:
    html = """
    <html><body>
      <p>Experience: 2024-2025 and 2022-2024</p>
      <a href="tel:+8801712345678">Call</a>
    </body></html>
    """
    soup = BeautifulSoup(html, "lxml")
    text = soup.get_text(" ", strip=True)
    phones = extract_phones(soup, text)
    assert "2024-2025" not in phones
    assert "+8801712345678" in phones


def test_extract_phone_from_whatsapp_link() -> None:
    html = """
    <html><body>
      <a href="https://api.whatsapp.com/send/?phone=8801794800770&text&type=phone_number">WhatsApp</a>
    </body></html>
    """
    soup = BeautifulSoup(html, "lxml")
    phones = extract_phones(soup, soup.get_text(" ", strip=True))
    assert "+8801794800770" in phones

    html = """
    <html><body>
      <a href="https://www.linkedin.com/in/example/">LinkedIn</a>
      <a href="https://github.com/example">GitHub</a>
      <a href="https://twitter.com/example">Twitter</a>
      <a href="https://facebook.com/sharer/sharer.php?u=test">Share</a>
    </body></html>
    """
    soup = BeautifulSoup(html, "lxml")
    links = extract_social_links(soup, "https://example.com")
    assert "linkedin" in links
    assert "github" in links
    assert "twitter" in links
    assert "facebook" not in links
