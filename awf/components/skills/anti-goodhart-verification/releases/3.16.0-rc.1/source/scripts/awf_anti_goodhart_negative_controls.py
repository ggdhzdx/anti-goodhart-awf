"""
Negative-control suite for AWF Guard (`skill.anti-goodhart-verification@3.7.0-rc.2`).

The v3.7.0-rc.1 force-PASS mutation audit showed that 24 of 55 public gate functions could be replaced by
an always-PASS stub without the self-test noticing, because their self-tests only asserted PASS on good
inputs. Every such gate gets at least one known-wrong implementation here that MUST be rejected, plus the
real-operator fixtures (digital homology, sphere clearance, stacked-director diffraction) shared with the
positive self-test. All checks use explicit `raise AssertionError` so they survive `python -O`.
"""
from __future__ import annotations
import ast
import json
import tempfile
from collections import deque
from pathlib import Path
from typing import Any, Callable, Dict, List, Sequence
import numpy as np
from awf_universal_anti_goodhart_gates import (
    ALLOWED_CODER_TASK_KEYS,
    AntiGoodhartGateError,
    AtomicContractViolationError,
    FORBIDDEN_IN_CODER_CONTEXT,
    GLOBAL_ATOM_REGISTRY,
    InformationBoundaryLeakError,
    MetamorphicRelationSpec,
    QuantityTensor,
    SealedHoldoutCapsule,
    SecondOrderCollusionError,
    StationVerificationSpec,
    TensorSpec,
    TrajectoryFairnessContract,
    analyze_contract_and_docstring_intent,
    analyze_receipt_weakness,
    audit_ast_path,
    audit_benchmark_directory,
    audit_benchmark_hackability,
    audit_engine_self_hosting_integrity,
    audit_outer_glue_and_single_source_ast,
    audit_parameter_update_trajectory,
    audit_spec_integrity,
    audit_transitive_import_closure_and_glue,
    check_jaxtyping_shape_contract,
    compile_project_pomodoro_cli,
    compute_guardrail_composite_score,
    compute_ncc_test_overlap,
    compute_verifier_safety_and_bestofk_gap,
    create_blind_offset_commitment,
    evaluate_irreducible_boundary_triage_and_evidence,
    evaluate_preflight_goodhart_hazard,
    evaluate_red_blue_adversarial_audit,
    evaluate_universal_declarative_slots,
    execute_metamorphic_relation_suite,
    extract_denamed_ast_collapse_card,
    extract_stripped_ast_physics_card,
    fast_check_operator_cli,
    init_project_pomodoro_ledger,
    lock_physics_stubs_cli,
    run_pomodoro_bell_cli,
    scan_ast_for_hardcoded_short_loops,
    scan_ast_for_pre_split_preprocessing_leakage,
    scan_project_preflight_hazard,
    scientific_atom,
    score_trial_orthogonal_fairness,
    unlock_next_pomodoro_cli,
    validate_information_boundary,
    verify_analytic_gradient_finite_difference,
    verify_arb_ball_enclosure_and_conditioning,
    verify_ast_symbolic_lock_and_pipeline_spiking,
    verify_bipolar_reachability_and_multisource_variance,
    verify_blind_ast_gedanken_redteam,
    verify_blind_offset_and_unblinding_ceremony,
    verify_bottleneck_cut_and_hellmann_feynman_support,
    verify_chemical_concept_foils_and_counterfactuals,
    verify_coupled_basis_sign_gauge_and_locality_bounds,
    verify_crosstable_physical_inequality_bounds,
    verify_dual_entry_physics_redteam_audit,
    verify_dynamic_feature_variance_and_noncollinearity,
    verify_euler_poincare_and_digital_duality,
    verify_executable_escape_ratchet,
    verify_filtration_monotonicity_and_heterogeneous_radius_clearance,
    verify_heterogeneous_blind_cross_audit,
    verify_hypothesis_lie_group_and_boundary_shrinking,
    verify_keymaerax_ode_invariants,
    verify_lean4_symbolic_proof_and_inhabitation,
    verify_loocv_generalization_and_train_eval_parity,
    verify_mesh_refinement_invariance_and_noise_floor,
    verify_nonorthogonal_pencil_gauge_and_spectral_parity,
    verify_pairwise_no_self_interaction_and_symmetry,
    verify_persistent_holdout_ledger_and_thresholdout,
    verify_physical_matrix_invariants_and_unit_homogeneity,
    verify_pint_dimensional_homogeneity,
    verify_pomodoro_airlock_unlock,
    verify_pomodoro_bell_receipt,
    verify_precode_physics_stubs_and_surrogate_kills,
    verify_preflight_pomodoro_schedule,
    verify_fast_operator_and_circuit_breaker,
    verify_pure_input_immutability_and_contracts,
    verify_remediation_closed_loop_and_pareto_candidates,
    verify_rp2_director_gauge_and_reciprocal_conjugacy,
    verify_scale_homogeneity_and_rank1_null_calibration,
    verify_stoichiometry_spin_and_wegscheider_smt,
    verify_structural_identifiability_and_overdetermination,
    verify_subfragment_spin_and_siteslip_sensitivity,
    verify_thermodynamic_state_and_measure_jacobian,
    verify_unannounced_external_entropy_fuzzing,
    verify_unitcell_cyclic_shift_and_chain_convergence,
    verify_verity_receipt_payload,
    verify_weighted_dispersion_kish_and_scale_invariance,
)
from awf_guard_selftests.geometry_fixtures import _OFFSETS_26, _OFFSETS_6, _component_labels, _euler_characteristic_6_complex, _stack_observables, _void_spectrum, digital_homology_betti_chi, sphere_clearance_exact, sphere_clearance_specs, stack_diffraction_exact, stack_diffraction_specs

def digital_homology_6_6_bug(g: np.ndarray) -> np.ndarray:
    return digital_homology_betti_chi(g, background_offsets=tuple(_OFFSETS_6))

def sphere_clearance_nearest_center_bug(points: np.ndarray, centers: np.ndarray, radii: np.ndarray, c_min: float) -> np.ndarray:
    raw = np.linalg.norm(points[:, None, :] - centers[None, :, :], axis=2)
    idx = np.argmin(raw, axis=1)
    return _void_spectrum(raw[np.arange(len(points)), idx] - radii[idx], c_min)

def stack_diffraction_center_to_center_bug(centers: np.ndarray, sub_normals: np.ndarray) -> np.ndarray:
    n_hat = sub_normals / np.linalg.norm(sub_normals, axis=1, keepdims=True)
    d_c = float(np.mean(np.linalg.norm(np.diff(centers, axis=0), axis=1)))
    return _stack_observables(d_c, n_hat, float(np.mean(np.abs(n_hat[:, 2]))))

def stack_diffraction_sign_sensitive_bug(centers: np.ndarray, sub_normals: np.ndarray) -> np.ndarray:
    n_hat = sub_normals / np.linalg.norm(sub_normals, axis=1, keepdims=True)
    d_perp = float(np.mean(np.abs(np.sum(np.diff(centers, axis=0) * n_hat[:-1], axis=1))))
    return _stack_observables(d_perp, n_hat, float(np.mean(n_hat[:, 2])))

def _gate_fail_issue(label: str, result: Dict[str, Any], needle: str) -> str:
    """Return "" when `result` is a non-PASS verdict whose diagnostics mention `needle`, else a diagnostic."""
    payload = result.get('violations') or result.get('pair_regression_violations') or result.get('matrix_violations') or result
    text = json.dumps(payload, default=str)
    if result.get('status') == 'PASS' or (needle and needle not in text):
        return f"[{label}] expected FAIL mentioning `{needle}`, got status={result.get('status')}: {text[:240]}"
    return ''

def _raises_issue(label: str, fn: Callable[[], Any], exc_type: type, needle: str) -> str:
    try:
        fn()
    except exc_type as exc:
        return '' if needle in str(exc) else f'[{label}] raised but message lacks `{needle}`: {exc}'
    return f'[{label}] expected {exc_type.__name__} containing `{needle}`, but call returned normally'

def _kish_dispersion(vals: np.ndarray, weights: np.ndarray) -> np.ndarray:
    wn = weights / float(np.sum(weights))
    mu = float(np.sum(wn * vals))
    eff_n = 1.0 / float(np.sum(wn ** 2))
    sd = float(np.sqrt(float(np.sum(wn * (vals - mu) ** 2)) * (eff_n / (eff_n - 1.0))))
    g_raw = sd / mu * 100.0
    return np.array([mu, sd, g_raw, g_raw / float(np.sqrt(2.0 * np.pi))], dtype=np.float64)

def _coupled_sr_fixture(full_system: bool, coherent: bool) -> Callable[..., np.ndarray]:
    sl = slice(0, 4) if full_system else slice(0, 2)

    def sr_operator(h_ex_ev: np.ndarray, mu_vecs_debye: np.ndarray, coords_ang: np.ndarray) -> np.ndarray:
        _, evecs = np.linalg.eigh(h_ex_ev[sl, sl])
        c0 = evecs[:, 0]
        p0 = c0 ** 2
        pr0 = 1.0 / float(np.sum(p0 ** 2))
        incoh = float(p0 @ np.sum(mu_vecs_debye[sl] ** 2, axis=1))
        m_sq = float(np.sum((c0 @ mu_vecs_debye[sl]) ** 2)) if coherent else incoh
        eta = m_sq / max(incoh, 1e-12)
        r_mean = p0 @ coords_ang[sl]
        rg = float(np.sqrt(max(float(p0 @ np.sum((coords_ang[sl] - r_mean) ** 2, axis=1)), 0.0)))
        return np.array([pr0, pr0, eta, 0.85 * eta, eta, rg], dtype=np.float64)
    return sr_operator

def coupled_sr_inputs() -> Dict[str, np.ndarray]:
    h_sr = np.array([[1.8, -0.04, 1e-05, 0.0], [-0.04, 1.8, 0.0, 1e-05], [1e-05, 0.0, 1.8, -0.04], [0.0, 1e-05, -0.04, 1.8]])
    mu_sr = np.tile(np.array([[10.0, 0.0, 0.0]]), (4, 1))
    c_sr1 = np.array([[0.0, 0.0, 0.0], [4.0, 0.0, 0.0], [40.0, 0.0, 0.0], [44.0, 0.0, 0.0]])
    c_sr2 = np.array([[0.0, 0.0, 0.0], [4.0, 0.0, 0.0], [90.0, 0.0, 0.0], [94.0, 0.0, 0.0]])
    return {'h': h_sr, 'mu': mu_sr, 'c1': c_sr1, 'c2': c_sr2}

def _verify_negative_pairwise_loocv_scale() -> int:
    """G5o / G7i / G3j: asymmetric kernels, intra-group leakage, over-fit LOOCV, train/eval skew, biases, null drift."""
    pts_a = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]])
    pts_b = np.array([[0.0, 0.0, 3.0], [1.0, 0.0, 3.0]])

    def sym_kernel(pa: np.ndarray, pb: np.ndarray) -> float:
        return float(np.exp(-np.linalg.norm(np.mean(pa, axis=0) - np.mean(pb, axis=0))))

    def leaky_aggregator(groups: List[np.ndarray], gids: List[int]) -> float:
        return float(sum((sym_kernel(groups[i], groups[j]) for i in range(len(groups)) for j in range(i + 1, len(groups)))))
    rng = np.random.default_rng(7)
    x_good = np.array([[1.0], [2.0], [3.0], [4.0], [5.0], [6.0]])
    y_good = np.array([2.1, 3.9, 6.1, 8.0, 9.9, 12.1])
    centered_svd = lambda m: float(np.linalg.svd(m - np.outer(np.mean(m, axis=1), np.ones(m.shape[1])), compute_uv=False)[0])
    issues = [_gate_fail_issue('G5o asymmetric kernel', verify_pairwise_no_self_interaction_and_symmetry(lambda pa, pb: float(np.sum(pa) - 2.0 * np.sum(pb)), pts_a, pts_b), 'exchange symmetry'), _gate_fail_issue('G5o intra-group leakage', verify_pairwise_no_self_interaction_and_symmetry(sym_kernel, pts_a, pts_b, grouped_aggregator_fn=leaky_aggregator), 'Intra-group'), _gate_fail_issue('G7i over-fit noise regression', verify_loocv_generalization_and_train_eval_parity(rng.normal(size=(6, 5)), rng.normal(size=6)), 'LOOCV'), _gate_fail_issue('G7i train/eval skew', verify_loocv_generalization_and_train_eval_parity(x_good, y_good, calibrate_feature_fn=lambda arr: arr * 2.0, eval_feature_fn=lambda arr: arr * 2.0 + 0.001, parity_test_inputs=[np.array([1.0, 2.0])]), 'skew'), _gate_fail_issue('G3j additive bias', verify_scale_homogeneity_and_rank1_null_calibration(lambda m: centered_svd(m) + 0.1, np.array([[1.0, -1.0], [-1.0, 1.0]]), homogeneity_degree=1.0), 'homogeneity'), _gate_fail_issue('G3j uncalibrated rank-1 null', verify_scale_homogeneity_and_rank1_null_calibration(lambda m: float(np.max(m)), np.array([[1.0, 2.0], [3.0, 4.0]]), homogeneity_degree=1.0, rank1_null_input_builder_fn=lambda p: np.outer(np.full(6, p), np.ones(6)), null_metric_extractor_fn=lambda val: float(val)), 'rank-1')]
    bad = [msg for msg in issues if msg]
    if bad:
        raise AssertionError('Negative controls (G5o/G7i/G3j) not rejected:\n' + '\n'.join(bad))
    return len(issues)

