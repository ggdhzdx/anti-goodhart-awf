#!/usr/bin/env python3
"""
Deterministic manuscript revision invariant & AI-tell auditor for AWF SciWord
(`skill.edit-scientific-article@1.0.0-rc.11`).

Zero third-party dependencies (Python standard library only). Supports LaTeX
(`.tex`, `.ltx`), Markdown (`.md`, `.markdown`, `.qmd`, `.rmd`), plain text
(`.txt`), and Microsoft Word (`.docx`, including native `<m:oMath>` OMML).

Usage:
  python check_revision.py audit <FILE> [--json] [--verbose]
  python check_revision.py compare <ORIGINAL> <REVISED> [--changes] [--json]
"""

from __future__ import annotations

import argparse
import collections
import difflib
import json
import os
from pathlib import Path
import re
import sys
from typing import Any
import xml.etree.ElementTree as ET
import zipfile

HERE = Path(__file__).resolve().parent
DEFAULT_LEXICON = HERE.parent / "references" / "ai-tell-lexicon.txt"

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
M_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"

MATH_ENVS = (
    "equation",
    "align",
    "alignat",
    "gather",
    "multline",
    "flalign",
    "eqnarray",
    "displaymath",
    "math",
    "dmath",
    "dgroup",
)
FORMAL_ENVS = {
    "definition",
    "defn",
    "dfn",
    "assumption",
    "assumptions",
    "assump",
    "asm",
    "theorem",
    "thm",
    "proposition",
    "prop",
    "lemma",
    "lem",
    "corollary",
    "cor",
    "coro",
    "conjecture",
    "conj",
    "claim",
    "hypothesis",
    "axiom",
    "condition",
}
RESULT_ENVS = {
    "theorem",
    "thm",
    "proposition",
    "prop",
    "lemma",
    "lem",
    "corollary",
    "cor",
    "coro",
}
CODE_AND_BIB_ENVS = (
    "lstlisting",
    "verbatim",
    "Verbatim",
    "minted",
    "thebibliography",
    "filecontents",
    "comment",
)
NONPROSE_STYLE_ENVS = (
    "tabular",
    "tabularx",
    "tabulary",
    "longtable",
    "supertabular",
    "algorithm",
    "algorithmic",
    "algorithm2e",
    "tikzpicture",
) + CODE_AND_BIB_ENVS

MATH_MARKER = "\u27e8M\u27e9"
PARA_MARKER = " \u00b6 "
HEAD_MARKER = "\u00a7"

ALIGN_DEL_COST = 35
ALIGN_MERGE_BASE = 120
ALIGN_MATCH_BASE = 100
ALIGN_UNREACHABLE = 1000000000
MAX_CITE_RANGE_SPAN = 50
MAX_DP_CELLS = 40000

OMML_TAG_RE = re.compile(r"\{\{OMML(?:_INLINE)?:\s*(.*?)\}\}", re.S)
EVIDENCE_MARKER_RE = re.compile(
    r"\[\[EVIDENCE:.*?\]\]"
    r"|Deposition numbers x{4,}"
    r"|Insert text for Table of Contents here"
    r"|\(\(Maximum \d+ characters",
    re.S | re.I,
)
CITE_CMD_RE = re.compile(r"\\(?:[A-Za-z]*cite[A-Za-z]*)\*?\s*(?:\[[^\]]*\]\s*){0,2}\{([^}]*)\}")
REF_CMD_RE = re.compile(
    r"\\(ref|eqref|cref|Cref|crefrange|Crefrange|autoref|Autoref|pageref|"
    r"nameref|vref|Vref|labelcref|label)\*?\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}"
)
PROSE_XREF_RE = re.compile(
    r"\b(Figures?|Figs?\.|Tables?|Tabs?\.|Notes?|Equations?|Eqs?\.|Sections?|Secs?\.)"
    r"\s*\(?(S?\d+[A-Za-z]?(?:\s*[-\u2013,]\s*[A-Za-z0-9]+)*)\)?",
    re.I,
)
ZH_XREF_RE = re.compile(
    r"(图|表|公式|式|补充说明|附表|附图)\s*\(?(S?\d+[A-Za-z]?)\)?"
)
NUM_TOKEN_RE = re.compile(
    r"(?:(?<=[\s(\[{~=<>+\u00b1/])[-\u2212+]|^(?:[-\u2212+])|(?<![A-Za-z0-9_.\\]))"
    r"\d+(?:,\d{3})*(?:\.\d+)?(?:[eE][+-]?\d+)?(?:\\?%)?"
)
AUTHOR_NAME_PAT = r"[A-Z][A-Za-z'\u00C0-\u017F\-]+"
AY_NARR_RE = re.compile(
    "(" + AUTHOR_NAME_PAT + r")(?:\s+(?:and|&)\s+" + AUTHOR_NAME_PAT + r")?(?:\s+et\s+al\.)?\s*\((\d{4}[a-z]?)\)"
)
AY_PAREN_RE = re.compile(r"\(([^()]*\d{4}[a-z]?[^()]*)\)")
AY_ITEM_RE = re.compile(
    "(" + AUTHOR_NAME_PAT + r")(?:\s+(?:and|&)\s+" + AUTHOR_NAME_PAT + r")?(?:\s+et\s+al\.)?,?\s+(\d{4}[a-z]?)"
)
NUMCITE_BRACKET_RE = re.compile(r"\[(\d+(?:\s*[-\u2013,]\s*\d+)*)\]")
PANDOC_CITE_RE = re.compile(r"\[(?:[^\[\]]*?[\s;-])?@[A-Za-z0-9_][^\[\]]*\]")
PANDOC_KEY_RE = re.compile(r"(?<![A-Za-z0-9_.])@([A-Za-z0-9_][A-Za-z0-9_:.#$%&+?<>~/-]*)")
BEGIN_ENV_RE = re.compile(r"\\begin\{([A-Za-z]+)(\*?)\}")
SECT_CMD_RE = re.compile(
    r"\\(part|chapter|section|subsection|subsubsection|paragraph|caption)(\*?)\s*(?:\[[^\]]*\])?\s*(?=\{)"
)
ADDITIVE_OPEN_RE = re.compile(r"^(moreover|furthermore|additionally|in addition|also|besides)\b", re.I)
CJK_CHAR_RE = re.compile(r"[\u4e00-\u9fff]")

LABEL_MOD_STOPWORDS = set(
    """
    a an the this that these those its their our his her my your which whose what
    of in on for to with by as from into onto via at and or but nor than then is are was were be been
    being we it they each every any all some such same other another both either neither no not one two
    three four five several many few multiple more most less new novel proposed existing overall general
    standard simple whole entire above below following previous prior current present first second third
    final main key core basic additional further given resulting corresponding respective underlying
    single complete full larger smaller different specific particular own use uses used using
    apply applies applied applying adopt adopts adopted build builds built design designs designed
    develop develops developed introduce introduces introduced presents presented propose
    proposes provide provides provided
    """.split()
)
ZH_LABEL_STOP_RE = re.compile(r"[的了个种一该此本其和与及等在对为是将把被由从这那各每套项类]")
LABEL_DEF_EN_RE = re.compile(
    r"\b(?:we (?:call|term|name|define|denote|refer to)|(?:is|are) (?:defined|called|termed|"
    r"known|referred to)|called|termed|dubbed|hereafter|henceforth|consists? of|comprises?|"
    r"is composed of|defined (?:in|as))\b",
    re.I,
)
LABEL_DEF_ZH_RE = re.compile(r"称为|称之为|定义为|记为|简称|是指|指的是|由.{1,20}组成|包括")
LABEL_ACRONYM_RE = re.compile(r"\s*\(\s*[A-Z][A-Za-z]*[A-Z]s?\s*\)")

