#!/usr/bin/env python3
"""
Independent Dual Heterogeneous Final Reviewer CLI for AWF SciWord@1.0.0-rc.34.

Dispatches TWO strictly isolated final audits concurrently with zero cross-visibility:
  1. Google Gemini App / 4 Carbon (high) via node02 gemini-web-bridge:
     - Turn 0 locks a committed `/app/<hex>` conversation with a compact `<= 1200`-char
       opening chunk + slimmed JSON admissibility & subgroup ledgers without `.docx`
       extension tokens (preventing Google Workspace unattached-file router refusals and
       staying below the 300s root-`/app` precommit ceiling, with balanced half-split fallback);
     - Turns 1..K continue via `--continue-from` inside that committed `/app/<hex>` session
       (`<= 2100` body chars/turn without re-pasting JSON ledgers), preserving full end-to-end
       cross-section memory while eliminating root-`/app` 300s resets;
     - Per-chunk SHA256 checkpoint cache + continuable-session prefix resume.
  2. OpenAI Codex CLI (`codex exec -s read-only`) on Windows.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import inspect
import json
import re
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any, Callable

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import plain_brief_gates as pbg  # noqa: E402
from docx import Document  # noqa: E402

WIN_CODEX_CMD = r"C:\Users\zc\AppData\Local\Programs\OpenAI\Codex\bin\codex.cmd"
NODE02_REMOTE_DIR = "/data/zc/gemini-web-bridge"
MAX_DOSSIER_APPENDIX_CHARS = 14000
MAX_GEMINI_BODY_CHARS_PER_PART = 1200
MAX_GEMINI_FOLLOWUP_BODY_CHARS = 2100
MAX_TURNS_PER_CONVERSATION = 24
MIN_SPLIT_RETRY_BODY_CHARS = 550
MIN_BALANCED_SUBCHUNK_CHARS = 600
MAX_CANNED_FALLBACK_CHARS = 96
PRECOMMIT_COOLDOWN_SECONDS = 8
SHORT_SSH_TIMEOUT_S = 30
MAX_SCRIPT_FILES_LISTED = 20
PREVIEW_ERR_CHARS = 240
HEX_SLICE_CODEX = 12
HEX_SLICE_REQ = 10
TWO_WORKERS = 2
THREE_PARTS = 3
JOINER_LEN = 2
JSON_INDENT_SPACES = 2
ZERO_IDX = 0
ONE_OFFSET = 1
FOUR_ARGS_COUNT = 4
DEFAULT_CLI_TIMEOUT_S = 600
PRECOMMIT_ABORT_SUBCODE = "UPSTREAM_PRECOMMIT_300S_ABORT"
CONVERSATION_URL_RE = re.compile(r"^https://gemini\.google\.com/app/[a-fA-F0-9]+$")
JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*\})\s*```", re.DOTALL)
SLIM_ADMISSIBILITY_KEYS: tuple[str, ...] = (
    "evidence_id",
    "status",
    "claim_role",
    "main_body_anchor",
    "p_value",
    "localized_polaron_claim",
    "max_spin_participation",
    "state_and_geometry_qualified",
    "protocol_not_superseded",
    "electronic_artifact_free",
    "signal_to_noise_qualified",
    "exclusion_reason",
    "forbidden_main_tokens",
    "quarantine_anchor",
)


class UnpersistedPrecommitAbortError(RuntimeError):
    """Raised when Gemini Web aborts an uncommitted /app session with chat_persisted=False."""

    def __init__(self, part_id: str, meta: dict[str, Any], message: str) -> None:
        super().__init__(message)
        self.part_id = part_id
        self.meta = meta


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().lower()


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest().lower()


def _extract_docx_sections(docx_path: Path) -> tuple[list[str], str]:
    """Return `(main_lines, full_appendix_text)` without truncating Appendix D."""
    region = pbg._collect_main_vs_appendix(Document(str(docx_path)))
    all_lines = [str(blk).strip() for blk in region["all_blocks"] if str(blk).strip()]
    main_lines = [str(blk).strip() for blk in region["main_blocks"] if str(blk).strip()]
    app_only = "\n\n".join(all_lines[len(main_lines) :])
    return main_lines, app_only


def _compact_json_text(raw_txt: str) -> str:
    parsed = json.loads(raw_txt)
    return json.dumps(parsed, ensure_ascii=False, separators=(",", ":"))


def _slim_admissibility_for_prompt(raw_txt: str) -> str:
    """Summarize admissibility/quarantine rules compactly while omitting local script/CSV filename arrays."""
    parsed = json.loads(raw_txt)
    if isinstance(parsed, list):
        slimmed = [
            {k: item[k] for k in SLIM_ADMISSIBILITY_KEYS if k in item}
            for item in parsed
            if isinstance(item, dict)
        ]
        if slimmed:
            return json.dumps(slimmed, ensure_ascii=False, separators=(",", ":"))
    return json.dumps(parsed, ensure_ascii=False, separators=(",", ":"))


def _split_long_paragraph_by_sentence(text: str, max_chars: int) -> list[str]:
    """Split an oversized text block cleanly on Chinese/ASCII sentence punctuation before hard slicing."""
    pieces = [seg for seg in re.split(r"(?<=[。；！？\n])", text) if seg]
    out: list[str] = []
    cur = ""
    for seg in pieces:
        if len(seg) > max_chars:
            if cur.strip():
                out.append(cur.strip())
                cur = ""
            pos = ZERO_IDX
            while pos < len(seg):
                out.append(seg[pos : pos + max_chars].strip())
                pos += max_chars
        elif cur and len(cur) + len(seg) > max_chars:
            out.append(cur.strip())
            cur = seg
        else:
            cur += seg
    if cur.strip():
        out.append(cur.strip())
    return [s for s in out if s]


def _chunk_blocks_lossless(blocks: list[str], max_chars: int = MAX_GEMINI_BODY_CHARS_PER_PART) -> list[str]:
    """Partition non-empty text blocks into balanced chunks bounded by `max_chars` without dropping content."""
    clean_blocks = [str(blk).strip() for blk in blocks if str(blk).strip()]
    if not clean_blocks:
        raise ValueError("blocks must contain at least one non-empty paragraph.")
    if max_chars < ONE_OFFSET:
        raise ValueError("max_chars must be positive.")

    expanded: list[str] = []
    for blk in clean_blocks:
        if len(blk) <= max_chars:
            expanded.append(blk)
        else:
            expanded.extend(_split_long_paragraph_by_sentence(blk, max_chars))

    chunks: list[str] = []
    cur_parts: list[str] = []
    cur_len = ZERO_IDX
    for blk in expanded:
        add_len = len(blk) + (JOINER_LEN if cur_parts else ZERO_IDX)
        if cur_parts and cur_len + add_len > max_chars:
            chunks.append("\n\n".join(cur_parts))
            cur_parts = [blk]
            cur_len = len(blk)
        else:
            cur_parts.append(blk)
            cur_len += add_len
    if cur_parts:
        chunks.append("\n\n".join(cur_parts))
    return chunks


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    txt = raw_text.strip()
    fence = JSON_FENCE_RE.search(txt)
    if fence is not None:
        txt = fence.group(ONE_OFFSET).strip()
    start = txt.find("{")
    end = txt.rfind("}")
    if start < ZERO_IDX or end <= start:
        raise ValueError(f"Auditor response missing JSON object: {txt[:PREVIEW_ERR_CHARS]}")
    return json.loads(txt[start : end + ONE_OFFSET])


DEFAULT_DOMAIN_CONTEXT_NOTE = (
    "领域说明：待审文本属于基础化学、有机光电功能材料或凝聚态物理领域的理论量子化学与分子动力学合作机理研究。"
)
TIERED_STRUCTURE_NOTE = (
    "版式说明：本报告采用第 1 页通俗总览、第 1–4 节机理主线、第 5 节适用边界清单与附录 A–D 分层编排；"
    "多重统计检验区间收束于第 5 节与附录 A–C，未准入探索计算备案于附录 D。"
)
DISAPPEARED_ERR_PHRASE = "本轮提问已从当前网页消失"
MISSING_TURN_COLLECT_PHRASE = "原对话页面未显示目标轮次"
CANNED_TOOL_FALLBACK_PHRASES: tuple[str, ...] = (
    "我是一个文本 AI",
    "我只会生成文本",
    "我只是一个语言模型",
    "我是一个语言模型",
    "身为一个语言模型",
    "超出了我的设计用途",
)
RECEIPT_JSON_SPEC = (
    "请先在首行输出单行回执 `AUDIT_RECEIPT_READY`，紧接着在 ```json 代码块中输出单个 JSON 对象"
    "（domain_accuracy_and_clarity_notes 限 1–3 条简明短句）：\n"
    "```json\n"
    '{"admissibility_and_quarantine_ok": bool, "subgroup_differentiation_and_logic_ok": bool, '
    '"domain_accuracy_and_clarity_notes": [str], "blocking_findings": [str]}\n'
    "```\n"
)


def _build_audit_prompt(
    docx_path: Path,
    docx_sha: str,
    adm_path: Path,
    adm_sha: str,
    sub_path: Path | None,
    workspace: Path,
) -> str:
    main_lines, app_txt = _extract_docx_sections(docx_path)
    main_txt = "\n\n".join(main_lines)
    adm_txt = adm_path.read_text(encoding="utf-8")
    sub_txt = sub_path.read_text(encoding="utf-8") if sub_path is not None else "[]"
    py_names = sorted(p.name for p in workspace.glob("*.py"))[:MAX_SCRIPT_FILES_LISTED]
    csv_names = sorted(p.name for p in list(workspace.glob("*.csv")) + list(workspace.glob("*.json")))[:MAX_SCRIPT_FILES_LISTED]
    return (
        "你是一位极其挑剔的计算物理/化学与实验交叉领域独立终审专家。"
        "你仅收到待审报告正文、附录（含附录 D 未准入备案）、证据准入台账与分层对照台账，不了解任何先前内部讨论。\n"
        f"{TIERED_STRUCTURE_NOTE}\n"
        f"docx_sha256: {docx_sha}\n"
        f"admissibility_ledger_sha256: {adm_sha}\n"
        f"workspace_scripts: {py_names}\n"
        f"workspace_data_files: {csv_names}\n\n"
        "请结合全文（含第 5 节与附录）独立核查以下 4 项评审标准并仅返回严格 JSON：\n"
        '1. "admissibility_and_quarantine_ok": 布尔值。正文与主图是否清除了未优化/被取代/低信噪比的 EXCLUDED 证据（包括无“仅作定性旁证”类不当免责修饰），且 EXCLUDED 项已集中备案于附录 D？\n'
        '2. "subgroup_differentiation_and_logic_ok": 布尔值。各分层对比是否前后自洽，未出现先笼统否定差异又在后文援引同尺度差异的矛盾？\n'
        '3. "domain_accuracy_and_clarity_notes": 字符串列表，给出简明物理核验评语。\n'
        '4. "blocking_findings": 字符串列表。若发现任何未准入数据残留正文、不当免责修饰、跨节前后矛盾、指标单位缺失或物理与统计错误，请逐条列出；若全部通过则返回 []。\n\n'
        "--- 证据准入台账 ---\n"
        f"{adm_txt}\n\n"
        "--- 分层对照台账 ---\n"
        f"{sub_txt}\n\n"
        "--- 报告正文 ---\n"
        f"{main_txt}\n\n"
        "--- 报告附录 ---\n"
        f"{app_txt[:MAX_DOSSIER_APPENDIX_CHARS]}\n"
    )


def _format_gemini_part_prompt(
    docx_name: str,
    docx_sha: str,
    adm_sha: str,
    slim_adm: str,
    compact_sub: str,
    chunk: str,
    part_label: str,
) -> str:
    doc_stem = Path(docx_name).stem
    pos_note = (
        f"注意：本段为纯文本第 {part_label} 部分（下方已直接粘贴待审正文与台账，无需访问任何外部文件；"
        "文末边界专节与附录 D 未准入证据隔离备案位于最后一部分，基础缩写通常在第 1 部分首现处定义）。"
        f"{TIERED_STRUCTURE_NOTE}"
        "请勿因后段或前段不在当前分段而误报缺失；请严格审查本段内容是否存在未准入 EXCLUDED 数据残留、免责洗白句、跨层一刀切矛盾、逻辑跳跃、表头漏单位或物理与统计硬伤。\n"
    )
    return (
        "你是一位极其挑剔的计算物理/化学与实验交叉领域独立终审专家。\n"
        f"待审报告标识：`{doc_stem}`（sha256: {docx_sha}），证据准入台账 sha256: {adm_sha}。\n"
        f"{pos_note}{RECEIPT_JSON_SPEC}\n"
        f"--- 证据准入台账 ---\n{slim_adm}\n\n"
        f"--- 分层对照台账 ---\n{compact_sub}\n\n"
        f"--- 待审文本第 {part_label} 部分 ---\n{chunk}\n"
    )


def _format_gemini_followup_prompt(
    docx_name: str,
    docx_sha: str,
    chunk: str,
    part_label: str,
) -> str:
    """Build compact continuation prompt inside a committed `/app/<hex>` conversation."""
    doc_stem = Path(docx_name).stem
    return (
        f"{DEFAULT_DOMAIN_CONTEXT_NOTE}\n"
        f"请继续审阅同一份机理报告纯文本 `{doc_stem}`（sha256: {docx_sha}；文字已直接粘贴于下方，无需访问外部文件）的第 {part_label} 部分。\n"
        "请结合本对话首轮给出的证据准入台账、分层对照台账及前文内容，严格核查本段是否存在未准入 EXCLUDED 数据残留、"
        "免责洗白句、跨层一刀切矛盾、逻辑跳跃、表头漏单位或物理与统计硬伤（请勿因后段不在当前分段而误报缺失）。\n"
        f"{RECEIPT_JSON_SPEC}\n"
        f"--- 待审文本第 {part_label} 部分 ---\n{chunk}\n"
    )


def _part_cache_key(docx_sha: str, adm_sha: str, prompt_text: str) -> str:
    return _sha256_text(f"{docx_sha}:{adm_sha}:{prompt_text}")


def _chunk_cache_digest(docx_sha: str, adm_sha: str, chunk_text: str) -> str:
    return _sha256_text(f"chunk:{docx_sha}:{adm_sha}:{chunk_text}")


def _is_completed_cache_entry(entry: Any) -> bool:
    return isinstance(entry, dict) and isinstance(entry.get("meta"), dict) and entry["meta"].get("complete") is True


def _match_cached_chunk_entry(
    cached_parts: dict[str, dict[str, Any]],
    docx_sha: str,
    adm_sha: str,
    chunk_text: str,
    prompt_text: str = "",
) -> dict[str, Any] | None:
    cdig = _chunk_cache_digest(docx_sha, adm_sha, chunk_text)
    if _is_completed_cache_entry(cached_parts.get(cdig)):
        return cached_parts[cdig]
    if prompt_text:
        pk = _part_cache_key(docx_sha, adm_sha, prompt_text)
        if _is_completed_cache_entry(cached_parts.get(pk)):
            return cached_parts[pk]
    raw_csha = _sha256_text(chunk_text)
    marker = f"\n{chunk_text}\n"
    for val in cached_parts.values():
        if not _is_completed_cache_entry(val):
            continue
        if val.get("chunk_sha256") == raw_csha:
            return val
        if str(val.get("chunk_text") or "") == chunk_text:
            return val
        saved_prompt = str(val.get("prompt_text") or "")
        if saved_prompt and marker in saved_prompt:
            return val
    return None


def _consume_cached_prefix_chunks(
    all_blocks: list[str],
    docx_sha: str,
    adm_sha: str,
    cached_parts: dict[str, dict[str, Any]],
    max_scan_chars: int,
) -> tuple[list[str], int]:
    """Match any already-completed contiguous prefix of `all_blocks` from `cached_parts`."""
    if not cached_parts:
        return [], ZERO_IDX
    prefix_chunks: list[str] = []
    cur = ZERO_IDX
    total_blocks = len(all_blocks)
    while cur < total_blocks:
        matched_end = ZERO_IDX
        matched_txt = ""
        running_parts: list[str] = []
        running_len = ZERO_IDX
        for end in range(cur + ONE_OFFSET, total_blocks + ONE_OFFSET):
            blk = all_blocks[end - ONE_OFFSET]
            running_len += len(blk) + (JOINER_LEN if running_parts else ZERO_IDX)
            if running_parts and running_len > max_scan_chars:
                break
            running_parts.append(blk)
            cand = "\n\n".join(running_parts)
            if _match_cached_chunk_entry(cached_parts, docx_sha, adm_sha, cand) is not None:
                matched_end = end
                matched_txt = cand
        if matched_end <= cur:
            break
        prefix_chunks.append(matched_txt)
        cur = matched_end
    return prefix_chunks, cur


def _pack_anchor_then_followups(blocks: list[str], anchor_max: int, followup_max: int) -> list[str]:
    """Pack first chunk within `anchor_max` (carries JSON ledgers) and subsequent chunks within `followup_max`."""
    clean = [str(b).strip() for b in blocks if str(b).strip()]
    if not clean:
        return []
    first_blk = clean[ZERO_IDX]
    if len(first_blk) > anchor_max:
        pieces = _split_long_paragraph_by_sentence(first_blk, anchor_max)
        head = pieces[ZERO_IDX]
        rest = pieces[ONE_OFFSET:] + clean[ONE_OFFSET:]
        return [head] + (_chunk_blocks_lossless(rest, max_chars=followup_max) if rest else [])
    cur_parts = [first_blk]
    cur_len = len(first_blk)
    idx = ONE_OFFSET
    while idx < len(clean):
        nxt = clean[idx]
        if cur_len + JOINER_LEN + len(nxt) <= anchor_max:
            cur_parts.append(nxt)
            cur_len += JOINER_LEN + len(nxt)
            idx += ONE_OFFSET
        else:
            break
    out = ["\n\n".join(cur_parts)]
    if idx < len(clean):
        out.extend(_chunk_blocks_lossless(clean[idx:], max_chars=followup_max))
    return out


def _prepare_gemini_chunk_specs(
    docx_path: Path,
    docx_sha: str,
    adm_path: Path,
    adm_sha: str,
    sub_path: Path | None,
    max_body_chars: int = MAX_GEMINI_BODY_CHARS_PER_PART,
    followup_max_chars: int = MAX_GEMINI_FOLLOWUP_BODY_CHARS,
    cached_parts: dict[str, dict[str, Any]] | None = None,
    continuable_ids: set[str] | None = None,
) -> tuple[list[dict[str, str]], dict[str, str]]:
    eff_followup = followup_max_chars
    main_lines, app_full_txt = _extract_docx_sections(docx_path)
    app_lines = [ln.strip() for ln in app_full_txt.splitlines() if ln.strip()]
    all_blocks = list(main_lines)
    if app_lines:
        all_blocks.append("--- 报告完整附录 ---")
        all_blocks.extend(app_lines)

    scan_limit = max(max_body_chars, eff_followup, MAX_DOSSIER_APPENDIX_CHARS)
    prefix_chunks, start_idx = _consume_cached_prefix_chunks(
        all_blocks, docx_sha, adm_sha, cached_parts or {}, scan_limit
    )
    body_chunks = list(prefix_chunks)
    remaining = all_blocks[start_idx:]
    if remaining:
        need_fresh_anchor = not body_chunks
        if body_chunks and continuable_ids is not None:
            last_hit = _match_cached_chunk_entry(cached_parts or {}, docx_sha, adm_sha, body_chunks[-ONE_OFFSET])
            last_pid = str(last_hit.get("part_id") or "") if isinstance(last_hit, dict) else ""
            if not last_pid or last_pid not in continuable_ids:
                need_fresh_anchor = True
        if need_fresh_anchor:
            body_chunks.extend(_pack_anchor_then_followups(remaining, max_body_chars, eff_followup))
        else:
            body_chunks.extend(_chunk_blocks_lossless(remaining, max_chars=eff_followup))

    total = len(body_chunks)
    slim_adm = _slim_admissibility_for_prompt(adm_path.read_text(encoding="utf-8"))
    compact_sub = _compact_json_text(sub_path.read_text(encoding="utf-8")) if sub_path is not None else "[]"
    context = {
        "docx_name": docx_path.name,
        "docx_sha": docx_sha,
        "adm_sha": adm_sha,
        "slim_adm": slim_adm,
        "compact_sub": compact_sub,
    }
    specs: list[dict[str, str]] = []
    for idx, chunk in enumerate(body_chunks, start=ONE_OFFSET):
        label = f"{idx}/{total}"
        specs.append(
            {
                "label": label,
                "chunk": chunk,
                "prompt": _format_gemini_part_prompt(
                    docx_path.name, docx_sha, adm_sha, slim_adm, compact_sub, chunk, label
                ),
                "followup_prompt": _format_gemini_followup_prompt(docx_path.name, docx_sha, chunk, label),
            }
        )
    return specs, context


def _build_gemini_chunk_prompts(
    docx_path: Path,
    docx_sha: str,
    adm_path: Path,
    adm_sha: str,
    sub_path: Path | None,
    max_body_chars: int = MAX_GEMINI_BODY_CHARS_PER_PART,
) -> list[str]:
    specs, _ = _prepare_gemini_chunk_specs(
        docx_path, docx_sha, adm_path, adm_sha, sub_path, max_body_chars=max_body_chars, followup_max_chars=max_body_chars
    )
    return [sp["prompt"] for sp in specs]


def _parse_bridge_response(proc_stdout: str) -> tuple[dict[str, Any], str]:
    lines = proc_stdout.splitlines()
    meta_line = next((ln for ln in lines if ln.startswith("{") and '"complete"' in ln), "")
    meta = json.loads(meta_line) if meta_line else {}
    rf_idx = next((idx for idx, ln in enumerate(lines) if ln.startswith("result_file=")), None)
    ans_text = "\n".join(lines[rf_idx + ONE_OFFSET :]) if rf_idx is not None else proc_stdout
    return meta, ans_text


def _should_attempt_collect(meta: dict[str, Any]) -> bool:
    """Return True only when send was attempted AND Google assigned a persisted /app/<hex> URL."""
    if meta.get("send_attempted") is not True or meta.get("chat_persisted") is False:
        return False
    return bool(CONVERSATION_URL_RE.match(str(meta.get("url") or "")))


def _is_safe_unpersisted_abort(meta: dict[str, Any]) -> bool:
    """Return True strictly when no prompt was persisted on Google's backend."""
    if meta.get("send_attempted") is False:
        return True
    return bool(
        meta.get("chat_persisted") is False
        and meta.get("error_subcode") == PRECOMMIT_ABORT_SUBCODE
        and not CONVERSATION_URL_RE.match(str(meta.get("url") or ""))
    )


