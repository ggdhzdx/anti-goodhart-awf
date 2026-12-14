#!/usr/bin/env python3
"""
AWF DesignAG: Visual, Pedagogical & Slide-Deck Anti-Goodhart Verification Engine
(`skill.design-anti-goodhart@1.0.0-rc.28`).

Implements 18 Automated Design Anti-Goodhart Gates (D1-D18) across 4 Pillars,
strictly enforcing 1-Slide-Per-Step Micro-Step Anchoring (`MAX_MICROSTEP_BATCH_SLIDES = 1`)
+ 1-Hop Slide Topological Lock (`unverified_slide_hop_distance == 1`), Beyond-PDF 4-Rung
Domain Background Synthesis & Plain-Language Jargon Onboarding (`domain_background_bridge`),
AI Value-vs-Routine Triage (`ai_value_triage`) + Unread-PDF Reader-Intent / `JIT_DURING_GRILL`
Emphasis Alignment, Zero Slide-Count MCQ Law (never ask slide-count MCQs or lock fixed page
totals—purely logic- and need-driven `UNBOUNDED_FLOW_DRIVEN`), Zero AI Self-Scaffolding Slide
Meta-Labels (`D3`), Intra-Slide Semantic Coherence & De-Ballasting (`D3`, `D4`, `D6`, `D8`, `D16`:
blocking bare verbless noun-label card strips, unanchored bottom ballast strips, and deck-wide
bottom-grid template cloning), Anti-Collusion Zero-Context Blind Reader Reconstruction (`D18`),
Inline-SVG & Visible HTML Minimum Typography Floors (`>=18px` globally, `>=22px` for body/card
`<p>`/`<li>` on `1920x1080` canvases), Hollow Text-Card Underfill Guards (`D6` & `D8`),
Escape-to-Gate Darwinian Regression Evolution, and the Dual-Rubric Quantitative Scorer:
  1. Optoelectronic / Scientific Literature HTML-PPT Rubric v3 (100 pts + R1..R7 up to -15 pts)
  2. Supermolecule / Pedagogical 5-Dimension Rubric (100 pts: 25 + 20 + 20 + 20 + 15)
Collaborates with Layer-1 `skill.anti-goodhart-verification@3.8.0-rc.1` (`AWF Guard`).
"""

from __future__ import annotations

import argparse
import html.parser
import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from design_policy import (
    CONTENT_DIMENSION_MAX,
    CONTRAST_LUMINANCE_OFFSET,
    CROP_COLUMN_INK_RATIO,
    CROP_INK_GRAY_THRESHOLD,
    DEFAULT_BODY_FONT_PX,
    DUAL_RUBRIC_PASS_SCORE,
    FIGURE_MODALITY_COEFFICIENT,
    INTERACTION_MAX,
    LEGACY_BLUE_CLAIM_DEFAULT,
    LEGACY_INTERACTION_DEFAULT,
    LEGACY_LOGIC_ACCURACY_DEFAULT,
    LEGACY_READABILITY_DEFAULT,
    LEGACY_SRGB_LINEAR_CUTOFF,
    LEGACY_VISUAL_DEFAULT,
    LUMINANCE_BLUE_WEIGHT,
    LUMINANCE_GREEN_WEIGHT,
    LUMINANCE_RED_WEIGHT,
    READABILITY_MAX,
    RGB_CHANNEL_MAX,
    RUBRIC_HIGH_WEIGHT,
    SRGB_GAMMA,
    SRGB_LINEAR_DIVISOR,
    SRGB_OFFSET,
    SRGB_SCALE,
    TEXT_MODALITY_COEFFICIENT,
    TEXT_OVERLAP_PENALTY,
)
from design_viewport_and_redundancy import (
    MAX_VISIBLE_CHARS_PER_SLIDE,
    MIN_INLINE_SVG_FONT_PX,
    MIN_VISIBLE_HTML_FONT_PX,
    audit_fixed_canvas_viewport_autofit,
    audit_html_typography_and_card_fill,
    audit_inline_svg_typography_and_char_budget,
    audit_slide_html_density_and_viewport,
    audit_slide_visual_carrier_presence,
    audit_svg_sidecard_echo_and_density,
)
from design_semantic_coherence import (
    audit_boxes_for_bottom_ballast_strip,
    audit_html_orphan_bottom_strip_and_noun_cards,
    verify_anti_collusion_blind_reader_audit,
    verify_intra_slide_semantic_trees,
)
from design_lossless_popover_and_split import (
    audit_clickable_detail_popovers_and_triggers,
    verify_lossless_popover_and_split_ledger,
)
from design_physical_entity_and_evolution import (
    audit_physical_entity_visual_fidelity,
    verify_evolutionary_image_tournament_ledger,
    verify_two_stage_blind_object_recognition,
)
from design_tutor_pedagogy_guard import (
    verify_seven_element_anatomy,
    verify_tdd_teach_on_miss_closure,
    verify_wittgenstein_ladder_structure,
)
from design_speaker_choreography_and_layout import (
    audit_dom_layout_topology_diversity,
    audit_interactive_simultaneous_visibility_and_zero_deco_motion,
    audit_speaker_adaptive_pacing_and_chrome,
    audit_svg_internal_text_containment,
)

# Named physical/geometric/optical threshold constants (zero magic numbers for G5n)
CANVAS_DEFAULT_WIDTH = 1920.0
CANVAS_DEFAULT_HEIGHT = 1080.0
MAX_SIBLING_IOU_TOL = 0.005
SCROLL_OVERFLOW_PX_TOL = 2.0
MIN_COVERAGE_RATIO = 0.35
MAX_COVERAGE_RATIO = 0.80
COM_MIN_RATIO = 0.35
COM_MAX_RATIO = 0.65
MIN_HOLLOW_CARD_CHECK_HEIGHT_PX = 200.0
MIN_TEXT_CARD_INNER_FILL_RATIO = 0.48
MAX_TEXT_CARD_INTERNAL_GAP_PX = 64.0
MAX_CORNER_QUOTES_THRESHOLD = 4
WIDE_BANNER_AR_THRESHOLD = 1.85
NARROW_SLOT_AR_LIMIT = 1.15
MIN_SLOT_UTILIZATION_RATIO = 0.55
MIN_MULTIROW_SLOT_HEIGHT_PX = 480.0
MAX_SUBPANELS_PER_SLIDE = 2
MAX_BLANK_MARGIN_RATIO = 0.18
MAX_BORDER_SLICED_INK_RATIO = 0.025
WCAG_BODY_CONTRAST_MIN = 4.5
WCAG_TITLE_CONTRAST_MIN = 3.0
MIN_BODY_FONT_PX = 22.0
MAX_FILLER_SLIDE_RATIO = 0.22
MIN_FULL_DECK_SLIDES = 15
MAX_MICROSTEP_BATCH_SLIDES = 1
MAX_CONSECUTIVE_SAME_LAYOUT = 2
MIN_LAYOUT_SHANNON_ENTROPY = 1.4
MAX_REDLINE_DEDUCTION = 15.0

CLARITY_COEFF_MAP: Dict[str, float] = {
    "S": 1.0,
    "A": 0.75,
    "B": 0.50,
    "C": 0.25,
    "D": 0.0,
}

VISUAL_MODALITY_COEFF_MAP: Dict[str, float] = {
    "V0": 0.30,
    "V1": 0.50,
    "V2": 0.80,
    "V3": 1.00,
}

GRADE_TO_RATIO_MAP: Dict[str, float] = {
    "S": 1.0,
    "A": 0.75,
    "B": 0.50,
    "C": 0.25,
    "D": 0.0,
}

VOID_HTML_ELEMENTS = frozenset({
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
})

BANNED_CARTOON_EMOJIS = (
    "🐢", "🪞", "🗂️", "🧱", "🌀", "💠", "🔲", "⬜", "🤡", "💩", "🎉",
)

WECHAT_CLICHE_PATTERNS = (
    r"[一二三四五六七八九十\d]+个问题[，,\s]*看懂",
    r"[一二三四五六七八九十\d]+个要点[，,\s]*带走",
    r"破局思路[：:]",
    r"寿命杀手[：:]",
    r"效率的巅峰[，,].*的短板",
    r"边界与下一步[：:]",
)

AI_META_PREACHY_PATTERNS = (
    r"先说比较对象[，,\s]*再说提升倍数",
    r"先对齐输出负荷与颜色[，,\s]*再判断",
    r"组会追问[：:]\s*先说清参照",
    r"复述这篇论文[，,\s]*只需抓住",
    r"本汇报复述原论文结果",
    r"不将[‘'“\"]?最长寿命[’'”\"]?延伸为",
    r"以下是基于本文提出的讨论方案",
    r"属于作者发表时的结果",
    r"教学计算[，,\s]*不是实验拟合",
)

from design_academic_copywriting_guard import (
    scan_dual_pole_copywriting_html,
    scan_dual_pole_copywriting_text,
)
from design_background_bridge import (
    EMPHASIS_POLICY_UPFRONT,
    MIN_BRIEFING_ANCHOR_CHARS,
    audit_slide_html_background_onboarding_fidelity,
    extract_paper_specific_recipe_tokens,
    scan_framework_meta_jargon,
    verify_domain_background_bridge_capsule,
    verify_domain_background_ledger,
    verify_logic_driven_slide_count_policy,
    verify_onion_trunk_context_preview,
    verify_unread_pdf_emphasis_alignment,
)

PROMPT_RESIDUE_PATTERNS = (
    r"\b\d{1,2}\s*页实验原理",
    r"高中生也能看懂的第\s*\d+\s*页",
    r"\b\d{1,2}\s*页的\s*LT\d+",
    r"按照您的要求生成第\s*\d+\s*页",
    r"\b(?:UNBOUNDED_FLOW_DRIVEN|JIT_DURING_QA|HYBRID_SEED_PLUS_JIT|AUTONOMOUS_DUAL_EVOLVE|INTENT_MAPPED_AI_RECOMMENDED|AI_SEED_PLUS_JIT|JIT_DURING_GRILL|gdd_grill_capsule|tdd_station_capsule)\b",
)

AI_SELF_SCAFFOLDING_SLIDE_PATTERNS = (
    r"背景导读第\s*[0-9一二三四五六七八九十]+\s*阶",
    r"第\s*[0-9一二三四五六七八九十]+\s*阶\s*[·：:\-]\s*(?:宏观|背景|导读|铺垫|前人|痛点|死结)",
    r"(?:领域)?背景(?:铺垫|知识补齐)",
    r"论文外(?:通用|标准|背景)",
    r"自然导出本文",
    r"\bRung\s*[1-4]\b",
    r"\b(?:Prior-Art\s+Ceiling|Decision\s+Semantics|Concrete-System\s+Trade-Off)\b",
    r"宏观产业痛点",
    r"前人技术路线天花板",
    r"破局设计靶点",
    r"伏笔\s*(?:[一二三四1-9IVX]+|\([I1-9]+\))?\s*回收",
    r"回收第?\s*\d+\s*页?伏笔",
    r"伏笔[：:]",
    r"埋下伏笔",
    r"具体系统目标权衡与下游实验决策",
    r"基础工作机理示意图\s*[·\-]\s*领域通用物理模型",
    r"交互(?:实验|推演|沙盘)\s*#\s*\d+",
)

RAW_LATEX_PATTERNS = (
    r"\\frac\s*\{",
    r"\\text\s*\{",
    r"\\tau\b",
    r"\\mu\b",
    r"\\propto\b",
    r"\\Omega\b",
    r"\\sqrt\s*\{",
    r"\\approx\b",
    r"\$[^\$]{1,80}\$",
)


def _num_or(mapping: Dict[str, Any], key: str, fallback: float) -> float:
    """Explicit numeric lookup helper avoiding silent `.get(k, literal)` AST anti-patterns."""
    return float(mapping[key]) if key in mapping and mapping[key] is not None else fallback


def _int_or(mapping: Dict[str, Any], key: str, fallback: int) -> int:
    """Explicit integer lookup helper avoiding silent `.get(k, literal)` AST anti-patterns."""
    return int(mapping[key]) if key in mapping and mapping[key] is not None else fallback


