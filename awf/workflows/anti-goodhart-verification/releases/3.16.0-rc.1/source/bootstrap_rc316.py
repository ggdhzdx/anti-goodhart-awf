#!/usr/bin/env python3
"""Bootstrap unregistered Guard 3.16.0-rc.1 and Verifier 1.0.0-rc.11 source trees (ADR 0022 co-located)."""
from __future__ import annotations

import shutil
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "registry.yaml").is_file())

PAIRS = [
    (
        ROOT / "components/skills/anti-goodhart-verification/releases/3.15.0-rc.1/source",
        ROOT / "components/skills/anti-goodhart-verification/releases/3.16.0-rc.1/source",
    ),
    (
        ROOT / "components/tools/awf-repository-verifier/releases/1.0.0-rc.10/source",
        ROOT / "components/tools/awf-repository-verifier/releases/1.0.0-rc.11/source",
    ),
]


def main() -> int:
    for src, dst in PAIRS:
        if dst.exists():
            shutil.rmtree(dst)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        print(f"Cloned {src.relative_to(ROOT)} -> {dst.relative_to(ROOT)}")

    wf_prev = ROOT / "workflows/anti-goodhart-verification/releases/3.15.0-rc.1/source"
    wf_curr = ROOT / "workflows/anti-goodhart-verification/releases/3.16.0-rc.1/source"
    for helper in ("release_hashes.py", "refresh_fixture_policy.py", "ag_review_rc315.py"):
        shutil.copy2(wf_prev / helper, wf_curr / helper)
        print(f"Copied workflow helper {helper}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
