"""Repository paths shared by every training script (one place, no duplicates)."""

from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_V1_ROOT = PROJECT_ROOT / "data" / "raw" / "v1"
DATASET_SMOKE_ROOT = PROJECT_ROOT / "data" / "raw" / "v1-smoke"
OUTPUTS_ROOT = PROJECT_ROOT / "training" / "outputs"
REGISTRY_ROOT = PROJECT_ROOT / "registry"
BRATS_DATA_DIR = PROJECT_ROOT / "data" / "BraTS2021_Training_Data"
WEIGHTS_DIR = PROJECT_ROOT / ".weights"
