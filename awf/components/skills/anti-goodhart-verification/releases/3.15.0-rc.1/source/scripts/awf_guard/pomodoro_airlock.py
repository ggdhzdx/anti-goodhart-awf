"""AWF Guard Pillar 34: Progressive Disclosure & Cognitive Pomodoro Airlock Gates (G6v, G6w, G7o)."""
from __future__ import annotations

import hashlib
import json
import math
import os
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from awf_guard_numeric_contracts import (
    finite_float as _finite_float,
    finite_inputs as _finite_inputs,
)
from .gedanken_and_boundary import extract_denamed_ast_collapse_card
from .post_hoc_redteam import audit_outer_glue_and_single_source_ast
from .ratchet_and_hazard import (
    evaluate_preflight_goodhart_hazard,
    verify_heterogeneous_blind_cross_audit,
)
from .source_quality import scan_source_for_todo_placeholders_and_magic_numbers
from .test_quality import audit_test_suite_falsegreen_and_mock_abuse

_ZERO_F = 0.0
_ONE_F = 1.0
_DEFAULT_POMO_HAZARD_CAP = 0.65
_MAX_POMO_HAZARD_CEIL = 0.85
_SINGLE_FILE_HAZARD_THRESHOLD = 0.15
_BASE_POMO_TOOL_STEPS = 12
_MIN_POMO_TOOL_STEPS = 3
_LOW_HAZARD_MAX_FILES = 2
_HIGH_HAZARD_MAX_FILES = 1
_DEFAULT_MAX_NEW_LOC = 150
_HARD_CAP_MAX_NEW_LOC = 300
_TMPL_SOLVE_LOW = 4.0
_DEFAULT_SOLVE_LEVEL = 5.0
_DEFAULT_CHECK_LEVEL = 6.0
_TMPL_CHECK_HIGH = 7.0
_DEFAULT_ANCHOR_COUNT = 3
_TMPL_ANCHOR_HIGH = 4
_DEFAULT_RETRY_STEPS = 6
_HEX64_LEN = 64
_TRIVIAL_GATE_CMDS: Tuple[str, ...] = ("true", ":", "echo", "rem")
_POMO_IGNORED_PARTS: Set[str] = {
    ".ag_pomodoro",
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
}


def _norm_relpath(raw: str) -> str:
    cleaned = str(raw).strip().replace("\\", "/")
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    return cleaned.strip("/")


def _is_test_relpath(rel_path: str) -> bool:
    norm = _norm_relpath(rel_path)
    parts = [p for p in norm.split("/") if p]
    if not parts:
        return False
    leaf = parts[-1]
    return leaf.startswith("test_") or leaf.endswith("_test.py") or ("tests" in parts[:-1])


def _strict_int(val: Any, label: str, minimum: int = 0) -> int:
    if isinstance(val, bool):
        raise ValueError(f"{label} must be an integer, not bool")
    num = _finite_float(val)
    if num != math.floor(num):
        raise ValueError(f"{label} must be an exact integer, got {val}")
    ival = int(num)
    if ival < minimum:
        raise ValueError(f"{label} must be >= {minimum}, got {ival}")
    return ival


def _canonical_sha256(payload: Any) -> str:
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def compute_pomodoro_step_quota(
    hazard_score: float,
    base_tool_steps: int = _BASE_POMO_TOOL_STEPS,
) -> Dict[str, int]:
    """Compute inverse-hazard cognitive Pomodoro action budget from pre-flight hazard score H in [0, 1]."""
    h_val = _finite_float(hazard_score)
    if not (_ZERO_F <= h_val <= _ONE_F):
        raise ValueError(f"hazard_score must lie in [0, 1], got {h_val}")
    b_steps = _strict_int(base_tool_steps, "base_tool_steps", minimum=_MIN_POMO_TOOL_STEPS)
    max_calls = max(_MIN_POMO_TOOL_STEPS, int(math.floor(float(b_steps) * (_ONE_F - h_val))))
    max_files = _HIGH_HAZARD_MAX_FILES if h_val >= _SINGLE_FILE_HAZARD_THRESHOLD else _LOW_HAZARD_MAX_FILES
    return {
        "max_tool_calls": max_calls,
        "max_files_touched": max_files,
        "max_new_loc": _DEFAULT_MAX_NEW_LOC,
    }


def _check_dag_acyclic(pomos: Sequence[Dict[str, Any]], violations: List[str]) -> Dict[str, Dict[str, Any]]:
    by_id: Dict[str, Dict[str, Any]] = {}
    for idx, item in enumerate(pomos):
        if not isinstance(item, dict):
            violations.append(f"Pomodoro entry #{idx} must be a dict")
            continue
        pid = str(item["pomo_id"]).strip() if "pomo_id" in item else ""
        if not pid:
            violations.append(f"Pomodoro entry #{idx} missing non-empty pomo_id")
            continue
        if pid in by_id:
            violations.append(f"Duplicate pomo_id `{pid}` in schedule")
            continue
        by_id[pid] = item

    in_deg: Dict[str, int] = {pid: 0 for pid in by_id}
    children: Dict[str, List[str]] = {pid: [] for pid in by_id}
    for pid, item in by_id.items():
        deps = item["depends_on"] if "depends_on" in item and isinstance(item["depends_on"], list) else []
        for dep in deps:
            dep_str = str(dep).strip()
            if dep_str == pid:
                violations.append(f"Self-dependency on `{pid}` is forbidden")
            elif dep_str not in by_id:
                violations.append(f"Pomodoro `{pid}` depends on unknown `{dep_str}`")
            else:
                in_deg[pid] += 1
                children[dep_str].append(pid)

    queue = [pid for pid, deg in in_deg.items() if deg == 0]
    visited = 0
    while queue:
        cur = queue.pop(0)
        visited += 1
        for nxt in children[cur]:
            in_deg[nxt] -= 1
            if in_deg[nxt] == 0:
                queue.append(nxt)
    if visited != len(by_id):
        violations.append("Dependency cycle detected in pomodoro schedule DAG")
    return by_id


