"""Compute-device selection shared by serving, training, and segmentation."""

from __future__ import annotations

import torch


def get_device() -> torch.device:
    """Return the CUDA device when available, otherwise the CPU."""
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")
