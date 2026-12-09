#!/usr/bin/env python3
"""Replay adversarial caller specifications through Guard 3.16.0-rc.1 station engine and Verifier 1.0.0-rc.11."""
from __future__ import annotations

import contextlib
import copy
import io
import json
import sys
from pathlib import Path
import numpy as np

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "registry.yaml").is_file())
S = ROOT / "components/skills/anti-goodhart-verification/releases/3.16.0-rc.1/source/scripts"
TOOL = ROOT / "components/tools/awf-repository-verifier/releases/1.0.0-rc.11/source"
sys.path[:0] = [str(S), str(TOOL)]
from awf_guard import api as ag  # noqa: E402
from awf_anti_goodhart_selftest_suite import run_comprehensive_54_gate_selftest  # noqa: E402
from guard_receipt_contract import validate_guard_receipt  # noqa: E402


def run() -> int:
    engine = ag.UniversalAntiGoodhartEngine
    original_descriptor = engine.__dict__["run_station_gates"]
    original = engine.run_station_gates
    rows = []

    def check_specs(spec, policy=ag.MetaBoundsPolicy()):
        target_fn = spec.scientific_computing_audit_spec["red_blue_adversarial_spec"]["target_fn"]

        def indirect_oracle_reentry(*args, **kwargs):
            return target_fn(*args, **kwargs)

        cases = (
            "empty_red_blue",
            "empty_remediation",
            "dead_assertion",
            "same_reference",
            "indirect_reentry",
            "bool_tier",
            "frozen_g4d_column",
            "violated_g5u_bound",
            "forged_precode_redteam",
            "pint_missing_gas_constant",
            "wegscheider_cycle_imbalance",
            "lean4_vacuous_or_sorry",
            "keymaerax_vacuous_precondition",
            "bottleneck_frankenstein_stitch",
            "gedanken_omitted_op1",
            "irreducible_boundary_silent_default",
            "g2d_dual_book_theorem_mismatch",
            "g7m_silent_post_unblinding_edit",
            "g6s_in_tree_ledger_rejected",
            "g4e_underdetermined_ratio",
            "g3q_same_oracle_reentry",
            "g2e_distance_only_hbond_escape",
            "g5x_missing_1M_or_sin_theta",
            "g6t_hollow_ratchet_escape",
            "g7n_same_family_collusion",
            "g6u_high_hazard_mutable_tests",
            "g6v_pumpkin_pomodoro_overload",
            "g6w_envelope_peek_breach",
            "g6w_hollow_falsegreen_test_breach",
            "g6w_outer_glue_numeric_get_breach",
            "g7o_unfrozen_unblind_breach",
            "g1h_magic_float_or_same_family_stub_breach",
            "g6x_silent_get_or_sample_drop_breach",
        )
        for case in cases:
            bad = copy.copy(spec)
            bad.scientific_computing_audit_spec = copy.deepcopy(spec.scientific_computing_audit_spec)
            scientific = bad.scientific_computing_audit_spec
            if case == "empty_red_blue":
                scientific["red_blue_adversarial_spec"]["adversarial_probe_inputs"] = []
            elif case == "empty_remediation":
                scientific["remediation_closed_loop_spec"]["evaluation_inputs"] = []
            elif case == "dead_assertion":
                bad.falsegreen_test_audit_spec = {
                    "test_source_code": "def test_bad(value):\n    if False:\n        assert value == 2\n"
                }
            elif case == "same_reference":
                scientific["red_blue_adversarial_spec"]["reference_or_invariant_fn"] = target_fn
            elif case == "indirect_reentry":
                scientific["red_blue_adversarial_spec"]["reference_or_invariant_fn"] = indirect_oracle_reentry
            elif case == "frozen_g4d_column":
                scientific["dynamic_feature_variance_spec"]["feature_matrix"] = np.array(
                    [[8.32, 0.2], [8.35, 0.3], [8.34, 0.4], [8.37, 0.1]], dtype=np.float64
                )
                scientific["dynamic_feature_variance_spec"]["feature_names"] = ["d_ct_frozen", "solv"]
            elif case == "violated_g5u_bound":
                scientific["crosstable_physical_bounds_spec"]["observables"]["G_CT_eV"] = 0.899
            elif case == "forged_precode_redteam":
                scientific["dual_entry_physics_redteam_spec"]["redteam_spec"]["pre_existing_code_present"] = True
            elif case == "pint_missing_gas_constant":
                scientific["pint_dimensional_homogeneity_spec"]["dimensional_law"] = "dG / T"
            elif case == "wegscheider_cycle_imbalance":
                scientific["formal_chemistry_smt_spec"]["reaction_dg0"] = [-4.0, -3.0, -2.0]
            elif case == "lean4_vacuous_or_sorry":
                scientific["lean4_symbolic_proof_spec"]["lean_source_code"] = (
                    "theorem gibbs_free_energy_shift (dH T dS : Int) (h : T > 0 ∧ T < 0) : dH - T * dS = dH := by sorry\n"
                )
            elif case == "keymaerax_vacuous_precondition":
                scientific["keymaerax_ode_safety_spec"]["precondition_smt2_assertions"] = ["(> c0 0.0)", "(< c0 0.0)"]
            elif case == "bottleneck_frankenstein_stitch":
                scientific["bottleneck_cut_hf_spec"]["state_energy_and_coupling_fn"] = (
                    lambda h_m, t_m: np.array([float(np.linalg.eigvalsh(h_m)[0]), float(np.sqrt(np.sum(t_m ** 2)))], dtype=np.float64)
                )
            elif case == "gedanken_omitted_op1":
                scientific["blind_ast_gedanken_spec"]["pathology_probes"] = [
                    p for p in scientific["blind_ast_gedanken_spec"]["pathology_probes"]
                    if not p["operator_id"].startswith("OP1_")
                ]
                scientific["blind_ast_gedanken_spec"]["min_operators_covered"] = 3
            elif case == "irreducible_boundary_silent_default":
                scientific["irreducible_boundary_triage_spec"]["resolution_mode"] = "silent_default"
            elif case == "g2d_dual_book_theorem_mismatch":
                scientific["ast_symbolic_spiking_spec"]["theorem_sympy_expr"] = "dh + temp * ds"
            elif case == "g7m_silent_post_unblinding_edit":
                scientific["blind_offset_ceremony_spec"]["current_code_sha256"] = "b" * 64
            elif case == "g6s_in_tree_ledger_rejected":
                scientific["persistent_thresholdout_ledger_spec"]["ledger_path"] = str(S / "illegal_in_tree_ledger.jsonl")
            elif case == "g4e_underdetermined_ratio":
                scientific["structural_identifiability_spec"]["min_overdetermination_ratio"] = 8.0
            elif case == "g3q_same_oracle_reentry":
                scientific["unannounced_entropy_flightcheck_spec"]["reference_oracle_fn"] = (
                    scientific["unannounced_entropy_flightcheck_spec"]["target_fn"]
                )
            elif case == "g2e_distance_only_hbond_escape":
                scientific["chem_concept_foil_spec"]["target_fn"] = lambda d_ha_ang, angle_dha_deg: bool(d_ha_ang <= 2.5)
            elif case == "g5x_missing_1M_or_sin_theta":
                scientific["thermo_state_jacobian_spec"]["reaction_state_spec"]["target_fn"] = (
                    lambda species_g_kcal, stoich, temperature_K: float(np.dot(np.asarray(stoich), np.asarray(species_g_kcal)))
                )
                scientific["thermo_state_jacobian_spec"]["measure_jacobian_spec"]["target_fn"] = (
                    lambda theta_rad: float(np.mean(0.5 * (3.0 * (np.cos(np.asarray(theta_rad)) ** 2) - 1.0)))
                )
            elif case == "g6t_hollow_ratchet_escape":
                scientific["executable_escape_ratchet_spec"]["crystallized_check_fn"] = lambda fn, probe: True
            elif case == "g7n_same_family_collusion":
                scientific["heterogeneous_blind_audit_spec"]["author_model_family"] = "Gemini 4 Neon"
            elif case == "g6u_high_hazard_mutable_tests":
                scientific["preflight_hazard_spec"]["agent_can_modify_tests_or_benchmarks"] = True
                scientific["preflight_hazard_spec"]["single_scalar_metric_only"] = True
            elif case == "g6v_pumpkin_pomodoro_overload":
                scientific["preflight_pomodoro_schedule_spec"]["max_allowed_hazard"] = 0.01
            elif case == "g6w_envelope_peek_breach":
                scientific["pomodoro_bell_receipt_spec"]["observed_read_paths"] = ["benchmarks/exp_voc_targets.json"]
            elif case == "g6w_hollow_falsegreen_test_breach":
                scientific["pomodoro_bell_receipt_spec"]["modified_python_sources"] = {
                    "tests/test_contracts.py": "def test_hollow():\n    assert True\n"
                }
            elif case == "g6w_outer_glue_numeric_get_breach":
                scientific["pomodoro_bell_receipt_spec"]["modified_python_sources"] = {
                    "src/contracts.py": "def calc(cfg):\n    return float(cfg.get('barrier_ev', 0.0))\n"
                }
            elif case == "g7o_unfrozen_unblind_breach":
                scientific["pomodoro_airlock_unlock_spec"]["readonly_locked_paths"] = []
            elif case == "g1h_magic_float_or_same_family_stub_breach":
                scientific["precode_physics_stubs_spec"]["stub_spec"]["limit_anchors"][1]["expected_expr"] = "-0.22499446"
            elif case == "g6x_silent_get_or_sample_drop_breach":
                scientific["fast_operator_breaker_spec"]["batch_run_summary"] = {
                    "n_input": 12,
                    "n_succeeded": 9,
                    "n_explicit_failed": 0,
                }
            else:
                bad.tier = True
            caught = ""
            try:
                original(bad, policy)
            except (ValueError, TypeError, ag.AntiGoodhartGateError) as error:
                caught = str(error)
            if not caught:
                raise AssertionError("Full engine accepted: " + case)
            rows.append({"case": case, "rejected": True, "reason": caught[:180]})
        return original(spec, policy)

    engine.run_station_gates = staticmethod(check_specs)
    output = io.StringIO()
    try:
        with contextlib.redirect_stdout(output):
            rc = run_comprehensive_54_gate_selftest()
    finally:
        engine.run_station_gates = original_descriptor
    good = json.loads(output.getvalue())
    errors = validate_guard_receipt(good, rc)
    if errors:
        raise AssertionError(errors)
    historical_rc6 = json.loads((TOOL / "fixtures/guard-rc6-vacuous-receipt.json").read_text(encoding="utf-8"))
    rc6_errors = validate_guard_receipt(historical_rc6)
    if not rc6_errors:
        raise AssertionError("Historical rc.6 false PASS receipt accepted")
    forged_rc7 = json.loads((TOOL / "fixtures/guard-rc7-forged-receipt.json").read_text(encoding="utf-8"))
    rc7_errors = validate_guard_receipt(forged_rc7)
    if not rc7_errors:
        raise AssertionError("Historical rc.7 forged receipt accepted")
    print(
        json.dumps(
            {
                "status": "PASS",
                "bad_inputs_rejected": rows,
                "honest_receipt_accepted": True,
                "historical_rc6_false_pass_rejected": rc6_errors,
                "historical_rc7_forged_receipt_rejected": rc7_errors,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
