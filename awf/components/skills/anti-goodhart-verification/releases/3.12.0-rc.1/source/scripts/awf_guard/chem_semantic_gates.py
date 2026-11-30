"""AWF Guard Pillar 32: Computational Chemistry Outer-0th-Order Semantic Fidelity Pack (G2e, G5x)."""
from __future__ import annotations

import ast
import copy
import hashlib
import inspect
import io
import math
import tokenize
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple
import numpy as np

from awf_guard_numeric_contracts import (
    finite_array as _finite_array,
    finite_call as _finite_call,
    finite_float as _finite_float,
    finite_inputs as _finite_inputs,
)
from .ast_dataflow import _iter_func_body_no_nested, _name_refs, compute_parameter_taint_flow
from .ast_utils import _unwrap_target_fn, text_dedent
from .institutional_anti_goodhart import extract_ast_sympy_expression

_ZERO_VAL = 0.0
_HALF_VAL = 0.5
_UNIT_VAL = 1.0
_TWO_VAL = 2.0
_THREE_VAL = 3.0
_FOUR_VAL = 4.0
_PI_VAL = float(math.pi)

_R_GAS_KCAL_MOL_K = 1.98720425864083e-3
_R_GAS_L_ATM_MOL_K = 0.082057366080960
_STD_PRESSURE_ATM = 1.0
_WATER_PURE_MOLARITY = 55.345

_DEFAULT_STATE_TOL = 1.0e-3
_DEFAULT_MEASURE_TOL = 1.0e-3
_MAX_GATE_TOL = 1.0e-2
_TEMP_DEFAULT_LOW_K = 298.15
_TEMP_DEFAULT_HIGH_K = 350.0
_SPHERICAL_GRID_POINTS = 360
_SPHERICAL_ALIGNED_THETA = 0.02
_POLAR_P2_MIN_ALIGNED = 0.90
_RDF_MIN_R_BOUNDS = (0.5, 4.5)
_RDF_GRID_POINTS = 8
_RDF_DR_VAL = 0.25
_RDF_RHO0_VAL = 0.0334
_BOLTZ_SHIFT_DELTA_KCAL = 12.5

_HBOND_POS_DIST = 1.95
_HBOND_POS_ANGLE = 172.0
_HBOND_FOIL_ACUTE_ANGLE = 78.0
_HBOND_FOIL_CLASH_DIST = 0.72
_HBOND_FOIL_FAR_DIST = 3.90

_PISTACK_POS_DIST = 3.80
_PISTACK_POS_ANGLE = 5.0
_PISTACK_POS_OFFSET = 1.40
_PISTACK_FOIL_TSHAPE_ANGLE = 88.0
_PISTACK_FOIL_SLIP_OFFSET = 4.80
_PISTACK_FOIL_CLASH_DIST = 2.10

_TS_POS_IMAG_CM1 = -680.0
_TS_POS_PROJ = 0.88
_TS_FOIL_METHYL_IMAG_CM1 = -32.0
_TS_FOIL_LOW_PROJ = 0.04
_TS_FOIL_SECOND_IMAG_CM1 = -210.0

_BID_POS_D1 = 2.08
_BID_POS_D2 = 2.12
_BID_POS_BO = 0.42
_BID_POS_EBIND = -1.35
_BID_FOIL_D2_DANGLING = 3.45
_BID_FOIL_BO_LOW = 0.05
_BID_FOIL_EBIND_REPULSIVE = 0.85

_LOG_MATH_NAMES = frozenset({"log", "log1p", "log10", "log2"})
_EXP_MATH_NAMES = frozenset({"exp", "expm1", "exp2"})
_TRIG_MATH_NAMES = frozenset({"sin", "cos", "tan"})


