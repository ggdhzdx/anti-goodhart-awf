#!/usr/bin/env python3
"""Deterministic Prose Style, Numeric/Unit Drift, Blind Claim, and Rebuttal Guard.

Pure Python standard-library verifier for AWF SciWord (edit-scientific-article@1.0.0-rc.17):
  1. compute_prose_style_metrics: abbreviation-safe sentence cadence, short-sentence
     runs, discourse connector density, hedge/booster/self-praise counts, trailing
     participial clauses, and workflow-trace leaks.
  2. unsupported_numbers: source-vs-draft quantitative numeric audit stripping
     citations, years, structural refs, and alphanumeric chemical/model tokens.
  3. audit_decimal_and_unit_drift: Decimal precision drift (e.g., 0.5 vs 0.50) and
     case-sensitive unit notation/equivalence drift (um/μm, mm/cm without flagging mM).
  4. audit_panel_claims_blind: SHA-256 blinded zero-tool verification of verbatim
     reviewer quotes, section/figure/table references, and cited numbers.
  5. evaluate_rebuttal_tactics: flags empty future-tense promises, performative
     modesty without counter-evidence, and unaddressed sub-questions.
"""

from __future__ import annotations

import argparse
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import re
import sys
from typing import Any

ZERO = 0
ONE = 1
TWO = 2
SHORT_SENTENCE_MAX_WORDS = 15
SHORT_RUN_MIN_LEN = 2
SHORT_RUN_MAX_WARN = 3
PER_HUNDRED_SCALE = 100.0
TRAILING_PARTICIPLE_RATIO_WARN = 0.25
SMALL_INT_IGNORE_MAX = 10
QUOTE_MIN_CHARS = 8
SHA256_PREFIX_LEN = 12
MIN_CONTENT_WORD_LEN = 4
MIN_RESPONSE_WORDS = 5
SUBQUESTION_MIN_OVERLAP_RATIO = 0.25
ROUND_DECIMALS = 3
ZERO_FLOAT = 0.0
MIN_MULTI_VARIANT_COUNT = 2
MIN_AUTO_SUBQUESTIONS = 2
MIN_DRIFT_DECIMAL_PRECISION_SPREAD = 2
SENTENCE_MIN_WORDS = 1
BLANK_LINE_SPLIT_RE = re.compile(r"\n\s*\n+")
HEADING_OR_LIST_RE = re.compile(r"^\s*(?:#{1,6}\s+|[-*+]\s+|\d+\.\s+)")

