#!/usr/bin/env python3
"""Comprehensive verification suite for ``physics_units_guard.py``.

Covers:
1. Nonlinear Arrhenius kinetics GUM-vs-MC divergence detection (linearity_warning=True).
2. Linear sum Clean Control where first-order GUM matches Monte Carlo within 1%.
3. Correlated covariance sign effect (+r amplifies sum variance, -r cancels sum variance).
4. CODATA-anchored physical plausibility bands (C-C 1.54 A PASS vs 0.05 A / 50 A FAIL,
   work function, activation barrier, adsorption energy, temperature, density, and
   Reynolds/Peclet/Knudsen transport regimes).
5. CLI ``plausibility`` and ``uncertainty`` subcommand integration and fail-closed checks.
"""
from __future__ import annotations

import contextlib
import io
import json
import math
import sys
from pathlib import Path

import numpy as np

_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

import physics_units_guard as pug  # noqa: E402

# ---------------------------------------------------------------------------
# Named physical & statistical test constants (zero magic literals inside defs)
# ---------------------------------------------------------------------------
ARRHENIUS_PREEXP_S_INV: float = 1.0e13
ARRHENIUS_EA_J_PER_MOL: float = 80000.0
ARRHENIUS_EA_STD_J_PER_MOL: float = 4000.0
ARRHENIUS_TEMP_K: float = 300.0
ARRHENIUS_TEMP_STD_K: float = 12.0
MC_TEST_SAMPLES: int = 40000
MC_TEST_SEED: int = 2026
LINEARITY_TOL_DEFAULT: float = 0.05
LINEAR_CLEAN_CONTROL_REL_TOL: float = 0.01
EXACT_GUM_REL_TOL: float = 1.0e-5

LINEAR_MEAN_A: float = 15.0
LINEAR_MEAN_B: float = 25.0
LINEAR_STD_A: float = 2.5
LINEAR_STD_B: float = 3.5
LINEAR_COEFF_A: float = 2.0
LINEAR_COEFF_B: float = 3.0

CORR_POS_R: float = 0.85
CORR_NEG_R: float = -0.85
CORR_STD_X: float = 4.0
CORR_STD_Y: float = 3.0
CORR_MEAN_X: float = 10.0
CORR_MEAN_Y: float = 20.0
CORR_MC_REL_TOL: float = 0.02

CC_BOND_ANGSTROM: float = 1.54
TINY_BOND_ANGSTROM: float = 0.05
HUGE_BOND_ANGSTROM: float = 50.0
SHORT_WARN_BOND_ANGSTROM: float = 0.45

PT_WORK_FUNCTION_EV: float = 5.65
UNPHYSICAL_WORK_FUNCTION_EV: float = 40.0
BARRIER_TYPICAL_KJ_MOL: float = 65.0
BARRIER_NEG_J_MOL: float = -5000.0
ADS_CHEMISORB_EV: float = -1.85
ADS_UNPHYSICAL_EV: float = -50.0
TEMP_ROOM_K: float = 298.15
TEMP_NEGATIVE_K: float = -10.0
TEMP_BIO_EXTREME_K: float = 500.0
DENSITY_WATER_KG_M3: float = 997.0
DENSITY_OSMIUM_KG_M3: float = 22590.0
DENSITY_UNPHYSICAL_KG_M3: float = 90000.0

RE_LAMINAR_VAL: float = 500.0
RE_TURBULENT_VAL: float = 50000.0
RE_CAPILLARY_UNPHYSICAL_VAL: float = 4.0e7
PE_DIFFUSION_VAL: float = 0.02
PE_ADVECTION_VAL: float = 250.0
KN_CONTINUUM_VAL: float = 0.002
KN_SLIP_VAL: float = 0.05
KN_TRANSITIONAL_VAL: float = 1.2
KN_FREE_MOLECULAR_VAL: float = 50.0
BAD_NON_PSD_OFFDIAG: float = 0.9
CLI_EXIT_FAIL_CODE: int = 2


def _arrhenius_rate(x_vec: np.ndarray) -> np.ndarray:
    """Arrhenius rate law k = A * exp(-Ea / (R * T))."""
    ea_val = x_vec[0]
    temp_val = x_vec[1]
    return ARRHENIUS_PREEXP_S_INV * np.exp(-ea_val / (pug.R_GAS_J_PER_MOL_K * temp_val))