def _fetch_bridge_sessions(node_host: str, timeout_s: int) -> list[dict[str, Any]]:
    ses_proc = subprocess.run(
        ["ssh", node_host, f"cd {NODE02_REMOTE_DIR} && .venv/bin/python client.py sessions"],
        capture_output=True, text=True, encoding="utf-8", timeout=timeout_s, check=False,
    )
    if ses_proc.returncode != ZERO_IDX or not ses_proc.stdout.strip():
        return []
    ses_data = json.loads(ses_proc.stdout.strip().splitlines()[-ONE_OFFSET])
    sessions = ses_data.get("sessions")
    return [s for s in sessions if isinstance(s, dict)] if isinstance(sessions, list) else []


def _fetch_continuable_request_ids(node_host: str, timeout_s: int) -> set[str]:
    return {
        str(s.get("latest_request_id"))
        for s in _fetch_bridge_sessions(node_host, timeout_s)
        if s.get("can_continue") is True and s.get("latest_request_id")
    }


def _is_verified_unpersisted_disappearance(part_id: str, meta: dict[str, Any], node_host: str, timeout_s: int) -> bool:
    """Confirm via `client.py sessions` that an `/app` root disappearance left zero persisted session."""
    if meta.get("state") != "PROVIDER_ERROR" or meta.get("complete") is True:
        return False
    if CONVERSATION_URL_RE.match(str(meta.get("url") or "")):
        return False
    if DISAPPEARED_ERR_PHRASE not in str(meta.get("error") or ""):
        return False
    sessions = _fetch_bridge_sessions(node_host, timeout_s)
    return bool(sessions) and all(
        s.get("conversation_id") != part_id and s.get("latest_request_id") != part_id
        for s in sessions
    )


