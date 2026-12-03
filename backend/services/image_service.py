"""Image ownership and history business logic."""

from __future__ import annotations

from ..domain.entities import Image, User
from ..domain.errors import ForbiddenError, NotFoundError
from .ports import ScanHistory


class ImageService:
    """Manage user-owned image records."""

    def __init__(self, images: ScanHistory) -> None:
        """Wire the scan history store."""
        self._images = images

    def list_for_user(self, user: User) -> list[Image]:
        """Return all active images for a user."""
        return self._images.list_for_user(user.id)

    def get_owned_image(self, user: User, image_id: int) -> Image:
        """Return an image owned by the given user.

        Args:
            user: Authenticated user instance.
            image_id: Target image primary key.

        Returns:
            Owned image instance.

        Raises:
            NotFoundError: If the image does not exist or is deleted.
            ForbiddenError: If the image belongs to another user.
        """
        image = self._images.get(image_id)
        if image is None or image.deleted:
            raise NotFoundError("Image not found")
        if not image.is_owned_by(user):
            raise ForbiddenError("Not your image")
        return image

    def soft_delete(self, user: User, image_id: int) -> None:
        """Soft-delete an image owned by the user."""
        image = self.get_owned_image(user, image_id)
        image.soft_delete()
        self._images.save(image)