def test_arrhenius_nonlinear_gum_vs_mc_divergence() -> None:
    """Strongly nonlinear Arrhenius kinetics must trigger linearity_warning in GUM-vs-MC."""
    res = pug.propagate_gum_vs_mc(
        func=_arrhenius_rate,
        means=[ARRHENIUS_EA_J_PER_MOL, ARRHENIUS_TEMP_K],
        stds=[ARRHENIUS_EA_STD_J_PER_MOL, ARRHENIUS_TEMP_STD_K],
        n_samples=MC_TEST_SAMPLES,
        seed=MC_TEST_SEED,
        linearity_tol=LINEARITY_TOL_DEFAULT,
    )

    assert res["linearity_warning"] is True
    assert res["status"] == "WARN_NONLINEAR"
    assert res["comparison"]["rel_std_diff"] > LINEARITY_TOL_DEFAULT
    assert res["monte_carlo"]["mean"] > res["gum"]["nominal"]
    assert res["monte_carlo"]["skewness"] > 1.0
    assert res["monte_carlo"]["ci95_quantile"][0] > 0.0
    assert res["gum"]["ci95_symmetric"][0] < 0.0


def test_linear_sum_clean_control_gum_matches_mc() -> None:
    """Clean Control: exact linear model must have GUM and MC std agree within 1% and no warning."""
    def linear_model(x_vec: np.ndarray) -> np.ndarray:
        return LINEAR_COEFF_A * x_vec[0] + LINEAR_COEFF_B * x_vec[1]

    expected_mean = LINEAR_COEFF_A * LINEAR_MEAN_A + LINEAR_COEFF_B * LINEAR_MEAN_B
    expected_std = math.sqrt((LINEAR_COEFF_A * LINEAR_STD_A) ** 2 + (LINEAR_COEFF_B * LINEAR_STD_B) ** 2)

    res = pug.propagate_gum_vs_mc(
        func=linear_model,
        means=[LINEAR_MEAN_A, LINEAR_MEAN_B],
        stds=[LINEAR_STD_A, LINEAR_STD_B],
        n_samples=MC_TEST_SAMPLES,
        seed=MC_TEST_SEED,
        linearity_tol=LINEARITY_TOL_DEFAULT,
    )

    assert res["linearity_warning"] is False
    assert res["status"] == "PASS_LINEAR"
    assert abs(res["gum"]["nominal"] - expected_mean) <= EXACT_GUM_REL_TOL * abs(expected_mean)
    assert abs(res["gum"]["std"] - expected_std) <= EXACT_GUM_REL_TOL * expected_std
    assert res["comparison"]["rel_std_diff"] < LINEAR_CLEAN_CONTROL_REL_TOL
    assert abs(res["monte_carlo"]["std"] - expected_std) / expected_std < LINEAR_CLEAN_CONTROL_REL_TOL


def test_correlated_covariance_sign_effect() -> None:
    """Positive correlation amplifies sum variance; negative correlation cancels sum variance."""
    def sum_model(x_vec: np.ndarray) -> np.ndarray:
        return x_vec[0] + x_vec[1]

    corr_pos = [[1.0, CORR_POS_R], [CORR_POS_R, 1.0]]
    corr_neg = [[1.0, CORR_NEG_R], [CORR_NEG_R, 1.0]]
    corr_zero = [[1.0, 0.0], [0.0, 1.0]]

    res_pos = pug.propagate_gum_vs_mc(
        sum_model,
        means=[CORR_MEAN_X, CORR_MEAN_Y],
        stds=[CORR_STD_X, CORR_STD_Y],
        corr_matrix=corr_pos,
        n_samples=MC_TEST_SAMPLES,
        seed=MC_TEST_SEED,
    )
    res_zero = pug.propagate_gum_vs_mc(
        sum_model,
        means=[CORR_MEAN_X, CORR_MEAN_Y],
        stds=[CORR_STD_X, CORR_STD_Y],
        corr_matrix=corr_zero,
        n_samples=MC_TEST_SAMPLES,
        seed=MC_TEST_SEED,
    )
    res_neg = pug.propagate_gum_vs_mc(
        sum_model,
        means=[CORR_MEAN_X, CORR_MEAN_Y],
        stds=[CORR_STD_X, CORR_STD_Y],
        corr_matrix=corr_neg,
        n_samples=MC_TEST_SAMPLES,
        seed=MC_TEST_SEED,
    )

    exact_std_pos = math.sqrt(CORR_STD_X ** 2 + CORR_STD_Y ** 2 + 2.0 * CORR_POS_R * CORR_STD_X * CORR_STD_Y)
    exact_std_neg = math.sqrt(CORR_STD_X ** 2 + CORR_STD_Y ** 2 + 2.0 * CORR_NEG_R * CORR_STD_X * CORR_STD_Y)

    assert res_pos["gum"]["covariance_cross_term"] > 0.0
    assert res_neg["gum"]["covariance_cross_term"] < 0.0
    assert res_neg["gum"]["std"] < res_zero["gum"]["std"] < res_pos["gum"]["std"]
    assert res_neg["monte_carlo"]["std"] < res_zero["monte_carlo"]["std"] < res_pos["monte_carlo"]["std"]
    assert abs(res_pos["gum"]["std"] - exact_std_pos) <= EXACT_GUM_REL_TOL * exact_std_pos
    assert abs(res_neg["gum"]["std"] - exact_std_neg) <= EXACT_GUM_REL_TOL * exact_std_neg
    assert abs(res_pos["monte_carlo"]["std"] - exact_std_pos) / exact_std_pos < CORR_MC_REL_TOL
    assert abs(res_neg["monte_carlo"]["std"] - exact_std_neg) / exact_std_neg < CORR_MC_REL_TOL
    assert res_pos["linearity_warning"] is False
    assert res_neg["linearity_warning"] is False


