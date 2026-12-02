"""Image history and report HTTP routes."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import FileResponse, Response

from ...schemas.image import ImageList, ImageOut
from ..dependencies import CurrentUser, ImageServiceDep, ReportServiceDep

router = APIRouter(prefix="/images", tags=["images"])


@router.get("", response_model=ImageList)
def list_images(current_user: CurrentUser, images: ImageServiceDep) -> ImageList:
    """List all active images for the authenticated user."""
    scans = images.list_for_user(current_user)
    return ImageList(images=[ImageOut.model_validate(scan) for scan in scans])


@router.get("/{image_id}", response_class=FileResponse)
def get_image(
    image_id: int, current_user: CurrentUser, images: ImageServiceDep
) -> FileResponse:
    """Return the stored image file for an owned image."""
    image = images.get_owned_image(current_user, image_id)
    return FileResponse(str(image.filepath), media_type=str(image.mime_type))


@router.delete("/{image_id}")
def delete_image(
    image_id: int, current_user: CurrentUser, images: ImageServiceDep
) -> dict[str, str]:
    """Soft-delete an owned image."""
    images.soft_delete(current_user, image_id)
    return {"message": "Image deleted"}


@router.get("/{image_id}/report", response_class=Response)
def generate_report(
    image_id: int,
    current_user: CurrentUser,
    images: ImageServiceDep,
    reports: ReportServiceDep,
) -> Response:
    """Generate a PDF report for an owned detection result."""
    image = images.get_owned_image(current_user, image_id)
    return Response(
        content=reports.generate_pdf(image),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=report-{image.id}.pdf",
        },
    )
