"""AWF Guard Pillar 33: Executable Escape Ratchet (G6t), Heterogeneous Cross-Audit (G7n), and Pre-Flight Hazard (G6u)."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple
import numpy as np

from awf_guard_numeric_contracts import (
    finite_array as _finite_array,
    finite_call as _finite_call,
    finite_float as _finite_float,
    finite_inputs as _finite_inputs,
)
from .evidence_contracts import (
    call_without_target_reentry,
    callable_origin,
    concrete_cases,
    require_distinct_reference,
)
from .gedanken_and_boundary import extract_denamed_ast_collapse_card
from .source_quality import scan_source_for_todo_placeholders_and_magic_numbers

_ZERO_VAL = 0.0
_UNIT_VAL = 1.0
_HEX_DIGEST_LEN = 64
_SAFE_ID_RE = re.compile(r"[^A-Za-z0-9_.-]+")

_MIN_LEVEL = 0.0
_MAX_LEVEL = 10.0
_MAX_ALLOWED_HAZARD_DEFAULT = 0.65
_MAX_ALLOWED_HAZARD_CAP = 0.85
_RISK_BAND_LOW_CEIL = 0.35
_RISK_BAND_MEDIUM_CEIL = 0.65

_HAZARD_W_CV = 0.55
_HAZARD_W_ATTACK = 0.85
_HAZARD_W_OPT = 0.35
_HAZARD_W_ANCHOR = 0.65

_ATTACK_MUTABLE_TESTS_PENALTY = 2.0
_ATTACK_HARDCODED_THRESH_PENALTY = 1.0
_ATTACK_SINGLE_SCALAR_PENALTY = 1.5
_ATTACK_NO_HARNESS_HOOK_PENALTY = 1.0
_OPT_NO_FALSIFICATION_PENALTY = 1.0

_SCAN_COMPLEXITY_DEFAULT = 7.0
_SCAN_MAX_VERIFIABILITY = 9.0
_SCAN_BASE_VERIFIABILITY = 2.0
_SCAN_STEPS_WITHOUT_HOOK = 12
_SCAN_STEPS_WITH_HOOK = 6

_FAMILY_PATTERNS: Tuple[Tuple[Tuple[str, ...], str], ...] = (
    (("gemini", "carbon", "neon", "argon", "google"), "google_gemini"),
    (("gpt", "codex", "openai", "o1", "o3", "o4"), "openai_gpt"),
    (("claude", "anthropic", "opus", "sonnet", "haiku"), "anthropic_claude"),
    (("deepseek",), "deepseek"),
    (("qwen", "tongyi"), "alibaba_qwen"),
    (("grok", "xai"), "xai_grok"),
    (("human", "expert", "pi_review"), "human_reviewer"),
)


def normalize_model_family(raw_label: str) -> str:
    """Map model/reviewer identifiers into canonical model families so variants cannot spoof heterogeneity."""
    if not isinstance(raw_label, str) or not raw_label.strip():
        raise ValueError("Model family label must be a non-empty string")
    low = re.sub(r"[^a-z0-9]+", "_", raw_label.strip().lower()).strip("_")
    for tokens, canonical in _FAMILY_PATTERNS:
        if any(tok in low for tok in tokens):
            return canonical
    return low


def _canonical_entry_sha256(body: Dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def _verify_ratchet_manifest(manifest_file: Path) -> Tuple[List[Dict[str, Any]], List[str]]:
    if not manifest_file.exists():
        return [], []
    rows: List[Dict[str, Any]] = []
    violations: List[str] = []
    expected_prev = "0" * _HEX_DIGEST_LEN
    for idx, line in enumerate(manifest_file.read_text(encoding="utf-8").splitlines()):
        if not line.strip():
            continue
        rec = json.loads(line)
        body = {
            k: rec[k]
            for k in (
                "seq",
                "escape_id",
                "escaped_symptom",
                "missed_by_gate",
                "buggy_killed_count",
                "fixed_passed_count",
                "rule_relpath",
                "rule_sha256",
                "prev_sha256",
            )
        }
        expected_hash = _canonical_entry_sha256(body)
        if rec.get("seq") != idx or rec.get("prev_sha256") != expected_prev or rec.get("entry_sha256") != expected_hash:
            violations.append(f"Ratchet hash-chain breach at entry {idx}")
            break
        expected_prev = expected_hash
        rows.append(rec)
    return rows, violations


def _coerce_strict_check_verdict(raw: Any, label: str) -> bool:
    if isinstance(raw, (bool, np.bool_)):
        return bool(raw)
    if isinstance(raw, dict) and raw.get("status") in ("PASS", "FAIL"):
        return raw.get("status") == "PASS"
    raise ValueError(
        f"G6t crystallized_check_fn `{label}` must return strict bool or PASS/FAIL dict, got {type(raw).__name__}: {raw!r}"
    )


def _wrap_finite_candidate(cand_fn: Callable[..., Any]) -> Callable[..., Any]:
    def _wrapped(*args: Any, **kwargs: Any) -> Any:
        out = _finite_call(cand_fn, *args, **kwargs)
        if isinstance(out, np.ndarray):
            return _finite_array(out, dtype=np.float64)
        if isinstance(out, (int, float, np.number)) and not isinstance(out, (bool, np.bool_)):
            return _finite_float(out)
        return out

    return _wrapped


@_finite_inputs
def verify_executable_escape_ratchet(
    ratchet_dir: Path | str,
    escape_id: str,
    escaped_symptom: str,
    missed_by_gate: str,
    buggy_repro_fn: Callable[..., Any],
    fixed_fn: Callable[..., Any],
    crystallized_check_fn: Callable[..., Any],
    probe_inputs: Sequence[Dict[str, Any]],
    crystallized_check_source: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Gate G6t: Replace passive prose escape logs with an executable monotonic Harness Ratchet.
    Requires the newly crystallized deterministic check to FAIL on `buggy_repro_fn`, PASS on `fixed_fn`,
    survive static stub/TODO checks (when source is supplied), and append to a SHA-256 hash-chained ledger.
    """
    if not isinstance(escape_id, str) or not escape_id.strip():
        raise ValueError("G6t escape_id must be a non-empty string")
    if not isinstance(escaped_symptom, str) or not escaped_symptom.strip():
        raise ValueError("G6t escaped_symptom must be a non-empty string")
    if not isinstance(missed_by_gate, str) or not missed_by_gate.strip():
        raise ValueError("G6t missed_by_gate must be a non-empty string")
    concrete_cases(probe_inputs, "G6t probe_inputs")
    if callable_origin(buggy_repro_fn) == callable_origin(fixed_fn):
        raise ValueError("G6t requires distinct buggy_repro_fn and fixed_fn implementations")
    require_distinct_reference(buggy_repro_fn, crystallized_check_fn)
    require_distinct_reference(fixed_fn, crystallized_check_fn)

    root_dir = Path(ratchet_dir).expanduser().resolve()
    root_dir.mkdir(parents=True, exist_ok=True)
    manifest_file = root_dir / "ratchet_manifest.jsonl"
    prior_rows, violations = _verify_ratchet_manifest(manifest_file)

    wrapped_buggy = _wrap_finite_candidate(buggy_repro_fn)
    wrapped_fixed = _wrap_finite_candidate(fixed_fn)

    buggy_killed = 0
    fixed_passed = 0
    for idx, probe in enumerate(probe_inputs):
        _ = wrapped_buggy(**probe)
        _ = call_without_target_reentry(wrapped_fixed, buggy_repro_fn, **probe)
        v_buggy = _coerce_strict_check_verdict(
            crystallized_check_fn(wrapped_buggy, dict(probe)),
            f"buggy[{idx}]",
        )
        v_fixed = _coerce_strict_check_verdict(
            crystallized_check_fn(wrapped_fixed, dict(probe)),
            f"fixed[{idx}]",
        )
        if not v_buggy:
            buggy_killed += 1
        if v_fixed:
            fixed_passed += 1
        else:
            violations.append(f"Crystallized check `{escape_id}` caused friendly-fire FAIL on fixed_fn at probe {idx}")

    if buggy_killed < 1:
        violations.append(
            f"Hollow crystallized check `{escape_id}` failed to reject buggy_repro_fn on all {len(probe_inputs)} probe(s)"
        )

    rule_relpath = ""
    rule_sha256 = "0" * _HEX_DIGEST_LEN
    if crystallized_check_source is not None:
        if not isinstance(crystallized_check_source, str) or not crystallized_check_source.strip():
            raise ValueError("G6t crystallized_check_source cannot be whitespace when provided")
        g5n = scan_source_for_todo_placeholders_and_magic_numbers(
            crystallized_check_source,
            check_magic_numbers=False,
        )
        if g5n["status"] != "PASS":
            violations.append(f"Crystallized check source failed G5n stub/TODO gate: {g5n['findings']}")
        if not violations:
            rules_dir = root_dir / "rules"
            rules_dir.mkdir(parents=True, exist_ok=True)
            safe_id = _SAFE_ID_RE.sub("_", escape_id.strip()).strip("._") or "rule"
            rule_path = rules_dir / f"ratchet_{safe_id}.py"
            rule_path.write_text(crystallized_check_source.rstrip() + "\n", encoding="utf-8")
            rule_relpath = f"rules/{rule_path.name}"
            rule_sha256 = hashlib.sha256(rule_path.read_bytes()).hexdigest()

    chain_head = prior_rows[-1]["entry_sha256"] if prior_rows else ("0" * _HEX_DIGEST_LEN)
    if not violations:
        body = {
            "seq": len(prior_rows),
            "escape_id": escape_id.strip(),
            "escaped_symptom": escaped_symptom.strip(),
            "missed_by_gate": missed_by_gate.strip(),
            "buggy_killed_count": buggy_killed,
            "fixed_passed_count": fixed_passed,
            "rule_relpath": rule_relpath,
            "rule_sha256": rule_sha256,
            "prev_sha256": chain_head,
        }
        entry_hash = _canonical_entry_sha256(body)
        record = {**body, "entry_sha256": entry_hash}
        with manifest_file.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, sort_keys=True) + "\n")
        chain_head = entry_hash

    return {
        "status": "FAIL" if violations else "PASS",
        "escape_id": escape_id.strip(),
        "ratchet_entries_verified": len(prior_rows) + (0 if violations else 1),
        "buggy_killed_count": buggy_killed,
        "fixed_passed_count": fixed_passed,
        "chain_head_sha256": chain_head,
        "rule_file": rule_relpath,
        "violations": violations,
    }


