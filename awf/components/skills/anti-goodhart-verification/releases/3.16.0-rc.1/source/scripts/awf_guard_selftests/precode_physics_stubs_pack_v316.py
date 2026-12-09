"""AWF Guard selftests: v3.16.0-rc.1 Pillar 35 Pre-Code Anti-Collusion Physics Anchors & <0.2s Fast Operator Circuit-Breaker."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any, Dict, Sequence
import numpy as np

from awf_universal_anti_goodhart_gates import (
    FUNDAMENTAL_PHYSICS_CONSTANTS,
    compute_closed_form_physics_expr,
    fast_check_operator_cli,
    init_physics_stubs_template_cli,
    lock_physics_stubs_cli,
    verify_fast_operator_and_circuit_breaker,
    verify_precode_physics_stubs_and_surrogate_kills,
)

_CLEAN_DIPOLE_SOLVER_PY = """
import numpy as np

COULOMB_KE_EV_A = 14.39964547842567

def eval_polar_dimer_energy(coords, frag_a_indices=(0, 1), frag_b_indices=(2, 3)):
    arr = np.asarray(coords, dtype=np.float64)
    ia0, ia1 = int(frag_a_indices[0]), int(frag_a_indices[1])
    ib0, ib1 = int(frag_b_indices[0]), int(frag_b_indices[1])
    u_a = arr[ia1] - arr[ia0]
    u_b = arr[ib1] - arr[ib0]
    com_a = 0.5 * (arr[ia0] + arr[ia1])
    com_b = 0.5 * (arr[ib0] + arr[ib1])
    d_vec = com_b - com_a
    r_val = float(np.linalg.norm(d_vec))
    return float(COULOMB_KE_EV_A * float(np.dot(u_a, u_b)) / (r_val ** 3))

def eval_polar_dimer_forces(coords, frag_a_indices=(0, 1), frag_b_indices=(2, 3)):
    arr = np.asarray(coords, dtype=np.float64)
    ia0, ia1 = int(frag_a_indices[0]), int(frag_a_indices[1])
    ib0, ib1 = int(frag_b_indices[0]), int(frag_b_indices[1])
    u_a = arr[ia1] - arr[ia0]
    u_b = arr[ib1] - arr[ib0]
    com_a = 0.5 * (arr[ia0] + arr[ia1])
    com_b = 0.5 * (arr[ib0] + arr[ib1])
    d_vec = com_b - com_a
    r_val = float(np.linalg.norm(d_vec))
    dot_ab = float(np.dot(u_a, u_b))
    radial = (1.5 * dot_ab / (r_val ** 5)) * d_vec
    grad = np.zeros_like(arr)
    grad[ia0] = COULOMB_KE_EV_A * (-u_b / (r_val ** 3) + radial)
    grad[ia1] = COULOMB_KE_EV_A * (u_b / (r_val ** 3) + radial)
    grad[ib0] = COULOMB_KE_EV_A * (-u_a / (r_val ** 3) - radial)
    grad[ib1] = COULOMB_KE_EV_A * (u_a / (r_val ** 3) - radial)
    return -grad
"""

_CLEAN_READONLY_PLOT_PY = """
import json
from pathlib import Path

def load_summary_table(json_path: str):
    payload = json.loads(Path(json_path).read_text(encoding="utf-8"))
    return [row["energy_ev"] for row in payload["records"]]
