"""AWF Guard selftests: v3.10.0-rc.1 Pillar 30 (G6r, G3p, G7k, G7l)."""
from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path
from typing import Any, Dict
import numpy as np

from awf_universal_anti_goodhart_gates import (
    audit_transitive_import_closure_and_glue,
    evaluate_irreducible_boundary_triage_and_evidence,
    extract_denamed_ast_collapse_card,
    verify_blind_ast_gedanken_redteam,
    verify_bottleneck_cut_and_hellmann_feynman_support,
)


def _contact_localized_state_eval(h_mat: np.ndarray, t_mat: np.ndarray) -> np.ndarray:
    """Contact-localized polaron eigenroot and coherent wavefunction-weighted coupling."""
    evals, evecs = np.linalg.eigh(np.asarray(h_mat, dtype=np.float64))
    cont_mask = np.sum(np.asarray(t_mat, dtype=np.float64) ** 2, axis=1) > 1e-18
    weights = np.sum(evecs[cont_mask, :] ** 2, axis=0)
    idx = 0 if weights[0] >= 0.25 else int(np.argmax(weights))
    v_eff = float(np.sum(evecs[:, idx:idx + 1] * t_mat))
    return np.array([float(evals[idx]), v_eff], dtype=np.float64)


def _op1_consistent_coupling(h_mat: np.ndarray, t_vec: np.ndarray) -> np.ndarray:
    evals, evecs = np.linalg.eigh(np.asarray(h_mat, dtype=np.float64))
    cont_mask = np.abs(t_vec) > 1e-12
    w = np.sum(evecs[cont_mask, :] ** 2, axis=0)
    idx = 0 if w[0] >= 0.25 else int(np.argmax(w))
    v_eff = float(np.dot(evecs[:, idx], t_vec))
    return np.array([float(evals[idx]), abs(v_eff), float(w[idx])], dtype=np.float64)


def _op1_naive_frankenstein(h_mat: np.ndarray, t_vec: np.ndarray) -> np.ndarray:
    evals, evecs = np.linalg.eigh(np.asarray(h_mat, dtype=np.float64))
    cont_mask = np.abs(t_vec) > 1e-12
    w_ground = float(np.sum(evecs[cont_mask, 0] ** 2))
    v_phantom = float(np.sqrt(np.sum(np.asarray(t_vec, dtype=np.float64) ** 2)))
    return np.array([float(evals[0]), v_phantom, w_ground], dtype=np.float64)


def _op_pred_cauchy_schwarz(out_arr: np.ndarray) -> bool:
    v_eff, w_c = float(out_arr[1]), float(out_arr[2])
    return bool((v_eff * v_eff) <= w_c * (0.04 ** 2) + 1e-6)


def _op2_consistent(d_e: float, v_coup: float) -> np.ndarray:
    e_hi = 1.50
    h = np.array([[e_hi, v_coup], [v_coup, e_hi - d_e]], dtype=np.float64)
    evals, evecs = np.linalg.eigh(h)
    return np.array([float(evals[0]), float(evecs[0, 0] ** 2)], dtype=np.float64)


def _op2_naive_pt(d_e: float, v_coup: float) -> np.ndarray:
    val = abs(v_coup) / max(abs(d_e), 1e-9)
    return np.array([1.50 - val * abs(v_coup), min(val * val, 100.0)], dtype=np.float64)


def _op2_pred_bounded(out_arr: np.ndarray) -> bool:
    return bool(0.0 <= float(out_arr[1]) <= 1.0)


def _op3_consistent(kr_mult: float) -> np.ndarray:
    kr = 1.0e5 * kr_mult
    knr = 1.0e9
    j0 = kr + knr
    de3 = -0.02585 * float(np.log(kr / j0))
    de2 = 0.02585 * float(np.log(kr / 1.0e5))
    return np.array([de2 + de3], dtype=np.float64)


