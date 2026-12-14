#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Adaptive 3-mode background text erasure, dual-constraint CJK/ASCII font unification,
Inkscape SVG->EMF vector bridge, WCAG/CIE-L* palette accessibility audit, and
pure-stdlib 2D affine PPTX canvas-overflow auditor for AWF FigPPT
(skill.build-editable-figure-pptx@1.0.0-rc.4).
"""

from __future__ import annotations

import importlib.util
import itertools
import math
from pathlib import Path
import re
import shutil
import statistics
import subprocess
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple, Union
from xml.etree import ElementTree as ET
import zipfile

import numpy as np
from PIL import Image, ImageFilter

BBoxPx = Tuple[int, int, int, int]
RGBTuple = Tuple[int, int, int]
Affine2D = Tuple[float, float, float, float, float, float]

# --- Adaptive 3-mode background erasure constants ---
DEFAULT_RING_PX = 6
RING_STD_SOLID_MAX = 8.0
RING_STD_PLANE_MAX = 20.0
SKIP_OVERLAP_THRESHOLD = 0.50
MAX_RING_SAMPLES = 5000
LUMA_R = 0.299
LUMA_G = 0.587
LUMA_B = 0.114
MIN_PLANE_POINTS = 3
RGB_CHANNELS = 3
RGB_MIN_VAL = 0.0
RGB_MAX_VAL = 255.0
TELEA_INPAINT_RADIUS = 3
PIL_BLUR_FALLBACK_RADIUS = 4.0
MASK_ACTIVE_VAL = 255

# --- Visual em-width & union-find font unification constants ---
EM_WIDTH_SPACE = 0.33
EM_WIDTH_ASCII_ALNUM = 0.56
EM_WIDTH_ASCII_SYM = 0.45
EM_WIDTH_CJK = 1.0
MIN_VISUAL_EM_LEN = 0.5
HEIGHT_FONT_FRAC = 0.85
FORMULA_HEIGHT_FONT_FRAC = 0.60
WIDTH_FONT_SCALE = 1.04
DEFAULT_PT_RATIO = 1.45
MIN_FONT_PT = 8.0
MAX_FONT_PT = 48.0
VERT_CLUSTER_GAP_FRAC = 0.50
HORIZ_CLUSTER_GAP_FRAC = 1.50
FONT_DIFF_ABS_MAX_PT = 5.0
FONT_DIFF_REL_MAX = 0.30
HALF_FACTOR = 0.5
FONT_ROUND_DIGITS = 1

# --- Inkscape SVG -> EMF bridge constants ---
DEFAULT_EMF_DPI = 600
INKSCAPE_TIMEOUT_S = 120

# --- WCAG 2.2 sRGB & CIE-L* accessibility constants ---
DEFAULT_BG_HEX = "#FFFFFF"
WCAG_GRAPHICAL_MIN_CONTRAST = 3.0
DEFAULT_MIN_DELTA_L = 10.0
HEX_COLOR_LEN = 6
HEX_BASE = 16
HEX_BYTE_INDICES = (0, 2, 4)
HEX_SLICE_LEN = 2
SRGB_LINEAR_THRESHOLD = 0.04045
SRGB_LINEAR_DIVISOR = 12.92
SRGB_GAMMA_OFFSET = 0.055
SRGB_GAMMA_DIVISOR = 1.055
SRGB_GAMMA_EXP = 2.4
WCAG_L_R = 0.2126
WCAG_L_G = 0.7152
WCAG_L_B = 0.0722
WCAG_CONTRAST_OFFSET = 0.05
CIE_DELTA_NUM = 6.0
CIE_DELTA_DEN = 29.0
CIE_OFFSET_NUM = 4.0
CIE_L_SCALE = 116.0
CIE_L_SHIFT = 16.0
CIE_CUBE_EXP = 3
CIE_CBRT_EXP = 1.0 / 3.0
CIE_LINEAR_DEN_MULT = 3.0
MIN_VALID_CONTRAST = 1.0
ROUND_LUM_DIGITS = 6
ROUND_SCORE_DIGITS = 3

# --- Pure-stdlib PPTX 2D affine canvas-overflow constants ---
EMU_PER_INCH = 914400.0
DEFAULT_SLIDE_CX_EMU = 12192000
DEFAULT_SLIDE_CY_EMU = 6858000
OOXML_ROT_PER_DEG = 60000.0
SUB_EMU_ROUND_TOL = 1e-6
DEFAULT_OVERFLOW_TOL_EMU = 0
IDENTITY_AFFINE: Affine2D = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
NEG_ONE_SIGN = -1.0
POS_ONE_SIGN = 1.0
ROUND_INCHES_DIGITS = 4
OOXML_NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
}
LEAF_SHAPE_TAGS = frozenset({"sp", "pic", "cxnSp", "graphicFrame"})
TRUE_ATTR_VALUES = frozenset({"1", "true", "True"})
SLIDE_PATH_RE = re.compile(r"^ppt/slides/slide(\d+)\.xml$")


# ---------------------------------------------------------------------------
# 1. Adaptive 3-Mode Background Text Erasure
# ---------------------------------------------------------------------------

def _box_overlap_ratio(box: BBoxPx, other: BBoxPx) -> float:
    bx0, by0, bx1, by1 = box
    ox0, oy0, ox1, oy1 = other
    area = float(max(0, bx1 - bx0) * max(0, by1 - by0))
    if area <= 0.0:
        return 0.0
    ix0 = max(bx0, ox0)
    iy0 = max(by0, oy0)
    ix1 = min(bx1, ox1)
    iy1 = min(by1, oy1)
    inter = float(max(0, ix1 - ix0) * max(0, iy1 - iy0))
    return inter / area


def _should_skip_box(box: BBoxPx, skip_boxes: Optional[Sequence[BBoxPx]]) -> bool:
    if not skip_boxes:
        return False
    for sb in skip_boxes:
        sbox = (int(sb[0]), int(sb[1]), int(sb[2]), int(sb[3]))
        if _box_overlap_ratio(box, sbox) >= SKIP_OVERLAP_THRESHOLD:
            return True
    return False


def _extract_ring_samples(
    arr: np.ndarray,
    box: BBoxPx,
    ring_px: int,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    h, w = arr.shape[:2]
    x1, y1, x2, y2 = box
    rx1 = max(0, x1 - ring_px)
    ry1 = max(0, y1 - ring_px)
    rx2 = min(w, x2 + ring_px)
    ry2 = min(h, y2 + ring_px)

    patch = arr[ry1:ry2, rx1:rx2]
    mask = np.ones((ry2 - ry1, rx2 - rx1), dtype=bool)
    mask[(y1 - ry1):(y2 - ry1), (x1 - rx1):(x2 - rx1)] = False
    rel_ys, rel_xs = np.nonzero(mask)
    if rel_xs.size == 0:
        empty = np.empty((0,), dtype=np.float64)
        return empty, empty, np.empty((0, RGB_CHANNELS), dtype=np.float64)

    xs_local = (rel_xs + rx1 - x1).astype(np.float64)
    ys_local = (rel_ys + ry1 - y1).astype(np.float64)
    pixels = patch[rel_ys, rel_xs].astype(np.float64)
    if pixels.shape[0] > MAX_RING_SAMPLES:
        idx = np.linspace(0, pixels.shape[0] - 1, MAX_RING_SAMPLES, dtype=np.int64)
        xs_local = xs_local[idx]
        ys_local = ys_local[idx]
        pixels = pixels[idx]
    return xs_local, ys_local, pixels


def _inpaint_high_variance_regions(
    out: np.ndarray,
    mask_high: np.ndarray,
    pre_filled_fallback: np.ndarray,
) -> np.ndarray:
    if importlib.util.find_spec("cv2") is not None:
        import cv2  # noqa: PLC0415

        bgr = out[:, :, ::-1].copy()
        inpainted_bgr = cv2.inpaint(bgr, mask_high, TELEA_INPAINT_RADIUS, cv2.INPAINT_TELEA)
        return inpainted_bgr[:, :, ::-1].copy()

    blurred_pil = Image.fromarray(pre_filled_fallback, mode="RGB").filter(
        ImageFilter.GaussianBlur(radius=PIL_BLUR_FALLBACK_RADIUS)
    )
    blurred_arr = np.asarray(blurred_pil, dtype=np.uint8)
    result = out.copy()
    active = mask_high > 0
    result[active] = blurred_arr[active]
    return result


def _ring_luma_std(ring_rgb: np.ndarray) -> float:
    gray = LUMA_R * ring_rgb[:, 0] + LUMA_G * ring_rgb[:, 1] + LUMA_B * ring_rgb[:, 2]
    return float(np.std(gray))


def _fit_plane_patch(
    xs_local: np.ndarray,
    ys_local: np.ndarray,
    ring_rgb: np.ndarray,
    box_w: int,
    box_h: int,
) -> np.ndarray:
    design = np.column_stack([xs_local, ys_local, np.ones_like(xs_local)])
    coeffs, _, _, _ = np.linalg.lstsq(design, ring_rgb, rcond=None)
    yg, xg = np.mgrid[0:box_h, 0:box_w]
    pred = (
        xg[:, :, None].astype(np.float64) * coeffs[0]
        + yg[:, :, None].astype(np.float64) * coeffs[1]
        + coeffs[2]
    )
    return np.rint(np.clip(pred, RGB_MIN_VAL, RGB_MAX_VAL)).astype(np.uint8)


def _clamp_box_xyxy(raw_box: BBoxPx, width: int, height: int) -> Optional[BBoxPx]:
    x1 = max(0, min(width, int(raw_box[0])))
    y1 = max(0, min(height, int(raw_box[1])))
    x2 = max(0, min(width, int(raw_box[2])))
    y2 = max(0, min(height, int(raw_box[3])))
    if x2 <= x1 or y2 <= y1:
        return None
    return (x1, y1, x2, y2)


def adaptive_erase_text_regions(
    img_rgb: Union[Image.Image, np.ndarray],
    boxes_xyxy: Sequence[BBoxPx],
    skip_boxes: Optional[Sequence[BBoxPx]] = None,
    ring_px: int = DEFAULT_RING_PX,
) -> Union[Image.Image, np.ndarray]:
    """
    Erase text boxes with 3-mode background reconstruction based on outer ring std:
      - ring std < 8.0: solid ring RGB mean
      - 8.0 <= ring std < 20.0: 3-channel 2D linear least-squares plane (np.linalg.lstsq)
      - ring std >= 20.0: OpenCV Telea inpaint with PIL GaussianBlur fallback if cv2 absent

    Boxes overlapping any entry in ``skip_boxes`` by >= 50% are preserved untouched.
    Accepts either a PIL RGB Image or an ``(H, W, 3)`` uint8 RGB NumPy array and returns
    the same type.
    """
    if ring_px < 1:
        raise ValueError(f"ring_px must be >= 1, got {ring_px}.")
    is_pil = isinstance(img_rgb, Image.Image)
    if is_pil:
        arr = np.asarray(img_rgb.convert("RGB"), dtype=np.uint8)
    else:
        arr = np.asarray(img_rgb, dtype=np.uint8)
        if arr.ndim != RGB_CHANNELS or arr.shape[2] != RGB_CHANNELS:
            raise ValueError(f"img_rgb array must have shape (H, W, 3), got {arr.shape}.")

    h, w = arr.shape[:2]
    out = arr.copy()
    fallback_buf = arr.copy()
    mask_high = np.zeros((h, w), dtype=np.uint8)
    has_high_variance = False

    for raw_box in boxes_xyxy:
        clamped = _clamp_box_xyxy(raw_box, w, h)
        if clamped is None or _should_skip_box(clamped, skip_boxes):
            continue
        x1, y1, x2, y2 = clamped
        xs_local, ys_local, ring_rgb = _extract_ring_samples(arr, clamped, ring_px)
        if ring_rgb.shape[0] == 0:
            continue

        ring_std = _ring_luma_std(ring_rgb)
        mean_rgb = np.rint(np.clip(ring_rgb.mean(axis=0), RGB_MIN_VAL, RGB_MAX_VAL)).astype(np.uint8)

        if ring_std < RING_STD_SOLID_MAX:
            out[y1:y2, x1:x2] = mean_rgb
            fallback_buf[y1:y2, x1:x2] = mean_rgb
        elif ring_std < RING_STD_PLANE_MAX and ring_rgb.shape[0] >= MIN_PLANE_POINTS:
            patch_u8 = _fit_plane_patch(xs_local, ys_local, ring_rgb, x2 - x1, y2 - y1)
            out[y1:y2, x1:x2] = patch_u8
            fallback_buf[y1:y2, x1:x2] = patch_u8
        else:
            has_high_variance = True
            mask_high[y1:y2, x1:x2] = MASK_ACTIVE_VAL
            fallback_buf[y1:y2, x1:x2] = mean_rgb

    if has_high_variance:
        out = _inpaint_high_variance_regions(out, mask_high, fallback_buf)

    return Image.fromarray(out, mode="RGB") if is_pil else out


# ---------------------------------------------------------------------------
# 2. Visual CJK/ASCII em-Width Font Estimation & Union-Find Clustering
# ---------------------------------------------------------------------------

class _UnionFind:
    def __init__(self, count: int) -> None:
        self._parent = list(range(count))

    def find(self, idx: int) -> int:
        root = idx
        while self._parent[root] != root:
            root = self._parent[root]
        curr = idx
        while self._parent[curr] != root:
            nxt = self._parent[curr]
            self._parent[curr] = root
            curr = nxt
        return root

    def union(self, a: int, b: int) -> None:
        ra = self.find(a)
        rb = self.find(b)
        if ra != rb:
            if ra < rb:
                self._parent[rb] = ra
            else:
                self._parent[ra] = rb


def _visual_em_length(text: str) -> float:
    total = 0.0
    for ch in text:
        if ch.isspace():
            total += EM_WIDTH_SPACE
        elif ch.isascii() and ch.isalnum():
            total += EM_WIDTH_ASCII_ALNUM
        elif ch.isascii():
            total += EM_WIDTH_ASCII_SYM
        else:
            total += EM_WIDTH_CJK
    return max(MIN_VISUAL_EM_LEN, total)


def _extract_box_xywh(item: Dict[str, Any]) -> Tuple[float, float, float, float]:
    if "bbox" in item:
        bx, by, bw, bh = item["bbox"]
        x, y, w, h = float(bx), float(by), float(bw), float(bh)
    elif "bbox_xyxy" in item:
        x1, y1, x2, y2 = item["bbox_xyxy"]
        x, y, w, h = float(x1), float(y1), float(x2) - float(x1), float(y2) - float(y1)
    elif all(k in item for k in ("x", "y", "w", "h")):
        x, y, w, h = float(item["x"]), float(item["y"]), float(item["w"]), float(item["h"])
    else:
        raise ValueError("Each text box entry must provide 'bbox' (x,y,w,h), 'bbox_xyxy', or 'x','y','w','h'.")
    if w <= 0.0 or h <= 0.0:
        raise ValueError(f"Text box width and height must be positive, got w={w}, h={h}.")
    return x, y, w, h


def _estimate_font_pt(
    text: str,
    width: float,
    height: float,
    is_formula: bool,
    pt_ratio: float,
) -> float:
    vis_len = _visual_em_length(text)
    h_frac = FORMULA_HEIGHT_FONT_FRAC if is_formula else HEIGHT_FONT_FRAC
    by_height = height * h_frac
    by_width = (width / vis_len) * WIDTH_FONT_SCALE
    raw_pt = min(by_height, by_width) * pt_ratio
    clamped = max(MIN_FONT_PT, min(MAX_FONT_PT, raw_pt))
    return round(clamped, FONT_ROUND_DIGITS)


def _should_cluster_boxes(
    box_a: Tuple[float, float, float, float],
    font_a: float,
    box_b: Tuple[float, float, float, float],
    font_b: float,
) -> bool:
    ax, ay, aw, ah = box_a
    bx, by, bw, bh = box_b

    diff = abs(font_a - font_b)
    avg = HALF_FACTOR * (font_a + font_b)
    font_close = (diff < FONT_DIFF_ABS_MAX_PT) or (avg > 0.0 and (diff / avg) < FONT_DIFF_REL_MAX)
    if not font_close:
        return False

    min_h = min(ah, bh)
    horiz_overlap = not (ax + aw < bx or bx + bw < ax)
    vert_gap = max(0.0, max(ay, by) - min(ay + ah, by + bh))
    if horiz_overlap and vert_gap < VERT_CLUSTER_GAP_FRAC * min_h:
        return True

    vert_overlap = not (ay + ah < by or by + bh < ay)
    horiz_gap = max(0.0, max(ax, bx) - min(ax + aw, bx + bw))
    if vert_overlap and horiz_gap < HORIZ_CLUSTER_GAP_FRAC * min_h:
        return True

    return False


def unify_text_box_fonts(
    boxes_with_text: Sequence[Dict[str, Any]],
    pt_ratio: float = DEFAULT_PT_RATIO,
) -> List[Dict[str, Any]]:
    """
    Estimate dual-constraint CJK/ASCII visual em-width font sizes for OCR text boxes
    and unify neighboring vertical-column or horizontal-row boxes via union-find
    clustering using each cluster's median font size (pt).
    """
    if pt_ratio <= 0.0:
        raise ValueError(f"pt_ratio must be positive, got {pt_ratio}.")
    n = len(boxes_with_text)
    if n == 0:
        return []

    geoms: List[Tuple[float, float, float, float]] = []
    estimates: List[float] = []
    for item in boxes_with_text:
        if "text" not in item:
            raise ValueError("Each text box entry must include a 'text' field.")
        geom = _extract_box_xywh(item)
        is_formula = bool(item["is_formula"]) if "is_formula" in item else False
        est_pt = _estimate_font_pt(str(item["text"]), geom[2], geom[3], is_formula, pt_ratio)
        geoms.append(geom)
        estimates.append(est_pt)

    uf = _UnionFind(n)
    for i in range(n):
        for j in range(i + 1, n):
            if _should_cluster_boxes(geoms[i], estimates[i], geoms[j], estimates[j]):
                uf.union(i, j)

    groups: Dict[int, List[int]] = {}
    for idx in range(n):
        root = uf.find(idx)
        if root not in groups:
            groups[root] = []
        groups[root].append(idx)

    root_to_cid = {root: cid for cid, root in enumerate(sorted(groups.keys()))}
    root_to_median = {
        root: round(float(statistics.median(estimates[m] for m in members)), FONT_ROUND_DIGITS)
        for root, members in groups.items()
    }

    results: List[Dict[str, Any]] = []
    for idx, item in enumerate(boxes_with_text):
        root = uf.find(idx)
        row = dict(item)
        row["estimated_font_pt"] = estimates[idx]
        row["unified_font_pt"] = root_to_median[root]
        row["cluster_id"] = root_to_cid[root]
        results.append(row)
    return results


# ---------------------------------------------------------------------------
# 3. Inkscape SVG -> 600 DPI Editable EMF Vector Bridge
# ---------------------------------------------------------------------------

def svg_to_emf(
    svg_path: Union[str, Path],
    emf_path: Union[str, Path],
    dpi: int = DEFAULT_EMF_DPI,
    inkscape_bin: Optional[str] = None,
) -> Path:
    """
    Convert an SVG diagram into a 600 DPI Enhanced Metafile (.emf) via Inkscape CLI
    (``--export-type=emf --export-dpi=<dpi>``) so PowerPoint can ungroup it via
    'Convert to Shape'. Raises a clear, actionable RuntimeError if Inkscape is absent.
    """
    if dpi <= 0:
        raise ValueError(f"dpi must be positive, got {dpi}.")
    src = Path(svg_path)
    dst = Path(emf_path)
    if not src.is_file():
        raise FileNotFoundError(f"Source SVG file not found: {src}")

    resolved_bin: Optional[str]
    if inkscape_bin is not None:
        candidate = Path(inkscape_bin)
        resolved_bin = str(candidate) if candidate.is_file() else shutil.which(inkscape_bin)
    else:
        resolved_bin = shutil.which("inkscape")

    if not resolved_bin:
        raise RuntimeError(
            "Inkscape CLI executable was not found on PATH; cannot run "
            f"`inkscape --export-type=emf --export-dpi={int(dpi)}`. "
            "Install Inkscape (e.g. `conda install -c conda-forge inkscape`, "
            "`apt install inkscape`, or https://inkscape.org) and add it to PATH."
        )

    dst.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        resolved_bin,
        str(src),
        "--export-type=emf",
        f"--export-filename={dst}",
        f"--export-dpi={int(dpi)}",
    ]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=INKSCAPE_TIMEOUT_S,
        check=False,
    )
    if proc.returncode != 0 or not dst.is_file() or dst.stat().st_size == 0:
        raise RuntimeError(
            f"Inkscape EMF export failed (exit={proc.returncode}): "
            f"{proc.stderr.strip() or proc.stdout.strip() or 'no output written'}"
        )
    return dst


# ---------------------------------------------------------------------------
# 4. Pure-Stdlib sRGB WCAG Contrast & CIE-L* Palette Accessibility Auditor
# ---------------------------------------------------------------------------

def _parse_hex_rgb(value: str) -> RGBTuple:
    norm = value.strip().lstrip("#")
    if len(norm) != HEX_COLOR_LEN:
        raise ValueError(f"Expected 6-digit hex color (#RRGGBB), got {value!r}.")
    try:
        r = int(norm[HEX_BYTE_INDICES[0] : HEX_BYTE_INDICES[0] + HEX_SLICE_LEN], HEX_BASE)
        g = int(norm[HEX_BYTE_INDICES[1] : HEX_BYTE_INDICES[1] + HEX_SLICE_LEN], HEX_BASE)
        b = int(norm[HEX_BYTE_INDICES[2] : HEX_BYTE_INDICES[2] + HEX_SLICE_LEN], HEX_BASE)
    except ValueError as exc:
        raise ValueError(f"Invalid hex color {value!r}.") from exc
    return (r, g, b)


def _format_hex_rgb(rgb: RGBTuple) -> str:
    return f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"


def _srgb_channel_to_linear(channel: int) -> float:
    norm = float(channel) / RGB_MAX_VAL
    if norm <= SRGB_LINEAR_THRESHOLD:
        return norm / SRGB_LINEAR_DIVISOR
    return ((norm + SRGB_GAMMA_OFFSET) / SRGB_GAMMA_DIVISOR) ** SRGB_GAMMA_EXP


def _wcag_relative_luminance(rgb: RGBTuple) -> float:
    r_lin = _srgb_channel_to_linear(rgb[0])
    g_lin = _srgb_channel_to_linear(rgb[1])
    b_lin = _srgb_channel_to_linear(rgb[2])
    return WCAG_L_R * r_lin + WCAG_L_G * g_lin + WCAG_L_B * b_lin


def _wcag_contrast_ratio(rgb_a: RGBTuple, rgb_b: RGBTuple) -> float:
    lum_a = _wcag_relative_luminance(rgb_a)
    lum_b = _wcag_relative_luminance(rgb_b)
    hi = max(lum_a, lum_b)
    lo = min(lum_a, lum_b)
    return (hi + WCAG_CONTRAST_OFFSET) / (lo + WCAG_CONTRAST_OFFSET)


def _cie_lstar(rgb: RGBTuple) -> float:
    lum = _wcag_relative_luminance(rgb)
    delta = CIE_DELTA_NUM / CIE_DELTA_DEN
    if lum > (delta ** CIE_CUBE_EXP):
        f_val = lum ** CIE_CBRT_EXP
    else:
        f_val = lum / (CIE_LINEAR_DEN_MULT * delta * delta) + CIE_OFFSET_NUM / CIE_DELTA_DEN
    return CIE_L_SCALE * f_val - CIE_L_SHIFT


def audit_palette_accessibility(
    hex_colors: Iterable[str],
    bg_hex: str = DEFAULT_BG_HEX,
    min_contrast: float = WCAG_GRAPHICAL_MIN_CONTRAST,
    min_delta_l: float = DEFAULT_MIN_DELTA_L,
) -> Dict[str, Any]:
    """
    Audit a list of hex colors against ``bg_hex`` using exact WCAG 2.2 sRGB
    contrast ratios and pairwise CIE-L* lightness deltas (``min_delta_L``) for
    grayscale print legibility. Pure Python standard library.
    """
    if not math.isfinite(min_contrast) or min_contrast <= MIN_VALID_CONTRAST:
        raise ValueError(f"min_contrast must be finite and > 1.0, got {min_contrast}.")
    if not math.isfinite(min_delta_l) or min_delta_l <= 0.0:
        raise ValueError(f"min_delta_l must be finite and > 0.0, got {min_delta_l}.")

    raw_list = list(hex_colors)
    if not raw_list:
        raise ValueError("hex_colors must contain at least one color.")

    bg_rgb = _parse_hex_rgb(bg_hex)
    bg_canonical = _format_hex_rgb(bg_rgb)
    parsed_rgbs = [_parse_hex_rgb(c) for c in raw_list]
    canonical_hexes = [_format_hex_rgb(rgb) for rgb in parsed_rgbs]

    color_records: List[Dict[str, Any]] = []
    failing_contrast: List[str] = []
    lstar_vals: List[float] = []
    contrast_vals: List[float] = []

    for hex_str, rgb in zip(canonical_hexes, parsed_rgbs):
        lum = _wcag_relative_luminance(rgb)
        lstar = _cie_lstar(rgb)
        cr = _wcag_contrast_ratio(rgb, bg_rgb)
        c_pass = cr >= min_contrast
        lstar_vals.append(lstar)
        contrast_vals.append(cr)
        if not c_pass:
            failing_contrast.append(hex_str)
        color_records.append(
            {
                "hex": hex_str,
                "rgb": list(rgb),
                "relative_luminance": round(lum, ROUND_LUM_DIGITS),
                "cie_lstar": round(lstar, ROUND_SCORE_DIGITS),
                "contrast_vs_bg": round(cr, ROUND_SCORE_DIGITS),
                "contrast_pass": c_pass,
            }
        )

    pair_records: List[Dict[str, Any]] = []
    failing_pairs: List[Dict[str, Any]] = []
    deltas: List[float] = []

    for idx_a, idx_b in itertools.combinations(range(len(parsed_rgbs)), 2):
        delta_l = abs(lstar_vals[idx_a] - lstar_vals[idx_b])
        deltas.append(delta_l)
        g_pass = delta_l >= min_delta_l
        rec = {
            "first_hex": canonical_hexes[idx_a],
            "second_hex": canonical_hexes[idx_b],
            "delta_L": round(delta_l, ROUND_SCORE_DIGITS),
            "pairwise_contrast": round(_wcag_contrast_ratio(parsed_rgbs[idx_a], parsed_rgbs[idx_b]), ROUND_SCORE_DIGITS),
            "grayscale_pass": g_pass,
        }
        pair_records.append(rec)
        if not g_pass:
            failing_pairs.append(rec)

    min_delta_observed = round(min(deltas), ROUND_SCORE_DIGITS) if deltas else None
    contrast_passed = len(failing_contrast) == 0
    grayscale_passed = len(failing_pairs) == 0

    return {
        "passed": contrast_passed and grayscale_passed,
        "contrast_passed": contrast_passed,
        "grayscale_passed": grayscale_passed,
        "background": bg_canonical,
        "min_contrast_threshold": min_contrast,
        "min_delta_l_threshold": min_delta_l,
        "min_contrast_observed": round(min(contrast_vals), ROUND_SCORE_DIGITS),
        "min_delta_L": min_delta_observed,
        "colors": color_records,
        "pairs": pair_records,
        "failing_contrast_colors": failing_contrast,
        "failing_grayscale_pairs": failing_pairs,
    }


# ---------------------------------------------------------------------------
# 5. Pure-Stdlib PPTX 2D Affine Canvas-Overflow Auditor
# ---------------------------------------------------------------------------

def _local_tag(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _xml_int_attr(elem: ET.Element, key: str, default_val: int) -> int:
    raw = elem.attrib.get(key)
    return int(raw) if raw is not None else default_val


def _compose_affine(parent: Affine2D, child: Affine2D) -> Affine2D:
    a, b, c, d, e, f = parent
    g, h, i, j, k, m = child
    return (
        a * g + c * h,
        b * g + d * h,
        a * i + c * j,
        b * i + d * j,
        a * k + c * m + e,
        b * k + d * m + f,
    )


def _orientation_affine(
    xfrm: Optional[ET.Element],
    left: float,
    top: float,
    width: float,
    height: float,
) -> Affine2D:
    if xfrm is None:
        return IDENTITY_AFFINE
    rot_raw = _xml_int_attr(xfrm, "rot", 0)
    angle_rad = math.radians(float(rot_raw) / OOXML_ROT_PER_DEG)
    flip_h = NEG_ONE_SIGN if xfrm.attrib.get("flipH") in TRUE_ATTR_VALUES else POS_ONE_SIGN
    flip_v = NEG_ONE_SIGN if xfrm.attrib.get("flipV") in TRUE_ATTR_VALUES else POS_ONE_SIGN
    cos_a = math.cos(angle_rad)
    sin_a = math.sin(angle_rad)
    a = cos_a * flip_h
    b = sin_a * flip_h
    c = -sin_a * flip_v
    d = cos_a * flip_v
    cx = left + width * HALF_FACTOR
    cy = top + height * HALF_FACTOR
    return (a, b, c, d, cx - a * cx - c * cy, cy - b * cx - d * cy)


def _group_affine(grp_node: ET.Element) -> Affine2D:
    xfrm = grp_node.find("./p:grpSpPr/a:xfrm", OOXML_NS)
    if xfrm is None:
        return IDENTITY_AFFINE
    off = xfrm.find("a:off", OOXML_NS)
    ext = xfrm.find("a:ext", OOXML_NS)
    ch_off = xfrm.find("a:chOff", OOXML_NS)
    ch_ext = xfrm.find("a:chExt", OOXML_NS)
    if off is None or ext is None or ch_off is None or ch_ext is None:
        return IDENTITY_AFFINE

    gx = float(_xml_int_attr(off, "x", 0))
    gy = float(_xml_int_attr(off, "y", 0))
    gw = float(_xml_int_attr(ext, "cx", 0))
    gh = float(_xml_int_attr(ext, "cy", 0))
    chx = float(_xml_int_attr(ch_off, "x", 0))
    chy = float(_xml_int_attr(ch_off, "y", 0))
    chw = float(_xml_int_attr(ch_ext, "cx", 0))
    chh = float(_xml_int_attr(ch_ext, "cy", 0))
    sx = (gw / chw) if chw > 0.0 else POS_ONE_SIGN
    sy = (gh / chh) if chh > 0.0 else POS_ONE_SIGN
    mapping: Affine2D = (sx, 0.0, 0.0, sy, gx - sx * chx, gy - sy * chy)
    return _compose_affine(_orientation_affine(xfrm, gx, gy, gw, gh), mapping)


def _find_leaf_xfrm(node: ET.Element) -> Optional[ET.Element]:
    xfrm = node.find("./p:spPr/a:xfrm", OOXML_NS)
    if xfrm is not None:
        return xfrm
    xfrm = node.find("./p:xfrm", OOXML_NS)
    if xfrm is not None:
        return xfrm
    xfrm = node.find(".//a:xfrm", OOXML_NS)
    if xfrm is not None:
        return xfrm
    return node.find(".//p:xfrm", OOXML_NS)


def _leaf_shape_name(node: ET.Element, fallback_kind: str) -> str:
    c_nv = node.find(".//p:cNvPr", OOXML_NS)
    if c_nv is not None:
        nm = c_nv.attrib.get("name")
        if nm:
            return nm
    return fallback_kind


def _transformed_bbox_emu(
    left: float,
    top: float,
    width: float,
    height: float,
    transform: Affine2D,
) -> Tuple[int, int, int, int]:
    a, b, c, d, e, f = transform
    corners = [
        (a * x + c * y + e, b * x + d * y + f)
        for x in (left, left + width)
        for y in (top, top + height)
    ]
    min_x = math.floor(min(pt[0] for pt in corners) + SUB_EMU_ROUND_TOL)
    min_y = math.floor(min(pt[1] for pt in corners) + SUB_EMU_ROUND_TOL)
    max_x = math.ceil(max(pt[0] for pt in corners) - SUB_EMU_ROUND_TOL)
    max_y = math.ceil(max(pt[1] for pt in corners) - SUB_EMU_ROUND_TOL)
    return (min_x, min_y, max_x, max_y)


def _read_slide_size_emu(zf: zipfile.ZipFile) -> Tuple[int, int]:
    if "ppt/presentation.xml" not in zf.namelist():
        return (DEFAULT_SLIDE_CX_EMU, DEFAULT_SLIDE_CY_EMU)
    root = ET.fromstring(zf.read("ppt/presentation.xml"))
    sld_sz = root.find(".//p:sldSz", OOXML_NS)
    if sld_sz is None:
        return (DEFAULT_SLIDE_CX_EMU, DEFAULT_SLIDE_CY_EMU)
    cx = _xml_int_attr(sld_sz, "cx", DEFAULT_SLIDE_CX_EMU)
    cy = _xml_int_attr(sld_sz, "cy", DEFAULT_SLIDE_CY_EMU)
    return (cx, cy)


def _collect_transformed_shapes(
    node: ET.Element,
    parent_xfrm: Affine2D,
    is_root_tree: bool = False,
) -> List[Tuple[str, str, Tuple[int, int, int, int]]]:
    tag_name = _local_tag(node.tag)
    if tag_name == "grpSp" and not is_root_tree:
        next_xfrm = _compose_affine(parent_xfrm, _group_affine(node))
        collected: List[Tuple[str, str, Tuple[int, int, int, int]]] = []
        for child in node:
            collected.extend(_collect_transformed_shapes(child, next_xfrm, False))
        return collected

    if tag_name in LEAF_SHAPE_TAGS:
        xfrm = _find_leaf_xfrm(node)
        if xfrm is None:
            return []
        off = xfrm.find("a:off", OOXML_NS)
        ext = xfrm.find("a:ext", OOXML_NS)
        if off is None or ext is None:
            return []
        left = float(_xml_int_attr(off, "x", 0))
        top = float(_xml_int_attr(off, "y", 0))
        width = float(_xml_int_attr(ext, "cx", 0))
        height = float(_xml_int_attr(ext, "cy", 0))
        total_xfrm = _compose_affine(
            parent_xfrm, _orientation_affine(xfrm, left, top, width, height)
        )
        bbox_emu = _transformed_bbox_emu(left, top, width, height, total_xfrm)
        return [(_leaf_shape_name(node, tag_name), tag_name, bbox_emu)]

    collected = []
    for child in node:
        collected.extend(_collect_transformed_shapes(child, parent_xfrm, False))
    return collected


def audit_pptx_affine_bounds(
    pptx_path: Union[str, Path],
    tolerance_emu: int = DEFAULT_OVERFLOW_TOL_EMU,
) -> Dict[str, Any]:
    """
    Pure-stdlib ZIP/XML auditor computing exact 2D affine transforms (including nested
    ``p:grpSp`` scaling/offsets, ``rot`` angles in 1/60000 deg, and ``flipH``/``flipV``)
    for every shape in a ``.pptx`` package to detect slide canvas overflow.
    """
    if tolerance_emu < 0:
        raise ValueError(f"tolerance_emu must be >= 0, got {tolerance_emu}.")
    src = Path(pptx_path)
    if not src.is_file():
        raise FileNotFoundError(f"PPTX file not found: {src}")

    overflow_violations: List[Dict[str, Any]] = []
    total_shapes = 0

    with zipfile.ZipFile(src, "r") as zf:
        slide_cx, slide_cy = _read_slide_size_emu(zf)
        slide_entries: List[Tuple[int, str]] = []
        for name in zf.namelist():
            match = SLIDE_PATH_RE.match(name)
            if match:
                slide_entries.append((int(match.group(1)), name))
        slide_entries.sort(key=lambda pair: pair[0])

        for slide_no, slide_xml_path in slide_entries:
            root = ET.fromstring(zf.read(slide_xml_path))
            sp_tree = root.find(".//p:spTree", OOXML_NS)
            if sp_tree is None:
                continue

            shapes = _collect_transformed_shapes(sp_tree, IDENTITY_AFFINE, True)
            total_shapes += len(shapes)
            for shape_name, tag_name, (bx0, by0, bx1, by1) in shapes:
                edges: List[str] = []
                ov_emu = 0
                if bx0 < -tolerance_emu:
                    edges.append("left")
                    ov_emu = max(ov_emu, -bx0)
                if by0 < -tolerance_emu:
                    edges.append("top")
                    ov_emu = max(ov_emu, -by0)
                if bx1 > slide_cx + tolerance_emu:
                    edges.append("right")
                    ov_emu = max(ov_emu, bx1 - slide_cx)
                if by1 > slide_cy + tolerance_emu:
                    edges.append("bottom")
                    ov_emu = max(ov_emu, by1 - slide_cy)

                if edges:
                    overflow_violations.append(
                        {
                            "slide": slide_no,
                            "shape_name": shape_name,
                            "kind": tag_name,
                            "bounds_emu": [bx0, by0, bx1, by1],
                            "bounds_in": [
                                round(bx0 / EMU_PER_INCH, ROUND_INCHES_DIGITS),
                                round(by0 / EMU_PER_INCH, ROUND_INCHES_DIGITS),
                                round(bx1 / EMU_PER_INCH, ROUND_INCHES_DIGITS),
                                round(by1 / EMU_PER_INCH, ROUND_INCHES_DIGITS),
                            ],
                            "overflow_edges": edges,
                            "max_overflow_in": round(ov_emu / EMU_PER_INCH, ROUND_INCHES_DIGITS),
                        }
                    )

    return {
        "pptx_path": str(src),
        "passed": len(overflow_violations) == 0,
        "slide_count": len(slide_entries),
        "slide_width_emu": slide_cx,
        "slide_height_emu": slide_cy,
        "slide_width_in": round(slide_cx / EMU_PER_INCH, ROUND_INCHES_DIGITS),
        "slide_height_in": round(slide_cy / EMU_PER_INCH, ROUND_INCHES_DIGITS),
        "total_shapes_checked": total_shapes,
        "overflow_count": len(overflow_violations),
        "overflow_violations": overflow_violations,
    }
