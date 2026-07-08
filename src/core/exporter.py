"""Build .xlsx and .pdf export reports."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from src.core.state import ScrapeResult

EXCEL_COLUMNS: tuple[tuple[str, str], ...] = (
    ("url", "URL"),
    ("title", "Title"),
    ("description", "Description"),
    ("emails", "Emails"),
    ("phones", "Phones"),
    ("social_links", "Social Links"),
    ("main_text", "Main Text"),
    ("status", "Status"),
    ("error", "Error"),
    ("scraped_at", "Scraped At"),
)

HEADER_FILL = PatternFill(start_color="6366F1", end_color="6366F1", fill_type="solid")
HEADER_FONT = Font(bold=True, color="FFFFFF")
PDF_MAIN_TEXT_LIMIT = 12000
PDF_ACCENT = "#6366F1"
PDF_ACCENT_LIGHT = "#818CF8"
PDF_SUCCESS = "#059669"
PDF_FAILED = "#DC2626"
PDF_LABEL = "#64748B"
PDF_GRID = "#E2E8F0"
PDF_ROW_ALT = "#F1F5F9"


class ExportError(ValueError):
    """Raised when results cannot be exported."""


def _format_list(values: list[str]) -> str:
    return ", ".join(values)


def _format_social_links(links: dict[str, list[str]]) -> str:
    if not links:
        return ""
    parts: list[str] = []
    for platform, urls in sorted(links.items()):
        for url in urls:
            parts.append(f"{platform}: {url}")
    return "; ".join(parts)


def _format_scraped_at(value: datetime) -> str:
    if value.tzinfo is None:
        return value.isoformat(sep=" ", timespec="seconds")
    return value.astimezone().isoformat(sep=" ", timespec="seconds")


def _result_values(result: ScrapeResult) -> dict[str, str]:
    return {
        "url": result.url,
        "title": result.title or "",
        "description": result.description or "",
        "emails": _format_list(result.emails),
        "phones": _format_list(result.phones),
        "social_links": _format_social_links(result.social_links),
        "main_text": result.main_text or "",
        "status": result.status.value,
        "error": result.error or "",
        "scraped_at": _format_scraped_at(result.scraped_at),
    }


def _normalize_format(export_format: str) -> str:
    normalized = export_format.strip().lower()
    if normalized in {"xlsx", "excel"}:
        return "xlsx"
    if normalized == "pdf":
        return "pdf"
    raise ExportError(f"Unsupported export format: {export_format!r}. Use 'xlsx' or 'pdf'.")


def _output_path(output_dir: Path, job_id: str, export_format: str) -> Path:
    safe_job_id = job_id.replace("/", "_").replace("\\", "_")
    return output_dir / f"{safe_job_id}.{export_format}"


def export_to_excel(results: list[ScrapeResult], output_path: Path) -> Path:
    """Write scrape results to an Excel workbook."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Scrape Results"

    headers = [label for _, label in EXCEL_COLUMNS]
    sheet.append(headers)

    for col_idx, _ in enumerate(EXCEL_COLUMNS, start=1):
        cell = sheet.cell(row=1, column=col_idx)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for result in results:
        row = _result_values(result)
        sheet.append([row[key] for key, _ in EXCEL_COLUMNS])

    for row_idx in range(2, sheet.max_row + 1):
        for col_idx, (key, _) in enumerate(EXCEL_COLUMNS, start=1):
            cell = sheet.cell(row=row_idx, column=col_idx)
            cell.alignment = Alignment(wrap_text=True, vertical="top")

    column_widths = {
        "url": 40,
        "title": 30,
        "description": 40,
        "emails": 28,
        "phones": 20,
        "social_links": 36,
        "main_text": 60,
        "status": 12,
        "error": 24,
        "scraped_at": 22,
    }
    for col_idx, (key, _) in enumerate(EXCEL_COLUMNS, start=1):
        sheet.column_dimensions[get_column_letter(col_idx)].width = column_widths[key]

    sheet.freeze_panes = "A2"
    workbook.save(output_path)
    return output_path