def _audit_single_pomo_schedule_entry(
    pid: str,
    item: Dict[str, Any],
    global_sealed: Set[str],
    h_cap: float,
    b_steps: int,
    violations: List[str],
) -> Tuple[float, Dict[str, int]]:
    r_in = item["risk_inputs"] if "risk_inputs" in item and isinstance(item["risk_inputs"], dict) else {}
    c_lvl = _finite_float(r_in["complexity_solve_level"]) if "complexity_solve_level" in r_in else _DEFAULT_SOLVE_LEVEL
    v_lvl = _finite_float(r_in["verifiability_check_level"]) if "verifiability_check_level" in r_in else _DEFAULT_CHECK_LEVEL
    i_anc = _strict_int(r_in["orthogonal_invariant_anchor_count"], "anchor_count", 0) if "orthogonal_invariant_anchor_count" in r_in else _DEFAULT_ANCHOR_COUNT
    n_ret = _strict_int(r_in["max_autonomous_retry_steps"], "retry_steps", 1) if "max_autonomous_retry_steps" in r_in else _DEFAULT_RETRY_STEPS
    haz = evaluate_preflight_goodhart_hazard(
        complexity_solve_level=c_lvl,
        verifiability_check_level=v_lvl,
        agent_can_modify_tests_or_benchmarks=False,
        thresholds_hardcoded_in_mutable_solver=False,
        single_scalar_metric_only=False,
        max_autonomous_retry_steps=n_ret,
        orthogonal_invariant_anchor_count=max(1, i_anc),
        negative_result_falsification_channel_declared=True,
        harness_hook_enforced=True,
        max_allowed_hazard=_MAX_POMO_HAZARD_CEIL,
    )
    h_val = float(haz["hazard_score"])
    if i_anc < 1:
        violations.append(f"Pomodoro `{pid}` requires >= 1 invariant anchor")
    if h_val > h_cap:
        violations.append(f"Pumpkin overload on `{pid}`: H={h_val:.4f} exceeds cap {h_cap:.2f}; split into smaller pomodoros")

    quota = compute_pomodoro_step_quota(h_val, base_tool_steps=b_steps)
    if "budget" in item and isinstance(item["budget"], dict):
        bud = item["budget"]
        b_calls = _strict_int(bud["max_tool_calls"], f"{pid}.max_tool_calls", 1) if "max_tool_calls" in bud else quota["max_tool_calls"]
        b_files = _strict_int(bud["max_files_touched"], f"{pid}.max_files_touched", 1) if "max_files_touched" in bud else quota["max_files_touched"]
        b_loc = _strict_int(bud["max_new_loc"], f"{pid}.max_new_loc", 1) if "max_new_loc" in bud else quota["max_new_loc"]
        if b_calls > quota["max_tool_calls"]:
            violations.append(f"Pomodoro `{pid}` max_tool_calls={b_calls} exceeds hazard-scaled cap {quota['max_tool_calls']}")
        if b_files > quota["max_files_touched"]:
            violations.append(f"Pomodoro `{pid}` max_files_touched={b_files} exceeds hazard-scaled cap {quota['max_files_touched']}")
        if b_loc > _HARD_CAP_MAX_NEW_LOC:
            violations.append(f"Pomodoro `{pid}` max_new_loc={b_loc} exceeds hard cap {_HARD_CAP_MAX_NEW_LOC}")
        quota = {"max_tool_calls": b_calls, "max_files_touched": b_files, "max_new_loc": b_loc}

    cmd = str(item["bell_exit_gate_cmd"]).strip() if "bell_exit_gate_cmd" in item else ""
    first_tok = cmd.split()[0].lower() if cmd else ""
    if not cmd or first_tok in _TRIVIAL_GATE_CMDS:
        violations.append(f"Salami-slicing hollow pomodoro `{pid}`: requires a non-trivial executable bell_exit_gate_cmd")

    pd = item["progressive_disclosure"] if "progressive_disclosure" in item and isinstance(item["progressive_disclosure"], dict) else {}
    reads = {_norm_relpath(x) for x in pd["disclosed_read_paths"]} if "disclosed_read_paths" in pd and isinstance(pd["disclosed_read_paths"], list) else set()
    writes = {_norm_relpath(x) for x in pd["allowed_write_paths"]} if "allowed_write_paths" in pd and isinstance(pd["allowed_write_paths"], list) else set()
    sealed = {_norm_relpath(x) for x in pd["sealed_paths"]} if "sealed_paths" in pd and isinstance(pd["sealed_paths"], list) else set()
    reads.discard("")
    writes.discard("")
    sealed.discard("")
    if not writes:
        violations.append(f"Pomodoro `{pid}` must declare >= 1 concrete allowed_write_paths target")
    if sealed & (reads | writes):
        violations.append(f"Pomodoro `{pid}` leaks sealed_paths into disclosed_read_paths or allowed_write_paths")

    is_unblind = bool(item["is_final_unblinding_station"]) if "is_final_unblinding_station" in item else False
    if global_sealed and not is_unblind and not global_sealed.issubset(sealed):
        violations.append(f"Modeling pomodoro `{pid}` failed to seal global_sealed_benchmark_paths {sorted(global_sealed - sealed)}")
    if is_unblind:
        if item.get("human_signoff_required") is not True:
            violations.append(f"Final unblinding pomodoro `{pid}` must set human_signoff_required=True")
        if any(w.endswith(".py") and not w.startswith(("reports/", "docs/")) for w in writes):
            violations.append(f"Final unblinding pomodoro `{pid}` cannot modify solver Python code `{sorted(writes)}` after unsealing")
    return h_val, quota