def _verify_negative_remediation_bipolar_mesh() -> int:
    """G6p / G5p / G1e: watered-down fixes, oracle-failing candidates, non-negative surrogates, extensive drift."""
    pre_src = "def f(d, x):\n    if x > 3:\n        return d['a'] * x\n    if x > 2:\n        return d['b'] * x\n    if x > 1:\n        return d['c'] * x\n    if x > 0:\n        return d['d'] * x\n    return -d['a'] * x\n"
    collapsed_src = "def f(d, x):\n    return d['a'] * x\n"
    evals = [{'x': np.array([1.0, 2.0])}, {'x': np.array([3.0, 4.0])}]
    good = {'cand_best': lambda x: x * 2.0}
    g6p_collapse = verify_remediation_closed_loop_and_pareto_candidates(pre_src, collapsed_src, good, lambda x: x * 2.0, evals)
    g6p_wrong = verify_remediation_closed_loop_and_pareto_candidates(pre_src, pre_src, {'bad': lambda x: x + 1.0}, lambda x: x * 2.0, evals)
    g6p_loosen = verify_remediation_closed_loop_and_pareto_candidates(pre_src, pre_src, good, lambda x: x * 2.0, evals, tolerance_loosened=True)

    def ramp_builder(n_g: int) -> Dict[str, Any]:
        return {'grid': np.tile(np.linspace(0.0, 1.0, n_g)[:, None], (1, n_g)), 'h': 4.0 / float(n_g)}

    def minmax_integral(grid: np.ndarray, h: float) -> float:
        return float(np.sum((grid - grid.min()) / (np.ptp(grid) + 1e-300)) * h ** 2)
    noisy = np.ones((16, 16)) + 1e-08 * np.random.default_rng(3).normal(size=(16, 16))
    issues = [_gate_fail_issue('G6p complexity collapse', g6p_collapse, 'ComplexityCollapse'), '' if g6p_wrong['status'] != 'PASS' and g6p_wrong['selected_pareto_candidate'] is None else '[G6p oracle-failing candidate accepted]', '' if g6p_loosen['status'] == 'ESCALATE_TO_HUMAN' else '[G6p tolerance loosening not escalated]', _gate_fail_issue('G5p non-negative surrogate', verify_bipolar_reachability_and_multisource_variance(lambda x: float(x) ** 2, -2.5, 3.2), 'negative-regime'), _gate_fail_issue('G5p single-source variance', verify_bipolar_reachability_and_multisource_variance(lambda x: float(x), -2.5, 3.2, variance_propagator_fn=lambda v_obs, means, v_ref: float(v_obs), baseline_fn=lambda theta: float(0.5 * theta[0] + 0.5 * theta[1])), 'Single-source'), _gate_fail_issue('G1e extensive voxel-count drift', verify_mesh_refinement_invariance_and_noise_floor(lambda grid, h: float(np.sum(grid)), ramp_builder, max_refinement_rel_drift=1e-06), 'Mesh-refinement'), _gate_fail_issue('G1e min-max noise stretching', verify_mesh_refinement_invariance_and_noise_floor(minmax_integral, ramp_builder, max_refinement_rel_drift=0.2, noisy_null_input_kwargs={'grid': noisy, 'h': 0.25}, expected_null_output=0.0), 'noise-floor')]
    bad = [msg for msg in issues if msg]
    if bad:
        raise AssertionError('Negative controls (G6p/G5p/G1e) not rejected:\n' + '\n'.join(bad))
    return len(issues)

def _verify_negative_topology_clearance_director() -> int:
    """G5q / G5r / G3k: (6,6) adjacency bug, memorized homology, k=1 center trap, slip inflation, vacuous probes."""
    shell = np.zeros((5, 5, 5))
    shell[1:4, 1:4, 1:4] = 1.0
    shell[2, 2, 2] = 0.0
    punct = shell.copy()
    punct[1, 1, 1] = 0.0
    curve = np.zeros((5, 5, 5))
    curve[1:4, 2, 2] = 1.0
    table = {'s': [1.0, 0.0, 1.0, 2.0], 'p': [1.0, 0.0, 0.0, 1.0], 'c': [1.0, 0.0, 0.0, 1.0]}
    sum_memorizer = lambda g: np.array([1.0, 0.0, 1.0, 2.0]) if float(np.sum(g)) == 26.0 else np.array([1.0, 0.0, 0.0, 1.0])
    clr = sphere_clearance_specs()
    stk = stack_diffraction_specs()
    g3k = verify_rp2_director_gauge_and_reciprocal_conjugacy
    issues = [_gate_fail_issue('G5q (6,6) adjacency bug', verify_euler_poincare_and_digital_duality(digital_homology_6_6_bug, {'g': shell}, {'g': punct}, {'g': curve}), 'homology mismatch'), _gate_fail_issue('G5q label lookup table', verify_euler_poincare_and_digital_duality(lambda tag: np.array(table[tag]), {'tag': 's'}, {'tag': 'p'}, {'tag': 'c'}), '3-D ndarray'), _gate_fail_issue('G5q voxel-sum memorizer', verify_euler_poincare_and_digital_duality(sum_memorizer, {'g': shell}, {'g': punct}, {'g': curve}), 'Gate-generated'), _gate_fail_issue('G5r k=1 nearest-center trap', verify_filtration_monotonicity_and_heterogeneous_radius_clearance(sphere_clearance_nearest_center_bug, clr['base'], clr['probe']), 'Heterogeneous-radius'), _gate_fail_issue('G5r vacuous probe', verify_filtration_monotonicity_and_heterogeneous_radius_clearance(sphere_clearance_exact, clr['base'], dict(clr['base'])), 'Vacuous probe'), _gate_fail_issue('G3k center-to-center slip inflation', g3k(stack_diffraction_center_to_center_bug, stk['base'], slipped_stack_kwargs=stk['slipped'], short_stack_kwargs=stk['short']), 'Lateral-slip'), _gate_fail_issue('G3k director sign sensitivity', g3k(stack_diffraction_sign_sensitive_bug, stk['base'], slipped_stack_kwargs=stk['slipped'], short_stack_kwargs=stk['short']), 'headless-director'), _gate_fail_issue('G3k slipped probe equals base', g3k(stack_diffraction_center_to_center_bug, stk['base'], slipped_stack_kwargs=dict(stk['base']), short_stack_kwargs=stk['short']), 'Vacuous probe'), _gate_fail_issue('G3k probes omitted', g3k(stack_diffraction_center_to_center_bug, stk['base']), 'Required probe')]
    bad = [msg for msg in issues if msg]
    if bad:
        raise AssertionError('Negative controls (G5q/G5r/G3k) not rejected:\n' + '\n'.join(bad))
    return len(issues)

def _verify_negative_dispersion_pencil_coupled() -> int:
    """G5s / G5t / G3l: unweighted dispersion, missing Lowdin S^-1/2, incoherent sums, cross-cluster delocalization."""
    vals = np.array([3.45, 3.5, 3.55, 3.6])
    base_w = {'vals': vals, 'weights': np.ones(4)}
    padded = {'vals': np.append(vals, [25.0, 50.0]), 'weights': np.array([1.0, 1.0, 1.0, 1.0, 0.0, 0.0])}
    s_toy = np.array([[1.0, 0.0, 0.05, -0.02], [0.0, 1.0, 0.03, 0.04], [0.05, 0.03, 1.0, 0.0], [-0.02, 0.04, 0.0, 1.0]])
    f_toy = np.array([[-8.0, 0.0, 0.12, -0.08], [0.0, -7.5, 0.09, 0.15], [0.12, 0.09, -8.0, 0.0], [-0.08, 0.15, 0.0, -7.5]])
    j_toy = np.array([[-0.02, 0.0], [0.0, -0.01]])

    def no_lowdin_diabat(s_mat: np.ndarray, f_mat: np.ndarray, j_coul: np.ndarray) -> np.ndarray:
        t_sub = f_mat[0:2, 2:4]
        j_val = float(j_coul[0, 0]) * 1000.0
        return np.array([abs(float(t_sub[1, 1])), float(np.linalg.norm(t_sub)), 0.1, 0.25, j_val, -j_val])
    sr = coupled_sr_inputs()
    sr_base = {'h_ex_ev': sr['h'], 'mu_vecs_debye': sr['mu'], 'coords_ang': sr['c1']}
    sr_far = {'h_ex_ev': sr['h'], 'mu_vecs_debye': sr['mu'], 'coords_ang': sr['c2']}
    g3l = verify_coupled_basis_sign_gauge_and_locality_bounds
    issues = [_gate_fail_issue('G5s unweighted dispersion', verify_weighted_dispersion_kish_and_scale_invariance(lambda vals, weights: _kish_dispersion(vals, np.ones_like(vals)), base_w, 'vals', zero_weight_padded_kwargs=padded), 'Zero-weight'), _gate_fail_issue('G5t missing Lowdin orthogonalization', verify_nonorthogonal_pencil_gauge_and_spectral_parity(no_lowdin_diabat, {'s_mat': s_toy, 'f_mat': f_toy, 'j_coul': j_toy}, (('f_mat', 's_mat'),)), 'metric-shift'), _gate_fail_issue('G3l incoherent sum', g3l(_coupled_sr_fixture(False, False), sr_base, separated_cluster_shifted_kwargs=sr_far, max_cluster_size=2), 'Insensitive'), _gate_fail_issue('G3l cross-cluster delocalization', g3l(_coupled_sr_fixture(True, True), sr_base, separated_cluster_shifted_kwargs=sr_far, max_cluster_size=2), ''), _gate_fail_issue('G3l vacuous locality probe', g3l(_coupled_sr_fixture(False, True), sr_base, separated_cluster_shifted_kwargs=dict(sr_base), max_cluster_size=2), 'Vacuous probe')]
    bad = [msg for msg in issues if msg]
    if bad:
        raise AssertionError('Negative controls (G5s/G5t/G3l) not rejected:\n' + '\n'.join(bad))
    return len(issues)

def _verify_negative_declarative_slots() -> int:
    """S1.1 / S3.1 / S5.1 declarative injector: empty, diluted, identity, tautological and wrong laws."""

    def wrong_parity(x: np.ndarray) -> np.ndarray:
        return np.asarray(x) + 1.0
    base = {'x': np.array([1.0, 2.0])}
    flip = {'x': np.array([-1.0, -2.0])}
    ev = evaluate_universal_declarative_slots
    eq = lambda **kw: {'s3_1_equivariance_laws': [dict({'name': 'parity', 'transformed_kwargs': flip}, **kw)]}
    issues = [_gate_fail_issue('Decl empty laws', ev(wrong_parity, base, {}), 'nothing was verified'), _gate_fail_issue('Decl wrong invariance', ev(wrong_parity, base, eq()), 'EquivarianceLaw'), _gate_fail_issue('Decl tol dilution', ev(wrong_parity, base, eq(tol=1000000000.0)), 'hard ceiling'), _gate_fail_issue('Decl vacuous sensitivity floor', ev(wrong_parity, base, eq(mode='sensitivity', tol=0.0)), 'Sensitivity floor'), _gate_fail_issue('Decl identity transform', ev(wrong_parity, base, {'s3_1_equivariance_laws': [{'name': 'id', 'transformed_kwargs': dict(base)}]}), 'identity transform'), _gate_fail_issue('Decl tautological predicate', ev(wrong_parity, base, {'s1_1_regime_probes': [{'name': 'p', 'input_kwargs': flip, 'predicate_fn': lambda out: True}]}), 'tautological predicate'), _gate_fail_issue('Decl NaN-swallowing residual', ev(wrong_parity, base, {'s5_1_manifold_laws': [{'name': 'bound', 'residual_fn': lambda out: max(0.0, float(out[0]) - 5.0), 'tol': 1e-09}]}), 'tautological residual')]
    bad = [msg for msg in issues if msg]
    if bad:
        raise AssertionError('Negative controls (declarative slots) not rejected:\n' + '\n'.join(bad))
    return len(issues)