def _pdf_paragraph(text: str, style: ParagraphStyle) -> Paragraph:
    escaped = (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br/>")
    )
    return Paragraph(escaped or "—", style)


def _truncate_text(text: str, limit: int = PDF_MAIN_TEXT_LIMIT) -> str:
    if len(text) <= limit:
        return text
    return f"{text[: limit - 3].rstrip()}..."


def export_to_pdf(results: list[ScrapeResult], output_path: Path) -> Path:
    """Write scrape results to a readable PDF report."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        title="Scrape Results",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontSize=20,
        spaceAfter=12,
        textColor=colors.HexColor(PDF_ACCENT),
    )
    section_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=13,
        spaceBefore=14,
        spaceAfter=6,
        textColor=colors.HexColor(PDF_ACCENT_LIGHT),
    )
    label_style = ParagraphStyle(
        "FieldLabel",
        parent=styles["BodyText"],
        fontSize=9,
        leading=12,
        textColor=colors.HexColor(PDF_LABEL),
    )
    value_style = ParagraphStyle(
        "FieldValue",
        parent=styles["BodyText"],
        fontSize=10,
        leading=14,
        spaceAfter=8,
    )

    story: list = [
        Paragraph("Web Scraping Report", title_style),
        Paragraph(
            f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} · {len(results)} URL{'s' if len(results) != 1 else ''}",
            label_style,
        ),
        Spacer(1, 0.2 * inch),
    ]

    if results:
        summary_rows = [["#", "URL", "Title", "Status", "Emails", "Phones"]]
        for index, result in enumerate(results, start=1):
            row = _result_values(result)
            summary_rows.append(
                [
                    str(index),
                    _truncate_text(row["url"], 60),
                    _truncate_text(row["title"], 40),
                    row["status"],
                    _truncate_text(row["emails"], 40),
                    _truncate_text(row["phones"], 24),
                ]
            )

        summary_table = Table(
            summary_rows,
            repeatRows=1,
            colWidths=[0.35 * inch, 2.0 * inch, 1.5 * inch, 0.75 * inch, 1.3 * inch, 1.0 * inch],
        )
        summary_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(PDF_ACCENT)),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor(PDF_GRID)),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(PDF_ROW_ALT)]),
                ]
            )
        )
        story.extend(
            [
                Paragraph("Summary", section_style),
                summary_table,
            ]
        )

        for index, result in enumerate(results, start=1):
            row = _result_values(result)
            story.append(Paragraph(f"{index}. {row['url']}", section_style))
            story.append(
                Paragraph(
                    f'<font color="{PDF_SUCCESS}"><b>Status:</b> {row["status"]}</font>'
                    if result.status.value == "success"
                    else f'<font color="{PDF_FAILED}"><b>Status:</b> {row["status"]}</font>',
                    value_style,
                )
            )

            detail_fields = (
                ("Title", row["title"]),
                ("Description", row["description"]),
                ("Emails", row["emails"]),
                ("Phones", row["phones"]),
                ("Social Links", row["social_links"]),
                ("Error", row["error"]),
                ("Scraped At", row["scraped_at"]),
            )
            for label, value in detail_fields:
                if value:
                    story.append(Paragraph(f"<b>{label}</b>", label_style))
                    story.append(_pdf_paragraph(value, value_style))

            if row["main_text"]:
                story.append(Paragraph("<b>Main Text</b>", label_style))
                story.append(_pdf_paragraph(_truncate_text(row["main_text"]), value_style))
    else:
        story.append(Paragraph("No scrape results were available for this job.", value_style))

    doc.build(story)
    return output_path


def export_results(
    results: list[ScrapeResult],
    export_format: str,
    output_dir: Path,
    job_id: str,
) -> Path:
    """
    Export scrape results to Excel or PDF.

    Returns the path to the generated file under ``output_dir``.
    """
    normalized_format = _normalize_format(export_format)
    output_path = _output_path(output_dir, job_id, normalized_format)

    if normalized_format == "xlsx":
        return export_to_excel(results, output_path)
    return export_to_pdf(results, output_path)
