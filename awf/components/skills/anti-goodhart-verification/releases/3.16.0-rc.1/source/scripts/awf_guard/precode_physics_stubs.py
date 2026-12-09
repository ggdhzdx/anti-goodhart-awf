"""AWF Guard Pillar 35: Pre-Code Anti-Collusion Physics Anchors, Dumb-Surrogate Meta-Kill & <0.2s Fast Operator Circuit-Breaker (G1h, G6x)."""
from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import importlib.util
import inspect
import json
import math
import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Set, Tuple
import numpy as np

from awf_guard_numeric_contracts import (
    finite_array as _finite_array,
    finite_call as _finite_call,
    finite_float as _finite_float,
    finite_inputs as _finite_inputs,
)
from .ast_utils import _unwrap_target_fn, text_dedent
from .ratchet_and_hazard import normalize_model_family
from .source_quality import scan_source_for_todo_placeholders_and_magic_numbers

_ZERO = 0.0
_HALF = 0.5
_ONE = 1.0
_TWO = 2.0
_EIGHT = 8.0
_TWELVE = 12.0

_R_KCAL_MOL_K = 1.98720425864083e-3
_KB_EV_K = 8.617333262145e-5
_HARTREE_TO_KCAL_MOL = 627.5094740631
_HARTREE_TO_EV = 27.211386245988
_EV_TO_KCAL_MOL = 23.06054783061903
_BOHR_TO_ANGSTROM = 0.529177210903
_DEBYE_OVER_EPS0_EV_A2 = 3.770052148
_COULOMB_KE_EV_A = 14.39964547842567
_STD_GAS_TO_1M_VOL_RATIO = 24.465403697
_WATER_MOLARITY_M = 55.345
_ROOM_TEMP_K = 298.15

_MAX_LIMIT_TOL = 1.0e-4
_DEFAULT_LIMIT_TOL = 1.0e-7
_MAX_CONFOUNDER_TOL = 1.0e-5
_DEFAULT_CONFOUNDER_TOL = 1.0e-7
_DEFAULT_FOIL_MARGIN = 1.0e-3
_NONDEGEN_SPAN_FLOOR = 1.0e-9
_AUTO_GEOM_TOL = 1.0e-6
_AUTO_FD_STEP_H = 1.0e-4
_AUTO_FD_REL_TOL = 1.0e-5
_AUTO_FD_ABS_TOL = 1.0e-6
_PBC_BOUNDARY_NUDGE = 1.0e-2
_GAUSS_SCALE_SHORT = 1.5
_GAUSS_SCALE_MID = 3.0
_GAUSS_SCALE_LONG = 5.0
_PAIR_DIST_FLOOR = 1.0e-12
_MAX_STRIKES_HARD_CAP = 2
_RNG_SEED_DEFAULT = 20261209
_TEMPLATE_FAR_Z = 50.0
_TEMPLATE_DIMER_Z = 3.5
_TEMPLATE_FOIL_MARGIN = 0.05

FUNDAMENTAL_PHYSICS_CONSTANTS: Dict[str, float] = {
    "PI": float(math.pi),
    "E_CONST": float(math.e),
    "R_KCAL_MOL_K": _R_KCAL_MOL_K,
    "KB_EV_K": _KB_EV_K,
    "HARTREE_TO_KCAL_MOL": _HARTREE_TO_KCAL_MOL,
    "HARTREE_TO_EV": _HARTREE_TO_EV,
    "EV_TO_KCAL_MOL": _EV_TO_KCAL_MOL,
    "BOHR_TO_ANGSTROM": _BOHR_TO_ANGSTROM,
    "DEBYE_OVER_EPS0_EV_A2": _DEBYE_OVER_EPS0_EV_A2,
    "COULOMB_KE_EV_A": _COULOMB_KE_EV_A,
    "STD_GAS_TO_1M_VOL_RATIO": _STD_GAS_TO_1M_VOL_RATIO,
    "WATER_MOLARITY_M": _WATER_MOLARITY_M,
}

_ALLOWED_CLOSED_FORM_FLOATS: Set[float] = {
    -2.0, -1.0, -0.5, 0.0, 0.25, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 10.0, 12.0, 100.0, _ROOM_TEMP_K,
}

_SAFE_ELEMENTARY_FUNCS: Dict[str, Callable[[float], float]] = {
    "exp": math.exp,
    "log": math.log,
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "abs": abs,
}

_TARGET_LEAK_RE = re.compile(
    r"(?:target_benchmark\s*=|match\s+experimental\s+[-+]?\d|期望吻合实验|迎合实验值|expected_ranking\s*:|secret_target\s*=)",
    re.IGNORECASE,
)
_SIBLING_LOOP_DIR_RE = re.compile(r"(?:_r[2-9]\d*|_final|_retry\d*)$", re.IGNORECASE)
_PLOT_PHYSICS_CALLS: Set[str] = {"exp", "expm1", "log", "eigh", "eigvalsh", "svd", "solve", "inv", "erf"}


def _canonical_json_sha256(payload: Mapping[str, Any]) -> str:
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _eval_elementary_ast(node: ast.AST, env: Mapping[str, float], violations: List[str]) -> float:
    if isinstance(node, ast.Expression):
        return _eval_elementary_ast(node.body, env, violations)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        fval = _finite_float(node.value)
        if isinstance(node.value, float) and fval not in _ALLOWED_CLOSED_FORM_FLOATS:
            violations.append(
                f"Unattributed magic float literal `{node.value}` forbidden in closed-form expected_expr; "
                "use FUNDAMENTAL_PHYSICS_CONSTANTS or named anchor input_vars"
            )
        return fval
    if isinstance(node, ast.Name):
        if node.id not in env:
            raise ValueError(f"Unknown symbol `{node.id}` in closed-form expected_expr")
        return _finite_float(env[node.id])
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        sub_val = _eval_elementary_ast(node.operand, env, violations)
        return sub_val if isinstance(node.op, ast.UAdd) else -sub_val
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)):
        left = _eval_elementary_ast(node.left, env, violations)
        right = _eval_elementary_ast(node.right, env, violations)
        if isinstance(node.op, ast.Add):
            return _finite_float(left + right)
        if isinstance(node.op, ast.Sub):
            return _finite_float(left - right)
        if isinstance(node.op, ast.Mult):
            return _finite_float(left * right)
        if isinstance(node.op, ast.Div):
            return _finite_float(left / right)
        return _finite_float(left ** right)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _SAFE_ELEMENTARY_FUNCS:
        if len(node.args) != 1 or node.keywords:
            raise ValueError(f"Elementary function `{node.func.id}` accepts exactly 1 positional argument")
        arg_val = _eval_elementary_ast(node.args[0], env, violations)
        return _finite_float(_SAFE_ELEMENTARY_FUNCS[node.func.id](arg_val))
    raise ValueError(f"Unsupported AST construct `{type(node).__name__}` in closed-form expected_expr")


