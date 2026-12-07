#!/usr/bin/env python3
"""
Pre-Writing Quantitative Reconciliation, Single-Strike Channel Circuit-Breaker &
Two-Round Convergence / Bounded Delta-Closeout Gates for AWF SciWord@1.0.0-rc.36
(skill.author-plain-mechanism-brief@1.0.0-rc.23).
"""

from __future__ import annotations

import math
from pathlib import Path
import re
from typing import Any

ZERO_INT = 0
ONE_INT = 1
TWO_INT = 2
MAX_FULL_AUDIT_ROUNDS = 2
MIN_ANCHOR_LEN = 3
MIN_DIAG_CHARS = 8
MAX_CLOSEOUT_CHANGED_BLOCKS = 12
MAX_APPROVED_NUMBER_FIXES = 4
MAX_CHAPTER_HEADING_CHARS = 60

ZERO_FLOAT = 0.0
ONE_FLOAT = 1.0
HUNDRED_PCT = 100.0
MMOL_TO_MOL_FACTOR = 1.0e-3
CM2_TO_M2 = 1.0e-4
UM_PER_M = 1.0e6
RT_298K_KCAL = 0.59248
EPS_DENOM = 1.0e-12
MAX_REL_TOL = 0.08
MAX_CLOSEOUT_CHAR_DELTA_RATIO = 0.08
MAX_CLOSEOUT_BLOCK_CHAR_RATIO = 0.25

VALID_FORMULA_KINDS: frozenset[str] = frozenset(
    {
        "reaction_diffusion_mu_um",
        "boltzmann_major_pct_298k",
        "linear_product",
    }
)
VALID_CHANNEL_STATUSES: frozenset[str] = frozenset(
    {
        "SUCCESS",
        "UPSTREAM_PRECOMMIT_300S_ABORT",
        "OUTER_SAFETY_REFUSAL",
        "CLI_TIMEOUT",
    }
)

TOP_SECTION_HEADING_RE = re.compile(r"^\d+\.\s+\S+")
NUMERIC_TOKEN_RE = re.compile(r"\d+(?:\.\d+)?")


def _evaluate_formula_kind(kind: str, inputs: dict[str, Any]) -> float:
    if kind == "reaction_diffusion_mu_um":
        d_cm2_s = float(inputs["d_cm2_s"])
        k_m_s = float(inputs["k_m_inv_s_inv"])
        c_bulk_m = float(inputs["c_bulk_m"])
        if d_cm2_s <= ZERO_FLOAT or k_m_s <= ZERO_FLOAT or c_bulk_m <= ZERO_FLOAT:
            raise ValueError("reaction_diffusion_mu_um inputs must all be positive.")
        return UM_PER_M * math.sqrt((d_cm2_s * CM2_TO_M2) / (k_m_s * c_bulk_m))
    if kind == "boltzmann_major_pct_298k":
        dg_kcal = float(inputs["delta_g_kcal_mol"])
        return HUNDRED_PCT / (ONE_FLOAT + math.exp(-dg_kcal / RT_298K_KCAL))
    factors = inputs.get("factors")
    if not isinstance(factors, list) or len(factors) < ONE_INT:
        raise ValueError("linear_product requires a non-empty 'factors' list.")
    prod = ONE_FLOAT
    for item in factors:
        prod *= float(item)
    return prod


def _verify_mass_yield_checks(checks: Any, doc_joined: str) -> int:
    if not isinstance(checks, list):
        raise ValueError("mass_yield_checks must be a list.")
    count = ZERO_INT
    for item in checks:
        if not isinstance(item, dict):
            raise ValueError("Each mass_yield_checks entry must be a dict.")
        cid = str(item.get("compound_id") or "").strip()
        anchor = str(item.get("doc_anchor") or "").strip()
        if len(cid) < ONE_INT or len(anchor) < MIN_ANCHOR_LEN or anchor not in doc_joined:
            raise ValueError(f"Mass check '{cid}' missing valid doc_anchor '{anchor}' in document.")
        mw = float(item["molecular_weight_g_mol"])
        mmol = float(item["scale_mmol"])
        y_frac = float(item["yield_fraction"])
        rep_g = float(item["reported_mass_g"])
        tol = float(item["rel_tol"])
        if mw <= ZERO_FLOAT or mmol <= ZERO_FLOAT or y_frac <= ZERO_FLOAT or (y_frac - ONE_FLOAT) > ZERO_FLOAT:
            raise ValueError(f"Mass check '{cid}' has out-of-range mw, mmol, or yield_fraction.")
        if rep_g <= ZERO_FLOAT or tol <= ZERO_FLOAT or (tol - MAX_REL_TOL) > ZERO_FLOAT:
            raise ValueError(f"Mass check '{cid}' has invalid reported_mass_g or rel_tol > {MAX_REL_TOL}.")
        exp_g = mw * mmol * y_frac * MMOL_TO_MOL_FACTOR
        rel_err = abs(exp_g - rep_g) / exp_g
        if (rel_err - tol) > ZERO_FLOAT:
            raise ValueError(
                f"Mass check '{cid}' stoichiometric mismatch: expected {exp_g:.3f} g vs reported {rep_g:.3f} g."
            )
        count += ONE_INT
    return count