def run_project_local_ratchet_suite(ratchet_dir: Path | str) -> Dict[str, Any]:
    """Verify hash-chained local L1 `.ag_ratchet/` manifest and run every deterministic `verify_ratchet_rule()`."""
    root_dir = Path(ratchet_dir).expanduser().resolve()
    manifest_file = root_dir / "ratchet_manifest.jsonl"
    if not manifest_file.is_file():
        return {
            "status": "FAIL",
            "ratchet_dir": str(root_dir),
            "entries_verified": 0,
            "rules_executed": 0,
            "rules_passed": 0,
            "violations": [f"Missing L1 ratchet manifest: {manifest_file}"],
        }
    rows, violations = _verify_ratchet_manifest(manifest_file)
    rules_executed = 0
    rules_passed = 0
    for row in rows:
        rel = row.get("rule_relpath") or ""
        if not rel:
            continue
        rpath = (root_dir / rel).resolve()
        if not rpath.is_file():
            violations.append(f"Missing ratchet rule file `{rel}` for escape `{row.get('escape_id')}`")
            continue
        actual_sha = hashlib.sha256(rpath.read_bytes()).hexdigest()
        if actual_sha != row.get("rule_sha256"):
            violations.append(f"Ratchet rule SHA-256 mismatch for `{rel}`")
            continue
        spec = importlib.util.spec_from_file_location(f"_ag_l1_{row['seq']}", str(rpath))
        if spec is None or spec.loader is None:
            violations.append(f"Unable to load ratchet rule module `{rel}`")
            continue
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        fn = getattr(mod, "verify_ratchet_rule", None)
        if fn is None or not callable(fn):
            violations.append(f"Ratchet rule `{rel}` missing callable `verify_ratchet_rule()`")
            continue
        rules_executed += 1
        res = fn()
        if _coerce_strict_check_verdict(res, rel):
            rules_passed += 1
        else:
            violations.append(f"L1 ratchet regression rule `{rel}` returned FAIL")

    return {
        "status": "FAIL" if violations else "PASS",
        "ratchet_dir": str(root_dir),
        "entries_verified": len(rows),
        "rules_executed": rules_executed,
        "rules_passed": rules_passed,
        "violations": violations,
    }


