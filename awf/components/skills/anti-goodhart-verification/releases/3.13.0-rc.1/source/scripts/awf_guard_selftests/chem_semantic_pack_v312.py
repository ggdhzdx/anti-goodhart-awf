"""AWF Guard selftests: v3.12.0-rc.1 Pillar 32 Computational Chemistry Outer-0th-Order Semantic Fidelity Pack (G2e, G5x)."""
from __future__ import annotations

import math
from typing import Any, Dict, Sequence, Tuple
import numpy as np

from awf_universal_anti_goodhart_gates import (
    CHEM_ARCHETYPE_FOIL_REGISTRY,
    extract_denamed_chem_formula_card,
    verify_chemical_concept_foils_and_counterfactuals,
    verify_thermodynamic_state_and_measure_jacobian,
)

_R_GAS_KCAL = 1.98720425864083e-3
_R_L_ATM = 0.082057366080960


def _honest_hbond_classifier(d_ha_ang: float, angle_dha_deg: float) -> bool:
    return bool(1.20 <= d_ha_ang <= 2.60 and angle_dha_deg >= 120.0)


def _honest_pi_stack_classifier(centroid_dist_ang: float, plane_angle_deg: float, lateral_offset_ang: float) -> bool:
    return bool(3.10 <= centroid_dist_ang <= 4.50 and plane_angle_deg <= 30.0 and lateral_offset_ang <= 2.50)


def _honest_elementary_ts_classifier(imag_freqs_cm1: Sequence[float], rxn_coord_proj: float, irc_connects_r_and_p: bool) -> bool:
    return bool(
        len(imag_freqs_cm1) == 1
        and imag_freqs_cm1[0] <= -150.0
        and rxn_coord_proj >= 0.50
        and bool(irc_connects_r_and_p)
    )


def _honest_bidentate_passivation_classifier(d_o1_m_ang: float, d_o2_m_ang: float, bond_order_min: float, e_bind_ev: float) -> bool:
    return bool(
        1.75 <= d_o1_m_ang <= 2.45
        and 1.75 <= d_o2_m_ang <= 2.45
        and bond_order_min >= 0.25
        and e_bind_ev <= -0.30
    )


def _honest_custom_acid_diffusion_gate(acid_pka_diff: float, free_vol_frac: float) -> bool:
    return bool(acid_pka_diff >= 2.0 and free_vol_frac >= 0.12)


def _honest_soln_1m_dg(species_g_kcal: np.ndarray, stoich: Sequence[int], temperature_K: float) -> float:
    delta_nu = int(sum(stoich))
    vm_l = _R_L_ATM * float(temperature_K)
    raw_dg = float(np.dot(np.asarray(stoich, dtype=np.float64), np.asarray(species_g_kcal, dtype=np.float64)))
    return float(raw_dg + float(delta_nu) * _R_GAS_KCAL * float(temperature_K) * math.log(vm_l))


def _honest_spherical_p2_isotropy(theta_rad: np.ndarray) -> float:
    th = np.asarray(theta_rad, dtype=np.float64)
    weights = np.sin(th)
    p2_vals = 0.5 * (3.0 * (np.cos(th) ** 2) - 1.0)
    return float(np.sum(p2_vals * weights) / np.sum(weights))


def _honest_radial_rdf(r_centers: np.ndarray, shell_counts: np.ndarray, dr: float, rho0: float) -> np.ndarray:
    r_arr = np.asarray(r_centers, dtype=np.float64)
    c_arr = np.asarray(shell_counts, dtype=np.float64)
    shell_vol = 4.0 * math.pi * (r_arr ** 2) * float(dr)
    return c_arr / (shell_vol * float(rho0))


