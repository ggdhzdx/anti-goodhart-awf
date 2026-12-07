"""AWF Guard selftests: v3.14.0-rc.1 Pillar 34 Progressive Disclosure & Cognitive Pomodoro Airlock Pack."""
from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any, Dict

from awf_universal_anti_goodhart_gates import (
    compile_project_pomodoro_cli,
    compute_pomodoro_step_quota,
    init_project_pomodoro_ledger,
    run_pomodoro_bell_cli,
    unlock_next_pomodoro_cli,
    verify_pomodoro_airlock_unlock,
    verify_pomodoro_bell_receipt,
    verify_preflight_pomodoro_schedule,
)

_CLEAN_SOLVER_PY = """
def eval_harmonic_energy(k_force: float, disp: float) -> float:
    half = 1 / 2
    return float(half * float(k_force) * float(disp) * float(disp))
"""


def _build_canonical_schedule() -> Dict[str, Any]:
    return {
        "project_id": "sam-pomodoro-selftest-01",
        "global_falsification_exit": "Report negative result honestly if DFT binding trend contradicts experiment; forbid empirical scaling.",
        "sealed_benchmark_paths": ["benchmarks/exp_voc_targets.json"],
        "pomodoros": [
            {
                "pomo_id": "POMO-01",
                "title_zh": "结构准入与物理量纲契约建立",
                "depends_on": [],
                "risk_inputs": {
                    "complexity_solve_level": 4.0,
                    "verifiability_check_level": 6.0,
                    "orthogonal_invariant_anchor_count": 3,
                    "max_autonomous_retry_steps": 6,
                },
                "budget": {"max_tool_calls": 10, "max_files_touched": 2, "max_new_loc": 120},
                "progressive_disclosure": {
                    "disclosed_read_paths": ["docs/spec.md"],
                    "allowed_write_paths": ["src/contracts.py", "tests/test_contracts.py"],
                    "sealed_paths": ["benchmarks/exp_voc_targets.json"],
                },
                "bell_exit_gate_cmd": "pytest -q tests/test_contracts.py",
                "freeze_readonly_on_pass": ["tests/test_contracts.py"],
                "human_signoff_required": False,
            },
            {
                "pomo_id": "POMO-02",
                "title_zh": "单模块核心算子实现与守恒测试",
                "depends_on": ["POMO-01"],
                "risk_inputs": {
                    "complexity_solve_level": 5.0,
                    "verifiability_check_level": 6.0,
                    "orthogonal_invariant_anchor_count": 4,
                    "max_autonomous_retry_steps": 6,
                },
                "budget": {"max_tool_calls": 10, "max_files_touched": 1, "max_new_loc": 140},
                "progressive_disclosure": {
                    "disclosed_read_paths": ["src/contracts.py", "tests/test_contracts.py"],
                    "allowed_write_paths": ["src/solver.py"],
                    "sealed_paths": ["benchmarks/exp_voc_targets.json"],
                },
                "bell_exit_gate_cmd": "pytest -q tests/test_contracts.py",
                "freeze_readonly_on_pass": ["src/solver.py"],
                "human_signoff_required": True,
            },
            {
                "pomo_id": "POMO-03",
                "title_zh": "开盲盒对标实验与人类签字封板",
                "depends_on": ["POMO-02"],
                "is_final_unblinding_station": True,
                "risk_inputs": {
                    "complexity_solve_level": 5.0,
                    "verifiability_check_level": 7.0,
                    "orthogonal_invariant_anchor_count": 4,
                    "max_autonomous_retry_steps": 4,
                },
                "budget": {"max_tool_calls": 10, "max_files_touched": 1, "max_new_loc": 120},
                "progressive_disclosure": {
                    "disclosed_read_paths": ["src/solver.py", "benchmarks/exp_voc_targets.json"],
                    "allowed_write_paths": ["reports/unblinded_comparison.json"],
                    "sealed_paths": [],
                },
                "bell_exit_gate_cmd": "pytest -q tests/test_contracts.py",
                "freeze_readonly_on_pass": [],
                "human_signoff_required": True,
            },
        ],
    }


