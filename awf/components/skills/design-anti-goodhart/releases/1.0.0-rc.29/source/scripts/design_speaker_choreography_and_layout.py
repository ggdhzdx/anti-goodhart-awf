"""
Speaker-First Choreography, Content-Driven DOM Spatial Topology Diversity,
Simultaneous Interactive Visibility, Zero Decorative Motion & Intra-SVG Text
Containment Guards (`skill.design-anti-goodhart@1.0.0-rc.28`).

Closes four real-world presentation Anti-Goodhart loopholes:
1. Content-Driven Spatial Topology Diversity (`D16` / `D6`):
   Extracts actual per-slide DOM/CSS structural topology rather than trusting
   caller-written `layout_archetype` strings alone, blocking 2-column split-card
   monocultures (`> 50%` of slides or `> 2` consecutive slides) and repeated
   Beat-3 dark-navy (`#0f172a`) summary-card cloning across slides.
2. Speaker-Situation Adaptive Pacing (`D6` / `D16`):
   Blocks visible mechanical step-admin toolbars (`① ② ③ 全展`), monotonous
   zero-variance multi-beat straitjackets (`[3, 3, 3, 3]`), redundant dot
   indicators on 1-beat slides (`data-max-beat="1"`), and opacity-dimming of
   side-by-side comparison poles (`is-past` without `data-keep-past="full"`).
3. Simultaneous Interactive Visibility & Zero Decorative Motion (`D15` / `D5`):
   Blocks hiding comparative readouts behind sequential beats on interactive
   parameter slides, and blocks unlabelled decorative pulsing rings or bobbing
   badges around static structures that encode no physical state or linkage.
4. Intra-SVG `<text>` Viewport Containment (`D6` / `D7`):
   Catches wide `<text>` elements clipping outside their parent `<svg viewBox>`
   bounds even when the outer `1920x1080` slide shows zero scroll overflow.
"""

from __future__ import annotations

from html.parser import HTMLParser
import re
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

MIN_SLIDES_FOR_DOM_DIVERSITY = 4
MAX_TWO_COL_CARD_SPLIT_RATIO = 0.50
MAX_CONSECUTIVE_DOM_SPLIT_STREAK = 2
MIN_CLAIMED_ARCHETYPES_FOR_SPOOF = 3
MIN_OBSERVED_TOPOLOGIES_WHEN_SPOOFED = 2
MAX_CONSECUTIVE_DARK_BEAT_ACCENT = 2
MIN_DARK_BEAT_FOR_CLONE = 3
DARK_NAVY_CLONE_SLIDE_FLOOR = 4
DARK_NAVY_CLONE_RATIO_CAP = 0.60

MIN_UNIFORM_MULTI_BEAT_FLOOR = 3
MIN_DISTINCT_BEAT_COUNTS = 2
MIN_BEAT_DIGIT_FOR_SPLIT = 2
MAX_COMPARISON_POLE_DIM_OPACITY = 0.85

MIN_VIEWBOX_CHECK_WIDTH = 300.0
MIN_SVG_FONT_FOR_CLIP_CHECK = 14.0
DEFAULT_SVG_TEXT_FONT_PX = 18.0
CJK_MIN_EM_FACTOR = 0.90
ASCII_MIN_EM_FACTOR = 0.46
SVG_TEXT_OVERFLOW_TOL_RATIO = 1.01
SAMPLE_ISSUE_LIMIT = 8
MAX_CLIPPED_TEXT_PREVIEW_CHARS = 24
MAX_BUTTON_ADMIN_LABEL_CHARS = 18
MIN_MULTI_BEAT_ADMIN_PILLS = 3
MIN_CONSECUTIVE_STREAK_RESET = 1
VIEWBOX_PARTS_COUNT = 4
RE_INDEX_TWO = 2
RE_INDEX_THREE = 3
DEFAULT_ANCHOR_HALF = 0.5

HTML_VOID_TAGS = frozenset(
    {
        "area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr",
    }
)
DECO_MOTION_SHAPE_TAGS = frozenset({"circle", "ellipse", "rect"})
WAVE_LABEL_RE = re.compile(
    r"(?:wave|field|ripple|bubble|ion|photon|phonon|pulse_wave|波|场|泡|离子|流)",
    re.IGNORECASE,
)
BEATING_RING_KEYFRAME_RE = re.compile(
    r"(?:scale\s*\(|opacity|translate[XY]?\s*\()",
    re.IGNORECASE,
)
TRANSLATE_BOB_KEYFRAME_RE = re.compile(
    r"translate[X]?\s*\(",
    re.IGNORECASE,
)
DARK_NAVY_BG_RE = re.compile(
    r"(?:#0f172a\b|rgb\(\s*15\s*,\s*23\s*,\s*42\s*\))",
    re.IGNORECASE,
)
OPACITY_DECL_RE = re.compile(r"opacity\s*:\s*([01](?:\.\d+)?)", re.IGNORECASE)
GRID_FR_TRACKS_RE = re.compile(
    r"grid-template-columns\s*:\s*([^;}{]+)",
    re.IGNORECASE,
)
FONT_PX_ATTR_RE = re.compile(r"font-size\s*:\s*(\d+(?:\.\d+)?)\s*(?:px)?", re.IGNORECASE)
NUM_FLOAT_RE = re.compile(r"^[+-]?\d+(?:\.\d+)?$")