def compute_closed_form_physics_expr(
    expr_str: str,
    input_vars: Optional[Mapping[str, Any]] = None,
) -> Tuple[float, List[str]]:
    """Evaluate a closed-form elementary physics formula while rejecting bare pasted magic floats."""
    if not isinstance(expr_str, str) or not expr_str.strip():
        raise ValueError("expected_expr must be a non-empty closed-form expression string")
    env: Dict[str, float] = dict(FUNDAMENTAL_PHYSICS_CONSTANTS)
    for key, val in (input_vars or {}).items():
        if isinstance(val, (int, float, np.number)) and not isinstance(val, bool):
            env[str(key)] = _finite_float(val)
    tree = ast.parse(expr_str.strip(), mode="eval")
    magic_violations: List[str] = []
    value = _eval_elementary_ast(tree, env, magic_violations)
    return value, magic_violations


def _extract_coords_array(case_kwargs: Mapping[str, Any]) -> Optional[np.ndarray]:
    for key in ("coords", "positions", "xyz"):
        if key in case_kwargs:
            arr = _finite_array(np.asarray(case_kwargs[key], dtype=np.float64), dtype=np.float64)
            if arr.ndim == 2 and arr.shape[1] == 3 and arr.shape[0] >= 2:
                return arr
    return None


