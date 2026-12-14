#!/usr/bin/env python3
"""Restrained Three-Tier Lossless Clarity Checker for AWF SciWord (edit-scientific-article).

Design contract (Prevention-First, Soft Style Warnings, Objective Hard Gates Only):
  - Soft Warnings (non-blocking, exit code 0 unless --strict-length is passed):
      Long dense sentences (>65 visible chars in overview blocks, >85 in body blocks).
  - Objective Hard Errors (blocking, exit code 1):
      1. Unintended loss of display equations or multi-digit/decimal numeric tokens
         when --baseline is supplied for a plain-language rewrite.
      2. Accidental duplicate-word typos (e.g., repeated Chinese words from edits).
      3. Unbalanced {{OMML...}} placeholders or raw LaTeX commands leaked outside math.
      4. Banned project idioms when --jargon-ledger is supplied.

Supports .json, .md, .txt, and .docx using Python standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

ZERO_COUNT = 0
ONE_COUNT = 1
SINGLE_DIGIT_LEN = 1
DEFAULT_OVERVIEW_WARN_LEN = 65
DEFAULT_BODY_WARN_LEN = 85
MAX_REPORTED_ITEMS = 6
SNIPPET_LEN = 48
CONTEXT_BEFORE = 10
CONTEXT_AFTER = 18

OMML_TOKEN_RE = re.compile(r"\{\{OMML(?:_INLINE)?:.*?\}\}+")
INLINE_MATH_RE = re.compile(r"\$\$[\s\S]*?\$\$|\$[^$\n]+?\$|\\\[[\s\S]*?\\\]|\\\([\s\S]*?\\\)")
DISPLAY_MATH_RE = re.compile(r"\$\$([\s\S]*?)\$\$|\\\[([\s\S]*?)\\\]")
NUM_TOKEN_RE = re.compile(r"(?<![A-Za-z_])(\d+(?:\.\d+)?)(?![A-Za-z_])")
VER_TOKEN_RE = re.compile(r"\b\d+\.\d+\.\d+-rc\.\d+\b")
LABEL_REF_RE = re.compile(r"(?:式\s*\(\d+-\d+\)|表\s*\d+-\d+|图\s*\d+-\d+|Eq\.\s*\(\d+-\d+\))")
DUP_ZH_RE = re.compile(r"([\u4e00-\u9fff]{2,4})\s*\1")
RAW_LATEX_RE = re.compile(
    r"\\(?:mathrm|text|frac|sum|int|le|ge|approx|cdot|times|vec|sigma|theta|rho|Delta|alpha|beta|gamma)"
)
SENT_SPLIT_RE = re.compile(r"[。！？；\n]+")
ALLOWED_REDUPLICATIONS = frozenset({"一步", "逐层", "逐个", "一层"})
DOCX_NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}


def _extract_json_strings(obj: Any, skip_keys: frozenset[str] = frozenset()) -> list[str]:
    out: list[str] = []
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, list):
        for item in obj:
            out.extend(_extract_json_strings(item, skip_keys))
    elif isinstance(obj, dict):
        for key, val in obj.items():
            if key == "stage_num" or key in skip_keys:
                continue
            out.extend(_extract_json_strings(val, skip_keys))
    return out


def _read_docx_paragraphs(path: Path) -> list[str]:
    with zipfile.ZipFile(path, "r") as zf:
        xml_bytes = zf.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    paras: list[str] = []
    for p_el in root.findall(".//w:p", DOCX_NS):
        texts = [t_el.text for t_el in p_el.findall(".//w:t", DOCX_NS) if t_el.text]
        joined = "".join(texts).strip()
        if joined:
            paras.append(joined)
    return paras


def _load_document_sections(path: Path) -> dict[str, Any]:
    suffix = path.suffix.lower()
    if suffix == ".json":
        obj = json.loads(path.read_text(encoding="utf-8"))
        display_eqs: list[str] = []
        overview_blocks: list[tuple[str, str]] = []
        body_blocks: list[tuple[str, str]] = []
        if isinstance(obj, dict) and "s2_subsections" in obj:
            for idx, para in enumerate(obj.get("s1_logic_paras", []), ONE_COUNT):
                overview_blocks.append((f"overview P{idx}", str(para)))
            for s_idx, sub in enumerate(obj.get("s2_subsections", []), ONE_COUNT):
                eq_txt = str(sub.get("eq_latex", "")).strip()
                if eq_txt:
                    display_eqs.append(eq_txt)
                for p_idx, para in enumerate(sub.get("paras", []), ONE_COUNT):
                    body_blocks.append((f"sec.{s_idx} P{p_idx}", str(para)))
            for p_idx, para in enumerate(obj.get("s3_repro_paras", []), ONE_COUNT):
                body_blocks.append((f"repro P{p_idx}", str(para)))
            for p_idx, para in enumerate(obj.get("s4_scale_paras", []), ONE_COUNT):
                body_blocks.append((f"scale P{p_idx}", str(para)))
        else:
            for idx, text in enumerate(_extract_json_strings(obj, frozenset({"eq_latex"})), ONE_COUNT):
                body_blocks.append((f"item {idx}", text))
        all_prose = _extract_json_strings(obj, frozenset({"eq_latex"}))
        all_strings = _extract_json_strings(obj)
        return {
            "all_strings": all_strings,
            "prose_strings": all_prose,
            "overview_blocks": overview_blocks,
            "body_blocks": body_blocks,
            "display_equations": display_eqs,
        }

    if suffix == ".docx":
        paras = _read_docx_paragraphs(path)
        body_blocks = [(f"para {idx}", txt) for idx, txt in enumerate(paras, ONE_COUNT)]
        return {
            "all_strings": paras,
            "prose_strings": paras,
            "overview_blocks": [],
            "body_blocks": body_blocks,
            "display_equations": [],
        }

    raw_text = path.read_text(encoding="utf-8")
    display_eqs = [
        (m.group(ONE_COUNT) or m.group(ONE_COUNT + ONE_COUNT) or "").strip()
        for m in DISPLAY_MATH_RE.finditer(raw_text)
        if (m.group(ONE_COUNT) or m.group(ONE_COUNT + ONE_COUNT) or "").strip()
    ]
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    body_blocks = [(f"line {idx}", ln) for idx, ln in enumerate(lines, ONE_COUNT)]
    return {
        "all_strings": [raw_text],
        "prose_strings": lines,
        "overview_blocks": [],
        "body_blocks": body_blocks,
        "display_equations": display_eqs,
    }


def _visible_length(sentence: str) -> int:
    collapsed = OMML_TOKEN_RE.sub("XXXX", sentence)
    collapsed = INLINE_MATH_RE.sub("XXXX", collapsed)
    return len(collapsed.strip())


def _extract_numeric_tokens(strings: list[str]) -> set[str]:
    nums: set[str] = set()
    for text in strings:
        cleaned = LABEL_REF_RE.sub("", text)
        cleaned = VER_TOKEN_RE.sub("", cleaned)
        for match in NUM_TOKEN_RE.finditer(cleaned):
            val = match.group(ONE_COUNT)
            if len(val) == SINGLE_DIGIT_LEN:
                continue
            nums.add(val)
    return nums


def _check_omml_and_latex(text: str) -> list[str]:
    errs: list[str] = []
    idx = ZERO_COUNT
    total = len(text)
    outside: list[str] = []
    while idx < total:
        if text.startswith("{{OMML_INLINE:", idx) or text.startswith("{{OMML:", idx):
            depth = ZERO_COUNT
            pos = idx
            matched = False
            while pos < total:
                ch = text[pos]
                if ch == "{":
                    depth += ONE_COUNT
                elif ch == "}":
                    depth -= ONE_COUNT
                    if depth == ZERO_COUNT:
                        matched = True
                        break
                pos += ONE_COUNT
            if not matched:
                errs.append(f"Unclosed OMML token near: {text[idx : idx + SNIPPET_LEN]}")
                break
            idx = pos + ONE_COUNT
            continue
        outside.append(text[idx])
        idx += ONE_COUNT
    plain = INLINE_MATH_RE.sub("", "".join(outside))
    if "{{OMML" in plain or "}}" in plain:
        errs.append(f"Stray OMML brace outside token: {plain[:SNIPPET_LEN]}")
    match = RAW_LATEX_RE.search(plain)
    if match:
        start = max(ZERO_COUNT, match.start() - CONTEXT_BEFORE)
        end = match.end() + CONTEXT_AFTER
        errs.append(f"Raw LaTeX outside math: {match.group(ZERO_COUNT)} in {plain[start:end]}")
    return errs


def evaluate_lossless_clarity(
    target_path: Path,
    baseline_path: Path | None = None,
    jargon_ledger_path: Path | None = None,
    overview_warn_len: int = DEFAULT_OVERVIEW_WARN_LEN,
    body_warn_len: int = DEFAULT_BODY_WARN_LEN,
    strict_length: bool = False,
) -> dict[str, Any]:
    """Audit target document with non-blocking style warnings and objective hard error gates."""
    rev = _load_document_sections(target_path)
    errors: list[str] = []
    warnings: list[str] = []

    display_eq_summary = "n/a"
    numeric_summary = "n/a"

    if baseline_path is not None:
        base = _load_document_sections(baseline_path)
        base_eqs = base["display_equations"]
        rev_eqs = rev["display_equations"]
        lost_eqs = [eq for eq in base_eqs if eq not in rev_eqs]
        display_eq_summary = f"{len(base_eqs) - len(lost_eqs)}/{len(base_eqs)}"
        for eq in lost_eqs[:MAX_REPORTED_ITEMS]:
            errors.append(f"Lost or altered display equation: {eq[:SNIPPET_LEN]}")

        base_nums = _extract_numeric_tokens(base["all_strings"])
        rev_nums = _extract_numeric_tokens(rev["all_strings"])
        missing_nums = sorted(base_nums - rev_nums)
        numeric_summary = f"{len(base_nums) - len(missing_nums)}/{len(base_nums)}"
        if missing_nums:
            errors.append(f"Missing numeric tokens ({len(missing_nums)}): {missing_nums[:MAX_REPORTED_ITEMS]}")

    dup_hits: list[str] = []
    for text in rev["prose_strings"]:
        plain = INLINE_MATH_RE.sub("", OMML_TOKEN_RE.sub("", text))
        for match in DUP_ZH_RE.finditer(plain):
            word = match.group(ONE_COUNT)
            if word in ALLOWED_REDUPLICATIONS:
                continue
            start = max(ZERO_COUNT, match.start() - CONTEXT_BEFORE)
            end = match.end() + CONTEXT_AFTER
            dup_hits.append(f"{match.group(ZERO_COUNT)} -> {plain[start:end]}")
    if dup_hits:
        errors.append(f"Duplicate-word typos ({len(dup_hits)}): {dup_hits[:MAX_REPORTED_ITEMS]}")

    omml_errs: list[str] = []
    for text in rev["prose_strings"]:
        omml_errs.extend(_check_omml_and_latex(text))
    if omml_errs:
        errors.append(f"OMML/LaTeX syntax errors ({len(omml_errs)}): {omml_errs[:MAX_REPORTED_ITEMS]}")

    if jargon_ledger_path is not None:
        ledger = json.loads(jargon_ledger_path.read_text(encoding="utf-8"))
        banned = [str(tok) for tok in ledger.get("banned_project_idioms", []) if str(tok).strip()]
        blob = "\n".join(rev["prose_strings"])
        jargon_hits = [tok for tok in banned if tok in blob]
        if jargon_hits:
            errors.append(f"Banned project idioms ({len(jargon_hits)}): {jargon_hits[:MAX_REPORTED_ITEMS]}")

    long_warnings: list[str] = []
    for loc, text in rev["overview_blocks"]:
        for sent in SENT_SPLIT_RE.split(text):
            sent_clean = sent.strip()
            if not sent_clean:
                continue
            vlen = _visible_length(sent_clean)
            if vlen > overview_warn_len:
                long_warnings.append(f"{loc} ({vlen}c > {overview_warn_len}): {sent_clean[:SNIPPET_LEN]}...")

    for loc, text in rev["body_blocks"]:
        for sent in SENT_SPLIT_RE.split(text):
            sent_clean = sent.strip()
            if not sent_clean:
                continue
            vlen = _visible_length(sent_clean)
            if vlen > body_warn_len:
                long_warnings.append(f"{loc} ({vlen}c > {body_warn_len}): {sent_clean[:SNIPPET_LEN]}...")

    if long_warnings:
        msg = f"Dense long sentences ({len(long_warnings)}): " + " | ".join(long_warnings[:MAX_REPORTED_ITEMS])
        if strict_length:
            errors.append(msg)
        else:
            warnings.append(msg)

    return {
        "pass": len(errors) == ZERO_COUNT,
        "target": str(target_path),
        "baseline": str(baseline_path) if baseline_path is not None else None,
        "display_equations_preserved": display_eq_summary,
        "numeric_tokens_preserved": numeric_summary,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Three-tier lossless clarity checker (soft style warnings, objective hard gates only)."
    )
    parser.add_argument("target", type=Path, help="Target document (.json, .md, .txt, or .docx)")
    parser.add_argument("--baseline", type=Path, default=None, help="Optional original baseline for conservation check")
    parser.add_argument("--jargon-ledger", type=Path, default=None, help="Optional GLOSSARY_AND_JARGON_MAP.json")
    parser.add_argument("--overview-warn-len", type=int, default=DEFAULT_OVERVIEW_WARN_LEN)
    parser.add_argument("--body-warn-len", type=int, default=DEFAULT_BODY_WARN_LEN)
    parser.add_argument("--strict-length", action="store_true", help="Promote long-sentence warnings to hard errors")
    args = parser.parse_args()

    report = evaluate_lossless_clarity(
        target_path=args.target,
        baseline_path=args.baseline,
        jargon_ledger_path=args.jargon_ledger,
        overview_warn_len=args.overview_warn_len,
        body_warn_len=args.body_warn_len,
        strict_length=args.strict_length,
    )
    print(json.dumps(report, ensure_ascii=False, indent=ONE_COUNT + ONE_COUNT))
    return ZERO_COUNT if report["pass"] else ONE_COUNT


if __name__ == "__main__":
    raise SystemExit(main())
