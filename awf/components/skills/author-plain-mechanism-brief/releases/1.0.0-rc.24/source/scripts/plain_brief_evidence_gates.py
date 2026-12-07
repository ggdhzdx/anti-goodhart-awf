#!/usr/bin/env python3
"""
Scientific Evidence Admissibility, Quarantine, Hierarchical Subgroup & Heterogeneous Dual Final Audit
for AWF skill.author-plain-mechanism-brief@1.0.0-rc.8.
"""

from __future__ import annotations

import re
from typing import Any

import plain_brief_blind_reader as pbbr

VALID_ADMISSIBILITY_MODES: frozenset[str] = frozenset({"collaborator_brief", "journal_manuscript"})
VALID_STATUSES: frozenset[str] = frozenset({"ADMITTED", "EXCLUDED"})
VALID_CLAIM_ROLES: frozenset[str] = frozenset({"primary_directional", "null_control", "structural_baseline"})

EXPECTED_REDTEAM_MODE = "ISOLATED_CODE_AND_DATA_AUDITOR"
EXPECTED_GEMINI_KEY = "gemini_carbon_high"
EXPECTED_CODEX_KEY = "openai_codex"
EXPECTED_GEMINI_PROVIDER = "google_gemini"
EXPECTED_CODEX_PROVIDER = "openai_codex"
EXPECTED_CODEX_SANDBOX = "read-only"
EXPECTED_CARBON_NAME = "carbon"
EXPECTED_HIGH_LEVEL = "high"

SHA256_HEX_LEN = 64
MIN_EXCLUSION_CHARS = 12
MIN_ANCHOR_CHARS = 3
MIN_REDTEAM_FILES = 2
PRIMARY_PVALUE_ALPHA = 0.05
MAX_LOCALIZED_PSPIN = 1.35
ZERO_THRESHOLD = 0.0
MIN_LIST_LEN = 1

DISCLAIMER_LAUNDER_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?:虽未|尚未)(?:做|完成|经)?(?:几何)?(?:优化|弛豫|同协议重算)[^。；\n]{0,45}(?:仅作|可作|作为)"),
    re.compile(r"仅作[^，。；\n]{0,20}定性(?:辅助参考|旁证)"),
    re.compile(r"诚实边界说明[：:]"),
)
QUARANTINE_HEADING_KEYWORDS: tuple[str, ...] = (
    "未予准入",
    "未纳入正文",
    "排除原因备案",
    "未采信",
)
VALID_HEX_RE = re.compile(r"^[0-9a-f]{64}$")


def _require_sha256(val: Any, label: str) -> str:
    txt = str(val or "").strip().lower()
    if len(txt) != SHA256_HEX_LEN or VALID_HEX_RE.match(txt) is None:
        raise ValueError(f"{label} must be a 64-character lowercase SHA256 hex digest.")
    return txt


def _check_admitted_item(idx: int, item: dict[str, Any], main_joined: str) -> None:
    eid = str(item.get("evidence_id") or "").strip()
    if len(eid) < MIN_ANCHOR_CHARS:
        raise ValueError(f"Admissibility entry {idx} missing valid evidence_id.")
    for bool_key in ("state_and_geometry_qualified", "protocol_not_superseded", "electronic_artifact_free", "signal_to_noise_qualified"):
        if item.get(bool_key) is not True:
            raise ValueError(f"ADMITTED evidence '{eid}' failed qualification flag '{bool_key}'.")

    pspin = item.get("max_spin_participation")
    if item.get("localized_polaron_claim") is True and pspin is not None:
        if float(pspin) - MAX_LOCALIZED_PSPIN > ZERO_THRESHOLD:
            raise ValueError(f"ADMITTED evidence '{eid}' exhibits artificial spin delocalization P_spin={pspin}.")

    role = str(item.get("claim_role") or "").strip()
    if role not in VALID_CLAIM_ROLES:
        raise ValueError(f"ADMITTED evidence '{eid}' has invalid claim_role '{role}'.")
    pval = item.get("p_value")
    if role == "primary_directional" and pval is not None:
        if float(pval) - PRIMARY_PVALUE_ALPHA >= ZERO_THRESHOLD:
            raise ValueError(f"ADMITTED primary_directional evidence '{eid}' fails p < 0.05 (p={pval}).")

    anchor = str(item.get("main_body_anchor") or "").strip()
    if len(anchor) < MIN_ANCHOR_CHARS or anchor not in main_joined:
        raise ValueError(f"ADMITTED evidence '{eid}' missing main_body_anchor '{anchor}' in main body.")