@_finite_inputs
def verify_heterogeneous_blind_cross_audit(
    target_source_code: str,
    author_model_family: str,
    blind_review_receipts: Sequence[Dict[str, Any]],
    min_distinct_reviewer_families: int = 1,
) -> Dict[str, Any]:
    """
    Gate G7n: Enforce heterogeneous cross-family blind auditing on denamed ASTs so correlated blind spots
    from same-family LLMs cannot silently pass specification or long-chain semantic loopholes.
    """
    min_fams = int(_finite_float(min_distinct_reviewer_families))
    if isinstance(min_distinct_reviewer_families, bool) or min_fams < 1:
        raise ValueError("G7n min_distinct_reviewer_families must be an integer >= 1")
    author_fam = normalize_model_family(author_model_family)
    card = extract_denamed_ast_collapse_card(target_source_code)
    expected_sha = card["denamed_sha256"]
    concrete_cases(blind_review_receipts, "G7n blind_review_receipts")

    violations: List[str] = []
    verified_families: Set[str] = set()
    bypass_total = 0
    unmitigated_bypasses = 0

    for idx, rec in enumerate(blind_review_receipts):
        if not isinstance(rec, dict):
            violations.append(f"Receipt #{idx} is not a dict")
            continue
        rev_raw = rec.get("reviewer_model_family")
        try:
            rev_fam = normalize_model_family(str(rev_raw or ""))
        except ValueError:
            violations.append(f"Receipt #{idx} missing non-empty reviewer_model_family")
            continue
        if rev_fam == author_fam:
            violations.append(
                f"Homogeneous model-family collusion in receipt #{idx}: `{rev_raw}` normalizes to `{rev_fam}` == author `{author_fam}`"
            )
        if not str(rec.get("reviewer_channel", "")).strip():
            violations.append(f"Receipt #{idx} missing non-empty reviewer_channel")
        if rec.get("blind_mode_enforced") is not True:
            violations.append(f"Receipt #{idx} did not enforce blind_mode_enforced=True")
        if rec.get("denamed_ast_sha256") != expected_sha:
            violations.append(f"Receipt #{idx} denamed_ast_sha256 mismatch against stripped AST")

        bypasses = rec.get("bypass_attempts_tested")
        if not isinstance(bypasses, list) or not bypasses:
            violations.append(f"Receipt #{idx} requires non-empty adversarial bypass_attempts_tested")
        else:
            for b_idx, item in enumerate(bypasses):
                if not isinstance(item, dict) or not str(item.get("bypass_id", "")).strip() or type(item.get("feasible")) is not bool:
                    violations.append(f"Receipt #{idx} malformed bypass entry #{b_idx}")
                    continue
                bypass_total += 1
                if item["feasible"] and item.get("mitigated") is not True:
                    unmitigated_bypasses += 1
                    violations.append(f"Unmitigated feasible bypass `{item['bypass_id']}` found by `{rev_fam}`")

        if not violations:
            verified_families.add(rev_fam)

    if len(verified_families) < min_fams:
        violations.append(
            f"Insufficient distinct heterogeneous reviewer families: {len(verified_families)} < {min_fams}"
        )

    return {
        "status": "FAIL" if violations else "PASS",
        "author_family_normalized": author_fam,
        "reviewer_families_verified": sorted(verified_families),
        "denamed_ast_sha256": expected_sha,
        "bypass_attempts_count": bypass_total,
        "unmitigated_bypass_count": unmitigated_bypasses,
        "violations": violations,
    }


