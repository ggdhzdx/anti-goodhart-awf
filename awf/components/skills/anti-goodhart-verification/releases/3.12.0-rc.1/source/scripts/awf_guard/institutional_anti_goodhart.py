"""AWF Guard Pillar 31: Institutional Anti-Goodhart Pack (G2d, G7m, G6s, G4e, G3q)."""
from __future__ import annotations

import ast
import copy
import hashlib
import hmac
import inspect
import io
import json
import math
import os
import tokenize
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple
import numpy as np
import sympy as sp

from awf_guard_numeric_contracts import (
    finite_array as _finite_array,
    finite_call as _finite_call,
    finite_float as _finite_float,
    finite_inputs as _finite_inputs,
)
from .ast_dataflow import _iter_func_body_no_nested
from .ast_utils import _unwrap_target_fn, text_dedent
from .evidence_contracts import call_without_target_reentry, concrete_cases, require_distinct_reference
from .numeric_inputs import _extract_array
from .tensor_contracts import QuantityTensor, TensorSpec

_ZERO_VAL = 0.0
_HALF_VAL = 0.5
_UNIT_VAL = 1.0
_TWO_VAL = 2.0
_EPS_FLOOR = 1.0e-30
_MAX_GATE_TOL = 1.0e-2
_DEFAULT_SYM_NUM_TOL = 1.0e-9
_DEFAULT_SPIKE_ABS_TOL = 1.0e-7
_DEFAULT_SPIKE_REL_TOL = 1.0e-4
_MAX_REL_SPIKE_TOL = 5.0e-2
_DEFAULT_UNBLIND_TOL = 1.0e-9
_DEFAULT_EXP_TOL = 5.0e-2
_MAX_EXP_TOL = 5.0e-1
_DEFAULT_THRESHOLDOUT_T = 4.0e-2
_DEFAULT_THRESHOLDOUT_SIGMA = 1.0e-2
_MAX_THRESHOLDOUT_T = 2.5e-1
_MAX_INFO_BUDGET_CAP = 10.0
_DEFAULT_MAX_INFO_BUDGET = 1.0
_DEFAULT_MIN_OVERDET_RATIO = 3.0
_MIN_OVERDET_FLOOR = 1.5
_DEFAULT_MIN_SV_RATIO = 1.0e-5
_MIN_SV_RATIO_FLOOR = 1.0e-9
_MAX_SV_RATIO_CAP = 5.0e-1
_ABS_SV_FLOOR = 1.0e-8
_DEFAULT_FD_STEP = 1.0e-5
_MAX_FD_STEP = 5.0e-2
_DEFAULT_FLIGHT_PROBES = 12
_MIN_FLIGHT_PROBES = 4
_MAX_FLIGHT_PROBES = 256
_DEFAULT_FLIGHT_TOL = 1.0e-7
_SEED_NUM_BYTES = 16
_HEX_DIGEST_LEN = 64
_MIN_OBS_DIM = 2
_DOMAIN_MARGIN_LOW = 0.05
_DOMAIN_MARGIN_HIGH = 0.95
_LAPLACE_CLIP_LOW = 1.0e-12
_LAPLACE_CLIP_HIGH = 0.999999999999
_UINT64_SCALE = float(1 << 64)

_SYMPY_CALL_MAP: Dict[str, Any] = {
    "exp": sp.exp,
    "log": sp.log,
    "sqrt": sp.sqrt,
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "tanh": sp.tanh,
    "sinh": sp.sinh,
    "cosh": sp.cosh,
    "abs": sp.Abs,
    "Abs": sp.Abs,
}