def _strip_invisible_html_blocks(html_text: str) -> str:
    """Remove <head>, <script>, <style>, hidden popovers, and speaker notes to isolate visible DOM markup."""
    cleaned = re.sub(r"<head\b[^>]*>.*?</head>", " ", html_text, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"<script\b[^>]*>.*?</script>", " ", cleaned, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"<style\b[^>]*>.*?</style>", " ", cleaned, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(
        r"<(?:aside|div)\b[^>]*class=[\"'][^\"']*\b(?:notes(?:-source)?|term-popover)\b[^\"']*[\"'][^>]*>.*?</(?:aside|div)>",
        " ",
        cleaned,
        flags=re.DOTALL | re.IGNORECASE,
    )
    cleaned = re.sub(
        r"<(?:aside|div|span|p)\b[^>]*\bhidden\b[^>]*>.*?</(?:aside|div|span|p)>",
        " ",
        cleaned,
        flags=re.DOTALL | re.IGNORECASE,
    )
    return cleaned


def _extract_visible_plain_text(html_text: str) -> str:
    """Extract visible plain text from HTML after stripping scripts, styles, and speaker notes."""
    visible_html = _strip_invisible_html_blocks(html_text)
    plain = re.sub(r"<[^>]+>", " ", visible_html)
    return re.sub(r"\s+", " ", plain).strip()


# ============================================================================
# Pillar I: Static HTML/DOM/CSS, Copywriting & Acronym -inf Circuit-Breakers
# ============================================================================

def scan_html_for_unrendered_latex_leak(html_text: str) -> Dict[str, Any]:
    """
    Gate D1 (Redline R1): Detect unrendered raw LaTeX source code in visible slide content.
    Checks whether raw LaTeX commands (`\\frac`, `\\text{`, `$...$`) appear in visible text
    without a MathJax or KaTeX rendering engine loaded in `<head>`.
    """
    has_math_engine = bool(
        re.search(r"(?:katex|mathjax|auto-render)", html_text, flags=re.IGNORECASE)
    )
    visible_text = _extract_visible_plain_text(html_text)
    leaked_tokens: List[str] = []
    for pat in RAW_LATEX_PATTERNS:
        matches = re.findall(pat, visible_text)
        if matches:
            if not has_math_engine or pat in (r"\\frac\s*\{", r"\\text\s*\{"):
                for m in matches[:5]:
                    leaked_tokens.append(str(m))
    passed = len(leaked_tokens) == 0
    return {
        "gate": "D1_Zero_Unrendered_LaTeX_Source_Leak",
        "passed": passed,
        "has_math_engine": has_math_engine,
        "leaked_token_count": len(leaked_tokens),
        "leaked_samples": leaked_tokens[:8],
        "redline_r1_triggered": not passed,
        "redline_deduction": -5.0 if not passed else 0.0,
        "effective_reward": 1.0 if passed else float("-inf"),
    }


class _StrictTagBalanceParser(html.parser.HTMLParser):
    """Stack-based HTML tag balance checker to catch `<div>...</p></div>` card collapse."""

    def __init__(self) -> None:
        super().__init__()
        self.stack: List[Tuple[str, int]] = []
        self.mismatches: List[str] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        if t not in VOID_HTML_ELEMENTS:
            lineno, _ = self.getpos()
            self.stack.append((t, lineno))

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in VOID_HTML_ELEMENTS:
            return
        lineno, _ = self.getpos()
        if not self.stack:
            self.mismatches.append(f"Unexpected closing </{t}> at line {lineno} with empty stack")
            return
        top_tag, top_line = self.stack[-1]
        if top_tag == t:
            self.stack.pop()
        else:
            self.mismatches.append(
                f"Mismatched closing </{t}> at line {lineno} for open <{top_tag}> (line {top_line})"
            )
            for idx in range(len(self.stack) - 1, -1, -1):
                if self.stack[idx][0] == t:
                    del self.stack[idx:]
                    break


def audit_html_tag_balance_and_grid_orphans(
    html_text: str,
    grid_specs: Optional[Sequence[Dict[str, int]]] = None,
) -> Dict[str, Any]:
    """
    Gate D2 (Redline R2 & Supermolecule 1): Catch HTML tag closing mismatches (e.g.,
    `<div class="big-num">因</p></div>` in `ppt-kimi-k3` slide 5) and `3+1` grid orphan rows.
    """
    parser = _StrictTagBalanceParser()
    parser.feed(html_text)
    mismatches = list(parser.mismatches)
    for unclosed_tag, line in parser.stack:
        if unclosed_tag not in ("html", "body", "head"):
            mismatches.append(f"Unclosed <{unclosed_tag}> opened at line {line}")

    orphan_grids: List[str] = []
    for spec in grid_specs or []:
        cols = _int_or(spec, "columns", 3)
        items = _int_or(spec, "item_count", 0)
        slide_no = _int_or(spec, "slide", 0)
        if cols >= 3 and items > cols and (items % cols) == 1:
            orphan_grids.append(
                f"Slide {slide_no}: {items} items in {cols}-column grid creates '{cols}+1' orphan row"
            )

    passed = len(mismatches) == 0 and len(orphan_grids) == 0
    return {
        "gate": "D2_HTML_Tag_Balance_And_Grid_Orphan_Guard",
        "passed": passed,
        "tag_mismatches": mismatches,
        "orphan_grids": orphan_grids,
        "redline_r2_triggered": len(mismatches) > 0,
    }


def _scan_text_block_copywriting(
    label_prefix: str,
    combined_text: str,
    cliche_hits: List[str],
    meta_tone_hits: List[str],
    prompt_residue_hits: List[str],
    ai_scaffolding_hits: List[str],
) -> int:
    quotes = len(re.findall(r"「[^」]{1,8}」", combined_text))
    for pat in WECHAT_CLICHE_PATTERNS:
        if re.search(pat, combined_text):
            cliche_hits.append(f"{label_prefix}: matches cliché '{pat}'")
    for pat in AI_META_PREACHY_PATTERNS:
        if re.search(pat, combined_text):
            meta_tone_hits.append(f"{label_prefix}: AI meta/disclaimer tone matching '{pat}'")
    for pat in PROMPT_RESIDUE_PATTERNS:
        if re.search(pat, combined_text):
            prompt_residue_hits.append(f"{label_prefix}: prompt residue matching '{pat}'")
    for pat in AI_SELF_SCAFFOLDING_SLIDE_PATTERNS:
        m = re.search(pat, combined_text, flags=re.IGNORECASE)
        if m:
            ai_scaffolding_hits.append(
                f"{label_prefix}: AI self-scaffolding / rubric meta-label '{m.group(0)}' visible to audience"
            )
    dual_pole = scan_dual_pole_copywriting_text(label_prefix, combined_text)
    cliche_hits.extend(dual_pole["coined_ism_hits"])
    cliche_hits.extend(dual_pole["sloganese_hits"])
    return quotes


def audit_copywriting_naturalness_and_ai_tone(
    slides: Sequence[Dict[str, Any]],
    html_text: str = "",
) -> Dict[str, Any]:
    """
    Gate D3 (Rubric C1 & Redline R5): Detect WeChat marketing clichés, overused corner-quote
    metaphors (`「抽走」「烧坏」`), preachy AI meta-instructional/disclaimer tone (`先说比较对象，再说提升倍数`),
    subjectless numeric titles (`140 小时与 10–14 倍，来自归一化比较`), prompt residue (`13页实验原理`),
    and AI self-scaffolding / rubric meta-labels printed on visible slides (`背景导读第 1 阶`,
    `宏观产业痛点`, `Rung 1`, `伏笔回收`, `交互实验 #3`, `具体系统目标权衡与下游实验决策`).
    """
    cliche_hits: List[str] = []
    meta_tone_hits: List[str] = []
    prompt_residue_hits: List[str] = []
    ai_scaffolding_hits: List[str] = []
    subjectless_titles: List[str] = []
    corner_quote_count = 0

    for idx, slide in enumerate(slides, start=1):
        title = str(slide.get("title", "")).strip()
        subtitle = str(slide.get("subtitle", "")).strip()
        body = str(slide.get("body", "")).strip()
        combined = f"{title} {subtitle} {body}"
        corner_quote_count += _scan_text_block_copywriting(
            f"Slide {idx}",
            combined,
            cliche_hits,
            meta_tone_hits,
            prompt_residue_hits,
            ai_scaffolding_hits,
        )
        if re.match(r"^\d+(?:\.\d+)?\s*(?:小时|h|倍|×|nm|%)\s*(?:与|和|及)\s*\d+", title):
            subjectless_titles.append(f"Slide {idx}: subjectless numeric title '{title}'")

    bare_noun_card_strips: List[str] = []
    bribery_hits: List[str] = []
    if html_text.strip():
        segments = (
            [seg for seg in html_text.split("<!-- SLIDE_BOUNDARY -->") if seg.strip()]
            if "<!-- SLIDE_BOUNDARY -->" in html_text
            else [html_text]
        )
        for seg_idx, seg in enumerate(segments, start=1):
            vis_dom = _extract_visible_plain_text(seg)
            if vis_dom:
                _scan_text_block_copywriting(
                    f"HTML Slide {seg_idx}",
                    vis_dom,
                    cliche_hits,
                    meta_tone_hits,
                    prompt_residue_hits,
                    ai_scaffolding_hits,
                )
        sem_scan = audit_html_orphan_bottom_strip_and_noun_cards(html_text)
        bare_noun_card_strips = list(sem_scan["bare_noun_card_strips"])
        bribery_hits = list(sem_scan["bribery_hits"])
        html_dual = scan_dual_pole_copywriting_html(html_text)
        cliche_hits.extend(html_dual["clickbait_triggers"])
        cliche_hits.extend(html_dual["colloquial_svg_labels"])

    excessive_quotes = corner_quote_count >= MAX_CORNER_QUOTES_THRESHOLD
    passed = (
        len(cliche_hits) == 0
        and len(meta_tone_hits) == 0
        and len(prompt_residue_hits) == 0
        and len(ai_scaffolding_hits) == 0
        and len(subjectless_titles) == 0
        and len(bare_noun_card_strips) == 0
        and len(bribery_hits) == 0
        and not excessive_quotes
    )
    return {
        "gate": "D3_Natural_Academic_Copywriting_No_AI_MetaTone",
        "passed": passed,
        "corner_quote_count": corner_quote_count,
        "excessive_corner_quotes": excessive_quotes,
        "cliche_hits": cliche_hits,
        "meta_tone_hits": meta_tone_hits,
        "prompt_residue_hits": prompt_residue_hits,
        "ai_scaffolding_hits": ai_scaffolding_hits,
        "bare_noun_card_strips": bare_noun_card_strips,
        "bribery_hits": bribery_hits,
        "subjectless_titles": subjectless_titles,
        "redline_r5_count": len(prompt_residue_hits) + len(ai_scaffolding_hits) + len(bribery_hits),
    }


def audit_acronym_definitions_and_popovers(
    slides: Sequence[Dict[str, Any]],
    required_acronyms: Sequence[str] = ("PHOLED", "TPA", "TTA", "LT90", "PF", "ODoS", "SPP", "PEP"),
    html_text: str = "",
) -> Dict[str, Any]:
    """
    Gate D4 (Rubric C2): Enforce 'Define-Before-Use on Visible Canvas', inline click popovers,
    and in-place contextual definitions (blocking standalone glossary walls AND fragmented bottom
    mini-glossary noun-label strips).
    """
    first_visible_use: Dict[str, int] = {}
    first_visible_def: Dict[str, int] = {}
    notes_only_defs: List[str] = []
    glossary_wall_slides: List[int] = []
    inline_popover_count = 0

    for idx, slide in enumerate(slides, start=1):
        vis = str(slide.get("visible_text", ""))
        notes = str(slide.get("notes_text", ""))
        slide_pops = _int_or(slide, "inline_popover_count", 0)
        defined_here = set(slide.get("defined_terms_visible", []))
        if slide_pops > 0:
            defined_here |= set(slide.get("defined_terms_popover", []))
        defined_in_notes = set(slide.get("defined_terms_notes", []))
        inline_popover_count += slide_pops
        if bool(slide.get("is_glossary_wall", False)):
            glossary_wall_slides.append(idx)

        for term in required_acronyms:
            if re.search(rf"\b{re.escape(term)}\b", vis):
                first_visible_use.setdefault(term, idx)
            if term in defined_here or re.search(rf"\b{re.escape(term)}\s*(?:（|\(|=|：|:|即|指)", vis):
                first_visible_def.setdefault(term, idx)
            elif term in defined_in_notes or re.search(rf"\b{re.escape(term)}\s*(?:（|\(|=|：|:|即|指)", notes):
                if term not in first_visible_def:
                    notes_only_defs.append(f"{term} (hidden in Slide {idx} notes)")

    premature_uses: List[str] = []
    missing_visible_defs: List[str] = []
    for term, use_idx in first_visible_use.items():
        def_idx = first_visible_def.get(term)
        if def_idx is None:
            missing_visible_defs.append(f"{term} used on Slide {use_idx} but never defined on visible canvas")
        elif def_idx > use_idx:
            premature_uses.append(f"{term} used on Slide {use_idx} before visible definition on Slide {def_idx}")

    mini_glossary_strips: List[str] = []
    if html_text.strip():
        mini_glossary_strips = list(audit_html_orphan_bottom_strip_and_noun_cards(html_text)["bare_noun_card_strips"])

    passed = (
        len(missing_visible_defs) == 0
        and len(premature_uses) == 0
        and len(glossary_wall_slides) == 0
        and len(mini_glossary_strips) == 0
    )
    return {
        "gate": "D4_Acronym_FirstUse_Visible_Definition_And_Popover_Guard",
        "passed": passed,
        "missing_visible_defs": missing_visible_defs,
        "premature_uses": premature_uses,
        "notes_only_defs": notes_only_defs,
        "glossary_wall_slides": glossary_wall_slides,
        "mini_glossary_strips": mini_glossary_strips,
        "inline_popover_count": inline_popover_count,
    }


def audit_emojis_fake_bars_and_watermarks(
    html_text: str,
    figure_metadata: Optional[Sequence[Dict[str, Any]]] = None,
    *,
    visual_entity_manifest: Optional[Sequence[Dict[str, Any]]] = None,
    image_tournament_ledgers: Optional[Sequence[Dict[str, Any]]] = None,
    check_disk_pixels: bool = False,
) -> Dict[str, Any]:
    """
    Gate D5 (Rubric D2, B4 & Redline R4): Block cartoon Emojis (`🐢🪞🗂️🧱`), subjective fake
    percentage progress bars masquerading as experimental data, AI sci-fi decorative wallpapers
    masquerading as mechanism diagrams (`R4`), residual AI generation watermarks, crude
    `<circle>`+`<line>` stick figures depicting physical entities, and homogeneous single-gen
    image-generator outputs lacking orthogonal Gen-0 + Gen-1+ evolutionary selection.
    """
    visible_text = _extract_visible_plain_text(html_text)
    found_emojis = [e for e in BANNED_CARTOON_EMOJIS if e in visible_text]
    fake_progress_bars = re.findall(
        r"\b(?:100|78|56|32)%\s*(?:最强|强|中|弱)\b", visible_text
    )
    ai_watermarks = re.findall(r"(?:AI\s*生成|豆包\s*AI|Midjourney|DALL·E)", visible_text, flags=re.IGNORECASE)

    ai_deco_figures: List[str] = []
    collected_ledgers: List[Dict[str, Any]] = list(image_tournament_ledgers or [])
    for fig in figure_metadata or []:
        if not isinstance(fig, dict):
            continue
        is_ev_hybrid = bool(fig.get("is_evolutionary_textfree_illustration", False)) and bool(
            fig.get("has_vector_callout_overlay", False)
        )
        if (
            not is_ev_hybrid
            and bool(fig.get("is_ai_decorative_wallpaper", False))
            and bool(fig.get("claimed_as_mechanism_diagram", False))
        ):
            ai_deco_figures.append(str(fig.get("src", "unknown_ai_fig")))
        if bool(fig.get("has_ai_watermark", False)):
            ai_watermarks.append(str(fig.get("src", "watermarked_fig")))
        if isinstance(fig.get("image_tournament_ledger"), dict):
            collected_ledgers.append(fig["image_tournament_ledger"])

    entity_fidelity = audit_physical_entity_visual_fidelity(html_text, visual_entity_manifest)
    motion_res = audit_interactive_simultaneous_visibility_and_zero_deco_motion(html_text)
    deco_motion_issues = list(motion_res["decorative_motion_issues"])
    tournament_issues: List[str] = []
    for ledger in collected_ledgers:
        t_res = verify_evolutionary_image_tournament_ledger(ledger, check_disk_pixels=check_disk_pixels)
        if not t_res["passed"]:
            tournament_issues.extend(t_res["issues"])

    passed = (
        len(found_emojis) == 0
        and len(fake_progress_bars) == 0
        and len(ai_deco_figures) == 0
        and len(ai_watermarks) == 0
        and entity_fidelity["passed"]
        and len(deco_motion_issues) == 0
        and len(tournament_issues) == 0
    )
    return {
        "gate": "D5_Anti_Emoji_FakeProgressBar_And_AIWatermark_Guard",
        "passed": passed,
        "found_cartoon_emojis": found_emojis,
        "fake_progress_bars": fake_progress_bars,
        "ai_decorative_mechanism_fakes": ai_deco_figures,
        "ai_watermarks": ai_watermarks,
        "redline_r4_count": len(ai_deco_figures),
        "physical_entity_fidelity": entity_fidelity,
        "decorative_motion_issues": deco_motion_issues,
        "evolutionary_tournament_issues": tournament_issues,
    }


def audit_teleprompter_and_slide_density(
    deck_spec: Dict[str, Any],
    html_text: str = "",
) -> Dict[str, Any]:
    """
    Gate D6 (Redline R6 & Rubric C3): Block always-visible teleprompter panels (`#teleprompter-panel`),
    `.slide { overflow-y: auto }` vertical scrollbar text walls, micro-fonts (<16px), extreme 12-slide
    compression, >22% filler transition slides (`ppt-glm-5.3`), redundant SVG-to-sidecard echo
    density overload, and fixed-pixel canvases missing standalone viewport auto-fit centering.
    """
    teleprompter_visible = bool(deck_spec.get("teleprompter_default_visible", False))
    slide_scrollbars = _int_or(deck_spec, "slides_with_vertical_scrollbar", 0)
    min_body_font_px = _num_or(deck_spec, "min_body_font_px", DEFAULT_BODY_FONT_PX)
    total_slides = _int_or(deck_spec, "total_slides", 20)
    filler_slides = _int_or(deck_spec, "filler_transition_slides", 2)
    is_full_paper_deck = bool(deck_spec.get("is_full_paper_deck", True))

    filler_ratio = filler_slides / max(1, total_slides)
    issues: List[str] = []
    if teleprompter_visible:
        issues.append("Redline R6: Teleprompter/speaker-notes panel is visible by default on screen")
    if slide_scrollbars > 0:
        issues.append(f"{slide_scrollbars} slide(s) require vertical scrollbar (overflow-y: auto text wall)")
    if min_body_font_px < MIN_BODY_FONT_PX:
        issues.append(f"Minimum body font size {min_body_font_px:.1f}px < {MIN_BODY_FONT_PX:.1f}px floor")
    if is_full_paper_deck and total_slides < MIN_FULL_DECK_SLIDES:
        issues.append(f"Total slides ({total_slides}) < {MIN_FULL_DECK_SLIDES} causes severe single-slide overload")
    if filler_ratio > MAX_FILLER_SLIDE_RATIO:
        issues.append(f"Filler/divider slide ratio {filler_ratio:.1%} > {MAX_FILLER_SLIDE_RATIO:.1%} cap")

    html_subcheck: Optional[Dict[str, Any]] = None
    semantic_strip_check: Optional[Dict[str, Any]] = None
    pacing_check: Optional[Dict[str, Any]] = None
    simultaneous_check: Optional[Dict[str, Any]] = None
    dom_topology_check: Optional[Dict[str, Any]] = None
    svg_containment_check: Optional[Dict[str, Any]] = None
    if html_text.strip():
        html_subcheck = audit_slide_html_density_and_viewport(html_text)
        if not html_subcheck["passed"]:
            issues.extend(html_subcheck["issues"])
        semantic_strip_check = audit_html_orphan_bottom_strip_and_noun_cards(html_text)
        issues.extend(semantic_strip_check["unanchored_bottom_strips"])
        issues.extend(semantic_strip_check["cloning_issues"])
        pacing_check = audit_speaker_adaptive_pacing_and_chrome(html_text)
        issues.extend(pacing_check["issues"])
        simultaneous_check = audit_interactive_simultaneous_visibility_and_zero_deco_motion(html_text)
        issues.extend(simultaneous_check["simultaneous_visibility_issues"])
        dom_topology_check = audit_dom_layout_topology_diversity(html_text)
        issues.extend(dom_topology_check["issues"])
        svg_containment_check = audit_svg_internal_text_containment(html_text)
        issues.extend(svg_containment_check["issues"])

    passed = len(issues) == 0
    out: Dict[str, Any] = {
        "gate": "D6_Teleprompter_Hidden_And_Slide_Density_Cadence_Guard",
        "passed": passed,
        "teleprompter_default_visible": teleprompter_visible,
        "slide_scrollbars": slide_scrollbars,
        "min_body_font_px": min_body_font_px,
        "total_slides": total_slides,
        "filler_ratio": round(filler_ratio, 4),
        "redline_r6_triggered": teleprompter_visible,
        "issues": issues,
    }
    if html_subcheck is not None:
        out["svg_sidecard_echo"] = html_subcheck["svg_sidecard_echo"]
        out["svg_typography_and_char_budget"] = html_subcheck["svg_typography_and_char_budget"]
        out["html_typography_and_card_fill"] = html_subcheck["html_typography_and_card_fill"]
        out["visual_carrier_presence"] = html_subcheck["visual_carrier_presence"]
        out["viewport_autofit"] = html_subcheck["viewport_autofit"]
        out["clickable_popovers"] = html_subcheck["clickable_popovers"]
    if semantic_strip_check is not None:
        out["semantic_strip_check"] = semantic_strip_check
    if pacing_check is not None:
        out["speaker_pacing_and_chrome"] = pacing_check
    if simultaneous_check is not None:
        out["interactive_simultaneous_visibility"] = simultaneous_check
    if dom_topology_check is not None:
        out["dom_layout_topology"] = dom_topology_check
    if svg_containment_check is not None:
        out["svg_text_containment"] = svg_containment_check
    return out


# ============================================================================
# Pillar II: Geometric, Optical, Aspect-Ratio & Sub-Panel Cropping Probes
# ============================================================================

def verify_bounding_boxes_zero_overlap_and_clipping(
    boxes: Sequence[Dict[str, Any]],
    canvas_w: float = CANVAS_DEFAULT_WIDTH,
    canvas_h: float = CANVAS_DEFAULT_HEIGHT,
) -> Dict[str, Any]:
    """
    Gate D7 (Redline R2 & Supermolecule 1): Verify pairwise sibling bounding-box IoU == 0
    and strict containment inside the 1920x1080 canvas with zero internal scroll clipping.
    """
    overlaps: List[str] = []
    clipped: List[str] = []
    n = len(boxes)

    for i in range(n):
        b1 = boxes[i]
        id1 = str(b1.get("id", f"box_{i}"))
        x1, y1 = float(b1["x"]), float(b1["y"])
        w1, h1 = float(b1["w"]), float(b1["h"])
        if x1 < -1.0 or y1 < -1.0 or (x1 + w1) > (canvas_w + 1.0) or (y1 + h1) > (canvas_h + 1.0):
            clipped.append(f"{id1} exceeds canvas ({x1:.1f},{y1:.1f},{w1:.1f},{h1:.1f})")
        scroll_h = float(b1.get("scroll_h", h1))
        client_h = float(b1.get("client_h", h1))
        if scroll_h > client_h + SCROLL_OVERFLOW_PX_TOL:
            clipped.append(f"{id1} internal text clipped (scroll_h={scroll_h:.1f} > client_h={client_h:.1f})")

        for j in range(i + 1, n):
            b2 = boxes[j]
            if b1.get("parent_id") != b2.get("parent_id"):
                continue
            id2 = str(b2.get("id", f"box_{j}"))
            x2, y2 = float(b2["x"]), float(b2["y"])
            w2, h2 = float(b2["w"]), float(b2["h"])
            ix = max(0.0, min(x1 + w1, x2 + w2) - max(x1, x2))
            iy = max(0.0, min(y1 + h1, y2 + h2) - max(y1, y2))
            inter = ix * iy
            union = max(1e-9, w1 * h1 + w2 * h2 - inter)
            iou = inter / union
            if iou > MAX_SIBLING_IOU_TOL:
                overlaps.append(f"{id1} overlaps {id2} (IoU={iou:.4f})")

    passed = len(overlaps) == 0 and len(clipped) == 0
    return {
        "gate": "D7_BoundingBox_ZeroOverlap_And_ZeroClipping_Probe",
        "passed": passed,
        "overlaps": overlaps,
        "clipped_elements": clipped,
        "redline_r2_triggered": not passed,
    }


def verify_canvas_whitespace_and_center_of_mass(
    boxes: Sequence[Dict[str, Any]],
    canvas_w: float = CANVAS_DEFAULT_WIDTH,
    canvas_h: float = CANVAS_DEFAULT_HEIGHT,
) -> Dict[str, Any]:
    """
    Gate D8 (Supermolecule 1): Verify slide active coverage ratio in [0.35, 0.80]
    and vertical center of mass in [0.35, 0.65] (rejecting top-cramped/bottom-empty slides).
    """
    if not boxes:
        return {
            "gate": "D8_Canvas_Whitespace_And_Vertical_CenterOfMass_Balance",
            "passed": False,
            "reason": "Empty slide with zero bounding boxes",
        }
    total_area = 0.0
    weighted_x = 0.0
    weighted_y = 0.0
    hollow_text_cards: List[str] = []
    for b in boxes:
        x, y = float(b["x"]), float(b["y"])
        w, h = float(b["w"]), float(b["h"])
        area = max(0.0, w * h)
        total_area += area
        weighted_x += area * (x + 0.5 * w)
        weighted_y += area * (y + 0.5 * h)
        if bool(b.get("is_text_card", False)) and h >= MIN_HOLLOW_CARD_CHECK_HEIGHT_PX:
            cid = str(b.get("id", "text_card"))
            if "inner_fill_ratio" in b and b["inner_fill_ratio"] is not None:
                fill_r = float(b["inner_fill_ratio"])
                if fill_r < MIN_TEXT_CARD_INNER_FILL_RATIO:
                    hollow_text_cards.append(
                        f"{cid} under-filled interior ({fill_r:.2f} < {MIN_TEXT_CARD_INNER_FILL_RATIO:.2f} for h={h:.0f}px)"
                    )
            if "max_child_gap_px" in b and b["max_child_gap_px"] is not None:
                gap_px = float(b["max_child_gap_px"])
                if gap_px > MAX_TEXT_CARD_INTERNAL_GAP_PX:
                    hollow_text_cards.append(
                        f"{cid} internal vertical gap {gap_px:.0f}px > {MAX_TEXT_CARD_INTERNAL_GAP_PX:.0f}px cap"
                    )

    canvas_area = max(1.0, canvas_w * canvas_h)
    coverage = total_area / canvas_area
    x_cm_norm = (weighted_x / max(1.0, total_area)) / canvas_w
    y_cm_norm = (weighted_y / max(1.0, total_area)) / canvas_h

    coverage_ok = MIN_COVERAGE_RATIO <= coverage <= MAX_COVERAGE_RATIO
    com_ok = (COM_MIN_RATIO <= x_cm_norm <= COM_MAX_RATIO) and (COM_MIN_RATIO <= y_cm_norm <= COM_MAX_RATIO)
    ballast_issues = audit_boxes_for_bottom_ballast_strip(boxes, canvas_w, canvas_h)
    passed = coverage_ok and com_ok and len(hollow_text_cards) == 0 and len(ballast_issues) == 0
    return {
        "gate": "D8_Canvas_Whitespace_And_Vertical_CenterOfMass_Balance",
        "passed": passed,
        "coverage_ratio": round(coverage, 4),
        "whitespace_ratio": round(1.0 - coverage, 4),
        "x_cm_norm": round(x_cm_norm, 4),
        "y_cm_norm": round(y_cm_norm, 4),
        "coverage_ok": coverage_ok,
        "center_of_mass_ok": com_ok,
        "hollow_text_cards": hollow_text_cards,
        "unanchored_bottom_ballast": ballast_issues,
    }


def verify_image_aspect_ratio_and_slot_utilization(
    placements: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Gate D9 (Rubric D1): Catch wide banner figures (`AR >= 1.85`, e.g. `fig1.jpg` 2.55:1)
    stuffed into narrow vertical split columns (`qwen-3.8` slides 8 & 11) or multi-row
    figures crushed into short `<480px` slots (`qwen-3.8` slides 9 & 13).
    """
    violations: List[str] = []
    for p in placements:
        fig_id = str(p.get("id", "fig"))
        img_w = float(p["img_w"])
        img_h = float(p["img_h"])
        slot_w = float(p["slot_w"])
        slot_h = float(p["slot_h"])
        panel_rows = _int_or(p, "panel_rows", 1)

        img_ar = img_w / max(1.0, img_h)
        slot_ar = slot_w / max(1.0, slot_h)
        scale = min(slot_w / max(1.0, img_w), slot_h / max(1.0, img_h))
        rendered_w = img_w * scale
        rendered_h = img_h * scale
        utilization = (rendered_w * rendered_h) / max(1.0, slot_w * slot_h)

        if img_ar >= WIDE_BANNER_AR_THRESHOLD and slot_ar < NARROW_SLOT_AR_LIMIT:
            violations.append(
                f"{fig_id}: wide banner (AR={img_ar:.2f}) placed in narrow slot (AR={slot_ar:.2f}), "
                f"utilization={utilization:.1%}"
            )
        elif utilization < MIN_SLOT_UTILIZATION_RATIO:
            violations.append(
                f"{fig_id}: low slot utilization {utilization:.1%} < {MIN_SLOT_UTILIZATION_RATIO:.0%} "
                f"(img AR={img_ar:.2f} vs slot AR={slot_ar:.2f})"
            )
        if panel_rows >= 2 and rendered_h < MIN_MULTIROW_SLOT_HEIGHT_PX:
            violations.append(
                f"{fig_id}: multi-row figure ({panel_rows} rows) crushed to height {rendered_h:.0f}px "
                f"< {MIN_MULTIROW_SLOT_HEIGHT_PX:.0f}px"
            )

    passed = len(violations) == 0
    return {
        "gate": "D9_Image_AspectRatio_Layout_Compatibility_Guard",
        "passed": passed,
        "violations": violations,
    }


def verify_subpanel_crop_purity(
    crop_specs: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Gate D10 (Rubric B2): Verify sub-panel decomposition (`<= 2` sub-panels per slide)
    and catch blind PDF cropping (`>18%` blank margin strip, black border rules, sliced
    edge text ink `>2.5%` along crop boundary, or neighbor-figure text bleed).
    """
    violations: List[str] = []
    for spec in crop_specs:
        fig_id = str(spec.get("id", "crop"))
        subpanels = _int_or(spec, "subpanel_count", 1)
        blank_margin_ratio = _num_or(spec, "blank_margin_ratio", 0.0)
        border_ink_ratio = _num_or(spec, "border_sliced_ink_ratio", 0.0)
        has_neighbor_bleed = bool(spec.get("has_neighbor_bleed", False))
        has_black_margin_line = bool(spec.get("has_black_margin_line", False))

        if "image_array" in spec and isinstance(spec["image_array"], np.ndarray):
            arr = np.asarray(spec["image_array"], dtype=np.float64)
            if arr.ndim == 3:
                arr = arr.mean(axis=2)
            is_ink = arr < CROP_INK_GRAY_THRESHOLD
            top_ink = float(np.mean(is_ink[:2, :]))
            bot_ink = float(np.mean(is_ink[-2:, :]))
            right_ink = float(np.mean(is_ink[:, -2:]))
            border_ink_ratio = max(border_ink_ratio, top_ink, bot_ink, right_ink)

            col_has_ink = np.mean(is_ink, axis=0) > CROP_COLUMN_INK_RATIO
            nonzero_cols = np.where(col_has_ink)[0]
            if len(nonzero_cols) > 0:
                left_blank = float(nonzero_cols[0]) / float(arr.shape[1])
                blank_margin_ratio = max(blank_margin_ratio, left_blank)

        if subpanels > MAX_SUBPANELS_PER_SLIDE:
            violations.append(
                f"{fig_id}: unsplit composite figure with {subpanels} sub-panels (> {MAX_SUBPANELS_PER_SLIDE})"
            )
        if blank_margin_ratio > MAX_BLANK_MARGIN_RATIO:
            violations.append(
                f"{fig_id}: excessive blank PDF margin strip {blank_margin_ratio:.1%} > {MAX_BLANK_MARGIN_RATIO:.0%}"
            )
        if border_ink_ratio > MAX_BORDER_SLICED_INK_RATIO:
            violations.append(
                f"{fig_id}: sliced title/axis text along crop boundary (ink={border_ink_ratio:.1%})"
            )
        if has_neighbor_bleed:
            violations.append(f"{fig_id}: neighbor figure text remnant bled into crop")
        if has_black_margin_line:
            violations.append(f"{fig_id}: residual black PDF margin line detected")

    passed = len(violations) == 0
    return {
        "gate": "D10_Subpanel_Crop_Purity_No_Margin_Or_SlicedText_Probe",
        "passed": passed,
        "violations": violations,
    }


def verify_figure_text_explicit_coupling(
    slides: Sequence[Dict[str, Any]],
    total_paper_figures_cited: int,
) -> Dict[str, Any]:
    """
    Gate D11 (Rubric B1, B3, B4 & Redline R3): Reject zero-figure decks (`grok-4.7`),
    verify cropped sub-panels match the sub-panels discussed in text (`qwen-3.8` slide 8),
    require explicit directional reading pointers (`astra-6` slide 8 / `sol-6.1`), and
    block fabricated/axis-missing/mispositioned data charts (`deepseek` slide 18).
    """
    issues: List[str] = []
    redline_r3_count = 0
    if total_paper_figures_cited <= 0:
        issues.append("Rubric B1 D-grade: zero original paper figures cited across the entire deck")

    directional_pattern = re.compile(
        r"(?:左图|右图|上图|下图|上排|下排|第一列|第二列|第三列|第四列|横轴|纵轴|实线|虚线|星形|色带|亮带|读图顺序|先看|再看)"
    )

    for idx, slide in enumerate(slides, start=1):
        cropped = set(slide.get("cropped_subpanels", []))
        discussed = set(slide.get("discussed_subpanels", []))
        text = str(slide.get("visible_text", ""))

        if discussed and not DiscussedSubpanelSubset(discussed, cropped):
            missing = sorted(discussed - cropped)
            issues.append(
                f"Slide {idx}: text discusses sub-panel(s) {missing} missing from cropped figure {sorted(cropped)}"
            )
        if cropped and len(cropped - discussed) >= 2:
            unexplained = sorted(cropped - discussed)
            issues.append(
                f"Slide {idx}: figure includes unexplained sub-panel(s) {unexplained} (text-figure disconnect)"
            )
        if cropped and not directional_pattern.search(text):
            issues.append(
                f"Slide {idx}: figure present {sorted(cropped)} but text lacks explicit directional reading cues"
            )

        chart = slide.get("chart_audit")
        if isinstance(chart, dict):
            if not bool(chart.get("has_x_axis", True)) or not bool(chart.get("has_y_axis", True)):
                issues.append(f"Slide {idx} (Redline R3): 2D data chart missing X or Y coordinate axis")
                redline_r3_count += 1
            if bool(chart.get("coordinates_misplaced", False)):
                issues.append(f"Slide {idx} (Redline R3): plotted data points misaligned with axis ticks")
                redline_r3_count += 1
            if bool(chart.get("missing_literature_benchmarks", False)):
                issues.append(f"Slide {idx} (Redline R3): benchmark chart omits literature reference points")
                redline_r3_count += 1

    passed = len(issues) == 0
    return {
        "gate": "D11_Figure_Text_Explicit_Referencing_Coupling_Guard",
        "passed": passed,
        "total_paper_figures_cited": total_paper_figures_cited,
        "redline_r3_count": redline_r3_count,
        "issues": issues,
    }


def DiscussedSubpanelSubset(discussed: set, cropped: set) -> bool:
    """Helper checking whether all discussed sub-panels are present in the cropped image."""
    return discussed.issubset(cropped)


def _relative_luminance(rgb: Tuple[int, int, int]) -> float:
    """Compute WCAG 2.1 relative luminance from 8-bit sRGB tuple."""
    channels = []
    for c in rgb:
        v = max(0.0, min(1.0, float(c) / RGB_CHANNEL_MAX))
        channels.append(v / SRGB_LINEAR_DIVISOR if v <= LEGACY_SRGB_LINEAR_CUTOFF else ((v + SRGB_OFFSET) / SRGB_SCALE) ** SRGB_GAMMA)
    return LUMINANCE_RED_WEIGHT * channels[0] + LUMINANCE_GREEN_WEIGHT * channels[1] + LUMINANCE_BLUE_WEIGHT * channels[2]


def verify_wcag_contrast_and_visual_restraint(
    color_pairs: Sequence[Dict[str, Any]],
    has_cyberpunk_neon_glow: bool = False,
    pptx_font_slots_uniform: bool = True,
) -> Dict[str, Any]:
    """
    Gate D12 (Rubric D2): Verify WCAG 2.1 contrast ratio >= 4.5 for body text (>= 3.0 for large
    titles), block garish cyberpunk neon glow abuse (`deepseek`), and verify 4-slot font purity.
    """
    low_contrast: List[str] = []
    for pair in color_pairs:
        label = str(pair.get("id", "text"))
        fg = tuple(pair.get("fg_rgb", (20, 20, 30)))
        bg = tuple(pair.get("bg_rgb", (255, 255, 255)))
        is_large = bool(pair.get("is_large_title", False))
        l1 = _relative_luminance((int(fg[0]), int(fg[1]), int(fg[2])))
        l2 = _relative_luminance((int(bg[0]), int(bg[1]), int(bg[2])))
        ratio = (max(l1, l2) + CONTRAST_LUMINANCE_OFFSET) / (min(l1, l2) + CONTRAST_LUMINANCE_OFFSET)
        threshold = WCAG_TITLE_CONTRAST_MIN if is_large else WCAG_BODY_CONTRAST_MIN
        if ratio < threshold:
            low_contrast.append(f"{label}: contrast {ratio:.2f}:1 < {threshold:.1f}:1")

    passed = (
        len(low_contrast) == 0
        and not has_cyberpunk_neon_glow
        and pptx_font_slots_uniform
    )
    return {
        "gate": "D12_WCAG_Contrast_And_Visual_Restraint_Probe",
        "passed": passed,
        "low_contrast_items": low_contrast,
        "has_cyberpunk_neon_glow": has_cyberpunk_neon_glow,
        "pptx_font_slots_uniform": pptx_font_slots_uniform,
    }


# ============================================================================
# Pillar III: Pedagogical Causal Chain, Interactive Physics & Storyboard Anchor
# ============================================================================

def verify_narrative_arc_and_foreshadowing(
    narrative_spec: Dict[str, Any],
    *,
    storyboard_slides: Optional[Sequence[Dict[str, Any]]] = None,
    domain_background_bridge: Optional[Dict[str, Any]] = None,
    html_text: str = "",
    universal_io_bus_capsule: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Gate D13 (Rubric A1, A2 & Supermolecule 2): Verify the 4-stage pedagogical narrative arc:
    (1) Macro industry/daily context & fundamental concept definition (synthesizing beyond-PDF
        domain background across the 4-Rung Zoom-In Funnel when raw PDFs omit context),
    (2) Degradation/bottleneck mechanism, (3) Prior Art routes & ceiling, (4) Core solution +
    foreshadowing/callback hooks, and zero clue-free blind guessing, Rung-1 formalism jumps, or
    premature paper-recipe trivia before foundational background onboarding.
    """
    issues: List[str] = []
    if not bool(narrative_spec.get("has_macro_background_and_core_def", False)):
        issues.append("Missing macro background & fundamental concept definition (e.g. what PHOLED is)")
    if not bool(narrative_spec.get("has_degradation_or_bottleneck_mechanism", False)):
        issues.append("Missing physical/chemical bottleneck mechanism before introducing solution")
    if not bool(narrative_spec.get("has_prior_art_and_ceiling", False)):
        issues.append("Missing Prior Art routes and shared ceiling slide (Rubric A2)")
    if bool(narrative_spec.get("has_clue_free_blind_guessing", False)):
        issues.append("Contains abrupt clue-free blind numerical guessing on early slide (Supermolecule 2)")
    if bool(narrative_spec.get("premature_paper_trivia_before_background", False)):
        issues.append(
            "Premature paper-recipe trivia asked before foundational background onboarding; "
            "must establish device/system working principle first"
        )

    bridge = domain_background_bridge
    if bridge is None and isinstance(narrative_spec.get("domain_background_bridge"), dict):
        bridge = narrative_spec.get("domain_background_bridge")
    require_bridge = bool(narrative_spec.get("require_beyond_pdf_background_bridge", False))
    is_full_paper = bool(narrative_spec.get("is_full_paper_deck", False))
    bg_report: Optional[Dict[str, Any]] = None
    if bridge is not None or require_bridge:
        bg_report = verify_domain_background_bridge_capsule(
            bridge,
            storyboard_slides=storyboard_slides,
            is_full_paper_deck=is_full_paper,
            universal_io_bus_capsule=universal_io_bus_capsule,
        )
        if not bg_report["passed"]:
            issues.extend(bg_report["issues"])
        if bridge is not None and html_text.strip():
            html_bg_rep = audit_slide_html_background_onboarding_fidelity(
                html_text,
                storyboard_slides=storyboard_slides,
                domain_background_bridge=bridge,
                universal_io_bus_capsule=universal_io_bus_capsule,
            )
            if not html_bg_rep["passed"]:
                issues.extend(html_bg_rep["issues"])

    has_foreshadowing = bool(narrative_spec.get("has_foreshadowing_and_callback", False))
    passed = len(issues) == 0
    out: Dict[str, Any] = {
        "gate": "D13_Narrative_Arc_Background_PriorArt_And_Foreshadowing_Guard",
        "passed": passed,
        "has_foreshadowing_and_callback": has_foreshadowing,
        "issues": issues,
    }
    if bg_report is not None:
        out["background_bridge_verified"] = bg_report["passed"]
        out["background_slide_count"] = bg_report["background_slide_count"]
    return out


def verify_causal_why_chain_and_tradeoffs(
    mechanism_spec: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Gate D14 (Rubric A3, A4, A6 & Redline R7): Verify that core mechanism slides explain the
    complete causal 'Why' chain (not bare conclusion arrows), include dedicated device/molecular
    structures, pair controlled variables with baseline disambiguation, and contain zero
    scientific/structural inaccuracies (`R7`).
    """
    issues: List[str] = []
    why_links = mechanism_spec.get("causal_why_links_explained", {})
    for link_name, explained in why_links.items():
        if not bool(explained):
            issues.append(f"Unexplained causal 'Why' link: {link_name}")

    if not bool(mechanism_spec.get("has_dedicated_device_or_assembly_slide", True)):
        issues.append("Missing dedicated device stack (C/H/F) or supramolecular assembly slide (A4)")
    if not bool(mechanism_spec.get("has_real_molecular_chemical_structures", True)):
        issues.append("Missing real molecular chemical structure diagrams (e.g., BPyTP2/18-crown-6, A4)")
    if not bool(mechanism_spec.get("has_controlled_pair_comparison_and_baseline_note", True)):
        issues.append("Missing controlled-variable pair comparison or baseline disambiguation (A6)")
    if not bool(mechanism_spec.get("has_multi_objective_tradeoff_explanation", True)):
        issues.append("Missing multi-objective trade-off explanation (e.g., why max PF != max EQE, A6)")

    factual_errors = list(mechanism_spec.get("scientific_or_structural_errors", []))
    for err in factual_errors:
        issues.append(f"Redline R7 scientific/structural error: {err}")

    passed = len(issues) == 0
    return {
        "gate": "D14_Causal_Why_Chain_And_Control_Pair_Tradeoff_Guard",
        "passed": passed,
        "redline_r7_count": len(factual_errors),
        "issues": issues,
    }


def verify_interactive_physics_and_animations(
    html_text: str,
    interaction_spec: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Gate D15 (Rubric E1, E2 & Supermolecule 5): Detect hollow `@keyframes` defined in `<style>`
    but never mounted in DOM/CSS (`gemini-3.8flash` slide 4), verify multi-variable physical
    formula coupling in interactive widgets, block reversed physical causality (`kimiK3` SHG),
    and check for interactive Quiz with explanatory feedback.
    """
    style_blocks = " ".join(re.findall(r"<style\b[^>]*>(.*?)</style>", html_text, flags=re.DOTALL | re.IGNORECASE))
    rest_html = re.sub(r"<style\b[^>]*>.*?</style>", " ", html_text, flags=re.DOTALL | re.IGNORECASE)
    declared_keyframes = set(re.findall(r"@keyframes\s+([a-zA-Z0-9_-]+)", style_blocks))

    unmounted_keyframes: List[str] = []
    for kf in sorted(declared_keyframes):
        mounted_in_style = len(re.findall(rf"\b{re.escape(kf)}\b", style_blocks)) >= 2
        mounted_in_dom = bool(re.search(rf"\b{re.escape(kf)}\b", rest_html))
        if not (mounted_in_style or mounted_in_dom):
            unmounted_keyframes.append(kf)

    issues: List[str] = []
    if unmounted_keyframes:
        issues.append(f"Hollow unmounted CSS @keyframes declared but never used: {unmounted_keyframes}")
    if not bool(interaction_spec.get("has_coupled_physics_formula_widget", False)):
        issues.append("Missing interactive widget with coupled physical formula response (E1)")
    if bool(interaction_spec.get("has_reversed_or_broken_physics_animation", False)):
        issues.append("Animation/widget demonstrates reversed or broken physical process (Supermolecule 5)")
    if not bool(interaction_spec.get("has_interactive_quiz_with_explanation", False)):
        issues.append("Missing end-of-deck interactive self-test Quiz with physical explanation (E2)")
    choreo_motion = audit_interactive_simultaneous_visibility_and_zero_deco_motion(html_text, interaction_spec)
    issues.extend(choreo_motion["simultaneous_visibility_issues"])
    issues.extend(choreo_motion["decorative_motion_issues"])

    passed = len(issues) == 0
    return {
        "gate": "D15_Interactive_Widget_Physics_Linkage_And_Anti_Hollow_Animation_Guard",
        "passed": passed,
        "declared_keyframes": sorted(declared_keyframes),
        "unmounted_keyframes": unmounted_keyframes,
        "simultaneous_visibility_issues": choreo_motion["simultaneous_visibility_issues"],
        "decorative_motion_issues": choreo_motion["decorative_motion_issues"],
        "issues": issues,
    }


def verify_tdd_station_capsule_completeness(
    tdd_station_capsule: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Verify Tutor-Driven Design (TDD-Slide) 1-Station-to-1-Slide Cognitive Capsule completeness:
    Ensures the slide was crystallized from an authentic Tutor Station dialogue (`station_id`),
    unpacking `core_blindspot_or_conflict` (POE/Socratic bottleneck), `wittgenstein_ladder`
    (Bridge -> Deconstruct -> Replace), `human_orthogonal_insight` (delta_q orthogonal to b_AI),
    `visual_modality` (strictly V2 or V3, never V0 pure text), and `hidden_teleprompter_qa`.
    """
    issues: List[str] = []
    if not isinstance(tdd_station_capsule, dict) or not tdd_station_capsule:
        return {
            "passed": False,
            "issues": ["Missing tdd_station_capsule (Tutor Station-to-Slide TDD dialogue not recorded)"],
        }

    station_id = str(tdd_station_capsule.get("station_id", "")).strip()
    conflict = str(tdd_station_capsule.get("core_blindspot_or_conflict", "")).strip()
    human_probe = str(tdd_station_capsule.get("human_orthogonal_insight", "")).strip()
    modality = str(tdd_station_capsule.get("visual_modality", "")).strip().upper()
    teleprompter_qa = str(tdd_station_capsule.get("hidden_teleprompter_qa", "")).strip()

    if len(station_id) < 2:
        issues.append("TDD capsule missing valid station_id (e.g. 'Station_1.1')")
    if len(conflict) < 8:
        issues.append("TDD capsule missing core_blindspot_or_conflict (Socratic/POE bottleneck)")
    ladder_res = verify_wittgenstein_ladder_structure(tdd_station_capsule.get("wittgenstein_ladder"))
    if not ladder_res["passed"]:
        issues.extend(ladder_res["issues"])
    anatomy_res = verify_seven_element_anatomy(
        tdd_station_capsule.get("seven_element_anatomy"),
        require_anatomy=bool(tdd_station_capsule.get("require_seven_element_anatomy", False)),
    )
    if not anatomy_res["passed"]:
        issues.extend(anatomy_res["issues"])
    miss_res = verify_tdd_teach_on_miss_closure(tdd_station_capsule)
    if not miss_res["passed"]:
        issues.extend(miss_res["issues"])
    if len(human_probe) < 6:
        issues.append("TDD capsule missing human_orthogonal_insight (delta_q orthogonal probe / direction)")
    if not (modality.startswith("V2") or modality.startswith("V3")):
        issues.append(
            f"TDD capsule visual_modality='{modality}' must be V2 (diagram/paper figure) or V3 (interactive physics widget); V0/V1 forbidden"
        )
    if len(teleprompter_qa) < 8:
        issues.append("TDD capsule missing hidden_teleprompter_qa (distilled speaker notes & Q&A defense)")
    if bool(tdd_station_capsule.get("is_background_station", False)):
        bg_syn = str(tdd_station_capsule.get("beyond_pdf_background_synthesis", "")).strip()
        if len(bg_syn) < MIN_BRIEFING_ANCHOR_CHARS:
            issues.append(
                "TDD background station missing beyond_pdf_background_synthesis "
                "(must actively synthesize world-knowledge background omitted by the raw PDF)"
            )

    return {
        "passed": len(issues) == 0,
        "station_id": station_id,
        "visual_modality": modality,
        "issues": issues,
    }


VALID_GRILL_ARCHETYPES = {
    "FOUNDATION_INTUITION_BUILD",
    "PARADOX_BOTTLENECK",
    "KNOB_TURNING_PREDICTION",
    "TRADEOFF_BREAKDOWN",
    "ISOMORPHIC_REGRILL",
}
RUBBER_STAMP_REGRILL_RE = re.compile(
    r"(?:听懂了吗|明白了吗|清楚了吗|懂了吧|听明白了吗|do you understand)",
    re.IGNORECASE,
)


def verify_grill_station_capsule_completeness(
    gdd_grill_capsule: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Verify Dual-Stage Grill-Driven Design (GDD / 以考代建) 1-Station-to-1-Slide Capsule completeness:
    Stage 1 (Mechanism Grill):
      - `question_archetype` in `VALID_GRILL_ARCHETYPES` (4-Archetype Grill Ladder);
      - `grill_question`: 3-part anchored prompt (Given Anchor + Paradox/Conflict + Razor Question);
      - `user_response_state` in `{'ANSWERED_DIRECTLY', 'TAUGHT_ON_MISS_AND_REGRILLED'}`;
      - `teaching_and_regrill_closure`: Teach-on-Miss + Isomorphic Re-Grill verification
        (strictly forbids rubber-stamp questions like '听懂了吗/明白了吗').
    Stage 2 (Bridge to PPT Creation & Slide Design MCQ):
      - `bottleneck_to_slide_mapping`: explicit mapping from the grilled cognitive bottleneck
        to the slide's headline assertion and visual centerpiece;
      - `slide_design_mcq`: structured multiple-choice design question (`design_question`,
        `options` >= 2 concrete visual/layout choices, and `selected_option` chosen by the user);
      - `visual_modality` (`V2/V3`) and `hidden_teleprompter_qa`.
    """
    issues: List[str] = []
    if not isinstance(gdd_grill_capsule, dict) or not gdd_grill_capsule:
        return {
            "passed": False,
            "issues": ["Missing gdd_grill_capsule (Grill-Driven Design station quiz/re-grill not recorded)"],
        }

    station_id = str(gdd_grill_capsule.get("station_id", "")).strip()
    archetype = str(gdd_grill_capsule.get("question_archetype", "")).strip().upper()
    grill_q = str(gdd_grill_capsule.get("grill_question", "")).strip()
    resp_state = str(gdd_grill_capsule.get("user_response_state", "")).strip().upper()
    closure = str(gdd_grill_capsule.get("teaching_and_regrill_closure", "")).strip()
    mapping = str(gdd_grill_capsule.get("bottleneck_to_slide_mapping", "")).strip()
    design_mcq = gdd_grill_capsule.get("slide_design_mcq")
    modality = str(gdd_grill_capsule.get("visual_modality", "")).strip().upper()
    teleprompter_qa = str(gdd_grill_capsule.get("hidden_teleprompter_qa", "")).strip()

    valid_states = {"ANSWERED_DIRECTLY", "TAUGHT_ON_MISS_AND_REGRILLED"}
    if len(station_id) < 2:
        issues.append("GDD capsule missing valid station_id (e.g. 'Station_1.1')")
    if archetype not in VALID_GRILL_ARCHETYPES:
        issues.append(
            f"GDD capsule question_archetype='{archetype}' must be in {sorted(VALID_GRILL_ARCHETYPES)}"
        )
    if len(grill_q) < 15:
        issues.append("GDD capsule missing 3-part anchored grill_question (Anchor + Conflict + Razor Question)")
    if resp_state not in valid_states:
        issues.append(
            f"GDD capsule user_response_state='{resp_state}' must be in {sorted(valid_states)}"
        )
    if len(closure) < 12:
        issues.append(
            "GDD capsule missing teaching_and_regrill_closure (teach-on-miss explanation & follow-up isomorphic re-grill)"
        )
    elif RUBBER_STAMP_REGRILL_RE.search(closure):
        issues.append(
            "GDD capsule rubber-stamp re-grill violation: never ask '听懂了吗/明白了吗'; must verify with an isomorphic re-grill question"
        )
    if len(mapping) < 10:
        issues.append(
            "GDD capsule missing bottleneck_to_slide_mapping (how the grilled bottleneck maps to this slide's visual centerpiece)"
        )
    if not isinstance(design_mcq, dict):
        issues.append("GDD capsule missing slide_design_mcq (must ask user a multiple-choice question on how to design the slide)")
    else:
        dq = str(design_mcq.get("design_question", "")).strip()
        opts = design_mcq.get("options", [])
        sel = str(design_mcq.get("selected_option", "")).strip()
        if len(dq) < 8:
            issues.append("GDD slide_design_mcq missing design_question")
        if not isinstance(opts, list) or len(opts) < 2:
            issues.append("GDD slide_design_mcq must provide >=2 concrete layout/visual options (A/B/C)")
        if len(sel) < 1:
            issues.append("GDD slide_design_mcq missing selected_option (user's chosen slide design option)")
    if not (modality.startswith("V2") or modality.startswith("V3")):
        issues.append(
            f"GDD capsule visual_modality='{modality}' must be V2 or V3 (V0/V1 forbidden)"
        )
    if len(teleprompter_qa) < 8:
        issues.append("GDD capsule missing hidden_teleprompter_qa (distilled grill Q&A defense)")
    needs_briefing = (
        archetype == "FOUNDATION_INTUITION_BUILD"
        or bool(gdd_grill_capsule.get("requires_beyond_pdf_background", False))
    )
    if needs_briefing:
        briefing = str(gdd_grill_capsule.get("background_briefing_anchor", "")).strip()
        if len(briefing) < MIN_BRIEFING_ANCHOR_CHARS:
            issues.append(
                "GDD capsule missing background_briefing_anchor: never grill in a vacuum; "
                "must first supply self-contained beyond-PDF background & plain-language concept briefing"
            )
    grill_meta_hits = scan_framework_meta_jargon(grill_q)
    if grill_meta_hits:
        issues.append(
            f"GDD grill_question leaks internal AWF framework codewords {grill_meta_hits}; use plain human language"
        )

    return {
        "passed": len(issues) == 0,
        "station_id": station_id,
        "question_archetype": archetype,
        "user_response_state": resp_state,
        "visual_modality": modality,
        "issues": issues,
    }


def verify_dual_evolution_feedback_receipt(
    feedback_receipt: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Verify Autonomous Draft + Post-Review Dual-Evolution (`AUTONOMOUS_DUAL_EVOLVE`) receipt:
    When the agent builds the deck head-down (`1-Slide-Per-Step`) and the human reviews it
    afterward, any human critique must produce a verified dual-evolution receipt covering:
    (1) patching & re-verifying the affected slide(s) in the PPT itself (`affected_slides_patched`), and
    (2) explicitly auditing/upgrading `AWF HTML-PPT` / `AWF DesignAG` (`is_generalizable_to_awf`,
        `target_gate_or_rule_id`, `negative_canary_fixture`) when the feedback represents a reusable rule.
    """
    issues: List[str] = []
    if not isinstance(feedback_receipt, dict) or not feedback_receipt:
        return {
            "passed": False,
            "issues": ["Missing dual_evolution_feedback_receipt for post-review dual upgrade"],
        }

    summary = str(feedback_receipt.get("human_feedback_summary", "")).strip()
    patched = feedback_receipt.get("affected_slides_patched", [])
    generalizable = feedback_receipt.get("is_generalizable_to_awf")
    gate_id = str(feedback_receipt.get("target_gate_or_rule_id", "")).strip()
    canary = str(feedback_receipt.get("negative_canary_fixture", "")).strip()
    rationale = str(feedback_receipt.get("non_generalizable_rationale", "")).strip()

    if len(summary) < 6:
        issues.append("Dual-evolution receipt missing human_feedback_summary")
    if not isinstance(patched, list) or len(patched) == 0:
        issues.append("Dual-evolution receipt must list >=1 re-audited slide in affected_slides_patched")
    if not isinstance(generalizable, bool):
        issues.append("Dual-evolution receipt must explicitly set boolean is_generalizable_to_awf")
    elif generalizable:
        if len(gate_id) < 2:
            issues.append("Generalizable feedback must specify target_gate_or_rule_id for AWF HTML-PPT / DesignAG upgrade")
        if len(canary) < 6:
            issues.append("Generalizable feedback must record negative_canary_fixture for AWF regression self-test")
    else:
        if len(rationale) < 6:
            issues.append("When is_generalizable_to_awf=False, must provide non_generalizable_rationale")

    return {
        "passed": len(issues) == 0,
        "affected_slides_patched": patched,
        "is_generalizable_to_awf": bool(generalizable),
        "target_gate_or_rule_id": gate_id,
        "issues": issues,
    }


def verify_global_deck_blueprint_capsule(
    global_deck_blueprint: Optional[Dict[str, Any]],
    expected_storyboard_count: int = 0,
) -> Dict[str, Any]:
    """
    Verify Stage 0 Macro-GDD Global Deck Blueprint Capsule (`global_deck_blueprint`) with
    Content & Logical Flow Spine (`logical_flow_mcq`), Pure Logic- & Need-Driven Slide Count
    (`slide_count_policy: "UNBOUNDED_FLOW_DRIVEN"`, unconditionally rejecting `total_slides_mcq`
    and fixed/bounded page totals), and JIT V3 Discovery:
    1. `macro_thesis_probe`: `executive_core_conflict` + `human_baseline_alignment`;
    2. `logical_flow_mcq` (Optional/Recommended primary spine): `options`, `selected_option`, and
       `logical_flow_spine` (ordered logical steps/modules that drive slide creation naturally);
    3. `emphasis_allocation_mcq`: `options`, `selected_option`, and reader-intent / JIT focus policy;
    4. Unconditional Zero Slide-Count MCQ Law (`verify_logic_driven_slide_count_policy`): `total_slides_mcq`
       and pre-locked `planned_total_slides` / `elastic_slide_range` are rejected unconditionally;
    5. `v3_animation_budget_mcq`: `v3_discovery_policy` in `{"JIT_DURING_QA", "HYBRID_SEED_PLUS_JIT", "UPFRONT_LOCKED"}`.
    """
    issues: List[str] = []
    if not isinstance(global_deck_blueprint, dict) or not global_deck_blueprint:
        return {
            "passed": False,
            "issues": ["Missing global_deck_blueprint (Stage 0 Macro-GDD global deck decisions not recorded)"],
        }

    probe = global_deck_blueprint.get("macro_thesis_probe")
    if not isinstance(probe, dict):
        issues.append("Global blueprint missing macro_thesis_probe")
    else:
        conflict = str(probe.get("executive_core_conflict", "")).strip()
        align = str(probe.get("human_baseline_alignment", "")).strip()
        if len(conflict) < 12:
            issues.append("macro_thesis_probe missing executive_core_conflict (bird's-eye core conflict synthesis)")
        if len(align) < 8:
            issues.append("macro_thesis_probe missing human_baseline_alignment")

    flow_mcq = global_deck_blueprint.get("logical_flow_mcq")
    flow_spine: List[str] = []
    if isinstance(flow_mcq, dict):
        f_opts = flow_mcq.get("options", [])
        f_sel = str(flow_mcq.get("selected_option", "")).strip()
        raw_spine = flow_mcq.get("logical_flow_spine", [])
        if isinstance(raw_spine, list):
            flow_spine = [str(s).strip() for s in raw_spine if str(s).strip()]
        if not isinstance(f_opts, list) or len(f_opts) < 2 or not f_sel:
            issues.append("logical_flow_mcq must provide >=2 options and a selected_option")
        if len(flow_spine) < 2:
            issues.append("logical_flow_mcq must define >=2 ordered modules in logical_flow_spine")

    revisions = global_deck_blueprint.get("storyboard_revisions", [])
    has_revisions = isinstance(revisions, list) and len(revisions) > 0
    probe_unread = probe.get("user_has_read_pdf") if isinstance(probe, dict) else None

    emp_mcq = global_deck_blueprint.get("emphasis_allocation_mcq")
    emp_unread = emp_mcq.get("user_has_read_pdf") if isinstance(emp_mcq, dict) else None
    is_unread_pdf = (probe_unread is False) or (emp_unread is False)

    slide_count_eval = verify_logic_driven_slide_count_policy(
        global_deck_blueprint,
        expected_storyboard_count=expected_storyboard_count,
        has_revisions=has_revisions,
        is_unread_pdf=is_unread_pdf,
    )
    slide_count_policy = str(slide_count_eval["slide_count_policy"])
    planned_total = int(slide_count_eval["planned_total_slides"])
    min_slides_floor = int(slide_count_eval["min_slides_floor"])
    max_slides_ceiling = int(slide_count_eval["max_slides_ceiling"])
    slide_count_mcq_eliminated = bool(slide_count_eval["slide_count_mcq_eliminated"])
    issues.extend(slide_count_eval["issues"])

    focus_mods: List[str] = []
    emphasis_policy = EMPHASIS_POLICY_UPFRONT
    ai_value_triage_verified = False
    if not isinstance(emp_mcq, dict):
        issues.append("Global blueprint missing emphasis_allocation_mcq (which aspects to emphasize)")
    else:
        opts = emp_mcq.get("options", [])
        sel = str(emp_mcq.get("selected_option", "")).strip()
        if not isinstance(opts, list) or len(opts) < 2 or not sel:
            issues.append("emphasis_allocation_mcq must provide >=2 options and a selected_option")
        emp_align = verify_unread_pdf_emphasis_alignment(
            emp_mcq,
            global_triage=global_deck_blueprint.get("ai_value_triage"),
            probe_unread=probe_unread,
        )
        emphasis_policy = str(emp_align["emphasis_policy"])
        ai_value_triage_verified = bool(emp_align["ai_value_triage_verified"])
        focus_mods = list(emp_align["effective_focus_modules"])
        issues.extend(emp_align["issues"])

    anim_mcq = global_deck_blueprint.get("v3_animation_budget_mcq")
    v3_indices: List[int] = []
    v3_policy = "UPFRONT_LOCKED"
    min_v3_quota = 1
    if not isinstance(anim_mcq, dict):
        issues.append("Global blueprint missing v3_animation_budget_mcq (V3 animation seeds or JIT discovery policy)")
    else:
        opts = anim_mcq.get("options", [])
        sel = str(anim_mcq.get("selected_option", "")).strip()
        v3_policy = str(anim_mcq.get("v3_discovery_policy", "UPFRONT_LOCKED")).strip().upper()
        min_v3_quota = _int_or(anim_mcq, "min_v3_slides_quota", 1)
        raw_idx = anim_mcq.get("v3_designated_slide_indices", [])
        if isinstance(raw_idx, list):
            v3_indices = [int(i) for i in raw_idx if isinstance(i, (int, float)) and int(i) >= 1]
        if not isinstance(opts, list) or len(opts) < 2 or not sel:
            issues.append("v3_animation_budget_mcq must provide >=2 options and a selected_option")
        if v3_policy in {"HYBRID_SEED_PLUS_JIT", "JIT_DURING_QA"}:
            if min_v3_quota < 1:
                issues.append("v3_animation_budget_mcq with JIT discovery must set min_v3_slides_quota >= 1")
        elif len(v3_indices) < 1:
            issues.append(
                "v3_animation_budget_mcq must designate >=1 slide index in v3_designated_slide_indices "
                "or set v3_discovery_policy to 'JIT_DURING_QA' / 'HYBRID_SEED_PLUS_JIT' with min_v3_slides_quota >= 1"
            )

    return {
        "passed": len(issues) == 0,
        "slide_count_policy": slide_count_policy,
        "slide_count_mcq_eliminated": slide_count_mcq_eliminated,
        "logical_flow_spine": flow_spine or focus_mods,
        "planned_total_slides": planned_total or expected_storyboard_count,
        "elastic_slide_range": [min_slides_floor, max_slides_ceiling] if max_slides_ceiling >= 1 else [],
        "emphasis_policy": emphasis_policy,
        "ai_value_triage_verified": ai_value_triage_verified,
        "heavy_focus_modules": focus_mods,
        "v3_discovery_policy": v3_policy,
        "min_v3_slides_quota": max(min_v3_quota, len(v3_indices)),
        "v3_designated_slide_indices": v3_indices,
        "issues": issues,
    }


def verify_onion_peeling_capsule(
    onion_capsule: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Verify Hierarchical Onion Peeling Capsule (`onion_peeling_capsule` — 分级洋葱剥皮流程):
    1. Layer 0 (`layer0_macro_frame` — 最粗的全局主干框架):
       - `core_thesis`: bird's-eye core conflict synthesis;
       - `macro_trunks_mcq`: `options` (>=2), `selected_option`, and `macro_trunks` (>=2 coarse trunks);
    2. Layer 1..K (`peeled_trunks` — 进入某一个主干后确定的主干内细分框架):
       - Each peeled trunk references a valid `trunk_id`, includes `trunk_subframe_mcq` (`options` >=2,
         `selected_option`), and defines >=1 `sub_nodes` (`LEAF_SLIDE` or recursive `SUB_BRANCH`);
       - Enforces sequential 1-hop trunk peeling (`Trunk_{m+1}` cannot be peeled while `Trunk_m` is `UNPEELED`);
       - When `user_has_read_pdf` is False (or `requires_context_preview` is True), requires a plain-language
         `trunk_context_preview` before asking `trunk_subframe_mcq`.
    """
    issues: List[str] = []
    if not isinstance(onion_capsule, dict) or not onion_capsule:
        return {"passed": False, "issues": ["Missing onion_peeling_capsule"]}

    onion_unread = onion_capsule.get("user_has_read_pdf") is False
    layer0 = onion_capsule.get("layer0_macro_frame")
    trunk_order: List[str] = []
    trunk_status_map: Dict[str, str] = {}
    if not isinstance(layer0, dict):
        issues.append("Onion capsule missing layer0_macro_frame (coarsest outer framework)")
    else:
        thesis = str(layer0.get("core_thesis", "")).strip()
        if len(thesis) < 10:
            issues.append("layer0_macro_frame missing core_thesis")
        mcq0 = layer0.get("macro_trunks_mcq")
        if not isinstance(mcq0, dict):
            issues.append("layer0_macro_frame missing macro_trunks_mcq")
        else:
            opts = mcq0.get("options", [])
            sel = str(mcq0.get("selected_option", "")).strip()
            trunks = mcq0.get("macro_trunks", [])
            if not isinstance(opts, list) or len(opts) < 2 or not sel:
                issues.append("macro_trunks_mcq must provide >=2 options and a selected_option")
            if not isinstance(trunks, list) or len(trunks) < 2:
                issues.append("macro_trunks_mcq must define >=2 coarse macro_trunks")
            else:
                for t in trunks:
                    if isinstance(t, dict) and str(t.get("trunk_id", "")).strip():
                        tid = str(t["trunk_id"]).strip()
                        trunk_order.append(tid)
                        trunk_status_map[tid] = str(t.get("status", "UNPEELED")).strip().upper()

    peeled_list = onion_capsule.get("peeled_trunks", [])
    if not isinstance(peeled_list, list):
        issues.append("peeled_trunks must be a list")
    else:
        for pt in peeled_list:
            if not isinstance(pt, dict):
                continue
            tid = str(pt.get("trunk_id", "")).strip()
            if tid not in trunk_status_map:
                issues.append(f"Peeled trunk '{tid}' not found in layer0 macro_trunks")
            else:
                idx = trunk_order.index(tid)
                if idx > 0 and trunk_status_map.get(trunk_order[idx - 1]) == "UNPEELED":
                    issues.append(
                        f"Onion 1-hop trunk order violation: cannot peel '{tid}' while previous trunk '{trunk_order[idx - 1]}' is still UNPEELED"
                    )
            req_prev = onion_unread or bool(pt.get("requires_context_preview", False))
            issues.extend(verify_onion_trunk_context_preview(pt, req_prev))
            sub_mcq = pt.get("trunk_subframe_mcq")
            if not isinstance(sub_mcq, dict):
                issues.append(f"Peeled trunk '{tid}' missing trunk_subframe_mcq (sub-framework decision inside trunk)")
            else:
                s_opts = sub_mcq.get("options", [])
                s_sel = str(sub_mcq.get("selected_option", "")).strip()
                nodes = sub_mcq.get("sub_nodes", [])
                if not isinstance(s_opts, list) or len(s_opts) < 2 or not s_sel:
                    issues.append(f"trunk_subframe_mcq for '{tid}' must have >=2 options and a selected_option")
                if not isinstance(nodes, list) or len(nodes) < 1:
                    issues.append(f"trunk_subframe_mcq for '{tid}' must define >=1 sub_nodes")

    return {
        "passed": len(issues) == 0,
        "macro_trunk_count": len(trunk_order),
        "peeled_trunk_count": len(peeled_list) if isinstance(peeled_list, list) else 0,
        "issues": issues,
    }


def verify_universal_io_onion_bus_capsule(
    io_bus_capsule: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Verify Universal Input-Understanding-Output Onion Control Bus Capsule (`universal_io_bus_capsule`):
    Unifies:
    1. Role 1 (`evidence_ingest_ledger` — 输入证据与文献蒸馏账本官 `EvidenceIngest`):
       - Non-empty list of anchored facts (`claim_id`, `quantitative_value`, `source_artifact_or_figure_ref`)
         extracted from PDF literature (`pdf-document-stack`/`ablesci`), experimental tables, or calculation logs;
    2. Role 2 (`devil_advocate_review` — 魔鬼审稿人与答辩评委官 `DevilReviewer`):
       - `alternative_hypothesis_challenge`: skeptical peer-reviewer alternative hypothesis attack;
       - `control_evidence_rebuttal`: concrete negative control or ablation evidence ruling out the alternative;
    3. Role 3 (`cross_artifact_targets` — 跨载体同源总调度官 `OmniArtifactHub`):
       - Non-empty subset of `{"HTML_PPT", "SCI_WORD", "FIG_PPTX"}` (driving `AWF HTML-PPT`, `AWF SciWord`,
         and `AWF FigPPT / SciFig` from the same shared Onion tree at 1-Unit-Per-Step granularity).
    """
    issues: List[str] = []
    if not isinstance(io_bus_capsule, dict) or not io_bus_capsule:
        return {"passed": False, "issues": ["Missing universal_io_bus_capsule"]}

    ledger = io_bus_capsule.get("evidence_ingest_ledger")
    if not isinstance(ledger, list) or len(ledger) < 1:
        issues.append("universal_io_bus_capsule missing evidence_ingest_ledger (Role: EvidenceIngest)")
    else:
        for idx, item in enumerate(ledger, start=1):
            if not isinstance(item, dict):
                issues.append(f"evidence_ingest_ledger[{idx}] must be a dict")
                continue
            cid = str(item.get("claim_id", "")).strip()
            qval = str(item.get("quantitative_value", "")).strip()
            sref = str(item.get("source_artifact_or_figure_ref", "")).strip()
            if not cid or not qval or len(sref) < 3:
                issues.append(
                    f"evidence_ingest_ledger[{idx}] must bind claim_id, quantitative_value, and source_artifact_or_figure_ref"
                )

    devil = io_bus_capsule.get("devil_advocate_review") or io_bus_capsule.get("devil_reviewer_capsule")
    if not isinstance(devil, dict):
        issues.append("universal_io_bus_capsule missing devil_advocate_review (Role: DevilReviewer)")
    else:
        alt = str(devil.get("alternative_hypothesis_challenge", "")).strip()
        reb = str(devil.get("control_evidence_rebuttal", "")).strip()
        if len(alt) < 10:
            issues.append("devil_advocate_review missing alternative_hypothesis_challenge")
        if len(reb) < 10:
            issues.append("devil_advocate_review missing control_evidence_rebuttal")

    raw_targets = io_bus_capsule.get("cross_artifact_targets") or io_bus_capsule.get("output_artifact_targets") or []
    valid_targets = {"HTML_PPT", "SCI_WORD", "FIG_PPTX"}
    targets: List[str] = []
    if isinstance(raw_targets, list):
        targets = [str(t).strip().upper() for t in raw_targets if str(t).strip().upper() in valid_targets]
    if len(targets) < 1:
        issues.append(
            "universal_io_bus_capsule must specify >=1 cross_artifact_targets in {'HTML_PPT', 'SCI_WORD', 'FIG_PPTX'}"
        )

    bg_ledger = io_bus_capsule.get("domain_background_ledger")
    if bg_ledger is not None or bool(io_bus_capsule.get("require_domain_background_ledger", False)):
        issues.extend(verify_domain_background_ledger(bg_ledger))

    lossless_ledger = io_bus_capsule.get("lossless_split_and_popover_ledger")
    if lossless_ledger is not None or bool(io_bus_capsule.get("require_lossless_popover_ledger", False)):
        issues.extend(
            verify_lossless_popover_and_split_ledger(
                lossless_ledger,
                require_ledger=bool(io_bus_capsule.get("require_lossless_popover_ledger", False)),
            )["issues"]
        )

    return {
        "passed": len(issues) == 0,
        "evidence_entry_count": len(ledger) if isinstance(ledger, list) else 0,
        "domain_background_entry_count": len(bg_ledger) if isinstance(bg_ledger, list) else 0,
        "cross_artifact_targets": targets,
        "issues": issues,
    }


def _collect_d16_capsule_issues(
    storyboard_slides: Sequence[Dict[str, Any]],
    tdd_mode: bool,
    tdd_station_capsule: Optional[Dict[str, Any]],
    grill_mode: bool,
    gdd_grill_capsule: Optional[Dict[str, Any]],
    dual_evolution_receipt: Optional[Dict[str, Any]],
    global_deck_blueprint: Optional[Dict[str, Any]],
    onion_peeling_capsule: Optional[Dict[str, Any]],
    universal_io_bus_capsule: Optional[Dict[str, Any]],
    require_intra_slide_semantic_tree: bool,
    lossless_split_and_popover_ledger: Optional[Dict[str, Any]] = None,
) -> List[str]:
    issues: List[str] = []
    if global_deck_blueprint is not None:
        gb_res = verify_global_deck_blueprint_capsule(global_deck_blueprint, len(storyboard_slides))
        issues.extend(gb_res["issues"])
    if onion_peeling_capsule is not None:
        issues.extend(verify_onion_peeling_capsule(onion_peeling_capsule)["issues"])
    if universal_io_bus_capsule is not None:
        issues.extend(verify_universal_io_onion_bus_capsule(universal_io_bus_capsule)["issues"])
    if lossless_split_and_popover_ledger is not None:
        issues.extend(
            verify_lossless_popover_and_split_ledger(lossless_split_and_popover_ledger, storyboard_slides)["issues"]
        )
    if tdd_mode or tdd_station_capsule is not None:
        issues.extend(verify_tdd_station_capsule_completeness(tdd_station_capsule)["issues"])
    if grill_mode or gdd_grill_capsule is not None:
        issues.extend(verify_grill_station_capsule_completeness(gdd_grill_capsule)["issues"])
    if dual_evolution_receipt is not None:
        issues.extend(verify_dual_evolution_feedback_receipt(dual_evolution_receipt)["issues"])
    sem_res = verify_intra_slide_semantic_trees(
        storyboard_slides, require_all_slides=require_intra_slide_semantic_tree
    )
    issues.extend(sem_res["issues"])
    return issues


def verify_storyboard_microstep_and_layout_diversity(
    storyboard_slides: Sequence[Dict[str, Any]],
    max_slides_generated_per_step: int = 1,
    unverified_slide_hop_distance: int = 1,
    tdd_mode: bool = False,
    tdd_station_capsule: Optional[Dict[str, Any]] = None,
    grill_mode: bool = False,
    gdd_grill_capsule: Optional[Dict[str, Any]] = None,
    dual_evolution_receipt: Optional[Dict[str, Any]] = None,
    global_deck_blueprint: Optional[Dict[str, Any]] = None,
    onion_peeling_capsule: Optional[Dict[str, Any]] = None,
    universal_io_bus_capsule: Optional[Dict[str, Any]] = None,
    require_intra_slide_semantic_tree: bool = False,
    lossless_split_and_popover_ledger: Optional[Dict[str, Any]] = None,
    html_text: str = "",
) -> Dict[str, Any]:
    """
    Gate D16 (Design-Layer G6o + Tri-Mode Macro-to-Micro Execution + Intra-Slide Semantic Tree Anchor):
    Enforce pre-generation `SlideStoryboardManifest`, Intra-Slide Semantic Tree (`intra_slide_semantic_tree`),
    Stage 0 `global_deck_blueprint`, strictly 1-Slide-Per-Step micro-step generation
    (`max_slides_generated_per_step <= 1`), 1-hop topological slide lock (`unverified_slide_hop_distance == 1`),
    and Tri-Mode integrity (`TDD`, `GRILL`, `AUTONOMOUS_DUAL_EVOLVE`).
    """
    issues: List[str] = []
    if not storyboard_slides:
        return {
            "gate": "D16_Slide_Storyboard_MicroStep_And_Layout_Diversity_Anchor",
            "passed": False,
            "issues": ["Missing SlideStoryboardManifest"],
        }
    if max_slides_generated_per_step > MAX_MICROSTEP_BATCH_SLIDES or max_slides_generated_per_step < 1:
        issues.append(
            f"Single-slide micro-step violation: generated {max_slides_generated_per_step} slides in one step "
            f"(strictly <= {MAX_MICROSTEP_BATCH_SLIDES} slide/step allowed)"
        )
    if unverified_slide_hop_distance != 1:
        issues.append(
            f"Topological 1-hop slide lock violation: unverified_slide_hop_distance={unverified_slide_hop_distance} != 1 "
            "(previous slide must hold a PASS receipt in slide_manifest.json before generating next slide)"
        )
    issues.extend(
        _collect_d16_capsule_issues(
            storyboard_slides,
            tdd_mode,
            tdd_station_capsule,
            grill_mode,
            gdd_grill_capsule,
            dual_evolution_receipt,
            global_deck_blueprint,
            onion_peeling_capsule,
            universal_io_bus_capsule,
            require_intra_slide_semantic_tree,
            lossless_split_and_popover_ledger,
        )
    )

    layouts = [str(s.get("layout_archetype", "unknown")) for s in storyboard_slides]
    streak = 1
    for i in range(1, len(layouts)):
        if layouts[i] == layouts[i - 1]:
            streak += 1
            if streak > MAX_CONSECUTIVE_SAME_LAYOUT:
                issues.append(
                    f"Slides {i - streak + 2}..{i + 1} repeat identical layout '{layouts[i]}' ({streak}x)"
                )
        else:
            streak = 1

    counts: Dict[str, int] = {}
    for lay in layouts:
        counts[lay] = (counts[lay] if lay in counts else 0) + 1
    total = float(len(layouts))
    entropy = -sum((c / total) * math.log2(c / total) for c in counts.values() if c > 0)
    if len(layouts) >= 6 and entropy < MIN_LAYOUT_SHANNON_ENTROPY:
        issues.append(
            f"Layout diversity Shannon entropy {entropy:.2f} bits < {MIN_LAYOUT_SHANNON_ENTROPY:.2f} bits"
        )

    pacing_rep = audit_speaker_adaptive_pacing_and_chrome(html_text, storyboard_slides)
    issues.extend(pacing_rep["issues"])
    if html_text.strip():
        dom_rep = audit_dom_layout_topology_diversity(html_text, storyboard_slides)
        issues.extend(dom_rep["issues"])

    passed = len(issues) == 0
    return {
        "gate": "D16_Slide_Storyboard_MicroStep_And_Layout_Diversity_Anchor",
        "passed": passed,
        "layout_entropy_bits": round(entropy, 4),
        "max_slides_generated_per_step": max_slides_generated_per_step,
        "unverified_slide_hop_distance": unverified_slide_hop_distance,
        "issues": issues,
    }


# ============================================================================
# Pillar IV: Dual-Rubric Quantitative Scorer & Red-Blue Visual Critic (D17-D18)
# ============================================================================

from design_scores import score_optoelectronic_rubric_v3, score_supermolecule_5dim_rubric
from design_acceptance import score_presentation_dual_rubric, evaluate_visual_red_blue_adversarial_audit


def run_all_18_design_gates(bundle: Dict[str, Any], *, evidence_context=None) -> Dict[str, Any]:
    """Execute all 18 DesignAG gates (D1-D18) on a presentation verification bundle."""
    html_text = str(bundle.get("html_text", ""))
    if evidence_context:
        from design_capture_profile import bound_source_html
        try:
            if html_text != bound_source_html(evidence_context):
                raise ValueError("Bundle HTML differs from the actual reviewed artifact")
        except (ValueError, KeyError, TypeError, OSError) as error:
            return {"verdict_zone": "FAIL", "total_gates": 18, "gates_passed_count": 0,
                    "gates_passed": [], "gates_failed": ["Artifact_Source_Binding"], "gate_details": [], "reason": str(error)}
    raw_narrative_spec = bundle.get("narrative_spec", {})
    eff_bridge = bundle.get("domain_background_bridge")
    if eff_bridge is None and isinstance(raw_narrative_spec, dict):
        eff_bridge = raw_narrative_spec.get("domain_background_bridge")
    results = [
        scan_html_for_unrendered_latex_leak(html_text),
        audit_html_tag_balance_and_grid_orphans(html_text, bundle.get("grid_specs")),
        audit_copywriting_naturalness_and_ai_tone(bundle.get("slides", []), html_text),
        audit_acronym_definitions_and_popovers(
            bundle.get("slides", []),
            bundle.get("required_acronyms", ("PHOLED", "TPA", "TTA", "LT90", "PF", "ODoS", "SPP", "PEP")),
            html_text=html_text,
        ),
        audit_emojis_fake_bars_and_watermarks(
            html_text,
            bundle.get("figure_metadata"),
            visual_entity_manifest=bundle.get("visual_entity_manifest"),
            image_tournament_ledgers=bundle.get("image_tournament_ledgers"),
        ),
        audit_teleprompter_and_slide_density(bundle.get("deck_spec", {}), html_text),
        verify_bounding_boxes_zero_overlap_and_clipping(bundle.get("boxes", [])),
        verify_canvas_whitespace_and_center_of_mass(bundle.get("boxes", [])),
        verify_image_aspect_ratio_and_slot_utilization(bundle.get("placements", [])),
        verify_subpanel_crop_purity(bundle.get("crop_specs", [])),
        verify_figure_text_explicit_coupling(
            bundle.get("slides", []), _int_or(bundle, "total_paper_figures_cited", 5)
        ),
        verify_wcag_contrast_and_visual_restraint(
            bundle.get("color_pairs", []),
            bool(bundle.get("has_cyberpunk_neon_glow", False)),
            bool(bundle.get("pptx_font_slots_uniform", True)),
        ),
        verify_narrative_arc_and_foreshadowing(
            raw_narrative_spec,
            storyboard_slides=bundle.get("storyboard_slides"),
            domain_background_bridge=eff_bridge,
            html_text=html_text,
            universal_io_bus_capsule=bundle.get("universal_io_bus_capsule"),
        ),
        verify_causal_why_chain_and_tradeoffs(bundle.get("mechanism_spec", {})),
        verify_interactive_physics_and_animations(html_text, bundle.get("interaction_spec", {})),
        verify_storyboard_microstep_and_layout_diversity(
            bundle.get("storyboard_slides", []),
            _int_or(bundle, "max_slides_generated_per_step", 1),
            _int_or(bundle, "unverified_slide_hop_distance", 1),
            bool(bundle.get("tdd_mode", False)),
            bundle.get("tdd_station_capsule"),
            bool(bundle.get("grill_mode", False)),
            bundle.get("gdd_grill_capsule"),
            bundle.get("dual_evolution_receipt"),
            bundle.get("global_deck_blueprint"),
            bundle.get("onion_peeling_capsule"),
            bundle.get("universal_io_bus_capsule"),
            require_intra_slide_semantic_tree=bool(bundle.get("require_intra_slide_semantic_tree", False)),
            lossless_split_and_popover_ledger=bundle.get("lossless_split_and_popover_ledger"),
            html_text=html_text,
        ),
        score_presentation_dual_rubric(bundle.get("dual_rubric_eval", {}), evidence_context=evidence_context),
        evaluate_visual_red_blue_adversarial_audit(
            bundle.get("blue_claimed_score"),
            bundle.get("rendered_png_paths", []),
            bundle.get("red_critic_findings"),
            evidence_context=evidence_context,
            score_payload=bundle.get("dual_rubric_eval"),
            blind_reader_audit=bundle.get("blind_reader_audit"),
            storyboard_slides=bundle.get("storyboard_slides"),
            require_blind_reader_audit=bool(bundle.get("require_blind_reader_audit", False)),
            domain_background_bridge=eff_bridge,
            universal_io_bus_capsule=bundle.get("universal_io_bus_capsule"),
            visual_entity_manifest=bundle.get("visual_entity_manifest"),
            blind_object_recognition_audit=bundle.get("blind_object_recognition_audit"),
        ),
    ]
    gates_passed = [r["gate"] for r in results if r.get("passed")]
    gates_failed = [r["gate"] for r in results if not r.get("passed")]
    return {
        "verdict_zone": "PASS" if len(gates_failed) == 0 else "FAIL",
        "total_gates": len(results),
        "gates_passed_count": len(gates_passed),
        "gates_passed": gates_passed,
        "gates_failed": gates_failed,
        "gate_details": results,
    }


def _resolve_awf_guard_scripts_dir() -> Path:
    from awf_pinned_dependency import dependency_scripts
    return dependency_scripts("anti-goodhart-verification", "3.8.0-rc.1")


def _load_awf_guard_module() -> Any:
    from awf_pinned_dependency import load_exact
    return load_exact(_resolve_awf_guard_scripts_dir(), "awf_universal_anti_goodhart_gates", ("awf_guard",))


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="AWF DesignAG 18-Gate & Dual-Rubric Engine")
    parser.add_argument("--self-test", action="store_true", help="Run 18-gate positive/negative self-test suite")
    parser.add_argument("--audit-self", action="store_true", help="Run AWF Guard G6n self-hosting dogfood audit on DesignAG")
    parser.add_argument("--audit-html", type=str, default="", help="Audit an HTML presentation file")
    args = parser.parse_args(argv)

    if args.audit_self:
        sys.dont_write_bytecode = True
        ag_core = _load_awf_guard_module()

        audit_rep = ag_core.audit_engine_self_hosting_integrity(Path(__file__).resolve())
        audit_rep["guard_release"] = "3.8.0-rc.1"
        audit_rep["guard_engine"] = str(Path(ag_core.__file__).resolve())
        print(json.dumps(audit_rep, indent=2, ensure_ascii=False))
        return 0 if audit_rep.get("status") == "PASS" else 1

    if args.self_test:
        if not __debug__:
            raise RuntimeError("Self-tests require assertions; remove Python -O")
        sys.dont_write_bytecode = True
        scripts_dir = str(Path(__file__).resolve().parent)
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import awf_design_ag_selftest_suite as selftest  # type: ignore

        report = selftest.run_design_ag_selftest_suite()
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report.get("verdict_zone") == "PASS" else 1

    if args.audit_html:
        p = Path(args.audit_html)
        html_content = p.read_text(encoding="utf-8")
        res = {
            "file": str(p),
            "D1": scan_html_for_unrendered_latex_leak(html_content),
            "D2": audit_html_tag_balance_and_grid_orphans(html_content),
            "D3": audit_copywriting_naturalness_and_ai_tone((), html_content),
            "D5": audit_emojis_fake_bars_and_watermarks(html_content),
            "D6": audit_teleprompter_and_slide_density({"is_full_paper_deck": False}, html_content),
        }
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0 if all(res[key].get("passed") for key in ("D1", "D2", "D3", "D5", "D6")) else 1

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