def _verify_formula_checks(checks: Any, doc_joined: str) -> int:
    if not isinstance(checks, list):
        raise ValueError("formula_evaluation_checks must be a list.")
    count = ZERO_INT
    for item in checks:
        if not isinstance(item, dict):
            raise ValueError("Each formula_evaluation_checks entry must be a dict.")
        cid = str(item.get("check_id") or "").strip()
        kind = str(item.get("formula_kind") or "").strip()
        unit_s = str(item.get("unit_str") or "").strip()
        anchor = str(item.get("doc_anchor") or "").strip()
        inputs = item.get("inputs")
        if kind not in VALID_FORMULA_KINDS or not isinstance(inputs, dict):
            raise ValueError(f"Formula check '{cid}' invalid formula_kind '{kind}' or inputs.")
        if len(unit_s) < ONE_INT or len(anchor) < MIN_ANCHOR_LEN or anchor not in doc_joined or unit_s not in doc_joined:
            raise ValueError(f"Formula check '{cid}' missing anchor '{anchor}' or unit '{unit_s}' in document.")
        rep_val = float(item["reported_value"])
        tol = float(item["rel_tol"])
        if tol <= ZERO_FLOAT or (tol - MAX_REL_TOL) > ZERO_FLOAT:
            raise ValueError(f"Formula check '{cid}' rel_tol must be in (0, {MAX_REL_TOL}].")
        exp_val = _evaluate_formula_kind(kind, inputs)
        rel_err = abs(exp_val - rep_val) / max(abs(exp_val), EPS_DENOM)
        if (rel_err - tol) > ZERO_FLOAT:
            raise ValueError(f"Formula check '{cid}' dimensional/value mismatch: expected {exp_val:.4g} vs {rep_val:.4g}.")
        count += ONE_INT
    return count


def audit_prewriting_reconciliation_ledger(
    reconciliation_ledger: dict[str, Any],
    doc_blocks: list[str],
    workspace_dir: Path | None = None,
) -> dict[str, Any]:
    """Verify stoichiometric gram yields, analytical formulas/units, and code equation terms pre-audit."""
    if not isinstance(reconciliation_ledger, dict):
        raise ValueError("reconciliation_ledger must be a JSON object.")
    if not isinstance(doc_blocks, list) or not any(str(b).strip() for b in doc_blocks):
        raise ValueError("doc_blocks must contain non-blank document text.")

    doc_joined = "\n".join(str(b).strip() for b in doc_blocks if str(b).strip())
    mass_cnt = _verify_mass_yield_checks(reconciliation_ledger.get("mass_yield_checks", []), doc_joined)
    form_cnt = _verify_formula_checks(reconciliation_ledger.get("formula_evaluation_checks", []), doc_joined)

    eq_raw = reconciliation_ledger.get("code_equation_term_checks", [])
    if not isinstance(eq_raw, list):
        raise ValueError("code_equation_term_checks must be a list.")
    eq_cnt = ZERO_INT
    for entry in eq_raw:
        if not isinstance(entry, dict):
            raise ValueError("Each code_equation_term_checks entry must be a dict.")
        eq_id = str(entry.get("equation_id") or "").strip()
        req_anchors = entry.get("required_doc_anchors")
        if len(eq_id) < ONE_INT or not isinstance(req_anchors, list) or len(req_anchors) < ONE_INT:
            raise ValueError(f"Equation check '{eq_id}' requires non-empty required_doc_anchors.")
        for raw_anc in req_anchors:
            anc = str(raw_anc).strip()
            if len(anc) < MIN_ANCHOR_LEN or anc not in doc_joined:
                raise ValueError(f"Equation '{eq_id}' missing required term anchor '{anc}' in document.")
        if workspace_dir is not None and entry.get("source_script"):
            src_path = Path(workspace_dir) / str(entry["source_script"])
            src_txt = src_path.read_text(encoding="utf-8")
            for raw_tok in entry.get("required_code_tokens") or ():
                tok = str(raw_tok).strip()
                if len(tok) >= ONE_INT and tok not in src_txt:
                    raise ValueError(f"Equation '{eq_id}' missing code token '{tok}' in {src_path.name}.")
        eq_cnt += ONE_INT

    total = mass_cnt + form_cnt + eq_cnt
    if total < ONE_INT:
        raise ValueError("reconciliation_ledger must verify at least 1 stoichiometric, formula, or equation check.")
    return {
        "prewriting_reconciliation_valid": True,
        "mass_checks": mass_cnt,
        "formula_checks": form_cnt,
        "equation_checks": eq_cnt,
        "total_checks": total,
    }


