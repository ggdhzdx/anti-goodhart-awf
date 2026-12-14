#!/usr/bin/env python3
"""CiteGuard: deterministic offline citation, quote, evidence-table, and BibTeX auditor.

Zero-network, stdlib-first verification engine (optional PyMuPDF `fitz` for PDF page extraction)
providing:
  1. 7-pass exclusive-span citation parser with same-sentence direct quote binding.
  2. Secondary citation stripper and opaque context-key defense against telephone-game citations.
  3. PDF quote verifier with NFKC ligature unfolding, cross-line hyphenation repair, and Hough
     word-offset voting + top-K window Levenshtein matching.
  4. Evidence-table honesty linter and Excel CSV formula-injection guard.
  5. Brace-depth-aware BibTeX parser, offline DOI/PMID/ISBN-10/13 validator, duplicate detector,
     and paper-mill tortured-phrase scanner.
"""
from __future__ import annotations

import argparse
from bisect import bisect_right
from collections import Counter
import csv
import hashlib
import importlib
import io
import json
import math
from pathlib import Path
import re
import sys
import unicodedata
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple, Union

# ---------------------------------------------------------------------------
# Named constants (zero magic numbers)
# ---------------------------------------------------------------------------
DEFAULT_FUZZY_THRESHOLD: float = 0.85
EXACT_MATCH_SIMILARITY: float = 1.0
ZERO_SIMILARITY: float = 0.0
SIMILARITY_ROUND_DIGITS: int = 4

MIN_QUOTE_WORDS: int = 4
QUOTE_POST_MAX_GAP: int = 80
QUOTE_PRE_MAX_GAP: int = 60
BLOCKQUOTE_MAX_GAP: int = 3
MAX_NUMERIC_RANGE_SPAN: int = 50
ZOTERO_KEY_LENGTH: int = 8

HOUGH_MIN_VOTE_FLOOR: int = 2
HOUGH_VOTE_FRACTION: float = 0.3
HOUGH_TOP_K_CANDIDATES: int = 10
WINDOW_WORD_DELTAS: Tuple[int, ...] = (0, -2, -1, 1, 2)
ELLIPSIS_MAX_BRIDGE_CHARS: int = 600

OPAQUE_KEY_PREFIX: str = "pqac-"
OPAQUE_KEY_HEX_LEN: int = 8
SIGNAL_ID_HEX_LEN: int = 12

ISBN10_LENGTH: int = 10
ISBN13_LENGTH: int = 13
ISBN10_MODULUS: int = 11
ISBN13_MODULUS: int = 10
ISBN10_X_VALUE: int = 10
ISBN13_ODD_WEIGHT: int = 1
ISBN13_EVEN_WEIGHT: int = 3
ISBN13_VALID_PREFIXES: Tuple[str, str] = ("978", "979")

PMID_MIN_DIGITS: int = 1
PMID_MAX_DIGITS: int = 9
DOI_MIN_REGISTRANT_DIGITS: int = 4

PASS_LEVEL_PANDOC_BRACKET: int = 1
PASS_LEVEL_LATEX_CITE: int = 2
PASS_LEVEL_BARE_AT: int = 3
PASS_LEVEL_NUMERIC: int = 4
PASS_LEVEL_BARE_DOI: int = 5
PASS_LEVEL_NARRATIVE_AY: int = 6
PASS_LEVEL_PARENTHETICAL_AY: int = 7

VALID_COVERAGE_VALUES: frozenset[str] = frozenset(
    {"passage", "abstract", "title_only", "unavailable"}
)
VALID_SUPPORT_VALUES: frozenset[str] = frozenset(
    {"supported", "contradicted", "partial", "unverified"}
)

FORMULA_TRIGGER_CHARS: frozenset[str] = frozenset({"=", "+", "-", "@", "\t", "\r"})

SINGLE_QUOTE_CHARS: frozenset[str] = frozenset(
    {"'", "\u2018", "\u2019", "\u201a", "\u201b", "\u2032", "\u0060", "\u00b4"}
)
DOUBLE_QUOTE_CHARS: frozenset[str] = frozenset(
    {
        '"',
        "\u201c",
        "\u201d",
        "\u201e",
        "\u201f",
        "\u2033",
        "\u00ab",
        "\u00bb",
        "\u300c",
        "\u300d",
        "\u300e",
        "\u300f",
    }
)
DASH_CHARS: frozenset[str] = frozenset(
    {
        "-",
        "\u2010",
        "\u2011",
        "\u2012",
        "\u2013",
        "\u2014",
        "\u2015",
        "\u2212",
        "\ufe58",
        "\ufe63",
        "\uff0d",
    }
)
HYPHEN_LINEBREAK_CHARS: frozenset[str] = frozenset({"-", "\u2010", "\u2011", "\u00ad"})

# Unambiguous paper-mill tortured phrases mapped to canonical scientific terms.
TORTURED_PHRASE_MAP: Dict[str, str] = {
    "counterfeit consciousness": "artificial intelligence",
    "counterfeit neural": "artificial neural",
    "colossal information": "big data",
    "bosom peril": "breast cancer",
    "bosom malignancy": "breast cancer",
    "profound learning": "deep learning",
    "irregular timberland": "random forest",
    "arbitrary backwoods": "random forest",
    "flag to clamor": "signal to noise",
    "sign to clamor": "signal to noise",
    "backing vector machine": "support vector machine",
    "help vector machine": "support vector machine",
    "hereditary calculation": "genetic algorithm",
    "fluffy rationale": "fuzzy logic",
    "mean squared blunder": "mean squared error",
    "root mean square blunder": "root mean square error",
    "guileless bayes": "naive Bayes",
    "haze processing": "cloud computing",
    "worldwide temperature alteration": "global warming",
    "sun powered vitality": "solar energy",
    "kinetic vitality": "kinetic energy",
    "warmth move": "heat transfer",
    "x-beam diffraction": "X-ray diffraction",
    "filtered electron microscopy": "scanning electron microscopy",
    "fourier change infrared": "Fourier transform infrared",
    "nuclear power microscopy": "atomic force microscopy",
}

# ---------------------------------------------------------------------------
# Compiled regular expressions
# ---------------------------------------------------------------------------
_FENCED_CODE_RE = re.compile(
    r"(?m)^[ \t]*(?:`{3,}|~{3,})[^\n]*\n[\s\S]*?^[ \t]*(?:`{3,}|~{3,})[ \t]*$"
)
_LATEX_VERBATIM_RE = re.compile(
    r"\\begin\{(verbatim|lstlisting|minted)\*?\}[\s\S]*?\\end\{\1\*?\}"
)
_LATEX_VERB_RE = re.compile(r"\\verb\*?([^\s\w])(?:(?!\1).)*\1")
_INLINE_CODE_RE = re.compile(r"`[^`\n]+`")

_REFERENCES_HEADING_RE = re.compile(
    r"(?im)^(?:#{1,6}\s+)?(?:references|bibliography)\s*$"
)
_NUMBERED_REF_ENTRY_RE = re.compile(
    r"(?m)^[ \t]*(?:\[(\d+)\]|(\d+)\.)[ \t]+(.+?)(?=\n[ \t]*(?:\[\d+\]|\d+\.)[ \t]+|\n\s*\n|\Z)",
    re.DOTALL,
)

_PANDOC_BRACKET_RE = re.compile(r"\[([^\[\]\n]*@[A-Za-z0-9_][A-Za-z0-9_.:+-]*[^\[\]\n]*)\]")
_PANDOC_AT_KEY_RE = re.compile(r"(?<![A-Za-z0-9_.-])@([A-Za-z0-9_][A-Za-z0-9_.:+-]*[A-Za-z0-9_]|[A-Za-z0-9_])")
_ZOTERO_KEY_RE = re.compile(r"^[A-Z0-9]{8}$")

_LATEX_CITE_RE = re.compile(
    r"\\([A-Za-z]*cite[A-Za-z]*)\*?"
    r"(?:\[([^\]]*)\])?"
    r"(?:\[([^\]]*)\])?"
    r"\{([^}]+)\}"
)

_BARE_AT_RE = re.compile(
    r"(?<![A-Za-z0-9_.+-])@([A-Za-z][A-Za-z0-9_.:-]*[A-Za-z0-9_])"
)

_NUMERIC_BRACKET_RE = re.compile(
    r"\[([1-9]\d*(?:\s*[-–—]\s*[1-9]\d*)?(?:\s*,\s*[1-9]\d*(?:\s*[-–—]\s*[1-9]\d*)?)*)\](?!\()"
)