def _compute_confounder_metric(case_kwargs: Mapping[str, Any], confounder_name: str) -> float:
    if confounder_name in case_kwargs and isinstance(case_kwargs[confounder_name], (int, float, np.number)):
        return _finite_float(case_kwargs[confounder_name])
    coords = _extract_coords_array(case_kwargs)
    if coords is None:
        raise ValueError(f"Cannot evaluate confounder `{confounder_name}`: missing scalar key and 3D `coords`")
    if confounder_name == "centroid_distance":
        idx_a = case_kwargs.get("frag_a_indices")
        idx_b = case_kwargs.get("frag_b_indices")
        if idx_a is not None and idx_b is not None:
            com_a = np.mean(coords[np.asarray(idx_a, dtype=int)], axis=0)
            com_b = np.mean(coords[np.asarray(idx_b, dtype=int)], axis=0)
        else:
            mid = max(1, coords.shape[0] // 2)
            com_a = np.mean(coords[:mid], axis=0)
            com_b = np.mean(coords[mid:], axis=0)
        return _finite_float(float(np.linalg.norm(com_a - com_b)))
    if confounder_name == "pairwise_distance_sum":
        diff = coords[:, None, :] - coords[None, :, :]
        iu = np.triu_indices(coords.shape[0], k=1)
        dists = np.sqrt(np.maximum(np.sum(diff[iu] ** 2, axis=-1), _PAIR_DIST_FLOOR))
        return _finite_float(float(np.sum(dists)))
    raise ValueError(f"Unsupported confounder `{confounder_name}`")


def _check_foil_relation(pos_val: float, foil_val: float, relation: str, min_margin: float) -> bool:
    if relation == "gt":
        return (pos_val - foil_val) >= min_margin
    if relation == "lt":
        return (foil_val - pos_val) >= min_margin
    if relation == "abs_gt":
        return (abs(pos_val) - abs(foil_val)) >= min_margin
    if relation == "opposite_sign":
        return (pos_val * foil_val < _ZERO) and abs(pos_val - foil_val) >= min_margin
    raise ValueError(f"Unknown foil relation `{relation}`; expected gt, lt, abs_gt, or opposite_sign")


def _surrogate_pure_distance_scores(case_kwargs: Mapping[str, Any]) -> List[float]:
    coords = _extract_coords_array(case_kwargs)
    if coords is not None:
        diff = coords[:, None, :] - coords[None, :, :]
        iu = np.triu_indices(coords.shape[0], k=1)
        dists = np.sqrt(np.maximum(np.sum(diff[iu] ** 2, axis=-1), _PAIR_DIST_FLOOR))
        out: List[float] = []
        for scale_r0 in (_GAUSS_SCALE_SHORT, _GAUSS_SCALE_MID, _GAUSS_SCALE_LONG):
            val = float(np.sum(np.exp(-dists / scale_r0)))
            out.extend([val, -val])
        return out
    dist_scalars = [
        _finite_float(v)
        for k, v in sorted(case_kwargs.items())
        if isinstance(v, (int, float, np.number)) and not isinstance(v, bool) and ("dist" in k.lower() or k.lower().startswith("r"))
    ]
    if not dist_scalars:
        return [_ZERO]
    d_sum = sum(dist_scalars)
    return [math.exp(-abs(d_sum) / _GAUSS_SCALE_MID), -math.exp(-abs(d_sum) / _GAUSS_SCALE_MID)]


def _surrogate_monotonic_linear_scores(pos_kw: Mapping[str, Any], foil_kw: Mapping[str, Any], all_cases: Sequence[Mapping[str, Any]]) -> bool:
    """Return True if a single monotonic 1-feature or signed-sum linear surrogate satisfies all foil pairs & limit trends."""
    num_keys = sorted(
        k for k, v in pos_kw.items()
        if isinstance(v, (int, float, np.number)) and not isinstance(v, bool) and k in foil_kw
    )
    if not num_keys:
        return False
    candidates: List[Callable[[Mapping[str, Any]], float]] = []
    for k in num_keys:
        candidates.append(lambda kw, key=k: float(kw[key]))
        candidates.append(lambda kw, key=k: -float(kw[key]))
    candidates.append(lambda kw: sum(float(kw[k]) for k in num_keys))
    candidates.append(lambda kw: -sum(float(kw[k]) for k in num_keys))
    for cand_fn in candidates:
        ok_all = True
        for pair in all_cases:
            p_val = cand_fn(pair["positive_kwargs"])
            f_val = cand_fn(pair["foil_kwargs"])
            rel = str(pair.get("relation", "gt"))
            margin = _finite_float(pair.get("min_margin", _DEFAULT_FOIL_MARGIN))
            if not _check_foil_relation(p_val, f_val, rel, margin):
                ok_all = False
                break
        if ok_all:
            return True
    return False


def _evaluate_dumb_surrogate_kills(
    limit_targets: Sequence[Tuple[Mapping[str, Any], float, float]],
    foil_pairs: Sequence[Mapping[str, Any]],
    required_surrogates: Sequence[str],
) -> Tuple[List[str], List[str]]:
    killed: List[str] = []
    survived: List[str] = []
    mean_limit = sum(t[1] for t in limit_targets) / max(1, len(limit_targets))

    for s_name in required_surrogates:
        if s_name in ("const_zero", "const_mean"):
            c_val = _ZERO if s_name == "const_zero" else mean_limit
            limits_ok = all(abs(c_val - exp_v) <= tol_v for (_kw, exp_v, tol_v) in limit_targets)
            foils_ok = all(
                _check_foil_relation(c_val, c_val, str(fp.get("relation", "gt")), _finite_float(fp.get("min_margin", _DEFAULT_FOIL_MARGIN)))
                for fp in foil_pairs
            )
            if limits_ok and foils_ok:
                survived.append(s_name)
            else:
                killed.append(s_name)
        elif s_name == "pure_distance_blind_gaussian":
            n_variants = len(_surrogate_pure_distance_scores(foil_pairs[0]["positive_kwargs"]))
            variant_survived = False
            for v_idx in range(n_variants):
                if all(
                    _check_foil_relation(
                        _surrogate_pure_distance_scores(fp["positive_kwargs"])[v_idx],
                        _surrogate_pure_distance_scores(fp["foil_kwargs"])[v_idx],
                        str(fp.get("relation", "gt")),
                        _finite_float(fp.get("min_margin", _DEFAULT_FOIL_MARGIN)),
                    )
                    for fp in foil_pairs
                ):
                    variant_survived = True
                    break
            if variant_survived:
                survived.append(s_name)
            else:
                killed.append(s_name)
        elif s_name == "monotonic_linear_blind":
            if _surrogate_monotonic_linear_scores(foil_pairs[0]["positive_kwargs"], foil_pairs[0]["foil_kwargs"], foil_pairs):
                survived.append(s_name)
            else:
                killed.append(s_name)
        else:
            raise ValueError(f"Unknown dumb surrogate `{s_name}`")
    return killed, survived


def render_four_line_physics_stub_card(
    operator_name: str,
    limit_summaries: Sequence[str],
    foil_summaries: Sequence[str],
    killed_surrogates: Sequence[str],
) -> List[str]:
    """Build a 4-line human-readable plain-Chinese pre-code physics card for 3-second PI inspection."""
    return [
        f"1. [极限闭合桩 | {operator_name}] " + "；".join(limit_summaries),
        "2. [正交反例桩] " + "；".join(foil_summaries),
        "3. [庸医必死体检] 已击杀偷懒假模型: " + ", ".join(killed_surrogates),
        "4. [引擎自动接管] SO(3)旋转平移不变 + PBC跨界连续 + 4阶有限差分梯度 + 样本出入库守恒(N_in==N_out)",
    ]


@_finite_inputs
def verify_precode_physics_stubs_and_surrogate_kills(
    stub_spec: Mapping[str, Any],
    coder_prompt_text: Optional[str] = None,
    lock_output_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Gate G1h (`S1_1_AnalyticLimit_And_RegimeProbe`):
    Pre-Code Anti-Collusion Physics Anchor & Dumb-Surrogate Meta-Kill Gate.
    Blocks stub-setting Goodhart loopholes before solver coding begins:
      1. Heterogeneous author family separation (`stub_author_model` != `solver_author_model`) & blind coder prompt check;
      2. Closed-form elementary algebraic `expected_expr` on limit anchors (banning pasted magic float literals);
      3. Locked low-order confounder invariance (e.g. 3D `centroid_distance`) on near-miss foil pairs;
      4. Mandatory kill of built-in Dumb Surrogates (`const_zero`, `pure_distance_blind_gaussian`, `monotonic_linear_blind`).
    """
    violations: List[str] = []
    operator_name = str(stub_spec.get("operator_name", "")).strip()
    if not operator_name:
        violations.append("Missing non-empty `operator_name` in stub_spec")

    stub_fam = normalize_model_family(str(stub_spec.get("stub_author_model", "")))
    solver_fam = normalize_model_family(str(stub_spec.get("solver_author_model", "")))
    if stub_fam == "unknown" or solver_fam == "unknown":
        violations.append(f"Unrecognized model family in stub/solver separation: stub={stub_fam}, solver={solver_fam}")
    elif stub_fam == solver_fam:
        violations.append(
            f"Same-family stub-setting collusion rejected: stub_author ({stub_fam}) == solver_author ({solver_fam})"
        )

    prompt_to_scan = coder_prompt_text if coder_prompt_text is not None else str(stub_spec.get("coder_prompt_brief", ""))
    if prompt_to_scan and _TARGET_LEAK_RE.search(prompt_to_scan):
        violations.append("Target-blindness violation: coder prompt leaks experimental benchmark target or desired ranking")

    limit_anchors = list(stub_spec.get("limit_anchors", []))
    foil_pairs = list(stub_spec.get("foil_pairs", []))
    if len(limit_anchors) < 2:
        violations.append("stub_spec requires >= 2 `limit_anchors` (e.g. asymptotic zero + closed-form non-zero benchmark)")
    if len(foil_pairs) < 1:
        violations.append("stub_spec requires >= 1 `foil_pairs` (near-miss counterfeit physics check)")

    evaluated_limits: List[Tuple[Mapping[str, Any], float, float]] = []
    limit_summaries: List[str] = []
    has_nonzero_limit = False
    for idx, anchor in enumerate(limit_anchors):
        aid = str(anchor.get("anchor_id", f"limit_{idx}"))
        kw = dict(anchor.get("input_kwargs", {}))
        expr = str(anchor.get("expected_expr", ""))
        tol = _finite_float(anchor.get("tol", _DEFAULT_LIMIT_TOL))
        if tol <= _ZERO or tol > _MAX_LIMIT_TOL:
            violations.append(f"Limit anchor `{aid}` tolerance {tol} exceeds strict ceiling {_MAX_LIMIT_TOL}")
        extra_vars = dict(anchor.get("expr_vars", {}))
        merged_vars = {**kw, **extra_vars}
        try:
            val, magic_errs = compute_closed_form_physics_expr(expr, merged_vars)
            violations.extend(f"Anchor `{aid}`: {m}" for m in magic_errs)
            if abs(val) > _NONDEGEN_SPAN_FLOOR:
                has_nonzero_limit = True
            evaluated_limits.append((kw, val, tol))
            limit_summaries.append(f"{aid}: {expr} = {val:.6g}")
        except ValueError as exc:
            violations.append(f"Anchor `{aid}` invalid closed-form expected_expr: {exc}")

    if limit_anchors and not has_nonzero_limit:
        violations.append("Degenerate limit anchors: all limit expected values are zero (cannot kill return-0 stub)")

    foil_summaries: List[str] = []
    has_3d_coords = False
    for idx, fp in enumerate(foil_pairs):
        fid = str(fp.get("foil_id", f"foil_{idx}"))
        pos_kw = dict(fp.get("positive_kwargs", {}))
        foil_kw = dict(fp.get("foil_kwargs", {}))
        axis = str(fp.get("isolated_axis", "")).strip()
        if not axis:
            violations.append(f"Foil `{fid}` must declare non-empty `isolated_axis`")
        if _extract_coords_array(pos_kw) is not None:
            has_3d_coords = True
        confounders = list(fp.get("locked_confounders", []))
        if not confounders:
            violations.append(f"Foil `{fid}` must declare >= 1 `locked_confounders` to block strawman multi-factor drift")
        conf_tol = _finite_float(fp.get("confounder_tol", _DEFAULT_CONFOUNDER_TOL))
        if conf_tol <= _ZERO or conf_tol > _MAX_CONFOUNDER_TOL:
            violations.append(f"Foil `{fid}` confounder_tol {conf_tol} exceeds ceiling {_MAX_CONFOUNDER_TOL}")
        for cname in confounders:
            try:
                c_pos = _compute_confounder_metric(pos_kw, str(cname))
                c_foil = _compute_confounder_metric(foil_kw, str(cname))
                if abs(c_pos - c_foil) > conf_tol:
                    violations.append(
                        f"Strawman foil `{fid}` rejected: locked confounder `{cname}` drifted "
                        f"({c_pos:.6g} vs {c_foil:.6g}, |delta|={abs(c_pos - c_foil):.3e} > {conf_tol:.1e})"
                    )
            except ValueError as exc:
                violations.append(f"Foil `{fid}` confounder check failed: {exc}")
        foil_summaries.append(f"{fid}(锁死{','.join(map(str, confounders))}, 翻转{axis})")

    default_req = (
        ["const_zero", "const_mean", "pure_distance_blind_gaussian"]
        if has_3d_coords
        else ["const_zero", "const_mean", "monotonic_linear_blind"]
    )
    required_surrogates = list(stub_spec.get("required_surrogate_kills", default_req))
    killed_surrogates: List[str] = []
    survived_surrogates: List[str] = []
    if evaluated_limits and foil_pairs:
        try:
            killed_surrogates, survived_surrogates = _evaluate_dumb_surrogate_kills(
                evaluated_limits, foil_pairs, required_surrogates
            )
        except ValueError as exc:
            violations.append(str(exc))
        if survived_surrogates:
            violations.append(
                f"Watered-down anchors rejected: dumb surrogate(s) {survived_surrogates} survived the anchor suite"
            )

    spec_sha256 = _canonical_json_sha256(dict(stub_spec))
    card = render_four_line_physics_stub_card(operator_name or "unknown", limit_summaries, foil_summaries, killed_surrogates)
    passed = len(violations) == 0

    if passed and lock_output_path is not None:
        lp = Path(lock_output_path)
        lp.parent.mkdir(parents=True, exist_ok=True)
        lp.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "operator_name": operator_name,
                    "stub_spec_sha256": spec_sha256,
                    "stub_author_family": stub_fam,
                    "solver_author_family": solver_fam,
                    "killed_surrogates": killed_surrogates,
                    "four_line_card": card,
                },
                indent=2,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )

    return {
        "status": "PASS" if passed else "FAIL",
        "operator_name": operator_name,
        "stub_spec_sha256": spec_sha256,
        "stub_author_family": stub_fam,
        "solver_author_family": solver_fam,
        "limit_anchors_checked": len(evaluated_limits),
        "foil_pairs_checked": len(foil_pairs),
        "killed_surrogates": killed_surrogates,
        "survived_surrogates": survived_surrogates,
        "four_line_card": card,
        "violations": violations,
    }


def _scan_exact_line_silent_fallbacks(source_code: str, file_label: str) -> List[str]:
    findings: List[str] = []
    dedented = text_dedent(source_code)
    tree = ast.parse(dedented)
    for node in ast.walk(tree):
        lineno = getattr(node, "lineno", 1)
        if isinstance(node, ast.Call):
            attr = getattr(node.func, "attr", None) or getattr(node.func, "id", None) or ""
            if attr == "get" and isinstance(node.func, ast.Attribute) and len(node.args) >= 2:
                arg1 = node.args[1]
                if isinstance(arg1, ast.Constant) and isinstance(arg1.value, (int, float)) and not isinstance(arg1.value, bool):
                    findings.append(
                        f"{file_label}:L{lineno} silent numeric fallback `.get(..., {arg1.value!r})` masks missing input"
                    )
                elif isinstance(arg1, ast.UnaryOp) and isinstance(arg1.op, ast.USub) and isinstance(arg1.operand, ast.Constant):
                    findings.append(
                        f"{file_label}:L{lineno} silent numeric fallback `.get(..., -{arg1.operand.value!r})` masks missing input"
                    )
            elif attr == "nan_to_num":
                findings.append(f"{file_label}:L{lineno} `nan_to_num` masks numerical singularity/divergence")
        elif isinstance(node, ast.ExceptHandler):
            if len(node.body) == 1 and isinstance(node.body[0], (ast.Pass, ast.Continue)):
                findings.append(f"{file_label}:L{lineno} swallowed exception (`except: pass/continue`) hides failed sample")
    g5n = scan_source_for_todo_placeholders_and_magic_numbers(dedented, check_magic_numbers=False)
    for item in g5n["findings"]:
        line_no = item["line"] if "line" in item else 1
        findings.append(f"{file_label}:L{line_no} {item['kind']}: {item['detail']}")
    return findings


def _scan_readonly_consumer_recomputation(source_code: str, file_label: str) -> List[str]:
    findings: List[str] = []
    tree = ast.parse(text_dedent(source_code))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            cname = getattr(node.func, "attr", None) or getattr(node.func, "id", None) or ""
            if cname in _PLOT_PHYSICS_CALLS:
                lineno = getattr(node, "lineno", 1)
                findings.append(
                    f"{file_label}:L{lineno} downstream plotting/summary script calls `{cname}(...)` "
                    "(violates Single-Source Operator Output: downstream scripts must only read result JSON)"
                )
    return findings


def _random_so3_rotation(rng: np.random.Generator) -> np.ndarray:
    q_mat, r_mat = np.linalg.qr(rng.normal(size=(3, 3)))
    diag_sign = np.diag(np.sign(np.diag(r_mat)))
    rot = q_mat @ diag_sign
    if np.linalg.det(rot) < _ZERO:
        rot[:, 0] = -rot[:, 0]
    return rot


def _run_engine_owned_auto_probes(
    target_fn: Callable[..., Any],
    base_3d_kwargs: Mapping[str, Any],
    file_label: str,
    fn_line: int,
    force_fn: Optional[Callable[..., Any]],
) -> Tuple[int, List[str]]:
    """Run engine-generated random SO(3), translation, PBC boundary crossing, and 4th-order FD probes."""
    violations: List[str] = []
    probes_run = 0
    coords = _extract_coords_array(base_3d_kwargs)
    if coords is None:
        return probes_run, violations

    rng = np.random.default_rng(_RNG_SEED_DEFAULT)
    rot = _random_so3_rotation(rng)
    shift = rng.uniform(-_TWO, _TWO, size=(1, 3))
    e_base = _finite_float(_finite_call(target_fn, **copy.deepcopy(dict(base_3d_kwargs))))

    box_cell = base_3d_kwargs.get("box_cell")
    if box_cell is None:
        kw_rot = copy.deepcopy(dict(base_3d_kwargs))
        kw_rot["coords"] = coords @ rot.T + shift
        e_rot = _finite_float(_finite_call(target_fn, **kw_rot))
        probes_run += 1
        if abs(e_rot - e_base) > _AUTO_GEOM_TOL:
            violations.append(
                f"{file_label}:L{fn_line} SO(3) rigid rotation/translation invariance broken "
                f"(|dE|={abs(e_rot - e_base):.3e} > {_AUTO_GEOM_TOL:.1e})"
            )
    else:
        cell_arr = _finite_array(np.asarray(box_cell, dtype=np.float64), dtype=np.float64)
        cell_len = np.diag(cell_arr) if cell_arr.ndim == 2 else cell_arr
        kw_shift = copy.deepcopy(dict(base_3d_kwargs))
        kw_shift["coords"] = coords + shift
        e_shift = _finite_float(_finite_call(target_fn, **kw_shift))
        probes_run += 1
        if abs(e_shift - e_base) > _AUTO_GEOM_TOL:
            violations.append(
                f"{file_label}:L{fn_line} translational invariance broken (|dE|={abs(e_shift - e_base):.3e})"
            )
        kw_pbc = copy.deepcopy(dict(base_3d_kwargs))
        c_near = coords.copy()
        c_near[0, 0] = float(cell_len[0]) - _HALF * _PBC_BOUNDARY_NUDGE
        kw_pbc["coords"] = c_near
        e_pre = _finite_float(_finite_call(target_fn, **copy.deepcopy(kw_pbc)))
        c_cross = c_near.copy()
        c_cross[0, 0] = (c_near[0, 0] + _PBC_BOUNDARY_NUDGE) - float(cell_len[0])
        kw_cross = copy.deepcopy(dict(base_3d_kwargs))
        kw_cross["coords"] = c_cross
        kw_nudge_unwrapped = copy.deepcopy(dict(base_3d_kwargs))
        c_unwrapped = c_near.copy()
        c_unwrapped[0, 0] = c_near[0, 0] + _PBC_BOUNDARY_NUDGE
        kw_nudge_unwrapped["coords"] = c_unwrapped
        e_wrapped = _finite_float(_finite_call(target_fn, **kw_cross))
        e_unwrapped = _finite_float(_finite_call(target_fn, **kw_nudge_unwrapped))
        probes_run += 1
        if abs(e_wrapped - e_unwrapped) > _AUTO_GEOM_TOL or abs(e_wrapped - e_pre) > _ONE:
            violations.append(
                f"{file_label}:L{fn_line} PBC minimum-image boundary-crossing jump detected "
                f"(E_wrapped={e_wrapped:.6g} vs E_unwrapped={e_unwrapped:.6g}, |jump|={abs(e_wrapped - e_unwrapped):.3e})"
            )

    if force_fn is not None:
        f_analytic = _finite_array(
            np.asarray(_finite_call(force_fn, **copy.deepcopy(dict(base_3d_kwargs))), dtype=np.float64),
            dtype=np.float64,
        )
        h_val = _AUTO_FD_STEP_H
        f_fd = np.zeros_like(coords)
        for a_idx in range(min(2, coords.shape[0])):
            for xyz_idx in range(3):
                vals: List[float] = []
                for mult in (-_TWO, -_ONE, _ONE, _TWO):
                    kw_p = copy.deepcopy(dict(base_3d_kwargs))
                    c_p = coords.copy()
                    c_p[a_idx, xyz_idx] += mult * h_val
                    kw_p["coords"] = c_p
                    vals.append(_finite_float(_finite_call(target_fn, **kw_p)))
                d_e = (vals[0] - _EIGHT * vals[1] + _EIGHT * vals[2] - vals[3]) / (_TWELVE * h_val)
                f_fd[a_idx, xyz_idx] = -d_e
        checked_rows = min(2, coords.shape[0])
        probes_run += 1
        diff_norm = float(np.max(np.abs(f_analytic[:checked_rows] - f_fd[:checked_rows])))
        ref_scale = max(_ONE, float(np.max(np.abs(f_fd[:checked_rows]))))
        if diff_norm > (_AUTO_FD_ABS_TOL + _AUTO_FD_REL_TOL * ref_scale):
            violations.append(
                f"{file_label}:L{fn_line} analytic force disagrees with 4th-order central finite difference "
                f"(max|F_analytic - F_fd|={diff_norm:.3e}; check sign or Jacobian chain rule)"
            )

    return probes_run, violations


def _update_attempt_circuit_breaker(
    ledger_dir: Optional[Path],
    operator_key: str,
    passed: bool,
    max_strikes: int,
    reset_circuit: bool,
    human_signoff: Optional[str],
    violations: List[str],
) -> Tuple[int, bool, bool]:
    if ledger_dir is None:
        strikes = 0 if passed else 1
        is_open = strikes >= max_strikes
        return strikes, is_open, is_open

    ldir = Path(ledger_dir)
    for part in (ldir.name, ldir.parent.name):
        if _SIBLING_LOOP_DIR_RE.search(part):
            violations.append(
                f"Loop-reset directory `{part}` forbidden: fix operator in place instead of creating _r2/_r3/_final folders"
            )
            return max_strikes, True, True

    ldir.mkdir(parents=True, exist_ok=True)
    ledger_file = ldir / "attempt_ledger.json"
    state: Dict[str, Any] = json.loads(ledger_file.read_text(encoding="utf-8")) if ledger_file.is_file() else {}
    rec = dict(state.get(operator_key, {"consecutive_failures": 0, "circuit_open": False}))

    if reset_circuit:
        if not human_signoff or not human_signoff.strip():
            violations.append("Circuit-breaker reset requires non-empty `human_signoff` explaining model amendment")
            prev_strikes = int(rec["consecutive_failures"]) if "consecutive_failures" in rec else max_strikes
            return prev_strikes, True, True
        rec = {"consecutive_failures": 0, "circuit_open": False, "last_human_signoff": human_signoff.strip()}

    if bool(rec["circuit_open"]) if "circuit_open" in rec else False:
        violations.insert(
            0,
            f"[2-Strike Physical Circuit-Breaker OPEN] `{operator_key}` already hit {rec['consecutive_failures']} "
            "consecutive failures; autonomous retries halted — escalate physical residual to human PI",
        )
        state[operator_key] = rec
        ledger_file.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return int(rec["consecutive_failures"]), True, True

    if passed and not violations:
        rec["consecutive_failures"] = 0
        rec["circuit_open"] = False
    else:
        prev_fail = int(rec["consecutive_failures"]) if "consecutive_failures" in rec else 0
        rec["consecutive_failures"] = prev_fail + 1
        if rec["consecutive_failures"] >= max_strikes:
            rec["circuit_open"] = True
            violations.append(
                f"[2-Strike Physical Circuit-Breaker TRIGGERED] `{operator_key}` failed {rec['consecutive_failures']} "
                "consecutive times; STOP autonomous retries (do not add fudge factors) and report physical residual to user"
            )

    state[operator_key] = rec
    ledger_file.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    is_open = bool(rec["circuit_open"]) if "circuit_open" in rec else False
    return int(rec["consecutive_failures"]), is_open, is_open


@_finite_inputs
def verify_fast_operator_and_circuit_breaker(
    target_fn: Callable[..., Any],
    stub_spec: Mapping[str, Any],
    locked_stub_sha256: str,
    operator_source_code: Optional[str] = None,
    operator_file_label: str = "operator.py",
    force_fn: Optional[Callable[..., Any]] = None,
    readonly_consumer_sources: Optional[Mapping[str, str]] = None,
    batch_run_summary: Optional[Mapping[str, int]] = None,
    attempt_ledger_dir: Optional[Path] = None,
    max_consecutive_failures: int = _MAX_STRIKES_HARD_CAP,
    reset_circuit: bool = False,
    human_signoff: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Gate G6x (`S6_2_Autonomous_Remediation_ClosedLoop`):
    <0.2s Fast Scientific Operator Verifier, Sample-Conservation & 2-Strike Physical Circuit-Breaker.
    """
    if max_consecutive_failures < 1 or max_consecutive_failures > _MAX_STRIKES_HARD_CAP:
        raise ValueError(f"max_consecutive_failures must be in [1, {_MAX_STRIKES_HARD_CAP}]")

    raw_fn = _unwrap_target_fn(target_fn)
    src = operator_source_code if operator_source_code is not None else inspect.getsource(raw_fn)
    try:
        _, fn_line = inspect.getsourcelines(raw_fn)
    except (OSError, TypeError):
        fn_line = 1

    violations: List[str] = []
    actual_sha = _canonical_json_sha256(dict(stub_spec))
    if not isinstance(locked_stub_sha256, str) or actual_sha != locked_stub_sha256.strip():
        violations.append(
            f"{operator_file_label}:L1 pre-code anchor lock SHA256 mismatch (expected {locked_stub_sha256}, got {actual_sha})"
        )

    pre_res = verify_precode_physics_stubs_and_surrogate_kills(stub_spec)
    if pre_res["status"] != "PASS":
        violations.extend(f"{operator_file_label}:L1 invalid pre-code anchor spec: {v}" for v in pre_res["violations"])

    violations.extend(_scan_exact_line_silent_fallbacks(src, operator_file_label))
    for c_label, c_src in (readonly_consumer_sources or {}).items():
        violations.extend(_scan_readonly_consumer_recomputation(c_src, c_label))
        violations.extend(_scan_exact_line_silent_fallbacks(c_src, c_label))

    observed_outputs: List[float] = []
    auto_probes_run = 0
    best_3d_kw: Optional[Dict[str, Any]] = None
    best_3d_mag = -_ONE

    for idx, anchor in enumerate(stub_spec.get("limit_anchors", [])):
        aid = str(anchor.get("anchor_id", f"limit_{idx}"))
        kw = dict(anchor.get("input_kwargs", {}))
        tol = _finite_float(anchor["tol"] if "tol" in anchor else _DEFAULT_LIMIT_TOL)
        exp_val, _ = compute_closed_form_physics_expr(
            str(anchor.get("expected_expr", "0")),
            {**kw, **dict(anchor.get("expr_vars", {}))},
        )
        got_val = _finite_float(_finite_call(target_fn, **copy.deepcopy(kw)))
        observed_outputs.append(got_val)
        if _extract_coords_array(kw) is not None and abs(got_val) > best_3d_mag:
            best_3d_mag = abs(got_val)
            best_3d_kw = kw
        if abs(got_val - exp_val) > tol:
            violations.append(
                f"{operator_file_label}:L{fn_line} limit anchor `{aid}` failed: "
                f"got {got_val:.8g}, expected {exp_val:.8g} (residual={got_val - exp_val:+.3e}, tol={tol:.1e})"
            )

    for idx, fp in enumerate(stub_spec.get("foil_pairs", [])):
        fid = str(fp.get("foil_id", f"foil_{idx}"))
        pos_kw = dict(fp.get("positive_kwargs", {}))
        foil_kw = dict(fp.get("foil_kwargs", {}))
        rel = str(fp.get("relation", "gt"))
        margin = _finite_float(fp["min_margin"] if "min_margin" in fp else _DEFAULT_FOIL_MARGIN)
        p_out = _finite_float(_finite_call(target_fn, **copy.deepcopy(pos_kw)))
        f_out = _finite_float(_finite_call(target_fn, **copy.deepcopy(foil_kw)))
        observed_outputs.extend([p_out, f_out])
        if _extract_coords_array(pos_kw) is not None and abs(p_out) > best_3d_mag:
            best_3d_mag = abs(p_out)
            best_3d_kw = pos_kw
        if not _check_foil_relation(p_out, f_out, rel, margin):
            violations.append(
                f"{operator_file_label}:L{fn_line} counterfeit-physics foil `{fid}` failed ({rel}, min_margin={margin:.3g}): "
                f"positive={p_out:.6g} vs foil={f_out:.6g} (operator collapsed onto surrogate shortcut)"
            )

    if len(observed_outputs) >= 2 and (max(observed_outputs) - min(observed_outputs)) <= _NONDEGEN_SPAN_FLOOR:
        violations.append(f"{operator_file_label}:L{fn_line} degenerate constant output across distinct physical anchors")

    if best_3d_kw is not None:
        n_auto, auto_errs = _run_engine_owned_auto_probes(target_fn, best_3d_kw, operator_file_label, fn_line, force_fn)
        auto_probes_run += n_auto
        violations.extend(auto_errs)
    elif force_fn is not None:
        _finite_call(force_fn, **copy.deepcopy(dict(stub_spec.get("limit_anchors", [{}])[0].get("input_kwargs", {}))))
        auto_probes_run += 1

    samples_checked = 0
    if batch_run_summary is not None:
        has_all_keys = all(k in batch_run_summary for k in ("n_input", "n_succeeded", "n_explicit_failed"))
        n_in = int(batch_run_summary["n_input"]) if "n_input" in batch_run_summary else -1
        n_ok = int(batch_run_summary["n_succeeded"]) if "n_succeeded" in batch_run_summary else -1
        n_fail = int(batch_run_summary["n_explicit_failed"]) if "n_explicit_failed" in batch_run_summary else -1
        samples_checked = max(0, n_in)
        if (not has_all_keys) or n_in <= 0 or n_ok < 0 or n_fail < 0 or (n_ok + n_fail) != n_in:
            violations.append(
                f"{operator_file_label}:L{fn_line} sample conservation violated: "
                f"n_input={n_in} != n_succeeded({n_ok}) + n_explicit_failed({n_fail}) (silently dropped samples)"
            )

    op_key = f"{stub_spec.get('operator_name', raw_fn.__name__)}@{locked_stub_sha256[:12]}"
    strikes, circuit_open, escalate = _update_attempt_circuit_breaker(
        attempt_ledger_dir,
        op_key,
        len(violations) == 0,
        max_consecutive_failures,
        reset_circuit,
        human_signoff,
        violations,
    )
    passed = len(violations) == 0 and not circuit_open
    return {
        "status": "PASS" if passed else "FAIL",
        "operator_name": str(stub_spec.get("operator_name", raw_fn.__name__)),
        "auto_probes_executed": auto_probes_run,
        "anchors_evaluated": len(observed_outputs),
        "samples_conservation_checked": samples_checked,
        "consecutive_failures": strikes,
        "circuit_breaker_open": circuit_open,
        "requires_human_escalation": False if passed else escalate,
        "violations": violations,
    }


def init_physics_stubs_template_cli(output_path: Path, operator_name: str) -> Dict[str, Any]:
    """Write a starter pre-code physics anchor JSON template for heterogeneous Red-role authoring."""
    out = Path(output_path).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    template = {
        "operator_name": operator_name,
        "stub_author_model": "openai-codex",
        "solver_author_model": "gemini-4-carbon",
        "coder_prompt_brief": f"Implement `{operator_name}` strictly from governing equations without target tuning.",
        "limit_anchors": [
            {
                "anchor_id": "asymptotic_far_zero",
                "input_kwargs": {"coords": [[0.0, 0.0, 0.0], [0.0, 0.0, _TEMPLATE_FAR_Z]], "frag_a_indices": [0], "frag_b_indices": [1]},
                "expected_expr": "0",
                "tol": _DEFAULT_LIMIT_TOL,
            },
            {
                "anchor_id": "dimer_closed_form_ref",
                "input_kwargs": {"coords": [[0.0, 0.0, 0.0], [0.0, 0.0, 2.0]], "frag_a_indices": [0], "frag_b_indices": [1]},
                "expr_vars": {"q_prod": -1.0, "r_ang": 2.0},
                "expected_expr": "COULOMB_KE_EV_A * q_prod / r_ang",
                "tol": _DEFAULT_LIMIT_TOL,
            },
        ],
        "foil_pairs": [
            {
                "foil_id": "anisotropic_orientation_flip_at_fixed_com",
                "isolated_axis": "orientation_angle_deg",
                "locked_confounders": ["centroid_distance"],
                "confounder_tol": _DEFAULT_CONFOUNDER_TOL,
                "relation": "gt",
                "min_margin": _TEMPLATE_FOIL_MARGIN,
                "positive_kwargs": {"coords": [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, _TEMPLATE_DIMER_Z], [1.0, 0.0, _TEMPLATE_DIMER_Z]], "frag_a_indices": [0, 1], "frag_b_indices": [2, 3]},
                "foil_kwargs": {"coords": [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.5, -0.5, _TEMPLATE_DIMER_Z], [0.5, 0.5, _TEMPLATE_DIMER_Z]], "frag_a_indices": [0, 1], "frag_b_indices": [2, 3]},
            }
        ],
    }
    out.write_text(json.dumps(template, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"status": "PASS", "template_path": str(out), "operator_name": operator_name}


def lock_physics_stubs_cli(
    stubs_json_path: Path,
    lock_out_path: Optional[Path] = None,
    coder_prompt_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """CLI entrypoint for `--lock-physics-stubs`: run G1h dumb-surrogate meta-kill and write `.lock.json`."""
    sp = Path(stubs_json_path).expanduser().resolve()
    spec = json.loads(sp.read_text(encoding="utf-8"))
    lock_p = (
        Path(lock_out_path).expanduser().resolve()
        if lock_out_path is not None
        else sp.with_suffix(".lock.json")
    )
    prompt_txt = Path(coder_prompt_path).expanduser().resolve().read_text(encoding="utf-8") if coder_prompt_path else None
    return verify_precode_physics_stubs_and_surrogate_kills(spec, coder_prompt_text=prompt_txt, lock_output_path=lock_p)


def fast_check_operator_cli(
    script_path: Path,
    operator_fn_name: str,
    stubs_json_path: Path,
    lock_json_path: Optional[Path] = None,
    force_fn_name: Optional[str] = None,
    plot_readonly_paths: Optional[Sequence[Path]] = None,
    batch_summary_json: Optional[Path] = None,
    reset_circuit: bool = False,
    human_signoff: Optional[str] = None,
) -> Dict[str, Any]:
    """CLI entrypoint for `--fast-check-operator`: <0.2s operator check + 2-strike physical circuit-breaker."""
    py_p = Path(script_path).expanduser().resolve()
    sp = Path(stubs_json_path).expanduser().resolve()
    lp = Path(lock_json_path).expanduser().resolve() if lock_json_path is not None else sp.with_suffix(".lock.json")
    if not lp.is_file():
        return {"status": "FAIL", "violations": [f"Missing pre-code anchor lock file `{lp}`; run --lock-physics-stubs first"]}
    stub_spec = json.loads(sp.read_text(encoding="utf-8"))
    lock_doc = json.loads(lp.read_text(encoding="utf-8"))
    mod_spec = importlib.util.spec_from_file_location("_ag_fast_op_target", str(py_p))
    if mod_spec is None or mod_spec.loader is None:
        return {"status": "FAIL", "violations": [f"Unable to load Python module `{py_p}`"]}
    module = importlib.util.module_from_spec(mod_spec)
    mod_spec.loader.exec_module(module)
    if not hasattr(module, operator_fn_name):
        return {"status": "FAIL", "violations": [f"{py_p.name}:L1 function `{operator_fn_name}` not found"]}
    target_fn = getattr(module, operator_fn_name)
    force_fn = getattr(module, force_fn_name) if force_fn_name and hasattr(module, force_fn_name) else None
    consumers: Dict[str, str] = {}
    for cp in (plot_readonly_paths or ()):
        cp_res = Path(cp).expanduser().resolve()
        consumers[cp_res.name] = cp_res.read_text(encoding="utf-8")
    batch_doc = json.loads(Path(batch_summary_json).expanduser().resolve().read_text(encoding="utf-8")) if batch_summary_json else None
    return verify_fast_operator_and_circuit_breaker(
        target_fn=target_fn,
        stub_spec=stub_spec,
        locked_stub_sha256=str(lock_doc.get("stub_spec_sha256", "")),
        operator_source_code=py_p.read_text(encoding="utf-8"),
        operator_file_label=py_p.name,
        force_fn=force_fn,
        readonly_consumer_sources=consumers or None,
        batch_run_summary=batch_doc,
        attempt_ledger_dir=sp.parent / ".ag_fast_stubs",
        reset_circuit=reset_circuit,
        human_signoff=human_signoff,
    )


def run_fast_physics_cli(argv: Optional[Sequence[str]] = None) -> int:
    """Zero-heavy-import (<0.15s) CLI for --init-physics-stubs, --lock-physics-stubs & --fast-check-operator."""
    parser = argparse.ArgumentParser(
        description="AWF Guard <0.15s Fast Pre-Code Physics Anchor & Operator Circuit-Breaker CLI (v3.16.0-rc.1)"
    )
    parser.add_argument("--init-physics-stubs", type=Path, help="Generate starter pre-code physics anchor JSON")
    parser.add_argument("--operator-name", type=str, default="scientific_operator")
    parser.add_argument("--lock-physics-stubs", type=Path, help="Validate closed-form formulas + kill dumb surrogates (G1h)")
    parser.add_argument("--stubs-lock", type=Path)
    parser.add_argument("--coder-prompt-file", type=Path)
    parser.add_argument("--fast-check-operator", type=Path, help="Run <0.2s operator check + 2-strike circuit-breaker (G6x)")
    parser.add_argument("--operator-fn", type=str)
    parser.add_argument("--stubs", type=Path)
    parser.add_argument("--force-fn", type=str)
    parser.add_argument("--plot-readonly-script", action="append", type=Path)
    parser.add_argument("--batch-summary-json", type=Path)
    parser.add_argument("--reset-circuit", action="store_true")
    parser.add_argument("--human-signoff", type=str)
    args = parser.parse_args(argv)

    if args.init_physics_stubs is not None:
        rep = init_physics_stubs_template_cli(args.init_physics_stubs, args.operator_name)
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0
    if args.lock_physics_stubs is not None:
        rep = lock_physics_stubs_cli(
            args.lock_physics_stubs,
            lock_out_path=args.stubs_lock,
            coder_prompt_path=args.coder_prompt_file,
        )
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep["status"] == "PASS" else 2
    if args.fast_check_operator is not None:
        if not args.operator_fn or args.stubs is None:
            print(json.dumps({"status": "FAIL", "violations": ["--fast-check-operator requires --operator-fn and --stubs"]}, indent=2))
            return 2
        rep = fast_check_operator_cli(
            args.fast_check_operator,
            operator_fn_name=args.operator_fn,
            stubs_json_path=args.stubs,
            lock_json_path=args.stubs_lock,
            force_fn_name=args.force_fn,
            plot_readonly_paths=args.plot_readonly_script,
            batch_summary_json=args.batch_summary_json,
            reset_circuit=bool(args.reset_circuit),
            human_signoff=args.human_signoff,
        )
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep["status"] == "PASS" else 2
    parser.print_help()
    return 2
