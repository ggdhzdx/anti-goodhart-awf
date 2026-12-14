#!/usr/bin/env python3
"""Lightweight CLI for `pomodoro-task-slicer` (O(N) ledger check + pre-writing jargon prevention, zero rglob, zero readonly airlock)."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from context_spine import (
    DEFAULT_MAX_TOKENS,
    SPINE_CACHE_FILENAME,
    build_context_spine,
    check_scoped_edit_orphans,
)

MAX_INPUT_FILES_PER_STEP = 12
RECOMMENDED_INPUT_FILES = 6
MAX_PROMPT_LINES = 30
MAX_RETRIES_PER_STEP = 2
ZERO_COUNT = 0
ONE_COUNT = 1
SIBLING_LOOP_RE = re.compile(r"_r[2-9]\d*$|_final$")

UNIVERSAL_PROJECT_IDIOM_RE = re.compile(
    r"(?:"
    r"高斯核?屋顶|屋顶包络深度|局部屋顶模型|帐篷阴影"
    r"|桥键退休|假退休|漏氧|补氧|第\s*0\s*阶段|子阶段\s*3[abAB]"
    r"|FIRE\s*抛光|两级\s*FIRE\s*抛光|拓扑纯化|广义二元环纯化|保护淬火"
    r"|分层切簇|刚性模板拼合|折内特征|折外固定|盒心参考射线"
    r"|延跑|起跳时刻|死端单锚定|闭环硬挤|单列观测|双口径对比"
    r")"
)
CODE_FILE_IN_PROSE_RE = re.compile(
    r"(?:final-polished|[A-Za-z0-9_-]+-rc\d+(?:-[A-Za-z0-9_.-]+)*\.(?:json|py|f90|dat)"
    r"|\b[A-Za-z0-9_-]+\.(?:f90|py|pyc|dat|json)\b)"
)


def _load_ledger(project_dir: Path) -> dict[str, Any]:
    lp = project_dir / "EXECUTION_LEDGER.json"
    if not lp.is_file():
        raise FileNotFoundError(f"Missing EXECUTION_LEDGER.json in {project_dir}")
    return json.loads(lp.read_text(encoding="utf-8"))


def _save_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _default_glossary_template(project_id: str) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "project_id": project_id,
        "purpose": "Pre-writing Source-Side Jargon Prevention Ledger: translate all script/workflow nicknames into standard scientific terms BEFORE drafting prose or flowcharts.",
        "symbol_glossary": [
            {
                "symbol": "EXAMPLE_SYM",
                "meaning_zh": "首次出现前在此定义全局简写与符号的物理/化学含义",
                "definition_or_formula": "写明数学定义、截断判据或参考态设定",
            }
        ],
        "code_to_physics_map": [
            {
                "internal_idiom": "example_script_nickname",
                "standard_term_zh": "对应的标准计算化学/数值算法专业表述",
                "physics_explanation": "向未读过源码的外部同行解释该步骤的数学或物理动作",
            }
        ],
        "banned_project_idioms": [],
        "allowed_code_context_keys": [
            "s3_repro_rows",
            "module_entry",
            "workflow_id",
        ],
    }


def cmd_init(project_dir: Path, with_glossary: bool = False) -> int:
    project_dir.mkdir(parents=True, exist_ok=True)
    lp = project_dir / "EXECUTION_LEDGER.json"
    if lp.is_file():
        print(f"SKIP: {lp} already exists")
    else:
        template = {
            "project_id": project_dir.name,
            "mode": "pomodoro-task-slicer",
            "anti_loop_rules": {
                "forbid_sibling_r2_dirs": True,
                "max_retries_per_step": MAX_RETRIES_PER_STEP,
                "max_prompt_lines": MAX_PROMPT_LINES,
                "require_prewriting_glossary": bool(with_glossary),
            },
            "steps": [
                {
                    "pomo_id": "POMO-00",
                    "title_zh": "写前建立术语字典与源码黑话物理翻译表",
                    "input_files": [],
                    "prompt_lines": 15,
                    "output_artifact": "GLOSSARY_AND_JARGON_MAP.json",
                    "retry_count": 0,
                    "status": "PENDING",
                },
                {
                    "pomo_id": "POMO-01",
                    "title_zh": "微任务 1",
                    "input_files": ["GLOSSARY_AND_JARGON_MAP.json"],
                    "prompt_lines": 15,
                    "output_artifact": "",
                    "retry_count": 0,
                    "status": "PENDING",
                },
            ],
        }
        _save_json(lp, template)
        print(f"INITIALIZED: {lp}")

    gp = project_dir / "GLOSSARY_AND_JARGON_MAP.json"
    if with_glossary and not gp.is_file():
        _save_json(gp, _default_glossary_template(project_dir.name))
        print(f"INITIALIZED: {gp}")
    return ZERO_COUNT


def cmd_mark(project_dir: Path, pomo_id: str, status: str, artifact: str | None, inc_retry: bool) -> int:
    data = _load_ledger(project_dir)
    found = False
    for step in data.get("steps", []):
        if step.get("pomo_id") == pomo_id:
            step["status"] = status
            if artifact is not None:
                step["output_artifact"] = artifact
            if inc_retry:
                if "retry_count" not in step or not isinstance(step["retry_count"], int) or isinstance(step["retry_count"], bool):
                    raise ValueError(f"{pomo_id}: missing integer field `retry_count`")
                step["retry_count"] = step["retry_count"] + 1
            found = True
            break
    if not found:
        raise ValueError(f"Unknown pomo_id: {pomo_id}")
    _save_json(project_dir / "EXECUTION_LEDGER.json", data)
    print(f"MARKED {pomo_id} -> {status}")
    return ZERO_COUNT


def _iter_json_text(obj: Any, allowed_keys: set[str], path: str = "") -> list[tuple[str, str]]:
    items: list[tuple[str, str]] = []
    if isinstance(obj, str):
        items.append((path, obj))
    elif isinstance(obj, list):
        for idx, val in enumerate(obj):
            items.extend(_iter_json_text(val, allowed_keys, f"{path}[{idx}]"))
    elif isinstance(obj, dict):
        for key, val in obj.items():
            if key in allowed_keys:
                continue
            nxt = f"{path}.{key}" if path else key
            items.extend(_iter_json_text(val, allowed_keys, nxt))
    return items


def _scan_text_for_jargon(
    loc: str,
    text: str,
    banned_custom: list[str],
    check_code_files: bool,
) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    seen_tokens: set[str] = set()
    for m_uni in UNIVERSAL_PROJECT_IDIOM_RE.finditer(text):
        tok = m_uni.group(ZERO_COUNT)
        if tok not in seen_tokens:
            seen_tokens.add(tok)
            findings.append({"loc": loc, "kind": "project_idiom", "token": tok})
    for custom in banned_custom:
        if custom and custom in text and custom not in seen_tokens:
            seen_tokens.add(custom)
            findings.append({"loc": loc, "kind": "banned_project_idiom", "token": custom})
    if check_code_files:
        for m_cf in CODE_FILE_IN_PROSE_RE.finditer(text):
            tok = m_cf.group(ZERO_COUNT)
            if tok not in seen_tokens:
                seen_tokens.add(tok)
                findings.append({"loc": loc, "kind": "raw_code_filename_in_prose", "token": tok})
    return findings


def _load_glossary_rules(project_dir: Path) -> tuple[bool, list[str], set[str]]:
    gp = project_dir / "GLOSSARY_AND_JARGON_MAP.json"
    if not gp.is_file():
        return False, [], {"s3_repro_rows", "module_entry", "workflow_id"}
    gdata = json.loads(gp.read_text(encoding="utf-8"))
    custom = [str(x).strip() for x in gdata.get("banned_project_idioms", []) if str(x).strip()]
    for entry in gdata.get("code_to_physics_map", []):
        if isinstance(entry, dict):
            idiom = str(entry.get("internal_idiom", "")).strip()
            if idiom and idiom != "example_script_nickname" and idiom not in custom:
                custom.append(idiom)
    allowed_keys = {str(x) for x in gdata.get("allowed_code_context_keys", ["s3_repro_rows", "module_entry", "workflow_id"])}
    return True, custom, allowed_keys


def _scan_one_artifact(
    fp: Path,
    project_dir: Path,
    banned_custom: list[str],
    allowed_keys: set[str],
) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    try:
        rel = fp.relative_to(project_dir).as_posix()
    except ValueError:
        rel = fp.name
    if fp.suffix == ".json":
        payload = json.loads(fp.read_text(encoding="utf-8"))
        for sub_path, s_val in _iter_json_text(payload, allowed_keys):
            findings.extend(_scan_text_for_jargon(f"{rel}:{sub_path}", s_val, banned_custom, check_code_files=True))
    elif fp.suffix == ".py":
        lines = fp.read_text(encoding="utf-8").splitlines()
        for ln_no, line in enumerate(lines, 1):
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            if any(marker in line for marker in ("_draw_box", "_arrow", "set_title", "add_para", "add_table", "add_h")):
                findings.extend(_scan_text_for_jargon(f"{rel}:L{ln_no}", line, banned_custom, check_code_files=False))
    else:
        lines = fp.read_text(encoding="utf-8").splitlines()
        for ln_no, line in enumerate(lines, 1):
            findings.extend(_scan_text_for_jargon(f"{rel}:L{ln_no}", line, banned_custom, check_code_files=True))
    return findings


def cmd_preflight_jargon(project_dir: Path, targets: list[Path], require_glossary: bool) -> int:
    """Fail-fast pre-writing check blocking project jargon before figure rendering or DOCX assembly."""
    glossary_present, banned_custom, allowed_keys = _load_glossary_rules(project_dir)
    issues: list[str] = []
    if require_glossary and not glossary_present:
        issues.append("Missing GLOSSARY_AND_JARGON_MAP.json; build pre-writing physical term map first.")

    findings: list[dict[str, str]] = []
    for raw_t in targets:
        fp = raw_t if raw_t.is_absolute() else (project_dir / raw_t)
        if not fp.is_file():
            issues.append(f"Missing target file for jargon preflight: {fp}")
            continue
        findings.extend(_scan_one_artifact(fp, project_dir, banned_custom, allowed_keys))

    passed = (len(issues) == ZERO_COUNT) and (len(findings) == ZERO_COUNT)
    out = {
        "pass": passed,
        "glossary_present": glossary_present,
        "files_checked": len(targets),
        "finding_count": len(findings),
        "findings": findings[:30],
        "issues": issues,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return ZERO_COUNT if passed else 1


def cmd_verify(project_dir: Path) -> int:
    data = _load_ledger(project_dir)
    issues: list[str] = []
    if SIBLING_LOOP_RE.search(project_dir.name):
        issues.append(f"Project dir `{project_dir.name}` uses forbidden `_rX/_final` loop suffix.")

    steps = data.get("steps", [])
    if not steps:
        issues.append("EXECUTION_LEDGER.json has 0 steps.")

    for st in steps:
        pid = st.get("pomo_id", "?")
        n_in = len(st.get("input_files", []))
        raw_lines = st.get("prompt_lines")
        raw_retries = st.get("retry_count")
        if not isinstance(raw_lines, int) or isinstance(raw_lines, bool) or raw_lines < ZERO_COUNT:
            issues.append(f"{pid}: missing non-negative integer `prompt_lines`")
            p_lines = -1
        else:
            p_lines = raw_lines
        if not isinstance(raw_retries, int) or isinstance(raw_retries, bool) or raw_retries < ZERO_COUNT:
            issues.append(f"{pid}: missing non-negative integer `retry_count`")
            retries = -1
        else:
            retries = raw_retries
        if n_in > MAX_INPUT_FILES_PER_STEP:
            issues.append(f"{pid}: too many input_files ({n_in} > {MAX_INPUT_FILES_PER_STEP})")
        elif n_in > RECOMMENDED_INPUT_FILES:
            print(f"NOTE {pid}: {n_in} inputs (> {RECOMMENDED_INPUT_FILES} recommended for ultra-short context)")
        if p_lines > MAX_PROMPT_LINES:
            issues.append(f"{pid}: prompt_lines {p_lines} exceeds {MAX_PROMPT_LINES}")
        if retries > MAX_RETRIES_PER_STEP:
            issues.append(f"{pid}: retry_count {retries} exceeds cap {MAX_RETRIES_PER_STEP}")
        out_art = str(st.get("output_artifact") or "").strip()
        if st.get("status") == "DONE" and out_art:
            art_p = project_dir / out_art
            if not art_p.exists():
                issues.append(f"{pid}: DONE but missing output_artifact `{out_art}`")

    res = {
        "pass": len(issues) == ZERO_COUNT,
        "project_id": data.get("project_id"),
        "steps_total": len(steps),
        "steps_done": sum(1 for s in steps if s.get("status") == "DONE"),
        "issues": issues,
    }
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return ZERO_COUNT if res["pass"] else 1


def cmd_context_spine(
    project_dir: Path,
    manuscript_path: Path,
    section: str,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    force: bool = False,
    check_revised: Path | None = None,
) -> int:
    """Build or load SHA-256 cached CONTEXT_SPINE.json and optionally guard revised text."""
    resolved_ms = manuscript_path if manuscript_path.is_absolute() else (project_dir / manuscript_path)
    if not resolved_ms.is_file() and manuscript_path.is_file():
        resolved_ms = manuscript_path
    try:
        spine = build_context_spine(
            manuscript_path=resolved_ms,
            target_section=section,
            max_tokens=max_tokens,
            project_dir=project_dir,
            force_rebuild=force,
        )
    except (FileNotFoundError, ValueError) as exc:
        err_out = {"pass": False, "error": str(exc)}
        print(json.dumps(err_out, ensure_ascii=False, indent=2))
        return ONE_COUNT

    orphan_report: dict[str, Any] | None = None
    passed = True
    if check_revised is not None:
        rev_path = check_revised if check_revised.is_absolute() else (project_dir / check_revised)
        if not rev_path.is_file() and check_revised.is_file():
            rev_path = check_revised
        if not rev_path.is_file():
            err_out = {"pass": False, "error": f"Revised section file not found: {rev_path}"}
            print(json.dumps(err_out, ensure_ascii=False, indent=2))
            return ONE_COUNT
        revised_text = rev_path.read_text(encoding="utf-8")
        orphan_report = check_scoped_edit_orphans(spine, revised_text)
        passed = bool(orphan_report["pass"])

    summary: dict[str, Any] = {
        "pass": passed,
        "spine_path": str(project_dir / SPINE_CACHE_FILENAME),
        "cache_status": spine["cache_status"],
        "source_sha256": spine["source_sha256"],
        "target_section": spine["target_section"],
        "token_estimate": spine["token_estimate"],
        "max_tokens": spine["max_tokens"],
        "within_budget": spine["within_budget"],
        "downstream_dependency_count": len(spine["downstream_dependencies"]),
    }
    if orphan_report is not None:
        summary["orphan_check"] = orphan_report
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return ZERO_COUNT if passed else ONE_COUNT


def main() -> int:
    parser = argparse.ArgumentParser(description="Lightweight Micro-Step Pomodoro Slicer & Pre-Writing Jargon Prevention CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init")
    p_init.add_argument("project_dir", type=Path)
    p_init.add_argument("--with-glossary", action="store_true", help="Also initialize GLOSSARY_AND_JARGON_MAP.json before drafting")

    p_mark = sub.add_parser("mark")
    p_mark.add_argument("project_dir", type=Path)
    p_mark.add_argument("--pomo-id", required=True)
    p_mark.add_argument("--status", required=True, choices=["PENDING", "IN_PROGRESS", "DONE", "FAILED"])
    p_mark.add_argument("--artifact", default=None)
    p_mark.add_argument("--inc-retry", action="store_true")

    p_pj = sub.add_parser("preflight-jargon")
    p_pj.add_argument("project_dir", type=Path)
    p_pj.add_argument("targets", nargs="+", type=Path)
    p_pj.add_argument("--require-glossary", action="store_true")

    p_cs = sub.add_parser("context-spine")
    p_cs.add_argument("project_dir", type=Path)
    p_cs.add_argument("manuscript", type=Path)
    p_cs.add_argument("--section", required=True, help="Target section heading for scoped edit")
    p_cs.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS)
    p_cs.add_argument("--force", action="store_true", help="Force rebuild ignoring SHA-256 cache")
    p_cs.add_argument("--check-revised", type=Path, default=None, help="Optional revised section text file for Class B orphan check")

    p_ver = sub.add_parser("verify")
    p_ver.add_argument("project_dir", type=Path)

    args = parser.parse_args()
    if args.cmd == "init":
        return cmd_init(args.project_dir, with_glossary=bool(args.with_glossary))
    if args.cmd == "mark":
        return cmd_mark(args.project_dir, args.pomo_id, args.status, args.artifact, args.inc_retry)
    if args.cmd == "preflight-jargon":
        return cmd_preflight_jargon(args.project_dir, list(args.targets), require_glossary=bool(args.require_glossary))
    if args.cmd == "context-spine":
        return cmd_context_spine(
            project_dir=args.project_dir,
            manuscript_path=args.manuscript,
            section=args.section,
            max_tokens=args.max_tokens,
            force=bool(args.force),
            check_revised=args.check_revised,
        )
    return cmd_verify(args.project_dir)


if __name__ == "__main__":
    raise SystemExit(main())