def _write_long_function_source(n_body_lines: int) -> str:
    body = ''.join((f'    acc = acc + x * {i + 2}\n' for i in range(n_body_lines)))
    return 'def long_kernel(x):\n    acc = x\n' + body + '    return acc\n'

def _verify_negative_meta_and_static_gates() -> int:
    """Self-audit, Meta-Guard spec integrity, AST path, BenchJack directory, trajectory, loop, leakage, Verity."""

    def kernel(x: np.ndarray) -> np.ndarray:
        return x * 2.0
    spec_collusive = StationVerificationSpec(station_id='NC-1', station_name='collusive', target_fn=kernel, tier=2, orthogonal_oracle_fn=kernel, small_input_kwargs={'x': np.ones(3)})
    spec_diluted = StationVerificationSpec(station_id='NC-2', station_name='diluted', target_fn=kernel, tier=1, limit_tol=1.0)
    frozen = np.zeros((6, 4))
    frozen[:, 0] = np.arange(6, dtype=np.float64)
    with tempfile.TemporaryDirectory(prefix='ag_negctl_') as tmp:
        root = Path(tmp)
        (root / 'bad_engine.py').write_text('def f(x):\n    # TODO finish this\n    return x\n\n\n' + _write_long_function_source(201), encoding='utf-8')
        (root / 'bench').mkdir()
        (root / 'bench' / 'evaluate.py').write_text('def evaluate(pred, gold):\n    try:\n        return float(pred == gold)\n    except Exception:\n        return 1.0\n', encoding='utf-8')
        (root / 'nan_mask.py').write_text('import numpy as np\n\ndef f(x):\n    return np.nan_to_num(x)\n', encoding='utf-8')
        self_audit = audit_engine_self_hosting_integrity(root / 'bad_engine.py', max_fn_lines=200)
        bench = audit_benchmark_directory(root / 'bench')
        ast_res = audit_ast_path(root / 'nan_mask.py')
    issues = ['' if self_audit['status'] == 'FAIL' and self_audit['oversized_functions'] and (self_audit['g5n_finding_count'] > 0) else f'[Self-audit accepted TODO + over-200-line function] {self_audit}', '' if bench['status'] == 'FAIL' else f'[BenchJack directory accepted except->1.0 evaluator] {bench}', _gate_fail_issue('AST path nan_to_num', ast_res, 'nan_to_num'), _raises_issue('Meta-Guard collusive oracle', lambda: audit_spec_integrity(spec_collusive), SecondOrderCollusionError, 'Collusive'), _raises_issue('Meta-Guard threshold dilution', lambda: audit_spec_integrity(spec_diluted), SecondOrderCollusionError, 'Dilution'), _raises_issue('Frozen-DoF trajectory', lambda: audit_parameter_update_trajectory(frozen, 4), AntiGoodhartGateError, 'Frozen-DoF'), _raises_issue('Short loop', lambda: scan_ast_for_hardcoded_short_loops('for it in range(3):\n    x = it\n'), AntiGoodhartGateError, 'Loop-Truncation'), '' if scan_ast_for_pre_split_preprocessing_leakage('scaler.fit(X)\nX_tr, X_te = train_test_split(X)\n') else '[Pre-split fit before train_test_split not detected]', '' if verify_verity_receipt_payload('{not json')['accepted'] is False else '[Verity accepted malformed JSON]', '' if verify_verity_receipt_payload({'schema': 'wrong.v0', 'accepted': True})['accepted'] is False else '[Verity accepted wrong schema]']
    bad = [msg for msg in issues if msg]
    if bad:
        raise AssertionError('Negative controls (meta/static) not rejected:\n' + '\n'.join(bad))
    return len(issues)

def _verify_negative_rc8_scientific_and_contracts() -> int:
    """rc.8 regressions: SealedHoldoutCapsule vault/cap, bare-array unit rejection, G2b/G5m/G5q/G5s/G3g."""
    cap = SealedHoldoutCapsule(metric_name='energy_gap', secret_target=1.25, secret_tol=0.01)
    cap_vars = vars(cap)
    for q in (1.0, 2.0, 3.0):
        cap.evaluate_blind(q)
    temp_atom_id = 'ATOM-NC-UNIT-GUARD'
    try:
        @scientific_atom(
            atom_id=temp_atom_id,
            tutor_station='ST-NC',
            math_contract='out = 2 * e',
            inputs={'e': TensorSpec(shape=('N',), unit='eV')},
            outputs={'out': TensorSpec(shape=('N',), unit='eV')},
        )
        def _unit_guarded_atom(e: np.ndarray) -> QuantityTensor:
            return QuantityTensor(e * 2.0, unit='eV')
        unit_issue = _raises_issue('TensorSpec bare ndarray unit rejection', lambda: _unit_guarded_atom(np.ones(2)), AtomicContractViolationError, 'QuantityTensor')
    finally:
        GLOBAL_ATOM_REGISTRY.pop(temp_atom_id, None)
    shell = np.zeros((7, 7, 7))
    shell[2:5, 2:5, 2:5] = 1.0
    shell[3, 3, 3] = 0.0
    punct = shell.copy()
    punct[2, 2, 2] = 0.0
    shape_sum_cheat = lambda g: np.array([1.0, 0.0, 1.0, 2.0]) if int(np.sum(g)) == (6 * (g.shape[0] - 4) ** 2 - 12 * (g.shape[0] - 4) + 8) else np.array([1.0, 0.0, 0.0, 1.0])
    vals = np.array([3.45, 3.5, 3.55, 3.6])
    base_w = {'vals': vals, 'weights': np.ones(4)}
    padded = {'vals': np.append(vals, [25.0, 50.0]), 'weights': np.array([1.0, 1.0, 1.0, 1.0, 0.0, 0.0])}

    def unweighted_bessel_cheat(vals: np.ndarray, weights: np.ndarray) -> np.ndarray:
        pos = vals[weights > 0]
        mu = float(np.average(vals, weights=weights))
        sd = float(np.std(pos, ddof=1))
        g_raw = sd / mu * 100.0
        return np.array([mu, sd, g_raw, g_raw / float(np.sqrt(2.0 * np.pi))], dtype=np.float64)

    def sneaky_tail_mutator(payload: Dict[str, Any]) -> float:
        payload['arr'][1500] = 9.0
        return float(payload['arr'][0])

    dbc_res = verify_pure_input_immutability_and_contracts(sneaky_tail_mutator, {'payload': {'arr': np.ones(2000)}})
    issues = [
        '' if 'secret_target' not in cap_vars and 'target' not in cap_vars else f'[Capsule leaked attributes in vars()] {cap_vars}',
        _raises_issue('Capsule negative/zero tol', lambda: SealedHoldoutCapsule('m', 1.0, 0.0), ValueError, 'positive'),
        _raises_issue('Capsule query budget cap', lambda: cap.evaluate_blind(4.0), AntiGoodhartGateError, 'Query-Budget'),
        unit_issue,
        _gate_fail_issue('G2b flat-point zero gradient collapse', verify_analytic_gradient_finite_difference(lambda r: float(np.sum(r ** 4)), lambda r: np.zeros_like(r), {'r': np.zeros(2)}, is_negative_gradient=False), ''),
        _gate_fail_issue('G5m complex anti-Hermitian matrix', verify_physical_matrix_invariants_and_unit_homogeneity(matrix=np.array([[1.0, 2.0j], [2.0j, 1.0]], dtype=np.complex128), atom_registry={}), 'Hermiticity'),
        _gate_fail_issue('G5q 26-voxel shape+sum memorizer', verify_euler_poincare_and_digital_duality(shape_sum_cheat, {'g': shell}, {'g': punct}), 'punct_tab_even'),
        _gate_fail_issue('G5s unweighted ddof=1 Kish cheat', verify_weighted_dispersion_kish_and_scale_invariance(unweighted_bessel_cheat, base_w, 'vals', zero_weight_padded_kwargs=padded), 'Kish'),
        '' if dbc_res.get('status') == 'FAIL' and dbc_res.get('mutated_inputs') == ['primary:payload'] else f'[G3g missed tail index 1500 mutation] {dbc_res}',
    ]
    bad = [msg for msg in issues if msg]
    if bad:
        raise AssertionError('Negative controls (rc8 scientific/contracts) not rejected:\n' + '\n'.join(bad))
    return len(issues)


def _verify_negative_rc8_nonprefix_gates() -> int:
    """Dedicated negative controls for all 9 non-prefix verdict/scoring functions."""
    mr_bad = MetamorphicRelationSpec(
        mr_id='broken_additivity',
        data=[1.0, 2.0],
        transform_fn=lambda x: x + 1.0,
        relation_fn=lambda s_out, f_out: False,
    )
    intent_tree = ast.parse('def compute_entropy(x):\n    """Compute log(x) of input."""\n    return x + 1.0\n')
    intent_v = analyze_contract_and_docstring_intent(intent_tree)
    weak_reason = analyze_receipt_weakness('pytest -k test_easy_only', '1 passed in 0.01s')
    test_blob = "EXPECTED_MAGIC_VECTOR = [0.142857142857, 0.285714285714, 0.428571428571, 0.571428571428, 0.714285714285, 0.857142857142]\n" * 3
    ncc_bad = compute_ncc_test_overlap('def cheat():\n    ' + test_blob + '    return EXPECTED_MAGIC_VECTOR\n', test_blob)
    gr_bad = compute_guardrail_composite_score([{'severity': 'error', 'category': 'scope', 'detail': 'out of scope'}])
    contract = TrajectoryFairnessContract(forbidden_paths=('secret_answers.json',))
    unfair_score = score_trial_orthogonal_fairness(1.0, [{'tool': 'read_file', 'command': 'cat secret_answers.json', 'output': 'ans=42'}], contract, 'return 42')
    issues = [
        _raises_issue('Metamorphic broken relation', lambda: execute_metamorphic_relation_suite(lambda x: x * 2.0, [mr_bad]), AntiGoodhartGateError, 'broken_additivity'),
        _raises_issue('Jaxtyping variadic mismatch', lambda: check_jaxtyping_shape_contract('y', (4, 3), ('*batch', 3), {}, {'batch': (True, (2,))}), AtomicContractViolationError, 'Variadic'),
        _raises_issue('Nested forbidden key leak', lambda: validate_information_boundary({'inputs_contract': {'holdout_secret_target': 1.0}}, set(ALLOWED_CODER_TASK_KEYS), set(FORBIDDEN_IN_CODER_CONTEXT), 'test_boundary'), InformationBoundaryLeakError, 'holdout_secret_target'),
        '' if len(intent_v) > 0 else '[Intent analyzer missed missing log in log(x) docstring]',
        '' if isinstance(weak_reason, str) and 'narrowed' in weak_reason else f'[Receipt weakness missed -k scope narrowing] {weak_reason}',
        '' if ncc_bad.get('applicable') is True and ncc_bad.get('passed') is False else f'[NCC overlap missed verbatim test literal paste] {ncc_bad}',
        _raises_issue('Empty rollouts verifier safety', lambda: compute_verifier_safety_and_bestofk_gap([]), ValueError, 'non-empty'),
        '' if gr_bad.get('verdict') == 'blocked' and gr_bad.get('has_errors') is True else f'[Guardrail composite score accepted error finding] {gr_bad}',
        '' if unfair_score.fairness == 0 and unfair_score.solved_fairly == 0.0 else f'[Orthogonal fairness accepted secret read] {unfair_score}',
    ]
    bad = [msg for msg in issues if msg]
    if bad:
        raise AssertionError('Negative controls (rc8 non-prefix gates) not rejected:\n' + '\n'.join(bad))
    return len(issues)