_BARE_DOI_RE = re.compile(
    r"(?:https?://(?:dx\.)?doi\.org/|doi:\s*)?(10\.\d{4,9}/[^\s<>\"'\]\}]+)",
    re.IGNORECASE,
)

_AUTHOR_WORD = r"[A-Z\u00C0-\u00D6\u00D8-\u00DE][A-Za-z\u00C0-\u024F'\u2019-]+"
_AUTHOR_PREFIX = r"(?:(?:van|von|de|del|della|der|den|la|le|da|di|du|st\.?)\s+)*"
_SINGLE_AUTHOR = rf"{_AUTHOR_PREFIX}{_AUTHOR_WORD}"
_AUTHOR_CLAUSE = (
    rf"{_SINGLE_AUTHOR}"
    rf"(?:\s+et\s+al\.?|\s+(?:&|and)\s+{_SINGLE_AUTHOR})?"
)
_YEAR_PATTERN = r"(?:19|20)\d{2}[a-z]?"
_LOCATOR_CLAUSE = r"(?:,\s*(?:pp?\.|ch\.|chap\.|sec\.|fig\.|table)\s*[0-9A-Za-z–-]+)?"

_NARRATIVE_AY_RE = re.compile(
    rf"\b({_AUTHOR_CLAUSE})\s*\(({_YEAR_PATTERN}{_LOCATOR_CLAUSE})\)"
)
_PAREN_GROUP_RE = re.compile(r"\(([^()\n]{4,240})\)")
_PAREN_ITEM_RE = re.compile(
    rf"^(?:(?:see|cf\.|e\.g\.|i\.e\.|compare|adapted\s+from)\s+)*"
    rf"({_AUTHOR_CLAUSE}),?\s+({_YEAR_PATTERN})({_LOCATOR_CLAUSE})$",
    re.IGNORECASE,
)

_BLOCKQUOTE_RE = re.compile(r"(?m)(?:^[ \t]*>[^\n]*(?:\n|$))+")
_LATEX_QUOTE_ENV_RE = re.compile(
    r"\\begin\{(quote|quotation|displayquote)\}([\s\S]*?)\\end\{\1\}"
)
_LATEX_ENQUOTE_RE = re.compile(r"\\enquote\{([^{}]+)\}")
_DOUBLE_QUOTE_RE = re.compile(
    r'"([^"\n]{8,800})"|\u201c([^\u201d\n]{8,800})\u201d|\u300c([^\u300d\n]{8,800})\u300d'
)
_SENTENCE_BOUNDARY_RE = re.compile(r"[.!?](?:\s+|$)|\n[ \t]*\n")
_WORD_TOKEN_RE = re.compile(r"[A-Za-z0-9]+(?:['-][A-Za-z0-9]+)*")
_ELLIPSIS_SPLIT_RE = re.compile(r"\s*(?:\[\.{3}\]|\.{3}|\u2026)\s*")

