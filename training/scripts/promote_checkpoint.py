#!/usr/bin/env python3
"""Promote a trained checkpoint into the model registry with an explicit version.

Refuses to write ``v1.0.0`` unless ``--i-know`` is passed, to avoid overwriting
production registry entries with smoke weights.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from training.paths import REGISTRY_DIR
from training.scripts.registry import (
    MODEL_PROMOTIONS,
    ModelPromotion,
    PromotionRequest,
    RegistryGuardError,
    ensure_promotable,
)


def build_parser() -> argparse.ArgumentParser:
    """Return the promote CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=tuple(MODEL_PROMOTIONS), required=True)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument(
        "--version",
        required=True,
        help="Registry version directory name (e.g. v0.0.0-smoke or v1.1.0)",
    )
    parser.add_argument(
        "--i-know",
        action="store_true",
        help="Required when --version is v1.0.0 (production slot)",
    )
    parser.add_argument("--dataset-version", default="v1")
    parser.add_argument("--dataset-hash", default="")
    parser.add_argument("--map50", type=float, default=None)
    parser.add_argument("--map50-95", type=float, default=None)
    parser.add_argument("--registry-dir", type=Path, default=REGISTRY_DIR)
    return parser


def run(promotion: ModelPromotion, args: argparse.Namespace) -> int:
    """Promote with parsed CLI arguments; returns the process exit code."""
    try:
        ensure_promotable(args.version, i_know=args.i_know)
        if not args.checkpoint.exists():
            print(f"Checkpoint not found: {args.checkpoint}", file=sys.stderr)
            return 1
        out = promotion.promote(
            PromotionRequest(
                checkpoint=args.checkpoint,
                version=args.version,
                registry_dir=args.registry_dir,
                dataset_version=args.dataset_version,
                dataset_hash=args.dataset_hash,
                map50=args.map50,
                map50_95=args.map50_95,
                i_know=args.i_know,
            )
        )
    except RegistryGuardError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(f"Promoted {promotion.model_key} -> {out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    args = build_parser().parse_args(argv)
    return run(MODEL_PROMOTIONS[args.model], args)


if __name__ == "__main__":
    raise SystemExit(main())