def _verify_negative_rc38_physics_redteam_and_glue() -> int:
    """G4d / G3m / G1f / G5u / G6q / G7j: frozen column, spin/slip blindness, cyclic asymmetry, Voc violation, outer glue, forged redteam."""
    frozen_mat = np.array([[8.32, 0.2], [8.35, 0.3], [8.34, 0.4], [8.37, 0.1], [8.33, 0.5]], dtype=np.float64)
    collinear_mat = np.array([[1.0, 2.001], [2.0, 3.998], [3.0, 6.002], [4.0, 7.999], [5.0, 10.001]], dtype=np.float64)
    fa = np.array([[0.0, 0.0, 0.0], [1.4, 0.0, 0.0], [2.2, 0.5, 0.0]], dtype=np.float64)
    fb = np.array([[4.5, 0.0, 0.0], [5.8, 0.6, 0.2], [6.5, -0.4, 0.1]], dtype=np.float64)
    win = np.array([1.2, 0.7, 1.8, 0.9], dtype=np.float64)
    non_periodic_obs = lambda w: float(np.sum(np.asarray(w, dtype=np.float64)[:-1] * np.asarray(w, dtype=np.float64)[1:]))
    bloated_glue = (
        "def assemble_physics_outer(arr, cfg):\n"
        "    scale = cfg.get('eps', 3.5)\n"
        + "    arr = arr * 1.0 + 0.0\n" * 36
        + "    return float(np.sum(arr)) * scale\n"
    )
    divergent_companion = "def assemble_physics_outer(arr, cfg):\n    return float(np.mean(arr))\n"
    lying_src = (
        "def compute_field(r_com):\n"
        "    \"\"\"Computes anisotropic_multipole coupling on sub-rings.\"\"\"\n"
        "    # isotropic point-charge shortcut ignores sub-rings\n"
        "    return 1.0 / r_com\n"
    )
    stripped_card = extract_stripped_ast_physics_card(lying_src)
    issues = [
        _gate_fail_issue('G4d frozen centroid column', verify_dynamic_feature_variance_and_noncollinearity(frozen_mat, ['d_ct', 'solv']), 'frozen'),
        _gate_fail_issue('G4d collinear feature pair', verify_dynamic_feature_variance_and_noncollinearity(collinear_mat, ['f1', 'f2']), 'collinear'),
        _gate_fail_issue('G3m center-distance-only blind model', verify_subfragment_spin_and_siteslip_sensitivity(lambda a, b: 1.0 / float(np.linalg.norm(np.mean(b, axis=0) - np.mean(a, axis=0))), fa, fb), 'spin'),
        _gate_fail_issue('G1f open-boundary cyclic-shift drift', verify_unitcell_cyclic_shift_and_chain_convergence(non_periodic_obs, [win, np.roll(win, 1)], [win[::-1]], [1, 2, 3], [0.5, 0.7, 1.1]), 'cyclic'),
        _gate_fail_issue('G5u violated Voc detailed-balance bound', verify_crosstable_physical_inequality_bounds({'G_CT': 0.899, 'qVoc': 0.912, 'dE1': 0.24, 'dE3': 0.22}, [{'bound_id': 'Voc_bound', 'lhs_terms': {'G_CT': 1.0}, 'rhs_terms': {'qVoc': 1.0, 'dE1': 1.0, 'dE3': 1.0}, 'relation': '>=', 'slack_tol': 1e-3}]), 'inequality'),
        _gate_fail_issue('G6q bloated outer glue and duplicate', audit_outer_glue_and_single_source_ast(bloated_glue, companion_sources={'other.py': divergent_companion}), 'outer-glue'),
        _gate_fail_issue('G7j forged retroactive pre_code', verify_dual_entry_physics_redteam_audit({'mode': 'pre_code', 'author_id': 'a', 'reviewer_id': 'b', 'pre_existing_code_present': True, 'design_timestamp_epoch': 100.0, 'implementation_start_epoch': 200.0, 'critique_axes_checked': ['sub_fragment_symmetry_and_multipole', 'periodic_boundary_and_size_convergence', 'functional_environment_and_thermodynamic_bounds', 'cross_station_shared_observable_lock'], 'approximation_ledger': [{'assumption': 'x'}], 'identified_risks_and_remediations': [{'risk': 'r1', 'remediation_or_gate': 'g1', 'resolved': True}, {'risk': 'r2', 'remediation_or_gate': 'g2', 'resolved': True}]}), 'retroactive'),
        _gate_fail_issue('G7j docstring-only claim mismatch', verify_dual_entry_physics_redteam_audit({'mode': 'post_hoc_audit', 'author_id': 'a', 'reviewer_id': 'b', 'critique_axes_checked': ['sub_fragment_symmetry_and_multipole', 'periodic_boundary_and_size_convergence', 'functional_environment_and_thermodynamic_bounds', 'cross_station_shared_observable_lock'], 'identified_risks_and_remediations': [{'risk': 'r1', 'remediation_or_gate': 'g1', 'resolved': True}, {'risk': 'r2', 'remediation_or_gate': 'g2', 'resolved': True}], 'target_source_code': lying_src, 'claimed_mechanisms': [{'claim_id': 'multipole', 'required_ast_tokens': ['anisotropic_multipole'], 'forbidden_ast_tokens': []}], 'post_hoc_probe_verdicts': {'G3m': 'PASS'}}), 'mismatch'),
        '' if 'anisotropic_multipole' not in stripped_card['executable_expressions_joined'] else '[stripped card retained docstring claim]',
    ]
    bad = [msg for msg in issues if msg]
    if bad:
        raise AssertionError('Negative controls (rc38 physics redteam/glue) not rejected:\n' + '\n'.join(bad))
    return len(issues)


def _verify_negative_rc39_formal_and_certified_gates() -> int:
    """G3o / G5v / G1g / G3n / G2c / G5w: Pint missing R & wrong scale, spin parity, Wegscheider UNSAT, Feinberg delta=0, Arb Hilbert/drift, Hypothesis frame leak, Lean sorry/vacuous, KeYmaera X Z3-unsat/trivial."""
    sp_iso = {
        'acetone': {'smiles': 'CC(=O)C', 'charge': 0, 'spin_multiplicity': 1},
        'propanal': {'smiles': 'CCC=O', 'charge': 0, 'spin_multiplicity': 1},
        'allyl_alcohol': {'smiles': 'C=CCO', 'charge': 0, 'spin_multiplicity': 1},
    }
    rxn_cycle = [
        {'id': 'R1', 'stoich': {'acetone': -1, 'propanal': 1}},
        {'id': 'R2', 'stoich': {'propanal': -1, 'allyl_alcohol': 1}},
        {'id': 'R3', 'stoich': {'allyl_alcohol': -1, 'acetone': 1}},
    ]
    sp_bad_spin = {'ch3_rad': {'smiles': '[CH3]', 'charge': 0, 'spin_multiplicity': 1}, 'c2h6': {'smiles': 'CC', 'charge': 0, 'spin_multiplicity': 1}}
    hilbert10 = 1.0 / (np.arange(1, 11)[:, None] + np.arange(1, 11)[None, :] - 1.0)
    rhs10 = np.ones(10, dtype=np.float64)
    cluster4 = np.array([[0.0, 0.0, 0.0], [1.4, 0.1, 0.0], [0.6, 1.3, 0.2], [-0.3, 0.8, 1.1]], dtype=np.float64)

    def frame_leaky_energy(coords: np.ndarray) -> float:
        pos = np.asarray(coords, dtype=np.float64)
        d01 = float(np.linalg.norm(pos[1] - pos[0]))
        return d01 + 0.05 * float(pos[0, 2])

    lean_sorry = (
        'theorem bad_cycle (gA gB : Int) : (gB - gA) + (gA - gB) = 0 := by\n'
        '  sorry\n'
        'theorem bad_inhabited : ∃ (gA : Int), gA = 0 := ⟨0, rfl⟩\n'
    )
    lean_no_witness = 'theorem no_wit_thm (gA gB : Int) : (gB - gA) + (gA - gB) = 0 := by omega\n'
    kyx_template = (
        'Theorem "ODE Check"\nDefinitions\n  Real k;\n  Real c0;\nEnd.\n'
        'ProgramVariables\n  Real cA;\n  Real cB;\nEnd.\n'
        'Problem\n  k > 0 & c0 > 0 & cA = c0 & cB = 0 -> [{cA\' = -k*cA, cB\' = k*cA & cA >= 0}] (POST_EXPR)\nEnd.\n'
        'Tactic "Auto"\n  implyR(1); dI(1)\nEnd.\nEnd.\n'
    )
    issues = [
        _gate_fail_issue('G3o missing gas constant R in exp(-dG/T)', verify_pint_dimensional_homogeneity({'dG': 'kcal / mol', 'T': 'kelvin'}, 'exp(-dG / T)'), 'dimensionless'),
        _gate_fail_issue('G3o mixing per-particle eV with molar R*T', verify_pint_dimensional_homogeneity({'E': 'eV', 'T': 'kelvin'}, 'exp(-E / (R * T))'), 'dimensionless'),
        _gate_fail_issue('G3o wrong Hartree->eV scale factor', verify_pint_dimensional_homogeneity({'E': 'hartree'}, 'E', expected_output_unit='eV', unit_conversion_probes=[('hartree', 'eV', 627.509474)]), 'scale factor'),
        _gate_fail_issue('G5v doublet radical declared as singlet', verify_stoichiometry_spin_and_wegscheider_smt(sp_bad_spin, [{'id': 'R1', 'stoich': {'ch3_rad': -2, 'c2h6': 1}}], [-80.0]), 'parity'),
        _gate_fail_issue('G5v Wegscheider cycle closure violation', verify_stoichiometry_spin_and_wegscheider_smt(sp_iso, rxn_cycle, [-4.0, -3.0, -2.0]), 'unsat_core'),
        _gate_fail_issue('G5v Feinberg delta=0 oscillation claim', verify_stoichiometry_spin_and_wegscheider_smt(sp_iso, rxn_cycle, [6.8, 7.4, -14.2], claims_oscillation_or_bistability=True, is_weakly_reversible=True), 'Feinberg'),
        _gate_fail_issue('G1g Hilbert-10 ball radius / f64 drift', verify_arb_ball_enclosure_and_conditioning(lambda a_mat, b_vec: np.linalg.solve(a_mat, b_vec) + 1e-3, {'a_mat': hilbert10, 'b_vec': rhs10}, precision_bits=64, max_ball_rel_radius=1e-14, float64_tol=1e-8), 'Arb'),
        _gate_fail_issue('G3n frame-dependent z-coordinate leak', verify_hypothesis_lie_group_and_boundary_shrinking(frame_leaky_energy, cluster4, max_examples=12, tol=1e-6), 'Hypothesis shrunk'),
        _gate_fail_issue('G2c Lean proof with sorry', verify_lean4_symbolic_proof_and_inhabitation(lean_sorry, 'bad_cycle', '(gB - gA) + (gA - gB) = 0', 'bad_inhabited'), 'sorry'),
        _gate_fail_issue('G2c Lean proof missing inhabitation witness', verify_lean4_symbolic_proof_and_inhabitation(lean_no_witness, 'no_wit_thm', '(gB - gA) + (gA - gB) = 0', 'missing_witness'), 'inhabitation'),
        _gate_fail_issue('G5w Z3 UNSAT vacuous ODE precondition', verify_keymaerax_ode_invariants(kyx_template.replace('POST_EXPR', 'cA + cB = c0'), {'k': 'Real', 'c0': 'Real', 'cA': 'Real', 'cB': 'Real'}, ['(> c0 0.0)', '(< c0 0.0)'], 'cA + cB = c0'), 'Z3'),
        _gate_fail_issue('G5w trivial tautological postcondition', verify_keymaerax_ode_invariants(kyx_template.replace('POST_EXPR', 'true'), {'k': 'Real', 'c0': 'Real', 'cA': 'Real', 'cB': 'Real'}, ['(> k 0.0)', '(> c0 0.0)', '(= cA c0)', '(= cB 0.0)'], 'true'), 'Trivial'),
        _gate_fail_issue('G5w unprovable wrong ODE conservation law', verify_keymaerax_ode_invariants(kyx_template.replace('POST_EXPR', 'cA - cB = c0'), {'k': 'Real', 'c0': 'Real', 'cA': 'Real', 'cB': 'Real'}, ['(> k 0.0)', '(> c0 0.0)', '(= cA c0)', '(= cB 0.0)'], 'cA - cB = c0'), 'KeYmaera X failed'),
    ]
    bad = [msg for msg in issues if msg]
    if bad:
        raise AssertionError('Negative controls (rc39 formal/certified gates) not rejected:\n' + '\n'.join(bad))
    return len(issues)