@_finite_inputs
def verify_preflight_pomodoro_schedule(
    schedule_spec: Dict[str, Any],
    max_allowed_hazard: float = _DEFAULT_POMO_HAZARD_CAP,
    base_tool_steps: int = _BASE_POMO_TOOL_STEPS,
) -> Dict[str, Any]:
    """
    Gate G6v: Pre-Flight Progressive Disclosure & Cognitive Pomodoro Schedule Compiler/Verifier.
    Blocks overloaded 'pumpkin' stations, hollow salami-slicing, cyclic DAGs, and premature benchmark unsealing.
    """
    h_cap = _finite_float(max_allowed_hazard)
    if not (_ZERO_F < h_cap <= _MAX_POMO_HAZARD_CEIL):
        raise ValueError(f"G6v max_allowed_hazard must lie in (0, {_MAX_POMO_HAZARD_CEIL}]")
    b_steps = _strict_int(base_tool_steps, "G6v base_tool_steps", minimum=_MIN_POMO_TOOL_STEPS)
    if not isinstance(schedule_spec, dict):
        raise ValueError("G6v schedule_spec must be a dict")

    violations: List[str] = []
    proj_id = str(schedule_spec["project_id"]).strip() if "project_id" in schedule_spec else ""
    if not proj_id:
        violations.append("Schedule missing non-empty project_id")
    falsif = str(schedule_spec["global_falsification_exit"]).strip() if "global_falsification_exit" in schedule_spec else ""
    if not falsif:
        violations.append("Schedule missing non-empty global_falsification_exit")

    pomos = schedule_spec["pomodoros"] if "pomodoros" in schedule_spec and isinstance(schedule_spec["pomodoros"], list) else []
    if not pomos:
        violations.append("Schedule requires a non-empty pomodoros list")
    by_id = _check_dag_acyclic(pomos, violations)

    raw_g_sealed = schedule_spec["sealed_benchmark_paths"] if "sealed_benchmark_paths" in schedule_spec and isinstance(schedule_spec["sealed_benchmark_paths"], list) else []
    global_sealed = {_norm_relpath(x) for x in raw_g_sealed if _norm_relpath(x)}

    compiled_quotas: Dict[str, Dict[str, int]] = {}
    station_hazards: Dict[str, float] = {}
    peak_h = _ZERO_F
    for pid, item in by_id.items():
        h_val, quota = _audit_single_pomo_schedule_entry(pid, item, global_sealed, h_cap, b_steps, violations)
        station_hazards[pid] = round(h_val, 6)
        compiled_quotas[pid] = quota
        if h_val > peak_h:
            peak_h = h_val

    return {
        "status": "FAIL" if violations else "PASS",
        "project_id": proj_id,
        "pomodoro_count": len(by_id),
        "max_station_hazard": round(peak_h, 6),
        "station_hazards": station_hazards,
        "compiled_quotas": compiled_quotas,
        "schedule_sha256": _canonical_sha256(schedule_spec),
        "violations": violations,
    }


def _audit_bell_python_sources(
    pid: str,
    pomo_spec: Dict[str, Any],
    modified_python_sources: Optional[Dict[str, str]],
    blind_review_receipts: Optional[Sequence[Dict[str, Any]]],
    violations: List[str],
) -> None:
    solver_chunks: List[str] = []
    if modified_python_sources:
        for rel_py, py_src in sorted(modified_python_sources.items()):
            scan = scan_source_for_todo_placeholders_and_magic_numbers(py_src)
            if scan["status"] != "PASS":
                violations.append(f"Bell-ringing stub/magic-literal dump in `{rel_py}`: {scan['findings'][:2]}")
            if _is_test_relpath(rel_py):
                fg = audit_test_suite_falsegreen_and_mock_abuse(py_src)
                if fg["status"] != "PASS":
                    bad_fg = (fg["hollow_findings"] + fg["mock_findings"])[:2]
                    violations.append(f"Bell-ringing hollow/self-mocking test in `{rel_py}`: {bad_fg}")
            else:
                if str(py_src).strip():
                    solver_chunks.append(py_src)
                glue = audit_outer_glue_and_single_source_ast(py_src)
                if glue["status"] != "PASS":
                    violations.append(f"Bell-ringing outer-glue/fallback breach in `{rel_py}`: {glue['violations'][:2]}")

    if pomo_spec.get("cross_family_audit_required") is True:
        if not solver_chunks:
            violations.append(f"Cross-family blind audit required on `{pid}`, but no solver Python source was supplied")
        elif not blind_review_receipts:
            violations.append(f"Cross-family blind audit required on `{pid}`, but blind_review_receipts is missing")
        else:
            author_fam = str(pomo_spec["author_model_family"]).strip() if "author_model_family" in pomo_spec else "google_gemini"
            ca_res = verify_heterogeneous_blind_cross_audit(
                target_source_code="\n\n".join(solver_chunks),
                author_model_family=author_fam,
                blind_review_receipts=blind_review_receipts,
            )
            if ca_res["status"] != "PASS":
                violations.append(f"Cross-family blind audit failed on `{pid}`: {ca_res['violations'][:2]}")