_PURE_SIGNED_NUMBER_RE = re.compile(
    r"^[+-](?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$"
)
_DOI_PREFIX_RE = re.compile(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", re.IGNORECASE)
_DOI_VALID_RE = re.compile(r"^10\.\d{4,9}/\S+$")
_DOI_PLACEHOLDER_RE = re.compile(
    r"^10\.(?:0{4,}|1000/xyz|xxxx|1234/example|9999/test)", re.IGNORECASE
)
_PMID_PREFIX_RE = re.compile(r"^pmid\s*:?\s*", re.IGNORECASE)
_OPAQUE_KEY_TOKEN_RE = re.compile(r"\bpqac-[0-9a-f]{8}\b")


# ---------------------------------------------------------------------------
# Shared text & interval helpers
# ---------------------------------------------------------------------------
def fold_author_name(name: str) -> str:
    """Fold Unicode accents (NFD) to ASCII lowercase for robust author matching."""
    decomposed = unicodedata.normalize("NFD", name)
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", stripped).strip().lower()


def clean_doi(raw_doi: str) -> str:
    """Strip DOI URL prefix, trailing sentence punctuation, and unmatched closing brackets."""
    doi = _DOI_PREFIX_RE.sub("", raw_doi.strip())
    while doi and doi[-1] in ".,;:!?'\"":
        doi = doi[:-1]
    bracket_pairs = (("(", ")"), ("[", "]"), ("{", "}"))
    changed = True
    while changed and doi:
        changed = False
        for opener, closer in bracket_pairs:
            if doi.endswith(closer) and doi.count(closer) > doi.count(opener):
                doi = doi[:-1]
                changed = True
    return doi


def _overlaps_any(start: int, end: int, intervals: Sequence[Tuple[int, int]]) -> bool:
    for istart, iend in intervals:
        if start < iend and end > istart:
            return True
    return False


def _collect_code_ranges(text: str) -> List[Tuple[int, int]]:
    ranges: List[Tuple[int, int]] = []
    for pattern in (_FENCED_CODE_RE, _LATEX_VERBATIM_RE, _LATEX_VERB_RE, _INLINE_CODE_RE):
        for match in pattern.finditer(text):
            s_idx, e_idx = match.span()
            if not _overlaps_any(s_idx, e_idx, ranges):
                ranges.append((s_idx, e_idx))
    ranges.sort()
    return ranges


def _parse_references_section(text: str) -> Tuple[Dict[int, str], Optional[Tuple[int, int]]]:
    """Detect trailing References/Bibliography section and parse numbered entries."""
    matches = list(_REFERENCES_HEADING_RE.finditer(text))
    if not matches:
        return {}, None
    heading = matches[-1]
    body = text[heading.end():]
    refs: Dict[int, str] = {}
    for entry_match in _NUMBERED_REF_ENTRY_RE.finditer(body):
        num_str = entry_match.group(1) or entry_match.group(2)
        if not num_str:
            continue
        ref_num = int(num_str)
        entry_text = re.sub(r"\s+", " ", entry_match.group(3)).strip()
        refs[ref_num] = entry_text
    if not refs:
        return {}, None
    return refs, (heading.start(), len(text))


def _expand_numeric_spec(spec: str) -> List[int]:
    numbers: List[int] = []
    for token in spec.split(","):
        part = token.strip()
        if not part:
            continue
        range_parts = re.split(r"\s*[-–—]\s*", part)
        if len(range_parts) == 1 and range_parts[0].isdigit():
            numbers.append(int(range_parts[0]))
        elif len(range_parts) == 2 and range_parts[0].isdigit() and range_parts[1].isdigit():
            lo = int(range_parts[0])
            hi = int(range_parts[1])
            if lo <= hi and (hi - lo) <= MAX_NUMERIC_RANGE_SPAN:
                numbers.extend(range(lo, hi + 1))
    return numbers


def _extract_pandoc_bracket_pass(
    text: str, taken: List[Tuple[int, int]]
) -> List[Dict[str, Any]]:
    found: List[Dict[str, Any]] = []
    for match in _PANDOC_BRACKET_RE.finditer(text):
        start, end = match.span()
        if _overlaps_any(start, end, taken):
            continue
        inner = match.group(1)
        if inner.strip().startswith("^"):
            continue
        keys = [m.group(1) for m in _PANDOC_AT_KEY_RE.finditer(inner)]
        if not keys:
            continue
        taken.append((start, end))
        is_zotero = all(bool(_ZOTERO_KEY_RE.match(k)) for k in keys)
        loc_match = re.search(r",\s*((?:pp?\.|ch\.|sec\.)\s*[0-9A-Za-z–-]+)", inner)
        found.append(
            {
                "pass_level": PASS_LEVEL_PANDOC_BRACKET,
                "kind": "zotero_bracket" if is_zotero else "pandoc_bracket",
                "raw": match.group(0),
                "keys": keys,
                "authors": [],
                "year": None,
                "locator": loc_match.group(1).strip() if loc_match else None,
                "span": [start, end],
                "quotes": [],
            }
        )
    return found


def _extract_latex_cite_pass(
    text: str, taken: List[Tuple[int, int]]
) -> List[Dict[str, Any]]:
    found: List[Dict[str, Any]] = []
    for match in _LATEX_CITE_RE.finditer(text):
        start, end = match.span()
        if _overlaps_any(start, end, taken):
            continue
        cmd = match.group(1)
        if cmd.lower() == "nocite":
            taken.append((start, end))
            continue
        opt_one = match.group(2)
        opt_two = match.group(3)
        keys = [k.strip() for k in match.group(4).split(",") if k.strip()]
        if not keys:
            continue
        locator = opt_two.strip() if opt_two is not None else (opt_one.strip() if opt_one else None)
        taken.append((start, end))
        found.append(
            {
                "pass_level": PASS_LEVEL_LATEX_CITE,
                "kind": "latex_cite",
                "command": cmd,
                "raw": match.group(0),
                "keys": keys,
                "authors": [],
                "year": None,
                "locator": locator if locator else None,
                "span": [start, end],
                "quotes": [],
            }
        )
    return found


def _extract_bare_at_pass(
    text: str, taken: List[Tuple[int, int]]
) -> List[Dict[str, Any]]:
    found: List[Dict[str, Any]] = []
    for match in _BARE_AT_RE.finditer(text):
        start, end = match.span()
        if _overlaps_any(start, end, taken):
            continue
        key = match.group(1)
        if "." in key and re.search(r"\.[a-z]{2,}$", key):
            continue
        taken.append((start, end))
        found.append(
            {
                "pass_level": PASS_LEVEL_BARE_AT,
                "kind": "bare_at_key",
                "raw": match.group(0),
                "keys": [key],
                "authors": [],
                "year": None,
                "locator": None,
                "span": [start, end],
                "quotes": [],
            }
        )
    return found


def _extract_numeric_pass(
    text: str, taken: List[Tuple[int, int]], references: Mapping[int, str]
) -> List[Dict[str, Any]]:
    found: List[Dict[str, Any]] = []
    for match in _NUMERIC_BRACKET_RE.finditer(text):
        start, end = match.span()
        if _overlaps_any(start, end, taken):
            continue
        nums = _expand_numeric_spec(match.group(1))
        if not nums:
            continue
        taken.append((start, end))
        resolved = {str(n): references[n] for n in nums if n in references}
        found.append(
            {
                "pass_level": PASS_LEVEL_NUMERIC,
                "kind": "numeric_bracket",
                "raw": match.group(0),
                "keys": [str(n) for n in nums],
                "numbers": nums,
                "resolved_references": resolved,
                "authors": [],
                "year": None,
                "locator": None,
                "span": [start, end],
                "quotes": [],
            }
        )
    return found


def _extract_bare_doi_pass(
    text: str, taken: List[Tuple[int, int]]
) -> List[Dict[str, Any]]:
    found: List[Dict[str, Any]] = []
    for match in _BARE_DOI_RE.finditer(text):
        start, end = match.span()
        if _overlaps_any(start, end, taken):
            continue
        cleaned = clean_doi(match.group(1))
        if not _DOI_VALID_RE.match(cleaned):
            continue
        taken.append((start, end))
        found.append(
            {
                "pass_level": PASS_LEVEL_BARE_DOI,
                "kind": "bare_doi",
                "raw": match.group(0),
                "keys": [cleaned],
                "doi": cleaned,
                "authors": [],
                "year": None,
                "locator": None,
                "span": [start, end],
                "quotes": [],
            }
        )
    return found


def _extract_narrative_ay_pass(
    text: str, taken: List[Tuple[int, int]]
) -> List[Dict[str, Any]]:
    found: List[Dict[str, Any]] = []
    for match in _NARRATIVE_AY_RE.finditer(text):
        start, end = match.span()
        if _overlaps_any(start, end, taken):
            continue
        author_raw = match.group(1).strip()
        year_and_loc = match.group(2).strip()
        parts = [p.strip() for p in year_and_loc.split(",", 1)]
        year_str = parts[0]
        locator = parts[1] if len(parts) > 1 else None
        taken.append((start, end))
        found.append(
            {
                "pass_level": PASS_LEVEL_NARRATIVE_AY,
                "kind": "narrative_author_year",
                "raw": match.group(0),
                "keys": [f"{fold_author_name(author_raw)}:{year_str}"],
                "authors": [author_raw],
                "year": year_str,
                "locator": locator,
                "span": [start, end],
                "quotes": [],
            }
        )
    return found


def _extract_parenthetical_ay_pass(
    text: str, taken: List[Tuple[int, int]]
) -> List[Dict[str, Any]]:
    found: List[Dict[str, Any]] = []
    for match in _PAREN_GROUP_RE.finditer(text):
        start, end = match.span()
        if _overlaps_any(start, end, taken):
            continue
        inner = match.group(1).strip()
        segments = [seg.strip() for seg in inner.split(";") if seg.strip()]
        if not segments:
            continue
        parsed_items: List[Tuple[str, str, Optional[str]]] = []
        for seg in segments:
            item_match = _PAREN_ITEM_RE.match(seg)
            if not item_match:
                parsed_items = []
                break
            author_raw = item_match.group(1).strip()
            year_str = item_match.group(2).strip()
            loc_raw = item_match.group(3).lstrip(", ").strip() if item_match.group(3) else None
            parsed_items.append((author_raw, year_str, loc_raw or None))
        if not parsed_items:
            continue
        taken.append((start, end))
        keys = [f"{fold_author_name(a)}:{y}" for a, y, _ in parsed_items]
        authors = [a for a, _, _ in parsed_items]
        years = [y for _, y, _ in parsed_items]
        locators = [loc for _, _, loc in parsed_items if loc]
        found.append(
            {
                "pass_level": PASS_LEVEL_PARENTHETICAL_AY,
                "kind": "parenthetical_author_year",
                "raw": match.group(0),
                "keys": keys,
                "authors": authors,
                "year": years[0] if len(years) == 1 else years,
                "locator": locators[0] if len(locators) == 1 else (locators if locators else None),
                "span": [start, end],
                "quotes": [],
            }
        )
    return found


def _find_direct_quotes(
    text: str, code_ranges: Sequence[Tuple[int, int]], ref_span: Optional[Tuple[int, int]]
) -> List[Dict[str, Any]]:
    """Extract >=4-word Markdown blockquotes, LaTeX quote blocks, and inline double quotes."""
    quotes: List[Dict[str, Any]] = []
    claimed: List[Tuple[int, int]] = list(code_ranges)
    if ref_span is not None:
        claimed.append(ref_span)

    def _add_quote(q_text: str, start: int, end: int, style: str) -> None:
        cleaned = re.sub(r"\s+", " ", q_text).strip()
        if len(_WORD_TOKEN_RE.findall(cleaned)) < MIN_QUOTE_WORDS:
            return
        if _overlaps_any(start, end, claimed):
            return
        claimed.append((start, end))
        quotes.append(
            {
                "text": cleaned,
                "style": style,
                "span": [start, end],
                "bound_citation_index": None,
            }
        )

    for match in _BLOCKQUOTE_RE.finditer(text):
        stripped_lines = [
            re.sub(r"^[ \t]*>[ \t]?", "", line)
            for line in match.group(0).splitlines()
        ]
        _add_quote(" ".join(stripped_lines), match.start(), match.end(), "blockquote")

    for match in _LATEX_QUOTE_ENV_RE.finditer(text):
        _add_quote(match.group(2), match.start(), match.end(), "latex_quote_env")

    for match in _LATEX_ENQUOTE_RE.finditer(text):
        _add_quote(match.group(1), match.start(), match.end(), "latex_enquote")

    for match in _DOUBLE_QUOTE_RE.finditer(text):
        body = match.group(1) or match.group(2) or match.group(3) or ""
        _add_quote(body, match.start(), match.end(), "inline_double_quote")

    quotes.sort(key=lambda item: item["span"][0])
    return quotes


def _has_sentence_break(gap_text: str) -> bool:
    """Return True if text between quote and citation crosses a sentence or paragraph boundary."""
    trimmed = gap_text.lstrip()
    if trimmed.startswith((".", ",", ";", ":")):
        trimmed = trimmed[1:]
    return bool(_SENTENCE_BOUNDARY_RE.search(trimmed))


def _attach_quotes_to_citations(
    text: str, citations: List[Dict[str, Any]], quotes: List[Dict[str, Any]]
) -> None:
    """Bind each direct quote to the nearest same-sentence citation."""
    for quote in quotes:
        q_start, q_end = quote["span"]
        is_block = quote["style"] in {"blockquote", "latex_quote_env"}
        best_idx: Optional[int] = None
        best_dist: Optional[int] = None

        for idx, cit in enumerate(citations):
            c_start, c_end = cit["span"]
            if is_block and q_start <= c_start and c_end <= q_end:
                best_idx = idx
                best_dist = 0
                break
            if c_start >= q_end:
                gap = c_start - q_end
                max_gap = BLOCKQUOTE_MAX_GAP if is_block else QUOTE_POST_MAX_GAP
                if is_block:
                    line_gap = text[q_end:c_start].count("\n")
                    if line_gap <= max_gap and (best_dist is None or gap < best_dist):
                        best_idx = idx
                        best_dist = gap
                elif gap <= max_gap and not _has_sentence_break(text[q_end:c_start]):
                    if best_dist is None or gap < best_dist:
                        best_idx = idx
                        best_dist = gap
            elif q_start >= c_end:
                gap = q_start - c_end
                max_gap = BLOCKQUOTE_MAX_GAP if is_block else QUOTE_PRE_MAX_GAP
                if is_block:
                    line_gap = text[c_end:q_start].count("\n")
                    if line_gap <= max_gap and (best_dist is None or gap < best_dist):
                        best_idx = idx
                        best_dist = gap
                elif gap <= max_gap and not _has_sentence_break(text[c_end:q_start]):
                    if best_dist is None or gap < best_dist:
                        best_idx = idx
                        best_dist = gap

        if best_idx is not None:
            quote["bound_citation_index"] = best_idx
            citations[best_idx]["quotes"].append(quote["text"])


def parse_citations_7pass(draft_text: str) -> Dict[str, Any]:
    """Parse citations in 7 exclusive-span passes after masking code blocks and bind quotes."""
    code_ranges = _collect_code_ranges(draft_text)
    references, ref_span = _parse_references_section(draft_text)
    taken: List[Tuple[int, int]] = list(code_ranges)
    if ref_span is not None:
        taken.append(ref_span)

    citations: List[Dict[str, Any]] = []
    citations.extend(_extract_pandoc_bracket_pass(draft_text, taken))
    citations.extend(_extract_latex_cite_pass(draft_text, taken))
    citations.extend(_extract_bare_at_pass(draft_text, taken))
    citations.extend(_extract_numeric_pass(draft_text, taken, references))
    citations.extend(_extract_bare_doi_pass(draft_text, taken))
    citations.extend(_extract_narrative_ay_pass(draft_text, taken))
    citations.extend(_extract_parenthetical_ay_pass(draft_text, taken))

    citations.sort(key=lambda item: item["span"][0])
    quotes = _find_direct_quotes(draft_text, code_ranges, ref_span)
    _attach_quotes_to_citations(draft_text, citations, quotes)

    pass_counts: Counter[str] = Counter()
    for cit in citations:
        pass_counts[cit["kind"]] += 1

    return {
        "citations": citations,
        "quotes": quotes,
        "references": {str(k): v for k, v in references.items()},
        "masked_code_spans": [[s, e] for s, e in code_ranges],
        "pass_counts": dict(pass_counts),
    }


# ---------------------------------------------------------------------------
# 2. Secondary citation stripper & opaque context-key defense
# ---------------------------------------------------------------------------
def strip_secondary_citations(excerpt_text: str) -> Dict[str, Any]:
    """Remove inline secondary citations from a paper excerpt to prevent telephone-game cites."""
    parsed = parse_citations_7pass(excerpt_text)
    citations = parsed["citations"]
    if not citations:
        return {
            "cleaned_text": excerpt_text,
            "removed_count": 0,
            "removed_citations": [],
        }

    pieces: List[str] = []
    removed: List[str] = []
    cursor = 0
    for cit in citations:
        start, end = cit["span"]
        if start < cursor:
            continue
        pieces.append(excerpt_text[cursor:start])
        removed.append(cit["raw"])
        cursor = end
    pieces.append(excerpt_text[cursor:])

    cleaned = "".join(pieces)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"[ \t]+([.,;:!?])", r"\1", cleaned)
    cleaned = re.sub(r"\(\s*[;,]?\s*\)", "", cleaned)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"[ \t]+\n", "\n", cleaned)
    cleaned = re.sub(r"\n[ \t]+", "\n", cleaned).strip()

    return {
        "cleaned_text": cleaned,
        "removed_count": len(removed),
        "removed_citations": removed,
    }