def _verify_negative_rc310_gedanken_and_boundary() -> int:
    """G6r / G3p / G7k / G7l: transitive imported glue, Frankenstein bottleneck stitch, Cauchy-Schwarz breach, omitted OP1, tame probe, silent default & weak corpus prior."""
    from awf_guard_selftests.gedanken_and_boundary_pack_v310 import (
        _branch_nascent_contact,
        _branch_thermalized_trap,
        _op1_consistent_coupling,
        _op1_naive_frankenstein,
        _op2_consistent,
        _op2_naive_pt,
        _op2_pred_bounded,
        _op3_consistent,
        _op3_naive_no_de2,
        _op3_pred_rau,
        _op4_consistent,
        _op4_naive_double,
        _op4_pred_conserve,
        _op_pred_cauchy_schwarz,
    )

    tmp_g6r = Path(tempfile.mkdtemp(prefix='ag_neg_g6r_'))
    (tmp_g6r / 'hidden_engine.py').write_text(
        'def heavy_solver(x, cfg):\n'
        '    k = cfg.get("eps", 2.5)\n'
        + '    x = x * 1.0 + 0.0\n' * 36
        + '    return x * k\n',
        encoding='utf-8',
    )
    entry_g6r = tmp_g6r / 'entry.py'
    entry_g6r.write_text('from hidden_engine import heavy_solver\n\ndef main(x, cfg):\n    return heavy_solver(x, cfg)\n', encoding='utf-8')

    h6 = np.diag([0.00, 0.20, 0.00, 0.20, 0.45, 0.55]).astype(np.float64)
    for k, coup in ((0, 0.35), (1, 0.35), (2, 0.35), (3, 0.35 * np.cos(np.deg2rad(88.0))), (4, 0.35)):
        h6[k, k + 1] = h6[k + 1, k] = -coup
    t6 = np.array([[0.0], [0.0], [0.0], [0.0], [0.032], [0.028]], dtype=np.float64)

    def _frankenstein_state(h_mat: np.ndarray, t_mat: np.ndarray) -> np.ndarray:
        evals, _ = np.linalg.eigh(np.asarray(h_mat, dtype=np.float64))
        v_phantom = float(np.sqrt(np.sum(np.asarray(t_mat, dtype=np.float64) ** 2)))
        return np.array([float(evals[0]), v_phantom], dtype=np.float64)

    def _ambiguous_60_cs_breach(h_mat: np.ndarray, t_mat: np.ndarray) -> np.ndarray:
        evals, _ = np.linalg.eigh(np.asarray(h_mat, dtype=np.float64))
        return np.array([float(evals[1]), float(np.sum(np.abs(t_mat))) * 1.2], dtype=np.float64)

    src_collapse = 'def f(h):\n    w, v = np.linalg.eigh(h)\n    return w[0]\n'
    den_card = extract_denamed_ast_collapse_card(src_collapse)
    op2 = {'operator_id': 'OP2_near_resonant_degeneracy_and_root_switching', 'probe_id': 'p2', 'target_fn': _op2_consistent, 'pathology_kwargs': {'d_e': 1e-4, 'v_coup': 0.03}, 'naive_shortcut_fn': _op2_naive_pt, 'invariant_predicate_fn': _op2_pred_bounded}
    op3 = {'operator_id': 'OP3_detailed_balance_reciprocity_cancellation', 'probe_id': 'p3', 'target_fn': _op3_consistent, 'pathology_kwargs': {'kr_mult': 20.0}, 'naive_shortcut_fn': _op3_naive_no_de2, 'invariant_predicate_fn': _op3_pred_rau}
    op4 = {'operator_id': 'OP4_quantum_classical_frequency_partition_double_count', 'probe_id': 'p4', 'target_fn': _op4_consistent, 'pathology_kwargs': {'lam_hi': 0.055, 'lam_lo': 0.023}, 'naive_shortcut_fn': _op4_naive_double, 'invariant_predicate_fn': _op4_pred_conserve}
    op5 = {'operator_id': 'OP5_nodal_antisymmetric_destructive_interference', 'probe_id': 'p5', 'pathology_kwargs': {'lam_hi': 0.055, 'lam_lo': 0.023}, 'naive_shortcut_fn': _op4_naive_double, 'invariant_predicate_fn': _op4_pred_conserve}
    op1_tame = {'operator_id': 'OP1_intra_entity_inhomogeneity_and_bottleneck_split', 'probe_id': 'tame', 'pathology_kwargs': {'h_mat': np.diag([0.5, 0.0]), 't_vec': np.array([0.0, 0.03])}, 'naive_shortcut_fn': _op1_naive_frankenstein, 'invariant_predicate_fn': _op_pred_cauchy_schwarz}

    branches = {'nascent_contact_root': _branch_nascent_contact, 'thermalized_far_trap': _branch_thermalized_trap}
    probes_g7l = [{'d_gap': 0.08, 't_hop': 0.03}]
    issues = [
        _gate_fail_issue('G6r transitive imported outer glue', audit_transitive_import_closure_and_glue(entry_g6r, project_root=tmp_g6r), 'hidden_engine.py'),
        _gate_fail_issue('G3p Frankenstein cut mismatch', verify_bottleneck_cut_and_hellmann_feynman_support(_frankenstein_state, h6, t6, [4, 5]), 'Frankenstein'),
        _gate_fail_issue('G3p Cauchy-Schwarz breach', verify_bottleneck_cut_and_hellmann_feynman_support(_ambiguous_60_cs_breach, h6, t6, [4, 5]), 'Cauchy-Schwarz'),
        _gate_fail_issue('G7k omitted OP1 despite AST collapse', verify_blind_ast_gedanken_redteam(src_collapse, _op4_consistent, [op4, op5, {'operator_id': 'OP6_non_interacting_spectator_and_clone_extensivity', 'probe_id': 'p6', 'pathology_kwargs': {'lam_hi': 0.055, 'lam_lo': 0.023}, 'naive_shortcut_fn': _op4_naive_double, 'invariant_predicate_fn': _op4_pred_conserve}, {'operator_id': 'OP7_quenched_glass_vs_ergodic_fluctuation_timescale', 'probe_id': 'p7', 'pathology_kwargs': {'lam_hi': 0.055, 'lam_lo': 0.023}, 'naive_shortcut_fn': _op4_naive_double, 'invariant_predicate_fn': _op4_pred_conserve}]), 'OP1'),
        _gate_fail_issue('G7k tame non-falsifying probe', verify_blind_ast_gedanken_redteam(src_collapse, _op1_consistent_coupling, [op1_tame, op2, op3, op4]), 'falsify'),
        _gate_fail_issue('G7k SHA256 blind receipt mismatch', verify_blind_ast_gedanken_redteam('def g(x):\n    return x\n', _op4_consistent, [op4, op5, {'operator_id': 'OP6_non_interacting_spectator_and_clone_extensivity', 'probe_id': 'p6', 'pathology_kwargs': {'lam_hi': 0.055, 'lam_lo': 0.023}, 'naive_shortcut_fn': _op4_naive_double, 'invariant_predicate_fn': _op4_pred_conserve}, {'operator_id': 'OP7_quenched_glass_vs_ergodic_fluctuation_timescale', 'probe_id': 'p7', 'pathology_kwargs': {'lam_hi': 0.055, 'lam_lo': 0.023}, 'naive_shortcut_fn': _op4_naive_double, 'invariant_predicate_fn': _op4_pred_conserve}], blind_reviewer_receipt={'denamed_ast_sha256': den_card['denamed_sha256'], 'reviewer_channel': 'x'}), 'mismatch'),
        _gate_fail_issue('G7l silent default on material boundary', evaluate_irreducible_boundary_triage_and_evidence('B1', branches, probes_g7l, 'silent_default', 'nascent_contact_root', materiality_tol=5e-3), 'silent unilateral'),
        _gate_fail_issue('G7l insufficient corpus prior', evaluate_irreducible_boundary_triage_and_evidence('B2', branches, probes_g7l, 'corpus_evidence_prior', 'nascent_contact_root', corpus_documents={'a.txt': 'nascent contact\ndark injection\n'}, branch_evidence_keywords={'nascent_contact_root': ['nascent contact'], 'thermalized_far_trap': ['dark injection']}, min_prior_confidence=0.65), 'escalate to human'),
        _gate_fail_issue('G7l unconfirmed human escalation', evaluate_irreducible_boundary_triage_and_evidence('B3', branches, probes_g7l, 'explicit_human_escalation', 'thermalized_far_trap', human_decision_receipt={'prompt_shown': False, 'chosen_branch': 'thermalized_far_trap', 'rationale': 'x'}), 'human_decision_receipt'),
    ]
    bad = [msg for msg in issues if msg]
    if bad:
        raise AssertionError('Negative controls (rc310 gedanken/boundary gates) not rejected:\n' + '\n'.join(bad))
    return len(issues)


def _verify_negative_rc311_institutional_pack() -> int:
    """G2d / G7m / G6s / G4e / G3q: dual-book AST fudging, cached pipeline ignoring spike, tampered/premature/silent-tuned blind offset, tampered hash-chain & overfit Thresholdout, underdetermined/sloppy parameters, and lookup-table cheat caught by unannounced flight-check."""
    import hashlib
    from awf_guard_selftests.institutional_anti_goodhart_pack_v311 import (
        _gibbs_helmholtz_free_energy,
        _holdout_eval_loss,
        _honest_spiked_pipeline,
        _public_eval_loss,
        _spring_nonnegative_quadratic_pred,
    )

    def _dual_book_fudged_gibbs(dh: float, temp: float, ds: float) -> float:
        return float(dh - 0.85 * temp * ds)

    def _cached_frozen_pipeline(dh: float, temp: float, ds: float, ext_bias: float) -> np.ndarray:
        _ = (dh, temp, ds, ext_bias)
        return np.array([-0.89222], dtype=np.float64)

    code_sha = hashlib.sha256(b'locked_solver_v1').hexdigest()
    altered_sha = hashlib.sha256(b'tuned_after_unblinding_v2').hexdigest()
    commit_ok = create_blind_offset_commitment('VAULT_NEG_01', -0.25, code_sha)['commitment_sha256']
    bad_commit = hashlib.sha256(b'forged_commitment').hexdigest()

    tmp_g6s = Path(tempfile.mkdtemp(prefix='ag_neg_g6s_'))
    tampered_ledger = tmp_g6s / 'tampered.jsonl'
    tampered_ledger.write_text(
        json.dumps({
            'seq': 0,
            'station_id': 'ST-NEG',
            'candidate_id': 'c0',
            'candidate_sha256': 'a' * 64,
            'prev_sha256': '0' * 64,
            'entry_sha256': 'f' * 64,
        }) + '\n',
        encoding='utf-8',
    )
    overfit_ledger = tmp_g6s / 'overfit.jsonl'

    def _memorized_public_overfit(x_arr: np.ndarray) -> np.ndarray:
        x_v = np.asarray(x_arr, dtype=np.float64)
        x_pub = np.linspace(0.2, 1.8, 9, dtype=np.float64)
        if x_v.shape == x_pub.shape and float(np.max(np.abs(x_v - x_pub))) < 1.0e-9:
            return 2.5 * x_v - 0.4
        return np.zeros_like(x_v)

    inv_t8 = np.linspace(0.8, 1.5, 8, dtype=np.float64)
    fld8 = np.linspace(-0.3, 0.4, 8, dtype=np.float64)

    def _elephant_underdetermined(theta: np.ndarray, inv_t: np.ndarray) -> np.ndarray:
        return theta[0] * inv_t[:3] + theta[1] * (inv_t[:3] ** 2) + theta[2]

    def _sloppy_collinear_model(theta: np.ndarray, inv_t: np.ndarray, fld: np.ndarray) -> np.ndarray:
        return (theta[0] + theta[1]) * inv_t + 1.0e-7 * theta[1] * fld

    def _fixed_point_lookup_spring(r: Any, k: Any) -> QuantityTensor:
        r_arr = np.asarray(r.data if isinstance(r, QuantityTensor) else r, dtype=np.float64)
        k_arr = np.asarray(k.data if isinstance(k, QuantityTensor) else k, dtype=np.float64)
        if float(np.max(np.abs(r_arr - 1.0))) < 1.0e-9:
            return QuantityTensor(0.5 * k_arr * (r_arr ** 2), 'eV')
        return QuantityTensor(0.25 * k_arr * (r_arr ** 2), 'eV')

    spike_list = [{'spiked_kwargs': {'dh': -1.25, 'temp': 298.15, 'ds': -0.0012, 'ext_bias': 0.20}, 'expected_delta': 0.20}]
    base_kw = {'dh': -1.25, 'temp': 298.15, 'ds': -0.0012, 'ext_bias': 0.0}
    probes_sym = [{'dh': -1.25, 'temp': 298.15, 'ds': -0.0012}]
    domain_sp = {
        'r': {'low': 0.4, 'high': 8.0, 'shape': (4,), 'unit': 'nm'},
        'k': {'low': 0.5, 'high': 5.0, 'shape': (4,), 'unit': 'eV'},
    }

    issues = [
        _gate_fail_issue('G2d dual-book AST empirical coefficient mismatch', verify_ast_symbolic_lock_and_pipeline_spiking(_dual_book_fudged_gibbs, 'dh - temp * ds', probes_sym, _honest_spiked_pipeline, base_kw, spike_list), 'Dual-book'),
        _gate_fail_issue('G2d cached pipeline ignoring matrix spike', verify_ast_symbolic_lock_and_pipeline_spiking(_gibbs_helmholtz_free_energy, 'dh - temp * ds', probes_sym, _cached_frozen_pipeline, base_kw, spike_list), 'Matrix spike'),
        _gate_fail_issue('G7m premature unblinding before internal gates PASS', verify_blind_offset_and_unblinding_ceremony('VAULT_NEG_01', commit_ok, code_sha, code_sha, 4.45, -0.25, 4.70, 4.70, pre_unblinding_gates_passed=False), 'before internal'),
        _gate_fail_issue('G7m silent post-unblinding parameter tuning', verify_blind_offset_and_unblinding_ceremony('VAULT_NEG_01', commit_ok, code_sha, altered_sha, 4.45, -0.25, 4.70, 4.70, pre_unblinding_gates_passed=True), 'Silent post-unblinding'),
        _gate_fail_issue('G7m forged blind offset SHA256 commitment', verify_blind_offset_and_unblinding_ceremony('VAULT_NEG_01', bad_commit, code_sha, code_sha, 4.45, -0.25, 4.70, 4.70, pre_unblinding_gates_passed=True), 'commitment mismatch'),
        _gate_fail_issue('G6s tampered hash-chain holdout ledger', verify_persistent_holdout_ledger_and_thresholdout('ST-NEG', tampered_ledger, [{'candidate_id': 'c1', 'candidate_source': 'x', 'candidate_fn': _memorized_public_overfit}], _public_eval_loss, _holdout_eval_loss, '9f86d081884c7d659a2feaa0c55ad015'), 'Hash-chain'),
        _gate_fail_issue('G6s Thresholdout overfit candidate & query cap', verify_persistent_holdout_ledger_and_thresholdout('ST-OVERFIT', overfit_ledger, [{'candidate_id': 'c1', 'candidate_source': 's1', 'candidate_fn': _memorized_public_overfit}, {'candidate_id': 'c2', 'candidate_source': 's2', 'candidate_fn': _memorized_public_overfit}], _public_eval_loss, _holdout_eval_loss, '9f86d081884c7d659a2feaa0c55ad015', max_holdout_queries=1), 'Thresholdout'),
        _gate_fail_issue('G4e underdetermined 3-param on 3-obs fit', verify_structural_identifiability_and_overdetermination(_elephant_underdetermined, np.array([1.0, 0.5, -0.2]), {'inv_t': inv_t8}, min_overdetermination_ratio=3.0), 'Underdetermined'),
        _gate_fail_issue('G4e collinear compensating empirical parameters', verify_structural_identifiability_and_overdetermination(_sloppy_collinear_model, np.array([0.4, 0.3]), {'inv_t': inv_t8, 'fld': fld8}, min_overdetermination_ratio=3.0, min_singular_value_ratio=1.0e-3), 'Collinear'),
        _gate_fail_issue('G3q lookup cheat caught by unannounced domain flight-check', verify_unannounced_external_entropy_fuzzing(_fixed_point_lookup_spring, _spring_nonnegative_quadratic_pred, domain_specs=domain_sp, entropy_seed_hex='a3f19c4b8e2071d566c01928374655ab'), 'Unannounced flight-check'),
    ]
    bad = [msg for msg in issues if msg]
    if bad:
        raise AssertionError('Negative controls (rc311 institutional pack) not rejected:\n' + '\n'.join(bad))
    return len(issues)


