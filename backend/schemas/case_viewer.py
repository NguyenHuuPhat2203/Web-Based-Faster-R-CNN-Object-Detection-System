"""Pydantic schemas for the case-viewer endpoints.

Region volumes have one shape in every response: ``volumes_cm3`` keyed by
region code (``NCR``/``ED``/``ET``, as in ``ml.core.labels``) plus ``total_cm3``.
"""

from __future__ import annotations

from pydantic import BaseModel

from ..domain.cases import CaseSummary, SegmentationResult


class RegionVolumesOut(BaseModel):
    """Tumor volume per BraTS region in cm3, keyed by region code."""

    NCR: float
    ED: float
    ET: float


class CaseSummaryOut(BaseModel):
    """One listed case with its expert volumes."""

    case_id: str
    slices: int
    volumes_cm3: RegionVolumesOut
    total_cm3: float

    @classmethod
    def from_domain(cls, summary: CaseSummary) -> CaseSummaryOut:
        """Present a case summary."""
        return cls(
            case_id=summary.case_id,
            slices=summary.slices,
            volumes_cm3=RegionVolumesOut(**summary.volumes_cm3),
            total_cm3=summary.total_cm3,
        )


class CaseListOut(BaseModel):
    """List wrapper for the sample cases."""

    cases: list[CaseSummaryOut]


class SegmentationOut(BaseModel):
    """Predicted volumes of one segmented case, shaped like ``CaseSummaryOut``."""

    case_id: str
    seconds: float
    volumes_cm3: RegionVolumesOut
    total_cm3: float

    @classmethod
    def from_domain(cls, result: SegmentationResult) -> SegmentationOut:
        """Present a segmentation result."""
        return cls(
            case_id=result.case_id,
            seconds=result.seconds,
            volumes_cm3=RegionVolumesOut(**result.volumes_cm3),
            total_cm3=result.total_cm3,
        )
