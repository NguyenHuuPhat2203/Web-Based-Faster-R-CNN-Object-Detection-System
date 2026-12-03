#!/usr/bin/env python3
"""Evaluate a Faster R-CNN checkpoint on a YOLO-format validation set (loss only)."""

from __future__ import annotations

import argparse
from pathlib import Path

from torch.utils.data import DataLoader

from ml.core.device import get_device
from ml.models.faster_rcnn import create_faster_rcnn, load_state_dict
from training.data.dataset import YoloDetectionDataset, detection_collate
from training.paths import DATASET_V1_ROOT
from training.trainer.trainer import evaluate_loss

_VALID_ROOT = DATASET_V1_ROOT / "valid"


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--images", type=Path, default=_VALID_ROOT / "images")
    parser.add_argument("--labels", type=Path, default=_VALID_ROOT / "labels")
    parser.add_argument("--batch-size", type=int, default=2)
    args = parser.parse_args(argv)

    device = get_device()
    model = create_faster_rcnn(pretrained=False)
    load_state_dict(model, args.checkpoint, device=device)
    model.to(device)

    dataset = YoloDetectionDataset(args.images, args.labels)
    loader = DataLoader(
        dataset,
        batch_size=args.batch_size,
        shuffle=False,
        collate_fn=detection_collate,
    )
    val_loss = evaluate_loss(model, loader, device)
    print(f"val_loss={val_loss:.6f} images={len(dataset)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
