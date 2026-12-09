#!/usr/bin/env python3
"""Synchronize public-contract.json and module-map.json for Guard 3.16.0-rc.1 (co-located ADR 0022 script)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "registry.yaml").is_file())
SOURCE = ROOT / "components/skills/anti-goodhart-verification/releases/3.16.0-rc.1/source"
SCRIPTS = SOURCE / "scripts"
sys.path.insert(0, str(SCRIPTS))
from awf_guard import api  # noqa: E402

pub = json.loads((SOURCE / "public-contract.json").read_text(encoding="utf-8"))
pub["supported_names"] = sorted(set(api.__all__))
(SOURCE / "public-contract.json").write_text(json.dumps(pub, indent=2) + "\n", encoding="utf-8")

mmap = json.loads((SOURCE / "module-map.json").read_text(encoding="utf-8"))
for fn_name in (
    "FUNDAMENTAL_PHYSICS_CONSTANTS",
    "compute_closed_form_physics_expr",
    "fast_check_operator_cli",
    "init_physics_stubs_template_cli",
    "lock_physics_stubs_cli",
    "render_four_line_physics_stub_card",
    "verify_fast_operator_and_circuit_breaker",
    "verify_precode_physics_stubs_and_surrogate_kills",
):
    mmap["engine_owners"][fn_name] = "precode_physics_stubs"
if "internal_imports" in mmap:
    mmap["internal_imports"]["precode_physics_stubs"] = [
        "ast_utils",
        "ratchet_and_hazard",
        "source_quality",
    ]
    for caller in ("scientific_stages", "cli", "api"):
        if caller in mmap["internal_imports"] and "precode_physics_stubs" not in mmap["internal_imports"][caller]:
            mmap["internal_imports"][caller].append("precode_physics_stubs")
(SOURCE / "module-map.json").write_text(json.dumps(mmap, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"status": "PASS", "supported_names": len(pub["supported_names"])}))
