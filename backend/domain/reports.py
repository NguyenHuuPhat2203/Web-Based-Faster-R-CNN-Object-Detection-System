"""What a scan report says, decided before any document format is chosen."""

from __future__ import annotations

from dataclasses import dataclass

from .entities import Detection


@dataclass(frozen=True, kw_only=True)
class ScanReport:
    """The content of one downloadable scan report.

    Attributes:
        title: Document title.
        meta: Two-column ``[label, value]`` rows about the scan.
        findings: Header plus one row per confirmed detection; empty when none.
        scan_path: Stored scan file to annotate; renderers skip a missing file.
        boxes: Confirmed detections to draw on the scan.
        disclaimer: Closing note.
    """

    title: str
    meta: list[list[str]]
    findings: list[list[str]]
    scan_path: str
    boxes: list[Detection]
    disclaimer: str
