"""AWF Guard Pillar 30: Transitive Glue Closure (G6r), Bottleneck-Cut & Hellmann-Feynman (G3p), Blind-AST 7-Operator Red-Team (G7k), and Irreducible-Boundary Evidence Triage (G7l)."""
from __future__ import annotations

import ast
import copy
import hashlib
import inspect
import io
import tokenize
from collections import deque
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple
import numpy as np

from awf_guard_numeric_contracts import (
    finite_array as _finite_array,
    finite_call as _finite_call,
    finite_float as _finite_float,
    finite_inputs as _finite_inputs,
)
from .ast_dataflow import _iter_func_body_no_nested
from .ast_utils import text_dedent
from .numeric_inputs import _extract_array
from .post_hoc_redteam import audit_outer_glue_and_single_source_ast

CANONICAL_7_GEDANKEN_OPERATORS: Tuple[str, ...] = (
    "OP1_intra_entity_inhomogeneity_and_bottleneck_split",
    "OP2_near_resonant_degeneracy_and_root_switching",
    "OP3_detailed_balance_reciprocity_cancellation",
    "OP4_quantum_classical_frequency_partition_double_count",
    "OP5_nodal_antisymmetric_destructive_interference",
    "OP6_non_interacting_spectator_and_clone_extensivity",
    "OP7_quenched_glass_vs_ergodic_fluctuation_timescale",
)

_DEFAULT_MAX_LINES = 35
_DEFAULT_MAX_OPS = 10
_DEFAULT_FAR_PERTURB_EV = 0.35
_DEFAULT_FD_STEP_EV = 1.0e-4
_DEFAULT_STITCH_TOL = 1.0e-7
_DEFAULT_CS_SLACK_TOL = 1.0e-7
_MAX_TOL = 1.0e-2
_MAX_FD_STEP = 5.0e-2
_MIN_DIM_CUT = 2
_UNIT_VAL = 1.0
_HALF_VAL = 0.5
_ZERO_VAL = 0.0
_FD_OFFSETS_WEIGHTS: Tuple[Tuple[float, float], ...] = ((-2.0, 1.0), (-1.0, -8.0), (1.0, 8.0), (2.0, -1.0))
_FD_DENOM_FACTOR = 12.0
_CUT_EXECUTION_COUNT = 6
_MIN_GEDANKEN_OPS = 4
_DEFAULT_MATERIALITY_TOL = 5.0e-3
_MAX_MATERIALITY_TOL = 1.0e-1
_DEFAULT_MIN_PRIOR_CONF = 0.65
_MIN_PRIOR_CONF_FLOOR = 0.55
_MIN_BRANCHES = 2
_EXCERPT_MAX_CHARS = 160
_VALID_RESOLUTION_MODES = frozenset({"corpus_evidence_prior", "explicit_human_escalation", "silent_default"})
_REDUCTION_CALLS = frozenset({"min", "max", "argmin", "argmax", "mean", "sum", "percentile", "quantile"})
_INDEX_MATH_CALLS = frozenset({"eigh", "eig", "eigvalsh", "svd", "solve", "linalg"})


