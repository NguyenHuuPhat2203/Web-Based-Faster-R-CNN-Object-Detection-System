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

# The app's palette: bottle-green ink, light rows that print well, and the marker
# yellow the viewers use for tumor boxes (negatives in grey).
_FINDING = (246, 224, 22)
_NEGATIVE = (151, 163, 156)
_HALO = (0, 0, 0)
_LABEL_INK = (13, 42, 28)
_INK = colors.HexColor("#0d2a1c")
_MUTED = colors.HexColor("#5f6b64")
_ROW = colors.white
_ROW_ALT = colors.HexColor("#f2f3f2")
_GRID = colors.HexColor("#d4d9d6")
_PREVIEW_MAX_WIDTH = 460.0

_META_STYLE = [
    ("TEXTCOLOR", (0, 0), (0, -1), _MUTED),
    ("TEXTCOLOR", (1, 0), (1, -1), _INK),
    ("FONTSIZE", (0, 0), (-1, -1), 10),
    ("ALIGN", (0, 0), (0, -1), "RIGHT"),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ("LINEBELOW", (0, 0), (-1, -1), 0.5, _GRID),
    ("ROWBACKGROUNDS", (0, 0), (-1, -1), [_ROW, _ROW_ALT]),
    ("TOPPADDING", (0, 0), (-1, -1), 4),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
]
_FINDINGS_STYLE = [
    ("BACKGROUND", (0, 0), (-1, 0), _INK),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("TEXTCOLOR", (0, 1), (-1, -1), _INK),
    ("FONTSIZE", (0, 0), (-1, -1), 9),
    ("ALIGN", (0, 0), (0, -1), "CENTER"),
    ("ALIGN", (2, 0), (2, -1), "CENTER"),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ("LINEBELOW", (0, 0), (-1, -1), 0.5, _GRID),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [_ROW, _ROW_ALT]),
    ("TOPPADDING", (0, 0), (-1, -1), 3),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
]


def annotated_preview_bytes(scan_path: str, boxes: list[Detection]) -> bytes:
    """Return PNG bytes of the scan with ``boxes`` drawn as the viewers draw them."""
    with PILImage.open(scan_path) as source:
        pil = ImageOps.exif_transpose(source).convert("RGB")
    draw = ImageDraw.Draw(pil)
    font = ImageFont.load_default()
    for detection in boxes:
        color = _NEGATIVE if detection.label_name.lower() == "negative" else _FINDING
        x1, y1, x2, y2 = detection.x1, detection.y1, detection.x2, detection.y2
        # A dark halo keeps the line visible on bright tissue.
        draw.rectangle([x1 - 1, y1 - 1, x2 + 1, y2 + 1], outline=_HALO, width=5)
        draw.rectangle([x1, y1, x2, y2], outline=color, width=3)
        label = f"{detection.label_name}: {detection.score * 100:.1f}%"
        left, top, right, bottom = draw.textbbox((0, 0), label, font=font)
        tag_height = bottom - top + 6
        tag_y = max(0.0, y1 - tag_height)
        draw.rectangle(
            [x1, tag_y, x1 + right - left + 8, tag_y + tag_height], fill=color
        )
        draw.text((x1 + 4, tag_y + 3 - top), label, fill=_LABEL_INK, font=font)
    buffer = io.BytesIO()
    pil.save(buffer, format="PNG")
    return buffer.getvalue()


class PdfReportBuilder:
    """Assemble a PDF one section at a time; ``build`` renders the document."""

    def __init__(self) -> None:
        """Start an empty A4 story."""
        self._styles = getSampleStyleSheet()
        self._styles["Title"].textColor = _INK
        heading = self._styles["Heading2"]
        heading.textColor = _INK
        heading.spaceAfter = 3 * mm
        # A heading never ends a page apart from the table or image it introduces.
        heading.keepWithNext = 1
        self._story: list[Flowable] = []

    def title(self, text: str) -> PdfReportBuilder:
        """Add the document title."""
        self._story += [Paragraph(text, self._styles["Title"]), Spacer(1, 6 * mm)]
        return self

    def heading(self, text: str) -> PdfReportBuilder:
        """Add a section heading."""
        self._story.append(Paragraph(text, self._styles["Heading2"]))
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