def _strip_heavy_data_and_invisible_chrome(html_text: str) -> str:
    """Replace huge inline base64 payloads and strip scripts/templates/notes while preserving CSS."""
    cleaned = re.sub(
        r"data:image/[^;\"']+;base64,[A-Za-z0-9+/=]+",
        "data:image/png;base64,STRIPPED",
        html_text,
    )
    cleaned = re.sub(r"<template\b[^>]*>.*?</template>", " ", cleaned, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(
        r"<aside\b[^>]*class=[\"'][^\"']*\b(?:notes(?:-source)?|teleprompter)\b[^\"']*[\"'][^>]*>.*?</aside>",
        " ",
        cleaned,
        flags=re.DOTALL | re.IGNORECASE,
    )
    return cleaned


class _ExactSlideClassExtractor(HTMLParser):
    """Extract top-level slide containers matching exact CSS class token `slide`."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.segments: List[str] = []
        self._buf: List[str] = []
        self._depth = 0

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        cls_tokens = set(((dict(attrs).get("class") or "").lower()).split())
        if self._depth == 0 and "slide" in cls_tokens and t in {"section", "div", "article"}:
            self._depth = 1
            self._buf = [self.get_starttag_text() or f"<{tag}>"]
            return
        if self._depth > 0:
            if t not in HTML_VOID_TAGS:
                self._depth += 1
            self._buf.append(self.get_starttag_text() or f"<{tag}>")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if self._depth > 0:
            self._buf.append(f"</{tag}>")
            if t not in HTML_VOID_TAGS:
                self._depth -= 1
                if self._depth == 0:
                    self.segments.append("".join(self._buf))
                    self._buf = []

    def handle_data(self, data: str) -> None:
        if self._depth > 0:
            self._buf.append(data)


def _split_slides_with_doc_context(html_text: str) -> Tuple[List[str], str, str]:
    """Return `(slide_fragments, combined_css_text, combined_script_text)` cleanly."""
    clean_html = _strip_heavy_data_and_invisible_chrome(html_text)
    style_blocks = re.findall(r"<style\b[^>]*>(.*?)</style>", clean_html, flags=re.DOTALL | re.IGNORECASE)
    script_blocks = re.findall(r"<script\b[^>]*>(.*?)</script>", clean_html, flags=re.DOTALL | re.IGNORECASE)
    css_text = re.sub(r"/\*.*?\*/", " ", "\n".join(style_blocks), flags=re.DOTALL)
    js_text = "\n".join(script_blocks)

    if "<!-- SLIDE_BOUNDARY -->" in clean_html:
        segs = [s for s in clean_html.split("<!-- SLIDE_BOUNDARY -->") if s.strip()]
    else:
        parser = _ExactSlideClassExtractor()
        parser.feed(clean_html)
        segs = parser.segments if parser.segments else ([clean_html] if clean_html.strip() else [])
    return segs, css_text, js_text


def _strip_tags_and_styles(fragment: str) -> str:
    body = re.sub(r"<style\b[^>]*>.*?</style>", " ", fragment, flags=re.DOTALL | re.IGNORECASE)
    body = re.sub(r"<script\b[^>]*>.*?</script>", " ", body, flags=re.DOTALL | re.IGNORECASE)
    return body


def _find_two_col_css_classes(css_text: str) -> Set[str]:
    """Find CSS class names whose rule defines a 2-track `grid-template-columns` layout."""
    classes: Set[str] = set()
    for sel_raw, decl_raw in re.findall(r"([^{}]+)\{([^{}]+)\}", css_text):
        cols_match = GRID_FR_TRACKS_RE.search(decl_raw)
        if not cols_match:
            continue
        track_expr = cols_match.group(1).strip()
        fr_tracks = re.findall(r"(\d+(?:\.\d+)?fr)\b", track_expr, flags=re.IGNORECASE)
        if len(fr_tracks) != RE_INDEX_TWO:
            continue
        for sel in sel_raw.split(","):
            for cls_name in re.findall(r"\.([a-zA-Z0-9_-]+)", sel):
                classes.add(cls_name.lower())
    return classes


def _find_dark_navy_css_classes(css_text: str) -> Set[str]:
    classes: Set[str] = set()
    for sel_raw, decl_raw in re.findall(r"([^{}]+)\{([^{}]+)\}", css_text):
        if DARK_NAVY_BG_RE.search(decl_raw):
            for cls_name in re.findall(r"\.([a-zA-Z0-9_-]+)", sel_raw):
                classes.add(cls_name.lower())
    return classes


def _classify_slide_dom_topology(
    slide_body: str,
    two_col_classes: Set[str],
) -> str:
    """Classify a single slide's actual rendered DOM layout family from structural markup."""
    has_interactive = bool(
        re.search(r"<input\b[^>]*type=[\"']range[\"']", slide_body, flags=re.IGNORECASE)
        or re.search(
            r"\bclass=[\"'][^\"']*\b(?:seg-btn|preset-btn|sim-slider|control-ribbon|live-console|layout-console)\b",
            slide_body,
            flags=re.IGNORECASE,
        )
    )
    if has_interactive:
        return "LIVE_INSTRUMENT_CONSOLE"

    has_pins = bool(
        re.search(r"\bdata-pin(?:-[a-z]+)?=", slide_body, flags=re.IGNORECASE)
        or re.search(
            r"(?:^|[\s\"'_-])(?:callout-pin|stage-callout|pin-card|full-stage|spot-ring|spot-hole|spot-dimmer)\b",
            slide_body,
            flags=re.IGNORECASE,
        )
        or re.search(r"<line\b[^>]*class=[\"'][^\"']*\bpointer\b", slide_body, flags=re.IGNORECASE)
    )
    if has_pins:
        return "FULL_STAGE_CALLOUT_PINS"

    has_hero_cover = bool(
        re.search(
            r"\bclass=[\"'][^\"']*\b(?:layout-cover|cover-stage|layout-finale|hero-cover)\b",
            slide_body,
            flags=re.IGNORECASE,
        )
    )
    if has_hero_cover:
        return "HERO_COVER_OR_FINALE"

    has_cascade = bool(
        re.search(
            r"(?:^|[\s\"'_-])(?:template-box|stoich-row|causal-cascade|stage-flow|two-tier|mol-pair|layout-arch|layout-roadmap|roadmap-track|layout-visual-top)\b",
            slide_body,
            flags=re.IGNORECASE,
        )
    )
    if has_cascade:
        return "TWO_TIER_CAUSAL_SHEET"

    has_contrast = bool(
        re.search(
            r"\bclass=[\"'][^\"']*\b(?:pole-muted|pole-hero|contrast-arena|compare-pole|vs-divider|layout-dual-visual|dual-visual)\b",
            slide_body,
            flags=re.IGNORECASE,
        )
        or re.search(r"data-keep-past=[\"']full[\"']", slide_body, flags=re.IGNORECASE)
    )
    if has_contrast:
        return "ASYMMETRIC_CONTRAST_ARENA"

    has_matrix = bool(
        re.search(
            r"\bclass=[\"'][^\"']*\b(?:grid-3|three-col|matrix-2x2|multi-col-3|layout-four-mols|four-mol-grid|layout-gov)\b",
            slide_body,
            flags=re.IGNORECASE,
        )
    )
    if has_matrix:
        return "MULTI_COLUMN_MATRIX"

    mounted_classes = {
        tok
        for attr in re.findall(r"\bclass=[\"']([^\"']+)[\"']", slide_body, flags=re.IGNORECASE)
        for tok in attr.lower().split()
    }
    has_split_wrapper = bool(
        {"split-2", "two-col-split", "two-column-split"} & mounted_classes
        or (two_col_classes & mounted_classes)
    )
    has_framed_box = bool({"visual-box", "card", "step-card", "panel"} & mounted_classes)
    inline_two_col = bool(re.search(r"grid-template-columns\s*:\s*(?:\S+\s+){1}\S+\s*[;\"]", slide_body, flags=re.IGNORECASE))
    if (has_split_wrapper or inline_two_col) and has_framed_box:
        return "RIGID_TWO_COLUMN_SPLIT_CARD"
    return "SINGLE_FOCUS_CANVAS"


def _slide_has_dark_final_beat(slide_body: str, dark_classes: Set[str]) -> bool:
    """Return True if a Beat-3+ card (`data-beat='3'`) uses `#0f172a` dark-navy styling."""
    for m in re.finditer(r"<([a-zA-Z0-9]+)\b([^>]*\bdata-beat=[\"'](\d+)[\"'][^>]*)>", slide_body, flags=re.IGNORECASE):
        beat_no = int(m.group(RE_INDEX_THREE))
        if beat_no < MIN_DARK_BEAT_FOR_CLONE:
            continue
        attrs = m.group(RE_INDEX_TWO)
        if DARK_NAVY_BG_RE.search(attrs):
            return True
        cls_m = re.search(r"\bclass=[\"']([^\"']+)[\"']", attrs, flags=re.IGNORECASE)
        if cls_m and (set(cls_m.group(1).lower().split()) & dark_classes):
            return True
    return False


def audit_dom_layout_topology_diversity(
    html_text: str,
    storyboard_slides: Optional[Sequence[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Gate D16 / D6: Inspect actual per-slide DOM structural geometry (`dom_topology_family`)
    rather than trusting caller-written `layout_archetype` labels alone. Rejects 2-column
    split-card monocultures (`> 50%` or `>= 3` consecutive slides), fake storyboard layout
    spoofing, and repeated Beat-3 `#0f172a` dark-navy card cloning.
    """
    slides, css_text, _ = _split_slides_with_doc_context(html_text)
    if not slides:
        return {
            "gate": "D16_DOM_Layout_Topology_Diversity_Audit",
            "passed": True,
            "slide_count": 0,
            "observed_topologies": [],
            "issues": [],
        }

    two_col_classes = _find_two_col_css_classes(css_text)
    dark_classes = _find_dark_navy_css_classes(css_text)
    observed: List[str] = []
    dark_beat_flags: List[bool] = []
    for seg in slides:
        body = _strip_tags_and_styles(seg)
        observed.append(_classify_slide_dom_topology(body, two_col_classes))
        dark_beat_flags.append(_slide_has_dark_final_beat(body, dark_classes))

    issues: List[str] = []
    total = len(observed)
    rigid_count = sum(1 for fam in observed if fam == "RIGID_TWO_COLUMN_SPLIT_CARD")
    if total >= MIN_SLIDES_FOR_DOM_DIVERSITY and (rigid_count / total) > MAX_TWO_COL_CARD_SPLIT_RATIO:
        issues.append(
            f"DOM_SPLIT_CARD_MONOCULTURE: {rigid_count}/{total} slides share identical rigid 2-column "
            f"split-card geometry (> {MAX_TWO_COL_CARD_SPLIT_RATIO:.0%} cap); adapt spatial layout to content"
        )

    streak = MIN_CONSECUTIVE_STREAK_RESET
    for idx in range(1, total):
        if observed[idx] == "RIGID_TWO_COLUMN_SPLIT_CARD" and observed[idx - 1] == observed[idx]:
            streak += 1
            if streak > MAX_CONSECUTIVE_DOM_SPLIT_STREAK:
                issues.append(
                    f"CONSECUTIVE_DOM_SPLIT_CARD_STREAK: slides {idx - streak + 2}..{idx + 1} repeat "
                    f"identical rigid 2-column split cards ({streak}x)"
                )
        else:
            streak = MIN_CONSECUTIVE_STREAK_RESET

    if storyboard_slides and len(storyboard_slides) == total and total >= MIN_SLIDES_FOR_DOM_DIVERSITY:
        claimed = {str(s.get("layout_archetype", "")).strip() for s in storyboard_slides if str(s.get("layout_archetype", "")).strip()}
        if (
            len(claimed) >= MIN_CLAIMED_ARCHETYPES_FOR_SPOOF
            and rigid_count >= 1
            and len(set(observed)) < MIN_OBSERVED_TOPOLOGIES_WHEN_SPOOFED
        ):
            issues.append(
                f"STORYBOARD_DOM_LAYOUT_SPOOF: storyboard claims {len(claimed)} layout archetypes "
                f"but actual HTML DOM implements only {sorted(set(observed))}"
            )

    dark_count = sum(1 for flag in dark_beat_flags if flag)
    dark_streak = 0
    max_dark_streak = 0
    for flag in dark_beat_flags:
        dark_streak = dark_streak + 1 if flag else 0
        max_dark_streak = max(max_dark_streak, dark_streak)
    if total >= DARK_NAVY_CLONE_SLIDE_FLOOR and (
        max_dark_streak > MAX_CONSECUTIVE_DARK_BEAT_ACCENT or (dark_count / total) > DARK_NAVY_CLONE_RATIO_CAP
    ):
        issues.append(
            f"DARK_NAVY_FINAL_BEAT_CLONING: {dark_count}/{total} slides repeat Beat-3 #0f172a dark-navy "
            f"summary cards (max streak {max_dark_streak}); diversify slide emphasis and pacing"
        )

    return {
        "gate": "D16_DOM_Layout_Topology_Diversity_Audit",
        "passed": len(issues) == 0,
        "slide_count": total,
        "observed_topologies": observed,
        "rigid_split_count": rigid_count,
        "dark_beat_count": dark_count,
        "issues": issues,
    }


def _extract_slide_beat_count(slide_html: str) -> Optional[int]:
    """Determine declared or inferred beat count (`data-max-beat` or max `data-beat`) on a slide."""
    m = re.search(r"\bdata-max-beat=[\"'](\d+)[\"']", slide_html, flags=re.IGNORECASE)
    if m:
        return int(m.group(1))
    beats = [int(val) for val in re.findall(r"\bdata-beat=[\"'](\d+)[\"']", slide_html, flags=re.IGNORECASE)]
    return max(beats) if beats else None


def _check_slide_admin_chrome_and_poles(
    idx: int,
    seg: str,
    body: str,
    global_past_dimmed: bool,
) -> List[str]:
    issues: List[str] = []
    pill_buttons = re.findall(
        r"<button\b[^>]*class=[\"'][^\"']*\b(?:beat-pill|mode-pill|beat-all|beat-btn)\b[^>]*>(.*?)</button>",
        body,
        flags=re.DOTALL | re.IGNORECASE,
    )
    non_empty_pills = [re.sub(r"<[^>]+>", "", b).strip() for b in pill_buttons if re.sub(r"<[^>]+>", "", b).strip()]
    if len(non_empty_pills) >= MIN_MULTI_BEAT_ADMIN_PILLS and len(" ".join(non_empty_pills)) <= MAX_BUTTON_ADMIN_LABEL_CHARS:
        issues.append(
            f"MECHANICAL_BEAT_ADMIN_TOOLBAR: Slide {idx} prints speaker-step admin buttons "
            f"{non_empty_pills}; use invisible click/arrow stepping with optional non-text dots"
        )
    if re.search(r"①\s*②\s*③\s*(?:全展|全部展开|Expand)", re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))):
        issues.append(f"MECHANICAL_BEAT_ADMIN_TOOLBAR: Slide {idx} displays `① ② ③ 全展` step toolbar")

    declared_max_beat = _extract_slide_beat_count(seg)
    if declared_max_beat == 1 and re.search(r"\bclass=[\"'][^\"']*\b(?:beat-dots|beat-dot)\b", body, flags=re.IGNORECASE):
        issues.append(
            f"REDUNDANT_SINGLE_BEAT_CHROME: Slide {idx} has data-max-beat='1' but still renders beat-dot chrome"
        )

    has_comparison_poles = bool(
        re.search(r"\bclass=[\"'][^\"']*\b(?:pole-muted|pole-hero|compare-pole)\b", body, flags=re.IGNORECASE)
        or re.search(r"\bdata-rhetorical-move=[\"']PAIRWISE_CONTRAST[\"']", seg, flags=re.IGNORECASE)
    )
    if has_comparison_poles:
        keeps_past_full = bool(re.search(r"\bdata-keep-past=[\"']full[\"']", seg, flags=re.IGNORECASE))
        pole_beats = re.findall(
            r"class=[\"'][^\"']*\b(?:pole-muted|pole-hero|compare-pole)\b[^\"']*[\"'][^>]*\bdata-beat=[\"'](\d+)[\"']"
            r"|\bdata-beat=[\"'](\d+)[\"'][^>]*class=[\"'][^\"']*\b(?:pole-muted|pole-hero|compare-pole)\b",
            body,
            flags=re.IGNORECASE,
        )
        flat_beats = [int(a or b) for a, b in pole_beats if (a or b)]
        if len(flat_beats) >= RE_INDEX_TWO and min(flat_beats) < max(flat_beats) and global_past_dimmed and not keeps_past_full:
            issues.append(
                f"DIMMED_PAIRWISE_COMPARISON_POLE: Slide {idx} separates paired comparison poles across beats "
                f"with dimmed .is-past opacity and without data-keep-past='full'"
            )
    return issues


def audit_speaker_adaptive_pacing_and_chrome(
    html_text: str,
    storyboard_slides: Optional[Sequence[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Gate D6 / D16: Enforce Speaker-Situation Adaptive Pacing across HTML slides and storyboard specs.
    """
    issues: List[str] = []
    slides, css_text, _ = _split_slides_with_doc_context(html_text)
    past_css_blocks = re.findall(r"\.is-past\b[^{]*\{([^}]+)\}", css_text, flags=re.IGNORECASE)
    global_past_dimmed = False
    for blk in past_css_blocks:
        m_op = OPACITY_DECL_RE.search(blk)
        if m_op and float(m_op.group(1)) <= MAX_COMPARISON_POLE_DIM_OPACITY:
            global_past_dimmed = True

    observed_beats: List[int] = []
    for idx, seg in enumerate(slides, start=1):
        body = _strip_tags_and_styles(seg)
        issues.extend(_check_slide_admin_chrome_and_poles(idx, seg, body, global_past_dimmed))
        bc = _extract_slide_beat_count(seg)
        if bc is not None:
            observed_beats.append(bc)

    if (
        len(observed_beats) >= MIN_SLIDES_FOR_DOM_DIVERSITY
        and len(observed_beats) == len(slides)
        and min(observed_beats) >= MIN_UNIFORM_MULTI_BEAT_FLOOR
        and len(set(observed_beats)) < MIN_DISTINCT_BEAT_COUNTS
    ):
        issues.append(
            f"MONOTONOUS_FIXED_BEAT_COUNT_STRAITJACKET: all {len(observed_beats)} slides enforce identical "
            f"beat count {observed_beats}; adapt data-max-beat (1/2/3/...) to each slide's speaking flow"
        )

    sb_beats: List[int] = []
    for s_idx, sb in enumerate(storyboard_slides or [], start=1):
        pb = sb.get("planned_beats") if "planned_beats" in sb else sb.get("max_beat")
        if isinstance(pb, (int, float)) and not isinstance(pb, bool):
            pb_int = int(pb)
            sb_beats.append(pb_int)
            is_sandbox = bool(sb.get("is_interactive_sandbox", False)) or any(
                tok in str(sb.get("layout_archetype", "")).lower()
                for tok in ("live_instrument", "interactive_console", "sandbox")
            )
            if is_sandbox and pb_int > 1:
                issues.append(
                    f"STORYBOARD_INTERACTIVE_SPLIT_BEATS: Slide {s_idx} interactive sandbox sets planned_beats={pb_int} > 1"
                )
    if (
        len(sb_beats) >= MIN_SLIDES_FOR_DOM_DIVERSITY
        and len(sb_beats) == len(list(storyboard_slides or []))
        and min(sb_beats) >= MIN_UNIFORM_MULTI_BEAT_FLOOR
        and len(set(sb_beats)) < MIN_DISTINCT_BEAT_COUNTS
    ):
        issues.append(
            f"STORYBOARD_UNIFORM_MULTI_BEAT_STRAITJACKET: storyboard forces {sb_beats} beats across all slides"
        )

    return {
        "gate": "D6_Speaker_Adaptive_Pacing_And_Chrome_Audit",
        "passed": len(issues) == 0,
        "observed_slide_beats": observed_beats,
        "issues": issues,
    }


def _collect_animated_classes(css_text: str) -> Dict[str, str]:
    """Map CSS class names bound to infinite `@keyframes` animations to their `@keyframes` body."""
    kf_bodies: Dict[str, str] = {}
    for kf_m in re.finditer(r"@keyframes\s+([a-zA-Z0-9_-]+)\s*\{((?:[^{}]|\{[^{}]*\})*)\}", css_text):
        kf_bodies[kf_m.group(1)] = kf_m.group(RE_INDEX_TWO)

    cls_to_kf: Dict[str, str] = {}
    for sel_raw, decl_raw in re.findall(r"([^{}]+)\{([^{}]+)\}", css_text):
        if "infinite" not in decl_raw.lower():
            continue
        anim_m = re.search(r"animation(?:-name)?\s*:\s*([a-zA-Z0-9_-]+)", decl_raw, flags=re.IGNORECASE)
        if not anim_m:
            continue
        kf_name = anim_m.group(1)
        kf_body = kf_bodies.get(kf_name, "")
        for cls_name in re.findall(r"\.([a-zA-Z0-9_-]+)", sel_raw):
            cls_to_kf[cls_name] = f"{kf_name}:{kf_body}"
    return cls_to_kf


def _audit_decorative_svg_motion_in_slide(
    slide_idx: int,
    slide_body: str,
    anim_cls_map: Dict[str, str],
    js_text: str,
) -> List[str]:
    issues: List[str] = []
    if not anim_cls_map:
        return issues

    for svg_body in re.findall(r"<svg\b[^>]*>(.*?)</svg>", slide_body, flags=re.DOTALL | re.IGNORECASE):
        for tag_m in re.finditer(r"<([a-zA-Z0-9]+)\b([^>]*)>", svg_body):
            tag = tag_m.group(1).lower()
            attrs = tag_m.group(RE_INDEX_TWO)
            cls_m = re.search(r"\bclass=[\"']([^\"']+)[\"']", attrs, flags=re.IGNORECASE)
            if not cls_m:
                continue
            cls_tokens = set(cls_m.group(1).split())
            matched_anim = [anim_cls_map[c] for c in cls_tokens if c in anim_cls_map]
            if not matched_anim:
                continue
            elem_id_m = re.search(r"\bid=[\"']([^\"']+)[\"']", attrs, flags=re.IGNORECASE)
            if elem_id_m and elem_id_m.group(1) in js_text:
                continue
            if WAVE_LABEL_RE.search(attrs) or WAVE_LABEL_RE.search(" ".join(matched_anim)):
                continue

            anim_spec = " ".join(matched_anim)
            if tag in DECO_MOTION_SHAPE_TAGS:
                is_empty_ring = bool(
                    re.search(r"\bfill=[\"'](?:none|transparent|rgba\()", attrs, flags=re.IGNORECASE)
                    or re.search(r"\bstroke-dasharray=", attrs, flags=re.IGNORECASE)
                )
                if is_empty_ring and BEATING_RING_KEYFRAME_RE.search(anim_spec):
                    issues.append(
                        f"DECORATIVE_MEANINGLESS_MOTION_RING: Slide {slide_idx} animates unanchored "
                        f"<{tag}> ring (`{cls_m.group(1)}`) without physical wave or JS state binding"
                    )
            elif tag == "g" and TRANSLATE_BOB_KEYFRAME_RE.search(anim_spec):
                issues.append(
                    f"DECORATIVE_MEANINGLESS_MOTION_BADGE: Slide {slide_idx} oscillates `<g class='{cls_m.group(1)}'>` "
                    "horizontally without parameter-driven state coupling"
                )
    return issues


def audit_interactive_simultaneous_visibility_and_zero_deco_motion(
    html_text: str,
    interaction_spec: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Gate D15 / D5: Enforce simultaneous visibility of all coupled outputs on interactive
    parameter slides and forbid decorative unsemantic SVG pulsing rings / bobbing badges.
    """
    simultaneous_issues: List[str] = []
    deco_issues: List[str] = []
    if bool((interaction_spec or {}).get("has_decorative_unsemantic_animation", False)):
        deco_issues.append("interaction_spec reports decorative unsemantic animation lacking physical encoding")

    slides, css_text, js_text = _split_slides_with_doc_context(html_text)
    anim_cls_map = _collect_animated_classes(css_text)

    for idx, seg in enumerate(slides, start=1):
        body = _strip_tags_and_styles(seg)
        has_controls = bool(
            re.search(r"<input\b[^>]*type=[\"']range[\"']", body, flags=re.IGNORECASE)
            or re.search(r"\bdata-(?:freq|param)=[\"']", body, flags=re.IGNORECASE)
            or re.search(r"\bclass=[\"'][^\"']*\b(?:sim-slider|seg-btn)\b", body, flags=re.IGNORECASE)
        )
        if has_controls:
            max_beat = _extract_slide_beat_count(seg)
            has_future_beats = any(
                int(b) >= MIN_BEAT_DIGIT_FOR_SPLIT
                for b in re.findall(r"\bdata-beat=[\"'](\d+)[\"']", body, flags=re.IGNORECASE)
            )
            if (max_beat is not None and max_beat >= MIN_BEAT_DIGIT_FOR_SPLIT) or has_future_beats:
                simultaneous_issues.append(
                    f"INTERACTIVE_OUTPUT_SPLIT_ACROSS_BEATS: Slide {idx} has interactive controls while hiding "
                    "outputs across sequential beats (`data-max-beat > 1`); coupled readouts must appear simultaneously"
                )
        deco_issues.extend(_audit_decorative_svg_motion_in_slide(idx, body, anim_cls_map, js_text))

    return {
        "gate": "D15_Simultaneous_Interactive_And_Zero_Deco_Motion_Audit",
        "passed": len(simultaneous_issues) == 0 and len(deco_issues) == 0,
        "simultaneous_visibility_issues": simultaneous_issues,
        "decorative_motion_issues": deco_issues,
    }


class _SVGInheritedTextExtractor(HTMLParser):
    """Extract `<text>` elements with inherited `<g>` `font-size` and `text-anchor` attributes."""

    def __init__(self, default_fs: float) -> None:
        super().__init__(convert_charrefs=True)
        self.items: List[Tuple[Optional[float], str, float, str]] = []
        self._fs_stack: List[float] = [default_fs]
        self._anchor_stack: List[str] = ["start"]
        self._in_text = False
        self._text_x: Optional[float] = None
        self._text_anchor = "start"
        self._text_fs = default_fs
        self._parts: List[str] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "").strip() for k, v in attrs}
        cur_fs = self._fs_stack[-1]
        cur_anchor = self._anchor_stack[-1]

        style_val = attr_map.get("style", "")
        fs_m = FONT_PX_ATTR_RE.search(style_val)
        if fs_m:
            cur_fs = float(fs_m.group(1))
        elif "font-size" in attr_map and NUM_FLOAT_RE.match(attr_map["font-size"].rstrip("px")):
            cur_fs = float(attr_map["font-size"].rstrip("px"))

        anc = attr_map.get("text-anchor", "").lower()
        if anc in {"start", "middle", "end"}:
            cur_anchor = anc

        self._fs_stack.append(cur_fs)
        self._anchor_stack.append(cur_anchor)
        if t == "text" and not self._in_text:
            self._in_text = True
            self._parts = []
            raw_x = attr_map.get("x", "")
            self._text_x = float(raw_x) if NUM_FLOAT_RE.match(raw_x) else None
            self._text_anchor = cur_anchor
            self._text_fs = cur_fs

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "text" and self._in_text:
            content = re.sub(r"\s+", " ", "".join(self._parts)).strip()
            if content:
                self.items.append((self._text_x, self._text_anchor, self._text_fs, content))
            self._in_text = False
            self._parts = []
        if len(self._fs_stack) > 1:
            self._fs_stack.pop()
        if len(self._anchor_stack) > 1:
            self._anchor_stack.pop()

    def handle_data(self, data: str) -> None:
        if self._in_text:
            self._parts.append(data)


def _check_single_svg_text_bounds(
    svg_idx: int,
    vb_min_x: float,
    vb_w: float,
    svg_body: str,
) -> List[str]:
    issues: List[str] = []
    extractor = _SVGInheritedTextExtractor(DEFAULT_SVG_TEXT_FONT_PX)
    extractor.feed(svg_body)
    for x_val, anchor, font_px, content in extractor.items:
        if font_px < MIN_SVG_FONT_FOR_CLIP_CHECK or x_val is None:
            continue
        cjk_chars = len(re.findall(r"[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]", content))
        other_chars = max(0, len(content) - cjk_chars)
        est_w = cjk_chars * font_px * CJK_MIN_EM_FACTOR + other_chars * font_px * ASCII_MIN_EM_FACTOR
        if anchor == "middle":
            left_x, right_x = x_val - DEFAULT_ANCHOR_HALF * est_w, x_val + DEFAULT_ANCHOR_HALF * est_w
        elif anchor == "end":
            left_x, right_x = x_val - est_w, x_val
        else:
            left_x, right_x = x_val, x_val + est_w

        vb_max_x = vb_min_x + vb_w
        if left_x < (vb_min_x - font_px) or right_x > (vb_max_x * SVG_TEXT_OVERFLOW_TOL_RATIO):
            issues.append(
                f"SVG_INTERNAL_TEXT_CLIPPING: svg[{svg_idx}] <text x={x_val:.0f} anchor={anchor} fs={font_px:.0f}> "
                f"bounds [{left_x:.0f},{right_x:.0f}] exceed viewBox X=[{vb_min_x:.0f},{vb_max_x:.0f}]: '{content[:MAX_CLIPPED_TEXT_PREVIEW_CHARS]}'"
            )
    return issues


def audit_svg_internal_text_containment(html_text: str) -> Dict[str, Any]:
    """
    Gate D6 / D7: Verify `<text>` elements inside `<svg viewBox>` containers fit within
    horizontal `viewBox` coordinates rather than silently clipping inside inner `<svg>` viewports.
    """
    slides, _, _ = _split_slides_with_doc_context(html_text)
    issues: List[str] = []
    svg_checked = 0
    for seg in slides:
        body = _strip_tags_and_styles(seg)
        for svg_m in re.finditer(r"<svg\b([^>]*)>(.*?)</svg>", body, flags=re.DOTALL | re.IGNORECASE):
            svg_attrs_low = svg_m.group(1).lower()
            if "xmlns:rdkit" in svg_attrs_low or "mol-svg" in svg_attrs_low or "rdkit-svg" in svg_attrs_low or "chemical-structure" in svg_attrs_low:
                continue
            vb_m = re.search(r"\bviewBox=[\"']([^\"']+)[\"']", svg_m.group(1), flags=re.IGNORECASE)
            if not vb_m:
                continue
            parts = [p for p in re.split(r"[\s,]+", vb_m.group(1).strip()) if p]
            if len(parts) != VIEWBOX_PARTS_COUNT or not all(NUM_FLOAT_RE.match(p) for p in parts):
                continue
            vb_min_x = float(parts[0])
            vb_w = float(parts[RE_INDEX_TWO])
            if vb_w < MIN_VIEWBOX_CHECK_WIDTH:
                continue
            svg_checked += 1
            issues.extend(_check_single_svg_text_bounds(svg_checked, vb_min_x, vb_w, svg_m.group(RE_INDEX_TWO)))
    return {
        "gate": "D6_SVG_Internal_Text_Containment_Audit",
        "passed": len(issues) == 0,
        "svg_checked_count": svg_checked,
        "issues": issues[:SAMPLE_ISSUE_LIMIT],
    }
