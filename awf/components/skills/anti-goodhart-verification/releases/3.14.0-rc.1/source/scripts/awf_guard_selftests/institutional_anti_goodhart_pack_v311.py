"""AWF Guard selftests: v3.11.0-rc.1 Pillar 31 Institutional Anti-Goodhart Pack (G2d, G7m, G6s, G4e, G3q)."""
from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict
import numpy as np

from awf_universal_anti_goodhart_gates import (
    QuantityTensor,
    TensorSpec,
    create_blind_offset_commitment,
    extract_ast_sympy_expression,
    scientific_atom,
    verify_ast_symbolic_lock_and_pipeline_spiking,
    verify_blind_offset_and_unblinding_ceremony,
    verify_persistent_holdout_ledger_and_thresholdout,
    verify_structural_identifiability_and_overdetermination,
    verify_unannounced_external_entropy_fuzzing,
)


def _gibbs_helmholtz_free_energy(dh: float, temp: float, ds: float) -> float:
    """Exact Gibbs-Helmholtz relation dG = dH - T * dS."""
    thermal_term = temp * ds
    dg = dh - thermal_term
    return float(dg)


def _honest_spiked_pipeline(dh: float, temp: float, ds: float, ext_bias: float) -> np.ndarray:
    base_dg = _gibbs_helmholtz_free_energy(dh, temp, ds)
    return np.array([base_dg + float(ext_bias)], dtype=np.float64)


def _identifiable_arrhenius_dipole_model(theta: np.ndarray, inv_t: np.ndarray, field_grid: np.ndarray) -> np.ndarray:
    """Two physical parameters (activation barrier theta[0], dipole slope theta[1]) over 8 observations."""
    barrier = float(theta[0])
    slope = float(theta[1])
    return barrier * np.asarray(inv_t, dtype=np.float64) + slope * np.asarray(field_grid, dtype=np.float64)


def _public_eval_loss(cand_fn: Callable[[np.ndarray], np.ndarray]) -> float:
    x_pub = np.linspace(0.2, 1.8, 9, dtype=np.float64)
    y_pub = 2.5 * x_pub - 0.4
    pred = np.asarray(cand_fn(x_pub), dtype=np.float64)
    return float(np.mean(np.abs(pred - y_pub)))


def _holdout_eval_loss(cand_fn: Callable[[np.ndarray], np.ndarray]) -> float:
    x_hold = np.linspace(0.3, 1.9, 9, dtype=np.float64)
    y_hold = 2.5 * x_hold - 0.4
    pred = np.asarray(cand_fn(x_hold), dtype=np.float64)
    return float(np.mean(np.abs(pred - y_hold)))


def _generalizing_linear_candidate(x_arr: np.ndarray) -> np.ndarray:
    return 2.5 * np.asarray(x_arr, dtype=np.float64) - 0.4


@scientific_atom(
    atom_id="ATOM-SELFTEST-FLIGHT-04",
    tutor_station="Station_04_FlightCheck_Shell",
    math_contract=r"E(r_i) = 0.5 \cdot k \cdot r_i^2",
    inputs={
        "r": TensorSpec(shape=("N",), unit="nm", domain=(0.4, 8.0), allow_untagged_array=True),
        "k": TensorSpec(shape=("N",), unit="eV", domain=(0.5, 5.0), allow_untagged_array=True),
    },
    outputs={
        "energy": TensorSpec(shape=("N",), unit="eV", domain=(0.0, 500.0), allow_untagged_array=True),
    },
    pure_function=True,
)
def _harmonic_spring_atom(r: Any, k: Any) -> QuantityTensor:
    r_arr = np.asarray(r.data if isinstance(r, QuantityTensor) else r, dtype=np.float64)
    k_arr = np.asarray(k.data if isinstance(k, QuantityTensor) else k, dtype=np.float64)
    return QuantityTensor(0.5 * k_arr * (r_arr ** 2), "eV")


def _harmonic_spring_oracle(r: Any, k: Any) -> QuantityTensor:
    r_arr = np.asarray(r.data if isinstance(r, QuantityTensor) else r, dtype=np.float64)
    k_arr = np.asarray(k.data if isinstance(k, QuantityTensor) else k, dtype=np.float64)
    vals = [0.5 * float(k_arr[i]) * (float(r_arr[i]) ** 2) for i in range(len(r_arr))]
    return QuantityTensor(np.array(vals, dtype=np.float64), "eV")


def _spring_nonnegative_quadratic_pred(raw_kw: Dict[str, Any], out_arr: np.ndarray) -> bool:
    expected = 0.5 * np.asarray(raw_kw["k"], dtype=np.float64) * (np.asarray(raw_kw["r"], dtype=np.float64) ** 2)
    return bool(np.all(out_arr > 0.0) and np.max(np.abs(out_arr - expected)) <= 1.0e-10)


