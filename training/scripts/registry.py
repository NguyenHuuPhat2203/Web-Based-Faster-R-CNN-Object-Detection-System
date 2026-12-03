"""Registry writer: the one place a model entry lands in the model registry.

All promote paths (Faster R-CNN checkpoint / Hugging Face / YOLO) write
through this module so the version guard, git-commit stamp, and metadata
shape live once. Sources vary only in how weights are converted.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from ml.core.constants import FASTER_RCNN_WEIGHTS, YOLO_WEIGHTS
from training.paths import PROJECT_DIR

PRODUCTION_VERSION = "v1.0.0"
_VERSION_RE = re.compile(r"^v[0-9]+(?:\.[0-9]+){1,2}(?:-[A-Za-z0-9.]+)?$")


class RegistryGuardError(ValueError):
    """Raised when a promote would overwrite the production slot unconfirmed."""


def _git_commit() -> str:
    """Return current git commit hash or 'unknown'."""
    try:
        return (
            subprocess.check_output(
                ["git", "rev-parse", "HEAD"],
                cwd=PROJECT_DIR,
                stderr=subprocess.DEVNULL,
            )
            .decode()
            .strip()
        )
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def ensure_promotable(version: str, *, i_know: bool) -> None:
    """Validate a registry version name and guard the production slot.

    Raises:
        RegistryGuardError: If the version is malformed, or is the production
            version and ``i_know`` is false.
    """
    if not _VERSION_RE.fullmatch(version):
        raise RegistryGuardError(f"Invalid registry version: {version}")
    if version == PRODUCTION_VERSION and not i_know:
        raise RegistryGuardError(
            f"Refusing to promote to {PRODUCTION_VERSION} without --i-know "
            "(use a smoke version, or pass --i-know)."
        )


@dataclass(frozen=True)
class PromotionRequest:
    """One promote run: the weights to publish and the facts recorded with them.

    Attributes:
        checkpoint: Source weights file.
        version: Version directory name (``v1.0.0`` requires ``i_know``).
        registry_dir: Registry root directory.
        dataset_version: Dataset version label recorded in metadata.
        dataset_hash: Dataset hash recorded in metadata.
        map50: Reported mAP at IoU 0.5, if measured.
        map50_95: Reported mAP at IoU 0.5 to 0.95, if measured.
        i_know: Explicit confirmation to write the production slot.
    """

    checkpoint: Path
    version: str
    registry_dir: Path
    dataset_version: str = "v1"
    dataset_hash: str = ""
    map50: float | None = None
    map50_95: float | None = None
    i_know: bool = False

    @property
    def reported_metrics(self) -> dict[str, float | None]:
        """Every metric the run reported, keyed by its registry name."""
        return {"map50": self.map50, "map50_95": self.map50_95}


def _convert_to_safetensors(src: Path, dest: Path) -> None:
    """Load a torch checkpoint, check it fits the served model, save safetensors.

    Raises:
        RuntimeError: If keys or shapes do not match the Faster R-CNN head the
            backend loads (e.g. wrong class count or ``module.`` prefixes).
    """
    # Imported here so promoting a YOLO checkpoint does not load torch.
    from safetensors.torch import save_file

    from ml.models.faster_rcnn import create_faster_rcnn, read_state_dict

    state = read_state_dict(src)
    create_faster_rcnn(pretrained=False).load_state_dict(state, strict=True)
    # safetensors requires contiguous CPU tensors
    save_file({k: v.contiguous().cpu() for k, v in state.items()}, str(dest))


@dataclass(frozen=True)
class ModelPromotion:
    """How one model key is promoted: weights file name, metrics, converter."""

    model_key: str
    weights_name: str
    metric_names: tuple[str, ...]
    convert: Callable[[Path, Path], None] | None = None

    def promote(self, request: PromotionRequest) -> Path:
        """Write this model's registry entry; returns the promoted weights path.

        Raises:
            RegistryGuardError: If the version is unsafe or would overwrite
                production without ``request.i_know``.
        """
        ensure_promotable(request.version, i_know=request.i_know)
        out_dir = self._version_dir(request)
        out_dir.mkdir(parents=True, exist_ok=True)
        weights = out_dir / self.weights_name
        if self.convert is None:
            shutil.copy2(request.checkpoint, weights)
        else:
            self.convert(request.checkpoint, weights)
        self._write_metadata(weights, request)
        return weights

    def _version_dir(self, request: PromotionRequest) -> Path:
        """Return ``<root>/<model_key>/<version>``; refuse paths outside the root."""
        root = request.registry_dir.resolve()
        out_dir = (root / self.model_key / request.version).resolve()
        if not out_dir.is_relative_to(root):
            raise RegistryGuardError(
                f"Registry path escapes root: {out_dir} (root={root})"
            )
        return out_dir

    def _write_metadata(self, weights: Path, request: PromotionRequest) -> None:
        """Record provenance and this model's metrics next to the weights."""
        with weights.open("rb") as fh:
            weights_sha256 = hashlib.file_digest(fh, "sha256").hexdigest()
        reported = request.reported_metrics
        metadata = {
            "model_key": self.model_key,
            "version": request.version,
            "dataset_version": request.dataset_version,
            "dataset_hash": request.dataset_hash,
            "metrics": {name: reported[name] for name in self.metric_names},
            "git_commit": _git_commit(),
            "created_at": datetime.now(UTC).isoformat(),
            "weights": weights.name,
            "weights_sha256": weights_sha256,
            "source_checkpoint": request.checkpoint.as_posix(),
        }
        (weights.parent / "metadata.json").write_text(
            json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
        )


FASTER_RCNN = ModelPromotion(
    model_key="faster_rcnn",
    weights_name=FASTER_RCNN_WEIGHTS,
    metric_names=("map50", "map50_95"),
    convert=_convert_to_safetensors,
)
YOLO = ModelPromotion(
    model_key="yolo", weights_name=YOLO_WEIGHTS, metric_names=("map50",)
)
MODEL_PROMOTIONS = {m.model_key: m for m in (FASTER_RCNN, YOLO)}
