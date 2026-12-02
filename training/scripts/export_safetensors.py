#!/usr/bin/env python3
"""Export a ``.pth`` checkpoint to ``.safetensors`` and promote to the registry."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from training.paths import REGISTRY_ROOT
from training.scripts.registry import FASTER_RCNN, RegistryGuardError


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--version", type=str, default="v1.0.0")
    parser.add_argument("--dataset-version", type=str, default="v1")
    parser.add_argument("--dataset-hash", type=str, default="")
    parser.add_argument("--map50", type=float, default=None)
    parser.add_argument("--map5095", type=float, default=None)
    parser.add_argument("--registry-root", type=Path, default=REGISTRY_ROOT)
    parser.add_argument("--i-know", action="store_true", help="Allow v1.0.0")
    args = parser.parse_args(argv)

    try:
        out = FASTER_RCNN.promote(
            checkpoint=args.checkpoint,
            version=args.version,
            dataset_version=args.dataset_version,
            dataset_hash=args.dataset_hash,
            map50=args.map50,
            map5095=args.map5095,
            registry_root=args.registry_root,
            i_know=args.i_know,
        )
    except RegistryGuardError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(f"Promoted Faster R-CNN to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