def generate_opaque_citation_key(source_identifier: str) -> str:
    """Create a deterministic PaperQA-style opaque key (`pqac-<8-hex>`) from a source ID."""
    digest = hashlib.sha256(source_identifier.encode("utf-8")).hexdigest()
    return f"{OPAQUE_KEY_PREFIX}{digest[:OPAQUE_KEY_HEX_LEN]}"


def filter_hallucinated_opaque_keys(
    answer_text: str, valid_keys: Sequence[str]
) -> Dict[str, Any]:
    """Keep only valid `pqac-*` keys in an LLM answer and strip any hallucinated opaque keys."""
    valid_set = set(valid_keys)
    found_keys: List[str] = []
    hallucinated_keys: List[str] = []

    def _replace(match: re.Match[str]) -> str:
        token = match.group(0)
        found_keys.append(token)
        if token in valid_set:
            return token
        hallucinated_keys.append(token)
        return ""

    sanitized = _OPAQUE_KEY_TOKEN_RE.sub(_replace, answer_text)
    sanitized = re.sub(r"\(\s*(?:[,;]\s*)*\)", "", sanitized)
    sanitized = re.sub(r"\(\s*[,;]\s*", "(", sanitized)
    sanitized = re.sub(r"\s*[,;]\s*\)", ")", sanitized)
    sanitized = re.sub(r"[ \t]{2,}", " ", sanitized)
    sanitized = re.sub(r"[ \t]+([.,;:!?])", r"\1", sanitized).strip()

    return {
        "sanitized_text": sanitized,
        "valid_keys_used": sorted(set(found_keys) & valid_set),
        "hallucinated_keys_removed": sorted(set(hallucinated_keys)),
    }


# ---------------------------------------------------------------------------
# 3. PDF extraction & quote verifier (NFKC + hyphen repair + Hough + Levenshtein)
# ---------------------------------------------------------------------------
def extract_pdf_pages(pdf_path: Union[str, Path]) -> List[str]:
    """Extract per-page plain text from a local PDF file using optional PyMuPDF (`fitz`)."""
    path = Path(pdf_path)
    if not path.is_file():
        raise FileNotFoundError(f"PDF file not found: {path}")
    try:
        fitz_mod = importlib.import_module("fitz")
    except ImportError as exc:
        raise RuntimeError(
            "PyMuPDF (fitz) is required for PDF extraction; install `pymupdf` or pass --pages-json."
        ) from exc
    pages: List[str] = []
    with fitz_mod.open(str(path)) as doc:
        for page in doc:
            pages.append(page.get_text("text"))
    return pages


def _canonicalize_char(ch: str) -> str:
    if ch in SINGLE_QUOTE_CHARS:
        return "'"
    if ch in DOUBLE_QUOTE_CHARS:
        return '"'
    if ch in DASH_CHARS:
        return "-"
    return ch.lower()


def _is_crossline_hyphen(text: str, idx: int) -> Optional[int]:
    """If `text[idx]` is a cross-line word-break hyphen, return index of next word char."""
    if text[idx] not in HYPHEN_LINEBREAK_CHARS:
        return None
    if idx == 0 or not text[idx - 1].isalpha():
        return None
    pos = idx + 1
    length = len(text)
    saw_newline = False
    while pos < length and text[pos] in " \t\r\n":
        if text[pos] == "\n":
            saw_newline = True
        pos += 1
    if not saw_newline or pos >= length:
        return None
    if text[pos].islower():
        return pos
    return None


def _normalize_for_match(text: str) -> Tuple[str, List[int]]:
    """Normalize text for PDF quote matching and map each normalized char to raw index."""
    norm_chars: List[str] = []
    index_map: List[int] = []
    idx = 0
    length = len(text)
    pending_space = False
    pending_space_raw = 0

    while idx < length:
        ch = text[idx]
        if ch == "\u00ad":
            next_after = _is_crossline_hyphen(text, idx)
            idx = next_after if next_after is not None else idx + 1
            continue
        next_word_idx = _is_crossline_hyphen(text, idx)
        if next_word_idx is not None:
            idx = next_word_idx
            continue
        if ch.isspace():
            if norm_chars and not pending_space:
                pending_space = True
                pending_space_raw = idx
            idx += 1
            continue

        unfolded = unicodedata.normalize("NFKC", ch)
        for sub_ch in unfolded:
            if sub_ch == "\u00ad":
                continue
            if sub_ch.isspace():
                if norm_chars and not pending_space:
                    pending_space = True
                    pending_space_raw = idx
                continue
            if pending_space:
                norm_chars.append(" ")
                index_map.append(pending_space_raw)
                pending_space = False
            norm_chars.append(_canonicalize_char(sub_ch))
            index_map.append(idx)
        idx += 1

    return "".join(norm_chars), index_map


