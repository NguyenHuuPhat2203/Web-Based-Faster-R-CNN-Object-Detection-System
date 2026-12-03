"""ReportLab rendering of scan reports as PDF documents."""

from __future__ import annotations

import io
import os
from typing import Any

from PIL import Image as PILImage
from PIL import ImageDraw, ImageFont, ImageOps
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Flowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus import Image as RLImage

from ..domain.entities import Detection
from ..domain.reports import ScanReport

_BOX_COLOR = (16, 185, 129)
_HEADER = colors.HexColor("#6366f1")
_ROW = colors.HexColor("#1e293b")
_ROW_ALT = colors.HexColor("#0f172a")
_GRID = colors.HexColor("#334155")
_PREVIEW_MAX_WIDTH = 460.0

_META_STYLE = [
    ("BACKGROUND", (0, 0), (0, -1), _ROW),
    ("TEXTCOLOR", (0, 0), (-1, -1), colors.white),
    ("FONTSIZE", (0, 0), (-1, -1), 10),
    ("ALIGN", (0, 0), (0, -1), "RIGHT"),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ("GRID", (0, 0), (-1, -1), 0.5, _GRID),
    ("ROWBACKGROUNDS", (0, 0), (-1, -1), [_ROW, _ROW_ALT]),
    ("TOPPADDING", (0, 0), (-1, -1), 4),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
]
_FINDINGS_STYLE = [
    ("BACKGROUND", (0, 0), (-1, 0), _HEADER),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTSIZE", (0, 0), (-1, -1), 9),
    ("ALIGN", (0, 0), (0, -1), "CENTER"),
    ("ALIGN", (2, 0), (2, -1), "CENTER"),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ("GRID", (0, 0), (-1, -1), 0.5, _GRID),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [_ROW, _ROW_ALT]),
    ("TOPPADDING", (0, 0), (-1, -1), 3),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
]


def annotated_preview_bytes(scan_path: str, boxes: list[Detection]) -> bytes:
    """Return PNG bytes of the scan file with ``boxes`` drawn."""
    with PILImage.open(scan_path) as source:
        pil = ImageOps.exif_transpose(source).convert("RGB")
    draw = ImageDraw.Draw(pil)
    font = ImageFont.load_default()
    for detection in boxes:
        draw.rectangle(
            [detection.x1, detection.y1, detection.x2, detection.y2],
            outline=_BOX_COLOR,
            width=3,
        )
        label = f"{detection.label_name}: {detection.score * 100:.1f}%"
        text_y = max(0, detection.y1 - 12)
        draw.text((detection.x1 + 4, text_y), label, fill=(255, 255, 255), font=font)
    buffer = io.BytesIO()
    pil.save(buffer, format="PNG")
    return buffer.getvalue()


class PdfReportBuilder:
    """Assemble a PDF one section at a time; ``build`` renders the document."""

    def __init__(self) -> None:
        """Start an empty A4 story."""
        self._styles = getSampleStyleSheet()
        self._story: list[Flowable] = []

    def title(self, text: str) -> PdfReportBuilder:
        """Add the document title."""
        self._story += [Paragraph(text, self._styles["Title"]), Spacer(1, 6 * mm)]
        return self

    def heading(self, text: str) -> PdfReportBuilder:
        """Add a section heading."""
        self._story += [Paragraph(text, self._styles["Heading2"]), Spacer(1, 3 * mm)]
        return self

    def table(
        self,
        rows: list[list[str]],
        col_widths: list[float],
        style: list[tuple[Any, ...]],
    ) -> PdfReportBuilder:
        """Add a styled table."""
        table = Table(rows, colWidths=col_widths)
        table.setStyle(TableStyle(style))
        self._story += [table, Spacer(1, 6 * mm)]
        return self

    def picture(self, png: bytes, max_width: float) -> PdfReportBuilder:
        """Add a PNG scaled down to ``max_width`` points, keeping its aspect."""
        with PILImage.open(io.BytesIO(png)) as pil_image:
            width, height = (float(side) for side in pil_image.size)
        if width > max_width:
            width, height = max_width, height * max_width / width
        self._story += [
            RLImage(io.BytesIO(png), width=width, height=height),
            Spacer(1, 4 * mm),
        ]
        return self

    def note(self, text: str) -> PdfReportBuilder:
        """Add a closing italic note after a wide gap."""
        self._story += [Spacer(1, 10 * mm), Paragraph(text, self._styles["Italic"])]
        return self

    def build(self) -> bytes:
        """Render the collected sections into PDF bytes."""
        buffer = io.BytesIO()
        SimpleDocTemplate(
            buffer, pagesize=A4, topMargin=20 * mm, bottomMargin=20 * mm
        ).build(self._story)
        return buffer.getvalue()


class PdfReportRenderer:
    """Lay out a ``ScanReport`` as an A4 PDF."""

    def render(self, report: ScanReport) -> bytes:
        """Return the PDF bytes of ``report``."""
        pdf = PdfReportBuilder().title(report.title)
        pdf.table(report.meta, [120, 300], _META_STYLE)
        if report.findings:
            pdf.heading("Findings").table(
                report.findings, [30, 100, 80, 200], _FINDINGS_STYLE
            )
        if os.path.exists(report.scan_path):
            pdf.heading("Annotated Image").picture(
                annotated_preview_bytes(report.scan_path, report.boxes),
                _PREVIEW_MAX_WIDTH,
            )
        return pdf.note(report.disclaimer).build()