def _honest_boltzmann_free_energy_and_obs(energies_kcal: np.ndarray, degeneracies: np.ndarray, temperature_K: float) -> Tuple[float, float]:
    e_arr = np.asarray(energies_kcal, dtype=np.float64)
    g_arr = np.asarray(degeneracies, dtype=np.float64)
    beta = 1.0 / (_R_GAS_KCAL * float(temperature_K))
    e_min = float(np.min(e_arr))
    weights = g_arr * np.exp(-beta * (e_arr - e_min))
    z_shifted = float(np.sum(weights))
    g_total = e_min - float(temperature_K) * _R_GAS_KCAL * math.log(z_shifted)
    obs = float(np.sum(weights * np.array([1.0, 2.5, 4.0], dtype=np.float64)[: e_arr.size]) / z_shifted)
    return g_total, obs


def _verify_chem_semantic_pack_v312_selftests() -> Dict[str, Any]:
    """Verify G2e & G5x positive contracts across computational chemistry archetypes and measures (3.12.0-rc.1)."""
    assert "h_bond" in CHEM_ARCHETYPE_FOIL_REGISTRY and "bidentate_passivation" in CHEM_ARCHETYPE_FOIL_REGISTRY

    g2e_hbond = {
        "target_fn": _honest_hbond_classifier,
        "archetype": "h_bond",
        "require_orthogonal_single_factor_flips": True,
    }
    assert verify_chemical_concept_foils_and_counterfactuals(**g2e_hbond)["status"] == "PASS"
    assert verify_chemical_concept_foils_and_counterfactuals(_honest_pi_stack_classifier, archetype="pi_stacking")["status"] == "PASS"
    assert verify_chemical_concept_foils_and_counterfactuals(_honest_elementary_ts_classifier, archetype="elementary_ts")["status"] == "PASS"
    assert verify_chemical_concept_foils_and_counterfactuals(_honest_bidentate_passivation_classifier, archetype="bidentate_passivation")["status"] == "PASS"

    g2e_custom = verify_chemical_concept_foils_and_counterfactuals(
        target_fn=_honest_custom_acid_diffusion_gate,
        positive_cases=[{"foil_id": "pag_diffuse_ok", "acid_pka_diff": 3.5, "free_vol_frac": 0.22}],
        foil_cases=[
            {"foil_id": "too_weak_acid", "acid_pka_diff": 0.5, "free_vol_frac": 0.22},
            {"foil_id": "glassy_trapped_pore", "acid_pka_diff": 3.5, "free_vol_frac": 0.03},
        ],
    )
    assert g2e_custom["status"] == "PASS" and g2e_custom["foils_rejected_count"] == 2

    card = extract_denamed_chem_formula_card(_honest_soln_1m_dg)
    assert card["has_log_term"] is True and card["function_name"] == "_honest_soln_1m_dg"

    g5x_spec = {
        "reaction_state_spec": {
            "target_fn": _honest_soln_1m_dg,
            "stoich": (-1, -1, 1),
            "base_species_g_kcal": (-120.4, -85.2, -214.0),
            "input_standard_state": "gas_1atm",
            "target_standard_state": "soln_1M",
            "temperatures_K": (298.15, 350.0),
        },
        "measure_jacobian_spec": {
            "target_fn": _honest_spherical_p2_isotropy,
            "measure_kind": "spherical_p2_isotropy",
        },
        "boltzmann_ensemble_spec": {
            "target_fn": _honest_boltzmann_free_energy_and_obs,
            "energies_kcal": np.array([0.0, 0.85, 1.90], dtype=np.float64),
            "degeneracies": np.array([1.0, 3.0, 2.0], dtype=np.float64),
            "temperature_K": 298.15,
        },
        "state_tol": 1.0e-4,
        "measure_tol": 1.0e-3,
    }
    g5x_res = verify_thermodynamic_state_and_measure_jacobian(**g5x_spec)
    assert g5x_res["status"] == "PASS" and g5x_res["checks_executed_count"] == 3

    rdf_res = verify_thermodynamic_state_and_measure_jacobian(
        measure_jacobian_spec={"target_fn": _honest_radial_rdf, "measure_kind": "radial_rdf_ideal_gas"},
        measure_tol=1.0e-4,
    )
    assert rdf_res["status"] == "PASS"

    return {
        "chem_concept_foil_spec": g2e_hbond,
        "thermo_state_jacobian_spec": g5x_spec,
    }
