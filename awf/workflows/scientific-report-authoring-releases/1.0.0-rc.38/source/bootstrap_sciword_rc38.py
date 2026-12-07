#!/usr/bin/env python3
"""Bootstrap immutable successor source trees for SciWord 1.0.0-rc.38 (ADR 0022)."""
from __future__ import annotations

import json
import os
import shutil
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PAIRS = (
    (
        ROOT / "components/skills/build-scientific-docx/releases/1.0.0-rc.14/source",
        ROOT / "components/skills/build-scientific-docx/releases/1.0.0-rc.15/source",
    ),
    (
        ROOT / "components/skills/author-plain-mechanism-brief/releases/1.0.0-rc.24/source",
        ROOT / "components/skills/author-plain-mechanism-brief/releases/1.0.0-rc.25/source",
    ),
)


def copy_clean_tree(src: Path, dst: Path) -> int:
    if dst.exists():
        raise RuntimeError(f"Target already exists: {dst}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        src,
        dst,
        symlinks=True,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"),
    )
    for item in dst.rglob("*"):
        if not item.is_symlink():
            os.chmod(item, item.stat().st_mode | stat.S_IWUSR)
    return sum(1 for p in dst.rglob("*") if p.is_file())


def main() -> int:
    counts = {}
    for src, dst in PAIRS:
        counts[str(dst.relative_to(ROOT))] = copy_clean_tree(src, dst)
    legacy_pub = ROOT / "components/skills/author-plain-mechanism-brief/releases/1.0.0-rc.25/source/scripts/audit_and_publish_sciword_rc37.py"
    stale_rc37 = ROOT / "workflows/scientific-report-authoring-releases/1.0.0-rc.38/source/audit_and_publish_sciword_rc38.py"
    if legacy_pub.is_file() and not stale_rc37.exists():
        shutil.copy2(legacy_pub, stale_rc37)
        legacy_pub.unlink()
    print(json.dumps({"status": "PASS", "bootstrapped": counts}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