QUALIFIER_EN_RE = re.compile(
    r"\b(?:may|might|could|likely|unlikely|possibly|potentially|perhaps|probably|"
    r"suggests?|suggested|suggesting|appears? to|appeared to|seems? to|seemed to|"
    r"tends? to|tended to|typically|usually|often|generally|in general|in some cases|"
    r"in most cases|approximately|roughly|primarily|predominantly|mainly|within the sampled|"
    r"is consistent with|are consistent with|under (?:these|this|the stated|the tested|mild) "
    r"(?:conditions?|assumptions?|regimes?|window))\b",
    re.I,
)
QUALIFIER_ZH_RE = re.compile(
    r"可能|或许|也许|大概|大致|通常|一般而言|一般来说|往往|多数情况下|在某些情况下|"
    r"在一定条件下|在所测条件下|在采样窗口内|主要局域于|主要由|似乎|倾向于|提示(?!词)|"
    r"与[^，。]{1,12}一致|约(?=\s*\d)|左右"
)
SIGNED_QTY_POLARITY_RE = re.compile(
    r"\b(?:higher|lower)\b[^.;:!?]{0,45}"
    r"(?:\\Delta\s*[GHE]|Δ[GHE]|adsorption energy|binding energy|overpotential|barrier)"
    r"|(?:\\Delta\s*[GHE]|Δ[GHE]|adsorption energy|binding energy)[^.;:!?]{0,45}\b(?:higher|lower)\b",
    re.I,
)
ZH_POLARITY_RE = re.compile(
    r"(?:更高|更低)的?[^，。；！？]{0,20}(?:吸附能|结合能|自由能变|焓变|ΔG|ΔE|ΔH)"
)
SIGNPOST_ZH_RE = re.compile(r"^(?:然而|因此|此外|与此同时|换言之|总而言之|综上所述)[，、,]")
SIGNPOST_EN_RE = re.compile(
    r"^(?:moreover|furthermore|additionally|in addition|however|therefore|"
    r"thus|hence|consequently|meanwhile|in summary|overall)\b",
    re.I,
)
CAP_TOKEN_RE = re.compile(r"\b[A-Z][A-Za-z0-9&'\-]*[A-Za-z0-9]\b")
WORD_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9&'\-]*")
QUOTE_PATTERNS = (
    re.compile("\u201c([^\u201d\n]{1,120})\u201d"),
    re.compile("\u300c([^\u300d\n]{1,120})\u300d"),
    re.compile("\u300e([^\u300f\n]{1,120})\u300f"),
    re.compile(r"``([^'\n]{1,120})''"),
    re.compile(r'(?<![A-Za-z0-9])"([^"\n]{1,120})"'),
)
ABBREVIATIONS = (
    "e.g.",
    "i.e.",
    "et al.",
    "etc.",
    "vs.",
    "cf.",
    "Fig.",
    "Figs.",
    "Eq.",
    "Eqs.",
    "Sec.",
    "Secs.",
    "Tab.",
    "Tabs.",
    "Ref.",
    "Refs.",
    "Prop.",
    "Thm.",
    "Def.",
    "Cor.",
    "Lem.",
    "App.",
    "No.",
    "Nos.",
    "pp.",
    "p.",
    "Dr.",
    "Prof.",
    "Vol.",
    "vol.",
)
ABBREV_RE = re.compile(r"(?<![A-Za-z])(" + "|".join(re.escape(item) for item in ABBREVIATIONS) + ")")
SENT_SPLIT_RE = re.compile(r'(?<=[.!?])\s+(?=[A-Z0-9\u27e8(\[\u201c"\\])')


def preserve_newlines(span_text: str) -> str:
    return "\n" * span_text.count("\n")


def sub_keep_lines(pattern: re.Pattern[str] | str, repl: Any, text: str, flags: int = 0) -> str:
    rx = pattern if isinstance(pattern, re.Pattern) else re.compile(pattern, flags)

    def _replace(match: re.Match[str]) -> str:
        rep_val = repl(match) if callable(repl) else repl
        return str(rep_val) + preserve_newlines(match.group(0))

    return rx.sub(_replace, text)