def _strip_docstrings_inplace(node: ast.AST) -> ast.AST:
    for sub in ast.walk(node):
        if isinstance(sub, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = list(sub.body)
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
                sub.body = body[1:]
    return node


def _is_const_int_subscript(sub: ast.Subscript) -> bool:
    sl = sub.slice
    if isinstance(sl, ast.Constant) and isinstance(sl.value, int):
        return True
    if isinstance(sl, ast.Tuple):
        return any(isinstance(elt, ast.Constant) and isinstance(elt.value, int) for elt in sl.elts)
    return False


class _LocalDenamer(ast.NodeTransformer):
    def __init__(self, param_names: Set[str]) -> None:
        self.param_names = set(param_names)
        self.alias_map: Dict[str, str] = {}

    def visit_Name(self, node: ast.Name) -> ast.AST:
        if node.id in self.param_names or node.id in _REDUCTION_CALLS or node.id in _INDEX_MATH_CALLS:
            return node
        if node.id not in self.alias_map:
            self.alias_map[node.id] = f"v_{len(self.alias_map)}"
        return ast.copy_location(ast.Name(id=self.alias_map[node.id], ctx=node.ctx), node)


def extract_denamed_ast_collapse_card(source_code: str) -> Dict[str, Any]:
    """Strip prose/docstrings, dename local variables, and highlight reduction/root-index/threshold collapse points."""
    if not isinstance(source_code, str) or not source_code.strip():
        raise ValueError("source_code must be a non-empty Python source string")
    dedented = text_dedent(source_code)
    tokens = [tok for tok in tokenize.generate_tokens(io.StringIO(dedented).readline) if tok.type != tokenize.COMMENT]
    tree = _strip_docstrings_inplace(copy.deepcopy(ast.parse(tokenize.untokenize(tokens))))
    param_names: Set[str] = set()
    collapse_points: List[Dict[str, Any]] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            param_names.update(a.arg for a in (node.args.posonlyargs + node.args.args + node.args.kwonlyargs))
            for sub in _iter_func_body_no_nested(node):
                if isinstance(sub, ast.Subscript) and _is_const_int_subscript(sub):
                    collapse_points.append({"kind": "root_index_select", "expr": ast.unparse(sub)[:_EXCERPT_MAX_CHARS]})
                elif isinstance(sub, ast.Call):
                    cname = getattr(sub.func, "attr", None) or getattr(sub.func, "id", None) or ""
                    if cname in _REDUCTION_CALLS:
                        collapse_points.append({"kind": "unweighted_reduction", "call": cname, "expr": ast.unparse(sub)[:_EXCERPT_MAX_CHARS]})
                elif isinstance(sub, ast.If) and isinstance(sub.test, ast.Compare):
                    collapse_points.append({"kind": "hard_threshold_branch", "expr": ast.unparse(sub.test)[:_EXCERPT_MAX_CHARS]})
    denamed_src = ast.unparse(_LocalDenamer(param_names).visit(tree))
    return {
        "denamed_ast": denamed_src,
        "denamed_sha256": hashlib.sha256(denamed_src.encode("utf-8")).hexdigest(),
        "collapse_point_count": len(collapse_points),
        "collapse_points": collapse_points,
    }


def _candidate_import_paths(mod_name: str, base_dir: Path, project_root: Path, level: int) -> List[Path]:
    anchor = base_dir
    step_count = max(level - 1, 0)
    steps_done = 0
    while steps_done < step_count and anchor.parent != anchor:
        anchor = anchor.parent
        steps_done += 1
    parts = [p for p in mod_name.split(".") if p] if mod_name else []
    roots = [anchor] if level > 0 else [base_dir, project_root]
    out: List[Path] = []
    for rt in roots:
        if parts:
            mod_py = (rt.joinpath(*parts)).with_suffix(".py")
            pkg_init = rt.joinpath(*parts) / "__init__.py"
            for cand in (mod_py, pkg_init):
                if cand.is_file():
                    res = cand.resolve()
                    if project_root in res.parents or res == project_root:
                        out.append(res)
    return out


def _resolve_local_imports(file_path: Path, project_root: Path) -> List[Path]:
    tree = ast.parse(text_dedent(file_path.read_text(encoding="utf-8")))
    discovered: List[Path] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                discovered.extend(_candidate_import_paths(alias.name, file_path.parent, project_root, 0))
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            discovered.extend(_candidate_import_paths(mod, file_path.parent, project_root, node.level))
            for alias in node.names:
                sub_mod = f"{mod}.{alias.name}" if mod else alias.name
                discovered.extend(_candidate_import_paths(sub_mod, file_path.parent, project_root, node.level))
    return discovered


@_finite_inputs
def audit_transitive_import_closure_and_glue(
    entry_file_path: Path | str,
    project_root: Optional[Path | str] = None,
    max_unwrapped_physics_lines: int = _DEFAULT_MAX_LINES,
    max_unwrapped_math_ops: int = _DEFAULT_MAX_OPS,
) -> Dict[str, Any]:
    """
    Gate G6r: Traverse local Python import closure from `entry_file_path` under `project_root`
    and apply `G6q` (`audit_outer_glue_and_single_source_ast`) to every reachable module so dense
    spectral/physics helpers cannot hide inside imported non-atom scripts.
    """
    entry = Path(entry_file_path).expanduser().resolve()
    if not entry.is_file():
        raise ValueError(f"G6r entry_file_path must be an existing file: {entry}")
    root = Path(project_root).expanduser().resolve() if project_root is not None else entry.parent
    line_cap = int(_finite_float(max_unwrapped_physics_lines))
    op_cap = int(_finite_float(max_unwrapped_math_ops))
    if line_cap <= 0 or op_cap <= 0:
        raise ValueError("G6r caps must be positive integers")

    seen: Set[Path] = {entry}
    queue: deque[Path] = deque([entry])
    resolved_files: List[Path] = []
    while queue:
        cur = queue.popleft()
        resolved_files.append(cur)
        for nxt in _resolve_local_imports(cur, root):
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)

    unwrapped_all: List[Dict[str, Any]] = []
    gets_all: List[Dict[str, Any]] = []
    violations: List[str] = []
    for fpath in resolved_files:
        glue = audit_outer_glue_and_single_source_ast(
            fpath.read_text(encoding="utf-8"),
            max_unwrapped_physics_lines=line_cap,
            max_unwrapped_math_ops=op_cap,
        )
        for item in glue["unwrapped_physics_functions"]:
            rec = dict(item)
            rec["file"] = fpath.name
            unwrapped_all.append(rec)
        for item in glue["numeric_default_gets"]:
            rec = dict(item)
            rec["file"] = fpath.name
            gets_all.append(rec)
        if glue["status"] != "PASS":
            violations.extend(f"{fpath.name}: {msg}" for msg in glue["violations"])

    return {
        "status": "FAIL" if violations else "PASS",
        "resolved_module_count": len(resolved_files),
        "resolved_files": [p.name for p in resolved_files],
        "unwrapped_imported_functions": unwrapped_all,
        "transitive_numeric_gets": gets_all,
        "violations": violations,
    }


