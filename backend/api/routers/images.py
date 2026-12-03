"""Scan history and report HTTP routes."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import FileResponse, Response

from ...schemas.scan import ScanListOut, ScanOut
from ..dependencies import CurrentUserDep, ReportServiceDep, ScanServiceDep

router = APIRouter(prefix="/images", tags=["images"])


@router.get("", response_model=ScanListOut)
def list_scans(current_user: CurrentUserDep, scans: ScanServiceDep) -> ScanListOut:
    """List all active scans for the authenticated user."""
    return ScanListOut(
        images=[
            ScanOut.model_validate(scan) for scan in scans.list_for_user(current_user)
        ]
    )


@router.get("/{image_id}", response_class=FileResponse)
def get_scan_file(
    image_id: int, current_user: CurrentUserDep, scans: ScanServiceDep
) -> FileResponse:
    """Return the stored image file for an owned scan."""
    scan = scans.get_owned_scan(current_user, image_id)
    return FileResponse(str(scan.filepath), media_type=str(scan.mime_type))


@router.delete("/{image_id}")
def delete_scan(
    image_id: int, current_user: CurrentUserDep, scans: ScanServiceDep
) -> dict[str, str]:
    """Soft-delete an owned scan."""
    scans.soft_delete(current_user, image_id)
    return {"message": "Scan deleted"}


@router.get("/{image_id}/report", response_class=Response)
def generate_report(
    image_id: int,
    current_user: CurrentUserDep,
    scans: ScanServiceDep,
    reports: ReportServiceDep,
) -> Response:
    """Generate a PDF report for an owned scan."""
    scan = scans.get_owned_scan(current_user, image_id)
    return Response(
        content=reports.generate(scan),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename={scan.number}-report.pdf",
        },
    )
