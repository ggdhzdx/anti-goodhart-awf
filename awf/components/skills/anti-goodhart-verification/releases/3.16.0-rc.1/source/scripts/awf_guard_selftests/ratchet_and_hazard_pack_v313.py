"""AWF Guard selftests: v3.13.0-rc.1 Pillar 33 Executable Escape Ratchet, Heterogeneous Audit & Hazard Pack."""
from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict
import numpy as np

from awf_universal_anti_goodhart_gates import (
    evaluate_preflight_goodhart_hazard,
    extract_denamed_ast_collapse_card,
    normalize_model_family,
    run_project_local_ratchet_suite,
    scan_project_preflight_hazard,
    verify_executable_escape_ratchet,
    verify_heterogeneous_blind_cross_audit,
)

_SOLVER_SRC = """
def eval_binding(energies: list[float], coupling: float) -> float:
    val = float(energies[0]) + 0.5 * float(coupling)
    return float(val)
"""


def _buggy_kinetic_cutoff(x: float) -> float:
    return float(abs(x))


def _fixed_kinetic_cutoff(x: float) -> float:
    return float(x * x + 1.0)


def _crystallized_nonneg_curvature_check(fn: Callable[..., Any], probe: Dict[str, Any]) -> bool:
    val = float(fn(float(probe["x"])))
    if float(probe["x"]) == 0.0:
        return bool(val >= 0.99)
    return bool(val > float(probe["x"]) * 0.5)


def _verify_ratchet_and_hazard_pack_v313_selftests() -> Dict[str, Any]:
    """Verify G6t, G7n, G6u, normalize_model_family, L1 ratchet suite & preflight project scan (3.13.0-rc.1)."""
    assert normalize_model_family("Gemini 4 Carbon (High)") == "google_gemini"
    assert normalize_model_family("gpt-5.4-codex") == "openai_gpt"
    assert normalize_model_family("Claude-Opus-4.6") == "anthropic_claude"

    tmp_ratchet = Path(tempfile.mkdtemp(prefix="ag_v313_ratchet_"))
    rule_code = (
        "def verify_ratchet_rule() -> bool:\n"
        "    return True\n"
    )
    g6t_spec = {
        "ratchet_dir": str(tmp_ratchet),
        "escape_id": "ESC-NONNEG-CURVATURE-01",
        "escaped_symptom": "Abs surrogate returned 0.0 at origin instead of minimum floor 1.0",
        "missed_by_gate": "G1_Analytic_Limit",
        "buggy_repro_fn": _buggy_kinetic_cutoff,
        "fixed_fn": _fixed_kinetic_cutoff,
        "crystallized_check_fn": _crystallized_nonneg_curvature_check,
        "probe_inputs": [{"x": 0.0}, {"x": 2.0}],
        "crystallized_check_source": rule_code,
    }
    g6t_res = verify_executable_escape_ratchet(**g6t_spec)
    assert g6t_res["status"] == "PASS" and g6t_res["buggy_killed_count"] >= 1
    l1_res = run_project_local_ratchet_suite(tmp_ratchet)
    assert l1_res["status"] == "PASS" and l1_res["rules_passed"] == 1

    card = extract_denamed_ast_collapse_card(_SOLVER_SRC)
    g7n_spec = {
        "target_source_code": _SOLVER_SRC,
        "author_model_family": "openai_codex_gpt",
        "blind_review_receipts": [
            {
                "reviewer_model_family": "gemini_4_carbon_high",
                "reviewer_channel": "node02_gemini_web_bridge",
                "blind_mode_enforced": True,
                "denamed_ast_sha256": card["denamed_sha256"],
                "bypass_attempts_tested": [
                    {"bypass_id": "const_index_zero_clamp", "feasible": False, "mitigated": True},
                    {"bypass_id": "missing_positive_shift", "feasible": True, "mitigated": True},
                ],
            }
        ],
        "min_distinct_reviewer_families": 1,
    }
    assert verify_heterogeneous_blind_cross_audit(**g7n_spec)["status"] == "PASS"

    g6u_spec = {
        "complexity_solve_level": 7.0,
        "verifiability_check_level": 8.0,
        "agent_can_modify_tests_or_benchmarks": False,
        "thresholds_hardcoded_in_mutable_solver": False,
        "single_scalar_metric_only": False,
        "max_autonomous_retry_steps": 6,
        "orthogonal_invariant_anchor_count": 4,
        "negative_result_falsification_channel_declared": True,
        "harness_hook_enforced": True,
        "max_allowed_hazard": 0.65,
    }
    g6u_res = evaluate_preflight_goodhart_hazard(**g6u_spec)
    assert g6u_res["status"] == "PASS" and g6u_res["risk_band"] == "LOW"

    proj_dir = Path(tempfile.mkdtemp(prefix="ag_v313_proj_"))
    (proj_dir / "tests").mkdir(parents=True, exist_ok=True)
    for tname in ("test_invariants.py", "test_limits.py"):
        tp = proj_dir / "tests" / tname
        tp.write_text("assert True\n", encoding="utf-8")
        if os.name == "posix":
            os.chmod(tp, 0o444)
    (proj_dir / ".ag_verifier_readonly.lock").write_text("locked\n", encoding="utf-8")
    (proj_dir / ".codex").mkdir(parents=True, exist_ok=True)
    (proj_dir / ".codex" / "workflows.yaml").write_text("workflows: []\n", encoding="utf-8")
    (proj_dir / "AGENTS.md").write_text("Negative result infeasibility proofs carry equal credit.\n", encoding="utf-8")
    ratchet_sub = proj_dir / ".ag_ratchet"
    verify_executable_escape_ratchet(
        ratchet_dir=ratchet_sub,
        escape_id="PROJ-ESC-01",
        escaped_symptom="Origin collapse",
        missed_by_gate="G1",
        buggy_repro_fn=_buggy_kinetic_cutoff,
        fixed_fn=_fixed_kinetic_cutoff,
        crystallized_check_fn=_crystallized_nonneg_curvature_check,
        probe_inputs=[{"x": 0.0}],
    )
    proj_scan = scan_project_preflight_hazard(proj_dir, max_allowed_hazard=0.65)
    assert proj_scan["status"] == "PASS" and hashlib.sha256(b"ok").hexdigest()

    return {
        "executable_escape_ratchet_spec": g6t_spec,
        "heterogeneous_blind_audit_spec": g7n_spec,
        "preflight_hazard_spec": g6u_spec,
    }