def _check_excluded_item(
    idx: int,
    item: dict[str, Any],
    main_joined: str,
    appendix_joined: str,
    quarantine_tail: str,
    mode: str,
    companion_text: str,
) -> None:
    eid = str(item.get("evidence_id") or "").strip()
    if len(eid) < MIN_ANCHOR_CHARS:
        raise ValueError(f"EXCLUDED entry {idx} missing valid evidence_id.")
    flags = (
        item.get("state_and_geometry_qualified"),
        item.get("protocol_not_superseded"),
        item.get("electronic_artifact_free"),
        item.get("signal_to_noise_qualified"),
    )
    if all(f is True for f in flags):
        raise ValueError(f"EXCLUDED evidence '{eid}' must mark at least one qualification boolean False.")
    reason = str(item.get("exclusion_reason") or "").strip()
    if len(reason) < MIN_EXCLUSION_CHARS:
        raise ValueError(f"EXCLUDED evidence '{eid}' needs explanatory exclusion_reason (>= {MIN_EXCLUSION_CHARS} chars).")

    for bad_raw in item.get("forbidden_main_tokens") or ():
        bad_tok = str(bad_raw).strip()
        if bad_tok and bad_tok in main_joined:
            raise ValueError(f"EXCLUDED evidence '{eid}' leaked forbidden token '{bad_tok}' into main body.")
        if mode == "journal_manuscript" and bad_tok and bad_tok in appendix_joined:
            raise ValueError(f"EXCLUDED evidence '{eid}' leaked forbidden token '{bad_tok}' into manuscript ESI/appendix.")

    q_anchor = str(item.get("quarantine_anchor") or "").strip()
    if len(q_anchor) < MIN_ANCHOR_CHARS:
        raise ValueError(f"EXCLUDED evidence '{eid}' missing quarantine_anchor.")
    if mode == "collaborator_brief":
        if q_anchor not in quarantine_tail:
            raise ValueError(f"EXCLUDED evidence '{eid}' is missing quarantine anchor '{q_anchor}' in dedicated Appendix quarantine.")
    elif q_anchor not in companion_text:
        raise ValueError(f"EXCLUDED evidence '{eid}' is missing quarantine anchor '{q_anchor}' in companion register.")


def audit_evidence_admissibility_and_quarantine(
    admissibility_ledger: list[dict[str, Any]],
    main_body_blocks: list[str],
    appendix_blocks: list[str],
    mode: str = "collaborator_brief",
    companion_quarantine_text: str = "",
) -> dict[str, Any]:
    """Reject disclaimer-laundered invalid evidence in main text and enforce isolated EXCLUDED quarantine."""
    if mode not in VALID_ADMISSIBILITY_MODES:
        raise ValueError(f"Unknown admissibility mode '{mode}'; expected {sorted(VALID_ADMISSIBILITY_MODES)}.")
    if not isinstance(admissibility_ledger, list) or len(admissibility_ledger) < MIN_LIST_LEN:
        raise ValueError("admissibility_ledger must be a non-empty list of evidence records.")
    if not isinstance(main_body_blocks, list) or not any(str(b).strip() for b in main_body_blocks):
        raise ValueError("main_body_blocks must contain non-blank text.")

    main_joined = "\n".join(str(b).strip() for b in main_body_blocks if str(b).strip())
    for pat in DISCLAIMER_LAUNDER_PATTERNS:
        m = pat.search(main_joined)
        if m is not None:
            raise ValueError(f"Main body uses forbidden disclaimer-laundering phrasing '{m.group(0)}'; move invalid items to quarantine.")

    app_clean = [str(b).strip() for b in appendix_blocks if str(b).strip()]
    appendix_joined = "\n".join(app_clean)
    quarantine_tail = ""
    has_excl = any(isinstance(it, dict) and it.get("status") == "EXCLUDED" for it in admissibility_ledger)
    if has_excl and mode == "collaborator_brief":
        q_idx = [i for i, blk in enumerate(app_clean) if any(k in blk for k in QUARANTINE_HEADING_KEYWORDS)]
        if not q_idx:
            raise ValueError("Collaborator brief with EXCLUDED items must include a dedicated Appendix quarantine heading (e.g. '附录 D：未予准入正文的探索性计算与排除原因备案').")
        quarantine_tail = "\n".join(app_clean[q_idx[-1] :])

    admitted_cnt = 0
    excluded_cnt = 0
    for idx, entry in enumerate(admissibility_ledger, start=1):
        if not isinstance(entry, dict):
            raise ValueError(f"Admissibility entry {idx} must be a dict.")
        st = str(entry.get("status") or "").strip()
        if st not in VALID_STATUSES:
            raise ValueError(f"Admissibility entry {idx} invalid status '{st}'.")
        if st == "ADMITTED":
            _check_admitted_item(idx, entry, main_joined)
            admitted_cnt += 1
        else:
            _check_excluded_item(idx, entry, main_joined, appendix_joined, quarantine_tail, mode, str(companion_quarantine_text))
            excluded_cnt += 1

    return {"admissibility_valid": True, "mode": mode, "admitted_count": admitted_cnt, "excluded_count": excluded_cnt}