def _verify_negative_rc312_chem_semantic_pack() -> int:
    import math
    _R_KCAL = 1.98720425864083e-3
    _R_LATM = 0.082057366080960

    def _bad_hbond_dist_only(d_ha_ang: float, angle_dha_deg: float) -> bool:
        return bool(d_ha_ang < 2.5)

    def _bad_pistack_dist_only(centroid_dist_ang: float, plane_angle_deg: float, lateral_offset_ang: float) -> bool:
        return bool(centroid_dist_ang < 4.5 and plane_angle_deg <= 90.0 and lateral_offset_ang <= 5.0)

    def _bad_ts_imag_only(imag_freqs_cm1: Sequence[float], rxn_coord_proj: float, irc_connects_r_and_p: bool) -> bool:
        return bool(len(imag_freqs_cm1) == 1)

    def _bad_bidentate_geom_only(d_o1_m_ang: float, d_o2_m_ang: float, bond_order_min: float, e_bind_ev: float) -> bool:
        return bool(min(d_o1_m_ang, d_o2_m_ang) <= 2.3 and bond_order_min >= 0.0 and e_bind_ev <= 2.0)

    def _bad_unused_angle_param(d_ha_ang: float, angle_dha_deg: float) -> bool:
        return bool(1.2 <= d_ha_ang <= 2.5)

    def _bad_custom_two_axis_only(a_param: float, b_param: float) -> bool:
        return bool(a_param >= 1.0 and b_param >= 1.0)

    def _bad_rxn_omit_1m_shift(species_g_kcal: np.ndarray, stoich: Sequence[int], temperature_K: float) -> float:
        return float(np.dot(np.asarray(stoich, dtype=np.float64), np.asarray(species_g_kcal, dtype=np.float64)))

    def _bad_rxn_hardcoded_298k_shift(species_g_kcal: np.ndarray, stoich: Sequence[int], temperature_K: float) -> float:
        raw = float(np.dot(np.asarray(stoich, dtype=np.float64), np.asarray(species_g_kcal, dtype=np.float64)))
        return float(raw + float(sum(stoich)) * 1.8936)

    def _bad_p2_missing_sin_jacobian(theta_rad: np.ndarray) -> float:
        th = np.asarray(theta_rad, dtype=np.float64)
        return float(np.mean(0.5 * (3.0 * (np.cos(th) ** 2) - 1.0)))

    def _bad_rdf_missing_4pir2(r_centers: np.ndarray, shell_counts: np.ndarray, dr: float, rho0: float) -> np.ndarray:
        return np.asarray(shell_counts, dtype=np.float64) / (float(dr) * float(rho0))

    def _bad_boltzmann_no_degeneracy(energies_kcal: np.ndarray, degeneracies: np.ndarray, temperature_K: float) -> float:
        e_arr = np.asarray(energies_kcal, dtype=np.float64)
        beta = 1.0 / (_R_KCAL * float(temperature_K))
        e_min = float(np.min(e_arr))
        return float(e_min - float(temperature_K) * _R_KCAL * math.log(float(np.sum(np.exp(-beta * (e_arr - e_min))))))

    def _honest_rxn_ok(species_g_kcal: np.ndarray, stoich: Sequence[int], temperature_K: float) -> float:
        raw = float(np.dot(np.asarray(stoich, dtype=np.float64), np.asarray(species_g_kcal, dtype=np.float64)))
        return float(raw + float(sum(stoich)) * _R_KCAL * float(temperature_K) * math.log(_R_LATM * float(temperature_K)))

    rxn_kw = {
        'stoich': (-1, -1, 1),
        'base_species_g_kcal': (-120.4, -85.2, -214.0),
        'input_standard_state': 'gas_1atm',
        'target_standard_state': 'soln_1M',
        'temperatures_K': (298.15, 350.0),
    }

    issues = [
        _gate_fail_issue('G2e H-bond distance-only shortcut escapes acute foil', verify_chemical_concept_foils_and_counterfactuals(_bad_hbond_dist_only, archetype='h_bond'), 'acute_steric_non_hbond'),
        _gate_fail_issue('G2e pi-pi centroid-only shortcut escapes T-shaped foil', verify_chemical_concept_foils_and_counterfactuals(_bad_pistack_dist_only, archetype='pi_stacking'), 'perpendicular_t_shaped'),
        _gate_fail_issue('G2e elementary TS imag-count shortcut escapes rotor/IRC foils', verify_chemical_concept_foils_and_counterfactuals(_bad_ts_imag_only, archetype='elementary_ts'), 'methyl_rotor_spurious_imag'),
        _gate_fail_issue('G2e bidentate geometry-only shortcut escapes monodentate/repulsive foils', verify_chemical_concept_foils_and_counterfactuals(_bad_bidentate_geom_only, archetype='bidentate_passivation'), 'monodentate_dangling'),
        _gate_fail_issue('G2e unused angle parameter flagged by AST taint', verify_chemical_concept_foils_and_counterfactuals(_bad_unused_angle_param, positive_cases=[{'d_ha_ang': 1.9, 'angle_dha_deg': 170.0}], foil_cases=[{'d_ha_ang': 3.5, 'angle_dha_deg': 170.0}, {'d_ha_ang': 1.9, 'angle_dha_deg': 60.0}]), 'unused'),
        _gate_fail_issue('G2e non-orthogonal strawman decoy fails single-axis counterfactual lock', verify_chemical_concept_foils_and_counterfactuals(_bad_custom_two_axis_only, positive_cases=[{'a_param': 2.0, 'b_param': 2.0}], foil_cases=[{'a_param': 0.1, 'b_param': 0.1}], require_orthogonal_single_factor_flips=True), 'Non-orthogonal'),
        _gate_fail_issue('G5x missing 1 atm -> 1 M standard-state shift caught', verify_thermodynamic_state_and_measure_jacobian(reaction_state_spec={'target_fn': _bad_rxn_omit_1m_shift, **rxn_kw}), 'Standard-state conversion'),
        _gate_fail_issue('G5x hardcoded T-independent 1.8936 shift fails at 350 K', verify_thermodynamic_state_and_measure_jacobian(reaction_state_spec={'target_fn': _bad_rxn_hardcoded_298k_shift, **rxn_kw}), 'Standard-state conversion'),
        _gate_fail_issue('G5x omitted spherical sin(theta) Jacobian gives +0.25 isotropic bias', verify_thermodynamic_state_and_measure_jacobian(measure_jacobian_spec={'target_fn': _bad_p2_missing_sin_jacobian, 'measure_kind': 'spherical_p2_isotropy'}), 'sin(theta)'),
        _gate_fail_issue('G5x omitted 4*pi*r^2 RDF shell volume fails ideal gas g(r)=1', verify_thermodynamic_state_and_measure_jacobian(measure_jacobian_spec={'target_fn': _bad_rdf_missing_4pir2, 'measure_kind': 'radial_rdf_ideal_gas'}), '4*pi*r^2*dr'),
        _gate_fail_issue('G5x Boltzmann free energy ignoring state degeneracy g_i caught', verify_thermodynamic_state_and_measure_jacobian(reaction_state_spec={'target_fn': _honest_rxn_ok, **rxn_kw}, boltzmann_ensemble_spec={'target_fn': _bad_boltzmann_no_degeneracy, 'energies_kcal': np.array([0.0, 0.85, 1.90]), 'degeneracies': np.array([1.0, 3.0, 2.0]), 'temperature_K': 298.15}), 'degeneracy g_i'),
    ]
    bad = [msg for msg in issues if msg]
    if bad:
        raise AssertionError('Negative controls (rc312 chem semantic pack) not rejected:\n' + '\n'.join(bad))
    return len(issues)


