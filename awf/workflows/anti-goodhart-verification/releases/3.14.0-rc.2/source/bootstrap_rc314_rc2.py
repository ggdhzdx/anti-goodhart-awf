#!/usr/bin/env python3
"""Bootstrap immutable successor source tree for Guard 3.14.0-rc.2 from frozen 3.14.0-rc.1 (ADR 0022)."""
from __future__ import annotations

import json
import os
import shutil
import stat
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "registry.yaml").is_file())
GUARD_PREV = ROOT / "components/skills/anti-goodhart-verification/releases/3.14.0-rc.1/source"
GUARD_NEXT = ROOT / "components/skills/anti-goodhart-verification/releases/3.14.0-rc.2/source"


def copy_clean_tree(src: Path, dst: Path) -> int:
    if dst.exists():
        raise RuntimeError(f"Target source tree already exists: {dst}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        src,
        dst,
        symlinks=True,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"),
    )
    for item in dst.rglob("*"):
        if not item.is_symlink():
            try:
                mode = item.stat().st_mode
                os.chmod(item, mode | stat.S_IWUSR)
            except OSError:
                pass
    return sum(1 for p in dst.rglob("*") if p.is_file())


def main() -> int:
    guard_files = copy_clean_tree(GUARD_PREV, GUARD_NEXT)
    print(
        json.dumps(
            {
                "status": "PASS",
                "guard_next": str(GUARD_NEXT.relative_to(ROOT)),
                "guard_copied_files": guard_files,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
