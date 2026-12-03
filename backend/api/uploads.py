"""Image upload intake: size cap, MIME family, and decodable image content.

Uploads are validated at the HTTP edge; services only ever see plain bytes.
"""

from __future__ import annotations

import io
from typing import Annotated, Protocol

from fastapi import Depends, File, UploadFile
from PIL import Image as PILImage

from ..domain.errors import PayloadTooLargeError, ValidationError
from ..services.prediction_service import ImageUpload
from .dependencies import SettingsDep

_CHUNK_BYTES = 64 * 1024
# MRI slices are ~512 px; a pixel cap stops small files that decode to huge
# tensors (Pillow's own bomb check only fires near 179M pixels).
MAX_IMAGE_SIDE = 4096
MAX_IMAGE_PIXELS = MAX_IMAGE_SIDE * MAX_IMAGE_SIDE


class UploadStream(Protocol):
    """What the reader needs from an upload; ``UploadFile`` provides it."""

    @property
    def content_type(self) -> str | None:
        """The declared MIME type, if any."""
        ...

    async def read(self, size: int = -1) -> bytes:
        """Read up to ``size`` bytes; empty at the end of the stream."""
        ...


async def read_image_upload(file: UploadStream, *, max_size_mb: int) -> bytes:
    """Read an image upload in 64 KiB chunks, enforcing every upload rule.

    Args:
        file: Incoming upload stream.
        max_size_mb: Upload size cap in megabytes.

    Returns:
        Raw file bytes.

    Raises:
        ValidationError: If the declared type is not ``image/*``, the upload is
            empty, or the bytes are not an image Pillow can decode.
        PayloadTooLargeError: If the stream exceeds ``max_size_mb`` or the
            image has more than ``MAX_IMAGE_PIXELS`` pixels.
    """
    if not file.content_type or not file.content_type.startswith("image/"):
        raise ValidationError("File must be an image")

    max_bytes = max_size_mb * 1024 * 1024
    chunks: list[bytes] = []
    total = 0
    while chunk := await file.read(_CHUNK_BYTES):
        total += len(chunk)
        if total > max_bytes:
            raise PayloadTooLargeError(f"File exceeds {max_size_mb} MB limit")
        chunks.append(chunk)
    if total == 0:
        raise ValidationError("Empty upload")

    contents = b"".join(chunks)
    try:
        with PILImage.open(io.BytesIO(contents)) as image:
            width, height = image.size
            image.verify()
    except (OSError, SyntaxError, PILImage.DecompressionBombError) as exc:
        raise ValidationError("File is not a valid image") from exc
    if width * height > MAX_IMAGE_PIXELS:
        raise PayloadTooLargeError(
            f"Image exceeds {MAX_IMAGE_SIDE}x{MAX_IMAGE_SIDE} pixels"
        )
    return contents


async def image_upload(
    file: Annotated[UploadFile, File(...)], settings: SettingsDep
) -> ImageUpload:
    """FastAPI dependency: the request's ``file`` field, validated."""
    contents = await read_image_upload(file, max_size_mb=settings.max_upload_size_mb)
    return ImageUpload(contents=contents, filename=file.filename)


ImageUploadDep = Annotated[ImageUpload, Depends(image_upload)]