def audit_external_channel_circuit_breaker(channel_events: list[dict[str, Any]]) -> dict[str, Any]:
    """Enforce single-strike circuit breaker: never retry a timed-out or outer-blocked external channel across rounds."""
    if not isinstance(channel_events, list):
        raise ValueError("channel_events must be a list of channel attempt records.")
    seen_channels: set[str] = set()
    tripped_channels: set[str] = set()

    ordered: list[tuple[int, int, dict[str, Any]]] = []
    for idx, ev in enumerate(channel_events):
        if not isinstance(ev, dict):
            raise ValueError("Each channel event must be a dict.")
        r_idx = ev.get("round_index")
        if not isinstance(r_idx, int) or isinstance(r_idx, bool) or r_idx < ONE_INT:
            raise ValueError("channel event round_index must be a positive integer.")
        ordered.append((r_idx, idx, ev))
    ordered.sort(key=lambda pair: (pair[ZERO_INT], pair[ONE_INT]))

    for _, _, ev in ordered:
        ch_id = str(ev.get("channel_id") or "").strip()
        status = str(ev.get("status") or "").strip()
        if len(ch_id) < MIN_ANCHOR_LEN or status not in VALID_CHANNEL_STATUSES:
            raise ValueError(f"Invalid channel_id '{ch_id}' or status '{status}'.")
        if ch_id in tripped_channels:
            raise ValueError(
                f"Channel '{ch_id}' was retried after circuit-breaker trip; single-strike rule forbids multi-round retry loops."
            )
        seen_channels.add(ch_id)
        if status != "SUCCESS":
            if ev.get("disclosed_to_user") is not True:
                raise ValueError(f"Tripped channel '{ch_id}' must set disclosed_to_user=True.")
            diag = str(ev.get("diagnostic_note") or "").strip()
            if len(diag) < MIN_DIAG_CHARS:
                raise ValueError(f"Tripped channel '{ch_id}' requires diagnostic_note >= {MIN_DIAG_CHARS} chars.")
            tripped_channels.add(ch_id)

    return {
        "circuit_breaker_valid": True,
        "channels_checked": len(seen_channels),
        "open_circuits": tuple(sorted(tripped_channels)),
    }