def audit_hierarchical_subgroup_contrasts(
    subgroup_ledger: list[dict[str, Any]],
    main_body_blocks: list[str],
) -> dict[str, Any]:
    """Prevent blanket exclusion claims when any branch split shows a genuine physical difference."""
    if not isinstance(subgroup_ledger, list) or len(subgroup_ledger) < MIN_LIST_LEN:
        raise ValueError("subgroup_ledger must be a non-empty list of hierarchical comparison records.")
    if not isinstance(main_body_blocks, list) or not any(str(b).strip() for b in main_body_blocks):
        raise ValueError("main_body_blocks must contain non-blank text.")

    main_joined = "\n".join(str(b).strip() for b in main_body_blocks if str(b).strip())
    splits_verified = 0
    for idx, split in enumerate(subgroup_ledger, start=1):
        if not isinstance(split, dict):
            raise ValueError(f"Subgroup split {idx} must be a dict.")
        label = str(split.get("split_label") or "").strip()
        obs_list = split.get("observables")
        if len(label) < MIN_ANCHOR_CHARS or not isinstance(obs_list, list) or not obs_list:
            raise ValueError(f"Subgroup split {idx} requires non-empty split_label and observables list.")

        any_diff = False
        for o_idx, obs in enumerate(obs_list, start=1):
            if not isinstance(obs, dict):
                raise ValueError(f"Split '{label}' observable {o_idx} must be a dict.")
            delta = float(obs["max_abs_delta"])
            thresh = float(obs["threshold"])
            differs = obs.get("differs")
            if not isinstance(differs, bool):
                raise ValueError(f"Split '{label}' observable {o_idx} missing boolean 'differs'.")
            computed_diff = (delta - thresh) >= ZERO_THRESHOLD
            if computed_diff is not differs:
                raise ValueError(f"Split '{label}' observable '{obs.get('name')}' differs={differs} contradicts |delta|={delta} vs threshold={thresh}.")
            if differs:
                any_diff = True

        if any_diff:
            for bad_blanket in split.get("forbidden_blanket_denials") or ():
                tok = str(bad_blanket).strip()
                if tok and tok in main_joined:
                    raise ValueError(f"Split '{label}' differs across subgroups, blocking blanket denial '{tok}'.")
            req_diff = str(split.get("required_differentiation_anchor") or "").strip()
            if len(req_diff) < MIN_ANCHOR_CHARS or req_diff not in main_joined:
                raise ValueError(f"Split '{label}' missing required_differentiation_anchor '{req_diff}' in main body.")
        else:
            req_plat = str(split.get("plateau_anchor") or "").strip()
            if len(req_plat) < MIN_ANCHOR_CHARS or req_plat not in main_joined:
                raise ValueError(f"Plateau split '{label}' missing plateau_anchor '{req_plat}' in main body.")
        splits_verified += 1

    return {"subgroup_contrasts_valid": True, "splits_verified": splits_verified}


def audit_code_grounded_physics_redteam_receipt(
    receipt: dict[str, Any],
    expected_docx_sha256: str,
    expected_admissibility_sha256: str,
) -> dict[str, Any]:
    """Audit the independent code-and-data-grounded Physics Red-Team receipt."""
    if not isinstance(receipt, dict):
        raise ValueError("physics red-team receipt must be a JSON object.")
    if receipt.get("reviewer_isolation_mode") != EXPECTED_REDTEAM_MODE:
        raise ValueError(f"reviewer_isolation_mode must be '{EXPECTED_REDTEAM_MODE}'.")
    if receipt.get("saw_raw_scripts_and_csv") is not True:
        raise ValueError("Code-grounded Physics Red-Team must inspect raw scripts and CSVs (saw_raw_scripts_and_csv=True).")
    if _require_sha256(receipt.get("docx_sha256"), "docx_sha256") != _require_sha256(expected_docx_sha256, "expected_docx_sha256"):
        raise ValueError("Physics red-team docx_sha256 mismatch.")
    if _require_sha256(receipt.get("admissibility_ledger_sha256"), "admissibility_ledger_sha256") != _require_sha256(expected_admissibility_sha256, "expected_admissibility_sha256"):
        raise ValueError("Physics red-team admissibility_ledger_sha256 mismatch.")

    scripts = receipt.get("scripts_inspected")
    tables = receipt.get("data_tables_inspected")
    if not isinstance(scripts, list) or len(scripts) < MIN_REDTEAM_FILES:
        raise ValueError(f"Physics red-team must inspect at least {MIN_REDTEAM_FILES} scripts.")
    if not isinstance(tables, list) or len(tables) < MIN_REDTEAM_FILES:
        raise ValueError(f"Physics red-team must inspect at least {MIN_REDTEAM_FILES} data tables/JSONs.")
    pbbr.verify_blind_prompt_neutrality(str(receipt.get("audit_prompt_sent") or ""))

    for list_key in (
        "unoptimized_or_protocol_mismatch_leaks",
        "subgroup_flattening_or_cross_section_contradictions",
        "unquarantined_or_laundered_excluded_evidence",
        "blocking_findings",
    ):
        vals = receipt.get(list_key)
        if not isinstance(vals, list) or len(vals) > 0:
            raise ValueError(f"Physics red-team raised unresolved findings in '{list_key}': {vals}")

    return {"physics_redteam_verified": True, "scripts_checked": len(scripts), "tables_checked": len(tables)}