def _ensure_gemini_ready(node_host: str) -> None:
    st_proc = subprocess.run(
        ["ssh", node_host, f"cd {NODE02_REMOTE_DIR} && .venv/bin/python client.py status"],
        capture_output=True, text=True, encoding="utf-8", timeout=SHORT_SSH_TIMEOUT_S, check=False,
    )
    if st_proc.returncode != ZERO_IDX:
        raise RuntimeError(f"Gemini bridge status failed: {st_proc.stderr}")
    st_data = json.loads(st_proc.stdout.strip().splitlines()[-ONE_OFFSET])
    if st_data.get("login_required") or not st_data.get("ready") or st_data.get("busy"):
        raise RuntimeError(f"Gemini bridge not idle/ready: {st_data}")


def _run_gemini_single_part(
    prompt: str,
    part_id: str,
    node_host: str,
    ask_timeout_s: int,
    continue_from: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    _ensure_gemini_ready(node_host)
    remote_prompt = f"/tmp/{part_id}.txt"
    remote_col = f"/tmp/{part_id}.col.txt"
    conv_flag = f"--continue-from {continue_from}" if continue_from else "--new-chat"
    try:
        with tempfile.TemporaryDirectory() as td:
            local_q = Path(td) / "prompt.txt"
            local_q.write_text(prompt, encoding="utf-8")
            scp_res = subprocess.run(
                ["scp", str(local_q), f"{node_host}:{remote_prompt}"],
                capture_output=True, text=True, timeout=SHORT_SSH_TIMEOUT_S, check=False,
            )
            if scp_res.returncode != ZERO_IDX:
                raise RuntimeError(f"scp to {node_host} failed: {scp_res.stderr}")
            cmd = (
                f"cd {NODE02_REMOTE_DIR} && .venv/bin/python client.py ask "
                f"--model carbon --thinking-level high {conv_flag} --id {part_id} --file {remote_prompt} --print-answer"
            )
            proc = subprocess.run(["ssh", node_host, cmd], capture_output=True, text=True, encoding="utf-8", timeout=ask_timeout_s, check=False)
            meta, ans_text = _parse_bridge_response(proc.stdout)
            collect_missing_turn = False
            if (meta.get("state") != "COMPLETE" or meta.get("complete") is not True) and _should_attempt_collect(meta):
                col_cmd = (
                    f"cd {NODE02_REMOTE_DIR} && rm -f {remote_col} && "
                    f".venv/bin/python client.py collect {part_id} --output {remote_col}"
                )
                col_proc = subprocess.run(["ssh", node_host, col_cmd], capture_output=True, text=True, encoding="utf-8", timeout=ask_timeout_s, check=False)
                c_meta, _ = _parse_bridge_response(col_proc.stdout)
                if c_meta.get("state") == "COMPLETE" and c_meta.get("complete") is True:
                    cat_proc = subprocess.run(
                        ["ssh", node_host, f"cat {remote_col}"],
                        capture_output=True, text=True, encoding="utf-8", timeout=SHORT_SSH_TIMEOUT_S, check=False,
                    )
                    if cat_proc.returncode == ZERO_IDX and cat_proc.stdout.strip():
                        meta, ans_text = c_meta, cat_proc.stdout
                elif (
                    DISAPPEARED_ERR_PHRASE in str(meta.get("error") or "")
                    and MISSING_TURN_COLLECT_PHRASE in str(c_meta.get("error") or "")
                    and int(c_meta.get("partial_chars") or ZERO_IDX) == ZERO_IDX
                ):
                    collect_missing_turn = True
            if meta.get("state") != "COMPLETE" or meta.get("complete") is not True:
                err_msg = f"Gemini bridge incomplete ({part_id}: {meta}): {proc.stdout}\n{proc.stderr}"
                if (
                    collect_missing_turn
                    or _is_safe_unpersisted_abort(meta)
                    or _is_verified_unpersisted_disappearance(part_id, meta, node_host, ask_timeout_s)
                ):
                    raise UnpersistedPrecommitAbortError(part_id, meta, err_msg)
                raise RuntimeError(err_msg)
            stripped_ans = ans_text.strip()
            if len(stripped_ans) <= MAX_CANNED_FALLBACK_CHARS and (
                "{" not in stripped_ans or any(p in stripped_ans for p in CANNED_TOOL_FALLBACK_PHRASES)
            ):
                raise UnpersistedPrecommitAbortError(part_id, meta, f"Gemini canned fallback ({part_id}): {stripped_ans}")
            return meta, _extract_json_object(ans_text)
    finally:
        subprocess.run(["ssh", node_host, f"rm -f {remote_prompt} {remote_col}"], capture_output=True, timeout=SHORT_SSH_TIMEOUT_S, check=False)


def _invoke_part_runner(
    runner: Callable[..., tuple[dict[str, Any], dict[str, Any]]],
    prompt: str,
    part_id: str,
    node_host: str,
    ask_timeout_s: int,
    continue_from: str | None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    params = list(inspect.signature(runner).parameters.values())
    accepts_var_kw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params)
    if accepts_var_kw or len(params) > FOUR_ARGS_COUNT:
        return runner(prompt, part_id, node_host, ask_timeout_s, continue_from=continue_from)
    return runner(prompt, part_id, node_host, ask_timeout_s)


def _load_parts_cache(cache_path: Path | None, docx_sha: str, adm_sha: str) -> dict[str, dict[str, Any]]:
    if cache_path is None or not cache_path.is_file():
        return {}
    raw = json.loads(cache_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        return {}
    if raw.get("docx_sha256") != docx_sha or raw.get("admissibility_ledger_sha256") != adm_sha:
        return {}
    parts = raw.get("parts")
    return dict(parts) if isinstance(parts, dict) else {}


def _save_parts_cache(
    cache_path: Path | None,
    docx_sha: str,
    adm_sha: str,
    parts: dict[str, dict[str, Any]],
) -> None:
    if cache_path is None:
        return
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "docx_sha256": docx_sha,
        "admissibility_ledger_sha256": adm_sha,
        "parts": parts,
    }
    cache_path.write_text(json.dumps(payload, ensure_ascii=False, indent=JSON_INDENT_SPACES) + "\n", encoding="utf-8")


def _store_completed_cache_entry(
    cached_parts: dict[str, dict[str, Any]],
    docx_sha: str,
    adm_sha: str,
    chunk_text: str,
    prompt_text: str,
    pid: str,
    meta: dict[str, Any],
    parsed: dict[str, Any],
) -> None:
    record = {
        "part_id": pid,
        "chunk_sha256": _sha256_text(chunk_text),
        "chunk_text": chunk_text,
        "meta": meta,
        "parsed": parsed,
    }
    cached_parts[_part_cache_key(docx_sha, adm_sha, prompt_text)] = record
    cached_parts[_chunk_cache_digest(docx_sha, adm_sha, chunk_text)] = record


def _split_chunk_for_retry(chunk_text: str) -> list[str]:
    paras = [p.strip() for p in chunk_text.split("\n\n") if p.strip()]
    half_target = max(MIN_SPLIT_RETRY_BODY_CHARS, len(chunk_text) // TWO_WORKERS + ONE_OFFSET)
    min_floor = min(MIN_BALANCED_SUBCHUNK_CHARS, len(chunk_text) // THREE_PARTS)
    sub_chunks = _chunk_blocks_lossless(paras, max_chars=half_target)
    if len(sub_chunks) >= TWO_WORKERS and min(len(sc) for sc in sub_chunks) >= min_floor:
        return sub_chunks
    mid = max(ONE_OFFSET, len(chunk_text) // TWO_WORKERS)
    cuts = [m.end() for m in re.finditer(r"[。；！？\n]+", chunk_text) if min_floor <= m.end() <= len(chunk_text) - min_floor]
    best = min(cuts, key=lambda pos: abs(pos - mid)) if cuts else mid
    return [chunk_text[:best].strip(), chunk_text[best:].strip()]


def _append_completed_unit(
    acc: dict[str, Any],
    tag: str,
    pid: str,
    p_txt: str,
    meta: dict[str, Any],
    parsed: dict[str, Any],
) -> None:
    acc["part_ids"].append(pid)
    acc["conv_ids"].append(meta.get("conversation_id"))
    acc["part_char_counts"].append(len(p_txt))
    if meta.get("model"):
        acc["last_model"] = str(meta["model"])
    if meta.get("thinking_level"):
        acc["last_level"] = str(meta["thinking_level"])
    acc["admiss_ok"] = bool(acc["admiss_ok"]) and bool(parsed.get("admissibility_and_quarantine_ok"))
    acc["subgroup_ok"] = bool(acc["subgroup_ok"]) and bool(parsed.get("subgroup_differentiation_and_logic_ok"))
    acc["notes"].extend(f"[{tag}] {n}" for n in parsed.get("domain_accuracy_and_clarity_notes", []))
    acc["blocks"].extend(f"[{tag}] {b}" for b in parsed.get("blocking_findings", []))
    acc["prompt_logs"].append(f"=== PART {tag} ({pid}) ===\n{p_txt}")


def _run_split_subchunks(
    spec: dict[str, str],
    idx: int,
    pid: str,
    context: dict[str, str],
    runner: Callable[..., tuple[dict[str, Any], dict[str, Any]]],
    node_host: str,
    ask_timeout_s: int,
    cooldown_seconds: int,
    continue_id: str | None,
    conv_turns: int,
    cached_parts: dict[str, dict[str, Any]],
    cache_path: Path | None,
    acc: dict[str, Any],
) -> tuple[str | None, int, int, int]:
    docx_sha = context["docx_sha"]
    adm_sha = context["adm_sha"]
    reused_sub = ZERO_IDX
    extra_retries = ONE_OFFSET
    if cooldown_seconds > ZERO_IDX:
        time.sleep(cooldown_seconds)
    sub_chunks = [sc for sc in _split_chunk_for_retry(spec["chunk"]) if sc]
    recorded_subs: list[dict[str, str]] = []
    cur_cont: str | None = None
    cur_turns = ZERO_IDX
    for s_idx, sub_chunk in enumerate(sub_chunks, start=ONE_OFFSET):
        sub_label = f"{spec['label']}.{s_idx}"
        sub_pid = f"{pid}s{s_idx}"
        use_followup = cur_cont is not None and cur_turns < MAX_TURNS_PER_CONVERSATION
        sub_prompt = (
            _format_gemini_followup_prompt(context["docx_name"], docx_sha, sub_chunk, sub_label)
            if use_followup
            else _format_gemini_part_prompt(
                context["docx_name"], docx_sha, adm_sha, context["slim_adm"], context["compact_sub"], sub_chunk, sub_label
            )
        )
        sub_key = _part_cache_key(docx_sha, adm_sha, sub_prompt)
        recorded_subs.append({"sub_key": sub_key, "prompt": sub_prompt})
        sub_hit = _match_cached_chunk_entry(cached_parts, docx_sha, adm_sha, sub_chunk, sub_prompt)
        if sub_hit is not None:
            reused_sub += ONE_OFFSET
            hit_spid = str(sub_hit.get("part_id") or sub_pid)
            _append_completed_unit(acc, f"P{idx}.{s_idx}", hit_spid, sub_prompt, sub_hit["meta"], sub_hit["parsed"])
            cur_cont = hit_spid
            cur_turns += ONE_OFFSET
            continue
        eff_cont = cur_cont if use_followup else None
        try:
            s_meta, s_parsed = _invoke_part_runner(runner, sub_prompt, sub_pid, node_host, ask_timeout_s, eff_cont)
            used_sub_pid = sub_pid
        except UnpersistedPrecommitAbortError:
            extra_retries += ONE_OFFSET
            if cooldown_seconds > ZERO_IDX:
                time.sleep(cooldown_seconds)
            used_sub_pid = f"{sub_pid}r1"
            s_meta, s_parsed = _invoke_part_runner(runner, sub_prompt, used_sub_pid, node_host, ask_timeout_s, eff_cont)
        _store_completed_cache_entry(cached_parts, docx_sha, adm_sha, sub_chunk, sub_prompt, used_sub_pid, s_meta, s_parsed)
        _save_parts_cache(cache_path, docx_sha, adm_sha, cached_parts)
        _append_completed_unit(acc, f"P{idx}.{s_idx}", used_sub_pid, sub_prompt, s_meta, s_parsed)
        cur_cont = used_sub_pid
        cur_turns = (cur_turns + ONE_OFFSET) if eff_cont else ONE_OFFSET
    cached_parts[_part_cache_key(docx_sha, adm_sha, spec["prompt"])] = {"split_subitems": recorded_subs}
    _save_parts_cache(cache_path, docx_sha, adm_sha, cached_parts)
    return cur_cont, cur_turns, reused_sub, extra_retries


def _run_gemini_carbon_high(
    chunk_specs: list[dict[str, str]],
    context: dict[str, str],
    req_id: str,
    node_host: str,
    ask_timeout_s: int,
    cache_path: Path | None = None,
    part_runner: Callable[..., tuple[dict[str, Any], dict[str, Any]]] | None = None,
    cooldown_seconds: int = PRECOMMIT_COOLDOWN_SECONDS,
) -> dict[str, Any]:
    runner = part_runner or _run_gemini_single_part
    docx_sha = context["docx_sha"]
    adm_sha = context["adm_sha"]
    cached_parts = _load_parts_cache(cache_path, docx_sha, adm_sha)
    continuable_ids = _fetch_continuable_request_ids(node_host, SHORT_SSH_TIMEOUT_S) if part_runner is None else None
    acc: dict[str, Any] = {
        "part_ids": [],
        "conv_ids": [],
        "part_char_counts": [],
        "notes": [],
        "blocks": [],
        "prompt_logs": [],
        "admiss_ok": True,
        "subgroup_ok": True,
        "last_model": "4 Carbon",
        "last_level": "high",
    }
    reused_count = ZERO_IDX
    split_retries = ZERO_IDX
    continue_id: str | None = None
    conv_turns = ZERO_IDX
    in_cached_prefix = True

    for idx, spec in enumerate(chunk_specs, start=ONE_OFFSET):
        pid = f"{req_id}-p{idx}"
        anchor_prompt = spec["prompt"]
        followup_prompt = spec.get("followup_prompt") or _format_gemini_followup_prompt(
            context["docx_name"], docx_sha, spec["chunk"], spec["label"]
        )
        hit = _match_cached_chunk_entry(cached_parts, docx_sha, adm_sha, spec["chunk"], anchor_prompt)
        if hit is None:
            hit = _match_cached_chunk_entry(cached_parts, docx_sha, adm_sha, spec["chunk"], followup_prompt)
        if hit is not None:
            reused_count += ONE_OFFSET
            hit_pid = str(hit.get("part_id") or pid)
            _append_completed_unit(acc, f"P{idx}", hit_pid, anchor_prompt if idx == ONE_OFFSET else followup_prompt, hit["meta"], hit["parsed"])
            if in_cached_prefix:
                continue_id = hit_pid
                conv_turns += ONE_OFFSET
            continue

        legacy_split = cached_parts.get(_part_cache_key(docx_sha, adm_sha, anchor_prompt))
        if isinstance(legacy_split, dict) and isinstance(legacy_split.get("split_subitems"), list) and legacy_split["split_subitems"]:
            sub_items = legacy_split["split_subitems"]
            if all(isinstance(si, dict) and _is_completed_cache_entry(cached_parts.get(str(si.get("sub_key") or ""))) for si in sub_items):
                for s_idx, si in enumerate(sub_items, start=ONE_OFFSET):
                    entry = cached_parts[str(si["sub_key"])]
                    reused_count += ONE_OFFSET
                    spid = str(entry.get("part_id") or f"{pid}s{s_idx}")
                    _append_completed_unit(acc, f"P{idx}.{s_idx}", spid, str(si.get("prompt") or ""), entry["meta"], entry["parsed"])
                    if in_cached_prefix:
                        continue_id = spid
                        conv_turns += ONE_OFFSET
                continue

        if in_cached_prefix:
            in_cached_prefix = False
            if continue_id is not None and continuable_ids is not None and continue_id not in continuable_ids:
                continue_id = None
                conv_turns = ZERO_IDX

        use_followup = continue_id is not None and conv_turns < MAX_TURNS_PER_CONVERSATION
        active_prompt = followup_prompt if use_followup else anchor_prompt
        eff_continue = continue_id if use_followup else None
        try:
            meta, parsed = _invoke_part_runner(runner, active_prompt, pid, node_host, ask_timeout_s, eff_continue)
            _store_completed_cache_entry(cached_parts, docx_sha, adm_sha, spec["chunk"], active_prompt, pid, meta, parsed)
            _save_parts_cache(cache_path, docx_sha, adm_sha, cached_parts)
            _append_completed_unit(acc, f"P{idx}", pid, active_prompt, meta, parsed)
            continue_id = pid
            conv_turns = (conv_turns + ONE_OFFSET) if eff_continue else ONE_OFFSET
        except UnpersistedPrecommitAbortError:
            if len(spec["chunk"]) <= MIN_SPLIT_RETRY_BODY_CHARS:
                raise
            continue_id, conv_turns, add_reused, add_splits = _run_split_subchunks(
                spec, idx, pid, context, runner, node_host, ask_timeout_s, cooldown_seconds,
                eff_continue, conv_turns if eff_continue else ZERO_IDX, cached_parts, cache_path, acc,
            )
            reused_count += add_reused
            split_retries += add_splits

    return {
        "provider_family": "google_gemini",
        "source_label": f"Gemini App / 4 Carbon (high) / {node_host} 网页",
        "session_or_request_id": "+".join(acc["part_ids"]),
        "part_request_ids": acc["part_ids"],
        "conversation_ids": acc["conv_ids"],
        "model": acc["last_model"],
        "thinking_level": acc["last_level"],
        "complete": True,
        "saw_peer_review": False,
        "delivery_mode": "committed_session_cumulative_plain_text",
        "part_char_counts": acc["part_char_counts"],
        "cached_parts_reused": reused_count,
        "unpersisted_precommit_split_retries": split_retries,
        "admissibility_and_quarantine_ok": acc["admiss_ok"],
        "subgroup_differentiation_and_logic_ok": acc["subgroup_ok"],
        "domain_accuracy_and_clarity_notes": acc["notes"],
        "blocking_findings": acc["blocks"],
        "prompt_sent": "\n\n".join(acc["prompt_logs"]),
    }


def _load_reusable_codex_partial(partial_path: Path, docx_sha: str, adm_sha: str) -> dict[str, Any] | None:
    if not partial_path.is_file():
        return None
    raw = json.loads(partial_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or not isinstance(raw.get("openai_codex"), dict):
        return None
    codex_obj = dict(raw["openai_codex"])
    if codex_obj.get("complete") is not True:
        return None
    prompt_s = str(codex_obj.get("prompt_sent") or "")
    docx_ok = raw.get("docx_sha256") == docx_sha or codex_obj.get("docx_sha256") == docx_sha or f"docx_sha256: {docx_sha}" in prompt_s
    adm_ok = raw.get("admissibility_ledger_sha256") == adm_sha or codex_obj.get("admissibility_ledger_sha256") == adm_sha or f"admissibility_ledger_sha256: {adm_sha}" in prompt_s
    return codex_obj if (docx_ok and adm_ok) else None


def _run_codex_auditor(prompt: str, workspace: Path, codex_bin: str, codex_model: str, timeout_s: int) -> dict[str, Any]:
    schema = {
        "type": "object",
        "additionalProperties": False,
        "required": [
            "admissibility_and_quarantine_ok",
            "subgroup_differentiation_and_logic_ok",
            "domain_accuracy_and_clarity_notes",
            "blocking_findings",
        ],
        "properties": {
            "admissibility_and_quarantine_ok": {"type": "boolean"},
            "subgroup_differentiation_and_logic_ok": {"type": "boolean"},
            "domain_accuracy_and_clarity_notes": {"type": "array", "items": {"type": "string"}},
            "blocking_findings": {"type": "array", "items": {"type": "string"}},
        },
    }
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        schema_p = td_path / "audit_schema.json"
        out_p = td_path / "codex_out.json"
        schema_p.write_text(json.dumps(schema), encoding="utf-8")
        cmd = [
            codex_bin, "exec", "-s", "read-only", "--skip-git-repo-check", "--ephemeral",
            "-C", str(workspace), "--output-schema", str(schema_p), "-o", str(out_p),
        ]
        if codex_model.strip():
            cmd.extend(["-m", codex_model.strip()])
        cmd.append("-")
        proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8", timeout=timeout_s, check=False)
        if proc.returncode != ZERO_IDX or not out_p.is_file():
            raise RuntimeError(f"Codex exec failed (rc={proc.returncode}): {proc.stdout}\n{proc.stderr}")
        parsed = _extract_json_object(out_p.read_text(encoding="utf-8"))
        return {
            "provider_family": "openai_codex",
            "source_label": f"OpenAI Codex CLI / {codex_model or 'config-default'} (read-only)",
            "session_or_request_id": f"codex-{uuid.uuid4().hex[:HEX_SLICE_CODEX]}",
            "model": codex_model.strip() or "gpt-6-astra",
            "sandbox": "read-only",
            "complete": True,
            "saw_peer_review": False,
            "prompt_sent": prompt,
            **parsed,
        }


def main(argv: list[str] | None = None) -> int:
    """Dispatch dual heterogeneous final audits concurrently (cumulative Carbon High + Codex)."""
    parser = argparse.ArgumentParser(description="Run independent Gemini 4 Carbon (high) + Codex final reviews.")
    parser.add_argument("--docx", type=Path, required=True)
    parser.add_argument("--admissibility-ledger", type=Path, required=True)
    parser.add_argument("--subgroup-ledger", type=Path, default=None)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--gemini-node", default="node02")
    parser.add_argument("--request-id", default=None)
    parser.add_argument("--codex-bin", default=WIN_CODEX_CMD)
    parser.add_argument("--codex-model", default="gpt-6-astra")
    parser.add_argument("--max-gemini-body-chars", type=int, default=MAX_GEMINI_BODY_CHARS_PER_PART)
    parser.add_argument("--max-gemini-followup-chars", type=int, default=MAX_GEMINI_FOLLOWUP_BODY_CHARS)
    parser.add_argument("--timeout-seconds", type=int, default=DEFAULT_CLI_TIMEOUT_S)
    parser.add_argument("--no-cache", action="store_true")
    args = parser.parse_args(argv)

    docx_sha = _sha256_file(args.docx)
    adm_sha = _sha256_file(args.admissibility_ledger)
    cache_path = None if args.no_cache else args.out.with_suffix(".gemini_parts_cache.json")
    existing_cache = _load_parts_cache(cache_path, docx_sha, adm_sha)
    live_continuable = _fetch_continuable_request_ids(args.gemini_node, SHORT_SSH_TIMEOUT_S)
    chunk_specs, gem_ctx = _prepare_gemini_chunk_specs(
        args.docx,
        docx_sha,
        args.admissibility_ledger,
        adm_sha,
        args.subgroup_ledger,
        max_body_chars=args.max_gemini_body_chars,
        followup_max_chars=args.max_gemini_followup_chars,
        cached_parts=existing_cache,
        continuable_ids=live_continuable,
    )
    codex_prompt = _build_audit_prompt(args.docx, docx_sha, args.admissibility_ledger, adm_sha, args.subgroup_ledger, args.workspace)
    req_id = args.request_id or f"sciword-audit-{uuid.uuid4().hex[:HEX_SLICE_REQ]}"
    partial_p = args.out.with_suffix(".codex_partial.json")

    gem_res: dict[str, Any] | None = None
    codex_res: dict[str, Any] | None = None if args.no_cache else _load_reusable_codex_partial(partial_p, docx_sha, adm_sha)
    errors: list[str] = []
    with ThreadPoolExecutor(max_workers=TWO_WORKERS) as ex:
        fut_gem = ex.submit(
            _run_gemini_carbon_high, chunk_specs, gem_ctx, req_id, args.gemini_node, args.timeout_seconds, cache_path
        )
        fut_cod = (
            None
            if codex_res is not None
            else ex.submit(_run_codex_auditor, codex_prompt, args.workspace, args.codex_bin, args.codex_model, args.timeout_seconds)
        )
        if fut_cod is not None:
            try:
                codex_res = fut_cod.result()
            except Exception as exc:  # noqa: BLE001
                errors.append(f"openai_codex: {exc}")
        try:
            gem_res = fut_gem.result()
        except Exception as exc:  # noqa: BLE001
            errors.append(f"gemini_carbon_high: {exc}")

    if gem_res is None and codex_res is not None:
        partial_p.write_text(
            json.dumps(
                {"docx_sha256": docx_sha, "admissibility_ledger_sha256": adm_sha, "openai_codex": codex_res},
                ensure_ascii=False,
                indent=JSON_INDENT_SPACES,
            )
            + "\n",
            encoding="utf-8",
        )
    if errors or gem_res is None or codex_res is None:
        raise RuntimeError("Heterogeneous review failed: " + " | ".join(errors))

    payload = {
        "docx_sha256": docx_sha,
        "admissibility_ledger_sha256": adm_sha,
        "gemini_carbon_high": {**gem_res, "docx_sha256": docx_sha, "admissibility_ledger_sha256": adm_sha},
        "openai_codex": {**codex_res, "docx_sha256": docx_sha, "admissibility_ledger_sha256": adm_sha},
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=JSON_INDENT_SPACES) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "heterogeneous_review_written": str(args.out),
                "gemini_parts": len(payload["gemini_carbon_high"]["part_request_ids"]),
                "gemini_cached_reused": payload["gemini_carbon_high"]["cached_parts_reused"],
                "gemini_split_retries": payload["gemini_carbon_high"]["unpersisted_precommit_split_retries"],
                "gemini_blocking": len(payload["gemini_carbon_high"]["blocking_findings"]),
                "codex_blocking": len(payload["openai_codex"]["blocking_findings"]),
            },
            ensure_ascii=False,
        )
    )
    return ZERO_IDX


if __name__ == "__main__":
    raise SystemExit(main())