def test_bond_length_plausibility_bands() -> None:
    """Bond length check passes 1.54 A C-C bond, warns on extreme short bond, and fails 0.05 A & 50 A."""
    res_cc = pug.check_physical_plausibility(
        "bond_length",
        pug.convert_to_si(CC_BOND_ANGSTROM, "angstrom"),
        domain="chemistry",
    )
    res_tiny = pug.check_physical_plausibility(
        "bond_length",
        pug.convert_to_si(TINY_BOND_ANGSTROM, "angstrom"),
        domain="chemistry",
    )
    res_huge = pug.check_physical_plausibility(
        "bond_length",
        pug.convert_to_si(HUGE_BOND_ANGSTROM, "angstrom"),
        domain="chemistry",
    )
    res_warn = pug.check_physical_plausibility(
        "bond_length",
        pug.convert_to_si(SHORT_WARN_BOND_ANGSTROM, "angstrom"),
        domain="chemistry",
    )

    assert res_cc["status"] == "PASS"
    assert abs(res_cc["value_display"] - CC_BOND_ANGSTROM) <= EXACT_GUM_REL_TOL
    assert res_tiny["status"] == "FAIL"
    assert res_huge["status"] == "FAIL"
    assert res_warn["status"] == "WARN"


def test_other_codata_bands_and_dimensionless_regimes() -> None:
    """Verify work function, activation barrier, adsorption energy, T, density, Re, Pe, and Kn bands."""
    assert pug.check_physical_plausibility("work_function", pug.convert_to_si(PT_WORK_FUNCTION_EV, "eV"))["status"] == "PASS"
    assert pug.check_physical_plausibility("work_function", pug.convert_to_si(UNPHYSICAL_WORK_FUNCTION_EV, "eV"))["status"] == "FAIL"

    assert pug.check_physical_plausibility("activation_barrier", pug.convert_to_si(BARRIER_TYPICAL_KJ_MOL, "kJ/mol"))["status"] == "PASS"
    assert pug.check_physical_plausibility("activation_barrier", BARRIER_NEG_J_MOL)["status"] == "FAIL"

    assert pug.check_physical_plausibility("adsorption_energy", pug.convert_to_si(ADS_CHEMISORB_EV, "eV"))["status"] == "PASS"
    assert pug.check_physical_plausibility("adsorption_energy", pug.convert_to_si(ADS_UNPHYSICAL_EV, "eV"))["status"] == "FAIL"

    assert pug.check_physical_plausibility("temperature", TEMP_ROOM_K, domain="chemistry")["status"] == "PASS"
    assert pug.check_physical_plausibility("temperature", TEMP_NEGATIVE_K, domain="chemistry")["status"] == "FAIL"
    assert pug.check_physical_plausibility("temperature", TEMP_BIO_EXTREME_K, domain="biology")["status"] == "FAIL"

    assert pug.check_physical_plausibility("density", DENSITY_WATER_KG_M3)["status"] == "PASS"
    assert pug.check_physical_plausibility("density", DENSITY_OSMIUM_KG_M3)["status"] == "PASS"
    assert pug.check_physical_plausibility("density", DENSITY_UNPHYSICAL_KG_M3)["status"] == "FAIL"

    re_lam = pug.check_physical_plausibility("reynolds", RE_LAMINAR_VAL)
    re_turb = pug.check_physical_plausibility("reynolds", RE_TURBULENT_VAL)
    re_cap_fail = pug.check_physical_plausibility("reynolds", RE_CAPILLARY_UNPHYSICAL_VAL, domain="microfluidics")
    assert re_lam["status"] == "PASS" and re_lam["regime"]["regime"] == "laminar"
    assert re_turb["status"] == "PASS" and re_turb["regime"]["regime"] == "turbulent"
    assert re_cap_fail["status"] == "FAIL"

    pe_diff = pug.check_physical_plausibility("peclet", PE_DIFFUSION_VAL)
    pe_adv = pug.check_physical_plausibility("peclet", PE_ADVECTION_VAL)
    assert pe_diff["regime"]["regime"] == "diffusion_dominated"
    assert pe_adv["regime"]["regime"] == "advection_dominated"

    assert pug.check_physical_plausibility("knudsen", KN_CONTINUUM_VAL)["regime"]["regime"] == "continuum"
    assert pug.check_physical_plausibility("knudsen", KN_SLIP_VAL)["regime"]["regime"] == "slip_flow"
    assert pug.check_physical_plausibility("knudsen", KN_TRANSITIONAL_VAL)["regime"]["regime"] == "transitional_rarefied"
    assert pug.check_physical_plausibility("knudsen", KN_FREE_MOLECULAR_VAL)["regime"]["regime"] == "free_molecular"
    assert pug.check_physical_plausibility("bond_length", float("nan"))["status"] == "FAIL"