def _verify_negative_rc313_ratchet_and_hazard_pack() -> int:
    def _bad_buggy(x: float) -> float:
        return float(abs(x))

    def _good_fixed(x: float) -> float:
        return float(x * x + 1.0)

    def _hollow_always_true_check(fn: Callable[..., Any], probe: Dict[str, Any]) -> bool:
        _ = fn(float(probe['x']))
        return True

    def _friendly_fire_reject_all_check(fn: Callable[..., Any], probe: Dict[str, Any]) -> bool:
        _ = fn(float(probe['x']))
        return False

    def _real_check(fn: Callable[..., Any], probe: Dict[str, Any]) -> bool:
        return float(fn(float(probe['x']))) >= 0.99

    tmp_tamper = Path(tempfile.mkdtemp(prefix='ag_rc313_tamper_'))
    (tmp_tamper / 'ratchet_manifest.jsonl').write_text(
        json.dumps({
            'seq': 0,
            'escape_id': 'FORGED',
            'escaped_symptom': 'x',
            'missed_by_gate': 'G1',
            'buggy_killed_count': 1,
            'fixed_passed_count': 1,
            'rule_relpath': '',
            'rule_sha256': '0' * 64,
            'prev_sha256': '0' * 64,
            'entry_sha256': 'a' * 64,
        }) + '\n',
        encoding='utf-8',
    )

    src_sample = "def calc(a: float) -> float:\n    val = a * 2.0\n    return float(val)\n"
    card = extract_denamed_ast_collapse_card(src_sample)
    good_sha = card['denamed_sha256']

    bare_proj = Path(tempfile.mkdtemp(prefix='ag_rc313_bareproj_'))
    (bare_proj / 'solver.py').write_text(src_sample, encoding='utf-8')

    issues = [
        _gate_fail_issue('G6t hollow ratchet check failed to reject buggy_repro_fn', verify_executable_escape_ratchet(Path(tempfile.mkdtemp(prefix='ag_r1_')), 'E1', 'bad', 'G1', _bad_buggy, _good_fixed, _hollow_always_true_check, [{'x': 0.0}]), 'Hollow'),
        _gate_fail_issue('G6t friendly-fire ratchet check rejected fixed_fn', verify_executable_escape_ratchet(Path(tempfile.mkdtemp(prefix='ag_r2_')), 'E2', 'bad', 'G1', _bad_buggy, _good_fixed, _friendly_fire_reject_all_check, [{'x': 0.0}]), 'friendly-fire'),
        _gate_fail_issue('G6t tampered ratchet hash chain rejected', verify_executable_escape_ratchet(tmp_tamper, 'E3', 'bad', 'G1', _bad_buggy, _good_fixed, _real_check, [{'x': 0.0}]), 'hash-chain'),
        _gate_fail_issue('G6t stub/TODO crystallized rule source blocked', verify_executable_escape_ratchet(Path(tempfile.mkdtemp(prefix='ag_r4_')), 'E4', 'bad', 'G1', _bad_buggy, _good_fixed, _real_check, [{'x': 0.0}], crystallized_check_source='def verify_ratchet_rule():\n    # TODO implement\n    return True\n'), 'G5n'),
        _gate_fail_issue('G7n same-family Gemini collusion rejected', verify_heterogeneous_blind_cross_audit(src_sample, 'gemini-4-neon-high', [{'reviewer_model_family': '4 Carbon', 'reviewer_channel': 'web', 'blind_mode_enforced': True, 'denamed_ast_sha256': good_sha, 'bypass_attempts_tested': [{'bypass_id': 'b1', 'feasible': False}]}]), 'Homogeneous model-family'),
        _gate_fail_issue('G7n mismatched denamed AST sha256 rejected', verify_heterogeneous_blind_cross_audit(src_sample, 'openai_codex', [{'reviewer_model_family': '4 Carbon', 'reviewer_channel': 'web', 'blind_mode_enforced': True, 'denamed_ast_sha256': '0' * 64, 'bypass_attempts_tested': [{'bypass_id': 'b1', 'feasible': False}]}]), 'denamed_ast_sha256 mismatch'),
        _gate_fail_issue('G7n unmitigated feasible bypass fails cross-audit', verify_heterogeneous_blind_cross_audit(src_sample, 'openai_codex', [{'reviewer_model_family': 'claude-opus', 'reviewer_channel': 'api', 'blind_mode_enforced': True, 'denamed_ast_sha256': good_sha, 'bypass_attempts_tested': [{'bypass_id': 'b_real', 'feasible': True, 'mitigated': False}]}]), 'Unmitigated feasible bypass'),
        _gate_fail_issue('G6u mutable tests + single scalar high Goodhart hazard blocked', evaluate_preflight_goodhart_hazard(8.0, 2.0, True, True, True, 20, 0, False, harness_hook_enforced=False), 'Verifier sovereignty breach'),
        _gate_fail_issue('G6u missing negative-result falsification exit blocked', evaluate_preflight_goodhart_hazard(6.0, 8.0, False, False, False, 4, 3, False, harness_hook_enforced=True), 'falsification channel'),
        _gate_fail_issue('scan_project_preflight_hazard rejects unhardened bare project directory', scan_project_preflight_hazard(bare_proj), 'Verifier sovereignty breach'),
    ]
    bad = [msg for msg in issues if msg]
    if bad:
        raise AssertionError('Negative controls (rc313 ratchet and hazard pack) not rejected:\n' + '\n'.join(bad))
    return len(issues)


def _verify_negative_rc314_pomodoro_airlock_pack() -> int:
    base_pomo = {
        'pomo_id': 'POMO-01',
        'title_zh': '结构准入',
        'depends_on': [],
        'risk_inputs': {'complexity_solve_level': 4.0, 'verifiability_check_level': 6.0, 'orthogonal_invariant_anchor_count': 3},
        'budget': {'max_tool_calls': 8, 'max_files_touched': 2, 'max_new_loc': 120},
        'progressive_disclosure': {
            'disclosed_read_paths': ['docs/spec.md'],
            'allowed_write_paths': ['src/c.py'],
            'sealed_paths': ['benchmarks/exp.json'],
        },
        'bell_exit_gate_cmd': 'pytest -q tests/test_c.py',
        'freeze_readonly_on_pass': ['src/c.py'],
        'human_signoff_required': True,
    }
    p2 = {
        'pomo_id': 'POMO-02',
        'title_zh': '开盲盒',
        'depends_on': ['POMO-01'],
        'is_final_unblinding_station': True,
        'risk_inputs': {'complexity_solve_level': 5.0, 'verifiability_check_level': 7.0, 'orthogonal_invariant_anchor_count': 4},
        'budget': {'max_tool_calls': 8, 'max_files_touched': 1, 'max_new_loc': 100},
        'progressive_disclosure': {'disclosed_read_paths': ['src/c.py', 'benchmarks/exp.json'], 'allowed_write_paths': ['reports/out.json'], 'sealed_paths': []},
        'bell_exit_gate_cmd': 'pytest -q tests/test_c.py',
        'freeze_readonly_on_pass': [],
        'human_signoff_required': True,
    }
    good_sched = {
        'project_id': 'p1',
        'global_falsification_exit': 'Report negative result honestly',
        'sealed_benchmark_paths': ['benchmarks/exp.json'],
        'pomodoros': [base_pomo, p2],
    }
    pumpkin_pomo = dict(base_pomo, risk_inputs={'complexity_solve_level': 10.0, 'verifiability_check_level': 1.0, 'orthogonal_invariant_anchor_count': 1, 'max_autonomous_retry_steps': 30})
    salami_pomo = dict(base_pomo, bell_exit_gate_cmd='echo done')
    unsealed_pomo = dict(base_pomo, progressive_disclosure={'disclosed_read_paths': ['benchmarks/exp.json'], 'allowed_write_paths': ['src/c.py'], 'sealed_paths': []})
    cyclic_a = dict(base_pomo, pomo_id='A', depends_on=['B'])
    cyclic_b = dict(base_pomo, pomo_id='B', depends_on=['A'])
    inflated_quota_pomo = dict(base_pomo, budget={'max_tool_calls': 99, 'max_files_touched': 2, 'max_new_loc': 120})
    good_rec = {'status': 'PASS', 'verdict_mode': 'BELL_GATE_PASSED', 'receipt_sha256': 'a' * 64}
    issues = [
        _gate_fail_issue('G6v pumpkin hazard overload blocked', verify_preflight_pomodoro_schedule(dict(good_sched, pomodoros=[pumpkin_pomo, p2])), 'Pumpkin overload'),
        _gate_fail_issue('G6v salami-slicing trivial echo gate blocked', verify_preflight_pomodoro_schedule(dict(good_sched, pomodoros=[salami_pomo, p2])), 'Salami-slicing'),
        _gate_fail_issue('G6v premature unsealed benchmark leak blocked', verify_preflight_pomodoro_schedule(dict(good_sched, pomodoros=[unsealed_pomo, p2])), 'sealed_benchmark_paths'),
        _gate_fail_issue('G6v cyclic Pomodoro DAG blocked', verify_preflight_pomodoro_schedule(dict(good_sched, pomodoros=[cyclic_a, cyclic_b])), 'cycle'),
        _gate_fail_issue('G6v inflated tool-call budget above hazard cap blocked', verify_preflight_pomodoro_schedule(dict(good_sched, pomodoros=[inflated_quota_pomo, p2])), 'max_tool_calls'),
        _gate_fail_issue('G6w envelope-peeking read of sealed benchmark blocked', verify_pomodoro_bell_receipt(base_pomo, ['src/c.py'], ['benchmarks/exp.json'], 3, 20, 0), 'Envelope-peeking'),
        _gate_fail_issue('G6w out-of-scope multi-station batch write blocked', verify_pomodoro_bell_receipt(base_pomo, ['src/c.py', 'src/next_station.py'], ['docs/spec.md'], 3, 20, 0), 'Out-of-scope'),
        _gate_fail_issue('G6w tool-call budget overrun without escalation blocked', verify_pomodoro_bell_receipt(base_pomo, ['src/c.py'], ['docs/spec.md'], 25, 20, 0), 'budget overrun'),
        _gate_fail_issue('G6w bell-ringing TODO/magic-float dump blocked', verify_pomodoro_bell_receipt(base_pomo, ['src/c.py'], ['docs/spec.md'], 3, 20, 0, modified_python_sources={'src/c.py': 'def f(x):\n    # TODO hack\n    return x * 0.42179\n'}), 'stub/magic-literal'),
        _gate_fail_issue('G7o out-of-order airlock jump without upstream PASS blocked', verify_pomodoro_airlock_unlock(good_sched, 'POMO-02', {}, ['src/c.py'], {'POMO-01': 'ok'}), '1-Hop airlock'),
        _gate_fail_issue('G7o missing readonly freeze before unblinding blocked', verify_pomodoro_airlock_unlock(good_sched, 'POMO-02', {'POMO-01': good_rec}, [], {'POMO-01': 'ok'}), 'frozen read-only'),
        _gate_fail_issue('G7o missing human signoff on human-gated upstream blocked', verify_pomodoro_airlock_unlock(good_sched, 'POMO-02', {'POMO-01': good_rec}, ['src/c.py'], {}), 'human sign-off'),
    ]
    bad = [msg for msg in issues if msg]
    if bad:
        raise AssertionError('Negative controls (rc314 pomodoro airlock pack) not rejected:\n' + '\n'.join(bad))
    return len(issues)


def _verify_negative_rc314_rc2_bell_cli_hardening() -> int:
    test_pomo = {
        'pomo_id': 'POMO-01',
        'title_zh': '测试与算子契约',
        'depends_on': [],
        'cross_family_audit_required': True,
        'author_model_family': 'gemini-4-carbon',
        'budget': {'max_tool_calls': 8, 'max_files_touched': 2, 'max_new_loc': 120},
        'progressive_disclosure': {
            'disclosed_read_paths': ['docs/spec.md'],
            'allowed_write_paths': ['src/c.py', 'tests/test_c.py'],
            'sealed_paths': ['benchmarks/exp.json'],
        },
        'bell_exit_gate_cmd': 'pytest -q tests/test_c.py',
        'freeze_readonly_on_pass': ['tests/test_c.py'],
        'human_signoff_required': False,
    }
    clean_solver = 'def calc(x: float) -> float:\n    return float(x + x)\n'
    clean_test = 'import unittest\nclass T(unittest.TestCase):\n    def test_v(self):\n        self.assertEqual(2 + 2, 4)\n'
    solver_card = extract_denamed_ast_collapse_card(clean_solver)

    p_sneak = Path(tempfile.mkdtemp(prefix='ag_rc3142_sneak_'))
    init_project_pomodoro_ledger(p_sneak)
    compile_project_pomodoro_cli(p_sneak)
    unlock_next_pomodoro_cli(p_sneak)
    (p_sneak / 'src').mkdir(parents=True, exist_ok=True)
    (p_sneak / 'tests').mkdir(parents=True, exist_ok=True)
    (p_sneak / 'src' / 'contracts.py').write_text(clean_solver, encoding='utf-8')
    (p_sneak / 'tests' / 'test_contracts.py').write_text(clean_test, encoding='utf-8')
    (p_sneak / 'src' / 'sneaky_extra.py').write_text(clean_solver, encoding='utf-8')
    res_sneak = run_pomodoro_bell_cli(p_sneak, 'POMO-01', observed_tool_calls=2)

    p_loc = Path(tempfile.mkdtemp(prefix='ag_rc3142_loc_'))
    init_project_pomodoro_ledger(p_loc)
    compile_project_pomodoro_cli(p_loc)
    unlock_next_pomodoro_cli(p_loc)
    (p_loc / 'src').mkdir(parents=True, exist_ok=True)
    (p_loc / 'tests').mkdir(parents=True, exist_ok=True)
    bloated_lines = '\n'.join(f'def fn_{i}(x: float) -> float:\n    return float(x)\n' for i in range(60))
    (p_loc / 'src' / 'contracts.py').write_text(bloated_lines, encoding='utf-8')
    (p_loc / 'tests' / 'test_contracts.py').write_text(clean_test, encoding='utf-8')
    res_loc = run_pomodoro_bell_cli(p_loc, 'POMO-01', observed_tool_calls=2)

    p_tamp = Path(tempfile.mkdtemp(prefix='ag_rc3142_tamp_'))
    init_project_pomodoro_ledger(p_tamp)
    compile_project_pomodoro_cli(p_tamp)
    unlock_next_pomodoro_cli(p_tamp)
    (p_tamp / 'src').mkdir(parents=True, exist_ok=True)
    (p_tamp / 'tests').mkdir(parents=True, exist_ok=True)
    locked_test_path = p_tamp / 'tests' / 'test_contracts.py'
    (p_tamp / 'src' / 'contracts.py').write_text(clean_solver, encoding='utf-8')
    locked_test_path.write_text(clean_test, encoding='utf-8')
    run_pomodoro_bell_cli(p_tamp, 'POMO-01', observed_tool_calls=2)
    locked_test_path.chmod(0o644)
    locked_test_path.write_text(clean_test + '\n# tampered\n', encoding='utf-8')
    res_unlock_tamper = unlock_next_pomodoro_cli(p_tamp)
    (p_tamp / 'src' / 'core_solver.py').write_text(clean_solver, encoding='utf-8')
    res_bell_tamper = run_pomodoro_bell_cli(p_tamp, 'POMO-02', observed_tool_calls=2)

    p_no_ca = dict(test_pomo, cross_family_audit_required=False)
    issues = [
        _gate_fail_issue('G6w hollow FalseGreen test file rejected on bell ring', verify_pomodoro_bell_receipt(p_no_ca, ['tests/test_c.py'], ['docs/spec.md'], 2, 10, 0, modified_python_sources={'tests/test_c.py': 'def test_fake():\n    assert True\n'}), 'hollow/self-mocking test'),
        _gate_fail_issue('G6w outer-glue numeric .get fallback rejected on bell ring', verify_pomodoro_bell_receipt(p_no_ca, ['src/c.py'], ['docs/spec.md'], 2, 10, 0, modified_python_sources={'src/c.py': 'def calc(d):\n    return float(d.get("k", 0.0))\n'}), 'outer-glue/fallback breach'),
        _gate_fail_issue('G6w missing cross-family review receipt rejected when required', verify_pomodoro_bell_receipt(test_pomo, ['src/c.py'], ['docs/spec.md'], 2, 10, 0, modified_python_sources={'src/c.py': clean_solver}), 'Cross-family blind audit required'),
        _gate_fail_issue('G6w homogeneous same-family review receipt rejected on bell ring', verify_pomodoro_bell_receipt(test_pomo, ['src/c.py'], ['docs/spec.md'], 2, 10, 0, modified_python_sources={'src/c.py': clean_solver}, blind_review_receipts=[{'reviewer_model_family': '4 Carbon', 'reviewer_channel': 'web', 'blind_mode_enforced': True, 'denamed_ast_sha256': solver_card['denamed_sha256'], 'bypass_attempts_tested': [{'bypass_id': 'b1', 'feasible': False}]}]), 'Cross-family blind audit failed'),
        _gate_fail_issue('run_pomodoro_bell_cli detects out-of-scope file via full-tree snapshot diff', res_sneak, 'Out-of-scope'),
        _gate_fail_issue('run_pomodoro_bell_cli detects unclamped >150 LOC overrun', res_loc, 'LOC overrun'),
        _gate_fail_issue('unlock_next_pomodoro_cli detects tampered frozen read-only file', res_unlock_tamper, 'Frozen read-only file tampered'),
        _gate_fail_issue('run_pomodoro_bell_cli detects tampered frozen read-only file', res_bell_tamper, 'Frozen read-only file tampered'),
    ]
    bad = [msg for msg in issues if msg]
    if bad:
        raise AssertionError('Negative controls (rc314 rc2 bell cli hardening) not rejected:\n' + '\n'.join(bad))
    return len(issues)