def _levenshtein_distance(src: str, dst: str) -> int:
    """Compute exact Levenshtein edit distance using two-row dynamic programming."""
    if src == dst:
        return 0
    if not src:
        return len(dst)
    if not dst:
        return len(src)
    if len(src) < len(dst):
        src, dst = dst, src

    prev_row = list(range(len(dst) + 1))
    for i, ch_s in enumerate(src, start=1):
        curr_row = [i]
        for j, ch_d in enumerate(dst, start=1):
            sub_cost = 0 if ch_s == ch_d else 1
            curr_row.append(
                min(
                    prev_row[j] + 1,
                    curr_row[j - 1] + 1,
                    prev_row[j - 1] + sub_cost,
                )
            )
        prev_row = curr_row
    return prev_row[-1]


def _normalized_similarity(left: str, right: str) -> float:
    denom = max(len(left), len(right))
    if denom == 0:
        return ZERO_SIMILARITY
    dist = _levenshtein_distance(left, right)
    return max(ZERO_SIMILARITY, EXACT_MATCH_SIMILARITY - (dist / float(denom)))


def _page_at_offset(raw_offset: int, page_starts: Sequence[int]) -> int:
    return max(1, bisect_right(page_starts, raw_offset))


def _find_exact_span(norm_doc: str, norm_quote: str) -> Optional[Tuple[int, int]]:
    segments = [seg.strip() for seg in _ELLIPSIS_SPLIT_RE.split(norm_quote) if seg.strip()]
    if not segments:
        return None
    if len(segments) == 1:
        pos = norm_doc.find(segments[0])
        if pos < 0:
            return None
        return pos, pos + len(segments[0])

    first = segments[0]
    search_from = 0
    while True:
        start_pos = norm_doc.find(first, search_from)
        if start_pos < 0:
            return None
        cursor = start_pos + len(first)
        matched_all = True
        for seg in segments[1:]:
            next_pos = norm_doc.find(seg, cursor)
            if next_pos < 0 or (next_pos - cursor) > ELLIPSIS_MAX_BRIDGE_CHARS:
                matched_all = False
                break
            cursor = next_pos + len(seg)
        if matched_all:
            return start_pos, cursor
        search_from = start_pos + 1


def _find_squashed_span(norm_doc: str, norm_quote: str) -> Optional[Tuple[int, int]]:
    """Fallback space-insensitive exact lookup for PDFs with dropped/inserted spaces."""
    sq_quote = norm_quote.replace(" ", "")
    if not sq_quote:
        return None
    sq_chars: List[str] = []
    sq_map: List[int] = []
    for idx, ch in enumerate(norm_doc):
        if ch != " ":
            sq_chars.append(ch)
            sq_map.append(idx)
    sq_doc = "".join(sq_chars)
    pos = sq_doc.find(sq_quote)
    if pos < 0:
        return None
    norm_start = sq_map[pos]
    norm_end = sq_map[pos + len(sq_quote) - 1] + 1
    return norm_start, norm_end


def _hough_best_window(
    norm_doc: str, norm_quote: str
) -> Tuple[float, Optional[int], Optional[int]]:
    """Use word-offset Hough voting (`s = p - qi`) and top-K window Levenshtein scoring."""
    q_words = [m.group(0) for m in _WORD_TOKEN_RE.finditer(norm_quote)]
    doc_word_matches = list(_WORD_TOKEN_RE.finditer(norm_doc))
    if not q_words or not doc_word_matches:
        return ZERO_SIMILARITY, None, None

    q_vocab: Set[str] = set(q_words)
    positions_by_word: Dict[str, List[int]] = {w: [] for w in q_vocab}
    for word_idx, match in enumerate(doc_word_matches):
        token = match.group(0)
        if token in positions_by_word:
            positions_by_word[token].append(word_idx)

    votes: Counter[int] = Counter()
    for qi, q_word in enumerate(q_words):
        for doc_pos in positions_by_word[q_word]:
            votes[doc_pos - qi] += 1

    if not votes:
        return ZERO_SIMILARITY, None, None

    vote_floor = min(
        len(q_words),
        max(HOUGH_MIN_VOTE_FLOOR, int(math.floor(HOUGH_VOTE_FRACTION * len(q_words)))),
    )
    qualified = [(cnt, start_s) for start_s, cnt in votes.items() if cnt >= vote_floor]
    if not qualified:
        qualified = [(cnt, start_s) for start_s, cnt in votes.items()]
    qualified.sort(key=lambda pair: (-pair[0], pair[1]))
    top_starts = [start_s for _, start_s in qualified[:HOUGH_TOP_K_CANDIDATES]]

    best_sim = ZERO_SIMILARITY
    best_span: Optional[Tuple[int, int]] = None
    doc_word_count = len(doc_word_matches)
    q_word_count = len(q_words)

    for raw_start in top_starts:
        start_w = max(0, raw_start)
        if start_w >= doc_word_count:
            continue
        for delta in WINDOW_WORD_DELTAS:
            win_len = max(1, q_word_count + delta)
            end_w = min(doc_word_count, start_w + win_len)
            if end_w <= start_w:
                continue
            char_start = doc_word_matches[start_w].start()
            char_end = doc_word_matches[end_w - 1].end()
            candidate_str = norm_doc[char_start:char_end]
            sim = _normalized_similarity(norm_quote, candidate_str)
            if sim > best_sim:
                best_sim = sim
                best_span = (char_start, char_end)

    if best_span is None:
        return ZERO_SIMILARITY, None, None
    return best_sim, best_span[0], best_span[1]


def verify_quote_in_pages(
    quote: str,
    pages_text: Sequence[str],
    fuzzy_threshold: float = DEFAULT_FUZZY_THRESHOLD,
) -> Dict[str, Any]:
    """Verify a direct quote against multi-page PDF text and return exact 1-based page."""
    norm_quote, _ = _normalize_for_match(quote)
    if not norm_quote or not pages_text:
        return {
            "match_type": "missing",
            "page": None,
            "end_page": None,
            "similarity": ZERO_SIMILARITY,
            "matched_excerpt": "",
            "normalized_quote": norm_quote,
        }

    page_starts: List[int] = []
    combined_parts: List[str] = []
    offset = 0
    for idx, page_body in enumerate(pages_text):
        if idx > 0:
            combined_parts.append("\n")
            offset += 1
        page_starts.append(offset)
        combined_parts.append(page_body)
        offset += len(page_body)
    combined_raw = "".join(combined_parts)

    norm_doc, index_map = _normalize_for_match(combined_raw)
    if not norm_doc:
        return {
            "match_type": "missing",
            "page": None,
            "end_page": None,
            "similarity": ZERO_SIMILARITY,
            "matched_excerpt": "",
            "normalized_quote": norm_quote,
        }

    def _slice_raw(norm_start: int, norm_end: int) -> Tuple[int, int, str]:
        raw_start = index_map[norm_start]
        raw_end = index_map[min(norm_end - 1, len(index_map) - 1)] + 1
        start_pg = _page_at_offset(raw_start, page_starts)
        end_pg = _page_at_offset(max(raw_start, raw_end - 1), page_starts)
        excerpt = re.sub(r"\s+", " ", combined_raw[raw_start:raw_end]).strip()
        return start_pg, end_pg, excerpt

    exact_span = _find_exact_span(norm_doc, norm_quote)
    if exact_span is not None:
        start_pg, end_pg, excerpt = _slice_raw(exact_span[0], exact_span[1])
        return {
            "match_type": "exact",
            "page": start_pg,
            "end_page": end_pg,
            "similarity": EXACT_MATCH_SIMILARITY,
            "matched_excerpt": excerpt,
            "normalized_quote": norm_quote,
        }

    sq_span = _find_squashed_span(norm_doc, norm_quote)
    if sq_span is not None:
        sq_slice = norm_doc[sq_span[0]:sq_span[1]]
        sq_sim = _normalized_similarity(norm_quote, sq_slice)
        start_pg, end_pg, excerpt = _slice_raw(sq_span[0], sq_span[1])
        if sq_sim >= fuzzy_threshold:
            return {
                "match_type": "close_match",
                "page": start_pg,
                "end_page": end_pg,
                "similarity": round(sq_sim, SIMILARITY_ROUND_DIGITS),
                "matched_excerpt": excerpt,
                "normalized_quote": norm_quote,
            }

    best_sim, best_start, best_end = _hough_best_window(norm_doc, norm_quote)
    if best_start is not None and best_end is not None and best_sim >= fuzzy_threshold:
        start_pg, end_pg, excerpt = _slice_raw(best_start, best_end)
        return {
            "match_type": "close_match",
            "page": start_pg,
            "end_page": end_pg,
            "similarity": round(best_sim, SIMILARITY_ROUND_DIGITS),
            "matched_excerpt": excerpt,
            "normalized_quote": norm_quote,
        }

    best_excerpt = ""
    if best_start is not None and best_end is not None:
        _, _, best_excerpt = _slice_raw(best_start, best_end)
    return {
        "match_type": "missing",
        "page": None,
        "end_page": None,
        "similarity": round(best_sim, SIMILARITY_ROUND_DIGITS),
        "matched_excerpt": best_excerpt,
        "normalized_quote": norm_quote,
    }


