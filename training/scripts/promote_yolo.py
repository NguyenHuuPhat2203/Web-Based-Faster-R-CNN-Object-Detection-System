#!/usr/bin/env python3
"""Promote a YOLOv8 ``.pt`` checkpoint into the model registry."""

from __future__ import annotations

from training.scripts.promote_checkpoint import build_parser, run
from training.scripts.registry import YOLO


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    args = build_parser(__doc__, default_version="v1.0.0").parse_args(argv)
    return run(YOLO, args)


if __name__ == "__main__":
    raise SystemExit(main())
