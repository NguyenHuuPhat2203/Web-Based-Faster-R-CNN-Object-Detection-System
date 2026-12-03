"""Repository paths shared by every training script (one place, no duplicates)."""

from __future__ import annotations

from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
DATASET_V1_DIR = PROJECT_DIR / "data" / "raw" / "v1"
DATASET_SMOKE_DIR = PROJECT_DIR / "data" / "raw" / "v1-smoke"
OUTPUTS_DIR = PROJECT_DIR / "training" / "outputs"
REGISTRY_DIR = PROJECT_DIR / "registry"
BRATS_DATA_DIR = PROJECT_DIR / "data" / "BraTS2021_Training_Data"
WEIGHTS_DIR = PROJECT_DIR / ".weights"