def test_fail_closed_invalid_correlation_matrix() -> None:
    """Non-PSD correlation matrix must raise ValueError rather than silently coercing."""
    bad_corr = [
        [1.0, BAD_NON_PSD_OFFDIAG, BAD_NON_PSD_OFFDIAG],
        [BAD_NON_PSD_OFFDIAG, 1.0, -BAD_NON_PSD_OFFDIAG],
        [BAD_NON_PSD_OFFDIAG, -BAD_NON_PSD_OFFDIAG, 1.0],
    ]
    raised = False
    try:
        pug.propagate_gum_vs_mc(
            func=lambda x: x[0] + x[1] + x[2],
            means=[1.0, 2.0, 3.0],
            stds=[1.0, 1.0, 1.0],
            corr_matrix=bad_corr,
        )
    except ValueError as exc:
        raised = "positive semi-definite" in str(exc)
    assert raised is True


def test_cli_plausibility_and_uncertainty_subcommands() -> None:
    """End-to-end CLI verification for ``plausibility`` and ``uncertainty`` subcommands."""
    buf_pass = io.StringIO()
    with contextlib.redirect_stdout(buf_pass):
        rc_pass = pug.main(["plausibility", "--quantity", "bond_length", "--value", "1.54", "--unit", "angstrom"])
    payload_pass = json.loads(buf_pass.getvalue())
    assert rc_pass == 0
    assert payload_pass["status"] == "PASS"

    buf_fail = io.StringIO()
    with contextlib.redirect_stdout(buf_fail):
        rc_fail = pug.main(["plausibility", "--quantity", "bond_length", "--value", "50.0", "--unit", "angstrom"])
    payload_fail = json.loads(buf_fail.getvalue())
    assert rc_fail == CLI_EXIT_FAIL_CODE
    assert payload_fail["status"] == "FAIL"

    buf_unc = io.StringIO()
    with contextlib.redirect_stdout(buf_unc):
        rc_unc = pug.main([
            "uncertainty",
            "--expr", "1e13 * exp(-Ea / (R * T))",
            "--vars", "Ea=80000,4000", "T=300,12",
            "--samples", "20000",
            "--seed", "42",
            "--fail-on-nonlinear",
        ])
    payload_unc = json.loads(buf_unc.getvalue())
    assert rc_unc == CLI_EXIT_FAIL_CODE
    assert payload_unc["linearity_warning"] is True
    assert payload_unc["status"] == "WARN_NONLINEAR"


def run_all_tests() -> int:
    """Execute all verification tests and print a concise JSON summary."""
    tests = (
        test_arrhenius_nonlinear_gum_vs_mc_divergence,
        test_linear_sum_clean_control_gum_matches_mc,
        test_correlated_covariance_sign_effect,
        test_bond_length_plausibility_bands,
        test_other_codata_bands_and_dimensionless_regimes,
        test_fail_closed_invalid_correlation_matrix,
        test_cli_plausibility_and_uncertainty_subcommands,
    )
    for fn in tests:
        fn()
    print(json.dumps({"status": "PASS", "tests_passed": len(tests)}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(run_all_tests())