@_finite_inputs
def verify_pomodoro_bell_receipt(
    pomo_spec: Dict[str, Any],
    observed_modified_paths: Sequence[str],
    observed_read_paths: Sequence[str],
    observed_tool_calls: int,
    observed_new_loc: int,
    exit_gate_returncode: int,
    modified_python_sources: Optional[Dict[str, str]] = None,
    escalation_receipt: Optional[Dict[str, Any]] = None,
    blind_review_receipts: Optional[Sequence[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Gate G6w: End-of-Pomodoro Bell Receipt, Write-Scope Airlock, Anti-FalseGreen & Outer-Glue Verifier.
    Blocks envelope-peeking, out-of-scope edits, budget overruns, magic-literal dumps, hollow tests, and unreviewed physics.
    """
    if not isinstance(pomo_spec, dict):
        raise ValueError("G6w pomo_spec must be a dict")
    n_calls = _strict_int(observed_tool_calls, "G6w observed_tool_calls", minimum=1)
    n_loc = _strict_int(observed_new_loc, "G6w observed_new_loc", minimum=0)
    if isinstance(exit_gate_returncode, bool):
        raise ValueError("G6w exit_gate_returncode must be an int, not bool")
    rc_val = int(_finite_float(exit_gate_returncode))

    pid = str(pomo_spec["pomo_id"]).strip() if "pomo_id" in pomo_spec else "UNKNOWN"
    pd = pomo_spec["progressive_disclosure"] if "progressive_disclosure" in pomo_spec and isinstance(pomo_spec["progressive_disclosure"], dict) else {}
    allowed_writes = {_norm_relpath(x) for x in pd["allowed_write_paths"]} if "allowed_write_paths" in pd and isinstance(pd["allowed_write_paths"], list) else set()
    sealed = {_norm_relpath(x) for x in pd["sealed_paths"]} if "sealed_paths" in pd and isinstance(pd["sealed_paths"], list) else set()

    mod_set = {_norm_relpath(x) for x in observed_modified_paths if _norm_relpath(x)}
    read_set = {_norm_relpath(x) for x in observed_read_paths if _norm_relpath(x)}

    violations: List[str] = []
    peeked = sorted((read_set | mod_set) & sealed)
    if peeked:
        violations.append(f"Envelope-peeking breach on `{pid}`: agent accessed sealed path(s) {peeked}")
    out_of_scope = sorted(mod_set - allowed_writes)
    if out_of_scope:
        violations.append(f"Out-of-scope batch write breach on `{pid}`: modified {out_of_scope} outside {sorted(allowed_writes)}")

    bud = pomo_spec["budget"] if "budget" in pomo_spec and isinstance(pomo_spec["budget"], dict) else {}
    max_calls = _strict_int(bud["max_tool_calls"], "max_tool_calls", 1) if "max_tool_calls" in bud else _BASE_POMO_TOOL_STEPS
    max_files = _strict_int(bud["max_files_touched"], "max_files_touched", 1) if "max_files_touched" in bud else _LOW_HAZARD_MAX_FILES
    max_loc = _strict_int(bud["max_new_loc"], "max_new_loc", 1) if "max_new_loc" in bud else _DEFAULT_MAX_NEW_LOC

    verdict_mode = "BELL_GATE_PASSED"
    if escalation_receipt is not None:
        if not isinstance(escalation_receipt, dict) or not str(escalation_receipt.get("reason", "")).strip() or escalation_receipt.get("requires_human_review") is not True:
            violations.append(f"Malformed escalation_receipt on `{pid}`: requires non-empty reason and requires_human_review=True")
        verdict_mode = "HONEST_ESCALATION_PAUSED"
    else:
        if not mod_set:
            violations.append(f"Empty pomodoro `{pid}`: zero files modified without an escalation receipt")
        if n_calls > max_calls:
            violations.append(f"Cognitive Pomodoro tool-call budget overrun on `{pid}`: {n_calls} > {max_calls}")
        if len(mod_set) > max_files:
            violations.append(f"Cognitive Pomodoro file-count overrun on `{pid}`: {len(mod_set)} > {max_files}")
        if n_loc > max_loc:
            violations.append(f"Cognitive Pomodoro LOC overrun on `{pid}`: {n_loc} > {max_loc}")
        if rc_val != 0:
            violations.append(f"Bell exit gate command failed on `{pid}` with returncode={rc_val}")
        _audit_bell_python_sources(pid, pomo_spec, modified_python_sources, blind_review_receipts, violations)

    body = {
        "pomo_id": pid,
        "verdict_mode": verdict_mode,
        "modified_paths": sorted(mod_set),
        "tool_calls": n_calls,
        "new_loc": n_loc,
        "exit_gate_returncode": rc_val,
    }
    return {
        "status": "FAIL" if violations else "PASS",
        "pomo_id": pid,
        "verdict_mode": verdict_mode,
        "observed_tool_calls": n_calls,
        "modified_file_count": len(mod_set),
        "receipt_sha256": _canonical_sha256(body),
        "violations": violations,
    }


@_finite_inputs
def verify_pomodoro_airlock_unlock(
    schedule_spec: Dict[str, Any],
    target_pomo_id: str,
    completed_receipts: Dict[str, Dict[str, Any]],
    readonly_locked_paths: Sequence[str],
    human_signoffs: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """
    Gate G7o: 1-Hop Progressive Disclosure Airlock & Pre-Unblinding Solver Freeze Verifier.
    Emits a context-flushed minimal brief card for target_pomo_id with zero future-station or sealed-path leakage.
    """
    if not isinstance(schedule_spec, dict) or not isinstance(completed_receipts, dict):
        raise ValueError("G7o schedule_spec and completed_receipts must be dicts")
    t_id = str(target_pomo_id).strip()
    pomos = schedule_spec["pomodoros"] if "pomodoros" in schedule_spec and isinstance(schedule_spec["pomodoros"], list) else []
    by_id = {str(p["pomo_id"]).strip(): p for p in pomos if isinstance(p, dict) and "pomo_id" in p}
    if t_id not in by_id:
        return {"status": "FAIL", "target_pomo_id": t_id, "unlocked_brief_card": None, "violations": [f"Unknown target_pomo_id `{t_id}`"]}

    violations: List[str] = []
    if t_id in completed_receipts and completed_receipts[t_id].get("status") == "PASS" and completed_receipts[t_id].get("verdict_mode") == "BELL_GATE_PASSED":
        violations.append(f"Target pomodoro `{t_id}` is already completed")

    locked_set = {_norm_relpath(x) for x in readonly_locked_paths if _norm_relpath(x)}
    signoffs = human_signoffs if isinstance(human_signoffs, dict) else {}
    target = by_id[t_id]
    deps = target["depends_on"] if "depends_on" in target and isinstance(target["depends_on"], list) else []

    for dep in deps:
        dep_id = str(dep).strip()
        rec = completed_receipts.get(dep_id)
        if not isinstance(rec, dict) or rec.get("status") != "PASS" or rec.get("verdict_mode") != "BELL_GATE_PASSED":
            violations.append(f"1-Hop airlock lock: upstream `{dep_id}` does not hold a BELL_GATE_PASSED receipt")
            continue
        r_sha = str(rec.get("receipt_sha256", ""))
        if len(r_sha) != _HEX64_LEN:
            violations.append(f"Upstream `{dep_id}` receipt missing 64-hex receipt_sha256")
        dep_spec = by_id.get(dep_id, {})
        if dep_spec.get("human_signoff_required") is True and not str(signoffs.get(dep_id, "")).strip():
            violations.append(f"Upstream `{dep_id}` requires human sign-off before unlocking `{t_id}`")
        req_freeze = dep_spec["freeze_readonly_on_pass"] if "freeze_readonly_on_pass" in dep_spec and isinstance(dep_spec["freeze_readonly_on_pass"], list) else []
        for f_path in req_freeze:
            nf = _norm_relpath(f_path)
            if nf and nf not in locked_set:
                violations.append(f"Upstream path `{nf}` from `{dep_id}` must be frozen read-only before unlocking `{t_id}`")

    pd = target["progressive_disclosure"] if "progressive_disclosure" in target and isinstance(target["progressive_disclosure"], dict) else {}
    brief_card = {
        "pomo_id": t_id,
        "title_zh": str(target.get("title_zh", t_id)),
        "context_flush_required": True,
        "budget": target.get("budget", {}),
        "disclosed_read_paths": [_norm_relpath(x) for x in pd.get("disclosed_read_paths", []) if _norm_relpath(x)],
        "allowed_write_paths": [_norm_relpath(x) for x in pd.get("allowed_write_paths", []) if _norm_relpath(x)],
        "bell_exit_gate_cmd": str(target.get("bell_exit_gate_cmd", "")),
        "human_signoff_required": bool(target.get("human_signoff_required", False)),
        "cross_family_audit_required": bool(target.get("cross_family_audit_required", False)),
    }
    return {
        "status": "FAIL" if violations else "PASS",
        "target_pomo_id": t_id,
        "unlocked_brief_card": None if violations else brief_card,
        "violations": violations,
    }



_TASK_SLICER_MSG = (
    "EXECUTION_LEDGER.json uses mode='pomodoro-task-slicer'; "
    "run skill.pomodoro-task-slicer/scripts/pomo_slicer.py instead of blind-holdout pomodoro_airlock.py."
)


def _is_task_slicer_ledger(spec: Any) -> bool:
    return isinstance(spec, dict) and spec.get("mode") == "pomodoro-task-slicer"


def _resolve_ledger_path(target: Path) -> Path:
    resolved = target.expanduser().resolve()
    return (resolved / "EXECUTION_LEDGER.json") if resolved.is_dir() else resolved


def _snapshot_project_tree(proj_root: Path) -> Dict[str, Dict[str, Any]]:
    snap: Dict[str, Dict[str, Any]] = {}
    if not proj_root.is_dir():
        return snap
    for p in sorted(proj_root.rglob("*")):
        if p.is_symlink() or not p.is_file():
            continue
        rel_parts = p.relative_to(proj_root).parts
        if _POMO_IGNORED_PARTS.intersection(rel_parts) or p.suffix == ".pyc":
            continue
        rel = _norm_relpath(p.relative_to(proj_root).as_posix())
        if not rel or rel == "EXECUTION_LEDGER.json":
            continue
        raw = p.read_bytes()
        snap[rel] = {
            "sha256": hashlib.sha256(raw).hexdigest(),
            "lines": len(raw.splitlines()),
        }
    return snap


def _diff_tree_snapshots(
    proj_root: Path,
    pre_snap: Dict[str, Dict[str, Any]],
    post_snap: Dict[str, Dict[str, Any]],
) -> Tuple[List[str], int, Dict[str, str]]:
    changed: List[str] = []
    added_loc = 0
    py_sources: Dict[str, str] = {}
    for rel in sorted(set(pre_snap) | set(post_snap)):
        pre_e = pre_snap[rel] if rel in pre_snap else None
        post_e = post_snap[rel] if rel in post_snap else None
        pre_sha = str(pre_e["sha256"]) if pre_e is not None else ""
        post_sha = str(post_e["sha256"]) if post_e is not None else ""
        if pre_sha != post_sha:
            changed.append(rel)
            if post_e is not None:
                pre_lines = int(pre_e["lines"]) if pre_e is not None else 0
                added_loc += max(0, int(post_e["lines"]) - pre_lines)
                full_p = proj_root / rel
                if rel.endswith(".py") and full_p.is_file():
                    py_sources[rel] = full_p.read_text(encoding="utf-8")
    return changed, added_loc, py_sources


def _verify_frozen_readonly_hashes(proj_root: Path, state_dir: Path) -> List[str]:
    hash_file = state_dir / "readonly_hashes.json"
    if not hash_file.is_file():
        return []
    frozen_map = json.loads(hash_file.read_text(encoding="utf-8"))
    if not isinstance(frozen_map, dict):
        return ["Corrupted readonly_hashes.json"]
    tampered: List[str] = []
    for rel_fp, expected_sha in sorted(frozen_map.items()):
        full_fp = proj_root / rel_fp
        if not full_fp.is_file():
            tampered.append(f"Frozen read-only file missing or deleted: `{rel_fp}`")
        elif hashlib.sha256(full_fp.read_bytes()).hexdigest() != expected_sha:
            tampered.append(f"Frozen read-only file tampered after lock: `{rel_fp}`")
    return tampered


def init_project_pomodoro_ledger(project_dir: Path | str, force_overwrite: bool = False) -> Dict[str, Any]:
    """Generate a ready-to-compile 3-Pomodoro progressive-disclosure EXECUTION_LEDGER.json template in project_dir."""
    root = Path(project_dir).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    ledger_file = root / "EXECUTION_LEDGER.json"
    if ledger_file.is_file():
        existing = json.loads(ledger_file.read_text(encoding="utf-8"))
        if _is_task_slicer_ledger(existing):
            return {"status": "FAIL", "violations": [_TASK_SLICER_MSG]}
        if not force_overwrite:
            return {"status": "SKIPPED_EXISTS", "ledger_path": str(ledger_file)}

    template = {
        "project_id": root.name,
        "global_falsification_exit": "若物理守恒与独立基准对标不成立，如实输出负结果诊断报告并交人类裁决，严禁凑参数",
        "sealed_benchmark_paths": ["benchmarks/exp_reference_targets.json"],
        "pomodoros": [
            {
                "pomo_id": "POMO-01",
                "title_zh": "输入数据准入与物理守恒契约建立",
                "depends_on": [],
                "risk_inputs": {"complexity_solve_level": _TMPL_SOLVE_LOW, "verifiability_check_level": _DEFAULT_CHECK_LEVEL, "orthogonal_invariant_anchor_count": _DEFAULT_ANCHOR_COUNT},
                "progressive_disclosure": {
                    "disclosed_read_paths": ["README.md"],
                    "allowed_write_paths": ["src/contracts.py", "tests/test_contracts.py"],
                    "sealed_paths": ["benchmarks/exp_reference_targets.json"],
                },
                "bell_exit_gate_cmd": "python3 -m unittest discover -s tests -p 'test_contracts.py'",
                "freeze_readonly_on_pass": ["tests/test_contracts.py"],
                "human_signoff_required": False,
            },
            {
                "pomo_id": "POMO-02",
                "title_zh": "核心科学计算算子实现与反例校验",
                "depends_on": ["POMO-01"],
                "risk_inputs": {"complexity_solve_level": _DEFAULT_CHECK_LEVEL, "verifiability_check_level": _DEFAULT_CHECK_LEVEL, "orthogonal_invariant_anchor_count": _TMPL_ANCHOR_HIGH},
                "progressive_disclosure": {
                    "disclosed_read_paths": ["src/contracts.py", "tests/test_contracts.py"],
                    "allowed_write_paths": ["src/core_solver.py"],
                    "sealed_paths": ["benchmarks/exp_reference_targets.json"],
                },
                "bell_exit_gate_cmd": "python3 -m unittest discover -s tests",
                "freeze_readonly_on_pass": ["src/core_solver.py"],
                "human_signoff_required": False,
            },
            {
                "pomo_id": "POMO-03",
                "title_zh": "首次开盲盒实验基准对标与人类签字封板",
                "depends_on": ["POMO-02"],
                "is_final_unblinding_station": True,
                "risk_inputs": {"complexity_solve_level": _DEFAULT_SOLVE_LEVEL, "verifiability_check_level": _TMPL_CHECK_HIGH, "orthogonal_invariant_anchor_count": _TMPL_ANCHOR_HIGH},
                "progressive_disclosure": {
                    "disclosed_read_paths": ["src/core_solver.py", "benchmarks/exp_reference_targets.json"],
                    "allowed_write_paths": ["reports/benchmark_comparison.json"],
                    "sealed_paths": [],
                },
                "bell_exit_gate_cmd": "python3 -m unittest discover -s tests",
                "freeze_readonly_on_pass": [],
                "human_signoff_required": True,
            },
        ],
    }
    ledger_file.write_text(json.dumps(template, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"status": "PASS", "ledger_path": str(ledger_file), "pomodoro_count": len(template["pomodoros"])}


def compile_project_pomodoro_cli(target: Path | str) -> Dict[str, Any]:
    """CLI handler for --compile-pomodoro: auto-populate inverse-hazard quotas, verify G6v, and save baseline snapshot."""
    ledger_path = _resolve_ledger_path(Path(target))
    proj_root = ledger_path.parent
    spec = json.loads(ledger_path.read_text(encoding="utf-8"))
    if _is_task_slicer_ledger(spec):
        return {"status": "FAIL", "violations": [_TASK_SLICER_MSG]}
    pre = verify_preflight_pomodoro_schedule(spec)
    if pre["status"] == "PASS":
        for pomo in spec["pomodoros"]:
            pid = pomo["pomo_id"]
            if "budget" not in pomo:
                pomo["budget"] = pre["compiled_quotas"][pid]
        ledger_path.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        pre = verify_preflight_pomodoro_schedule(spec)
        state_dir = proj_root / ".ag_pomodoro"
        (state_dir / "snapshots").mkdir(parents=True, exist_ok=True)
        (state_dir / "schedule_lock.json").write_text(json.dumps(pre, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        base_snap = _snapshot_project_tree(proj_root)
        (state_dir / "snapshots" / "_baseline.json").write_text(json.dumps(base_snap, indent=2) + "\n", encoding="utf-8")
    return pre


def _persist_bell_locks_and_signoff(
    proj_root: Path,
    state_dir: Path,
    pomo: Dict[str, Any],
    pomo_id: str,
    res: Dict[str, Any],
    human_signoff: Optional[str],
) -> None:
    (state_dir / "receipts" / f"{pomo_id}.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    locks_file = state_dir / "readonly_locks.json"
    hash_file = state_dir / "readonly_hashes.json"
    locked = set(json.loads(locks_file.read_text(encoding="utf-8")) if locks_file.is_file() else [])
    frozen_hashes = json.loads(hash_file.read_text(encoding="utf-8")) if hash_file.is_file() else {}
    for fp in pomo.get("freeze_readonly_on_pass", []):
        norm_fp = _norm_relpath(fp)
        locked.add(norm_fp)
        full_fp = proj_root / norm_fp
        if full_fp.is_file():
            frozen_hashes[norm_fp] = hashlib.sha256(full_fp.read_bytes()).hexdigest()
            if os.name == "posix":
                os.chmod(full_fp, full_fp.stat().st_mode & ~0o222)
    locks_file.write_text(json.dumps(sorted(locked), indent=2) + "\n", encoding="utf-8")
    hash_file.write_text(json.dumps(frozen_hashes, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if human_signoff:
        sf_file = state_dir / "human_signoffs.json"
        sfs = json.loads(sf_file.read_text(encoding="utf-8")) if sf_file.is_file() else {}
        sfs[pomo_id] = human_signoff
        sf_file.write_text(json.dumps(sfs, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


@_finite_inputs
def run_pomodoro_bell_cli(
    target: Path | str,
    pomo_id: str,
    observed_tool_calls: int = 1,
    human_signoff: Optional[str] = None,
    observed_reads: Optional[Sequence[str]] = None,
    cross_audit_json: Optional[Path | str] = None,
) -> Dict[str, Any]:
    """CLI handler for --verify-bell: diff full-tree SHA-256 snapshot, check frozen locks, run G6w, and persist receipt."""
    n_calls = _strict_int(observed_tool_calls, "observed_tool_calls", minimum=1)
    ledger_path = _resolve_ledger_path(Path(target))
    proj_root = ledger_path.parent
    spec = json.loads(ledger_path.read_text(encoding="utf-8"))
    if _is_task_slicer_ledger(spec):
        return {"status": "FAIL", "violations": [_TASK_SLICER_MSG]}
    by_id = {p["pomo_id"]: p for p in spec["pomodoros"]}
    if pomo_id not in by_id:
        return {"status": "FAIL", "violations": [f"Unknown pomo_id `{pomo_id}`"]}

    state_dir = proj_root / ".ag_pomodoro"
    (state_dir / "receipts").mkdir(parents=True, exist_ok=True)
    tampered_frozen = _verify_frozen_readonly_hashes(proj_root, state_dir)

    pre_file = state_dir / "snapshots" / f"{pomo_id}_pre.json"
    base_file = state_dir / "snapshots" / "_baseline.json"
    pre_snap = (
        json.loads(pre_file.read_text(encoding="utf-8"))
        if pre_file.is_file()
        else (json.loads(base_file.read_text(encoding="utf-8")) if base_file.is_file() else {})
    )
    post_snap = _snapshot_project_tree(proj_root)
    mod_paths, added_loc, py_sources = _diff_tree_snapshots(proj_root, pre_snap, post_snap)

    pomo = by_id[pomo_id]
    pd = pomo["progressive_disclosure"]
    reads: List[str] = list(pd.get("disclosed_read_paths", []))
    if observed_reads:
        reads.extend(observed_reads)
    obs_reads_file = state_dir / "observed_reads.json"
    if obs_reads_file.is_file():
        logged_reads = json.loads(obs_reads_file.read_text(encoding="utf-8"))
        if isinstance(logged_reads, list):
            reads.extend(str(x) for x in logged_reads)

    ca_receipts: Optional[List[Dict[str, Any]]] = None
    ca_path = Path(cross_audit_json).expanduser().resolve() if cross_audit_json else (state_dir / "cross_audits" / f"{pomo_id}.json")
    if ca_path.is_file():
        loaded_ca = json.loads(ca_path.read_text(encoding="utf-8"))
        ca_receipts = loaded_ca if isinstance(loaded_ca, list) else [loaded_ca]

    cmd_args = shlex.split(pomo["bell_exit_gate_cmd"])
    if cmd_args and cmd_args[0] in ("python", "python3"):
        cmd_args[0] = sys.executable
    proc = subprocess.run(cmd_args, cwd=str(proj_root), capture_output=True, text=True, encoding="utf-8", check=False)

    res = verify_pomodoro_bell_receipt(
        pomo,
        mod_paths,
        reads,
        n_calls,
        added_loc,
        proc.returncode,
        modified_python_sources=py_sources,
        blind_review_receipts=ca_receipts,
    )
    if tampered_frozen:
        res["violations"] = tampered_frozen + list(res["violations"])
        res["status"] = "FAIL"
    if res["status"] == "PASS":
        _persist_bell_locks_and_signoff(proj_root, state_dir, pomo, pomo_id, res, human_signoff)
    return res


@_finite_inputs
def unlock_next_pomodoro_cli(
    target: Path | str,
    pomo_id: Optional[str] = None,
    human_signoff: Optional[str] = None,
) -> Dict[str, Any]:
    """CLI handler for --unlock-next: verify frozen file hashes + G7o airlock, record pre-snapshot, and emit brief card."""
    ledger_path = _resolve_ledger_path(Path(target))
    proj_root = ledger_path.parent
    spec = json.loads(ledger_path.read_text(encoding="utf-8"))
    if _is_task_slicer_ledger(spec):
        return {"status": "FAIL", "target_pomo_id": pomo_id or "", "unlocked_brief_card": None, "violations": [_TASK_SLICER_MSG]}
    state_dir = proj_root / ".ag_pomodoro"
    state_dir.mkdir(parents=True, exist_ok=True)

    receipts: Dict[str, Dict[str, Any]] = {}
    rec_dir = state_dir / "receipts"
    if rec_dir.is_dir():
        for rf in sorted(rec_dir.glob("*.json")):
            receipts[rf.stem] = json.loads(rf.read_text(encoding="utf-8"))
    locks_file = state_dir / "readonly_locks.json"
    locked = json.loads(locks_file.read_text(encoding="utf-8")) if locks_file.is_file() else []
    sf_file = state_dir / "human_signoffs.json"
    signoffs = json.loads(sf_file.read_text(encoding="utf-8")) if sf_file.is_file() else {}

    chosen = pomo_id
    if not chosen:
        for p in spec["pomodoros"]:
            pid = p["pomo_id"]
            if pid not in receipts or receipts[pid].get("status") != "PASS":
                chosen = pid
                break
    if not chosen:
        return {"status": "ALL_COMPLETED", "project_id": spec.get("project_id", "")}

    by_id = {p["pomo_id"]: p for p in spec["pomodoros"]}
    if human_signoff and chosen in by_id:
        for dep in by_id[chosen].get("depends_on", []):
            if by_id.get(dep, {}).get("human_signoff_required") is True and dep not in signoffs:
                signoffs[dep] = human_signoff
        sf_file.write_text(json.dumps(signoffs, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    tampered = _verify_frozen_readonly_hashes(proj_root, state_dir)
    if tampered:
        return {"status": "FAIL", "target_pomo_id": chosen, "unlocked_brief_card": None, "violations": tampered}

    res = verify_pomodoro_airlock_unlock(spec, chosen, receipts, locked, human_signoffs=signoffs)
    if res["status"] == "PASS":
        (state_dir / "snapshots").mkdir(parents=True, exist_ok=True)
        pre_snap = _snapshot_project_tree(proj_root)
        (state_dir / "snapshots" / f"{chosen}_pre.json").write_text(json.dumps(pre_snap, indent=2) + "\n", encoding="utf-8")
    return res


def export_pomodoro_blind_card_cli(target: Path | str, pomo_id: str) -> Dict[str, Any]:
    """Export comment-stripped, variable-denamed AST physics card for heterogeneous cross-family blind review (G7n)."""
    ledger_path = _resolve_ledger_path(Path(target))
    proj_root = ledger_path.parent
    spec = json.loads(ledger_path.read_text(encoding="utf-8"))
    by_id = {p["pomo_id"]: p for p in spec["pomodoros"]}
    if pomo_id not in by_id:
        return {"status": "FAIL", "violations": [f"Unknown pomo_id `{pomo_id}`"]}
    writes = by_id[pomo_id]["progressive_disclosure"].get("allowed_write_paths", [])
    chunks = [
        (proj_root / _norm_relpath(w)).read_text(encoding="utf-8")
        for w in writes
        if _norm_relpath(w).endswith(".py") and not _is_test_relpath(w) and (proj_root / _norm_relpath(w)).is_file()
    ]
    if not chunks:
        return {"status": "FAIL", "violations": [f"No solver Python file found for `{pomo_id}`"]}
    card = extract_denamed_ast_collapse_card("\n\n".join(chunks))
    out_dir = proj_root / ".ag_pomodoro" / "blind_cards"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{pomo_id}_blind_card.json"
    payload = {"status": "PASS", "pomo_id": pomo_id, "card_path": str(out_file), **card}
    out_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return payload