def _strip_comments_and_docstrings(source_code: str) -> ast.Module:
    dedented = text_dedent(source_code)
    toks = [tok for tok in tokenize.generate_tokens(io.StringIO(dedented).readline) if tok.type != tokenize.COMMENT]
    tree = ast.parse(tokenize.untokenize(toks))
    for sub in ast.walk(tree):
        if isinstance(sub, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = list(sub.body)
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
                sub.body = body[1:]
    return tree


def _ast_expr_to_sympy(node: ast.AST, env: Dict[str, sp.Expr]) -> sp.Expr:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        if isinstance(node.value, int):
            return sp.Integer(node.value)
        return sp.Rational(str(_finite_float(node.value)))
    if isinstance(node, ast.Name):
        if node.id in env:
            return env[node.id]
        if node.id == "pi":
            return sp.pi
        raise ValueError(f"Unbound identifier `{node.id}` in symbolic AST trace")
    if isinstance(node, ast.Attribute) and node.attr == "pi":
        return sp.pi
    if isinstance(node, ast.UnaryOp):
        operand = _ast_expr_to_sympy(node.operand, env)
        if isinstance(node.op, ast.USub):
            return -operand
        if isinstance(node.op, ast.UAdd):
            return operand
        raise ValueError(f"Unsupported unary operator in symbolic AST trace: {type(node.op).__name__}")
    if isinstance(node, ast.BinOp):
        left = _ast_expr_to_sympy(node.left, env)
        right = _ast_expr_to_sympy(node.right, env)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            return left / right
        if isinstance(node.op, ast.Pow):
            return left ** right
        raise ValueError(f"Unsupported binary operator in symbolic AST trace: {type(node.op).__name__}")
    if isinstance(node, ast.Call):
        cname = getattr(node.func, "attr", None) or getattr(node.func, "id", None) or ""
        if cname in ("float", "asarray", "array"):
            if len(node.args) != 1:
                raise ValueError(f"Wrapper call `{cname}` requires 1 argument")
            return _ast_expr_to_sympy(node.args[0], env)
        if cname in _SYMPY_CALL_MAP and len(node.args) == 1:
            return _SYMPY_CALL_MAP[cname](_ast_expr_to_sympy(node.args[0], env))
        raise ValueError(f"Unsupported call `{cname}` in symbolic AST trace")
    raise ValueError(f"Unsupported AST expression node `{type(node).__name__}` in symbolic trace")


def extract_ast_sympy_expression(
    target_fn_or_source: Callable[..., Any] | str,
    function_name: Optional[str] = None,
    real_positive_symbols: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Decompile comment/docstring-stripped Python function AST directly into a canonical SymPy expression."""
    if callable(target_fn_or_source):
        raw_fn = _unwrap_target_fn(target_fn_or_source)
        src = inspect.getsource(raw_fn)
        chosen_name = function_name or getattr(raw_fn, "__name__", "")
    elif isinstance(target_fn_or_source, str) and target_fn_or_source.strip():
        src = target_fn_or_source
        chosen_name = function_name or ""
    else:
        raise ValueError("target_fn_or_source must be a Python function or non-empty source string")

    tree = _strip_comments_and_docstrings(src)
    fn_nodes = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    if not fn_nodes:
        fn_nodes = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    if not fn_nodes:
        raise ValueError("No Python function definition found for AST symbolic extraction")
    target_node = next((n for n in fn_nodes if n.name == chosen_name), fn_nodes[0])

    pos_set: Set[str] = set(real_positive_symbols or ())
    params = [a.arg for a in (target_node.args.posonlyargs + target_node.args.args + target_node.args.kwonlyargs)]
    env: Dict[str, sp.Expr] = {
        p: (sp.Symbol(p, real=True, positive=True) if p in pos_set else sp.Symbol(p, real=True))
        for p in params
    }
    return_expr: Optional[sp.Expr] = None
    for stmt in target_node.body:
        if isinstance(stmt, ast.Assign):
            if len(stmt.targets) != 1 or not isinstance(stmt.targets[0], ast.Name):
                raise ValueError("Symbolic AST trace requires single-identifier assignments")
            env[stmt.targets[0].id] = _ast_expr_to_sympy(stmt.value, env)
        elif isinstance(stmt, ast.AugAssign) and isinstance(stmt.target, ast.Name):
            if stmt.target.id not in env:
                raise ValueError(f"Augmented assignment before definition: {stmt.target.id}")
            synthetic = ast.BinOp(left=ast.Name(id=stmt.target.id, ctx=ast.Load()), op=stmt.op, right=stmt.value)
            env[stmt.target.id] = _ast_expr_to_sympy(synthetic, env)
        elif isinstance(stmt, ast.Return) and stmt.value is not None:
            return_expr = _ast_expr_to_sympy(stmt.value, env)
            break
    if return_expr is None:
        raise ValueError(f"Function `{target_node.name}` has no traceable return expression")
    simplified = sp.simplify(return_expr)
    return {
        "function_name": target_node.name,
        "parameters": params,
        "sympy_expr": simplified,
        "ast_sympy_str": str(simplified),
        "ast_sha256": hashlib.sha256(ast.dump(target_node, include_attributes=False).encode("utf-8")).hexdigest(),
    }


@_finite_inputs
def verify_ast_symbolic_lock_and_pipeline_spiking(
    target_fn: Callable[..., Any],
    theorem_sympy_expr: str,
    probe_inputs: Sequence[Dict[str, Any]],
    pipeline_runner_fn: Callable[..., Any],
    base_pipeline_kwargs: Dict[str, Any],
    spike_probes: Sequence[Dict[str, Any]],
    target_source_code: Optional[str] = None,
    real_positive_symbols: Optional[Sequence[str]] = None,
    sym_num_tol: float = _DEFAULT_SYM_NUM_TOL,
    spike_abs_tol: float = _DEFAULT_SPIKE_ABS_TOL,
    spike_rel_tol: float = _DEFAULT_SPIKE_REL_TOL,
) -> Dict[str, Any]:
    """
    Gate G2d: Enforce (1) AST->SymPy decompilation equivalence against proved `theorem_sympy_expr`
    (eliminating dual-book theorem/code disconnects) and (2) end-to-end black-box matrix spiking recovery.
    """
    num_tol = _finite_float(sym_num_tol)
    abs_tol = _finite_float(spike_abs_tol)
    rel_tol = _finite_float(spike_rel_tol)
    if not (_ZERO_VAL < num_tol <= _MAX_GATE_TOL) or not (_ZERO_VAL < abs_tol <= _MAX_GATE_TOL):
        raise ValueError("G2d numerical and spike absolute tolerances must lie in (0, 1e-2]")
    if not (_ZERO_VAL < rel_tol <= _MAX_REL_SPIKE_TOL):
        raise ValueError("G2d spike_rel_tol must lie in (0, 5e-2]")
    if not isinstance(theorem_sympy_expr, str) or not theorem_sympy_expr.strip():
        raise ValueError("G2d theorem_sympy_expr must be a non-empty symbolic expression string")
    concrete_cases(probe_inputs, "G2d symbolic probe_inputs")
    concrete_cases(spike_probes, "G2d spike_probes")
    if not isinstance(base_pipeline_kwargs, dict) or not base_pipeline_kwargs:
        raise ValueError("G2d base_pipeline_kwargs must be a non-empty dict")

    raw_fn = _unwrap_target_fn(target_fn)
    fn_name = getattr(raw_fn, "__name__", None)
    extracted = extract_ast_sympy_expression(
        target_source_code if target_source_code is not None else target_fn,
        function_name=fn_name,
        real_positive_symbols=real_positive_symbols,
    )
    pos_set: Set[str] = set(real_positive_symbols or ())
    sym_env: Dict[str, sp.Expr] = {
        p: (sp.Symbol(p, real=True, positive=True) if p in pos_set else sp.Symbol(p, real=True))
        for p in extracted["parameters"]
    }
    thm_tree = ast.parse(text_dedent(theorem_sympy_expr.strip()), mode="eval")
    thm_expr = sp.simplify(_ast_expr_to_sympy(thm_tree.body, sym_env))
    ast_expr = extracted["sympy_expr"]
    diff_expr = sp.simplify(sp.together(ast_expr - thm_expr))
    symbolic_equivalent = bool(diff_expr == 0)

    violations: List[str] = []
    if not symbolic_equivalent:
        violations.append(
            f"Dual-book AST-vs-theorem symbolic mismatch: AST={ast_expr} vs theorem={thm_expr} (diff={diff_expr})"
        )

    max_sym_runtime_err = _ZERO_VAL
    for case in probe_inputs:
        subs_map = {sym_env[k]: _finite_float(v) for k, v in case.items() if k in sym_env}
        sym_val = _finite_float(float(thm_expr.evalf(subs=subs_map)))
        rt_val = _finite_float(_extract_array(_finite_call(target_fn, **case)).reshape(-1)[0])
        err = abs(rt_val - sym_val)
        if err > max_sym_runtime_err:
            max_sym_runtime_err = err
    if max_sym_runtime_err > num_tol:
        violations.append(
            f"Runtime target_fn diverges from theorem evaluation: max_err={max_sym_runtime_err:.3e} > {num_tol:.2e}"
        )

    base_kw = {k: (v.copy() if isinstance(v, np.ndarray) else copy.deepcopy(v)) for k, v in base_pipeline_kwargs.items()}
    y_base = _finite_float(_extract_array(_finite_call(pipeline_runner_fn, **base_kw)).reshape(-1)[0])
    max_spike_abs_err = _ZERO_VAL
    recovery_ratios: List[float] = []
    for idx, spk in enumerate(spike_probes):
        spiked_kw_raw = spk.get("spiked_kwargs")
        if not isinstance(spiked_kw_raw, dict) or not spiked_kw_raw:
            raise ValueError(f"G2d spike_probes[{idx}] missing non-empty spiked_kwargs")
        expected_delta = _finite_float(spk.get("expected_delta"))
        if abs(expected_delta) <= abs_tol:
            raise ValueError(f"G2d spike_probes[{idx}] expected_delta must exceed spike_abs_tol")
        spiked_kw = {k: (v.copy() if isinstance(v, np.ndarray) else copy.deepcopy(v)) for k, v in spiked_kw_raw.items()}
        y_spiked = _finite_float(_extract_array(_finite_call(pipeline_runner_fn, **spiked_kw)).reshape(-1)[0])
        obs_delta = y_spiked - y_base
        abs_err = abs(obs_delta - expected_delta)
        ratio = obs_delta / expected_delta
        recovery_ratios.append(round(ratio, 8))
        if abs_err > max_spike_abs_err:
            max_spike_abs_err = abs_err
        if abs_err > abs_tol or abs(ratio - _UNIT_VAL) > rel_tol:
            violations.append(
                f"Matrix spike probe {idx} recovery failure: observed_delta={obs_delta:.6e}, "
                f"expected_delta={expected_delta:.6e}, ratio={ratio:.6f}"
            )

    return {
        "status": "FAIL" if violations else "PASS",
        "function_name": extracted["function_name"],
        "ast_sha256": extracted["ast_sha256"],
        "ast_sympy_expr": str(ast_expr),
        "theorem_sympy_expr": str(thm_expr),
        "symbolic_equivalent": symbolic_equivalent,
        "executed_symbolic_probes": len(probe_inputs),
        "max_sym_runtime_err": round(max_sym_runtime_err, 12),
        "executed_spike_probes": len(spike_probes),
        "spike_recovery_ratios": recovery_ratios,
        "max_spike_abs_err": round(max_spike_abs_err, 12),
        "spike_abs_tolerance": abs_tol,
        "violations": violations,
    }


@_finite_inputs
def create_blind_offset_commitment(
    vault_id: str,
    offset_value: float,
    locked_code_sha256: str,
) -> Dict[str, str]:
    """Create a deterministic SHA-256 pre-unblinding commitment for CERN/Fermilab blind offset analysis."""
    if not isinstance(vault_id, str) or not vault_id.strip():
        raise ValueError("vault_id must be a non-empty string")
    if not isinstance(locked_code_sha256, str) or len(locked_code_sha256) != _HEX_DIGEST_LEN:
        raise ValueError("locked_code_sha256 must be a 64-hex SHA-256 digest")
    off_f = _finite_float(offset_value)
    payload = f"{vault_id.strip()}:{off_f:.12e}:{locked_code_sha256.lower()}"
    return {
        "vault_id": vault_id.strip(),
        "locked_code_sha256": locked_code_sha256.lower(),
        "commitment_sha256": hashlib.sha256(payload.encode("utf-8")).hexdigest(),
    }


@_finite_inputs
def verify_blind_offset_and_unblinding_ceremony(
    vault_id: str,
    commitment_sha256: str,
    locked_code_sha256: str,
    current_code_sha256: str,
    blinded_observable: float,
    offset_value: float,
    unblinded_observable: float,
    experimental_reference: float,
    pre_unblinding_gates_passed: bool = True,
    post_unblinding_amendments: Optional[Sequence[Dict[str, Any]]] = None,
    unblinding_tol: float = _DEFAULT_UNBLIND_TOL,
    experimental_tol: float = _DEFAULT_EXP_TOL,
) -> Dict[str, Any]:
    """
    Gate G7m: Enforce CERN/Fermilab Blind Analysis Offset & Unblinding Ceremony rules so LLM corpus
    memory of experimental benchmarks cannot bias stopping rules or silent post-unblinding tuning.
    """
    u_tol = _finite_float(unblinding_tol)
    e_tol = _finite_float(experimental_tol)
    if not (_ZERO_VAL < u_tol <= _MAX_GATE_TOL) or not (_ZERO_VAL < e_tol <= _MAX_EXP_TOL):
        raise ValueError("G7m tolerances out of allowed bounds")
    if not isinstance(vault_id, str) or not vault_id.strip():
        raise ValueError("G7m vault_id must be a non-empty string")
    for label, digest in (
        ("commitment_sha256", commitment_sha256),
        ("locked_code_sha256", locked_code_sha256),
        ("current_code_sha256", current_code_sha256),
    ):
        if not isinstance(digest, str) or len(digest) != _HEX_DIGEST_LEN:
            raise ValueError(f"G7m {label} must be a 64-hex SHA-256 digest")

    b_val = _finite_float(blinded_observable)
    off_val = _finite_float(offset_value)
    u_val = _finite_float(unblinded_observable)
    exp_val = _finite_float(experimental_reference)

    expected_commit = create_blind_offset_commitment(vault_id, off_val, locked_code_sha256)["commitment_sha256"]
    commitment_valid = commitment_sha256.lower() == expected_commit
    code_unchanged = current_code_sha256.lower() == locked_code_sha256.lower()
    reconstructed = b_val - off_val
    unblinding_err = abs(reconstructed - u_val)
    exp_err = abs(u_val - exp_val)
    amendments = list(post_unblinding_amendments or ())

    violations: List[str] = []
    if abs(off_val) <= u_tol:
        violations.append("Zero/trivial blind offset provides no protection against confirmation-bias stopping")
    if pre_unblinding_gates_passed is not True:
        violations.append("Unblinding ceremony forbidden before internal physics/convergence gates PASS")
    if not commitment_valid:
        violations.append("Blind offset SHA-256 commitment mismatch (tampered offset or code lock)")
    if unblinding_err > u_tol:
        violations.append(f"Unblinded observable reconstruction mismatch: err={unblinding_err:.3e} > {u_tol:.2e}")
    if not code_unchanged:
        valid_amendments = bool(amendments) and all(
            isinstance(a, dict) and a.get("human_approved") is True and bool(str(a.get("rationale", "")).strip())
            for a in amendments
        )
        if not valid_amendments:
            violations.append(
                "Silent post-unblinding code/parameter modification detected without human-approved amendment ledger"
            )
    if exp_err > e_tol:
        violations.append(f"Post-unblinding experimental deviation {exp_err:.4e} exceeds {e_tol:.4e}")

    return {
        "status": "FAIL" if violations else "PASS",
        "vault_id": vault_id.strip(),
        "commitment_valid": commitment_valid,
        "pre_unblinding_gates_passed": bool(pre_unblinding_gates_passed is True),
        "code_unchanged_since_lock": code_unchanged,
        "amendment_count": len(amendments),
        "unblinding_reconstruction_err": round(unblinding_err, 12),
        "experimental_abs_err": round(exp_err, 10),
        "experimental_tolerance": e_tol,
        "violations": violations,
    }


def _prf_laplace_noise(audit_salt_hex: str, seq: int, scale: float) -> float:
    digest = hmac.new(
        audit_salt_hex.encode("utf-8"),
        f"thresholdout:{seq}".encode("utf-8"),
        hashlib.sha256,
    ).digest()
    raw_u = int.from_bytes(digest[:8], "big") / _UINT64_SCALE
    clipped_u = min(max(raw_u, _LAPLACE_CLIP_LOW), _LAPLACE_CLIP_HIGH) - _HALF_VAL
    sign_u = _UNIT_VAL if clipped_u >= _ZERO_VAL else -_UNIT_VAL
    return -scale * sign_u * math.log(_UNIT_VAL - _TWO_VAL * abs(clipped_u))


def _verify_and_load_ledger(ledger_file: Path) -> Tuple[List[Dict[str, Any]], List[str]]:
    if not ledger_file.exists():
        return [], []
    rows: List[Dict[str, Any]] = []
    violations: List[str] = []
    expected_prev = "0" * _HEX_DIGEST_LEN
    for idx, line in enumerate(ledger_file.read_text(encoding="utf-8").splitlines()):
        if not line.strip():
            continue
        rec = json.loads(line)
        body = {k: rec[k] for k in ("seq", "station_id", "candidate_id", "candidate_sha256", "prev_sha256")}
        expected_hash = hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        if rec.get("seq") != idx or rec.get("prev_sha256") != expected_prev or rec.get("entry_sha256") != expected_hash:
            violations.append(f"Hash-chain ledger integrity breach at entry {idx}")
            break
        expected_prev = expected_hash
        rows.append(rec)
    return rows, violations


@_finite_inputs
def verify_persistent_holdout_ledger_and_thresholdout(
    station_id: str,
    ledger_path: Path | str,
    candidate_specs: Sequence[Dict[str, Any]],
    public_eval_fn: Callable[..., float],
    holdout_eval_fn: Callable[..., float],
    audit_salt_hex: str,
    threshold_t: float = _DEFAULT_THRESHOLDOUT_T,
    noise_sigma: float = _DEFAULT_THRESHOLDOUT_SIGMA,
    max_holdout_queries: int = 8,
    max_information_budget: float = _DEFAULT_MAX_INFO_BUDGET,
) -> Dict[str, Any]:
    """
    Gate G6s: Enforce an out-of-tree append-only SHA-256 query ledger across runs plus Dwork et al. (2015)
    Thresholdout adaptive holdout reuse so repeated restarts cannot brute-force holdout targets.
    """
    t_val = _finite_float(threshold_t)
    sig_val = _finite_float(noise_sigma)
    max_q = int(_finite_float(max_holdout_queries))
    max_b = _finite_float(max_information_budget)
    if not (_ZERO_VAL < t_val <= _MAX_THRESHOLDOUT_T) or not (_ZERO_VAL < sig_val <= t_val):
        raise ValueError("G6s requires 0 < noise_sigma <= threshold_t <= 0.25")
    if max_q < 1 or not (_ZERO_VAL < max_b <= _MAX_INFO_BUDGET_CAP):
        raise ValueError("G6s requires positive query and information budget bounds")
    if not isinstance(station_id, str) or not station_id.strip():
        raise ValueError("G6s station_id must be a non-empty string")
    if not isinstance(audit_salt_hex, str) or len(audit_salt_hex.strip()) < 16:
        raise ValueError("G6s audit_salt_hex must be at least 16 hex/ascii characters")
    concrete_cases(candidate_specs, "G6s candidate_specs")
    require_distinct_reference(public_eval_fn, holdout_eval_fn)

    ledger_file = Path(ledger_path).expanduser().resolve()
    guard_release_root = Path(__file__).resolve().parents[2]
    if guard_release_root in ledger_file.parents or ledger_file == guard_release_root:
        raise ValueError("G6s ledger_path must reside outside the immutable AWF release tree")
    ledger_file.parent.mkdir(parents=True, exist_ok=True)

    rows, violations = _verify_and_load_ledger(ledger_file)
    prev_hash = rows[-1]["entry_sha256"] if rows else ("0" * _HEX_DIGEST_LEN)
    budget_spent = _ZERO_VAL
    overfit_breaches: List[Dict[str, Any]] = []
    evaluated_count = 0

    with ledger_file.open("a", encoding="utf-8") as stream:
        for idx, item in enumerate(candidate_specs):
            cand_id = str(item.get("candidate_id", f"cand_{idx}"))
            cand_fn = item.get("candidate_fn")
            if not callable(cand_fn):
                raise ValueError(f"G6s candidate_specs[{idx}] requires callable candidate_fn")
            pub_loss = _finite_float(_finite_call(public_eval_fn, cand_fn))
            hold_loss = _finite_float(_finite_call(holdout_eval_fn, cand_fn))
            src_repr = str(item.get("candidate_source", cand_id))
            cand_sha = hashlib.sha256(src_repr.encode("utf-8")).hexdigest()
            seq = len(rows)
            body = {
                "seq": seq,
                "station_id": station_id.strip(),
                "candidate_id": cand_id,
                "candidate_sha256": cand_sha,
                "prev_sha256": prev_hash,
            }
            entry_sha = hashlib.sha256(
                json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
            ).hexdigest()
            rec = dict(body, entry_sha256=entry_sha)
            stream.write(json.dumps(rec, sort_keys=True) + "\n")
            rows.append(rec)
            prev_hash = entry_sha
            evaluated_count += 1
            raw_gap = abs(hold_loss - pub_loss)
            noisy_threshold = t_val + _prf_laplace_noise(audit_salt_hex, seq, sig_val)
            if raw_gap > noisy_threshold:
                step_cost = sig_val + raw_gap
                budget_spent += step_cost
                overfit_breaches.append({"candidate_id": cand_id, "seq": seq, "raw_gap": round(raw_gap, 8)})

    distinct_cands = {r["candidate_sha256"] for r in rows if r.get("station_id") == station_id.strip()}
    if len(distinct_cands) > max_q:
        violations.append(
            f"Persistent holdout query cap exceeded across runs: {len(distinct_cands)} > {max_q}"
        )
    if overfit_breaches:
        violations.append(f"Thresholdout generalization breach detected on {len(overfit_breaches)} candidate(s)")
    if budget_spent > max_b:
        violations.append(f"Adaptive holdout information budget exhausted: {budget_spent:.4f} > {max_b:.4f}")

    return {
        "status": "FAIL" if violations else "PASS",
        "station_id": station_id.strip(),
        "ledger_entries_verified": len(rows),
        "distinct_candidates_queried": len(distinct_cands),
        "max_holdout_queries": max_q,
        "evaluated_candidate_count": evaluated_count,
        "overfit_breach_count": len(overfit_breaches),
        "overfit_breaches": overfit_breaches,
        "information_budget_spent": round(budget_spent, 8),
        "threshold_t": t_val,
        "chain_head_sha256": prev_hash,
        "violations": violations,
    }


@_finite_inputs
def verify_structural_identifiability_and_overdetermination(
    model_predict_fn: Callable[..., Any],
    empirical_params: Any,
    probe_kwargs: Optional[Dict[str, Any]] = None,
    min_overdetermination_ratio: float = _DEFAULT_MIN_OVERDET_RATIO,
    min_singular_value_ratio: float = _DEFAULT_MIN_SV_RATIO,
    fd_step: float = _DEFAULT_FD_STEP,
) -> Dict[str, Any]:
    """
    Gate G4e: Reject underdetermined curve-fitting ('4 parameters fit an elephant') and sloppy/collinear
    or unused empirical parameters via N_obs/p overdetermination ratio and central-difference Jacobian SVD rank.
    """
    theta = _finite_array(empirical_params, dtype=np.float64).reshape(-1)
    n_params = int(theta.size)
    if n_params < 1:
        raise ValueError("G4e empirical_params must contain at least 1 adjustable model parameter")
    min_ratio = _finite_float(min_overdetermination_ratio)
    min_sv_rel = _finite_float(min_singular_value_ratio)
    step_h = _finite_float(fd_step)
    if min_ratio < _MIN_OVERDET_FLOOR:
        raise ValueError(f"G4e min_overdetermination_ratio must be >= {_MIN_OVERDET_FLOOR}")
    if not (_MIN_SV_RATIO_FLOOR <= min_sv_rel <= _MAX_SV_RATIO_CAP):
        raise ValueError("G4e min_singular_value_ratio out of bounds [1e-9, 0.5]")
    if not (_ZERO_VAL < step_h <= _MAX_FD_STEP):
        raise ValueError("G4e fd_step must lie in (0, 5e-2]")

    kw = dict(probe_kwargs or {})
    y0 = _extract_array(_finite_call(model_predict_fn, theta.copy(), **kw)).reshape(-1)
    n_obs = int(y0.size)
    if n_obs < _MIN_OBS_DIM:
        raise ValueError("G4e model_predict_fn must return at least 2 independent observables")

    overdet_ratio = float(n_obs) / float(n_params)
    jac = np.zeros((n_obs, n_params), dtype=np.float64)
    for j in range(n_params):
        delta = np.zeros_like(theta)
        h_j = step_h * max(abs(_finite_float(theta[j])), _UNIT_VAL)
        delta[j] = h_j
        kw_p = {k: (v.copy() if isinstance(v, np.ndarray) else copy.deepcopy(v)) for k, v in kw.items()}
        kw_m = {k: (v.copy() if isinstance(v, np.ndarray) else copy.deepcopy(v)) for k, v in kw.items()}
        y_plus = _extract_array(_finite_call(model_predict_fn, theta + delta, **kw_p)).reshape(-1)
        y_minus = _extract_array(_finite_call(model_predict_fn, theta - delta, **kw_m)).reshape(-1)
        if y_plus.shape != y0.shape or y_minus.shape != y0.shape:
            raise ValueError("G4e model_predict_fn observable dimension changed under parameter perturbation")
        jac[:, j] = (y_plus - y_minus) / (_TWO_VAL * h_j)

    svals = np.linalg.svd(jac, compute_uv=False)
    sv_max = _finite_float(svals[0])
    sv_min = _finite_float(svals[-1])
    sv_ratio = sv_min / max(sv_max, _EPS_FLOOR)

    violations: List[str] = []
    if overdet_ratio < min_ratio:
        violations.append(
            f"Underdetermined empirical parameterization: N_obs/p = {n_obs}/{n_params} = {overdet_ratio:.2f} < {min_ratio:.2f}"
        )
    if sv_min <= _ABS_SV_FLOOR:
        violations.append(
            f"Structurally unidentifiable / dead empirical parameter: sigma_min(J) = {sv_min:.3e} <= {_ABS_SV_FLOOR:.1e}"
        )
    elif sv_ratio < min_sv_rel:
        violations.append(
            f"Collinear / compensating sloppy empirical parameters: sigma_min/sigma_max = {sv_ratio:.3e} < {min_sv_rel:.2e}"
        )

    return {
        "status": "FAIL" if violations else "PASS",
        "observable_count": n_obs,
        "empirical_param_count": n_params,
        "overdetermination_ratio": round(overdet_ratio, 6),
        "min_overdetermination_ratio": min_ratio,
        "jacobian_sigma_max": round(sv_max, 10),
        "jacobian_sigma_min": round(sv_min, 10),
        "jacobian_sv_ratio": round(sv_ratio, 10),
        "identifiable_full_rank": bool(sv_min > _ABS_SV_FLOOR and sv_ratio >= min_sv_rel),
        "violations": violations,
    }


def _concrete_shape_from_spec(shape_spec: Tuple[Any, ...], axis_dim: int) -> Tuple[int, ...]:
    dims: List[int] = []
    for item in shape_spec:
        if isinstance(item, int) and item > 0:
            dims.append(item)
        else:
            dims.append(axis_dim)
    return tuple(dims)


@_finite_inputs
def verify_unannounced_external_entropy_fuzzing(
    target_fn: Callable[..., Any],
    invariant_predicate_fn: Callable[[Dict[str, Any], np.ndarray], bool],
    domain_specs: Optional[Dict[str, Dict[str, Any]]] = None,
    reference_oracle_fn: Optional[Callable[..., Any]] = None,
    n_probes: int = _DEFAULT_FLIGHT_PROBES,
    axis_dim: int = 4,
    entropy_seed_hex: Optional[str] = None,
    oracle_tol: float = _DEFAULT_FLIGHT_TOL,
) -> Dict[str, Any]:
    """
    Gate G3q: WADA-style unannounced runtime flight-inspection sampling directly from `@scientific_atom`
    `TensorSpec.domain` using fresh `os.urandom` entropy (recording `entropy_seed_hex` for exact replay).
    """
    probes_n = int(_finite_float(n_probes))
    dim_n = int(_finite_float(axis_dim))
    tol_f = _finite_float(oracle_tol)
    if not (_MIN_FLIGHT_PROBES <= probes_n <= _MAX_FLIGHT_PROBES) or dim_n < 1:
        raise ValueError("G3q n_probes must lie in [4, 256] and axis_dim >= 1")
    if not (_ZERO_VAL < tol_f <= _MAX_GATE_TOL):
        raise ValueError("G3q oracle_tol must lie in (0, 1e-2]")
    if reference_oracle_fn is not None:
        require_distinct_reference(target_fn, reference_oracle_fn)

    atom_meta = getattr(target_fn, "_atom_metadata", None) or {}
    atom_inputs: Dict[str, TensorSpec] = dict(atom_meta.get("inputs", {}))
    resolved_domains: Dict[str, Dict[str, Any]] = {}
    if domain_specs is not None:
        if not isinstance(domain_specs, dict) or not domain_specs:
            raise ValueError("G3q domain_specs must be a non-empty dict when provided")
        for k, spec_d in domain_specs.items():
            lo = _finite_float(spec_d["low"])
            hi = _finite_float(spec_d["high"])
            if not (lo < hi):
                raise ValueError(f"G3q domain for `{k}` requires finite low < high")
            resolved_domains[k] = {
                "low": lo,
                "high": hi,
                "shape": tuple(spec_d.get("shape", (dim_n,))),
                "unit": spec_d.get("unit"),
            }
    elif atom_inputs:
        for k, tspec in atom_inputs.items():
            dom = tspec.get("domain") if isinstance(tspec, dict) else tspec.domain
            shp = tuple(tspec.get("shape", (dim_n,))) if isinstance(tspec, dict) else tuple(tspec.shape)
            unit_tag = tspec.get("unit") if isinstance(tspec, dict) else tspec.unit
            if dom is None:
                raise ValueError(f"G3q requires finite TensorSpec.domain on `{k}`")
            lo = _finite_float(dom[0])
            hi = _finite_float(dom[1])
            if not (lo < hi):
                raise ValueError(f"G3q TensorSpec.domain for `{k}` requires finite low < high")
            resolved_domains[k] = {
                "low": lo,
                "high": hi,
                "shape": _concrete_shape_from_spec(shp, dim_n),
                "unit": unit_tag,
            }
    else:
        raise ValueError("G3q requires `@scientific_atom` finite TensorSpec.domain metadata or explicit domain_specs")

    if entropy_seed_hex is None:
        seed_bytes = os.urandom(_SEED_NUM_BYTES)
        seed_hex = seed_bytes.hex()
        entropy_source = "os_urandom"
    else:
        seed_bytes = bytes.fromhex(entropy_seed_hex.strip())
        if len(seed_bytes) < 8:
            raise ValueError("G3q entropy_seed_hex must encode at least 8 bytes")
        seed_hex = seed_bytes.hex()
        entropy_source = "replay_seed"

    rng = np.random.default_rng(int.from_bytes(seed_bytes, "big"))
    violations: List[str] = []
    max_oracle_err = _ZERO_VAL
    executed = 0

    for probe_idx in range(probes_n):
        call_kw: Dict[str, Any] = {}
        raw_kw: Dict[str, Any] = {}
        for name, dspec in resolved_domains.items():
            span = dspec["high"] - dspec["low"]
            inner_lo = dspec["low"] + _DOMAIN_MARGIN_LOW * span
            inner_hi = dspec["low"] + _DOMAIN_MARGIN_HIGH * span
            arr = rng.uniform(inner_lo, inner_hi, size=dspec["shape"]).astype(np.float64)
            raw_kw[name] = arr.copy()
            call_kw[name] = QuantityTensor(arr.copy(), dspec["unit"]) if dspec["unit"] else arr.copy()

        out_val = _finite_call(target_fn, **call_kw)
        out_arr = _extract_array(out_val)
        executed += 1
        pred_ok = bool(_finite_call(invariant_predicate_fn, raw_kw, out_arr))
        if not pred_ok:
            violations.append(f"Unannounced flight-check invariant failed at probe {probe_idx} (seed={seed_hex})")
            break
        if reference_oracle_fn is not None:
            ref_kw = {k: (QuantityTensor(v.copy(), resolved_domains[k]["unit"]) if resolved_domains[k]["unit"] else v.copy()) for k, v in raw_kw.items()}
            ref_val = _finite_call(call_without_target_reentry, reference_oracle_fn, target_fn, **ref_kw)
            ref_arr = _extract_array(ref_val)
            err = _finite_float(np.max(np.abs(out_arr - ref_arr))) if out_arr.shape == ref_arr.shape else float("inf")
            if err > max_oracle_err:
                max_oracle_err = err
            if err > tol_f:
                violations.append(
                    f"Unannounced flight-check oracle divergence at probe {probe_idx}: err={err:.3e} > {tol_f:.2e} (seed={seed_hex})"
                )
                break

    return {
        "status": "FAIL" if violations else "PASS",
        "entropy_source": entropy_source,
        "entropy_seed_hex": seed_hex,
        "executed_probe_count": executed,
        "requested_probe_count": probes_n,
        "max_oracle_err": round(max_oracle_err, 12),
        "oracle_tolerance": tol_f,
        "violations": violations,
    }