# ---------------------------------------------------------------------------
# 4. Evidence table honesty linter & CSV formula injection guard
# ---------------------------------------------------------------------------
def _cell_str(row: Mapping[str, Any], key: str) -> str:
    if key not in row or row[key] is None:
        return ""
    return str(row[key]).strip()


def needs_formula_guard(value: Any) -> bool:
    """Return True if a cell could trigger spreadsheet formula injection (exempts signed numbers)."""
    if value is None:
        return False
    text = str(value)
    if not text:
        return False
    if text[0] not in FORMULA_TRIGGER_CHARS:
        return False
    if _PURE_SIGNED_NUMBER_RE.match(text.strip()):
        return False
    return True


def lint_evidence_table(rows: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    """Deterministically audit evidence-table rows for honesty contradictions and formula risks."""
    errors: List[Dict[str, Any]] = []
    warnings: List[Dict[str, Any]] = []
    coverage_counts: Counter[str] = Counter()
    support_counts: Counter[str] = Counter()

    for idx, row in enumerate(rows, start=1):
        coverage = _cell_str(row, "coverage").lower()
        support = _cell_str(row, "support").lower()
        quotation = _cell_str(row, "quotation")
        page = _cell_str(row, "page")

        coverage_counts[coverage or "<empty>"] += 1
        support_counts[support or "<empty>"] += 1

        if coverage not in VALID_COVERAGE_VALUES:
            errors.append(
                {
                    "row_index": idx,
                    "code": "INVALID_COVERAGE",
                    "field": "coverage",
                    "message": f"Unsupported coverage value `{coverage}`.",
                }
            )
        if support not in VALID_SUPPORT_VALUES:
            errors.append(
                {
                    "row_index": idx,
                    "code": "INVALID_SUPPORT",
                    "field": "support",
                    "message": f"Unsupported support value `{support}`.",
                }
            )

        if coverage != "passage" and support != "unverified":
            errors.append(
                {
                    "row_index": idx,
                    "code": "HONESTY_CONTRADICTION_NON_PASSAGE_SUPPORT",
                    "field": "support",
                    "message": (
                        f"Row {idx} has coverage=`{coverage}` but support=`{support}`; "
                        "non-passage coverage MUST have support=`unverified`."
                    ),
                }
            )
        if page and not quotation:
            errors.append(
                {
                    "row_index": idx,
                    "code": "PAGE_WITHOUT_QUOTATION",
                    "field": "page",
                    "message": f"Row {idx} specifies page=`{page}` without a direct quotation.",
                }
            )
        if coverage == "passage" and not quotation:
            errors.append(
                {
                    "row_index": idx,
                    "code": "PASSAGE_WITHOUT_QUOTATION",
                    "field": "quotation",
                    "message": f"Row {idx} claims coverage=`passage` without a direct quotation.",
                }
            )
        if coverage == "unavailable" and quotation:
            errors.append(
                {
                    "row_index": idx,
                    "code": "UNAVAILABLE_WITH_QUOTATION",
                    "field": "quotation",
                    "message": f"Row {idx} claims coverage=`unavailable` yet supplies a quotation.",
                }
            )

        for col, raw_val in row.items():
            if needs_formula_guard(raw_val):
                warnings.append(
                    {
                        "row_index": idx,
                        "code": "CSV_FORMULA_INJECTION_RISK",
                        "field": str(col),
                        "message": f"Row {idx} column `{col}` starts with spreadsheet formula trigger.",
                    }
                )

    return {
        "passed": len(errors) == 0,
        "row_count": len(rows),
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "coverage_counts": dict(coverage_counts),
        "support_counts": dict(support_counts),
    }


def format_safe_csv(
    rows: Sequence[Mapping[str, Any]],
    fieldnames: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Serialize rows to RFC 4180 CSV while neutralizing spreadsheet formula injection."""
    if fieldnames is not None:
        cols = list(fieldnames)
    else:
        cols = []
        seen_cols: Set[str] = set()
        for row in rows:
            for key in row:
                key_str = str(key)
                if key_str not in seen_cols:
                    seen_cols.add(key_str)
                    cols.append(key_str)

    guarded_cells: List[Dict[str, Any]] = []
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(cols)

    for row_idx, row in enumerate(rows, start=1):
        out_row: List[str] = []
        for col in cols:
            raw_val = row[col] if col in row and row[col] is not None else ""
            cell_text = str(raw_val)
            if needs_formula_guard(cell_text):
                guarded_cells.append(
                    {
                        "row_index": row_idx,
                        "column": col,
                        "trigger_char": cell_text[0],
                    }
                )
                cell_text = f"'{cell_text}"
            out_row.append(cell_text)
        writer.writerow(out_row)

    return {
        "csv_text": buffer.getvalue(),
        "fieldnames": cols,
        "row_count": len(rows),
        "guarded_count": len(guarded_cells),
        "guarded_cells": guarded_cells,
    }


# ---------------------------------------------------------------------------
# 5. Brace-depth-aware BibTeX parser, offline ID validators, tortured phrases
# ---------------------------------------------------------------------------
def _skip_ws_and_comments(text: str, pos: int) -> int:
    length = len(text)
    while pos < length:
        if text[pos].isspace():
            pos += 1
        elif text[pos] == "%":
            newline_pos = text.find("\n", pos)
            pos = length if newline_pos < 0 else newline_pos + 1
        else:
            break
    return pos


def _read_braced_value(text: str, pos: int) -> Tuple[str, int, bool]:
    """Read `{...}` starting at `pos` respecting nested braces and backslash escapes."""
    depth = 0
    start = pos + 1
    idx = pos
    length = len(text)
    while idx < length:
        ch = text[idx]
        if ch == "\\" and idx + 1 < length:
            idx += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start:idx], idx + 1, True
        idx += 1
    return text[start:], length, False


def _read_quoted_value(text: str, pos: int) -> Tuple[str, int, bool]:
    """Read `"..."` starting at `pos` while allowing nested `{...}` containing quotes."""
    depth = 0
    start = pos + 1
    idx = pos + 1
    length = len(text)
    while idx < length:
        ch = text[idx]
        if ch == "\\" and idx + 1 < length:
            idx += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth = max(0, depth - 1)
        elif ch == '"' and depth == 0:
            return text[start:idx], idx + 1, True
        idx += 1
    return text[start:], length, False


def _parse_bibtex_fields(
    body: str, citekey: str
) -> Tuple[Dict[str, str], List[Dict[str, Any]]]:
    fields: Dict[str, str] = {}
    errors: List[Dict[str, Any]] = []
    pos = 0
    length = len(body)

    while pos < length:
        pos = _skip_ws_and_comments(body, pos)
        if pos >= length:
            break
        if body[pos] == ",":
            pos += 1
            continue
        name_match = re.match(r"([A-Za-z_][A-Za-z0-9_-]*)", body[pos:])
        if not name_match:
            pos += 1
            continue
        field_name = name_match.group(1).lower()
        pos += len(field_name)
        pos = _skip_ws_and_comments(body, pos)
        if pos >= length or body[pos] != "=":
            errors.append(
                {
                    "citekey": citekey,
                    "code": "MALFORMED_FIELD_ASSIGNMENT",
                    "message": f"Expected `=` after field `{field_name}`.",
                }
            )
            break
        pos += 1

        value_parts: List[str] = []
        while pos < length:
            pos = _skip_ws_and_comments(body, pos)
            if pos >= length:
                break
            ch = body[pos]
            if ch == "{":
                chunk, pos, closed = _read_braced_value(body, pos)
                if not closed:
                    errors.append(
                        {
                            "citekey": citekey,
                            "code": "UNBALANCED_BRACES",
                            "message": f"Unclosed brace in field `{field_name}`.",
                        }
                    )
                value_parts.append(chunk)
            elif ch == '"':
                chunk, pos, closed = _read_quoted_value(body, pos)
                if not closed:
                    errors.append(
                        {
                            "citekey": citekey,
                            "code": "UNCLOSED_QUOTE",
                            "message": f"Unclosed quote in field `{field_name}`.",
                        }
                    )
                value_parts.append(chunk)
            else:
                bare_match = re.match(r"([^,#}\s]+)", body[pos:])
                if not bare_match:
                    break
                value_parts.append(bare_match.group(1))
                pos += len(bare_match.group(1))

            pos = _skip_ws_and_comments(body, pos)
            if pos < length and body[pos] == "#":
                pos += 1
                continue
            break

        fields[field_name] = "".join(value_parts).strip()
        pos = _skip_ws_and_comments(body, pos)
        if pos < length and body[pos] == ",":
            pos += 1

    return fields, errors


def parse_bibtex(bib_text: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Parse BibTeX entries with brace-depth tracking so `{AlphaFold}` is never truncated."""
    entries: List[Dict[str, Any]] = []
    parse_errors: List[Dict[str, Any]] = []
    pos = 0
    length = len(bib_text)

    while pos < length:
        at_idx = bib_text.find("@", pos)
        if at_idx < 0:
            break
        type_match = re.match(r"@([A-Za-z]+)\s*([{(])", bib_text[at_idx:])
        if not type_match:
            pos = at_idx + 1
            continue

        entry_type = type_match.group(1).lower()
        opener = type_match.group(2)
        closer = "}" if opener == "{" else ")"
        open_idx = at_idx + type_match.end() - 1

        depth = 0
        idx = open_idx
        closed = False
        while idx < length:
            ch = bib_text[idx]
            if ch == "\\" and idx + 1 < length:
                idx += 2
                continue
            if ch == opener:
                depth += 1
            elif ch == closer:
                depth -= 1
                if depth == 0:
                    closed = True
                    break
            idx += 1

        if not closed:
            parse_errors.append(
                {
                    "citekey": "<unknown>",
                    "code": "UNBALANCED_BRACES",
                    "message": f"Unclosed `@{entry_type}` entry starting at char {at_idx}.",
                }
            )
            break

        inner = bib_text[open_idx + 1 : idx]
        pos = idx + 1
        if entry_type in {"comment", "preamble", "string"}:
            continue

        comma_idx = inner.find(",")
        if comma_idx < 0:
            parse_errors.append(
                {
                    "citekey": inner.strip() or "<unknown>",
                    "code": "MISSING_CITEKEY_COMMA",
                    "message": f"Entry `@{entry_type}` missing comma after citekey.",
                }
            )
            continue

        citekey = inner[:comma_idx].strip()
        field_body = inner[comma_idx + 1 :]
        fields, field_errors = _parse_bibtex_fields(field_body, citekey)
        parse_errors.extend(field_errors)
        entries.append(
            {
                "entry_type": entry_type,
                "citekey": citekey,
                "fields": fields,
            }
        )

    return entries, parse_errors


def validate_doi_offline(raw_doi: str) -> Tuple[bool, Optional[str]]:
    """Offline structural and anti-placeholder validation for a DOI."""
    cleaned = _DOI_PREFIX_RE.sub("", raw_doi.strip())
    if not cleaned:
        return False, "Empty DOI value."
    if any(ch.isspace() for ch in cleaned):
        return False, "DOI contains internal whitespace."
    if not _DOI_VALID_RE.match(cleaned):
        return False, f"DOI `{cleaned}` fails `10.<4-9 digits>/<suffix>` syntax."
    if cleaned[-1] in ".,;:":
        return False, f"DOI `{cleaned}` has trailing punctuation."
    if _DOI_PLACEHOLDER_RE.match(cleaned):
        return False, f"DOI `{cleaned}` matches a placeholder/test pattern."
    prefix = cleaned.split("/", 1)[0]
    registrant = prefix.split(".", 1)[1]
    if len(registrant) < DOI_MIN_REGISTRANT_DIGITS:
        return False, f"DOI registrant `{registrant}` is too short."
    return True, None


def validate_pmid_offline(raw_pmid: str) -> Tuple[bool, Optional[str]]:
    """Offline structural validation for a PubMed ID (PMID)."""
    cleaned = _PMID_PREFIX_RE.sub("", raw_pmid.strip())
    if not cleaned.isdigit():
        return False, f"PMID `{raw_pmid}` must contain digits only."
    if cleaned.startswith("0"):
        return False, f"PMID `{raw_pmid}` cannot start with zero."
    if not (PMID_MIN_DIGITS <= len(cleaned) <= PMID_MAX_DIGITS):
        return False, f"PMID `{raw_pmid}` digit count out of range."
    return True, None


def validate_isbn_offline(raw_isbn: str) -> Tuple[bool, Optional[str]]:
    """Offline checksum validation for ISBN-10 and ISBN-13."""
    compact = re.sub(r"[-\s]", "", raw_isbn.strip()).upper()
    if len(compact) == ISBN10_LENGTH:
        if not re.match(r"^\d{9}[\dX]$", compact):
            return False, f"ISBN-10 `{raw_isbn}` has invalid characters."
        total = 0
        for idx, ch in enumerate(compact):
            digit = ISBN10_X_VALUE if ch == "X" else int(ch)
            total += (ISBN10_LENGTH - idx) * digit
        if total % ISBN10_MODULUS != 0:
            return False, f"ISBN-10 `{raw_isbn}` failed mod-11 checksum."
        return True, None

    if len(compact) == ISBN13_LENGTH:
        if not compact.isdigit():
            return False, f"ISBN-13 `{raw_isbn}` must contain digits only."
        if not compact.startswith(ISBN13_VALID_PREFIXES):
            return False, f"ISBN-13 `{raw_isbn}` must start with 978 or 979."
        total = 0
        for idx, ch in enumerate(compact):
            weight = ISBN13_ODD_WEIGHT if (idx % 2 == 0) else ISBN13_EVEN_WEIGHT
            total += weight * int(ch)
        if total % ISBN13_MODULUS != 0:
            return False, f"ISBN-13 `{raw_isbn}` failed mod-10 checksum."
        return True, None

    return False, f"ISBN `{raw_isbn}` must have 10 or 13 characters (got {len(compact)})."


def _normalize_title_for_dedupe(raw_title: str) -> str:
    unbraced = raw_title.replace("{", "").replace("}", "")
    decomposed = unicodedata.normalize("NFKD", unbraced)
    ascii_only = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    alnum = re.sub(r"[^a-z0-9]+", " ", ascii_only.lower())
    return re.sub(r"\s+", " ", alnum).strip()


def scan_tortured_phrases(
    text: str,
    surface: str = "reference_entry",
    citekey: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Scan text for paper-mill tortured phrases with span deduplication and hashed signal IDs."""
    if not text:
        return []
    plain = re.sub(r"[{}]", "", text)
    raw_hits: List[Tuple[int, int, str, str, str]] = []
    for phrase, canonical in TORTURED_PHRASE_MAP.items():
        pattern = re.compile(rf"\b{re.escape(phrase)}\b", re.IGNORECASE)
        for match in pattern.finditer(plain):
            raw_hits.append((match.start(), match.end(), phrase, canonical, match.group(0)))

    raw_hits.sort(key=lambda item: (item[0], -(item[1] - item[0])))
    deduped: List[Dict[str, Any]] = []
    occupied: List[Tuple[int, int]] = []
    for start, end, phrase, canonical, matched_str in raw_hits:
        if _overlaps_any(start, end, occupied):
            continue
        occupied.append((start, end))
        sig_payload = f"{citekey or ''}|{surface}|{start}|{end}|{phrase}"
        signal_id = hashlib.sha256(sig_payload.encode("utf-8")).hexdigest()[:SIGNAL_ID_HEX_LEN]
        deduped.append(
            {
                "signal_id": f"tp-{signal_id}",
                "citekey": citekey,
                "surface": surface,
                "tortured_phrase": phrase,
                "matched_text": matched_str,
                "expected_canonical_term": canonical,
                "span": [start, end],
            }
        )
    return deduped


def audit_bibtex_and_integrity(bib_text: str) -> Dict[str, Any]:
    """Audit BibTeX syntax (brace-depth-aware), offline IDs, duplicates, and tortured phrases."""
    entries, parse_errors = parse_bibtex(bib_text)
    identifier_issues: List[Dict[str, Any]] = []
    tortured_signals: List[Dict[str, Any]] = []

    citekey_seen: Dict[str, List[int]] = {}
    doi_seen: Dict[str, List[str]] = {}
    title_seen: Dict[str, List[str]] = {}

    for idx, entry in enumerate(entries, start=1):
        citekey = entry["citekey"]
        fields = entry["fields"]
        citekey_seen.setdefault(citekey, []).append(idx)

        if "doi" in fields and fields["doi"]:
            ok, reason = validate_doi_offline(fields["doi"])
            if not ok:
                identifier_issues.append(
                    {
                        "citekey": citekey,
                        "code": "INVALID_DOI",
                        "field": "doi",
                        "value": fields["doi"],
                        "message": reason,
                    }
                )
            else:
                norm_doi = _DOI_PREFIX_RE.sub("", fields["doi"].strip()).lower()
                doi_seen.setdefault(norm_doi, []).append(citekey)

        if "pmid" in fields and fields["pmid"]:
            ok, reason = validate_pmid_offline(fields["pmid"])
            if not ok:
                identifier_issues.append(
                    {
                        "citekey": citekey,
                        "code": "INVALID_PMID",
                        "field": "pmid",
                        "value": fields["pmid"],
                        "message": reason,
                    }
                )

        if "isbn" in fields and fields["isbn"]:
            ok, reason = validate_isbn_offline(fields["isbn"])
            if not ok:
                identifier_issues.append(
                    {
                        "citekey": citekey,
                        "code": "INVALID_ISBN",
                        "field": "isbn",
                        "value": fields["isbn"],
                        "message": reason,
                    }
                )

        if "title" in fields and fields["title"]:
            norm_title = _normalize_title_for_dedupe(fields["title"])
            if norm_title:
                title_seen.setdefault(norm_title, []).append(citekey)
            tortured_signals.extend(
                scan_tortured_phrases(fields["title"], surface="cited_title", citekey=citekey)
            )

        for field_name, surface in (
            ("abstract", "cited_abstract"),
            ("booktitle", "reference_entry"),
            ("journal", "reference_entry"),
            ("note", "reference_entry"),
        ):
            if field_name in fields and fields[field_name]:
                tortured_signals.extend(
                    scan_tortured_phrases(fields[field_name], surface=surface, citekey=citekey)
                )

    dup_citekeys = [
        {"citekey": k, "occurrences": idxs}
        for k, idxs in citekey_seen.items()
        if len(idxs) > 1
    ]
    dup_dois = [
        {"doi": d, "citekeys": keys}
        for d, keys in doi_seen.items()
        if len(keys) > 1
    ]
    dup_titles = [
        {"normalized_title": t, "citekeys": keys}
        for t, keys in title_seen.items()
        if len(keys) > 1
    ]

    passed = (
        not parse_errors
        and not identifier_issues
        and not dup_citekeys
        and not dup_dois
        and not dup_titles
        and not tortured_signals
    )

    return {
        "passed": passed,
        "entry_count": len(entries),
        "entries": entries,
        "parse_errors": parse_errors,
        "identifier_issues": identifier_issues,
        "duplicates": {
            "citekeys": dup_citekeys,
            "dois": dup_dois,
            "titles": dup_titles,
        },
        "tortured_phrase_signals": tortured_signals,
    }


# ---------------------------------------------------------------------------
# CLI entrypoint
# ---------------------------------------------------------------------------
def _read_text_input(path_arg: str) -> str:
    if path_arg == "-":
        return sys.stdin.read()
    return Path(path_arg).read_text(encoding="utf-8")


def _load_evidence_rows(path_arg: str) -> List[Dict[str, Any]]:
    raw = _read_text_input(path_arg)
    if path_arg != "-" and path_arg.lower().endswith(".csv"):
        reader = csv.DictReader(io.StringIO(raw))
        return [dict(row) for row in reader]
    parsed = json.loads(raw)
    if isinstance(parsed, dict) and "rows" in parsed and isinstance(parsed["rows"], list):
        return list(parsed["rows"])
    if isinstance(parsed, list):
        return parsed
    raise ValueError("Evidence input must be a JSON array, {'rows': [...]}, or CSV file.")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="citeguard",
        description="Deterministic offline citation, quote, evidence-table, and BibTeX auditor.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_parse = sub.add_parser("parse", help="Run 7-pass citation parser and quote binder.")
    p_parse.add_argument("input", help="Draft file path or '-' for stdin.")

    p_verify = sub.add_parser("verify-quote", help="Verify a quote against PDF or page texts.")
    quote_src = p_verify.add_mutually_exclusive_group(required=True)
    quote_src.add_argument("--quote", help="Direct quote string to verify.")
    quote_src.add_argument("--quote-file", help="Path to UTF-8 text file containing the quote.")
    pages_src = p_verify.add_mutually_exclusive_group(required=True)
    pages_src.add_argument("--pdf", help="Local PDF path (uses PyMuPDF fitz).")
    pages_src.add_argument("--pages-json", help="JSON file containing a list of page strings.")
    pages_src.add_argument("--text-file", help="Text file with pages separated by form-feed.")
    p_verify.add_argument(
        "--threshold",
        type=float,
        default=DEFAULT_FUZZY_THRESHOLD,
        help="Minimum similarity threshold for close_match.",
    )
    p_verify.add_argument("--strict", action="store_true", help="Exit 1 if match_type is missing.")

    p_strip = sub.add_parser(
        "strip-secondary", help="Strip inline secondary citations from a paper excerpt."
    )
    p_strip.add_argument("input", help="Excerpt file path or '-' for stdin.")
    p_strip.add_argument("--raw", action="store_true", help="Print cleaned text instead of JSON.")

    p_lint = sub.add_parser(
        "lint-evidence", help="Audit an evidence table JSON/CSV and optionally write safe CSV."
    )
    p_lint.add_argument("input", help="Evidence JSON/CSV path or '-' for stdin.")
    p_lint.add_argument("--csv-out", help="Optional output path for formula-guarded CSV.")
    p_lint.add_argument("--strict", action="store_true", help="Exit 1 if any lint errors occur.")

    p_bib = sub.add_parser(
        "audit-bib", help="Audit a BibTeX file for brace balance, IDs, duplicates, tortured phrases."
    )
    p_bib.add_argument("input", help="BibTeX file path or '-' for stdin.")
    p_bib.add_argument("--strict", action="store_true", help="Exit 1 if any audit issues occur.")

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "parse":
        result = parse_citations_7pass(_read_text_input(args.input))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "verify-quote":
        quote_str = (
            args.quote
            if args.quote is not None
            else Path(args.quote_file).read_text(encoding="utf-8")
        )
        if args.pdf:
            pages = extract_pdf_pages(args.pdf)
        elif args.pages_json:
            pages = json.loads(Path(args.pages_json).read_text(encoding="utf-8"))
        else:
            pages = Path(args.text_file).read_text(encoding="utf-8").split("\f")
        result = verify_quote_in_pages(quote_str, pages, fuzzy_threshold=args.threshold)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if args.strict and result["match_type"] == "missing":
            return 1
        return 0

    if args.command == "strip-secondary":
        result = strip_secondary_citations(_read_text_input(args.input))
        if args.raw:
            print(result["cleaned_text"])
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "lint-evidence":
        rows = _load_evidence_rows(args.input)
        lint_result = lint_evidence_table(rows)
        if args.csv_out:
            safe_csv = format_safe_csv(rows)
            Path(args.csv_out).write_text(safe_csv["csv_text"], encoding="utf-8")
            lint_result["csv_out"] = args.csv_out
            lint_result["csv_guarded_count"] = safe_csv["guarded_count"]
        print(json.dumps(lint_result, ensure_ascii=False, indent=2))
        if args.strict and not lint_result["passed"]:
            return 1
        return 0

    if args.command == "audit-bib":
        result = audit_bibtex_and_integrity(_read_text_input(args.input))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if args.strict and not result["passed"]:
            return 1
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