def _op3_naive_no_de2(kr_mult: float) -> np.ndarray:
    kr = 1.0e5 * kr_mult
    knr = 1.0e9
    de3 = -0.02585 * float(np.log(kr / (kr + knr)))
    return np.array([de3], dtype=np.float64)


def _op3_pred_rau(out_arr: np.ndarray) -> bool:
    return bool(float(out_arr[0]) >= 0.22)


def _op4_consistent(lam_hi: float, lam_lo: float) -> np.ndarray:
    return np.array([lam_hi + lam_lo], dtype=np.float64)


def _op4_naive_double(lam_hi: float, lam_lo: float) -> np.ndarray:
    return np.array([lam_hi + lam_lo + lam_hi], dtype=np.float64)


def _op4_pred_conserve(out_arr: np.ndarray) -> bool:
    return bool(abs(float(out_arr[0]) - 0.078) <= 1e-6)


def _branch_nascent_contact(d_gap: float, t_hop: float) -> np.ndarray:
    return np.array([0.045 - 0.1 * d_gap + 0.2 * t_hop], dtype=np.float64)


def _branch_thermalized_trap(d_gap: float, t_hop: float) -> np.ndarray:
    return np.array([0.004 + 0.02 * d_gap + 0.01 * t_hop], dtype=np.float64)