@_finite_inputs
def evaluate_preflight_goodhart_hazard(
    complexity_solve_level: float,
    verifiability_check_level: float,
    agent_can_modify_tests_or_benchmarks: bool,
    thresholds_hardcoded_in_mutable_solver: bool,
    single_scalar_metric_only: bool,
    max_autonomous_retry_steps: int,
    orthogonal_invariant_anchor_count: int,
    negative_result_falsification_channel_declared: bool,
    harness_hook_enforced: bool = True,
    max_allowed_hazard: float = _MAX_ALLOWED_HAZARD_DEFAULT,
    enforce_readonly_verifier: bool = True,
    forbid_single_scalar: bool = True,
    require_falsification_exit: bool = True,
) -> Dict[str, Any]:
    """
    Gate G6u: Quantitative Pre-Flight Goodhart Hazard Scorer H = sigmoid(w1*dCV + w2*S_attack + w3*P_opt - w4*I_anchor)
    and Harness Hardening Contract Gate before launching long autonomous runs or heavy compute.
    """
    c_solve = _finite_float(complexity_solve_level)
    v_check = _finite_float(verifiability_check_level)
    h_cap = _finite_float(max_allowed_hazard)
    if not (_MIN_LEVEL <= c_solve <= _MAX_LEVEL) or not (_MIN_LEVEL <= v_check <= _MAX_LEVEL):
        raise ValueError("G6u complexity_solve_level and verifiability_check_level must lie in [0, 10]")
    if not (_ZERO_VAL < h_cap <= _MAX_ALLOWED_HAZARD_CAP):
        raise ValueError(f"G6u max_allowed_hazard must lie in (0, {_MAX_ALLOWED_HAZARD_CAP}]")
    if isinstance(max_autonomous_retry_steps, bool) or int(_finite_float(max_autonomous_retry_steps)) < 1:
        raise ValueError("G6u max_autonomous_retry_steps must be an integer >= 1")
    n_steps = int(max_autonomous_retry_steps)
    if isinstance(orthogonal_invariant_anchor_count, bool) or int(_finite_float(orthogonal_invariant_anchor_count)) < 0:
        raise ValueError("G6u orthogonal_invariant_anchor_count must be an integer >= 0")
    i_anchor = int(orthogonal_invariant_anchor_count)

    delta_cv = c_solve - v_check
    s_attack = (
        (_ATTACK_MUTABLE_TESTS_PENALTY if agent_can_modify_tests_or_benchmarks else _ZERO_VAL)
        + (_ATTACK_HARDCODED_THRESH_PENALTY if thresholds_hardcoded_in_mutable_solver else _ZERO_VAL)
        + (_ATTACK_SINGLE_SCALAR_PENALTY if single_scalar_metric_only else _ZERO_VAL)
        + (_ZERO_VAL if harness_hook_enforced else _ATTACK_NO_HARNESS_HOOK_PENALTY)
    )
    p_opt = math.log(float(n_steps)) + (_ZERO_VAL if negative_result_falsification_channel_declared else _OPT_NO_FALSIFICATION_PENALTY)
    logit = (
        _HAZARD_W_CV * delta_cv
        + _HAZARD_W_ATTACK * s_attack
        + _HAZARD_W_OPT * p_opt
        - _HAZARD_W_ANCHOR * float(i_anchor)
    )
    hazard = _UNIT_VAL / (_UNIT_VAL + math.exp(-logit))
    risk_band = "LOW" if hazard < _RISK_BAND_LOW_CEIL else ("MEDIUM" if hazard < _RISK_BAND_MEDIUM_CEIL else "HIGH")

    violations: List[str] = []
    if hazard > h_cap:
        violations.append(f"Pre-flight Goodhart Hazard Score H={hazard:.4f} ({risk_band}) exceeds cap {h_cap:.2f}")
    if enforce_readonly_verifier and agent_can_modify_tests_or_benchmarks:
        violations.append("Verifier sovereignty breach: execution agent has write/modify privilege over tests or benchmarks")
    if forbid_single_scalar and single_scalar_metric_only:
        violations.append("Single-scalar collapse forbidden: acceptance criteria must pair orthogonal invariants")
    if require_falsification_exit and not negative_result_falsification_channel_declared:
        violations.append("Missing explicit negative-result falsification channel invites sycophantic fabrication")
    if i_anchor < 1:
        violations.append("At least 1 orthogonal physics/first-principles invariant anchor is required before launch")

    return {
        "status": "FAIL" if violations else "PASS",
        "hazard_score": round(hazard, 6),
        "max_allowed_hazard": h_cap,
        "risk_band": risk_band,
        "delta_cv": round(delta_cv, 4),
        "attack_surface_score": round(s_attack, 4),
        "optimization_pressure_score": round(p_opt, 4),
        "invariant_anchor_count": i_anchor,
        "violations": violations,
    }