def _validate_single_hetero_channel(
    ch: Any,
    key: str,
    exp_provider: str,
    exp_docx_sha: str,
    exp_adm_sha: str,
) -> str:
    if not isinstance(ch, dict):
        raise ValueError(f"Heterogeneous channel '{key}' must be a JSON object.")
    if ch.get("provider_family") != exp_provider or ch.get("complete") is not True or ch.get("saw_peer_review") is not False:
        raise ValueError(f"Heterogeneous channel '{key}' invalid provider_family, complete, or saw_peer_review flag.")
    if _require_sha256(ch.get("docx_sha256"), f"{key}.docx_sha256") != exp_docx_sha:
        raise ValueError(f"Heterogeneous channel '{key}' docx_sha256 mismatch.")
    if _require_sha256(ch.get("admissibility_ledger_sha256"), f"{key}.admissibility_ledger_sha256") != exp_adm_sha:
        raise ValueError(f"Heterogeneous channel '{key}' admissibility_ledger_sha256 mismatch.")
    if key == EXPECTED_GEMINI_KEY:
        model_s = str(ch.get("model") or "").lower()
        if EXPECTED_CARBON_NAME not in model_s or str(ch.get("thinking_level") or "").lower() != EXPECTED_HIGH_LEVEL:
            raise ValueError("gemini_carbon_high must record model containing 'carbon' and thinking_level='high'.")
    elif key == EXPECTED_CODEX_KEY:
        if not str(ch.get("model") or "").strip() or str(ch.get("sandbox") or "").lower() != EXPECTED_CODEX_SANDBOX:
            raise ValueError("openai_codex must record non-empty model and sandbox='read-only'.")
    pbbr.verify_blind_prompt_neutrality(str(ch.get("prompt_sent") or ""))
    findings = ch.get("blocking_findings")
    if not isinstance(findings, list) or len(findings) > 0:
        raise ValueError(f"Heterogeneous auditor '{key}' reported blocking findings: {findings}")
    sid = str(ch.get("session_or_request_id") or "").strip()
    if len(sid) < MIN_ANCHOR_CHARS:
        raise ValueError(f"Heterogeneous auditor '{key}' missing valid session_or_request_id.")
    return sid


def audit_heterogeneous_dual_final_review(
    receipt: dict[str, Any],
    expected_docx_sha256: str,
    expected_admissibility_sha256: str,
) -> dict[str, Any]:
    """Enforce independent Gemini 4 Carbon (high) + OpenAI Codex heterogeneous final reviews."""
    if not isinstance(receipt, dict):
        raise ValueError("heterogeneous dual final review receipt must be a JSON object.")
    exp_docx = _require_sha256(expected_docx_sha256, "expected_docx_sha256")
    exp_adm = _require_sha256(expected_admissibility_sha256, "expected_admissibility_sha256")
    gid = _validate_single_hetero_channel(receipt.get(EXPECTED_GEMINI_KEY), EXPECTED_GEMINI_KEY, EXPECTED_GEMINI_PROVIDER, exp_docx, exp_adm)
    cid = _validate_single_hetero_channel(receipt.get(EXPECTED_CODEX_KEY), EXPECTED_CODEX_KEY, EXPECTED_CODEX_PROVIDER, exp_docx, exp_adm)
    if gid == cid:
        raise ValueError("Dual heterogeneous auditors cannot share the same session_or_request_id.")
    return {"heterogeneous_dual_review_verified": True, "gemini_request_id": gid, "codex_session_id": cid}