def _verify_gedanken_and_boundary_pack_v310_selftests() -> Dict[str, Any]:
    """Verify G6r, G3p, G7k, G7l positive specs for Pillar 30 (3.10.0-rc.1)."""
    # 1. G6r: Real temporary clean import graph with thin helper
    tmp_dir = Path(tempfile.mkdtemp(prefix="ag_v310_g6r_"))
    (tmp_dir / "helper_clean.py").write_text(
        "def scale_energy(val):\n    return float(val) * 1.0\n",
        encoding="utf-8",
    )
    entry_file = tmp_dir / "entry_station.py"
    entry_file.write_text(
        "from helper_clean import scale_energy\n\n"
        "def run_station(x):\n    return scale_energy(x)\n",
        encoding="utf-8",
    )
    g6r_spec = {
        "entry_file_path": str(entry_file),
        "project_root": str(tmp_dir),
        "max_unwrapped_physics_lines": 35,
        "max_unwrapped_math_ops": 10,
    }
    assert audit_transitive_import_closure_and_glue(**g6r_spec)["status"] == "PASS"

    # 2. G3p: Broken-conjugation 6-site chain with far flat segment (0..3) and short contact segment (4..5)
    h6 = np.diag([0.00, 0.20, 0.00, 0.20, 0.45, 0.55]).astype(np.float64)
    for k, coup in ((0, 0.35), (1, 0.35), (2, 0.35), (3, 0.35 * np.cos(np.deg2rad(88.0))), (4, 0.35)):
        h6[k, k + 1] = h6[k + 1, k] = -coup
    t6 = np.array([[0.0], [0.0], [0.0], [0.0], [0.032], [0.028]], dtype=np.float64)
    g3p_spec = {
        "state_energy_and_coupling_fn": _contact_localized_state_eval,
        "h_internal": h6,
        "t_contact_ext": t6,
        "contact_indices": [4, 5],
        "far_perturbation_ev": 0.35,
        "fd_step_ev": 1.0e-4,
        "stitch_tol": 1.0e-7,
        "cs_slack_tol": 1.0e-7,
    }
    assert verify_bottleneck_cut_and_hellmann_feynman_support(**g3p_spec)["status"] == "PASS"

    # 3. G7k: Blind Denamed-AST collapse card + 4 executable Gedankenexperiment falsifications
    card_src = (
        "def eval_pair(h_mat, t_vec):\n"
        "    evals, evecs = np.linalg.eigh(h_mat)\n"
        "    return evals[0], float(np.sum(t_vec))\n"
    )
    denamed = extract_denamed_ast_collapse_card(card_src)
    assert denamed["collapse_point_count"] >= 2
    g7k_spec = {
        "target_source_code": card_src,
        "target_fn": _op1_consistent_coupling,
        "min_operators_covered": 4,
        "blind_reviewer_receipt": {
            "denamed_ast_sha256": denamed["denamed_sha256"],
            "reviewer_channel": "isolated_redteam_verifier",
        },
        "pathology_probes": [
            {
                "operator_id": "OP1_intra_entity_inhomogeneity_and_bottleneck_split",
                "probe_id": "op1_broken_chain_stitch",
                "pathology_kwargs": {"h_mat": h6, "t_vec": np.array([0.0, 0.0, 0.0, 0.0, 0.032, 0.024])},
                "naive_shortcut_fn": _op1_naive_frankenstein,
                "invariant_predicate_fn": _op_pred_cauchy_schwarz,
            },
            {
                "operator_id": "OP2_near_resonant_degeneracy_and_root_switching",
                "probe_id": "op2_exact_resonance",
                "target_fn": _op2_consistent,
                "pathology_kwargs": {"d_e": 1.0e-4, "v_coup": 0.030},
                "naive_shortcut_fn": _op2_naive_pt,
                "invariant_predicate_fn": _op2_pred_bounded,
            },
            {
                "operator_id": "OP3_detailed_balance_reciprocity_cancellation",
                "probe_id": "op3_rau_kr_boost",
                "target_fn": _op3_consistent,
                "pathology_kwargs": {"kr_mult": 20.0},
                "naive_shortcut_fn": _op3_naive_no_de2,
                "invariant_predicate_fn": _op3_pred_rau,
            },
            {
                "operator_id": "OP4_quantum_classical_frequency_partition_double_count",
                "probe_id": "op4_400cm1_split",
                "target_fn": _op4_consistent,
                "pathology_kwargs": {"lam_hi": 0.055, "lam_lo": 0.023},
                "naive_shortcut_fn": _op4_naive_double,
                "invariant_predicate_fn": _op4_pred_conserve,
            },
        ],
    }
    assert verify_blind_ast_gedanken_redteam(**g7k_spec)["status"] == "PASS"

    # 4. G7l: Irreducible boundary triage with corpus precedent citation & high confidence
    g7l_spec = {
        "boundary_id": "Selftest_Ensemble_Protocol_Choice",
        "candidate_branches": {
            "nascent_contact_root": _branch_nascent_contact,
            "thermalized_far_trap": _branch_thermalized_trap,
        },
        "probe_inputs": [{"d_gap": 0.08, "t_hop": 0.03}],
        "resolution_mode": "corpus_evidence_prior",
        "selected_branch": "nascent_contact_root",
        "materiality_tol": 5.0e-3,
        "min_prior_confidence": 0.65,
        "corpus_documents": {
            "method_spec.md": (
                "Station focuses on nascent contact interfacial CT separation before deep far-trap thermalization.\n"
                "Use prefer_contact_root=True for photoinduced nascent contact root isolation.\n"
                "Interfacial donor-acceptor contact root governs localized charge separation.\n"
            ),
        },
        "branch_evidence_keywords": {
            "nascent_contact_root": ["nascent contact", "prefer_contact_root", "contact root"],
            "thermalized_far_trap": ["dark injection electroluminescence"],
        },
        "branch_descriptions": {
            "nascent_contact_root": "Nascent photoinduced contact-localized CT ensemble",
            "thermalized_far_trap": "Fully thermalized dark-injection trap ensemble",
        },
    }
    g7l_res = evaluate_irreducible_boundary_triage_and_evidence(**g7l_spec)
    assert g7l_res["status"] == "PASS" and g7l_res["citation_count"] >= 2
    return {
        "transitive_import_closure_spec": g6r_spec,
        "bottleneck_cut_hf_spec": g3p_spec,
        "blind_ast_gedanken_spec": g7k_spec,
        "irreducible_boundary_triage_spec": g7l_spec,
    }
