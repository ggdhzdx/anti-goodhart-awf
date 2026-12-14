#!/usr/bin/env python3
"""Deterministic Manuscript Context Spine & Class B Downstream Orphan Guard.

Implements the "Edit Scope != Context Anchor Scope" architecture for
`pomodoro-task-slicer`:
- Parses `.md`, `.docx` (pure stdlib `zipfile` + OOXML XML, skipping deleted
  tracked changes and field instructions), `.tex`, and plain text manuscripts.
- Builds a token-bounded (`<= max_tokens`, default 4500), SHA-256 keyed
  `CONTEXT_SPINE.json` containing section outline (`mutable` vs `frozen`),
  adjacent prose context, figure/table/equation anchors, defined symbols/units,
  and `downstream_dependencies` (numbers and display anchors in `target_section`
  referenced again in later sections).
- Provides `check_scoped_edit_orphans(spine, revised_section_text)` to flag
  Class B downstream orphans when a downstream-referenced number or display
  anchor is deleted from `target_section`.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import re
from typing import Any
import xml.etree.ElementTree as ET
import zipfile

SCHEMA_VERSION = 1
DEFAULT_MAX_TOKENS = 4500
MIN_TOKEN_BUDGET = 256
CHARS_PER_TOKEN_ESTIMATE = 4
ZERO_COUNT = 0
ONE_COUNT = 1
ADJACENT_PARAGRAPH_WINDOW = 2
SECTION_SUMMARY_MAX_CHARS = 180
COMPACT_SUMMARY_MAX_CHARS = 80
SNIPPET_MAX_CHARS = 140
COMPACT_SNIPPET_MAX_CHARS = 60
ADJACENT_PARA_MAX_CHARS = 320
COMPACT_ADJACENT_PARA_MAX_CHARS = 120
MAX_HEADING_FALLBACK_CHARS = 90
MIN_UNITLESS_INTEGER_TRACK = 11
YEAR_MIN = 1900
YEAR_MAX = 2099
SINGLE_GROUP_INDEX = 1
SECOND_GROUP_INDEX = 2
FULL_MATCH_INDEX = 0
SNIPPET_RADIUS_CHARS = 55
MAX_RELEVANT_DISPLAYS = 24
MAX_DEFINED_SYMBOLS = 40
COMPACT_DEFINED_SYMBOLS = 16
HEADING_LEVEL_ONE = 1
HEADING_LEVEL_TWO = 2
HEADING_LEVEL_THREE = 3
HEADING_LEVEL_FOUR = 4
HEADING_LEVEL_MAX = 6

SPINE_CACHE_FILENAME = "CONTEXT_SPINE.json"
ARCHITECTURE_PRINCIPLE = "Edit Scope != Context Anchor Scope"
CLASS_B_ORPHAN_CODE = "CLASS_B_DOWNSTREAM_ORPHAN"

# OOXML tags whose text must not leak into clean manuscript prose (tracked
# deletions, moved-from text, Word field instructions, fallback branches).
SKIP_XML_LOCAL_TAGS: frozenset[str] = frozenset(
    {
        "del",
        "moveFrom",
        "instrText",
        "delText",
        "rt",
        "Fallback",
        "sdtPr",
        "sdtEndPr",
    }
)

ATX_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
FENCE_RE = re.compile(r"^\s*(?:```|~~~)")
SETEXT_H1_RE = re.compile(r"^=+\s*$")
SETEXT_H2_RE = re.compile(r"^-+\s*$")
DOCX_HEADING_STYLE_RE = re.compile(r"^(?:Heading|标题)\s*(\d+)$", re.IGNORECASE)
NUMBERED_HEADING_RE = re.compile(
    r"^(?:\d+(?:\.\d+)*\.?\s+)(?:Abstract|Introduction|Background|Methods?|Methodology|"
    r"Experimental|Computational|Theory|Results?(?:\s+and\s+Discussion)?|Discussion|"
    r"Conclusions?|Summary|Outlook|Supporting\s+Information|References)\b.*$",
    re.IGNORECASE,
)
PLAIN_SECTION_HEADING_RE = re.compile(
    r"^(?:Abstract|Highlights|Introduction|Background|Methods?|Methodology|"
    r"Experimental(?:\s+Section)?|Computational(?:\s+Details|\s+Methods)?|"
    r"Results?(?:\s+and\s+Discussion)?|Discussion|Conclusions?|Summary|References)$",
    re.IGNORECASE,
)
LEADING_SECTION_NUM_RE = re.compile(r"^(?:section\s+)?\d+(?:\.\d+)*\.?\s+", re.IGNORECASE)

TEX_HEADING_RE = re.compile(
    r"\\(?P<cmd>section|subsection|subsubsection|paragraph)\*?(?:\[[^\]]*\])?\{(?P<title>[^{}]+)\}"
)
TEX_ABSTRACT_BEGIN_RE = re.compile(r"\\begin\{abstract\}")
TEX_ABSTRACT_END_RE = re.compile(r"\\end\{abstract\}")
TEX_COMMENT_RE = re.compile(r"(?<!\\)%.*$")
TEX_FORMAT_CMD_RE = re.compile(r"\\(?:textbf|textit|emph|textrm|mathrm|text)\{([^{}]*)\}")
TEX_REF_RE = re.compile(r"\\(?:eq)?ref\{([^{}]*)\}")
TEX_ESCAPED_PCT_RE = re.compile(r"\\%")

ANCHOR_SINGLE_RE = re.compile(
    r"\b(?P<kind>Figs?\.?|Figures?|Tables?|Tabs?\.?|Eqs?\.?|Equations?|Schemes?)"
    r"\s*\(?\s*(?P<id>S?\d+[a-zA-Z]?)\s*\)?",
    re.IGNORECASE,
)
ANCHOR_COMPOUND_RE = re.compile(
    r"\b(?P<kind>Figs\.?|Figures|Tables|Tabs\.?|Eqs\.?|Equations|Schemes)"
    r"\s*\(?\s*(?P<first>S?\d+[a-zA-Z]?)\s*\)?"
    r"\s*(?:and|&|,)\s*\(?\s*(?P<second>S?\d+[a-zA-Z]?)\s*\)?",
    re.IGNORECASE,
)

UNIT_PATTERN_STR = (
    r"(?:"
    r"kcal/mol|kJ/mol|mA/cm2|mA/cm²|mW/cm2|mW/cm²|cm\^-1|cm-1|cm⁻¹|"
    r"g/cm3|g/cm³|g/mol|e/Å3|e/Å³|S/cm|S/m|wt%|mol%|at%|"
    r"meV|keV|eV|GPa|MPa|kPa|Pa|bar|atm|"
    r"GHz|MHz|kHz|Hz|mV|kV|V|mA|μA|uA|A|mW|kW|W|"
    r"nm|μm|um|pm|mm|cm|Å|fs|ps|ns|μs|us|ms|min|hr|h|s|"
    r"°C|K|mM|μM|uM|M|Debye|D|%"
    r")"
)

MASK_STRUCTURAL_RE = re.compile(
    r"\b(?:Figs?\.?|Figures?|Tables?|Tabs?\.?|Eqs?\.?|Equations?|Schemes?|"
    r"Sections?|Secs?\.?|Steps?|Models?|Refs?\.?|Phase|Stage|Cluster|Panel|Layer|Case)"
    r"\s*\(?\s*S?\d+[a-zA-Z]?\s*\)?",
    re.IGNORECASE,
)
MASK_BRACKET_CITE_RE = re.compile(r"\[\s*\d+(?:\s*[-–—,]\s*\d+)*\s*\]")
MASK_PAREN_YEAR_RE = re.compile(r"\(([^()]*\b(?:19|20)\d{2}[a-z]?\b[^()]*)\)")

NUMERIC_VALUE_RE = re.compile(
    r"(?<![A-Za-z0-9_])"
    r"(?P<sign>[+\-−])?"
    r"(?P<num>\d+(?:\.\d+)?(?:[eE][+\-]?\d+)?)"
    r"(?:\s*(?P<unit>" + UNIT_PATTERN_STR + r")(?![A-Za-z]))?",
)

ACRONYM_DEF_RE = re.compile(
    r"\b([A-Za-z][A-Za-z\-]+(?:\s+[A-Za-z][A-Za-z\-]+){1,6})\s*\(([A-Z][A-Za-z0-9\-]{1,12})\)"
)
SYMBOL_ASSIGN_RE = re.compile(
    r"(?<![A-Za-z0-9_])"
    r"(?P<sym>(?:Δ|δ|ε|α|β|γ|λ|μ|σ|ρ|τ|φ|ψ|ω)?[A-Za-z][A-Za-z0-9_^{}]{0,12})"
    r"\s*=\s*"
    r"(?P<rhs>[+\-−]?\d+(?:\.\d+)?(?:[eE][+\-]?\d+)?(?:\s*" + UNIT_PATTERN_STR + r")?)"
)

UNIT_ALIASES: dict[str, str] = {
    "cm^-1": "cm-1",
    "cm⁻¹": "cm-1",
    "mA/cm²": "mA/cm2",
    "mW/cm²": "mW/cm2",
    "g/cm³": "g/cm3",
    "e/Å³": "e/Å3",
    "um": "μm",
    "us": "μs",
    "uA": "μA",
    "uM": "μM",
    "hr": "h",
}

TEX_LEVEL_MAP: dict[str, int] = {
    "section": HEADING_LEVEL_ONE,
    "subsection": HEADING_LEVEL_TWO,
    "subsubsection": HEADING_LEVEL_THREE,
    "paragraph": HEADING_LEVEL_FOUR,
}


def file_sha256(path: Path) -> str:
    """Return SHA-256 hex digest of a file's raw bytes."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def text_sha256(text: str) -> str:
    """Return SHA-256 hex digest of UTF-8 encoded text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _local_tag(tag: str) -> str:
    return tag.rsplit("}", ONE_COUNT)[-ONE_COUNT]


def _extract_ooxml_text(elem: ET.Element) -> str:
    """Extract visible text from an OOXML element while skipping deleted/field tags."""
    pieces: list[str] = []
    tag_name = _local_tag(elem.tag)
    if tag_name in SKIP_XML_LOCAL_TAGS:
        return ""
    if tag_name == "t" and elem.text:
        pieces.append(elem.text)
    elif tag_name == "tab":
        pieces.append(" ")
    elif tag_name in ("br", "cr"):
        pieces.append("\n")
    for child in elem:
        child_text = _extract_ooxml_text(child)
        if child_text:
            pieces.append(child_text)
    return "".join(pieces)


def _docx_heading_level(p_elem: ET.Element, text: str) -> int:
    """Return heading level (1..6) for a Word paragraph, or 0 for body prose."""
    for child in p_elem:
        if _local_tag(child.tag) != "pPr":
            continue
        for prop in child:
            ptag = _local_tag(prop.tag)
            if ptag == "pStyle":
                val = ""
                for attr_k, attr_v in prop.attrib.items():
                    if _local_tag(attr_k) == "val":
                        val = attr_v.strip()
                        break
                if val.lower() == "title":
                    return HEADING_LEVEL_ONE
                if val.lower() == "subtitle":
                    return HEADING_LEVEL_TWO
                m_h = DOCX_HEADING_STYLE_RE.match(val)
                if m_h:
                    lvl = int(m_h.group(SINGLE_GROUP_INDEX))
                    return min(max(lvl, HEADING_LEVEL_ONE), HEADING_LEVEL_MAX)
            elif ptag == "outlineLvl":
                for attr_k, attr_v in prop.attrib.items():
                    if _local_tag(attr_k) == "val" and attr_v.isdigit():
                        lvl = int(attr_v) + ONE_COUNT
                        return min(max(lvl, HEADING_LEVEL_ONE), HEADING_LEVEL_MAX)
    clean = text.strip()
    if len(clean) <= MAX_HEADING_FALLBACK_CHARS and (
        PLAIN_SECTION_HEADING_RE.match(clean) or NUMBERED_HEADING_RE.match(clean)
    ):
        return HEADING_LEVEL_ONE
    return ZERO_COUNT


def _append_section_block(
    sections: list[dict[str, Any]],
    heading: str,
    level: int,
) -> dict[str, Any]:
    sec: dict[str, Any] = {
        "index": len(sections),
        "level": level,
        "heading": heading.strip(),
        "paragraphs": [],
        "table_rows": [],
    }
    sections.append(sec)
    return sec


def _ensure_current_section(sections: list[dict[str, Any]]) -> dict[str, Any]:
    if not sections:
        return _append_section_block(sections, "Preamble", HEADING_LEVEL_ONE)
    return sections[-ONE_COUNT]


def _parse_docx_sections(path: Path) -> list[dict[str, Any]]:
    """Parse `.docx` sections natively via `zipfile` + OOXML ElementTree."""
    with zipfile.ZipFile(path, "r") as zf:
        if "word/document.xml" not in zf.namelist():
            raise ValueError(f"Invalid .docx archive (missing word/document.xml): {path}")
        xml_bytes = zf.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    body = None
    for elem in root:
        if _local_tag(elem.tag) == "body":
            body = elem
            break
    if body is None:
        raise ValueError(f"Invalid .docx document (missing w:body): {path}")

    sections: list[dict[str, Any]] = []
    for child in body:
        cname = _local_tag(child.tag)
        if cname == "p":
            text = _extract_ooxml_text(child).strip()
            if not text:
                continue
            lvl = _docx_heading_level(child, text)
            if lvl > ZERO_COUNT:
                _append_section_block(sections, text, lvl)
            else:
                _ensure_current_section(sections)["paragraphs"].append(text)
        elif cname == "tbl":
            sec = _ensure_current_section(sections)
            for row in child:
                if _local_tag(row.tag) != "tr":
                    continue
                cells: list[str] = []
                for cell in row:
                    if _local_tag(cell.tag) == "tc":
                        ctext = " ".join(_extract_ooxml_text(cell).split())
                        if ctext:
                            cells.append(ctext)
                if cells:
                    sec["table_rows"].append(" | ".join(cells))
    return sections


def _flush_paragraph(buf: list[str], sections: list[dict[str, Any]]) -> None:
    if not buf:
        return
    para = " ".join(line.strip() for line in buf if line.strip()).strip()
    buf.clear()
    if para:
        _ensure_current_section(sections)["paragraphs"].append(para)


def _parse_markdown_sections(text: str) -> list[dict[str, Any]]:
    """Parse Markdown ATX/Setext headings and prose paragraphs."""
    sections: list[dict[str, Any]] = []
    lines = text.splitlines()
    buf: list[str] = []
    in_fence = False
    idx = ZERO_COUNT
    total = len(lines)
    while idx < total:
        line = lines[idx]
        if FENCE_RE.match(line):
            in_fence = not in_fence
            buf.append(line)
            idx += ONE_COUNT
            continue
        if not in_fence:
            m_atx = ATX_HEADING_RE.match(line)
            if m_atx:
                _flush_paragraph(buf, sections)
                lvl = len(m_atx.group(SINGLE_GROUP_INDEX))
                _append_section_block(sections, m_atx.group(SECOND_GROUP_INDEX), lvl)
                idx += ONE_COUNT
                continue
            if idx + ONE_COUNT < total and line.strip():
                nxt = lines[idx + ONE_COUNT]
                if SETEXT_H1_RE.match(nxt) or SETEXT_H2_RE.match(nxt):
                    _flush_paragraph(buf, sections)
                    lvl = HEADING_LEVEL_ONE if SETEXT_H1_RE.match(nxt) else HEADING_LEVEL_TWO
                    _append_section_block(sections, line.strip(), lvl)
                    idx += ADJACENT_PARAGRAPH_WINDOW
                    continue
            if not line.strip():
                _flush_paragraph(buf, sections)
                idx += ONE_COUNT
                continue
        buf.append(line)
        idx += ONE_COUNT
    _flush_paragraph(buf, sections)
    return sections


def _clean_tex_line(raw: str) -> str:
    stripped = TEX_COMMENT_RE.sub("", raw)
    stripped = TEX_ESCAPED_PCT_RE.sub("%", stripped)
    stripped = TEX_FORMAT_CMD_RE.sub(r"\1", stripped)
    stripped = TEX_REF_RE.sub(r"\1", stripped)
    return stripped.replace("~", " ")


def _parse_tex_sections(text: str) -> list[dict[str, Any]]:
    """Parse LaTeX abstract and section/subsection headings."""
    sections: list[dict[str, Any]] = []
    buf: list[str] = []
    for raw_line in text.splitlines():
        line = _clean_tex_line(raw_line)
        if TEX_ABSTRACT_BEGIN_RE.search(line):
            _flush_paragraph(buf, sections)
            _append_section_block(sections, "Abstract", HEADING_LEVEL_ONE)
            continue
        if TEX_ABSTRACT_END_RE.search(line):
            _flush_paragraph(buf, sections)
            continue
        m_sec = TEX_HEADING_RE.search(line)
        if m_sec:
            _flush_paragraph(buf, sections)
            cmd = m_sec.group("cmd")
            lvl = TEX_LEVEL_MAP[cmd]
            _append_section_block(sections, m_sec.group("title"), lvl)
            continue
        if not line.strip():
            _flush_paragraph(buf, sections)
            continue
        buf.append(line)
    _flush_paragraph(buf, sections)
    return sections


def _parse_plain_sections(text: str) -> list[dict[str, Any]]:
    sections: list[dict[str, Any]] = []
    buf: list[str] = []
    for raw_line in text.splitlines():
        clean = raw_line.strip()
        if not clean:
            _flush_paragraph(buf, sections)
            continue
        if len(clean) <= MAX_HEADING_FALLBACK_CHARS and (
            PLAIN_SECTION_HEADING_RE.match(clean) or NUMBERED_HEADING_RE.match(clean)
        ):
            _flush_paragraph(buf, sections)
            _append_section_block(sections, clean, HEADING_LEVEL_ONE)
            continue
        buf.append(clean)
    _flush_paragraph(buf, sections)
    return sections


def parse_manuscript_sections(manuscript_path: Path) -> list[dict[str, Any]]:
    """Parse manuscript into ordered section records with combined full text."""
    suffix = manuscript_path.suffix.lower()
    if suffix == ".docx":
        sections = _parse_docx_sections(manuscript_path)
    else:
        raw_text = manuscript_path.read_text(encoding="utf-8")
        if suffix in (".md", ".markdown"):
            sections = _parse_markdown_sections(raw_text)
        elif suffix in (".tex", ".latex"):
            sections = _parse_tex_sections(raw_text)
        else:
            sections = _parse_plain_sections(raw_text)

    if not sections:
        sections = _append_empty_fallback(manuscript_path)

    for idx, sec in enumerate(sections):
        sec["index"] = idx
        parts = list(sec["paragraphs"]) + list(sec["table_rows"])
        full_text = "\n\n".join(parts).strip()
        sec["text"] = full_text
        sec["sha256"] = text_sha256(full_text)
    return sections


def _append_empty_fallback(path: Path) -> list[dict[str, Any]]:
    return [
        {
            "index": ZERO_COUNT,
            "level": HEADING_LEVEL_ONE,
            "heading": path.stem,
            "paragraphs": [],
            "table_rows": [],
        }
    ]


def _canonical_anchor_kind(raw_kind: str) -> str:
    low = raw_kind.lower().rstrip(".")
    if low.startswith("fig"):
        return "Fig."
    if low.startswith("tab"):
        return "Table"
    if low.startswith("eq"):
        return "Eq."
    return "Scheme"


def extract_display_anchors(text: str) -> list[dict[str, str]]:
    """Extract canonicalized display/equation anchors (`Fig. N`, `Table N`, `Eq. N`)."""
    found: list[dict[str, str]] = []
    seen: set[str] = set()

    for m_comp in ANCHOR_COMPOUND_RE.finditer(text):
        kind_norm = _canonical_anchor_kind(m_comp.group("kind"))
        for grp in ("first", "second"):
            canonical = f"{kind_norm} {m_comp.group(grp)}"
            if canonical not in seen:
                seen.add(canonical)
                found.append(
                    {
                        "canonical": canonical,
                        "key": f"anchor:{canonical}",
                        "raw": m_comp.group(FULL_MATCH_INDEX),
                    }
                )

    for m_single in ANCHOR_SINGLE_RE.finditer(text):
        kind_norm = _canonical_anchor_kind(m_single.group("kind"))
        canonical = f"{kind_norm} {m_single.group('id')}"
        if canonical not in seen:
            seen.add(canonical)
            found.append(
                {
                    "canonical": canonical,
                    "key": f"anchor:{canonical}",
                    "raw": m_single.group(FULL_MATCH_INDEX),
                }
            )
    return found


def _canonicalize_unit(raw_unit: str | None) -> str:
    if not raw_unit:
        return ""
    cleaned = raw_unit.strip()
    if cleaned in UNIT_ALIASES:
        return UNIT_ALIASES[cleaned]
    return cleaned


def _normalize_magnitude(num_str: str) -> str | None:
    try:
        dec = Decimal(num_str)
    except InvalidOperation:
        return None
    if not dec.is_finite():
        return None
    norm = dec.normalize()
    text = format(norm, "f") if "E" not in str(norm) and "e" not in str(norm) else str(norm)
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    if text in ("", "-0"):
        return "0"
    return text


def _is_bare_year(num_str: str, unit: str) -> bool:
    if unit or "." in num_str or "e" in num_str.lower():
        return False
    if not num_str.isdigit():
        return False
    val = int(num_str)
    return YEAR_MIN <= val <= YEAR_MAX


def _is_low_signal_unitless_int(num_str: str, unit: str) -> bool:
    if unit or "." in num_str or "e" in num_str.lower():
        return False
    if not num_str.isdigit():
        return False
    return int(num_str) < MIN_UNITLESS_INTEGER_TRACK


def _mask_non_data_numbers(text: str) -> str:
    masked = MASK_STRUCTURAL_RE.sub(lambda m: " " * len(m.group(FULL_MATCH_INDEX)), text)
    masked = MASK_BRACKET_CITE_RE.sub(lambda m: " " * len(m.group(FULL_MATCH_INDEX)), masked)
    masked = MASK_PAREN_YEAR_RE.sub(
        lambda m: re.sub(r"\b(?:19|20)\d{2}\b", "    ", m.group(FULL_MATCH_INDEX)),
        masked,
    )
    return masked


def extract_numeric_values(text: str) -> list[dict[str, str]]:
    """Extract quantitative numeric values with normalized magnitude and unit."""
    masked = _mask_non_data_numbers(text)
    results: list[dict[str, str]] = []
    seen_keys: set[str] = set()
    for match in NUMERIC_VALUE_RE.finditer(masked):
        raw_num = match.group("num")
        unit = _canonicalize_unit(match.group("unit"))
        if _is_bare_year(raw_num, unit):
            continue
        if _is_low_signal_unitless_int(raw_num, unit):
            continue
        mag = _normalize_magnitude(raw_num)
        if mag is None:
            continue
        sign_raw = match.group("sign") or ""
        sign = "-" if sign_raw in ("-", "−") else "+"
        key = f"num:{mag}|{unit}" if unit else f"num:{mag}"
        if key in seen_keys:
            continue
        seen_keys.add(key)
        raw_display = match.group(FULL_MATCH_INDEX).strip()
        results.append(
            {
                "key": key,
                "raw": raw_display,
                "magnitude": mag,
                "sign": sign,
                "unit": unit,
            }
        )
    return results


def extract_symbols_and_units(sections: list[dict[str, Any]]) -> tuple[list[dict[str, str]], list[str]]:
    """Extract acronym/symbol definitions and distinct physical units across the manuscript."""
    symbols: list[dict[str, str]] = []
    seen_syms: set[str] = set()
    units: set[str] = set()

    for sec in sections:
        text = sec["text"]
        heading = sec["heading"]
        for m_acr in ACRONYM_DEF_RE.finditer(text):
            acronym = m_acr.group(SECOND_GROUP_INDEX).strip()
            expansion = m_acr.group(SINGLE_GROUP_INDEX).strip()
            if acronym not in seen_syms:
                seen_syms.add(acronym)
                symbols.append(
                    {
                        "symbol": acronym,
                        "definition": expansion,
                        "kind": "acronym",
                        "section": heading,
                    }
                )
        for m_sym in SYMBOL_ASSIGN_RE.finditer(text):
            sym = m_sym.group("sym").strip()
            rhs = m_sym.group("rhs").strip()
            if sym not in seen_syms:
                seen_syms.add(sym)
                symbols.append(
                    {
                        "symbol": sym,
                        "definition": rhs,
                        "kind": "parameter",
                        "section": heading,
                    }
                )
        for item in extract_numeric_values(text):
            if item["unit"]:
                units.add(item["unit"])

    return symbols[:MAX_DEFINED_SYMBOLS], sorted(units)


def _normalize_heading_for_match(heading: str) -> str:
    stripped = LEADING_SECTION_NUM_RE.sub("", heading.strip())
    return " ".join(stripped.lower().split())


def resolve_target_section(sections: list[dict[str, Any]], target_section: str) -> dict[str, Any]:
    """Resolve `target_section` heading deterministically (exact -> unnumbered -> substring)."""
    query_raw = target_section.strip()
    if not query_raw:
        raise ValueError("target_section must be a non-empty section heading")
    query_low = query_raw.lower()
    query_norm = _normalize_heading_for_match(query_raw)

    for sec in sections:
        if sec["heading"].strip().lower() == query_low:
            return sec
    for sec in sections:
        if _normalize_heading_for_match(sec["heading"]) == query_norm:
            return sec
    for sec in sections:
        if query_norm and query_norm in _normalize_heading_for_match(sec["heading"]):
            return sec

    available = [sec["heading"] for sec in sections]
    raise ValueError(f"Section `{target_section}` not found. Available sections: {available}")


def _make_snippet(text: str, needle: str, max_chars: int = SNIPPET_MAX_CHARS) -> str:
    compact = " ".join(text.split())
    if not compact:
        return ""
    pos = compact.lower().find(needle.lower())
    if pos < ZERO_COUNT:
        return compact[:max_chars]
    start = max(ZERO_COUNT, pos - SNIPPET_RADIUS_CHARS)
    end = min(len(compact), pos + len(needle) + SNIPPET_RADIUS_CHARS)
    snippet = compact[start:end].strip()
    if len(snippet) > max_chars:
        snippet = snippet[:max_chars].rstrip()
    return snippet


def compute_downstream_dependencies(
    sections: list[dict[str, Any]],
    target_index: int,
) -> list[dict[str, Any]]:
    """Find every numeric value and display anchor in `target_section` referenced in later sections."""
    target = sections[target_index]
    target_anchors = extract_display_anchors(target["text"])
    target_numbers = extract_numeric_values(target["text"])
    later_sections = [sec for sec in sections if sec["index"] > target_index]

    later_indexed: list[dict[str, Any]] = []
    for sec in later_sections:
        sec_anchors = {a["key"]: a for a in extract_display_anchors(sec["text"])}
        sec_nums = extract_numeric_values(sec["text"])
        sec_num_by_key = {n["key"]: n for n in sec_nums}
        sec_unitless_decimals = {
            n["magnitude"]: n for n in sec_nums if (not n["unit"]) and ("." in n["magnitude"])
        }
        later_indexed.append(
            {
                "section": sec,
                "anchors": sec_anchors,
                "num_by_key": sec_num_by_key,
                "unitless_decimals": sec_unitless_decimals,
            }
        )

    deps: list[dict[str, Any]] = []
    for anch in target_anchors:
        refs: list[dict[str, Any]] = []
        for entry in later_indexed:
            if anch["key"] in entry["anchors"]:
                sec = entry["section"]
                raw_hit = entry["anchors"][anch["key"]]["raw"]
                refs.append(
                    {
                        "section_index": sec["index"],
                        "heading": sec["heading"],
                        "snippet": _make_snippet(sec["text"], raw_hit),
                    }
                )
        if refs:
            deps.append(
                {
                    "kind": "anchor",
                    "key": anch["key"],
                    "value": anch["canonical"],
                    "canonical": anch["canonical"],
                    "referenced_in": refs,
                }
            )

    for num in target_numbers:
        refs = []
        for entry in later_indexed:
            hit = entry["num_by_key"].get(num["key"])
            if hit is None and num["unit"] and "." in num["magnitude"]:
                hit = entry["unitless_decimals"].get(num["magnitude"])
            if hit is not None:
                sec = entry["section"]
                refs.append(
                    {
                        "section_index": sec["index"],
                        "heading": sec["heading"],
                        "snippet": _make_snippet(sec["text"], hit["raw"]),
                    }
                )
        if refs:
            deps.append(
                {
                    "kind": "numeric",
                    "key": num["key"],
                    "value": num["raw"],
                    "magnitude": num["magnitude"],
                    "unit": num["unit"],
                    "referenced_in": refs,
                }
            )
    return deps


def _collect_adjacent_context(sections: list[dict[str, Any]], target_index: int) -> dict[str, list[str]]:
    preceding: list[str] = []
    for sec in sections[:target_index]:
        for para in sec["paragraphs"]:
            preceding.append(para[:ADJACENT_PARA_MAX_CHARS])
    following: list[str] = []
    for sec in sections[target_index + ONE_COUNT :]:
        for para in sec["paragraphs"]:
            following.append(para[:ADJACENT_PARA_MAX_CHARS])
    return {
        "preceding_paragraphs": preceding[-ADJACENT_PARAGRAPH_WINDOW:],
        "following_paragraphs": following[:ADJACENT_PARAGRAPH_WINDOW],
    }


def _collect_relevant_display_mentions(
    sections: list[dict[str, Any]],
    target_anchor_keys: set[str],
) -> list[dict[str, Any]]:
    mentions: list[dict[str, Any]] = []
    seen_pairs: set[tuple[str, int]] = set()
    for sec in sections:
        for anch in extract_display_anchors(sec["text"]):
            if anch["key"] not in target_anchor_keys:
                continue
            pair = (anch["canonical"], sec["index"])
            if pair in seen_pairs:
                continue
            seen_pairs.add(pair)
            mentions.append(
                {
                    "anchor": anch["canonical"],
                    "section_index": sec["index"],
                    "heading": sec["heading"],
                    "snippet": _make_snippet(sec["text"], anch["raw"]),
                }
            )
            if len(mentions) >= MAX_RELEVANT_DISPLAYS:
                return mentions
    return mentions


def estimate_token_count(payload: dict[str, Any]) -> int:
    """Deterministically estimate token count from compact JSON byte length."""
    serialized = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return (len(serialized) + CHARS_PER_TOKEN_ESTIMATE - ONE_COUNT) // CHARS_PER_TOKEN_ESTIMATE


def _enforce_token_budget(spine: dict[str, Any], max_tokens: int) -> None:
    """Trim non-critical verbose fields deterministically while preserving dependency locks."""
    budget = max(max_tokens, MIN_TOKEN_BUDGET)
    trimmed = False
    est = estimate_token_count(spine)
    if est > budget:
        trimmed = True
        for row in spine["section_outline"]:
            row["summary"] = row["summary"][:COMPACT_SUMMARY_MAX_CHARS]
        spine["adjacent_context"]["preceding_paragraphs"] = [
            p[:COMPACT_ADJACENT_PARA_MAX_CHARS]
            for p in spine["adjacent_context"]["preceding_paragraphs"]
        ]
        spine["adjacent_context"]["following_paragraphs"] = [
            p[:COMPACT_ADJACENT_PARA_MAX_CHARS]
            for p in spine["adjacent_context"]["following_paragraphs"]
        ]
        est = estimate_token_count(spine)

    if est > budget:
        for dep in spine["downstream_dependencies"]:
            for ref in dep["referenced_in"]:
                ref["snippet"] = ref["snippet"][:COMPACT_SNIPPET_MAX_CHARS]
        spine["anchors"]["relevant_display_mentions"] = [
            {
                "anchor": m["anchor"],
                "section_index": m["section_index"],
                "heading": m["heading"],
                "snippet": m["snippet"][:COMPACT_SNIPPET_MAX_CHARS],
            }
            for m in spine["anchors"]["relevant_display_mentions"][:ADJACENT_PARAGRAPH_WINDOW]
        ]
        spine["defined_symbols"] = spine["defined_symbols"][:COMPACT_DEFINED_SYMBOLS]
        est = estimate_token_count(spine)

    if est > budget:
        for row in spine["section_outline"]:
            row["summary"] = ""
        spine["adjacent_context"] = {"preceding_paragraphs": [], "following_paragraphs": []}
        spine["anchors"]["relevant_display_mentions"] = []
        for dep in spine["downstream_dependencies"]:
            for ref in dep["referenced_in"]:
                ref["snippet"] = ""
        est = estimate_token_count(spine)

    spine["max_tokens"] = budget
    spine["token_estimate"] = est
    spine["within_budget"] = est <= budget
    spine["trimmed"] = trimmed


def verify_spine_freshness(
    spine_or_path: dict[str, Any] | Path | str,
    manuscript_path: Path | str,
) -> dict[str, Any]:
    """Deterministically check whether a cached spine matches the live manuscript SHA-256."""
    mpath = Path(manuscript_path)
    if not mpath.is_file():
        raise FileNotFoundError(f"Manuscript not found: {mpath}")
    if isinstance(spine_or_path, dict):
        spine = spine_or_path
    else:
        spath = Path(spine_or_path)
        if not spath.is_file():
            raise FileNotFoundError(f"Spine cache not found: {spath}")
        spine = json.loads(spath.read_text(encoding="utf-8"))

    recorded_sha = str(spine.get("source_sha256") or "")
    live_sha = file_sha256(mpath)
    fresh = bool(recorded_sha) and (recorded_sha == live_sha)
    return {
        "fresh": fresh,
        "stale": not fresh,
        "recorded_sha256": recorded_sha,
        "live_sha256": live_sha,
    }


def _try_load_cached_spine(
    cache_path: Path,
    live_sha: str,
    target_section: str,
    max_tokens: int,
    manuscript_name: str,
) -> tuple[dict[str, Any] | None, str | None]:
    if not cache_path.is_file():
        return None, None
    try:
        cached = json.loads(cache_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None, None
    if not isinstance(cached, dict):
        return None, None
    cached_sha = str(cached.get("source_sha256") or "")
    same_sha = cached_sha == live_sha
    same_target = str(cached.get("target_section_query") or "") == target_section
    same_budget = cached.get("max_tokens") == max(max_tokens, MIN_TOKEN_BUDGET)
    same_file = str(cached.get("manuscript_name") or "") == manuscript_name
    if same_sha and same_target and same_budget and same_file:
        cached["cache_status"] = "HIT"
        return cached, None
    if cached_sha and not same_sha:
        return None, cached_sha
    return None, None


def build_context_spine(
    manuscript_path: Path | str,
    target_section: str,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    project_dir: Path | str | None = None,
    force_rebuild: bool = False,
) -> dict[str, Any]:
    """Build (or load SHA-256 cached) Manuscript Context Spine for a scoped edit."""
    mpath = Path(manuscript_path)
    if not mpath.is_file():
        raise FileNotFoundError(f"Manuscript not found: {mpath}")

    live_sha = file_sha256(mpath)
    cache_path: Path | None = None
    previous_sha: str | None = None
    if project_dir is not None:
        pdir = Path(project_dir)
        pdir.mkdir(parents=True, exist_ok=True)
        cache_path = pdir / SPINE_CACHE_FILENAME
        if not force_rebuild:
            cached, prev_sha = _try_load_cached_spine(
                cache_path=cache_path,
                live_sha=live_sha,
                target_section=target_section,
                max_tokens=max_tokens,
                manuscript_name=mpath.name,
            )
            if cached is not None:
                return cached
            previous_sha = prev_sha

    sections = parse_manuscript_sections(mpath)
    target = resolve_target_section(sections, target_section)
    target_idx = target["index"]

    all_anchors_set: list[str] = []
    seen_all_anchors: set[str] = set()
    outline: list[dict[str, Any]] = []
    for sec in sections:
        sec_anchors = extract_display_anchors(sec["text"])
        for anch in sec_anchors:
            if anch["canonical"] not in seen_all_anchors:
                seen_all_anchors.add(anch["canonical"])
                all_anchors_set.append(anch["canonical"])
        outline.append(
            {
                "index": sec["index"],
                "level": sec["level"],
                "heading": sec["heading"],
                "scope": "mutable" if sec["index"] == target_idx else "frozen",
                "anchor_count": len(sec_anchors),
                "word_count": len(sec["text"].split()),
                "summary": " ".join(sec["text"].split())[:SECTION_SUMMARY_MAX_CHARS],
            }
        )

    target_anchors = extract_display_anchors(target["text"])
    target_anchor_keys = {a["key"] for a in target_anchors}
    target_numbers = extract_numeric_values(target["text"])
    defined_symbols, units = extract_symbols_and_units(sections)
    downstream_deps = compute_downstream_dependencies(sections, target_idx)

    cache_status = "STALE_REBUILT" if previous_sha else "BUILT"
    spine: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "architecture_principle": ARCHITECTURE_PRINCIPLE,
        "manuscript_path": str(mpath),
        "manuscript_name": mpath.name,
        "manuscript_format": mpath.suffix.lower() or ".txt",
        "source_sha256": live_sha,
        "cache_status": cache_status,
        "previous_source_sha256": previous_sha,
        "target_section_query": target_section,
        "target_section": target["heading"],
        "target_section_index": target_idx,
        "target_section_sha256": target["sha256"],
        "max_tokens": max(max_tokens, MIN_TOKEN_BUDGET),
        "token_estimate": ZERO_COUNT,
        "within_budget": True,
        "trimmed": False,
        "section_outline": outline,
        "adjacent_context": _collect_adjacent_context(sections, target_idx),
        "anchors": {
            "all_displays": all_anchors_set,
            "target_section_displays": [a["canonical"] for a in target_anchors],
            "relevant_display_mentions": _collect_relevant_display_mentions(
                sections,
                target_anchor_keys,
            ),
        },
        "defined_symbols": defined_symbols,
        "units": units,
        "target_section_numbers": [n["raw"] for n in target_numbers],
        "downstream_dependencies": downstream_deps,
    }
    _enforce_token_budget(spine, max_tokens)

    if cache_path is not None:
        cache_path.write_text(
            json.dumps(spine, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    return spine


def check_scoped_edit_orphans(
    spine: dict[str, Any],
    revised_section_text: str,
) -> dict[str, Any]:
    """Flag any downstream-referenced number or display anchor deleted from `target_section`."""
    revised_anchors = {a["key"] for a in extract_display_anchors(revised_section_text)}
    revised_nums = extract_numeric_values(revised_section_text)
    revised_num_keys = {n["key"] for n in revised_nums}
    revised_unitless_decimals = {
        n["magnitude"] for n in revised_nums if (not n["unit"]) and ("." in n["magnitude"])
    }

    deps = spine.get("downstream_dependencies")
    if not isinstance(deps, list):
        raise ValueError("Spine missing `downstream_dependencies` list")

    orphans: list[dict[str, Any]] = []
    for dep in deps:
        kind = dep.get("kind")
        key = str(dep.get("key") or "")
        if kind == "anchor":
            if key not in revised_anchors:
                orphans.append(
                    {
                        "orphan_class": CLASS_B_ORPHAN_CODE,
                        "kind": "anchor",
                        "key": key,
                        "value": dep.get("value", ""),
                        "referenced_in": dep.get("referenced_in", []),
                        "reason": f"Downstream-referenced display anchor `{dep.get('value', '')}` was deleted from target section.",
                    }
                )
        elif kind == "numeric":
            present = key in revised_num_keys
            mag = str(dep.get("magnitude") or "")
            unit = str(dep.get("unit") or "")
            if (not present) and unit and ("." in mag) and (mag in revised_unitless_decimals):
                present = True
            if not present:
                orphans.append(
                    {
                        "orphan_class": CLASS_B_ORPHAN_CODE,
                        "kind": "numeric",
                        "key": key,
                        "value": dep.get("value", ""),
                        "magnitude": mag,
                        "unit": unit,
                        "referenced_in": dep.get("referenced_in", []),
                        "reason": f"Downstream-referenced numeric value `{dep.get('value', '')}` was deleted from target section.",
                    }
                )

    passed = len(orphans) == ZERO_COUNT
    return {
        "pass": passed,
        "orphan_class": "NONE" if passed else CLASS_B_ORPHAN_CODE,
        "checked_dependency_count": len(deps),
        "orphan_count": len(orphans),
        "orphans": orphans,
        "target_section": spine.get("target_section", ""),
        "source_sha256": spine.get("source_sha256", ""),
    }