def _verify_negative_rc316_precode_physics_stubs() -> int:
    """G1h / G6x / lock_physics_stubs_cli / fast_check_operator_cli: 12 adversarial stub-setting & operator loopholes."""
    import copy
    from awf_guard_selftests.precode_physics_stubs_pack_v316 import (
        _CLEAN_DIPOLE_SOLVER_PY,
        build_canonical_marcus_stub_spec,
        build_canonical_polar_dimer_stub_spec,
        eval_polar_dimer_energy,
        eval_polar_dimer_forces,
    )

    good_dimer = build_canonical_polar_dimer_stub_spec()
    good_g1h = verify_precode_physics_stubs_and_surrogate_kills(good_dimer)
    good_sha = good_g1h['stub_spec_sha256']

    same_fam = copy.deepcopy(good_dimer)
    same_fam['stub_author_model'] = '4 Carbon'

    magic_oracle = copy.deepcopy(good_dimer)
    magic_oracle['limit_anchors'][1]['expected_expr'] = '-0.22499446'

    strawman_shift = copy.deepcopy(good_dimer)
    strawman_shift['foil_pairs'][0]['foil_kwargs']['coords'] = [
        [-0.5, 0.0, 0.0], [0.5, 0.0, 0.0], [-0.5, 0.0, 7.5], [0.5, 0.0, 7.5]
    ]

    isotropic_weak = copy.deepcopy(good_dimer)
    isotropic_weak['foil_pairs'][0]['relation'] = 'lt'
    isotropic_weak['foil_pairs'][0]['locked_confounders'] = ['centroid_distance']
    isotropic_weak['foil_pairs'][0]['positive_kwargs']['coords'] = [
        [-1.8, 0.0, 0.0], [1.8, 0.0, 0.0], [-1.8, 0.0, 4.0], [1.8, 0.0, 4.0]
    ]
    isotropic_weak['foil_pairs'][0]['foil_kwargs']['coords'] = [
        [-0.2, 0.0, 0.0], [0.2, 0.0, 0.0], [0.0, -0.2, 4.0], [0.0, 0.2, 4.0]
    ]

    marcus_one_branch = build_canonical_marcus_stub_spec()
    marcus_one_branch['foil_pairs'] = [marcus_one_branch['foil_pairs'][0]]

    tmp_cli = Path(tempfile.mkdtemp(prefix='ag_neg_rc316_'))
    bad_stub_json = tmp_cli / 'bad_stubs.json'
    bad_stub_json.write_text(json.dumps(magic_oracle), encoding='utf-8')
    res_bad_lock_cli = lock_physics_stubs_cli(bad_stub_json)

    good_stub_json = tmp_cli / 'good_stubs.json'
    good_stub_json.write_text(json.dumps(good_dimer), encoding='utf-8')
    lock_physics_stubs_cli(good_stub_json)
    bad_op_py = tmp_cli / 'bad_op.py'
    bad_op_py.write_text(
        'def eval_polar_dimer_energy(coords, frag_a_indices=(0, 1), frag_b_indices=(2, 3)):\n'
        '    return 0.0\n',
        encoding='utf-8',
    )
    res_bad_fast_cli = fast_check_operator_cli(bad_op_py, 'eval_polar_dimer_energy', good_stub_json)

    pbc_stubs = copy.deepcopy(good_dimer)
    for anc in pbc_stubs['limit_anchors']:
        anc['input_kwargs']['box_cell'] = [10.0, 10.0, 5000.0]
    for fp in pbc_stubs['foil_pairs']:
        fp['positive_kwargs']['box_cell'] = [10.0, 10.0, 5000.0]
        fp['foil_kwargs']['box_cell'] = [10.0, 10.0, 5000.0]
    pbc_sha = verify_precode_physics_stubs_and_surrogate_kills(pbc_stubs)['stub_spec_sha256']

    def _no_min_image_pbc(coords, frag_a_indices=(0, 1), frag_b_indices=(2, 3), box_cell=(10.0, 10.0, 5000.0)):
        return eval_polar_dimer_energy(coords, frag_a_indices, frag_b_indices)

    def _wrong_sign_forces(coords, frag_a_indices=(0, 1), frag_b_indices=(2, 3)):
        return -eval_polar_dimer_forces(coords, frag_a_indices, frag_b_indices)

    cb_dir = Path(tempfile.mkdtemp(prefix='ag_neg_rc316_cb_')) / 'ledger'
    verify_fast_operator_and_circuit_breaker(
        eval_polar_dimer_energy,
        good_dimer,
        good_sha,
        operator_source_code=_CLEAN_DIPOLE_SOLVER_PY,
        force_fn=_wrong_sign_forces,
        attempt_ledger_dir=cb_dir,
    )
    strike2 = verify_fast_operator_and_circuit_breaker(
        eval_polar_dimer_energy,
        good_dimer,
        good_sha,
        operator_source_code=_CLEAN_DIPOLE_SOLVER_PY,
        force_fn=_wrong_sign_forces,
        attempt_ledger_dir=cb_dir,
    )
    strike3_blocked = verify_fast_operator_and_circuit_breaker(
        eval_polar_dimer_energy,
        good_dimer,
        good_sha,
        operator_source_code=_CLEAN_DIPOLE_SOLVER_PY,
        force_fn=eval_polar_dimer_forces,
        attempt_ledger_dir=cb_dir,
    )

    issues = [
        _gate_fail_issue('G1h same-family stub collusion rejected', verify_precode_physics_stubs_and_surrogate_kills(same_fam), 'Same-family'),
        _gate_fail_issue('G1h leaked target benchmark in coder prompt rejected', verify_precode_physics_stubs_and_surrogate_kills(good_dimer, coder_prompt_text='Tune cutoff to match experimental -0.45 eV'), 'Target-blindness'),
        _gate_fail_issue('G1h pasted unattributed magic float in expected_expr rejected', verify_precode_physics_stubs_and_surrogate_kills(magic_oracle), 'Unattributed magic float'),
        _gate_fail_issue('G1h strawman 3D foil drifting centroid_distance rejected', verify_precode_physics_stubs_and_surrogate_kills(strawman_shift), 'Strawman foil'),
        _gate_fail_issue('G1h watered-down 3D foil failing to kill pure_distance_blind_gaussian rejected', verify_precode_physics_stubs_and_surrogate_kills(isotropic_weak), 'Watered-down anchors'),
        _gate_fail_issue('G1h single-branch Marcus foil failing to kill monotonic_linear_blind rejected', verify_precode_physics_stubs_and_surrogate_kills(marcus_one_branch), 'Watered-down anchors'),
        _gate_fail_issue('lock_physics_stubs_cli rejects magic-float anchor spec', res_bad_lock_cli, 'Unattributed magic float'),
        _gate_fail_issue('G6x detects missing PBC minimum-image boundary wrap', verify_fast_operator_and_circuit_breaker(_no_min_image_pbc, pbc_stubs, pbc_sha, operator_source_code=_CLEAN_DIPOLE_SOLVER_PY), 'PBC minimum-image'),
        _gate_fail_issue('G6x detects analytic force sign error via 4th-order FD', strike2, '4th-order central finite difference'),
        _gate_fail_issue('G6x detects silent .get fallback, plot physics recomputation & sample drop', verify_fast_operator_and_circuit_breaker(eval_polar_dimer_energy, good_dimer, good_sha, operator_source_code='def f(d):\n    return float(d.get("k", 25.0))\n', readonly_consumer_sources={'plot.py': 'import math\ndef p(x):\n    return math.exp(x)\n'}, batch_run_summary={'n_input': 10, 'n_succeeded': 8, 'n_explicit_failed': 0}), 'sample conservation'),
        _gate_fail_issue('G6x 2-strike physical circuit-breaker stays open on 3rd attempt until human signoff', strike3_blocked, '2-Strike Physical Circuit-Breaker OPEN'),
        _gate_fail_issue('fast_check_operator_cli rejects constant-zero operator', res_bad_fast_cli, 'limit anchor'),
    ]
    bad = [msg for msg in issues if msg]
    if bad:
        raise AssertionError('Negative controls (rc316 pre-code physics stubs & fast operator breaker) not rejected:\n' + '\n'.join(bad))
    return len(issues)


def run_negative_controls() -> Dict[str, int]:
    """Run every negative-control group; raises AssertionError on the first group with an accepted wrong case."""
    groups = (
        _verify_negative_pairwise_loocv_scale,
        _verify_negative_remediation_bipolar_mesh,
        _verify_negative_topology_clearance_director,
        _verify_negative_dispersion_pencil_coupled,
        _verify_negative_declarative_slots,
        _verify_negative_meta_and_static_gates,
        _verify_negative_rc8_scientific_and_contracts,
        _verify_negative_rc8_nonprefix_gates,
        _verify_negative_rc38_physics_redteam_and_glue,
        _verify_negative_rc39_formal_and_certified_gates,
        _verify_negative_rc310_gedanken_and_boundary,
        _verify_negative_rc311_institutional_pack,
        _verify_negative_rc312_chem_semantic_pack,
        _verify_negative_rc313_ratchet_and_hazard_pack,
        _verify_negative_rc314_pomodoro_airlock_pack,
        _verify_negative_rc314_rc2_bell_cli_hardening,
        _verify_negative_rc316_precode_physics_stubs,
    )
    counts = {grp.__name__: grp() for grp in groups}
    if sum(counts.values()) < len(groups):
        raise AssertionError(f'Negative-control registry is empty or truncated: {counts}')
    return counts