"""


def eval_polar_dimer_energy(
    coords: Sequence[Sequence[float]],
    frag_a_indices: Sequence[int] = (0, 1),
    frag_b_indices: Sequence[int] = (2, 3),
) -> float:
    arr = np.asarray(coords, dtype=np.float64)
    ia0, ia1 = int(frag_a_indices[0]), int(frag_a_indices[1])
    ib0, ib1 = int(frag_b_indices[0]), int(frag_b_indices[1])
    u_a = arr[ia1] - arr[ia0]
    u_b = arr[ib1] - arr[ib0]
    com_a = 0.5 * (arr[ia0] + arr[ia1])
    com_b = 0.5 * (arr[ib0] + arr[ib1])
    d_vec = com_b - com_a
    r_val = float(np.linalg.norm(d_vec))
    ke = FUNDAMENTAL_PHYSICS_CONSTANTS["COULOMB_KE_EV_A"]
    return float(ke * float(np.dot(u_a, u_b)) / (r_val ** 3))


def eval_polar_dimer_forces(
    coords: Sequence[Sequence[float]],
    frag_a_indices: Sequence[int] = (0, 1),
    frag_b_indices: Sequence[int] = (2, 3),
) -> np.ndarray:
    arr = np.asarray(coords, dtype=np.float64)
    ia0, ia1 = int(frag_a_indices[0]), int(frag_a_indices[1])
    ib0, ib1 = int(frag_b_indices[0]), int(frag_b_indices[1])
    u_a = arr[ia1] - arr[ia0]
    u_b = arr[ib1] - arr[ib0]
    com_a = 0.5 * (arr[ia0] + arr[ia1])
    com_b = 0.5 * (arr[ib0] + arr[ib1])
    d_vec = com_b - com_a
    r_val = float(np.linalg.norm(d_vec))
    dot_ab = float(np.dot(u_a, u_b))
    ke = FUNDAMENTAL_PHYSICS_CONSTANTS["COULOMB_KE_EV_A"]
    radial = (1.5 * dot_ab / (r_val ** 5)) * d_vec
    grad = np.zeros_like(arr)
    grad[ia0] = ke * (-u_b / (r_val ** 3) + radial)
    grad[ia1] = ke * (u_b / (r_val ** 3) + radial)
    grad[ib0] = ke * (-u_a / (r_val ** 3) - radial)
    grad[ib1] = ke * (u_a / (r_val ** 3) - radial)
    return -grad


def build_canonical_polar_dimer_stub_spec() -> Dict[str, Any]:
    return {
        "operator_name": "eval_polar_dimer_energy",
        "stub_author_model": "openai-codex",
        "solver_author_model": "gemini-4-carbon",
        "coder_prompt_brief": "Implement polar rod dipole-alignment coupling strictly from governing electrostatics.",
        "limit_anchors": [
            {
                "anchor_id": "far_separation_zero_limit",
                "input_kwargs": {
                    "coords": [[-0.5, 0.0, 0.0], [0.5, 0.0, 0.0], [0.5, 0.0, 2000.0], [-0.5, 0.0, 2000.0]],
                    "frag_a_indices": [0, 1],
                    "frag_b_indices": [2, 3],
                },
                "expected_expr": "0",
                "tol": 1.0e-6,
            },
            {
                "anchor_id": "antiparallel_closed_form_4A",
                "input_kwargs": {
                    "coords": [[-0.5, 0.0, 0.0], [0.5, 0.0, 0.0], [0.5, 0.0, 4.0], [-0.5, 0.0, 4.0]],
                    "frag_a_indices": [0, 1],
                    "frag_b_indices": [2, 3],
                },
                "expr_vars": {"r_com": 4.0},
                "expected_expr": "-COULOMB_KE_EV_A / (r_com ** 3)",
                "tol": 1.0e-7,
            },
        ],
        "foil_pairs": [
            {
                "foil_id": "head_tail_polarity_reversal_at_identical_pairwise_distances",
                "isolated_axis": "dipole_polarity_alignment",
                "locked_confounders": ["centroid_distance", "pairwise_distance_sum"],
                "confounder_tol": 1.0e-7,
                "relation": "opposite_sign",
                "min_margin": 0.2,
                "positive_kwargs": {
                    "coords": [[-0.5, 0.0, 0.0], [0.5, 0.0, 0.0], [0.5, 0.0, 4.0], [-0.5, 0.0, 4.0]],
                    "frag_a_indices": [0, 1],
                    "frag_b_indices": [2, 3],
                },
                "foil_kwargs": {
                    "coords": [[-0.5, 0.0, 0.0], [0.5, 0.0, 0.0], [-0.5, 0.0, 4.0], [0.5, 0.0, 4.0]],
                    "frag_a_indices": [0, 1],
                    "frag_b_indices": [2, 3],
                },
            }
        ],
    }


def build_canonical_marcus_stub_spec() -> Dict[str, Any]:
    return {
        "operator_name": "eval_marcus_activation_barrier",
        "stub_author_model": "claude-4-sonnet",
        "solver_author_model": "gemini-4-carbon",
        "coder_prompt_brief": "Implement Marcus electron-transfer activation free energy from reorganization lambda and dg0.",
        "limit_anchors": [
            {
                "anchor_id": "activationless_resonance_point",
                "input_kwargs": {"dg0_ev": -0.8, "lambda_ev": 0.8},
                "expected_expr": "0",
                "tol": 1.0e-7,
            },
            {
                "anchor_id": "isoenergetic_quarter_lambda",
                "input_kwargs": {"dg0_ev": 0.0, "lambda_ev": 0.8},
                "expected_expr": "lambda_ev / 4",
                "tol": 1.0e-7,
            },
        ],
        "foil_pairs": [
            {
                "foil_id": "normal_region_barrier_exceeds_resonance",
                "isolated_axis": "dg0_ev",
                "locked_confounders": ["lambda_ev"],
                "confounder_tol": 1.0e-7,
                "relation": "lt",
                "min_margin": 0.1,
                "positive_kwargs": {"dg0_ev": -0.8, "lambda_ev": 0.8},
                "foil_kwargs": {"dg0_ev": 0.0, "lambda_ev": 0.8},
            },
            {
                "foil_id": "inverted_region_turnover_barrier_rises_again",
                "isolated_axis": "dg0_ev",
                "locked_confounders": ["lambda_ev"],
                "confounder_tol": 1.0e-7,
                "relation": "lt",
                "min_margin": 0.1,
                "positive_kwargs": {"dg0_ev": -0.8, "lambda_ev": 0.8},
                "foil_kwargs": {"dg0_ev": -2.0, "lambda_ev": 0.8},
            },
        ],
    }


def _verify_precode_physics_stubs_pack_v316_selftests() -> Dict[str, Any]:
    """Verify G1h, G6x, closed-form formula evaluator, dumb-surrogate kills, and <0.2s CLI roundtrip."""
    val_std, errs_std = compute_closed_form_physics_expr("R_KCAL_MOL_K * 298.15 * log(STD_GAS_TO_1M_VOL_RATIO)")
    assert errs_std == [] and abs(val_std - 1.894) < 0.01

    dimer_stubs = build_canonical_polar_dimer_stub_spec()
    g1h_dimer = verify_precode_physics_stubs_and_surrogate_kills(dimer_stubs)
    assert g1h_dimer["status"] == "PASS" and "pure_distance_blind_gaussian" in g1h_dimer["killed_surrogates"]
    assert len(g1h_dimer["four_line_card"]) == 4

    marcus_stubs = build_canonical_marcus_stub_spec()
    g1h_marcus = verify_precode_physics_stubs_and_surrogate_kills(marcus_stubs)
    assert g1h_marcus["status"] == "PASS" and "monotonic_linear_blind" in g1h_marcus["killed_surrogates"]

    tmp_dir = Path(tempfile.mkdtemp(prefix="ag_v316_fast_op_"))
    init_res = init_physics_stubs_template_cli(tmp_dir / "template_stubs.json", "demo_op")
    assert init_res["status"] == "PASS" and (tmp_dir / "template_stubs.json").is_file()

    stubs_json = tmp_dir / "polar_stubs.json"
    stubs_json.write_text(json.dumps(dimer_stubs, indent=2) + "\n", encoding="utf-8")
    lock_res = lock_physics_stubs_cli(stubs_json)
    assert lock_res["status"] == "PASS" and (tmp_dir / "polar_stubs.lock.json").is_file()

    solver_py = tmp_dir / "polar_solver.py"
    solver_py.write_text(_CLEAN_DIPOLE_SOLVER_PY, encoding="utf-8")
    plot_py = tmp_dir / "plot_table.py"
    plot_py.write_text(_CLEAN_READONLY_PLOT_PY, encoding="utf-8")
    batch_json = tmp_dir / "batch_summary.json"
    batch_json.write_text(json.dumps({"n_input": 12, "n_succeeded": 11, "n_explicit_failed": 1}), encoding="utf-8")

    cli_res = fast_check_operator_cli(
        solver_py,
        operator_fn_name="eval_polar_dimer_energy",
        stubs_json_path=stubs_json,
        force_fn_name="eval_polar_dimer_forces",
        plot_readonly_paths=[plot_py],
        batch_summary_json=batch_json,
    )
    assert cli_res["status"] == "PASS" and cli_res["consecutive_failures"] == 0

    g1h_spec = {"stub_spec": dimer_stubs}
    g6x_spec = {
        "target_fn": eval_polar_dimer_energy,
        "stub_spec": dimer_stubs,
        "locked_stub_sha256": g1h_dimer["stub_spec_sha256"],
        "operator_source_code": _CLEAN_DIPOLE_SOLVER_PY,
        "operator_file_label": "polar_solver.py",
        "force_fn": eval_polar_dimer_forces,
        "readonly_consumer_sources": {"plot_table.py": _CLEAN_READONLY_PLOT_PY},
        "batch_run_summary": {"n_input": 12, "n_succeeded": 11, "n_explicit_failed": 1},
    }
    g6x_direct = verify_fast_operator_and_circuit_breaker(**g6x_spec)
    assert g6x_direct["status"] == "PASS" and g6x_direct["auto_probes_executed"] >= 2
    return {
        "precode_physics_stubs_spec": g1h_spec,
        "fast_operator_breaker_spec": g6x_spec,
    }
