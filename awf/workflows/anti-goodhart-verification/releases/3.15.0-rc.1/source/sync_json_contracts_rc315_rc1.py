#!/usr/bin/env python3
"""Synchronize public-contract.json and module-map.json for Guard 3.15.0-rc.1 (co-located ADR 0022 script)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "registry.yaml").is_file())
SOURCE = ROOT / "components/skills/anti-goodhart-verification/releases/3.15.0-rc.1/source"
SCRIPTS = SOURCE / "scripts"
sys.path.insert(0, str(SCRIPTS))
from awf_guard import api  # noqa: E402

pub = json.loads((SOURCE / "public-contract.json").read_text(encoding="utf-8"))
pub["supported_names"] = sorted(set(api.__all__))
(SOURCE / "public-contract.json").write_text(json.dumps(pub, indent=2) + "\n", encoding="utf-8")

mmap = json.loads((SOURCE / "module-map.json").read_text(encoding="utf-8"))
for fn_name in (
    "compile_project_pomodoro_cli",
    "compute_pomodoro_step_quota",
    "export_pomodoro_blind_card_cli",
    "init_project_pomodoro_ledger",
    "run_pomodoro_bell_cli",
    "unlock_next_pomodoro_cli",
    "verify_pomodoro_airlock_unlock",
    "verify_pomodoro_bell_receipt",
    "verify_preflight_pomodoro_schedule",
):
    mmap["engine_owners"][fn_name] = "pomodoro_airlock"
if "internal_imports" in mmap:
    mmap["internal_imports"]["pomodoro_airlock"] = [
        "gedanken_and_boundary",
        "post_hoc_redteam",
        "ratchet_and_hazard",
        "source_quality",
        "test_quality",
    ]
    for caller in ("scientific_stages", "cli", "api"):
        if caller in mmap["internal_imports"] and "pomodoro_airlock" not in mmap["internal_imports"][caller]:
            mmap["internal_imports"][caller].append("pomodoro_airlock")
(SOURCE / "module-map.json").write_text(json.dumps(mmap, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"status": "PASS", "supported_names": len(pub["supported_names"])}))
