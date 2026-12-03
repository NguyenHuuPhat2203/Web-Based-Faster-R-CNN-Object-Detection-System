"""Pydantic schemas for the case-viewer endpoints."""

from __future__ import annotations

from pydantic import BaseModel

from ..domain.cases import CaseSummary, SegmentationResult


class CaseVolumesOut(BaseModel):
    """Expert tumor volumes per region and in total (cm3)."""

    ncr: float
    ed: float
    et: float
    total: float


class CaseSummaryOut(BaseModel):
    """One listed case with its expert volumes."""

    case_id: str
    slices: int
    volumes_cm3: CaseVolumesOut

    @classmethod
    def from_domain(cls, summary: CaseSummary) -> CaseSummaryOut:
        """Present a case summary."""
        volumes = summary.volumes_cm3
        return cls(
            case_id=summary.case_id,
            slices=summary.slices,
            volumes_cm3=CaseVolumesOut(
                ncr=volumes["NCR"],
                ed=volumes["ED"],
                et=volumes["ET"],
                total=summary.total_cm3,
            ),
        )


class CaseListOut(BaseModel):
    """List wrapper for the sample cases."""

    cases: list[CaseSummaryOut]


class SliceOut(BaseModel):
    """One axial slice as base64 PNGs (grayscale base, RGBA region mask)."""

    slice_index: int
    slices: int
    base: str
    mask: str


class SegmentationVolumesOut(BaseModel):
    """Predicted tumor volume per region (cm3)."""

    NCR: float
    ED: float
    ET: float


class SegmentationOut(BaseModel):
    """Outcome of segmenting one case."""

    case_id: str
    seconds: float
    volumes_cm3: SegmentationVolumesOut

    @classmethod
    def from_domain(cls, result: SegmentationResult) -> SegmentationOut:
        """Present a segmentation result."""
        return cls(
            case_id=result.case_id,
            seconds=result.seconds,
            volumes_cm3=SegmentationVolumesOut(**result.volumes_cm3),
        )