DOT_MASK = "\uE000"
ABBREV_RE = re.compile(
    r"\b(?:e\.g|i\.e|w\.r\.t|et\s+al|Fig|Figs|Eq|Eqs|Sec|Secs|Tab|Tabs|Ref|Refs|vs|ca|Dr|Prof|No|Vol|approx)\.",
    re.IGNORECASE,
)
DECIMAL_DOT_RE = re.compile(r"(?<=\d)\.(?=\d)")
SENTENCE_BOUNDARY_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(\[\u201c\"])")
WORD_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9'-]*")

MATH_BLOCK_RE = re.compile(r"\$\$[\s\S]*?\$\$|\$[^$\n]+?\$|\\\[[\s\S]*?\\\]|\\\([\s\S]*?\\\)")
CITATION_BRACKET_RE = re.compile(r"\[\s*\d+(?:\s*[,;\u2013-]\s*\d+)*\s*\]")
PAREN_YEAR_RE = re.compile(r"\((?:[^()]*?\b)?(?:19|20)\d{2}[a-z]?(?:\s*[,;]\s*(?:19|20)\d{2}[a-z]?)*\)")
STRUCTURAL_REF_RE = re.compile(
    r"\b(?:Figures?|Figs?\.|Tables?|Tabs?\.|Equations?|Eqs?\.|Sections?|Secs?\.|Schemes?|Notes?|Panels?|Refs?\.|Supplementary\s+(?:Figure|Table|Note|Section))\s*\(?S?\d+(?:\.\d+)*[a-z]?\)?",
    re.IGNORECASE,
)
ALPHANUM_ID_RE = re.compile(
    r"\b(?:[A-Za-z]+\d+[A-Za-z0-9._-]*|\d+[A-Za-z]+[A-Za-z0-9._-]*)\b"
)
QUANT_NUMBER_RE = re.compile(
    r"(?<![A-Za-z0-9_])([-\u2212+]?\d+(?:\.\d+)?)(?:\s*(%))?(?![A-Za-z0-9_])"
)

CONNECTOR_RE = re.compile(
    r"\b(?:however|moreover|furthermore|therefore|thus|consequently|nevertheless|nonetheless|meanwhile|additionally|alternatively|conversely|specifically|notably|in\s+contrast|by\s+contrast|on\s+the\s+other\s+hand|in\s+addition|as\s+a\s+result|for\s+instance|for\s+example)\b",
    re.IGNORECASE,
)
CONTRASTIVE_WHILE_RE = re.compile(r"(?:^|,\s*)while\b", re.IGNORECASE)

HEDGE_RE = re.compile(
    r"\b(?:may|might|could|suggests?|indicates?|appears?\s+to|seems?\s+to|(?:is|are)\s+consistent\s+with|likely|plausibly|tentatively|approximately|roughly)\b",
    re.IGNORECASE,
)
BOOSTER_RE = re.compile(
    r"\b(?:proves?|proved|undeniably|unquestionably|completely\s+(?:eliminates?|solves?|suppresses?|removes?)|radically|dramatically|fundamentally\s+(?:solves?|explains?|eliminates?)|strictly\s+proves?|unprecedented|revolutionary|groundbreaking|100%\s+effective)\b",
    re.IGNORECASE,
)
SELF_PRAISE_RE = re.compile(
    r"\b(?:pivotal|seamless(?:ly)?|delve[sd]?|tapestry|testament|paradigm\s+shift|game[- ]changer|myriad|in\s+the\s+realm\s+of|paves?\s+the\s+way|unparalleled|superior\s+in\s+every\s+respect|remarkable\s+breakthrough|state-of-the-art\s+breakthrough)\b",
    re.IGNORECASE,
)
TRAILING_PARTICIPLE_RE = re.compile(
    r",\s+(?:thereby\s+|thus\s+)?(?!during|including|according|following|using|regarding|concerning|excluding|notwithstanding|containing|corresponding|consisting|spanning|ranging)[a-z]{3,}ing\b"
)
AI_EVAL_PARTICIPLE_RE = re.compile(
    r",\s+(?:thereby\s+|thus\s+)?(?:highlighting|underscoring|showcasing|emphasizing|paving|illuminating|revolutionizing|enabling|ensuring|facilitating)\b",
    re.IGNORECASE,
)

WORKFLOW_TRACE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "provided_results_leak",
        re.compile(
            r"\bthe\s+provided\s+(?:results?|data|numbers?|evaluation|facts?|input|table|figures?|notes?|draft|text)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "supplied_leak",
        re.compile(
            r"\b(?:the\s+supplied|as\s+supplied|supplied\s+(?:results?|data|numbers?|values?|table|input|notes?|context|material))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "according_to_notes_leak",
        re.compile(
            r"\baccording\s+to\s+the\s+(?:notes?|input|user|prompt|instructions?|brief|outline)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "reported_evaluation_leak",
        re.compile(r"\bthe\s+reported\s+(?:evaluation|input|prompt|notes?)\b", re.IGNORECASE),
    ),
    (
        "move_tag_leak",
        re.compile(r"\[(?:intro|abstract|method|exp|result|discussion)\.[a-z0-9_.-]+\]", re.IGNORECASE),
    ),
    (
        "leftover_arrow_leak",
        re.compile(r"\u2192"),
    ),
)

LABELED_QUANTITY_RE = re.compile(
    r"\b([A-Za-z][A-Za-z0-9_\-]{0,24}(?:\s+[A-Za-z][A-Za-z0-9_\-]{0,24}){0,2})\s*(?:=|:|\bof\b|\bis\b|\bwas\b|\breached\b|\bremains?\b)\s*([-\u2212+]?\d+(?:\.\d+)?)\s*(%|eV|meV|kcal/mol|kJ/mol|J/mol|nm|um|\u03bcm|\u00b5m|mm|cm|m|mM|uM|\u03bcM|\u00b5M|M|ms|us|\u03bcs|\u00b5s|ns|ps|fs|s|K|\u00b0C|V|mV|mA/cm2)?(?![A-Za-z0-9_])"
)
VALUE_WITH_UNIT_RE = re.compile(
    r"(?<![A-Za-z0-9_])([-\u2212+]?\d+(?:\.\d+)?)\s*(%|eV|meV|kcal/mol|kJ/mol|J/mol|nm|um|\u03bcm|\u00b5m|mm|cm|m|mM|uM|\u03bcM|\u00b5M|M|ms|us|\u03bcs|\u00b5s|ns|ps|fs|s|K|\u00b0C|V|mV)(?![A-Za-z0-9_/])"
)

CASE_SENSITIVE_UNIT_FAMILIES: dict[str, dict[str, Decimal]] = {
    "length": {
        "nm": Decimal("1e-9"),
        "um": Decimal("1e-6"),
        "\u03bcm": Decimal("1e-6"),
        "\u00b5m": Decimal("1e-6"),
        "mm": Decimal("1e-3"),
        "cm": Decimal("1e-2"),
        "m": Decimal("1"),
    },
    "concentration": {
        "uM": Decimal("1e-6"),
        "\u03bcM": Decimal("1e-6"),
        "\u00b5M": Decimal("1e-6"),
        "mM": Decimal("1e-3"),
        "M": Decimal("1"),
    },
    "energy_ev": {
        "meV": Decimal("1e-3"),
        "eV": Decimal("1"),
    },
    "energy_j": {
        "J/mol": Decimal("1"),
        "kJ/mol": Decimal("1000"),
    },
    "time": {
        "fs": Decimal("1e-15"),
        "ps": Decimal("1e-12"),
        "ns": Decimal("1e-9"),
        "us": Decimal("1e-6"),
        "\u03bcs": Decimal("1e-6"),
        "\u00b5s": Decimal("1e-6"),
        "ms": Decimal("1e-3"),
        "s": Decimal("1"),
    },
    "voltage": {
        "mV": Decimal("1e-3"),
        "V": Decimal("1"),
    },
}

UNIT_NOTATION_GROUPS: dict[str, tuple[str, ...]] = {
    "micrometer": ("um", "\u03bcm", "\u00b5m"),
    "micromolar": ("uM", "\u03bcM", "\u00b5M"),
    "microsecond": ("us", "\u03bcs", "\u00b5s"),
}

QUOTE_SPAN_RE = re.compile(r"\"([^\"]{8,400})\"|\u201c([^\u201d]{8,400})\u201d")
REF_CAPTURE_RE = re.compile(
    r"\b(Figures?|Figs?\.|Tables?|Tabs?\.|Equations?|Eqs?\.|Sections?|Secs?\.|Schemes?|Notes?)\s*\(?(S?\d+(?:\.\d+)*[a-z]?)\)?",
    re.IGNORECASE,
)

REF_CANONICAL_PREFIX: dict[str, str] = {
    "fig": "figure",
    "figs": "figure",
    "figure": "figure",
    "figures": "figure",
    "tab": "table",
    "tabs": "table",
    "table": "table",
    "tables": "table",
    "eq": "equation",
    "eqs": "equation",
    "equation": "equation",
    "equations": "equation",
    "sec": "section",
    "secs": "section",
    "section": "section",
    "sections": "section",
    "scheme": "scheme",
    "schemes": "scheme",
    "note": "note",
    "notes": "note",
}

EMPTY_FUTURE_PROMISE_RE = re.compile(
    r"(?:\bwe\s+(?:will|plan\s+to|intend\s+to)\s+(?:add|include|conduct|perform|explore|investigate|address|revise|update|clarify|test|run|provide)\b[^.?!\n]{0,120}\b(?:future|later|next|subsequent|upcoming|camera[- ]ready|final\s+version)\b|\bleft\s+(?:for|to)\s+future\s+work\b|\bin\s+(?:our\s+)?future\s+work\s*,?\s*we\s+will\b|\b(?:Section|Page|Line|Table|Figure)\s+(?:XX|TBD|\?\?\?)\b)",
    re.IGNORECASE,
)
BARE_FUTURE_WILL_RE = re.compile(
    r"\bwe\s+will\s+(?:add|include|conduct|perform|explore|investigate|test|run|provide)\b",
    re.IGNORECASE,
)
COMPLETED_ACTION_RE = re.compile(
    r"\b(?:we\s+have\s+(?:added|included|conducted|performed|revised|updated|clarified|tested|computed|measured)|we\s+(?:added|included|conducted|performed|revised|updated|clarified|tested|computed|measured)|now\s+(?:shown|reported|included|added|presented)\s+in|see\s+(?:revised|updated)\s+(?:Section|Table|Figure|Note|Eq\.?))\b",
    re.IGNORECASE,
)
PERFORMATIVE_MODESTY_RE = re.compile(
    r"(?:\bwe\s+humbly\s+(?:agree|apologize|acknowledge|admit)\b|\bwe\s+deeply\s+apologize\b|\bwe\s+have\s+(?:toned\s+down|softened)\s+(?:all\s+|our\s+)?claims?\b|\bwe\s+softened\s+(?:all\s+|our\s+)?claims?\b|\bour\s+(?:work|study|results?|findings?)\s+(?:is|are)\s+(?:merely|only)\s+preliminary\b|\bthe\s+reviewer\s+is\s+(?:completely|entirely|totally)\s+right\s+that\s+our\s+(?:work|method|claim|study)\s+is\s+(?:weak|limited|flawed|preliminary)\b)",
    re.IGNORECASE,
)
CONCRETE_EVIDENCE_RE = re.compile(
    r"(?:\b(?:Figure|Fig\.|Table|Section|Sec\.|Eq\.|Equation|Note\s+S|Table\s+S|Figure\s+S)\s*S?\d+|\bp\s*[<=>]\s*0?\.\d+|\b\d+(?:\.\d+)?\s*(?:%|eV|meV|kcal/mol|kJ/mol|nm|mm|mM|K|ms|ns|ps|V|mV)\b)",
    re.IGNORECASE,
)
OPEN_SUBQUESTION_STATUSES = frozenset({"open", "pending", "unaddressed", "deferred"})
STOP_WORDS = frozenset(
    {
        "about",
        "above",
        "after",
        "against",
        "also",
        "been",
        "being",
        "between",
        "both",
        "could",
        "does",
        "from",
        "have",
        "into",
        "more",
        "most",
        "only",
        "other",
        "paper",
        "please",
        "should",
        "some",
        "such",
        "than",
        "that",
        "their",
        "them",
        "then",
        "there",
        "these",
        "they",
        "this",
        "those",
        "through",
        "under",
        "very",
        "were",
        "what",
        "when",
        "where",
        "which",
        "while",
        "with",
        "would",
        "your",
    }
)


def _split_sentences_protected(paragraph: str) -> list[str]:
    masked = ABBREV_RE.sub(lambda m: m.group(ZERO).replace(".", DOT_MASK), paragraph)
    masked = DECIMAL_DOT_RE.sub(DOT_MASK, masked)
    raw_parts = SENTENCE_BOUNDARY_RE.split(masked.strip())
    sentences: list[str] = []
    for part in raw_parts:
        restored = part.replace(DOT_MASK, ".").strip()
        if restored:
            sentences.append(restored)
    return sentences


def _extract_prose_paragraphs(text: str) -> list[str]:
    paragraphs: list[str] = []
    for chunk in BLANK_LINE_SPLIT_RE.split(text.strip()):
        lines = [ln.strip() for ln in chunk.splitlines() if ln.strip() and not HEADING_OR_LIST_RE.match(ln)]
        if lines:
            paragraphs.append(" ".join(lines))
    return paragraphs


def _count_sentence_connectors(sentence: str) -> int:
    hits = len(CONNECTOR_RE.findall(sentence))
    hits += len(CONTRASTIVE_WHILE_RE.findall(sentence))
    return hits


def _scan_workflow_trace_leaks(text: str) -> list[dict[str, str]]:
    prose_no_math = MATH_BLOCK_RE.sub(" ", text)
    leaks: list[dict[str, str]] = []
    for code, pattern in WORKFLOW_TRACE_PATTERNS:
        for match in pattern.finditer(prose_no_math):
            leaks.append({"code": code, "match": match.group(ZERO)})
    return leaks


def compute_prose_style_metrics(text: str) -> dict[str, Any]:
    """Compute scholarly prose metrics and deterministic AI-slop / workflow-leak flags."""
    paragraphs = _extract_prose_paragraphs(text)
    all_sentences: list[str] = []
    sent_word_counts: list[int] = []
    short_run_max = ZERO
    sentences_in_short_runs = ZERO

    for para in paragraphs:
        para_sents = _split_sentences_protected(para)
        current_run = ZERO
        for sent in para_sents:
            words = WORD_TOKEN_RE.findall(sent)
            if len(words) < SENTENCE_MIN_WORDS:
                continue
            all_sentences.append(sent)
            sent_word_counts.append(len(words))
            if len(words) < SHORT_SENTENCE_MAX_WORDS:
                current_run += ONE
                if current_run > short_run_max:
                    short_run_max = current_run
            else:
                if current_run >= SHORT_RUN_MIN_LEN:
                    sentences_in_short_runs += current_run
                current_run = ZERO
        if current_run >= SHORT_RUN_MIN_LEN:
            sentences_in_short_runs += current_run

    word_count = sum(sent_word_counts)
    sentence_count = len(all_sentences)
    if sentence_count > ZERO:
        sentence_length_mean = round(float(word_count) / float(sentence_count), ROUND_DECIMALS)
        short_run_ratio = round(float(sentences_in_short_runs) / float(sentence_count), ROUND_DECIMALS)
    else:
        sentence_length_mean = ZERO_FLOAT
        short_run_ratio = ZERO_FLOAT

    short_sentence_count = sum(ONE for wc in sent_word_counts if wc < SHORT_SENTENCE_MAX_WORDS)
    connector_count = sum(_count_sentence_connectors(s) for s in all_sentences)
    if word_count > ZERO:
        connector_density_per_100w = round(
            float(connector_count) * PER_HUNDRED_SCALE / float(word_count),
            ROUND_DECIMALS,
        )
    else:
        connector_density_per_100w = ZERO_FLOAT

    prose_body = "\n".join(all_sentences)
    hedge_hits = [m.group(ZERO) for m in HEDGE_RE.finditer(prose_body)]
    booster_hits = [m.group(ZERO) for m in BOOSTER_RE.finditer(prose_body)]
    self_praise_hits = [m.group(ZERO) for m in SELF_PRAISE_RE.finditer(prose_body)]
    trailing_hits = [m.group(ZERO).strip() for m in TRAILING_PARTICIPLE_RE.finditer(prose_body)]
    ai_eval_participle_hits = [m.group(ZERO).strip() for m in AI_EVAL_PARTICIPLE_RE.finditer(prose_body)]
    workflow_leaks = _scan_workflow_trace_leaks(text)

    if sentence_count > ZERO:
        trailing_participle_ratio = round(float(len(trailing_hits)) / float(sentence_count), ROUND_DECIMALS)
    else:
        trailing_participle_ratio = ZERO_FLOAT

    flags: list[dict[str, Any]] = []
    if workflow_leaks:
        flags.append({"code": "workflow_trace_leak", "count": len(workflow_leaks), "examples": workflow_leaks[:TWO + ONE]})
    if short_run_max >= SHORT_RUN_MAX_WARN:
        flags.append({"code": "excessive_short_sentence_run", "short_run_max": short_run_max})
    if booster_hits:
        flags.append({"code": "booster_overclaim", "count": len(booster_hits), "examples": booster_hits[:TWO + ONE]})
    if self_praise_hits:
        flags.append({"code": "ai_self_praise", "count": len(self_praise_hits), "examples": self_praise_hits[:TWO + ONE]})
    if ai_eval_participle_hits or trailing_participle_ratio > TRAILING_PARTICIPLE_RATIO_WARN:
        flags.append(
            {
                "code": "ai_trailing_participle",
                "count": len(trailing_hits),
                "ratio": trailing_participle_ratio,
                "examples": (ai_eval_participle_hits or trailing_hits)[:TWO + ONE],
            }
        )

    return {
        "word_count": word_count,
        "sentence_count": sentence_count,
        "sentence_length_mean": sentence_length_mean,
        "short_sentence_count": short_sentence_count,
        "short_run_max": short_run_max,
        "short_run_ratio": short_run_ratio,
        "connector_count": connector_count,
        "connector_density_per_100w": connector_density_per_100w,
        "hedge_count": len(hedge_hits),
        "hedge_hits": hedge_hits,
        "booster_count": len(booster_hits),
        "booster_hits": booster_hits,
        "self_praise_count": len(self_praise_hits),
        "self_praise_hits": self_praise_hits,
        "trailing_participle_count": len(trailing_hits),
        "trailing_participle_ratio": trailing_participle_ratio,
        "trailing_participle_hits": trailing_hits,
        "workflow_trace_count": len(workflow_leaks),
        "workflow_trace_hits": workflow_leaks,
        "flags": flags,
        "passed": len(flags) == ZERO,
    }


def _normalize_decimal_token(raw: str) -> Decimal | None:
    cleaned = raw.replace("\u2212", "-").strip()
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def _canonical_decimal_str(value: Decimal) -> str:
    normalized = value.normalize()
    text = format(normalized, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    if text == "-0":
        return "0"
    return text


def _extract_quantitative_numbers(text: str) -> dict[str, str]:
    stripped = CITATION_BRACKET_RE.sub(" ", text)
    stripped = PAREN_YEAR_RE.sub(" ", stripped)
    stripped = STRUCTURAL_REF_RE.sub(" ", stripped)
    stripped = ALPHANUM_ID_RE.sub(" ", stripped)

    found: dict[str, str] = {}
    for match in QUANT_NUMBER_RE.finditer(stripped):
        raw_num = match.group(ONE)
        pct_suffix = match.group(TWO) or ""
        dec = _normalize_decimal_token(raw_num)
        if dec is None:
            continue
        is_small_plain_int = (
            "." not in raw_num
            and not pct_suffix
            and not raw_num.startswith(("-", "\u2212"))
            and ZERO <= dec <= Decimal(SMALL_INT_IGNORE_MAX)
        )
        if is_small_plain_int:
            continue
        canonical = _canonical_decimal_str(dec) + pct_suffix
        if canonical not in found:
            found[canonical] = raw_num + pct_suffix
    return found


def unsupported_numbers(draft_text: str, prompt_or_source_text: str) -> dict[str, Any]:
    """Return quantitative numbers present in draft_text that are absent from prompt_or_source_text."""
    draft_map = _extract_quantitative_numbers(draft_text)
    source_map = _extract_quantitative_numbers(prompt_or_source_text)
    source_keys = set(source_map.keys())
    source_bare_keys = {k.rstrip("%") for k in source_keys}

    missing: list[str] = []
    for canonical, raw_surface in sorted(draft_map.items()):
        if canonical in source_keys:
            continue
        if canonical.endswith("%") and canonical.rstrip("%") in source_bare_keys:
            continue
        missing.append(raw_surface)

    return {
        "draft_numbers": sorted(draft_map.values()),
        "source_numbers": sorted(source_map.values()),
        "unsupported": missing,
        "unsupported_count": len(missing),
        "passed": len(missing) == ZERO,
    }


def _decimal_places(raw_num: str) -> int:
    cleaned = raw_num.replace("\u2212", "-").strip()
    if "." not in cleaned:
        return ZERO
    return len(cleaned.split(".", ONE)[ONE])


def _normalize_label(label: str) -> str:
    return re.sub(r"\s+", " ", label.strip().lower())


def _canonical_unit_family(unit: str) -> tuple[str, Decimal] | None:
    for family_name, table in CASE_SENSITIVE_UNIT_FAMILIES.items():
        if unit in table:
            return family_name, table[unit]
    return None


def _collect_precision_and_unit_observations(
    texts_by_file: dict[str, str],
) -> tuple[
    dict[tuple[str, str, str], dict[int, list[dict[str, str]]]],
    dict[str, dict[str, list[dict[str, str]]]],
    dict[tuple[str, str], dict[str, list[dict[str, str]]]],
]:
    precision_buckets: dict[tuple[str, str, str], dict[int, list[dict[str, str]]]] = {}
    notation_buckets: dict[str, dict[str, list[dict[str, str]]]] = {}
    equiv_unit_buckets: dict[tuple[str, str], dict[str, list[dict[str, str]]]] = {}

    for fname, content in sorted(texts_by_file.items()):
        for match in LABELED_QUANTITY_RE.finditer(content):
            label = _normalize_label(match.group(ONE))
            raw_num = match.group(TWO)
            unit = match.group(TWO + ONE) or ""
            dec = _normalize_decimal_token(raw_num)
            if dec is None:
                continue
            key = ("label", label, _canonical_decimal_str(dec))
            places = _decimal_places(raw_num)
            if key not in precision_buckets:
                precision_buckets[key] = {}
            if places not in precision_buckets[key]:
                precision_buckets[key][places] = []
            precision_buckets[key][places].append({"file": fname, "surface": match.group(ZERO).strip(), "unit": unit})

        for match in VALUE_WITH_UNIT_RE.finditer(content):
            raw_num = match.group(ONE)
            unit = match.group(TWO)
            dec = _normalize_decimal_token(raw_num)
            if dec is None:
                continue
            places = _decimal_places(raw_num)
            unit_key = ("unit", unit, _canonical_decimal_str(dec))
            if unit_key not in precision_buckets:
                precision_buckets[unit_key] = {}
            if places not in precision_buckets[unit_key]:
                precision_buckets[unit_key][places] = []
            precision_buckets[unit_key][places].append({"file": fname, "surface": match.group(ZERO).strip(), "unit": unit})

            for group_name, variants in UNIT_NOTATION_GROUPS.items():
                if unit in variants:
                    if group_name not in notation_buckets:
                        notation_buckets[group_name] = {}
                    if unit not in notation_buckets[group_name]:
                        notation_buckets[group_name][unit] = []
                    notation_buckets[group_name][unit].append({"file": fname, "surface": match.group(ZERO).strip()})

            fam_info = _canonical_unit_family(unit)
            if fam_info is not None:
                fam_name, factor = fam_info
                base_val = _canonical_decimal_str(dec * factor)
                eq_key = (fam_name, base_val)
                if eq_key not in equiv_unit_buckets:
                    equiv_unit_buckets[eq_key] = {}
                if unit not in equiv_unit_buckets[eq_key]:
                    equiv_unit_buckets[eq_key][unit] = []
                equiv_unit_buckets[eq_key][unit].append({"file": fname, "surface": match.group(ZERO).strip()})

    return precision_buckets, notation_buckets, equiv_unit_buckets


def audit_decimal_and_unit_drift(texts_by_file: dict[str, str]) -> dict[str, Any]:
    """Detect Decimal precision drift and case-sensitive equivalent-unit drift across files."""
    precision_buckets, notation_buckets, equiv_unit_buckets = _collect_precision_and_unit_observations(texts_by_file)

    decimal_precision_drifts: list[dict[str, Any]] = []
    seen_precision_keys: set[tuple[str, str]] = set()
    for (scope, anchor, canonical_val), by_places in sorted(precision_buckets.items()):
        if len(by_places) < MIN_DRIFT_DECIMAL_PRECISION_SPREAD:
            continue
        dedup_key = (anchor, canonical_val)
        if dedup_key in seen_precision_keys:
            continue
        seen_precision_keys.add(dedup_key)
        decimal_precision_drifts.append(
            {
                "kind": "decimal_precision_drift",
                "scope": scope,
                "anchor": anchor,
                "canonical_value": canonical_val,
                "decimal_places_observed": sorted(by_places.keys()),
                "occurrences": {str(k): v for k, v in sorted(by_places.items())},
            }
        )

    unit_drifts: list[dict[str, Any]] = []
    for group_name, by_unit in sorted(notation_buckets.items()):
        if len(by_unit) >= MIN_MULTI_VARIANT_COUNT:
            unit_drifts.append(
                {
                    "kind": "unit_notation_drift",
                    "group": group_name,
                    "units_observed": sorted(by_unit.keys()),
                    "occurrences": by_unit,
                }
            )

    for (fam_name, base_val), by_unit in sorted(equiv_unit_buckets.items()):
        if len(by_unit) < MIN_MULTI_VARIANT_COUNT:
            continue
        unit_drifts.append(
            {
                "kind": "equivalent_unit_drift",
                "family": fam_name,
                "canonical_si_value": base_val,
                "units_observed": sorted(by_unit.keys()),
                "occurrences": by_unit,
            }
        )

    drift_count = len(decimal_precision_drifts) + len(unit_drifts)
    return {
        "decimal_precision_drifts": decimal_precision_drifts,
        "unit_drifts": unit_drifts,
        "drift_count": drift_count,
        "passed": drift_count == ZERO,
    }


def _normalize_for_quote_match(text: str) -> str:
    cleaned = text.replace("\u2018", "'").replace("\u2019", "'")
    cleaned = cleaned.replace("\u201c", '"').replace("\u201d", '"')
    cleaned = cleaned.replace("\u2212", "-").replace("\u2013", "-").replace("\u2014", "-")
    return re.sub(r"\s+", " ", cleaned).strip()


def _extract_canonical_refs(text: str) -> list[tuple[str, str]]:
    refs: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for match in REF_CAPTURE_RE.finditer(text):
        raw_prefix = match.group(ONE).rstrip(".").lower()
        canonical_prefix = REF_CANONICAL_PREFIX.get(raw_prefix)
        if canonical_prefix is None:
            continue
        identifier = match.group(TWO).upper() if match.group(TWO).lower().startswith("s") else match.group(TWO).lower()
        pair = (canonical_prefix, identifier)
        if pair not in seen:
            seen.add(pair)
            refs.append(pair)
    return refs


def _extract_quoted_spans(claim_text: str, explicit_quotes: list[str] | None) -> list[str]:
    quotes: list[str] = []
    if explicit_quotes:
        for item in explicit_quotes:
            stripped = str(item).strip()
            if len(stripped) >= QUOTE_MIN_CHARS:
                quotes.append(stripped)
    for match in QUOTE_SPAN_RE.finditer(claim_text):
        span = (match.group(ONE) or match.group(TWO) or "").strip()
        if len(span) >= QUOTE_MIN_CHARS and span not in quotes:
            quotes.append(span)
    return quotes


def _audit_single_blind_claim(
    blind_id: str,
    digest_prefix: str,
    claim: dict[str, Any],
    norm_manuscript: str,
    manuscript_refs: set[tuple[str, str]],
    manuscript_nums: set[str],
    manuscript_bare_nums: set[str],
) -> dict[str, Any]:
    claim_text = str(claim.get("claim_text") or "")
    explicit_quotes = claim.get("quoted_spans")
    quotes = _extract_quoted_spans(claim_text, explicit_quotes if isinstance(explicit_quotes, list) else None)

    verified_quotes: list[str] = []
    misquoted_spans: list[str] = []
    for quote in quotes:
        if _normalize_for_quote_match(quote) in norm_manuscript:
            verified_quotes.append(quote)
        else:
            misquoted_spans.append(quote)

    explicit_refs_raw = claim.get("cited_refs")
    claim_refs = _extract_canonical_refs(claim_text)
    if isinstance(explicit_refs_raw, list):
        for raw_ref in explicit_refs_raw:
            for pair in _extract_canonical_refs(str(raw_ref)):
                if pair not in claim_refs:
                    claim_refs.append(pair)

    verified_refs: list[str] = []
    unsupported_refs: list[str] = []
    for prefix, ident in claim_refs:
        label = f"{prefix} {ident}"
        base_ident = ident.rstrip("abcdefghijklmnopqrstuvwxyz")
        if (prefix, ident) in manuscript_refs or (base_ident and (prefix, base_ident) in manuscript_refs):
            verified_refs.append(label)
        else:
            unsupported_refs.append(label)

    claim_num_map = _extract_quantitative_numbers(claim_text)
    explicit_nums = claim.get("cited_numbers")
    if isinstance(explicit_nums, list):
        for raw_num in explicit_nums:
            for canonical, surface in _extract_quantitative_numbers(str(raw_num)).items():
                if canonical not in claim_num_map:
                    claim_num_map[canonical] = surface

    verified_numbers: list[str] = []
    unsupported_nums: list[str] = []
    for canonical, surface in sorted(claim_num_map.items()):
        if canonical in manuscript_nums or (canonical.endswith("%") and canonical.rstrip("%") in manuscript_bare_nums):
            verified_numbers.append(surface)
        else:
            unsupported_nums.append(surface)

    issues: list[str] = []
    if misquoted_spans:
        issues.append("absent_quotation")
    if unsupported_refs:
        issues.append("missing_reference")
    if unsupported_nums:
        issues.append("misreported_number")

    total_anchors = len(quotes) + len(claim_refs) + len(claim_num_map)
    if misquoted_spans:
        verdict = "misquoted"
    elif unsupported_refs or unsupported_nums:
        verdict = "unsupported"
    elif total_anchors == ZERO:
        verdict = "unanchored"
    else:
        verdict = "verified"

    return {
        "blind_id": blind_id,
        "claim_sha256_prefix": digest_prefix,
        "verdict": verdict,
        "verified": verdict == "verified",
        "verified_quotes": verified_quotes,
        "misquoted_spans": misquoted_spans,
        "verified_refs": verified_refs,
        "unsupported_refs": unsupported_refs,
        "verified_numbers": verified_numbers,
        "unsupported_numbers": unsupported_nums,
        "issues": issues,
    }


def audit_panel_claims_blind(manuscript_text: str, reviewer_claims: list[dict[str, Any]]) -> dict[str, Any]:
    """Deterministically fact-check SHA-256 blinded reviewer claims against manuscript_text."""
    norm_manuscript = _normalize_for_quote_match(manuscript_text)
    manuscript_refs = set(_extract_canonical_refs(manuscript_text))
    manuscript_num_map = _extract_quantitative_numbers(manuscript_text)
    manuscript_nums = set(manuscript_num_map.keys())
    manuscript_bare_nums = {k.rstrip("%") for k in manuscript_nums}

    keyed_claims: list[tuple[str, dict[str, Any]]] = []
    for claim in reviewer_claims:
        seat = str(claim.get("seat") or "")
        cid = str(claim.get("claim_id") or "")
        ctext = str(claim.get("claim_text") or "")
        payload = f"{seat}\0{cid}\0{ctext}".encode("utf-8")
        digest = hashlib.sha256(payload).hexdigest()
        keyed_claims.append((digest, claim))
    keyed_claims.sort(key=lambda pair: pair[ZERO])

    audited: list[dict[str, Any]] = []
    verified_count = ZERO
    misquoted_count = ZERO
    unsupported_count = ZERO
    unanchored_count = ZERO

    for idx, (digest, claim) in enumerate(keyed_claims, ONE):
        blind_id = f"c{idx:03d}"
        record = _audit_single_blind_claim(
            blind_id=blind_id,
            digest_prefix=digest[:SHA256_PREFIX_LEN],
            claim=claim,
            norm_manuscript=norm_manuscript,
            manuscript_refs=manuscript_refs,
            manuscript_nums=manuscript_nums,
            manuscript_bare_nums=manuscript_bare_nums,
        )
        audited.append(record)
        verdict = record["verdict"]
        if verdict == "verified":
            verified_count += ONE
        elif verdict == "misquoted":
            misquoted_count += ONE
        elif verdict == "unsupported":
            unsupported_count += ONE
        else:
            unanchored_count += ONE

    return {
        "total_claims": len(audited),
        "verified_count": verified_count,
        "misquoted_count": misquoted_count,
        "unsupported_count": unsupported_count,
        "unanchored_count": unanchored_count,
        "claims": audited,
        "passed": misquoted_count == ZERO and unsupported_count == ZERO,
    }


def _content_keywords(text: str) -> set[str]:
    words = {w.lower() for w in WORD_TOKEN_RE.findall(text)}
    return {w for w in words if len(w) >= MIN_CONTENT_WORD_LEN and w not in STOP_WORDS}


def _extract_auto_subquestions(reviewer_comment: str) -> list[str]:
    questions: list[str] = []
    for segment in re.split(r"(?<=\?)\s+", reviewer_comment.strip()):
        cleaned = segment.strip()
        if cleaned.endswith("?"):
            questions.append(cleaned)
    if len(questions) >= MIN_AUTO_SUBQUESTIONS:
        return questions
    return []


def _find_unaddressed_subquestions(item: dict[str, Any], author_response: str) -> list[str]:
    unaddressed: list[str] = []
    response_keywords = _content_keywords(author_response)

    explicit_subs = item.get("sub_questions")
    if isinstance(explicit_subs, list) and explicit_subs:
        for idx, sub in enumerate(explicit_subs, ONE):
            if isinstance(sub, dict):
                status = str(sub.get("status") or "").strip().lower()
                sub_text = str(sub.get("text") or sub.get("id") or f"sub_{idx}")
                if status in OPEN_SUBQUESTION_STATUSES:
                    unaddressed.append(sub_text)
                    continue
                sub_kw = _content_keywords(sub_text)
            else:
                sub_text = str(sub).strip()
                sub_kw = _content_keywords(sub_text)
            if sub_kw:
                overlap_ratio = float(len(sub_kw & response_keywords)) / float(len(sub_kw))
                if overlap_ratio < SUBQUESTION_MIN_OVERLAP_RATIO:
                    unaddressed.append(sub_text)
        return unaddressed

    reviewer_comment = str(item.get("reviewer_comment") or "")
    auto_subs = _extract_auto_subquestions(reviewer_comment)
    for sub_text in auto_subs:
        sub_kw = _content_keywords(sub_text)
        if not sub_kw:
            continue
        overlap_ratio = float(len(sub_kw & response_keywords)) / float(len(sub_kw))
        if overlap_ratio < SUBQUESTION_MIN_OVERLAP_RATIO:
            unaddressed.append(sub_text)
    return unaddressed


def evaluate_rebuttal_tactics(review_items: list[dict[str, Any]]) -> dict[str, Any]:
    """Audit rebuttal responses for empty promises, performative modesty, and open sub-questions."""
    evaluated: list[dict[str, Any]] = []
    empty_promise_count = ZERO
    performative_modesty_count = ZERO
    unaddressed_subquestion_count = ZERO
    flagged_item_count = ZERO

    for idx, item in enumerate(review_items, ONE):
        item_id = str(item.get("item_id") or f"R-{idx}")
        response = str(item.get("author_response") or "").strip()
        evidence_refs = item.get("evidence_refs")
        has_explicit_evidence = isinstance(evidence_refs, list) and len(evidence_refs) > ZERO
        has_concrete_evidence = has_explicit_evidence or bool(CONCRETE_EVIDENCE_RE.search(response))
        has_completed_action = bool(COMPLETED_ACTION_RE.search(response))

        issues: list[str] = []
        if len(WORD_TOKEN_RE.findall(response)) < MIN_RESPONSE_WORDS:
            issues.append("empty_or_trivial_response")

        has_empty_promise = bool(EMPTY_FUTURE_PROMISE_RE.search(response))
        if not has_empty_promise and BARE_FUTURE_WILL_RE.search(response):
            if not has_completed_action and not has_concrete_evidence:
                has_empty_promise = True
        if has_empty_promise:
            issues.append("empty_future_promise")
            empty_promise_count += ONE

        if PERFORMATIVE_MODESTY_RE.search(response) and not has_concrete_evidence:
            issues.append("performative_modesty_without_counter_evidence")
            performative_modesty_count += ONE

        unaddressed = _find_unaddressed_subquestions(item, response)
        if unaddressed:
            issues.append("unaddressed_subquestion")
            unaddressed_subquestion_count += ONE

        if issues:
            flagged_item_count += ONE

        evaluated.append(
            {
                "item_id": item_id,
                "issues": issues,
                "unaddressed_subquestions": unaddressed,
                "has_concrete_evidence": has_concrete_evidence,
                "passed": len(issues) == ZERO,
            }
        )

    return {
        "total_items": len(evaluated),
        "flagged_item_count": flagged_item_count,
        "empty_promise_count": empty_promise_count,
        "performative_modesty_count": performative_modesty_count,
        "unaddressed_subquestion_count": unaddressed_subquestion_count,
        "items": evaluated,
        "passed": flagged_item_count == ZERO,
    }


def _cmd_style(args: argparse.Namespace) -> dict[str, Any]:
    return compute_prose_style_metrics(args.target.read_text(encoding="utf-8"))


def _cmd_unsupported_numbers(args: argparse.Namespace) -> dict[str, Any]:
    return unsupported_numbers(
        args.draft.read_text(encoding="utf-8"),
        args.source.read_text(encoding="utf-8"),
    )


def _cmd_drift(args: argparse.Namespace) -> dict[str, Any]:
    texts = {str(p): p.read_text(encoding="utf-8") for p in args.files}
    return audit_decimal_and_unit_drift(texts)


def _cmd_blind_claims(args: argparse.Namespace) -> dict[str, Any]:
    claims = json.loads(args.claims_json.read_text(encoding="utf-8"))
    return audit_panel_claims_blind(args.manuscript.read_text(encoding="utf-8"), claims)


def _cmd_rebuttal(args: argparse.Namespace) -> dict[str, Any]:
    items = json.loads(args.rebuttal_json.read_text(encoding="utf-8"))
    return evaluate_rebuttal_tactics(items)


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Deterministic prose, numeric/unit drift, blind-claim, and rebuttal guard."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_style = sub.add_parser("style", help="Compute prose style metrics and AI/workflow-leak flags.")
    p_style.add_argument("target", type=Path)
    p_style.set_defaults(handler=_cmd_style)

    p_nums = sub.add_parser("unsupported-numbers", help="Find draft numbers absent from source.")
    p_nums.add_argument("draft", type=Path)
    p_nums.add_argument("source", type=Path)
    p_nums.set_defaults(handler=_cmd_unsupported_numbers)

    p_drift = sub.add_parser("drift", help="Audit Decimal precision and case-sensitive unit drift.")
    p_drift.add_argument("files", nargs="+", type=Path)
    p_drift.set_defaults(handler=_cmd_drift)

    p_claims = sub.add_parser("blind-claims", help="Blinded deterministic audit of reviewer claims.")
    p_claims.add_argument("manuscript", type=Path)
    p_claims.add_argument("claims_json", type=Path)
    p_claims.set_defaults(handler=_cmd_blind_claims)

    p_reb = sub.add_parser("rebuttal", help="Audit rebuttal items JSON for tactical defects.")
    p_reb.add_argument("rebuttal_json", type=Path)
    p_reb.set_defaults(handler=_cmd_rebuttal)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_arg_parser().parse_args(argv)
    result = args.handler(args)
    print(json.dumps(result, ensure_ascii=False, indent=TWO))
    return ZERO if result["passed"] else ONE


if __name__ == "__main__":
    sys.exit(main())