def verify_bounded_delta_closeout(
    baseline_blocks: list[str],
    final_blocks: list[str],
    convergence_ledger: dict[str, Any],
) -> dict[str, Any]:
    """Enforce <= 2 full LLM rounds, zero-blocker stop rule, and numeric/heading invariants on local wording closeout."""
    if not isinstance(convergence_ledger, dict):
        raise ValueError("convergence_ledger must be a JSON object.")
    rounds = convergence_ledger.get("rounds")
    if not isinstance(rounds, list) or len(rounds) < ONE_INT or len(rounds) > MAX_FULL_AUDIT_ROUNDS:
        raise ValueError(f"Full LLM audit rounds must be between 1 and {MAX_FULL_AUDIT_ROUNDS} (hard cap).")

    zero_blocker_seen = False
    for r_entry in rounds:
        if not isinstance(r_entry, dict) or r_entry.get("spawned_full_llm_panel") is not True:
            raise ValueError("Each round in convergence_ledger must be a dict with spawned_full_llm_panel=True.")
        if zero_blocker_seen:
            raise ValueError("Previous round already reached 0 blockers; spawning another full LLM round for style tweaks is forbidden.")
        b_cnt = r_entry.get("blocker_count")
        s_cnt = r_entry.get("style_or_gloss_count")
        if not isinstance(b_cnt, int) or isinstance(b_cnt, bool) or b_cnt < ZERO_INT:
            raise ValueError("blocker_count must be a non-negative integer.")
        if not isinstance(s_cnt, int) or isinstance(s_cnt, bool) or s_cnt < ZERO_INT:
            raise ValueError("style_or_gloss_count must be a non-negative integer.")
        if b_cnt == ZERO_INT:
            zero_blocker_seen = True

    rem = convergence_ledger.get("unresolved_blockers_remaining")
    if not isinstance(rem, int) or isinstance(rem, bool) or rem != ZERO_INT:
        raise ValueError("unresolved_blockers_remaining must be 0 before final closeout.")

    ch_res = audit_external_channel_circuit_breaker(convergence_ledger.get("channel_events", []))

    if not isinstance(baseline_blocks, list) or not isinstance(final_blocks, list):
        raise ValueError("baseline_blocks and final_blocks must be lists.")
    base_clean = [str(b).strip() for b in baseline_blocks if str(b).strip()]
    final_clean = [str(b).strip() for b in final_blocks if str(b).strip()]
    if not base_clean or not final_clean:
        raise ValueError("baseline_blocks and final_blocks must contain non-blank paragraphs.")

    base_hdrs = [
        b for b in base_clean
        if TOP_SECTION_HEADING_RE.match(b) and len(b) <= MAX_CHAPTER_HEADING_CHARS and "：" not in b and not b.endswith("。")
    ]
    final_hdrs = [
        b for b in final_clean
        if TOP_SECTION_HEADING_RE.match(b) and len(b) <= MAX_CHAPTER_HEADING_CHARS and "：" not in b and not b.endswith("。")
    ]
    if base_hdrs != final_hdrs:
        raise ValueError("Delta closeout altered top-level numbered section headings; full audit required.")

    base_set = set(base_clean)
    changed_blocks = [b for b in final_clean if b not in base_set]
    if len(changed_blocks) > MAX_CLOSEOUT_CHANGED_BLOCKS:
        raise ValueError(f"Delta closeout modified {len(changed_blocks)} paragraphs (> {MAX_CLOSEOUT_CHANGED_BLOCKS}).")

    base_joined = "\n".join(base_clean)
    final_joined = "\n".join(final_clean)
    len_ratio = abs(len(final_joined) - len(base_joined)) / float(max(len(base_joined), ONE_INT))
    blk_ratio = sum(len(b) for b in changed_blocks) / float(max(len(base_joined), ONE_INT))
    if (len_ratio - MAX_CLOSEOUT_CHAR_DELTA_RATIO) > ZERO_FLOAT or (blk_ratio - MAX_CLOSEOUT_BLOCK_CHAR_RATIO) > ZERO_FLOAT:
        raise ValueError("Delta closeout exceeded bounded character change ratio.")

    approved_raw = convergence_ledger.get("approved_blocker_number_fixes", [])
    if not isinstance(approved_raw, list) or len(approved_raw) > MAX_APPROVED_NUMBER_FIXES:
        raise ValueError(f"approved_blocker_number_fixes must be a list of at most {MAX_APPROVED_NUMBER_FIXES} tokens.")
    allowed_nums = set(NUMERIC_TOKEN_RE.findall(base_joined)) | {str(x).strip() for x in approved_raw if str(x).strip()}
    final_nums = set(NUMERIC_TOKEN_RE.findall(final_joined))
    unapproved = sorted(final_nums - allowed_nums)
    if unapproved:
        raise ValueError(f"Delta closeout introduced un-audited numeric token(s): {unapproved}")

    return {
        "delta_closeout_valid": True,
        "full_llm_rounds": len(rounds),
        "changed_block_count": len(changed_blocks),
        "identity_match": final_clean == base_clean,
        "open_circuits": ch_res["open_circuits"],
    }
