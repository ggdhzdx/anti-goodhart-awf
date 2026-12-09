#!/usr/bin/env python3
"""Lightweight <0.15s CLI entrypoint for Pre-Code Physics Anchors (G1h) & Fast Operator Circuit-Breaker (G6x)."""
from __future__ import annotations

import sys
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from awf_guard.precode_physics_stubs import run_fast_physics_cli  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(run_fast_physics_cli())