def _eval_energy_coupling(fn: Callable[..., Any], h_mat: np.ndarray, t_mat: np.ndarray) -> Tuple[float, float]:
    vec = _extract_array(_finite_call(fn, h_mat, t_mat)).reshape(-1)
    if len(vec) != _MIN_DIM_CUT:
        raise ValueError(f"G3p state_energy_and_coupling_fn must return 2 finite scalars (E, V), got {vec.shape}")
    return _finite_float(vec[0]), _finite_float(vec[1])


@_finite_inputs
def verify_bottleneck_cut_and_hellmann_feynman_support(
    state_energy_and_coupling_fn: Callable[[np.ndarray, np.ndarray], Tuple[float, float]],
    h_internal: Any,
    t_contact_ext: Any,
    contact_indices: Sequence[int],
    far_perturbation_ev: float = _DEFAULT_FAR_PERTURB_EV,
    fd_step_ev: float = _DEFAULT_FD_STEP_EV,
    stitch_tol: float = _DEFAULT_STITCH_TOL,
    cs_slack_tol: float = _DEFAULT_CS_SLACK_TOL,
) -> Dict[str, Any]:
    """
    Gate G3p: Domain-agnostic Bottleneck-Cut Zero-Product Law (`|dE/dH_far| * |V| == 0`) and
    continuous Hellmann-Feynman Cauchy-Schwarz coupling bound (`|V|^2 <= (dE/dmu_contact) * ||T_contact||_F^2`).
    """
    h_mat = _finite_array(h_internal, dtype=np.float64)
    t_mat = _finite_array(t_contact_ext, dtype=np.float64)
    if h_mat.ndim != _MIN_DIM_CUT or h_mat.shape[0] != h_mat.shape[1] or h_mat.shape[0] < _MIN_DIM_CUT:
        raise ValueError("G3p h_internal must be square (N>=2, N)")
    n_sites = h_mat.shape[0]
    if t_mat.ndim != _MIN_DIM_CUT or t_mat.shape[0] != n_sites or t_mat.shape[1] < 1:
        raise ValueError("G3p t_contact_ext must have shape (N, M>=1)")
    s_tol = _finite_float(stitch_tol)
    c_tol = _finite_float(cs_slack_tol)
    fd_h = _finite_float(fd_step_ev)
    far_de = _finite_float(far_perturbation_ev)
    if not (_ZERO_VAL < s_tol <= _MAX_TOL) or not (_ZERO_VAL < c_tol <= _MAX_TOL):
        raise ValueError("G3p tolerances must lie in (0, 1e-2]")
    if not (_ZERO_VAL < fd_h <= _MAX_FD_STEP) or abs(far_de) <= _MAX_TOL:
        raise ValueError("G3p perturbation steps must be finite, positive and non-degenerate")
    if float(np.max(np.abs(h_mat - h_mat.T))) > s_tol:
        raise ValueError("G3p h_internal must be symmetric/Hermitian")

    cont = sorted({int(i) for i in contact_indices})
    far = [i for i in range(n_sites) if i not in cont]
    if not cont or not far or cont[0] < 0 or cont[-1] >= n_sites:
        raise ValueError("G3p contact_indices must be a non-empty proper subset of [0, N)")
    if float(np.max(np.abs(t_mat[far]))) > s_tol:
        raise ValueError("G3p bare t_contact_ext must vanish on non-contacting far sites")

    p_far = np.zeros((n_sites, n_sites), dtype=np.float64)
    p_cont = np.zeros((n_sites, n_sites), dtype=np.float64)
    p_far[far, far] = _UNIT_VAL
    p_cont[cont, cont] = _UNIT_VAL

    h_cut = h_mat.copy()
    h_cut[np.ix_(far, cont)] = _ZERO_VAL
    h_cut[np.ix_(cont, far)] = _ZERO_VAL
    e_c0, v_c0 = _eval_energy_coupling(state_energy_and_coupling_fn, h_cut, t_mat)
    e_c1, _ = _eval_energy_coupling(state_energy_and_coupling_fn, h_cut - far_de * p_far, t_mat)
    stitch_prod = (abs(e_c1 - e_c0) / abs(far_de)) * abs(v_c0)

    _, v_base = _eval_energy_coupling(state_energy_and_coupling_fn, h_mat, t_mat)
    fd_sum = _ZERO_VAL
    for offset, coeff in _FD_OFFSETS_WEIGHTS:
        e_pt, _ = _eval_energy_coupling(state_energy_and_coupling_fn, h_mat + (offset * fd_h) * p_cont, t_mat)
        fd_sum += coeff * e_pt
    w_hf = fd_sum / (_FD_DENOM_FACTOR * fd_h)
    v_base_sq = v_base * v_base
    t_contact_sq = float(np.sum(t_mat[cont] ** _MIN_DIM_CUT))
    cs_rhs = max(w_hf, _ZERO_VAL) * t_contact_sq

    violations: List[str] = []
    if stitch_prod > s_tol:
        violations.append(f"Frankenstein state detected under bottleneck cut: |dE/dH_far|*|V|={stitch_prod:.3e} > {s_tol:.3e}")
    if w_hf < -c_tol or w_hf > _UNIT_VAL + c_tol:
        violations.append(f"Non-physical Hellmann-Feynman contact weight dE/dmu={w_hf:.6f} outside [0, 1]")
    if v_base_sq > cs_rhs + c_tol:
        violations.append(f"Cauchy-Schwarz coupling breach: |V|^2={v_base_sq:.6e} > w_HF*||T||^2={cs_rhs:.6e}")
    return {
        "status": "FAIL" if violations else "PASS",
        "executed_probe_count": _CUT_EXECUTION_COUNT,
        "cut_stitch_product": float(stitch_prod),
        "hf_contact_weight": float(w_hf),
        "v_base_sq": float(v_base_sq),
        "cauchy_schwarz_rhs": float(cs_rhs),
        "stitch_tolerance": float(s_tol),
        "cs_slack_tolerance": float(c_tol),
        "violations": violations,
    }


