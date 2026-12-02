"""On-disk storage for uploaded scan files."""

from __future__ import annotations

import uuid
from pathlib import Path


class ScanFileStorage:
    """Store scan files as ``<root>/<user_id>/<random hex><extension>``."""

    def __init__(self, root: Path) -> None:
        """Use ``root`` as the upload directory."""
        self._root = root

    def save(self, user_id: int, contents: bytes, extension: str) -> Path:
        """Write ``contents`` under the user's directory and return the path."""
        user_dir = self._root / str(user_id)
        user_dir.mkdir(parents=True, exist_ok=True)
        path = user_dir / f"{uuid.uuid4().hex}{extension}"
        path.write_bytes(contents)
        return path