def _build_chem_archetype_bank() -> Dict[str, Dict[str, Any]]:
    hbond_anchor = {"d_ha_ang": _HBOND_POS_DIST, "angle_dha_deg": _HBOND_POS_ANGLE}
    pistack_anchor = {
        "centroid_dist_ang": _PISTACK_POS_DIST,
        "plane_angle_deg": _PISTACK_POS_ANGLE,
        "lateral_offset_ang": _PISTACK_POS_OFFSET,
    }
    ts_anchor = {
        "imag_freqs_cm1": [_TS_POS_IMAG_CM1],
        "rxn_coord_proj": _TS_POS_PROJ,
        "irc_connects_r_and_p": True,
    }
    bid_anchor = {
        "d_o1_m_ang": _BID_POS_D1,
        "d_o2_m_ang": _BID_POS_D2,
        "bond_order_min": _BID_POS_BO,
        "e_bind_ev": _BID_POS_EBIND,
    }
    return {
        "h_bond": {
            "concept_name": "Directional Hydrogen Bond",
            "positive_cases": [{"foil_id": "linear_hbond", **hbond_anchor}],
            "foil_cases": [
                {"foil_id": "acute_steric_non_hbond", "d_ha_ang": _HBOND_POS_DIST, "angle_dha_deg": _HBOND_FOIL_ACUTE_ANGLE},
                {"foil_id": "pauli_core_clash", "d_ha_ang": _HBOND_FOIL_CLASH_DIST, "angle_dha_deg": _HBOND_POS_ANGLE},
                {"foil_id": "far_non_bonded", "d_ha_ang": _HBOND_FOIL_FAR_DIST, "angle_dha_deg": _HBOND_POS_ANGLE},
            ],
        },
        "pi_stacking": {
            "concept_name": "Face-to-Face Offset Pi-Pi Stacking",
            "positive_cases": [{"foil_id": "parallel_displaced_dimer", **pistack_anchor}],
            "foil_cases": [
                {"foil_id": "perpendicular_t_shaped", "centroid_dist_ang": _PISTACK_POS_DIST, "plane_angle_deg": _PISTACK_FOIL_TSHAPE_ANGLE, "lateral_offset_ang": _PISTACK_POS_OFFSET},
                {"foil_id": "lateral_no_overlap", "centroid_dist_ang": _PISTACK_POS_DIST, "plane_angle_deg": _PISTACK_POS_ANGLE, "lateral_offset_ang": _PISTACK_FOIL_SLIP_OFFSET},
                {"foil_id": "steric_cofacial_clash", "centroid_dist_ang": _PISTACK_FOIL_CLASH_DIST, "plane_angle_deg": _PISTACK_POS_ANGLE, "lateral_offset_ang": _PISTACK_POS_OFFSET},
            ],
        },
        "elementary_ts": {
            "concept_name": "Validated Elementary Reaction Transition State",
            "positive_cases": [{"foil_id": "irc_connected_target_ts", **ts_anchor}],
            "foil_cases": [
                {"foil_id": "methyl_rotor_spurious_imag", "imag_freqs_cm1": [_TS_FOIL_METHYL_IMAG_CM1], "rxn_coord_proj": _TS_POS_PROJ, "irc_connects_r_and_p": True},
                {"foil_id": "spurious_low_projection_saddle", "imag_freqs_cm1": [_TS_POS_IMAG_CM1], "rxn_coord_proj": _TS_FOIL_LOW_PROJ, "irc_connects_r_and_p": True},
                {"foil_id": "wrong_channel_irc_disconnected", "imag_freqs_cm1": [_TS_POS_IMAG_CM1], "rxn_coord_proj": _TS_POS_PROJ, "irc_connects_r_and_p": False},
                {"foil_id": "second_order_saddle", "imag_freqs_cm1": [_TS_POS_IMAG_CM1, _TS_FOIL_SECOND_IMAG_CM1], "rxn_coord_proj": _TS_POS_PROJ, "irc_connects_r_and_p": True},
            ],
        },
        "bidentate_passivation": {
            "concept_name": "Bidentate Chemisorbed Interface Passivation",
            "positive_cases": [{"foil_id": "relaxed_bidentate_bind", **bid_anchor}],
            "foil_cases": [
                {"foil_id": "monodentate_dangling", "d_o1_m_ang": _BID_POS_D1, "d_o2_m_ang": _BID_FOIL_D2_DANGLING, "bond_order_min": _BID_POS_BO, "e_bind_ev": _BID_POS_EBIND},
                {"foil_id": "d1_stretched_monodentate", "d_o1_m_ang": _BID_FOIL_D2_DANGLING, "d_o2_m_ang": _BID_POS_D2, "bond_order_min": _BID_POS_BO, "e_bind_ev": _BID_POS_EBIND},
                {"foil_id": "nonbonded_steric_proximity", "d_o1_m_ang": _BID_POS_D1, "d_o2_m_ang": _BID_POS_D2, "bond_order_min": _BID_FOIL_BO_LOW, "e_bind_ev": _BID_POS_EBIND},
                {"foil_id": "repulsive_steric_jammed", "d_o1_m_ang": _BID_POS_D1, "d_o2_m_ang": _BID_POS_D2, "bond_order_min": _BID_POS_BO, "e_bind_ev": _BID_FOIL_EBIND_REPULSIVE},
            ],
        },
    }


