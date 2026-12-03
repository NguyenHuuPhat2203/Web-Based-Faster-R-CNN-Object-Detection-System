"""Case-viewer routes: BraTS sample cases with multi-region masks.

JSON bodies are versioned: ``/v2/case-viewer`` reports region volumes in one
shape (see ``schemas.case_viewer``). The binary routes (volume and slice) have
one version and stay under ``/case-viewer``, next to the deprecated v1 JSON
routes.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse, Response

from ...domain.cases import VolumeKind
from ...schemas.case_viewer import (
    CaseListOut,
    CaseListV1Out,
    CaseSummaryOut,
    CaseSummaryV1Out,
    SegmentationOut,
    SliceOut,
)
from ..dependencies import (
    CaseViewerServiceDep,
    SegmentationServiceDep,
    get_current_user,
)
from ..slice_images import render_slice

router = APIRouter(
    prefix="/case-viewer",
    tags=["case-viewer"],
    dependencies=[Depends(get_current_user)],
)
router_v2 = APIRouter(
    prefix="/v2/case-viewer",
    tags=["case-viewer-v2"],
    dependencies=[Depends(get_current_user)],
)

VolumeKindArg = Annotated[VolumeKind, Query(alias="type")]


@router_v2.get("/cases")
def list_cases(viewer: CaseViewerServiceDep) -> CaseListOut:
    """List sample cases with per-region tumor volumes (cm3), largest first."""
    return CaseListOut(
        cases=[CaseSummaryOut.from_domain(case) for case in viewer.list_cases()]
    )


@router_v2.post("/cases/{case_id}/segment")
def segment_case(case_id: str, segmentation: SegmentationServiceDep) -> SegmentationOut:
    """Run SwinUNETR 3D segmentation once per case; returns region volumes."""
    return SegmentationOut.from_domain(segmentation.segment_case(case_id))


@router.get("/cases", deprecated=True)
def list_cases_v1(viewer: CaseViewerServiceDep) -> CaseListV1Out:
    """Deprecated: ``GET /v2/case-viewer/cases`` keys volumes by region code."""
    return CaseListV1Out(
        cases=[CaseSummaryV1Out.from_domain(case) for case in viewer.list_cases()]
    )


@router.post("/cases/{case_id}/segment", deprecated=True)
def segment_case_v1(
    case_id: str, segmentation: SegmentationServiceDep
) -> SegmentationOut:
    """Deprecated alias of ``POST /v2/case-viewer/cases/{case_id}/segment``."""
    return segment_case(case_id, segmentation)


@router.get("/cases/{case_id}/volume", response_model=None)
def get_volume(
    case_id: str, viewer: CaseViewerServiceDep, kind: VolumeKindArg = "t1ce"
) -> FileResponse | Response:
    """Stream a NIfTI volume for client-side 3D rendering.

    ``pred`` is the model mask (uncompressed ``.nii``) and exists only after
    ``POST /v2/case-viewer/cases/{case_id}/segment``.
    """
    volume = viewer.get_volume(case_id, kind)
    if isinstance(volume.source, bytes):
        return Response(
            content=volume.source,
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": f'attachment; filename="{volume.filename}"'
            },
        )
    return FileResponse(
        volume.source,
        media_type="application/octet-stream",
        filename=volume.filename,
    )


@router.get("/cases/{case_id}/slices/{z}")
def get_slice(case_id: str, z: int, viewer: CaseViewerServiceDep) -> SliceOut:
    """Return one slice as base64 PNGs (base T1-CE image + 3-region mask)."""
    return render_slice(viewer.get_slice(case_id, z))