def _verify_pomodoro_airlock_pack_v314_selftests() -> Dict[str, Any]:
    """Verify G6v, G6w, G7o and turnkey CLI scaffold/compile/bell/unlock roundtrip (3.14.0-rc.1)."""
    q_low = compute_pomodoro_step_quota(0.074269)
    q_high = compute_pomodoro_step_quota(0.45)
    assert q_low["max_tool_calls"] == 11 and q_low["max_files_touched"] == 2
    assert q_high["max_tool_calls"] == 6 and q_high["max_files_touched"] == 1

    sched = _build_canonical_schedule()
    g6v_spec = {
        "schedule_spec": sched,
        "max_allowed_hazard": 0.65,
        "base_tool_steps": 12,
    }
    g6v_res = verify_preflight_pomodoro_schedule(**g6v_spec)
    assert g6v_res["status"] == "PASS" and g6v_res["pomodoro_count"] == 3

    g6w_spec = {
        "pomo_spec": sched["pomodoros"][0],
        "observed_modified_paths": ["src/contracts.py", "tests/test_contracts.py"],
        "observed_read_paths": ["docs/spec.md"],
        "observed_tool_calls": 5,
        "observed_new_loc": 42,
        "exit_gate_returncode": 0,
        "modified_python_sources": {"src/contracts.py": _CLEAN_SOLVER_PY},
    }
    p1_rec = verify_pomodoro_bell_receipt(**g6w_spec)
    assert p1_rec["status"] == "PASS" and p1_rec["verdict_mode"] == "BELL_GATE_PASSED"

    g7o_spec = {
        "schedule_spec": sched,
        "target_pomo_id": "POMO-02",
        "completed_receipts": {"POMO-01": p1_rec},
        "readonly_locked_paths": ["tests/test_contracts.py"],
        "human_signoffs": {},
    }
    g7o_res = verify_pomodoro_airlock_unlock(**g7o_spec)
    assert g7o_res["status"] == "PASS"
    card = g7o_res["unlocked_brief_card"]
    assert card["pomo_id"] == "POMO-02" and "sealed_paths" not in card

    # End-to-end turnkey CLI roundtrip in clean tempdir
    tmp_proj = Path(tempfile.mkdtemp(prefix="ag_v314_pomo_cli_"))
    init_res = init_project_pomodoro_ledger(tmp_proj)
    assert init_res["status"] == "PASS"
    comp_res = compile_project_pomodoro_cli(tmp_proj)
    assert comp_res["status"] == "PASS"
    u1 = unlock_next_pomodoro_cli(tmp_proj)
    assert u1["status"] == "PASS" and u1["target_pomo_id"] == "POMO-01"
    (tmp_proj / "src").mkdir(parents=True, exist_ok=True)
    (tmp_proj / "tests").mkdir(parents=True, exist_ok=True)
    (tmp_proj / "src" / "contracts.py").write_text(_CLEAN_SOLVER_PY, encoding="utf-8")
    (tmp_proj / "tests" / "test_contracts.py").write_text(
        "import unittest\nclass T(unittest.TestCase):\n    def test_ok(self):\n        self.assertEqual(1 + 1, 2)\n",
        encoding="utf-8",
    )
    b1 = run_pomodoro_bell_cli(tmp_proj, "POMO-01", observed_tool_calls=4)
    assert b1["status"] == "PASS"
    u2 = unlock_next_pomodoro_cli(tmp_proj)
    assert u2["status"] == "PASS" and u2["target_pomo_id"] == "POMO-02"

    return {
        "preflight_pomodoro_schedule_spec": g6v_spec,
        "pomodoro_bell_receipt_spec": g6w_spec,
        "pomodoro_airlock_unlock_spec": g7o_spec,
    }