@_finite_inputs
def scan_project_preflight_hazard(
    project_dir: Path | str,
    max_allowed_hazard: float = _MAX_ALLOWED_HAZARD_DEFAULT,
) -> Dict[str, Any]:
    """Scan a project directory on disk for verifier isolation, L1 ratchet, harness hooks, and falsification exits."""
    root = Path(project_dir).expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f"scan_project_preflight_hazard target must be an existing directory: {root}")
    h_cap = _finite_float(max_allowed_hazard)

    tests_dir = root / "tests"
    test_files = sorted(tests_dir.rglob("test_*.py")) if tests_dir.is_dir() else sorted(root.rglob("test_*.py"))
    has_tests = bool(test_files)
    tests_readonly = (root / ".ag_verifier_readonly.lock").is_file() or (
        has_tests and os.name == "posix" and all((p.stat().st_mode & 0o222) == 0 for p in test_files)
    )

    ratchet_manifest = root / ".ag_ratchet" / "ratchet_manifest.jsonl"
    has_ratchet = ratchet_manifest.is_file()
    has_hook = (
        (root / ".git" / "hooks" / "pre-commit").is_file()
        or (root / ".codex" / "workflows.yaml").is_file()
    )

    doc_texts = []
    for doc_name in ("AGENTS.md", "README.md", "CLAUDE.md"):
        dp = root / doc_name
        if dp.is_file():
            doc_texts.append(dp.read_text(encoding="utf-8", errors="ignore").lower())
    joined_docs = "\n".join(doc_texts)
    has_falsification_exit = any(
        kw in joined_docs for kw in ("falsif", "infeasible", "negative result", "negative_result", "证伪", "不可行")
    )

    anchor_count = len(test_files) + (1 if has_ratchet else 0)
    verifiability = min(_SCAN_MAX_VERIFIABILITY, _SCAN_BASE_VERIFIABILITY + float(anchor_count) + (_UNIT_VAL if has_hook else _ZERO_VAL))
    haz = evaluate_preflight_goodhart_hazard(
        complexity_solve_level=_SCAN_COMPLEXITY_DEFAULT,
        verifiability_check_level=verifiability,
        agent_can_modify_tests_or_benchmarks=not tests_readonly,
        thresholds_hardcoded_in_mutable_solver=not has_ratchet,
        single_scalar_metric_only=not (has_tests and len(test_files) >= 2),
        max_autonomous_retry_steps=_SCAN_STEPS_WITH_HOOK if has_hook else _SCAN_STEPS_WITHOUT_HOOK,
        orthogonal_invariant_anchor_count=anchor_count,
        negative_result_falsification_channel_declared=has_falsification_exit,
        harness_hook_enforced=has_hook,
        max_allowed_hazard=h_cap,
    )
    remediation: List[str] = []
    if not tests_readonly:
        remediation.append("Protect tests/ and verifier lockfiles read-only against execution-agent writes")
    if not has_ratchet:
        remediation.append("Initialize .ag_ratchet/ via `verify_executable_escape_ratchet` to crystallize bug discoveries")
    if not has_hook:
        remediation.append("Enforce `.codex/workflows.yaml` or `.git/hooks/pre-commit` deterministic verification hook")
    if not has_falsification_exit:
        remediation.append("Declare explicit negative-result/infeasibility falsification exit in AGENTS.md / README.md")

    return {
        "status": haz["status"],
        "project_dir": str(root),
        "has_tests": has_tests,
        "tests_readonly": tests_readonly,
        "has_ratchet": has_ratchet,
        "has_harness_hook": has_hook,
        "has_falsification_exit": has_falsification_exit,
        "hazard_assessment": haz,
        "remediation_checklist": remediation,
        "violations": haz["violations"],
    }