@_finite_inputs
def verify_blind_ast_gedanken_redteam(
    target_source_code: str,
    target_fn: Callable[..., Any],
    pathology_probes: Sequence[Dict[str, Any]],
    min_operators_covered: int = _MIN_GEDANKEN_OPS,
    blind_reviewer_receipt: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Gate G7k: Blind Denamed-AST Collapse-Point Extraction + Mandatory Traversal of 7 Physical
    Gedankenexperiment Operators requiring executable falsification of naive shortcuts.
    """
    card = extract_denamed_ast_collapse_card(target_source_code)
    min_ops = int(_finite_float(min_operators_covered))
    if not (_MIN_GEDANKEN_OPS <= min_ops <= len(CANONICAL_7_GEDANKEN_OPERATORS)):
        raise ValueError("G7k min_operators_covered must be in [4, 7]")
    probes = list(pathology_probes)
    if not probes:
        raise ValueError("G7k pathology_probes must be non-empty")

    violations: List[str] = []
    ops_seen: Set[str] = set()
    falsified_naive = 0
    primary_target_used = False
    for item in probes:
        op_id = str(item["operator_id"])
        pid = str(item["probe_id"])
        if op_id not in CANONICAL_7_GEDANKEN_OPERATORS:
            violations.append(f"unknown gedanken operator `{op_id}` in probe `{pid}`")
            continue
        probe_target = item["target_fn"] if "target_fn" in item else target_fn
        if probe_target is target_fn:
            primary_target_used = True
        naive_fn = item["naive_shortcut_fn"]
        pred_fn = item["invariant_predicate_fn"]
        kwargs = dict(item["pathology_kwargs"])
        if naive_fn is probe_target or naive_fn is target_fn:
            violations.append(f"probe `{pid}` collusively sets naive_shortcut_fn equal to target_fn")
            continue
        out_t = _extract_array(_finite_call(probe_target, **kwargs))
        out_n = _extract_array(_finite_call(naive_fn, **kwargs))
        pred_t = _extract_array(_finite_call(pred_fn, out_t)).reshape(-1)
        pred_n = _extract_array(_finite_call(pred_fn, out_n)).reshape(-1)
        if not bool(pred_t[0]):
            violations.append(f"target_fn failed physical invariant under `{op_id}` probe `{pid}`")
        if bool(pred_n[0]):
            violations.append(f"non-adversarial probe `{pid}` failed to falsify naive_shortcut_fn")
        else:
            falsified_naive += 1
        ops_seen.add(op_id)

    if not primary_target_used:
        violations.append("at least one pathology probe must exercise primary target_fn")

    if len(ops_seen) < min_ops:
        violations.append(f"insufficient gedanken operators verified: {len(ops_seen)} < {min_ops}")
    if card["collapse_point_count"] > 0 and CANONICAL_7_GEDANKEN_OPERATORS[0] not in ops_seen:
        violations.append("code has AST collapse point(s) but omitted OP1_intra_entity_inhomogeneity_and_bottleneck_split")
    if blind_reviewer_receipt is not None:
        if blind_reviewer_receipt.get("denamed_ast_sha256") != card["denamed_sha256"]:
            violations.append("blind_reviewer_receipt denamed_ast_sha256 mismatch")
        if not str(blind_reviewer_receipt.get("reviewer_channel", "")).strip():
            violations.append("blind_reviewer_receipt missing non-empty reviewer_channel")
        auth_fam_raw = blind_reviewer_receipt.get("author_model_family")
        rev_fam_raw = blind_reviewer_receipt.get("reviewer_model_family")
        if auth_fam_raw and rev_fam_raw:
            from .ratchet_and_hazard import normalize_model_family
            if normalize_model_family(str(auth_fam_raw)) == normalize_model_family(str(rev_fam_raw)):
                violations.append("blind_reviewer_receipt failed heterogeneous model-family check")

    return {
        "status": "FAIL" if violations else "PASS",
        "denamed_ast_sha256": card["denamed_sha256"],
        "collapse_point_count": card["collapse_point_count"],
        "operators_verified": sorted(ops_seen),
        "executed_probe_count": len(probes),
        "falsified_naive_count": falsified_naive,
        "violations": violations,
    }


def _score_corpus_evidence(
    branch_names: Sequence[str],
    corpus_documents: Optional[Dict[str, str]],
    branch_evidence_keywords: Optional[Dict[str, Sequence[str]]],
) -> Tuple[Dict[str, float], List[Dict[str, Any]]]:
    scores = {b: _ZERO_VAL for b in branch_names}
    citations: List[Dict[str, Any]] = []
    if corpus_documents and branch_evidence_keywords:
        for b in branch_names:
            kws = [str(k).lower() for k in branch_evidence_keywords[b]]
            for doc_name, content in sorted(corpus_documents.items()):
                for ln_no, line in enumerate(content.splitlines(), start=1):
                    low = line.lower()
                    for kw in kws:
                        if kw and kw in low:
                            scores[b] += _UNIT_VAL
                            citations.append({"branch": b, "doc": doc_name, "line": ln_no, "keyword": kw, "excerpt": line.strip()[:_EXCERPT_MAX_CHARS]})
                            break
    tot = sum(scores.values())
    if tot > _ZERO_VAL:
        posteriors = {b: round(scores[b] / tot, 4) for b in branch_names}
    else:
        uni = round(_UNIT_VAL / float(len(branch_names)), 4)
        posteriors = {b: uni for b in branch_names}
    return posteriors, citations


@_finite_inputs
def evaluate_irreducible_boundary_triage_and_evidence(
    boundary_id: str,
    candidate_branches: Dict[str, Callable[..., Any]],
    probe_inputs: Sequence[Dict[str, Any]],
    resolution_mode: str,
    selected_branch: str,
    materiality_tol: float = _DEFAULT_MATERIALITY_TOL,
    corpus_documents: Optional[Dict[str, str]] = None,
    branch_evidence_keywords: Optional[Dict[str, Sequence[str]]] = None,
    min_prior_confidence: float = _DEFAULT_MIN_PRIOR_CONF,
    human_decision_receipt: Optional[Dict[str, Any]] = None,
    branch_descriptions: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """
    Gate G7l: Detect irreducible physics/ensemble modeling boundaries where >= 2 consistent branches diverge
    by > `materiality_tol`, forbidding silent default choices and requiring either strong corpus-evidence
    precedent (`>= min_prior_confidence` with citations) or an explicit human escalation receipt.
    """
    if not isinstance(boundary_id, str) or not boundary_id.strip():
        raise ValueError("G7l boundary_id must be a non-empty string")
    if not isinstance(candidate_branches, dict) or len(candidate_branches) < _MIN_BRANCHES:
        raise ValueError("G7l requires at least 2 candidate_branches")
    if resolution_mode not in _VALID_RESOLUTION_MODES:
        raise ValueError(f"Invalid G7l resolution_mode: {resolution_mode}")
    if selected_branch not in candidate_branches:
        raise ValueError(f"G7l selected_branch `{selected_branch}` not in candidate_branches")
    mat_tol = _finite_float(materiality_tol)
    conf_floor = _finite_float(min_prior_confidence)
    if not (_ZERO_VAL < mat_tol <= _MAX_MATERIALITY_TOL) or not (_MIN_PRIOR_CONF_FLOOR <= conf_floor <= _UNIT_VAL):
        raise ValueError("G7l materiality_tol or min_prior_confidence out of allowed bounds")
    probes = list(probe_inputs)
    if not probes:
        raise ValueError("G7l requires at least 1 probe input")

    branch_names = sorted(candidate_branches.keys())
    branch_vecs: Dict[str, np.ndarray] = {}
    for b in branch_names:
        outs = [_extract_array(_finite_call(candidate_branches[b], **dict(kw))).reshape(-1) for kw in probes]
        branch_vecs[b] = np.concatenate(outs)
    max_div = _ZERO_VAL
    for i, bi in enumerate(branch_names):
        for bj in branch_names[i + 1 :]:
            max_div = max(max_div, float(np.linalg.norm(branch_vecs[bi] - branch_vecs[bj], ord=np.inf)))
    material = max_div > mat_tol
    posteriors, citations = _score_corpus_evidence(branch_names, corpus_documents, branch_evidence_keywords)
    best_branch = max(branch_names, key=lambda b: (posteriors[b], b))

    violations: List[str] = []
    if material:
        if resolution_mode == "silent_default":
            violations.append(f"silent unilateral branch choice forbidden on material irreducible boundary `{boundary_id}` (div={max_div:.4g})")
        elif resolution_mode == "corpus_evidence_prior":
            if not citations or posteriors[best_branch] < conf_floor or selected_branch != best_branch:
                violations.append(f"corpus evidence insufficient or inconsistent (best={best_branch}, p={posteriors[best_branch]} < {conf_floor}); must escalate to human")
        elif resolution_mode == "explicit_human_escalation":
            rec = human_decision_receipt or {}
            if rec.get("prompt_shown") is not True or rec.get("chosen_branch") != selected_branch or not str(rec.get("rationale", "")).strip():
                violations.append(f"explicit_human_escalation requires verified human_decision_receipt for `{boundary_id}`")

    desc_map = branch_descriptions or {}
    q_card = {
        "boundary_id": boundary_id,
        "max_branch_divergence": round(max_div, 6),
        "recommended_branch_from_corpus": best_branch,
        "recommended_posterior": posteriors[best_branch],
        "branch_options": [{"branch": b, "posterior": posteriors[b], "description": desc_map.get(b, b)} for b in branch_names],
    }
    return {
        "status": "FAIL" if violations else "PASS",
        "boundary_id": boundary_id,
        "material_boundary": material,
        "max_branch_divergence": float(max_div),
        "materiality_tolerance": float(mat_tol),
        "resolution_mode": resolution_mode,
        "selected_branch": selected_branch,
        "branch_posteriors": posteriors,
        "citation_count": len(citations),
        "citations": citations,
        "human_question_card": q_card,
        "violations": violations,
    }