def line_number_at(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def clip_text(text: str, limit: int = 110) -> str:
    compact = " ".join(text.split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 3] + "..."


def context_window(line: str, start: int, end: int, radius: int = 40) -> str:
    left = max(0, start - radius)
    right = min(len(line), end + radius)
    prefix = ("..." if left > 0 else "") + line[left:start]
    suffix = line[end:right] + ("..." if right < len(line) else "")
    return " ".join((prefix + ">>" + line[start:end] + "<<" + suffix).split())


def strip_latex_comments(text: str) -> str:
    cleaned_lines: list[str] = []
    for line in text.split("\n"):
        idx = 0
        length = len(line)
        cut = length
        while idx < length:
            ch = line[idx]
            if ch == "\\":
                idx += 2
                continue
            if ch == "%":
                cut = idx
                break
            idx += 1
        cleaned_lines.append(line[:cut])
    return "\n".join(cleaned_lines)


def split_latex_body(text: str) -> tuple[str, str | None]:
    begin_pos = text.find("\\begin{document}")
    if begin_pos == -1:
        return text, None
    end_pos = text.find("\\end{document}", begin_pos)
    if end_pos == -1:
        end_pos = len(text)
    masked = preserve_newlines(text[:begin_pos]) + text[begin_pos:end_pos] + preserve_newlines(text[end_pos:])
    return masked, text[:begin_pos]


def read_braced_span(text: str, open_pos: int) -> int:
    depth = 0
    idx = open_pos
    length = len(text)
    while idx < length:
        ch = text[idx]
        if ch == "\\":
            idx += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return idx + 1
        idx += 1
    return length


def mask_latex_environments(text: str, env_names: tuple[str, ...]) -> str:
    pat = re.compile(r"\\begin\{(" + "|".join(re.escape(name) for name in env_names) + r")(\*?)\}")
    chunks: list[str] = []
    cursor = 0
    while True:
        match = pat.search(text, cursor)
        if not match:
            chunks.append(text[cursor:])
            return "".join(chunks)
        end_token = "\\end{%s%s}" % (match.group(1), match.group(2))
        end_idx = text.find(end_token, match.end())
        stop = len(text) if end_idx == -1 else end_idx + len(end_token)
        chunks.append(text[cursor : match.start()])
        chunks.append(preserve_newlines(text[match.start() : stop]))
        cursor = stop


def canonicalize_omml_element(elem: ET.Element) -> str:
    local = elem.tag.split("}", 1)[-1] if "}" in elem.tag else elem.tag
    if local in {"rPr", "ctrlPr", "argPr", "fPr", "sSubPr", "sSupPr", "sSubSupPr", "radPr"}:
        return ""
    if local == "t":
        return (elem.text or "").strip()
    if local in {"chr", "begChr", "endChr"}:
        for attr_key, attr_val in elem.attrib.items():
            if attr_key.endswith("val"):
                return attr_val
        return ""
    child_parts = [canonicalize_omml_element(child) for child in elem]
    non_empty = [part for part in child_parts if part]
    if local in {"sSub", "sSup", "sSubSup", "f", "rad", "nary", "acc", "bar", "d", "func"}:
        return f"{local}({','.join(non_empty)})"
    return "".join(non_empty)


def extract_docx_content(path: Path) -> tuple[str, list[str], list[tuple[str, int]]]:
    lines: list[str] = []
    math_segments: list[str] = []
    sup_cites: list[tuple[str, int]] = []

    with zipfile.ZipFile(path, "r") as zf:
        xml_targets = ["word/document.xml"]
        for extra_xml in ("word/footnotes.xml", "word/endnotes.xml"):
            if extra_xml in zf.namelist():
                xml_targets.append(extra_xml)

        for xml_name in xml_targets:
            root = ET.fromstring(zf.read(xml_name))
            for para in root.iter(f"{W_NS}p"):
                para_tokens: list[str] = []
                line_no = len(lines) + 1
                _collect_docx_paragraph(para, para_tokens, math_segments, sup_cites, line_no)
                joined = "".join(para_tokens).strip()
                lines.append(joined)
    return "\n".join(lines), math_segments, sup_cites


def _collect_docx_paragraph(
    node: ET.Element,
    out_tokens: list[str],
    math_segments: list[str],
    sup_cites: list[tuple[str, int]],
    line_no: int,
) -> None:
    for child in node:
        tag = child.tag
        if tag in {f"{W_NS}del", f"{W_NS}moveFrom", f"{W_NS}commentRangeStart", f"{W_NS}commentRangeEnd"}:
            continue
        if tag == f"{M_NS}oMathPara":
            for omath in child.findall(f"{M_NS}oMath"):
                canon = canonicalize_omml_element(omath)
                if canon:
                    math_segments.append(canon)
                    out_tokens.append(f" {MATH_MARKER} ")
            continue
        if tag == f"{M_NS}oMath":
            canon = canonicalize_omml_element(child)
            if canon:
                math_segments.append(canon)
                out_tokens.append(f" {MATH_MARKER} ")
            continue
        if tag == f"{W_NS}r":
            is_sup = False
            rpr = child.find(f"{W_NS}rPr")
            if rpr is not None:
                va = rpr.find(f"{W_NS}vertAlign")
                if va is not None:
                    for attr_k, attr_v in va.attrib.items():
                        if attr_k.endswith("val") and attr_v == "superscript":
                            is_sup = True
            run_text = "".join((t_node.text or "") for t_node in child.findall(f"{W_NS}t"))
            if not run_text:
                continue
            if is_sup and re.fullmatch(r"\[?\d+(?:\s*[-\u2013,]\s*\d+)*\]?", run_text.strip()):
                for expanded in expand_numeric_cite_spec(run_text.strip().strip("[]")):
                    sup_cites.append((f"[{expanded}]", line_no))
                out_tokens.append(" ")
            else:
                out_tokens.append(run_text)
            continue
        _collect_docx_paragraph(child, out_tokens, math_segments, sup_cites, line_no)


def extract_text_math(text: str, is_latex: bool) -> tuple[str, list[str]]:
    segments: list[str] = []

    def _replace_omml_tag(match: re.Match[str]) -> str:
        segments.append(" ".join(match.group(1).split()))
        return MATH_MARKER

    staged = sub_keep_lines(OMML_TAG_RE, _replace_omml_tag, text)
    env_begin = re.compile(r"\\begin\{(" + "|".join(MATH_ENVS) + r")(\*?)\}")
    out_chars: list[str] = []
    idx = 0
    length = len(staged)

    def _emit_math(stop_pos: int) -> int:
        seg = staged[idx:stop_pos]
        segments.append(" ".join(seg.split()))
        out_chars.append(MATH_MARKER + preserve_newlines(seg))
        return stop_pos

    while idx < length:
        ch = staged[idx]
        if ch == "\\":
            env_match = env_begin.match(staged, idx)
            if env_match:
                end_tok = "\\end{%s%s}" % (env_match.group(1), env_match.group(2))
                end_pos = staged.find(end_tok, env_match.end())
                idx = _emit_math(length if end_pos == -1 else end_pos + len(end_tok))
                continue
            nxt = staged[idx + 1 : idx + 2]
            if nxt in {"[", "("}:
                close_tok = "\\]" if nxt == "[" else "\\)"
                end_pos = staged.find(close_tok, idx + 2)
                idx = _emit_math(length if end_pos == -1 else end_pos + 2)
                continue
            out_chars.append(staged[idx : idx + 2])
            idx += 2
            continue
        if ch == "$":
            if staged[idx + 1 : idx + 2] == "$":
                end_pos = staged.find("$$", idx + 2)
                idx = _emit_math(length if end_pos == -1 else end_pos + 2)
                continue
            para_end = staged.find("\n\n", idx)
            bound = length if para_end == -1 else para_end
            scan_pos = idx + 1
            while scan_pos < bound and staged[scan_pos] != "$":
                scan_pos += 2 if staged[scan_pos] == "\\" else 1
            inner = staged[idx + 1 : scan_pos]
            is_closed = scan_pos < bound and staged[scan_pos : scan_pos + 1] == "$"
            valid_inline = is_closed and bool(inner) and (
                is_latex or (not inner[0].isspace() and not inner[-1].isspace())
            )
            if valid_inline:
                idx = _emit_math(scan_pos + 1)
                continue
        out_chars.append(ch)
        idx += 1
    return "".join(out_chars), segments


def expand_numeric_cite_spec(spec: str) -> list[str]:
    expanded: list[str] = []
    for part in spec.split(","):
        cleaned = re.sub(r"\s+", "", part)
        if not cleaned:
            continue
        range_match = re.fullmatch(r"(\d+)[-\u2013](\d+)", cleaned)
        if range_match:
            start_num = int(range_match.group(1))
            end_num = int(range_match.group(2))
            if 0 < end_num - start_num <= MAX_CITE_RANGE_SPAN:
                for val in range(start_num, end_num + 1):
                    expanded.append(str(val))
                continue
        expanded.append(cleaned)
    return expanded


def normalize_xref_prefix(prefix: str) -> str:
    low = prefix.lower().rstrip(".")
    if low.startswith(("fig", "图", "附图")):
        return "fig"
    if low.startswith(("tab", "表", "附表")):
        return "table"
    if low.startswith(("note", "补充说明")):
        return "note"
    if low.startswith(("eq", "公式", "式")):
        return "eq"
    return "sec"


def normalize_number_token(raw_tok: str) -> str:
    norm = raw_tok.replace("\u2212", "-").replace("\\%", "%").replace(",", "")
    if norm.startswith("+"):
        norm = norm[1:]
    return norm


def latex_headings_to_markers(text: str) -> str:
    chunks: list[str] = []
    cursor = 0
    for match in SECT_CMD_RE.finditer(text):
        if match.start() < cursor:
            continue
        end_brace = read_braced_span(text, match.end())
        title = text[match.end() + 1 : end_brace - 1]
        chunks.append(text[cursor : match.start()])
        chunks.append(PARA_MARKER + HEAD_MARKER + " " + title.replace("\n", " ") + PARA_MARKER + preserve_newlines(title))
        cursor = end_brace
    chunks.append(text[cursor:])
    return "".join(chunks)


def build_latex_style_scan(masked_prose: str) -> str:
    stage = sub_keep_lines(CITE_CMD_RE, " [cite] ", masked_prose)
    stage = sub_keep_lines(REF_CMD_RE, lambda m: "" if m.group(1) == "label" else "[ref]", stage)
    stage = sub_keep_lines(
        r"\\(?:url|href|includegraphics|input|include|bibliography|bibliographystyle|"
        r"vspace|hspace|setlength|addtolength|newcommand|renewcommand|usepackage|"
        r"documentclass)\*?\s*(?:\[[^\]]*\])?\s*\{[^}]*\}",
        "",
        stage,
    )
    stage = latex_headings_to_markers(stage)
    stage = sub_keep_lines(
        r"\\begin\{[^}]*\}(?:\[[^\]]*\])?|\\end\{[^}]*\}|\\item\b(?:\[[^\]]*\])?|"
        r"\\par\b|\\\\(?:\[[^\]]*\])?|\\maketitle\b|\\appendix\b",
        PARA_MARKER,
        stage,
    )
    stage = stage.replace("~", " ").replace("\\%", "%").replace("\\&", "&").replace("\\$", "$")
    stage = re.sub(r"\\[A-Za-z@]+\*?", "", stage)
    return stage.replace("{", "").replace("}", "")


def build_markdown_style_scan(masked_prose: str) -> str:
    stage = re.sub(
        r"(?m)^(#{1,6})\s+(.*)$",
        lambda m: PARA_MARKER + HEAD_MARKER + " " + m.group(2) + PARA_MARKER,
        masked_prose,
    )
    return re.sub(r"(?m)^\s*(?:[-*+]|\d+\.)\s+", PARA_MARKER, stage)


class Lexicon:
    def __init__(self, path: Path) -> None:
        self.patterns: list[tuple[str, re.Pattern[str]]] = []
        self.kind: dict[str, str] = {}
        self.desc: dict[str, str] = {}
        self.label_heads: list[str] = []
        self.zh_label_heads: list[str] = []
        self.label_ok: list[re.Pattern[str]] = []
        self.zh_label_ok: list[re.Pattern[str]] = []

        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("@"):
                parts = line[1:].split(None, 2)
                cat_name = parts[0]
                self.kind[cat_name] = parts[1] if len(parts) > 1 else "remove"
                self.desc[cat_name] = parts[2] if len(parts) > 2 else ""
                continue
            parts = line.split(None, 1)
            if len(parts) < 2:
                continue
            cat_key, expr = parts[0], parts[1]
            if cat_key in self.kind and self.kind[cat_key] == "label":
                if cat_key.startswith("zh_") and cat_key.endswith("_ok"):
                    self.zh_label_ok.append(re.compile(f"(?:{expr})$"))
                elif cat_key.endswith("_ok"):
                    self.label_ok.append(re.compile(rf"(?:^|[\s-])(?:{expr})$", re.I))
                elif cat_key.startswith("zh_"):
                    self.zh_label_heads.append(expr)
                else:
                    self.label_heads.append(expr)
                continue
            self.patterns.append((cat_key, re.compile(expr, re.I)))

        self.label_re = (
            re.compile(r"(?<![A-Za-z-])(?:%s)(?![A-Za-z])" % "|".join(self.label_heads), re.I)
            if self.label_heads
            else None
        )
        self.zh_label_re = re.compile("|".join(self.zh_label_heads)) if self.zh_label_heads else None


class ManuscriptDoc:
    def __init__(self, path_str: str) -> None:
        self.path = Path(path_str)
        low_name = self.path.name.lower()
        self.is_docx = low_name.endswith(".docx")
        self.is_markdown = low_name.endswith((".md", ".markdown", ".qmd", ".rmd"))

        docx_math: list[str] = []
        docx_sup_cites: list[tuple[str, int]] = []
        if self.is_docx:
            raw_text, docx_math, docx_sup_cites = extract_docx_content(self.path)
            self.is_latex = False
        else:
            raw_text = self.path.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
            self.is_latex = (not self.is_markdown) and (
                low_name.endswith((".tex", ".ltx"))
                or bool(
                    re.search(
                        r"\\(documentclass|begin\{document\}|section\*?\{|cite[pt]?\{|begin\{(equation|align|theorem))",
                        raw_text,
                    )
                )
            )

        working = strip_latex_comments(raw_text) if self.is_latex else raw_text
        if self.is_markdown and working.startswith("---\n"):
            fm_end = working.find("\n---\n", 4)
            if fm_end != -1:
                working = preserve_newlines(working[: fm_end + 5]) + working[fm_end + 5 :]
        if self.is_markdown:
            working = sub_keep_lines(r"```.*?```", "", working, re.S)

        self.preamble: str | None = None
        if self.is_latex:
            working, self.preamble = split_latex_body(working)
            working = mask_latex_environments(working, CODE_AND_BIB_ENVS)

        self.body = working
        cjk_cnt = len(CJK_CHAR_RE.findall(working))
        latin_cnt = len(re.findall(r"[A-Za-z]", working))
        total_alpha = cjk_cnt + latin_cnt
        self.is_chinese = (cjk_cnt * 10 > 3 * total_alpha) if total_alpha > 0 else False

        self.evidence_markers: list[tuple[str, int]] = [
            (" ".join(m.group(0).split()), line_number_at(working, m.start()))
            for m in EVIDENCE_MARKER_RE.finditer(working)
        ]
        working_clean = sub_keep_lines(EVIDENCE_MARKER_RE, " ", working)
        self.prose, inline_math = extract_text_math(working_clean, self.is_latex)
        self.math: list[str] = docx_math + inline_math

        style_source = mask_latex_environments(self.prose, NONPROSE_STYLE_ENVS) if self.is_latex else self.prose
        if self.is_latex:
            self.scan = build_latex_style_scan(style_source)
        elif self.is_markdown:
            self.scan = build_markdown_style_scan(style_source)
        else:
            self.scan = style_source

        self.cites: list[tuple[str, int]] = list(docx_sup_cites)
        self.refs: list[tuple[str, int]] = []
        self.numbers: list[tuple[str, int, str]] = []
        self.formal: list[tuple[str, str, int]] = []
        self._extract_invariants()

    def _extract_invariants(self) -> None:
        prose_text = self.prose
        for cite_m in CITE_CMD_RE.finditer(prose_text):
            ln = line_number_at(prose_text, cite_m.start())
            for raw_key in cite_m.group(1).split(","):
                clean_key = raw_key.strip()
                if clean_key:
                    self.cites.append((clean_key, ln))

        for ref_m in REF_CMD_RE.finditer(prose_text):
            ln = line_number_at(prose_text, ref_m.start())
            prefix = "label" if ref_m.group(1) == "label" else "ref"
            for raw_key in ref_m.group(2).split(","):
                clean_key = raw_key.strip()
                if clean_key:
                    self.refs.append((f"{prefix}:{clean_key}", ln))

        if not self.is_latex:
            for pan_m in PANDOC_CITE_RE.finditer(prose_text):
                ln = line_number_at(prose_text, pan_m.start())
                for pkey in PANDOC_KEY_RE.findall(pan_m.group(0)):
                    self.cites.append(("@" + pkey.rstrip(".:"), ln))
            for ay_m in AY_NARR_RE.finditer(prose_text):
                self.cites.append((f"{ay_m.group(1)} {ay_m.group(2)}", line_number_at(prose_text, ay_m.start())))
            for par_m in AY_PAREN_RE.finditer(prose_text):
                ln = line_number_at(prose_text, par_m.start())
                for chunk in par_m.group(1).split(";"):
                    item_m = AY_ITEM_RE.search(chunk)
                    if item_m:
                        self.cites.append((f"{item_m.group(1)} {item_m.group(2)}", ln))
            for brk_m in NUMCITE_BRACKET_RE.finditer(prose_text):
                ln = line_number_at(prose_text, brk_m.start())
                for num_id in expand_numeric_cite_spec(brk_m.group(1)):
                    self.cites.append((f"[{num_id}]", ln))

        for xr_m in PROSE_XREF_RE.finditer(prose_text):
            ln = line_number_at(prose_text, xr_m.start())
            kind = normalize_xref_prefix(xr_m.group(1))
            target_clean = re.sub(r"\s+", "", xr_m.group(2)).lower()
            self.refs.append((f"{kind}:{target_clean}", ln))

        for zh_xr in ZH_XREF_RE.finditer(prose_text):
            ln = line_number_at(prose_text, zh_xr.start())
            kind = normalize_xref_prefix(zh_xr.group(1))
            target_clean = zh_xr.group(2).lower()
            self.refs.append((f"{kind}:{target_clean}", ln))

        num_stage = sub_keep_lines(CITE_CMD_RE, " ", prose_text)
        num_stage = sub_keep_lines(REF_CMD_RE, " ", num_stage)
        if not self.is_latex:
            num_stage = sub_keep_lines(PANDOC_CITE_RE, " ", num_stage)
            num_stage = sub_keep_lines(AY_NARR_RE, " ", num_stage)
            num_stage = sub_keep_lines(
                AY_PAREN_RE,
                lambda m: " " if AY_ITEM_RE.search(m.group(1)) else m.group(0),
                num_stage,
            )
            num_stage = sub_keep_lines(NUMCITE_BRACKET_RE, " ", num_stage)
        num_stage = sub_keep_lines(PROSE_XREF_RE, " ", num_stage)
        num_stage = sub_keep_lines(ZH_XREF_RE, " ", num_stage)
        if self.is_markdown:
            num_stage = sub_keep_lines(r"(?m)^#{1,6}\s+\d+(?:\.\d+)*\b", " ", num_stage)

        for num_m in NUM_TOKEN_RE.finditer(num_stage):
            norm_tok = normalize_number_token(num_m.group(0))
            ln = line_number_at(num_stage, num_m.start())
            line_start = num_stage.rfind("\n", 0, num_m.start()) + 1
            line_end_raw = num_stage.find("\n", num_m.end())
            line_end = len(num_stage) if line_end_raw == -1 else line_end_raw
            line_str = num_stage[line_start:line_end]
            ctx = context_window(line_str, num_m.start() - line_start, num_m.end() - line_start)
            self.numbers.append((norm_tok, ln, ctx))

        if self.is_latex:
            for env_m in BEGIN_ENV_RE.finditer(self.body):
                env_name = env_m.group(1)
                if env_name.lower() not in FORMAL_ENVS:
                    continue
                end_tok = "\\end{%s%s}" % (env_name, env_m.group(2))
                end_idx = self.body.find(end_tok, env_m.end())
                if end_idx != -1:
                    stmt_text = " ".join(self.body[env_m.end() : end_idx].split())
                    self.formal.append((env_name.lower(), stmt_text, line_number_at(self.body, env_m.start())))

    def lexicon_hits(self, lex: Lexicon) -> list[tuple[str, str, int, str]]:
        hits: list[tuple[str, str, int, str]] = []
        for ln, raw_line in enumerate(self.scan.split("\n"), 1):
            clean = raw_line.replace(PARA_MARKER.strip(), " ").replace(HEAD_MARKER, " ")
            for cat, rx in lex.patterns:
                for match in rx.finditer(clean):
                    hits.append((cat, match.group(0).lower(), ln, context_window(clean, match.start(), match.end())))
        return hits

    def sentences(self) -> list[tuple[int, int, str]]:
        results: list[tuple[int, int, str]] = []
        para_counter = [0]
        marker = PARA_MARKER.strip()

        def _flush_chunk(chunk_lines: list[tuple[int, str]]) -> None:
            if not chunk_lines:
                return
            joined = ""
            offsets: list[tuple[int, int]] = []
            for ln_num, ln_txt in chunk_lines:
                offsets.append((len(joined), ln_num))
                joined += ln_txt.strip() + " "

            def _line_for_offset(char_idx: int) -> int:
                current_ln = offsets[0][1]
                for off_val, ln_val in offsets:
                    if off_val <= char_idx:
                        current_ln = ln_val
                    else:
                        break
                return current_ln

            blocks: list[tuple[int, str]] = []
            start_idx = 0
            for m_sep in re.finditer(re.escape(marker), joined):
                blocks.append((start_idx, joined[start_idx : m_sep.start()]))
                start_idx = m_sep.end()
            blocks.append((start_idx, joined[start_idx:]))

            for blk_offset, blk_text in blocks:
                if not blk_text.strip():
                    continue
                if self.is_chinese:
                    spans: list[tuple[int, int]] = []
                    prev = 0
                    for punc_m in re.finditer(r"(?<=[。！？])", blk_text):
                        spans.append((prev, punc_m.start()))
                        prev = punc_m.start()
                    spans.append((prev, len(blk_text)))
                else:
                    protected = ABBREV_RE.sub(lambda m: m.group(1).replace(".", "\u2024"), blk_text)
                    spans = []
                    prev = 0
                    for sp_m in SENT_SPLIT_RE.finditer(protected):
                        spans.append((prev, sp_m.start()))
                        prev = sp_m.end()
                    spans.append((prev, len(blk_text)))

                for sp_start, sp_end in spans:
                    raw_slice = blk_text[sp_start:sp_end]
                    sent_str = raw_slice.strip()
                    if sent_str:
                        leading_ws = len(raw_slice) - len(raw_slice.lstrip())
                        results.append((para_counter[0], _line_for_offset(blk_offset + sp_start + leading_ws), sent_str))
                para_counter[0] += 1

        active_chunk: list[tuple[int, str]] = []
        for ln_idx, line_val in enumerate(self.scan.split("\n"), 1):
            if not line_val.strip():
                _flush_chunk(active_chunk)
                active_chunk = []
            else:
                active_chunk.append((ln_idx, line_val))
        _flush_chunk(active_chunk)
        return results

    def coined_labels(self, lex: Lexicon) -> dict[str, dict[str, Any]]:
        found: dict[str, dict[str, Any]] = collections.OrderedDict()
        def_texts = [stmt for kind, stmt, _ln in self.formal if kind in {"definition", "defn", "dfn"}]
        for _pidx, ln, sent in self.sentences():
            for rx, is_zh in ((lex.label_re, False), (lex.zh_label_re, True)):
                if rx is None:
                    continue
                for match in rx.finditer(sent):
                    start_pos, label_str = self._extract_coined_pair(sent, match, is_zh)
                    if label_str is None:
                        continue
                    if is_zh and any(ok_rx.search(sent[max(0, match.start() - 8) : match.end()]) for ok_rx in lex.zh_label_ok):
                        continue
                    if (not is_zh) and any(ok_rx.search(label_str) for ok_rx in lex.label_ok):
                        continue
                    if label_str not in found:
                        found[label_str] = {
                            "n": 0,
                            "defined": False,
                            "cited": False,
                            "first": (ln, context_window(sent, start_pos, match.end())),
                        }
                    entry = found[label_str]
                    entry["n"] += 1
                    def_rx = LABEL_DEF_ZH_RE if is_zh else LABEL_DEF_EN_RE
                    if (
                        def_rx.search(sent)
                        or "[ref]" in sent
                        or LABEL_ACRONYM_RE.match(sent, match.end())
                        or any(label_str in " ".join(dt.lower().split()) for dt in def_texts)
                    ):
                        entry["defined"] = True
                    tail = sent[match.end() : match.end() + 40].lstrip()
                    if "[cite]" in tail or AY_PAREN_RE.match(tail) or NUMCITE_BRACKET_RE.match(tail) or PANDOC_CITE_RE.match(tail):
                        entry["cited"] = True
        return found

    @staticmethod
    def _extract_coined_pair(sent: str, match: re.Match[str], is_zh: bool) -> tuple[int, str | None]:
        if is_zh:
            mod = sent[max(0, match.start() - 2) : match.start()]
            if len(CJK_CHAR_RE.findall(mod)) < 2 or ZH_LABEL_STOP_RE.search(mod):
                return match.start(), None
            return match.start() - 2, mod + match.group(0)
        prev_m = re.search(r"(?<![A-Za-z-])([A-Za-z][A-Za-z-]*[A-Za-z])\s+$", sent[: match.start()])
        if not prev_m or prev_m.group(1).lower() in LABEL_MOD_STOPWORDS:
            return match.start(), None
        modifier = prev_m.group(1).lower()
        head = match.group(0).lower()
        if head.endswith("ies"):
            head = head[:-3] + "y"
        elif head.endswith(("sses", "xes", "ches", "shes")):
            head = head[:-2]
        elif head.endswith("s") and not head.endswith(("ss", "us", "is")):
            head = head[:-1]
        return prev_m.start(1), f"{modifier} {head}"

    def dash_hits(self) -> list[tuple[str, int, str]]:
        hits: list[tuple[str, int, str]] = []
        em_rx = re.compile("\u2014+")
        spaced_en_rx = re.compile(r"(?<=\S) (?:--|\u2013) (?=\S)")
        latex_em_rx = re.compile(r"(?<!-)---(?!-)")
        for ln, raw_line in enumerate(self.scan.split("\n"), 1):
            clean = raw_line.replace(PARA_MARKER.strip(), " ").replace(HEAD_MARKER, " ")
            for match in em_rx.finditer(clean):
                before = clean[match.start() - 1 : match.start()]
                after = clean[match.end() : match.end() + 1]
                if len(match.group(0)) == 1 and before.isdigit() and after.isdigit():
                    continue
                kind = "Chinese 破折号 / em-dash" if self.is_chinese else "em-dash (U+2014)"
                hits.append((kind, ln, context_window(clean, match.start(), match.end())))
            if self.is_latex:
                for match in latex_em_rx.finditer(clean):
                    hits.append(("LaTeX em-dash ---", ln, context_window(clean, match.start(), match.end())))
            for match in spaced_en_rx.finditer(clean):
                hits.append(("spaced en-dash", ln, context_window(clean, match.start(), match.end())))
        return hits


def tokenize_for_similarity(sentence: str) -> list[str]:
    if CJK_CHAR_RE.search(sentence):
        return list(sentence)
    return re.findall(r"\w+|[^\w\s]", sentence.lower())


def similarity_percent(sent_a: str, sent_b: str) -> int:
    ratio = difflib.SequenceMatcher(
        a=tokenize_for_similarity(sent_a),
        b=tokenize_for_similarity(sent_b),
        autojunk=False,
    ).ratio()
    return int(round(ALIGN_MATCH_BASE * ratio))


def align_sentence_block(
    orig_sents: list[tuple[int, str]],
    rev_sents: list[tuple[int, str]],
) -> list[tuple[str, list[tuple[int, str]], list[tuple[int, str]]]]:
    n_orig = len(orig_sents)
    n_rev = len(rev_sents)
    cost = [[ALIGN_UNREACHABLE] * (n_rev + 1) for _ in range(n_orig + 1)]
    back: list[list[tuple[int, int, str] | None]] = [[None] * (n_rev + 1) for _ in range(n_orig + 1)]
    cost[0][0] = 0

    for idx_i in range(n_orig + 1):
        for idx_j in range(n_rev + 1):
            cur_cost = cost[idx_i][idx_j]
            if cur_cost >= ALIGN_UNREACHABLE:
                continue
            transitions: list[tuple[int, int, int, str]] = []
            if idx_i < n_orig:
                transitions.append((idx_i + 1, idx_j, ALIGN_DEL_COST, "removed"))
            if idx_j < n_rev:
                transitions.append((idx_i, idx_j + 1, ALIGN_DEL_COST, "added"))
            if idx_i < n_orig and idx_j < n_rev:
                w_match = ALIGN_MATCH_BASE - similarity_percent(orig_sents[idx_i][1], rev_sents[idx_j][1])
                transitions.append((idx_i + 1, idx_j + 1, w_match, "changed"))
            if idx_i + 1 < n_orig and idx_j < n_rev:
                merged_orig = orig_sents[idx_i][1] + " " + orig_sents[idx_i + 1][1]
                w_merge = ALIGN_MERGE_BASE - similarity_percent(merged_orig, rev_sents[idx_j][1])
                transitions.append((idx_i + 2, idx_j + 1, w_merge, "merged"))
            if idx_i < n_orig and idx_j + 1 < n_rev:
                split_rev = rev_sents[idx_j][1] + " " + rev_sents[idx_j + 1][1]
                w_split = ALIGN_MERGE_BASE - similarity_percent(orig_sents[idx_i][1], split_rev)
                transitions.append((idx_i + 1, idx_j + 2, w_split, "split"))
            for next_i, next_j, step_w, kind in transitions:
                cand = cur_cost + step_w
                if cand < cost[next_i][next_j]:
                    cost[next_i][next_j] = cand
                    back[next_i][next_j] = (idx_i, idx_j, kind)

    aligned: list[tuple[str, list[tuple[int, str]], list[tuple[int, str]]]] = []
    cur_i, cur_j = n_orig, n_rev
    while (cur_i, cur_j) != (0, 0):
        step = back[cur_i][cur_j]
        if step is None:
            break
        prev_i, prev_j, op_kind = step
        aligned.append((op_kind, orig_sents[prev_i:cur_i], rev_sents[prev_j:cur_j]))
        cur_i, cur_j = prev_i, prev_j
    aligned.reverse()
    return aligned


def compute_sentence_changes(
    orig_sents: list[tuple[int, str]],
    rev_sents: list[tuple[int, str]],
) -> list[tuple[str, list[tuple[int, str]], list[tuple[int, str]]]]:
    diffs: list[tuple[str, list[tuple[int, str]], list[tuple[int, str]]]] = []
    matcher = difflib.SequenceMatcher(
        a=[txt for _ln, txt in orig_sents],
        b=[txt for _ln, txt in rev_sents],
        autojunk=False,
    )
    for op, i1, i2, j1, j2 in matcher.get_opcodes():
        if op == "equal":
            continue
        if (i2 - i1) * (j2 - j1) > MAX_DP_CELLS:
            diffs.append(("changed", orig_sents[i1:i2], rev_sents[j1:j2]))
        else:
            diffs.extend(align_sentence_block(orig_sents[i1:i2], rev_sents[j1:j2]))
    return diffs


def diff_multiset(
    label: str,
    orig_items: list[tuple[Any, ...]],
    rev_items: list[tuple[Any, ...]],
    show_ctx: bool = True,
) -> dict[str, Any]:
    ca = collections.Counter(item[0] for item in orig_items)
    cb = collections.Counter(item[0] for item in rev_items)
    removed = ca - cb
    added = cb - ca
    unchanged = ca == cb

    removed_details: list[dict[str, Any]] = []
    for tok, cnt in sorted(removed.items(), key=lambda kv: str(kv[0])):
        locs = [it for it in orig_items if it[0] == tok][:3]
        removed_details.append(
            {
                "token": tok,
                "count": cnt,
                "locations": [
                    {"line": it[1], "context": it[2] if (show_ctx and len(it) > 2) else ""}
                    for it in locs
                ],
            }
        )

    added_details: list[dict[str, Any]] = []
    for tok, cnt in sorted(added.items(), key=lambda kv: str(kv[0])):
        locs = [it for it in rev_items if it[0] == tok][:3]
        added_details.append(
            {
                "token": tok,
                "count": cnt,
                "locations": [
                    {"line": it[1], "context": it[2] if (show_ctx and len(it) > 2) else ""}
                    for it in locs
                ],
            }
        )

    return {
        "name": label,
        "unchanged": unchanged,
        "original_count": sum(ca.values()),
        "revised_count": sum(cb.values()),
        "removed": removed_details,
        "added": added_details,
    }


def evaluate_conservation_warnings(
    orig_doc: ManuscriptDoc,
    rev_doc: ManuscriptDoc,
) -> dict[str, Any]:
    qual_orig: list[tuple[str, int, str]] = []
    qual_rev: list[tuple[str, int, str]] = []
    for doc_obj, bucket in ((orig_doc, qual_orig), (rev_doc, qual_rev)):
        qual_rx = QUALIFIER_ZH_RE if doc_obj.is_chinese else QUALIFIER_EN_RE
        for q_m in qual_rx.finditer(doc_obj.scan):
            ln = line_number_at(doc_obj.scan, q_m.start())
            ls = doc_obj.scan.rfind("\n", 0, q_m.start()) + 1
            le_raw = doc_obj.scan.find("\n", q_m.end())
            le = len(doc_obj.scan) if le_raw == -1 else le_raw
            line_clean = doc_obj.scan[ls:le].replace(PARA_MARKER.strip(), " ")
            bucket.append((q_m.group(0).lower(), ln, context_window(line_clean, q_m.start() - ls, q_m.end() - ls)))

    ca = collections.Counter(item[0] for item in qual_orig)
    cb = collections.Counter(item[0] for item in qual_rev)
    lost_quals: list[dict[str, Any]] = []
    for q_tok, cnt in sorted((ca - cb).items()):
        sample_locs = [it for it in qual_orig if it[0] == q_tok][:2]
        lost_quals.append(
            {
                "qualifier": q_tok,
                "count": cnt,
                "examples": [{"line": it[1], "context": it[2]} for it in sample_locs],
            }
        )

    orig_words = set(WORD_TOKEN_RE.findall(orig_doc.scan))
    orig_lower = {w.lower() for w in orig_words}
    xref_abbrevs = {"fig", "figs", "tab", "tabs", "eq", "eqs", "sec", "secs", "ref", "refs"}
    new_caps: dict[str, int] = collections.OrderedDict()
    for cap_m in CAP_TOKEN_RE.finditer(rev_doc.scan):
        tok = cap_m.group(0)
        if (
            tok not in orig_words
            and tok.lower() not in orig_lower
            and tok.lower() not in xref_abbrevs
            and tok not in new_caps
        ):
            new_caps[tok] = line_number_at(rev_doc.scan, cap_m.start())

    orig_quotes: set[str] = set()
    for q_rx in QUOTE_PATTERNS:
        for m_q in q_rx.finditer(orig_doc.scan):
            orig_quotes.add(" ".join(m_q.group(1).split()))
    new_quotes: list[dict[str, Any]] = []
    for q_rx in QUOTE_PATTERNS:
        for m_q in q_rx.finditer(rev_doc.scan):
            q_str = " ".join(m_q.group(1).split())
            if q_str not in orig_quotes:
                new_quotes.append({"line": line_number_at(rev_doc.scan, m_q.start()), "quote": q_str})

    polarity_hits: list[dict[str, Any]] = []
    pol_rx = ZH_POLARITY_RE if rev_doc.is_chinese else SIGNED_QTY_POLARITY_RE
    for ln_num, raw_ln in enumerate(rev_doc.body.split("\n"), 1):
        for p_m in pol_rx.finditer(raw_ln):
            polarity_hits.append({"line": ln_num, "context": context_window(raw_ln, p_m.start(), p_m.end())})

    sa = [(ln, " ".join(s.split())) for _p, ln, s in orig_doc.sentences() if not s.startswith(HEAD_MARKER)]
    sb = [(ln, " ".join(s.split())) for _p, ln, s in rev_doc.sentences() if not s.startswith(HEAD_MARKER)]
    sent_diffs = compute_sentence_changes(sa, sb)
    unchanged_sents = len(sa) - sum(len(ch[1]) for ch in sent_diffs)

    return {
        "qualifiers_original": sum(ca.values()),
        "qualifiers_revised": sum(cb.values()),
        "lost_qualifiers": lost_quals,
        "new_capitalized_terms": [{"term": k, "line": v} for k, v in new_caps.items()],
        "new_quoted_strings": new_quotes,
        "polarity_ambiguities": polarity_hits,
        "sentence_summary": {
            "total_original": len(sa),
            "unchanged": unchanged_sents,
            "changed": sum(1 for ch in sent_diffs if ch[0] == "changed"),
            "merged_or_split": sum(1 for ch in sent_diffs if ch[0] in {"merged", "split"}),
            "added": sum(1 for ch in sent_diffs if ch[0] == "added"),
            "removed": sum(1 for ch in sent_diffs if ch[0] == "removed"),
        },
        "sentence_changes": [
            {
                "kind": kind,
                "original": [{"line": ln, "text": txt} for ln, txt in olds],
                "revised": [{"line": ln, "text": txt} for ln, txt in news],
            }
            for kind, olds, news in sent_diffs
        ],
    }


def evaluate_audit(
    doc: ManuscriptDoc,
    lex: Lexicon,
    max_words: int,
    max_zh_chars: int,
    base_doc: ManuscriptDoc | None = None,
) -> dict[str, Any]:
    hits = doc.lexicon_hits(lex)
    base_hits = base_doc.lexicon_hits(lex) if base_doc is not None else None

    categories_out: list[dict[str, Any]] = []
    for cat in lex.kind:
        cat_hits = [h for h in hits if h[0] == cat]
        base_cat_hits = [h for h in base_hits if h[0] == cat] if base_hits is not None else None
        if not cat_hits and not base_cat_hits:
            continue
        categories_out.append(
            {
                "category": cat,
                "kind": lex.kind[cat],
                "description": lex.desc[cat],
                "count": len(cat_hits),
                "base_count": len(base_cat_hits) if base_cat_hits is not None else None,
                "hits": [{"word": w, "line": ln, "context": ctx} for _c, w, ln, ctx in cat_hits],
            }
        )

    coined = doc.coined_labels(lex)
    undefined_coined = [
        {"label": k, "count": v["n"], "line": v["first"][0], "context": v["first"][1]}
        for k, v in coined.items()
        if not v["defined"] and not v["cited"]
    ]
    new_coined: list[dict[str, Any]] = []
    if base_doc is not None:
        base_coined = base_doc.coined_labels(lex)
        new_coined = [
            {"label": k, "line": v["first"][0], "context": v["first"][1]}
            for k, v in coined.items()
            if k not in base_coined
        ]

    sents = [x for x in doc.sentences() if not x[2].startswith(HEAD_MARKER)]
    limit = max_zh_chars if doc.is_chinese else max_words

    def _sent_len(text: str) -> int:
        return len(re.sub(r"\s+", "", text)) if doc.is_chinese else len(text.split())

    overlong = [
        {"line": ln, "length": _sent_len(s), "text": clip_text(s, 120)}
        for _p, ln, s in sents
        if _sent_len(s) > limit
    ]

    additive_stacks: list[dict[str, Any]] = []
    for (p1, ln1, s1), (p2, _ln2, s2) in zip(sents, sents[1:]):
        open_rx = SIGNPOST_ZH_RE if doc.is_chinese else ADDITIVE_OPEN_RE
        if p1 == p2 and open_rx.match(s1) and open_rx.match(s2):
            additive_stacks.append({"line": ln1, "pair": f"{clip_text(s1, 50)} | {clip_text(s2, 50)}"})

    dashes = [{"kind": k, "line": ln, "context": ctx} for k, ln, ctx in doc.dash_hits()]
    markers = [{"marker": m, "line": ln} for m, ln in doc.evidence_markers]

    return {
        "format": "DOCX" if doc.is_docx else ("LaTeX" if doc.is_latex else ("Markdown" if doc.is_markdown else "text")),
        "language": "Chinese" if doc.is_chinese else "English",
        "lexicon_categories": categories_out,
        "evidence_markers": markers,
        "undefined_coined_labels": undefined_coined,
        "new_coined_labels": new_coined,
        "dash_punctuation": dashes,
        "overlong_sentences": {"limit": limit, "unit": "chars" if doc.is_chinese else "words", "items": overlong},
        "stacked_connectives": additive_stacks,
        "ready_to_submit": len(markers) == 0,
    }


def print_invariant_block(inv: dict[str, Any]) -> None:
    if inv["unchanged"]:
        print(f"  {inv['name']:<34} PASS (unchanged, {inv['original_count']})")
        return
    print(f"  {inv['name']:<34} FAIL ({inv['original_count']} -> {inv['revised_count']})")
    for label, entries in (("removed or changed", inv["removed"]), ("added", inv["added"])):
        if not entries:
            continue
        print(f"    {label}:")
        for entry in entries[:25]:
            locs = "; ".join(
                f"line {loc['line']}" + (f": {loc['context']}" if loc["context"] else "")
                for loc in entry["locations"]
            )
            loc_suffix = f"  [{locs}]" if locs else ""
            print(f"      {clip_text(str(entry['token']), 80)}  x{entry['count']}{loc_suffix}")


def print_audit_report(audit_data: dict[str, Any], verbose: bool) -> None:
    print(f"\n== AI-Tell & Style Candidates ({audit_data['format']}, {audit_data['language']}) ==")
    remove_found = False
    for cat_entry in audit_data["lexicon_categories"]:
        cnt_str = (
            f"{cat_entry['base_count']} -> {cat_entry['count']}"
            if cat_entry["base_count"] is not None
            else str(cat_entry["count"])
        )
        if cat_entry["kind"] == "verify":
            freq = collections.Counter(h["word"] for h in cat_entry["hits"])
            top_words = ", ".join(f"{w} x{n}" for w, n in freq.most_common(10))
            print(f"  [verify] {cat_entry['category']:<24} {cnt_str}  {top_words}")
            if verbose:
                for hit in cat_entry["hits"][:30]:
                    print(f"      line {hit['line']}: {hit['context']}")
        else:
            remove_found = remove_found or (cat_entry["count"] > 0)
            print(f"  [remove] {cat_entry['category']:<24} {cnt_str}  ({cat_entry['description']})")
            for hit in cat_entry["hits"][:25]:
                print(f"      line {hit['line']}: {hit['context']}")
    if not remove_found:
        print("  0 remove-type AI-tell candidates detected.")

    if audit_data["undefined_coined_labels"]:
        print(f"\n== Undefined Coined Labels ({len(audit_data['undefined_coined_labels'])}) ==")
        for item in audit_data["undefined_coined_labels"][:20]:
            print(f"  {item['label']:<30} x{item['count']}  line {item['line']}: {item['context']}")
    if audit_data["new_coined_labels"]:
        print(f"\n== NEW Coined Labels Introduced in Revision ({len(audit_data['new_coined_labels'])}) ==")
        for item in audit_data["new_coined_labels"][:20]:
            print(f"  {item['label']:<30} line {item['line']}: {item['context']}")

    ov = audit_data["overlong_sentences"]
    print(f"\n== Rhythm & Punctuation ==")
    print(f"  dashes used as punctuation:       {len(audit_data['dash_punctuation'])}")
    print(f"  sentences over {ov['limit']} {ov['unit']}:          {len(ov['items'])}")
    print(f"  stacked additive connectives:     {len(audit_data['stacked_connectives'])}")

    if not audit_data["ready_to_submit"]:
        print(f"\n!! NOT READY TO SUBMIT: {len(audit_data['evidence_markers'])} unresolved marker(s) remain:")
        for mk in audit_data["evidence_markers"][:20]:
            print(f"  line {mk['line']}: {clip_text(mk['marker'], 100)}")


def run_compare(
    orig_path: str,
    rev_path: str,
    lex: Lexicon,
    max_words: int,
    max_zh_chars: int,
    show_changes: bool,
    verbose: bool,
    allow_number_diff: bool = False,
    allow_cite_diff: bool = False,
    allow_math_diff: bool = False,
    strict_ready: bool = False,
) -> tuple[int, dict[str, Any]]:
    doc_a = ManuscriptDoc(orig_path)
    doc_b = ManuscriptDoc(rev_path)

    num_inv = diff_multiset("numbers", doc_a.numbers, doc_b.numbers, show_ctx=True)
    cite_inv = diff_multiset("citations", doc_a.cites, doc_b.cites, show_ctx=False)
    xref_inv = diff_multiset("cross-references & labels", doc_a.refs, doc_b.refs, show_ctx=False)
    math_inv = diff_multiset(
        "equations & math",
        [(seg, 0, "") for seg in doc_a.math],
        [(seg, 0, "") for seg in doc_b.math],
        show_ctx=False,
    )
    formal_inv = diff_multiset(
        "formal statements",
        [(f"{k}:{t}", ln, "") for k, t, ln in doc_a.formal],
        [(f"{k}:{t}", ln, "") for k, t, ln in doc_b.formal],
        show_ctx=False,
    )
    preamble_same = (doc_a.preamble or "") == (doc_b.preamble or "")

    invariants_pass = (
        (num_inv["unchanged"] or allow_number_diff)
        and (cite_inv["unchanged"] or allow_cite_diff)
        and (xref_inv["unchanged"] or allow_cite_diff)
        and (math_inv["unchanged"] or allow_math_diff)
        and formal_inv["unchanged"]
        and preamble_same
    )

    warnings_data = evaluate_conservation_warnings(doc_a, doc_b)
    audit_data = evaluate_audit(doc_b, lex, max_words, max_zh_chars, base_doc=doc_a)
    overall_pass = invariants_pass and (audit_data["ready_to_submit"] or not strict_ready)

    payload = {
        "pass": overall_pass,
        "invariants_pass": invariants_pass,
        "original": orig_path,
        "revised": rev_path,
        "invariants": {
            "numbers": num_inv,
            "citations": cite_inv,
            "cross_references": xref_inv,
            "math": math_inv,
            "formal_statements": formal_inv,
            "preamble_unchanged": preamble_same,
        },
        "warnings": warnings_data,
        "audit": audit_data,
    }
    return (0 if overall_pass else 1), payload


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="Deterministic manuscript revision invariant & AI-tell auditor."
    )
    parser.add_argument("mode", choices=["audit", "compare"])
    parser.add_argument("files", nargs="+", help="audit: <FILE>; compare: <ORIGINAL> <REVISED>")
    parser.add_argument("--lexicon", default=str(DEFAULT_LEXICON))
    parser.add_argument("--max-words", type=int, default=35)
    parser.add_argument("--max-zh-chars", type=int, default=90)
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--changes", action="store_true", help="Print every changed sentence pair")
    parser.add_argument("--json", action="store_true", help="Output structured JSON report")
    parser.add_argument("--allow-number-diff", action="store_true")
    parser.add_argument("--allow-cite-diff", action="store_true")
    parser.add_argument("--allow-math-diff", action="store_true")
    parser.add_argument("--strict-ready", action="store_true", help="Fail if [[EVIDENCE:...]] markers remain")
    args = parser.parse_args()

    lex = Lexicon(Path(args.lexicon))

    if args.mode == "audit":
        if len(args.files) != 1:
            parser.error("audit mode requires exactly 1 file")
        doc = ManuscriptDoc(args.files[0])
        audit_data = evaluate_audit(doc, lex, args.max_words, args.max_zh_chars)
        exit_code = 0 if (audit_data["ready_to_submit"] or not args.strict_ready) else 1
        if args.json:
            print(json.dumps({"pass": exit_code == 0, "file": args.files[0], "audit": audit_data}, indent=2, ensure_ascii=False))
        else:
            print(f"file: {args.files[0]}")
            print_audit_report(audit_data, args.verbose)
        return exit_code

    if len(args.files) != 2:
        parser.error("compare mode requires <ORIGINAL> <REVISED>")

    code, payload = run_compare(
        args.files[0],
        args.files[1],
        lex=lex,
        max_words=args.max_words,
        max_zh_chars=args.max_zh_chars,
        show_changes=args.changes,
        verbose=args.verbose,
        allow_number_diff=args.allow_number_diff,
        allow_cite_diff=args.allow_cite_diff,
        allow_math_diff=args.allow_math_diff,
        strict_ready=args.strict_ready,
    )

    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return code

    print(f"original: {args.files[0]}\nrevised:  {args.files[1]}")
    print("\n== Deterministic Invariants (must hold unless explicitly waived) ==")
    invs = payload["invariants"]
    print_invariant_block(invs["numbers"])
    print_invariant_block(invs["citations"])
    print_invariant_block(invs["cross_references"])
    print_invariant_block(invs["math"])
    if invs["formal_statements"]["original_count"] or invs["formal_statements"]["revised_count"]:
        print_invariant_block(invs["formal_statements"])
    if not invs["preamble_unchanged"]:
        print("  LaTeX preamble                     FAIL (CHANGED)")
    print(f"\n  INVARIANT VERDICT: {'PASS (all invariants conserved)' if payload['invariants_pass'] else 'FAIL (drift detected)'}")

    w_data = payload["warnings"]
    print("\n== Conservation & Semantic Warnings ==")
    print(f"  epistemic qualifiers:             {w_data['qualifiers_original']} -> {w_data['qualifiers_revised']}")
    for lq in w_data["lost_qualifiers"][:15]:
        ex_str = "; ".join(f"line {e['line']}: {e['context']}" for e in lq["examples"])
        print(f"    LOST '{lq['qualifier']}' x{lq['count']} ({ex_str})")
    print(f"  new capitalized terms:            {len(w_data['new_capitalized_terms'])}")
    if w_data["new_capitalized_terms"]:
        terms_preview = ", ".join(f"{it['term']} (L{it['line']})" for it in w_data["new_capitalized_terms"][:20])
        print(f"    {terms_preview}")
    print(f"  sign-polarity ambiguities:        {len(w_data['polarity_ambiguities'])}")
    for ph in w_data["polarity_ambiguities"][:10]:
        print(f"    line {ph['line']}: {ph['context']}")
    ss = w_data["sentence_summary"]
    print(
        f"  sentences:                        {ss['unchanged']}/{ss['total_original']} unchanged; "
        f"{ss['changed']} changed, {ss['merged_or_split']} merged/split, {ss['added']} added, {ss['removed']} removed"
    )
    if args.changes and w_data["sentence_changes"]:
        print("\n== Changed Sentences ==")
        for idx, ch in enumerate(w_data["sentence_changes"], 1):
            print(f"  C{idx} [{ch['kind']}]")
            for old_s in ch["original"]:
                print(f"    - (L{old_s['line']}) {clip_text(old_s['text'], 300)}")
            for new_s in ch["revised"]:
                print(f"    + (L{new_s['line']}) {clip_text(new_s['text'], 300)}")

    print_audit_report(payload["audit"], args.verbose)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