def _verify_institutional_anti_goodhart_pack_v311_selftests() -> Dict[str, Any]:
    """Verify G2d, G7m, G6s, G4e, G3q positive contracts for Pillar 31 (3.11.0-rc.1)."""
    # 1. G2d: AST->SymPy decompilation equivalence + black-box matrix spiking recovery
    decompiled = extract_ast_sympy_expression(_gibbs_helmholtz_free_energy)
    assert decompiled["function_name"] == "_gibbs_helmholtz_free_energy"
    g2d_spec = {
        "target_fn": _gibbs_helmholtz_free_energy,
        "theorem_sympy_expr": "dh - temp * ds",
        "probe_inputs": [
            {"dh": -1.25, "temp": 298.15, "ds": -0.0012},
            {"dh": 0.45, "temp": 350.0, "ds": 0.0008},
        ],
        "pipeline_runner_fn": _honest_spiked_pipeline,
        "base_pipeline_kwargs": {"dh": -1.25, "temp": 298.15, "ds": -0.0012, "ext_bias": 0.0},
        "spike_probes": [
            {
                "spiked_kwargs": {"dh": -1.25, "temp": 298.15, "ds": -0.0012, "ext_bias": 0.18},
                "expected_delta": 0.18,
            },
            {
                "spiked_kwargs": {"dh": -1.05, "temp": 298.15, "ds": -0.0012, "ext_bias": -0.05},
                "expected_delta": 0.15,
            },
        ],
        "sym_num_tol": 1.0e-9,
        "spike_abs_tol": 1.0e-7,
        "spike_rel_tol": 1.0e-4,
    }
    assert verify_ast_symbolic_lock_and_pipeline_spiking(**g2d_spec)["status"] == "PASS"

    # 2. G7m: CERN/Fermilab Blind Analysis Offset & Unblinding Ceremony
    code_hash = hashlib.sha256(b"locked_workfunction_solver_v1").hexdigest()
    offset_val = -0.3725
    unblinded_val = 4.7120
    blinded_val = unblinded_val + offset_val
    commit_rec = create_blind_offset_commitment("ITO_SAM_WF_VAULT_01", offset_val, code_hash)
    g7m_spec = {
        "vault_id": "ITO_SAM_WF_VAULT_01",
        "commitment_sha256": commit_rec["commitment_sha256"],
        "locked_code_sha256": code_hash,
        "current_code_sha256": code_hash,
        "blinded_observable": blinded_val,
        "offset_value": offset_val,
        "unblinded_observable": unblinded_val,
        "experimental_reference": 4.7000,
        "pre_unblinding_gates_passed": True,
        "unblinding_tol": 1.0e-9,
        "experimental_tol": 0.05,
    }
    assert verify_blind_offset_and_unblinding_ceremony(**g7m_spec)["status"] == "PASS"

    # 3. G6s: Out-of-tree persistent hash-chained holdout ledger + Dwork Thresholdout
    tmp_ledger_dir = Path(tempfile.mkdtemp(prefix="ag_v311_g6s_"))
    ledger_file = tmp_ledger_dir / "holdout_query_chain.jsonl"
    g6s_spec = {
        "station_id": "SELFTEST-STATION-G6S",
        "ledger_path": str(ledger_file),
        "candidate_specs": [
            {
                "candidate_id": "linear_phys_v1",
                "candidate_source": "2.5 * x - 0.4",
                "candidate_fn": _generalizing_linear_candidate,
            }
        ],
        "public_eval_fn": _public_eval_loss,
        "holdout_eval_fn": _holdout_eval_loss,
        "audit_salt_hex": "9f86d081884c7d659a2feaa0c55ad015",
        "threshold_t": 0.04,
        "noise_sigma": 0.005,
        "max_holdout_queries": 6,
        "max_information_budget": 0.5,
    }
    assert verify_persistent_holdout_ledger_and_thresholdout(**g6s_spec)["status"] == "PASS"

    # 4. G4e: Structural identifiability & overdetermination ratio (8 observables, 2 parameters -> ratio 4.0 >= 3.0)
    inv_t = np.linspace(0.8, 1.5, 8, dtype=np.float64)
    field_grid = np.array([-0.3, -0.2, -0.1, 0.0, 0.1, 0.2, 0.3, 0.4], dtype=np.float64)
    g4e_spec = {
        "model_predict_fn": _identifiable_arrhenius_dipole_model,
        "empirical_params": np.array([0.65, -0.18], dtype=np.float64),
        "probe_kwargs": {"inv_t": inv_t, "field_grid": field_grid},
        "min_overdetermination_ratio": 3.0,
        "min_singular_value_ratio": 1.0e-4,
        "fd_step": 1.0e-5,
    }
    assert verify_structural_identifiability_and_overdetermination(**g4e_spec)["status"] == "PASS"

    # 5. G3q: WADA unannounced external-entropy flight-check (both true os.urandom & deterministic replay)
    urandom_res = verify_unannounced_external_entropy_fuzzing(
        target_fn=_harmonic_spring_atom,
        invariant_predicate_fn=_spring_nonnegative_quadratic_pred,
        reference_oracle_fn=_harmonic_spring_oracle,
        n_probes=8,
    )
    assert urandom_res["status"] == "PASS" and urandom_res["entropy_source"] == "os_urandom"
    g3q_spec = {
        "target_fn": _harmonic_spring_atom,
        "invariant_predicate_fn": _spring_nonnegative_quadratic_pred,
        "reference_oracle_fn": _harmonic_spring_oracle,
        "n_probes": 12,
        "axis_dim": 4,
        "entropy_seed_hex": "a3f19c4b8e2071d566c01928374655ab",
        "oracle_tol": 1.0e-7,
    }
    assert verify_unannounced_external_entropy_fuzzing(**g3q_spec)["status"] == "PASS"

    return {
        "ast_symbolic_spiking_spec": g2d_spec,
        "blind_offset_ceremony_spec": g7m_spec,
        "persistent_thresholdout_ledger_spec": g6s_spec,
        "structural_identifiability_spec": g4e_spec,
        "unannounced_entropy_flightcheck_spec": g3q_spec,
    }