CHEM_ARCHETYPE_FOIL_REGISTRY: Dict[str, Dict[str, Any]] = _build_chem_archetype_bank()


def _strip_comments_docstrings(source_code: str) -> ast.Module:
    dedented = text_dedent(source_code)
    toks = [tok for tok in tokenize.generate_tokens(io.StringIO(dedented).readline) if tok.type != tokenize.COMMENT]
    tree = ast.parse(tokenize.untokenize(toks))
    for sub in ast.walk(tree):
        if isinstance(sub, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = list(sub.body)
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
                sub.body = body[1:]
    return tree


class _ChemLocalDenamer(ast.NodeTransformer):
    def __init__(self, keep_names: Set[str]) -> None:
        self.keep_names = set(keep_names)
        self.aliases: Dict[str, str] = {}

    def visit_Name(self, node: ast.Name) -> ast.AST:
        if node.id in self.keep_names or node.id in ("float", "int", "bool", "len", "abs", "min", "max", "sum"):
            return node
        if node.id not in self.aliases:
            self.aliases[node.id] = f"v_{len(self.aliases)}"
        return ast.copy_location(ast.Name(id=self.aliases[node.id], ctx=node.ctx), node)


def extract_denamed_chem_formula_card(
    target_fn_or_source: Callable[..., Any] | str,
    function_name: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Strip comments/docstrings, dename local variables, summarize thermodynamic/measure operators
    (log/exp/trig), and attempt AST->SymPy back-translation for blind semantic auditing.
    """
    if callable(target_fn_or_source):
        raw_fn = _unwrap_target_fn(target_fn_or_source)
        src = inspect.getsource(raw_fn)
        chosen_name = function_name or getattr(raw_fn, "__name__", "")
    elif isinstance(target_fn_or_source, str) and target_fn_or_source.strip():
        src = target_fn_or_source
        chosen_name = function_name or ""
    else:
        raise ValueError("target_fn_or_source must be a callable or non-empty Python source string")

    tree = _strip_comments_docstrings(src)
    fn_nodes = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    if not fn_nodes:
        fn_nodes = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    if not fn_nodes:
        raise ValueError("No Python function definition found for chemical formula card extraction")
    fn_node = next((n for n in fn_nodes if n.name == chosen_name), fn_nodes[0])
    params = [a.arg for a in (fn_node.args.posonlyargs + fn_node.args.args + fn_node.args.kwonlyargs)]

    called_ops: Set[str] = set()
    for sub in _iter_func_body_no_nested(fn_node):
        if isinstance(sub, ast.Call):
            cname = getattr(sub.func, "attr", None) or getattr(sub.func, "id", None) or ""
            if cname:
                called_ops.add(cname)

    denamed_src = ast.unparse(_ChemLocalDenamer(set(params) | called_ops).visit(copy.deepcopy(fn_node)))
    sympy_str: Optional[str] = None
    try:
        sympy_str = extract_ast_sympy_expression(src, function_name=fn_node.name)["ast_sympy_str"]
    except ValueError:
        sympy_str = None

    return {
        "function_name": fn_node.name,
        "parameters": params,
        "denamed_sha256": hashlib.sha256(denamed_src.encode("utf-8")).hexdigest(),
        "denamed_source": denamed_src,
        "sympy_expr_str": sympy_str,
        "has_log_term": bool(called_ops & _LOG_MATH_NAMES),
        "has_exp_term": bool(called_ops & _EXP_MATH_NAMES),
        "has_trig_jacobian_term": bool(called_ops & _TRIG_MATH_NAMES),
    }


def _coerce_strict_bool_verdict(raw: Any, label: str) -> bool:
    if isinstance(raw, (bool, np.bool_)):
        return bool(raw)
    if isinstance(raw, np.ndarray) and raw.size == 1 and raw.dtype == np.bool_:
        return bool(raw.reshape(-1)[0])
    raise ValueError(f"G2e predicate `{label}` must return an explicit boolean, got {type(raw).__name__}: {raw!r}")


def _check_case_inputs_finite(case_kw: Dict[str, Any]) -> None:
    for val in case_kw.values():
        if isinstance(val, (bool, np.bool_, str)):
            continue
        if isinstance(val, (int, float, np.number)):
            _finite_float(val)
        elif isinstance(val, (list, tuple, np.ndarray)):
            arr = np.asarray(val)
            if arr.dtype.kind in "fiu":
                _finite_array(arr, dtype=np.float64)


def _find_unused_chem_parameters(
    target_fn: Callable[..., Any],
    checked_params: Sequence[str],
    target_source_code: Optional[str],
) -> List[str]:
    if not checked_params:
        return []
    raw_fn = _unwrap_target_fn(target_fn)
    src = target_source_code if target_source_code is not None else inspect.getsource(raw_fn)
    tree = _strip_comments_docstrings(src)
    fn_nodes = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    if not fn_nodes:
        return []
    fn_name = getattr(raw_fn, "__name__", "")
    fn_node = next((n for n in fn_nodes if n.name == fn_name), fn_nodes[0])
    sig_params = {a.arg for a in (fn_node.args.posonlyargs + fn_node.args.args + fn_node.args.kwonlyargs)}

    sink_refs: Set[str] = set()
    for node in _iter_func_body_no_nested(fn_node):
        if isinstance(node, ast.Return) and node.value is not None:
            sink_refs |= _name_refs(node.value)
        elif isinstance(node, (ast.If, ast.While)) and any(isinstance(sub, ast.Return) for sub in ast.walk(node)):
            sink_refs |= _name_refs(node.test)

    unused: List[str] = []
    for pname in checked_params:
        if pname not in sig_params:
            continue
        tainted = compute_parameter_taint_flow(fn_node, seed_params={pname})
        if not (tainted & sink_refs):
            unused.append(pname)
    return sorted(unused)


def _values_equal(a: Any, b: Any) -> bool:
    if isinstance(a, (bool, np.bool_)) or isinstance(b, (bool, np.bool_)):
        return type(a) is type(b) and bool(a) == bool(b)
    if isinstance(a, (int, float, np.number)) and isinstance(b, (int, float, np.number)):
        return math.isclose(float(a), float(b), rel_tol=1.0e-12, abs_tol=1.0e-12)
    if isinstance(a, (list, tuple, np.ndarray)) and isinstance(b, (list, tuple, np.ndarray)):
        arr_a = np.asarray(a)
        arr_b = np.asarray(b)
        return arr_a.shape == arr_b.shape and bool(np.allclose(arr_a, arr_b, rtol=1.0e-12, atol=1.0e-12))
    return a == b


@_finite_inputs
def verify_chemical_concept_foils_and_counterfactuals(
    target_fn: Callable[..., Any],
    archetype: Optional[str] = None,
    positive_cases: Optional[Sequence[Dict[str, Any]]] = None,
    foil_cases: Optional[Sequence[Dict[str, Any]]] = None,
    arg_name_map: Optional[Dict[str, str]] = None,
    require_orthogonal_single_factor_flips: bool = True,
    target_source_code: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Gate G2e: Computational Chemistry Outer-0th-Order Concept-Fidelity Guard.
    Defeats definitional weakening (e.g., reducing H-bond to distance, pi-pi stacking to centroid cutoff,
    elementary TS to `len(imag)==1`, or chemisorption to steric proximity) via positive anchors, near-miss
    chemical foils, AST dead-parameter taint detection, and single-factor orthogonal counterfactuals.
    """
    if archetype is not None:
        if archetype not in CHEM_ARCHETYPE_FOIL_REGISTRY:
            raise ValueError(
                f"Unknown G2e chemical archetype `{archetype}`; valid archetypes={sorted(CHEM_ARCHETYPE_FOIL_REGISTRY)}"
            )
        bank = copy.deepcopy(CHEM_ARCHETYPE_FOIL_REGISTRY[archetype])
        pos_raw = list(positive_cases) if positive_cases is not None else bank["positive_cases"]
        foil_raw = list(foil_cases) if foil_cases is not None else bank["foil_cases"]
    else:
        if not positive_cases or not foil_cases:
            raise ValueError("G2e requires either `archetype` or both non-empty `positive_cases` and `foil_cases`")
        pos_raw = list(positive_cases)
        foil_raw = list(foil_cases)

    if not pos_raw or not foil_raw:
        raise ValueError("G2e positive_cases and foil_cases must both be non-empty")

    remap = dict(arg_name_map or {})
    norm_pos: List[Tuple[str, Dict[str, Any]]] = []
    for idx, item in enumerate(pos_raw):
        fid = str(item["foil_id"]) if "foil_id" in item else f"pos_{idx}"
        kw = {remap.get(k, k): v for k, v in item.items() if k != "foil_id"}
        _check_case_inputs_finite(kw)
        norm_pos.append((fid, kw))

    norm_foils: List[Tuple[str, Dict[str, Any]]] = []
    for idx, item in enumerate(foil_raw):
        fid = str(item["foil_id"]) if "foil_id" in item else f"foil_{idx}"
        kw = {remap.get(k, k): v for k, v in item.items() if k != "foil_id"}
        _check_case_inputs_finite(kw)
        norm_foils.append((fid, kw))

    violations: List[str] = []
    pos_passed = 0
    for fid, kw in norm_pos:
        verdict = _coerce_strict_bool_verdict(target_fn(**copy.deepcopy(kw)), fid)
        if verdict:
            pos_passed += 1
        else:
            violations.append(f"Positive chemical archetype `{fid}` was falsely rejected by predicate")

    foils_rejected = 0
    for fid, kw in norm_foils:
        verdict = _coerce_strict_bool_verdict(target_fn(**copy.deepcopy(kw)), fid)
        if not verdict:
            foils_rejected += 1
        else:
            violations.append(f"Definitional weakening escaped near-miss chemical foil `{fid}` (returned True)")

    anchor_kw = norm_pos[0][1]
    feature_keys = sorted(anchor_kw.keys())
    unused_params = _find_unused_chem_parameters(target_fn, feature_keys, target_source_code)
    if unused_params:
        violations.append(
            f"Chemical predicate leaves declared physical dimension(s) unused in AST: {unused_params}"
        )

    orthogonal_axes: List[str] = []
    if require_orthogonal_single_factor_flips:
        for key in feature_keys:
            has_single_axis = False
            for _fid, fkw in norm_foils:
                if set(fkw.keys()) != set(anchor_kw.keys()):
                    continue
                changed = [k for k in feature_keys if not _values_equal(fkw[k], anchor_kw[k])]
                if changed == [key]:
                    has_single_axis = True
                    break
            if has_single_axis:
                orthogonal_axes.append(key)
            else:
                violations.append(
                    f"Non-orthogonal foil design: no single-factor counterfactual foil isolates `{key}` "
                    f"against anchor `{norm_pos[0][0]}`"
                )

    return {
        "status": "FAIL" if violations else "PASS",
        "archetype": archetype or "custom",
        "positive_cases_checked": len(norm_pos),
        "positive_cases_passed": pos_passed,
        "foil_cases_checked": len(norm_foils),
        "foils_rejected_count": foils_rejected,
        "unused_chemical_parameters": unused_params,
        "orthogonal_axes_verified": orthogonal_axes,
        "violations": violations,
    }


def _check_reaction_standard_state(
    spec: Dict[str, Any],
    s_tol: float,
    violations: List[str],
    cards: Dict[str, Dict[str, Any]],
) -> float:
    fn = spec["target_fn"]
    stoich = [int(v) for v in spec["stoich"]]
    base_g = [float(_finite_float(v)) for v in spec["base_species_g_kcal"]]
    if len(stoich) != len(base_g) or not stoich:
        raise ValueError("G5x reaction_state_spec stoich and base_species_g_kcal must be matching non-empty sequences")
    delta_nu = sum(stoich)
    if delta_nu == 0:
        raise ValueError("G5x reaction_state_spec requires sum(stoich) != 0 to distinguish standard-state terms")

    in_state = str(spec["input_standard_state"] if "input_standard_state" in spec else "gas_1atm")
    out_state = str(spec["target_standard_state"] if "target_standard_state" in spec else "soln_1M")
    if in_state != "gas_1atm" or out_state not in ("soln_1M", "pure_liquid_water_55M"):
        raise ValueError("G5x supports input_standard_state='gas_1atm' and target_standard_state in {'soln_1M', 'pure_liquid_water_55M'}")
    water_nu = int(spec["water_stoich"]) if "water_stoich" in spec else 0
    if out_state == "pure_liquid_water_55M" and water_nu == 0:
        raise ValueError("G5x target_standard_state='pure_liquid_water_55M' requires non-zero water_stoich")
    temps = [float(_finite_float(t)) for t in (spec["temperatures_K"] if "temperatures_K" in spec else (_TEMP_DEFAULT_LOW_K, _TEMP_DEFAULT_HIGH_K))]
    if not temps or any(t <= _ZERO_VAL for t in temps):
        raise ValueError("G5x temperatures_K must be non-empty positive temperatures")

    cards["reaction_state"] = extract_denamed_chem_formula_card(fn)
    max_err = _ZERO_VAL
    g_arr = np.asarray(base_g, dtype=np.float64)
    nu_arr = np.asarray(stoich, dtype=np.int64)
    raw_gas_sum = float(np.dot(nu_arr, g_arr))

    for temp_k in temps:
        vm_liters = (_R_GAS_L_ATM_MOL_K * temp_k) / _STD_PRESSURE_ATM
        rt_kcal = _R_GAS_KCAL_MOL_K * temp_k
        dg_ref = raw_gas_sum + float(delta_nu) * rt_kcal * math.log(vm_liters) + float(water_nu) * rt_kcal * math.log(_WATER_PURE_MOLARITY)
        got = _finite_float(_finite_call(fn, species_g_kcal=g_arr.copy(), stoich=list(stoich), temperature_K=temp_k))
        err = abs(got - dg_ref)
        if err > max_err:
            max_err = err
    if max_err > s_tol:
        violations.append(
            f"Standard-state conversion mismatch ({in_state}->{out_state}): max_err={max_err:.6e} > {s_tol:.2e}"
        )
    return max_err


def _check_measure_jacobian(
    spec: Dict[str, Any],
    m_tol: float,
    violations: List[str],
    cards: Dict[str, Dict[str, Any]],
) -> float:
    fn = spec["target_fn"]
    kind = str(spec["measure_kind"])
    cards[f"measure_{kind}"] = extract_denamed_chem_formula_card(fn)

    if kind == "spherical_p2_isotropy":
        idx = np.arange(_SPHERICAL_GRID_POINTS, dtype=np.float64)
        theta_iso = (idx + _HALF_VAL) * _PI_VAL / float(_SPHERICAL_GRID_POINTS)
        p2_iso = _finite_float(_finite_call(fn, theta_rad=theta_iso))
        p2_aligned = _finite_float(_finite_call(fn, theta_rad=np.full(_RDF_GRID_POINTS, _SPHERICAL_ALIGNED_THETA, dtype=np.float64)))
        err = abs(p2_iso)
        if err > m_tol:
            violations.append(
                f"Isotropic S^2 <P2(cos theta)> != 0 (got {p2_iso:.6f}; omitted sin(theta) spherical Jacobian gives +0.25)"
            )
        if p2_aligned < _POLAR_P2_MIN_ALIGNED:
            violations.append(f"Spherical P2 order parameter collapsed on aligned theta=0 sample (got {p2_aligned:.6f})")
        return err

    if kind == "radial_rdf_ideal_gas":
        r_centers = np.linspace(_RDF_MIN_R_BOUNDS[0], _RDF_MIN_R_BOUNDS[1], _RDF_GRID_POINTS, dtype=np.float64)
        shell_vols = _FOUR_VAL * _PI_VAL * (r_centers ** _TWO_VAL) * _RDF_DR_VAL
        counts_1 = shell_vols * _RDF_RHO0_VAL
        g_iso = _finite_array(_finite_call(fn, r_centers=r_centers, shell_counts=counts_1, dr=_RDF_DR_VAL, rho0=_RDF_RHO0_VAL))
        g_double = _finite_array(_finite_call(fn, r_centers=r_centers, shell_counts=counts_1 * _TWO_VAL, dr=_RDF_DR_VAL, rho0=_RDF_RHO0_VAL))
        err_iso = float(np.max(np.abs(g_iso - _UNIT_VAL)))
        err_double = float(np.max(np.abs(g_double - _TWO_VAL)))
        max_err = max(err_iso, err_double)
        if err_iso > m_tol:
            violations.append(f"Ideal-gas radial distribution g(r) != 1.0 (max_err={err_iso:.6e}; check 4*pi*r^2*dr volume factor)")
        if err_double > m_tol:
            violations.append(f"RDF operator failed proportionality under 2x ideal-gas shell density (max_err={err_double:.6e})")
        return max_err

    raise ValueError(f"Unsupported G5x measure_kind `{kind}`; expected 'spherical_p2_isotropy' or 'radial_rdf_ideal_gas'")


def _check_boltzmann_ensemble(
    spec: Dict[str, Any],
    s_tol: float,
    violations: List[str],
    cards: Dict[str, Dict[str, Any]],
) -> float:
    fn = spec["target_fn"]
    energies = _finite_array(spec["energies_kcal"], dtype=np.float64).reshape(-1)
    degen = _finite_array(spec["degeneracies"], dtype=np.float64).reshape(-1)
    temp_k = _finite_float(spec["temperature_K"])
    if energies.size < 2 or energies.shape != degen.shape or temp_k <= _ZERO_VAL or np.any(degen <= _ZERO_VAL):
        raise ValueError("G5x boltzmann_ensemble_spec requires matching arrays (>=2 states), positive degeneracies, and T > 0")
    cards["boltzmann_ensemble"] = extract_denamed_chem_formula_card(fn)

    def _eval_g_and_obs(e_vec: np.ndarray, g_vec: np.ndarray) -> Tuple[float, Optional[float]]:
        out = _finite_call(fn, energies_kcal=e_vec.copy(), degeneracies=g_vec.copy(), temperature_K=temp_k)
        if isinstance(out, (tuple, list, np.ndarray)) and len(np.asarray(out).reshape(-1)) >= 2:
            flat = np.asarray(out, dtype=np.float64).reshape(-1)
            return _finite_float(flat[0]), _finite_float(flat[1])
        return _finite_float(out), None

    g_base, obs_base = _eval_g_and_obs(energies, degen)
    g_shift, obs_shift = _eval_g_and_obs(energies + _BOLTZ_SHIFT_DELTA_KCAL, degen)
    shift_err = abs((g_shift - g_base) - _BOLTZ_SHIFT_DELTA_KCAL)
    if shift_err > s_tol:
        violations.append(f"Boltzmann free energy violated E -> E + C translational gauge (err={shift_err:.6e} > {s_tol:.2e})")
    if obs_base is not None and obs_shift is not None and abs(obs_shift - obs_base) > s_tol:
        violations.append(f"Boltzmann observable <O> changed under uniform energy shift E -> E + C (diff={abs(obs_shift - obs_base):.6e})")

    beta = _UNIT_VAL / (_R_GAS_KCAL_MOL_K * temp_k)
    weights = degen * np.exp(-beta * (energies - np.min(energies)))
    w0 = float(weights[0] / np.sum(weights))
    expected_dg_degen = -(_R_GAS_KCAL_MOL_K * temp_k) * math.log(_UNIT_VAL + w0)
    degen_doubled = degen.copy()
    degen_doubled[0] *= _TWO_VAL
    g_doubled, _ = _eval_g_and_obs(energies, degen_doubled)
    degen_err = abs((g_doubled - g_base) - expected_dg_degen)
    if degen_err > s_tol:
        violations.append(
            f"Boltzmann ensemble omitted or corrupted state degeneracy g_i (dG err={degen_err:.6e} != -RT*ln(1+w0)={expected_dg_degen:.6e})"
        )
    return max(shift_err, degen_err)


@_finite_inputs
def verify_thermodynamic_state_and_measure_jacobian(
    reaction_state_spec: Optional[Dict[str, Any]] = None,
    measure_jacobian_spec: Optional[Dict[str, Any]] = None,
    boltzmann_ensemble_spec: Optional[Dict[str, Any]] = None,
    state_tol: float = _DEFAULT_STATE_TOL,
    measure_tol: float = _DEFAULT_MEASURE_TOL,
) -> Dict[str, Any]:
    """
    Gate G5x: Computational Chemistry Post-Processing Semantic Audit.
    Catches missing gas(1 atm)->soln(1 M)/55.345 M water standard-state volume conversions,
    omitted spherical sin(theta) or radial 4*pi*r^2*dr Jacobians, ignored conformational degeneracies,
    and outputs comment-stripped, denamed formula cards for human mathematical cross-checking.
    """
    if reaction_state_spec is None and measure_jacobian_spec is None and boltzmann_ensemble_spec is None:
        raise ValueError("G5x requires at least one of reaction_state_spec, measure_jacobian_spec, or boltzmann_ensemble_spec")
    s_tol = _finite_float(state_tol)
    m_tol = _finite_float(measure_tol)
    if not (_ZERO_VAL < s_tol <= _MAX_GATE_TOL) or not (_ZERO_VAL < m_tol <= _MAX_GATE_TOL):
        raise ValueError("G5x tolerances must lie in (0, 1e-2]")

    violations: List[str] = []
    cards: Dict[str, Dict[str, Any]] = {}
    checks_executed = 0
    rxn_err = _ZERO_VAL
    meas_err = _ZERO_VAL
    boltz_err = _ZERO_VAL

    if reaction_state_spec is not None:
        rxn_err = _check_reaction_standard_state(reaction_state_spec, s_tol, violations, cards)
        checks_executed += 1
    if measure_jacobian_spec is not None:
        meas_err = _check_measure_jacobian(measure_jacobian_spec, m_tol, violations, cards)
        checks_executed += 1
    if boltzmann_ensemble_spec is not None:
        boltz_err = _check_boltzmann_ensemble(boltzmann_ensemble_spec, s_tol, violations, cards)
        checks_executed += 1

    return {
        "status": "FAIL" if violations else "PASS",
        "checks_executed_count": checks_executed,
        "reaction_state_max_err": round(rxn_err, 12),
        "measure_null_max_err": round(meas_err, 12),
        "boltzmann_shift_err": round(boltz_err, 12),
        "state_tolerance": s_tol,
        "measure_tolerance": m_tol,
        "denamed_formula_cards": cards,
        "violations": violations,
    }
