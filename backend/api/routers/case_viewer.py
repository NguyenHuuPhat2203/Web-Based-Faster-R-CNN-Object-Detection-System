"""Case-viewer routes: BraTS sample cases with multi-region masks."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Query
from fastapi.responses import FileResponse, Response

from ...core.exceptions import NotFoundError
from ..dependencies import CaseStoreDep, CurrentUser, SegmentationServiceDep

router = APIRouter(prefix="/case-viewer", tags=["case-viewer"])

VolumeKindArg = Annotated[Literal["t1ce", "seg", "pred"], Query(alias="type")]


@router.get("/cases")
def list_cases(current_user: CurrentUser, store: CaseStoreDep) -> dict:
    """List sample cases with per-region tumor volumes (cm3), largest first."""
    return {"cases": store.list_cases()}


@router.get("/cases/{case_id}/volume", response_model=None)
def get_volume(
    case_id: str,
    current_user: CurrentUser,
    store: CaseStoreDep,
    kind: VolumeKindArg = "t1ce",
) -> FileResponse | Response:
    """Stream a NIfTI volume for client-side 3D rendering.

    ``pred`` is the model mask (uncompressed ``.nii``) and exists only after
    ``POST /cases/{case_id}/segment``.
    """
    if kind == "pred":
        data = store.mask_bytes(case_id)
        if data is None:
            raise NotFoundError("case not segmented")
        return Response(
            content=data,
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": f'attachment; filename="{case_id}_pred.nii"'
            },
        )
    return FileResponse(
        store.volume_path(case_id, kind),
        media_type="application/octet-stream",
        filename=f"{case_id}_{kind}.nii.gz",
    )


@router.get("/cases/{case_id}/slices/{z}")
def get_slice(
    case_id: str, z: int, current_user: CurrentUser, store: CaseStoreDep
) -> dict:
    """Return one slice as base64 PNGs (base T1-CE image + 3-region mask)."""
    return store.slice_payload(case_id, z=z)


@router.post("/cases/{case_id}/segment")
def segment_case(
    case_id: str, current_user: CurrentUser, segmentation: SegmentationServiceDep
) -> dict:
    """Run SwinUNETR 3D segmentation once per case; returns region volumes."""
    return segmentation.segment_case(case_id)
