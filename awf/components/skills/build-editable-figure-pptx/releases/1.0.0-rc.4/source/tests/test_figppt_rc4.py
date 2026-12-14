#!/usr/bin/env python3
"""Unit and negative-control tests for AWF FigPPT (build-editable-figure-pptx@1.0.0-rc.4)."""

from __future__ import annotations

from pathlib import Path
import statistics
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET
import zipfile

import numpy as np
from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from editable_figure_pptx_kit import erase_rects  # noqa: E402
from vector_and_background_kit import (  # noqa: E402
    DEFAULT_EMF_DPI,
    DEFAULT_MIN_DELTA_L,
    EMU_PER_INCH,
    WCAG_GRAPHICAL_MIN_CONTRAST,
    adaptive_erase_text_regions,
    audit_palette_accessibility,
    audit_pptx_affine_bounds,
    svg_to_emf,
    unify_text_box_fonts,
)

# --- Synthetic image & gradient constants ---
IMG_H = 160
IMG_W = 240
GRAD_BASE_R = 60.0
GRAD_BASE_G = 80.0
GRAD_BASE_B = 110.0
GRAD_SLOPE_X = 0.80
GRAD_SLOPE_Y = 0.55
GRAD_SLOPE_B_X = 0.45
RGB_MAX_F = 255.0
ASCII_OFFSET_X = 400.0
DARK_INK_RGB = (12, 14, 16)
SOLID_BG_RGB = (210, 225, 238)
CHECKER_HI = 235
CHECKER_LO = 35
CHECKER_STEP = 4
GRAD_BOX = (70, 50, 150, 82)
SKIP_BOX_INNER = (170, 50, 215, 82)
SKIP_REGION = (165, 45, 220, 88)
RING_PX_TEST = 6
ADAPTIVE_GRAD_MAX_RMSE = 1.0
WHITE_FILL_MIN_RMSE = 50.0
SOLID_MAX_RMSE = 1.0
LUMA_R = 0.299
LUMA_G = 0.587
LUMA_B = 0.114
RING_STD_PLANE_MIN = 8.0
RING_STD_PLANE_MAX = 20.0
ZERO_DIFF = 0

# --- Font unification test constants ---
BOX_V1 = (40.0, 40.0, 160.0, 18.0)
BOX_V2 = (42.0, 62.0, 158.0, 20.0)
BOX_V3 = (41.0, 86.0, 162.0, 22.0)
BOX_H1 = (320.0, 200.0, 80.0, 18.0)
BOX_H2 = (410.0, 201.0, 84.0, 20.0)
BOX_TITLE = (40.0, 320.0, 520.0, 44.0)
NARROW_BOX = (10.0, 10.0, 90.0, 24.0)
MIN_TITLE_BODY_GAP_PT = 10.0
EXPECTED_CLUSTER_COUNT = 3
FONT_TOL_PT = 0.05

# --- Palette accessibility constants ---
WHITE_BG = "#FFFFFF"
YELLOW_LOW_CONTRAST = "#FFFF00"
BLACK_HEX = "#000000"
OKABE_ITO_WHITE_BG = ("#000000", "#0072B2", "#009E73")
ISOLUMINANT_PAIR = ("#0072B2", "#D55E00")
YELLOW_CONTRAST_UPPER = 1.5

# --- PPTX 2D affine canvas constants ---
SLIDE_W_IN = 13.333
SLIDE_H_IN = 7.5
CLEAN_L_IN = 2.0
CLEAN_T_IN = 2.0
CLEAN_W_IN = 3.0
CLEAN_H_IN = 1.5
CLEAN_ROT_DEG = 30.0
ROT_OV_L_IN = 10.8
ROT_OV_T_IN = 0.3
ROT_OV_W_IN = 2.0
ROT_OV_H_IN = 0.4
ROT_OV_DEG = 90.0
ROT_EXPECTED_MIN_OVERFLOW_IN = 0.45
ZERO_OVERFLOW = 0
MIN_CHECKED_SHAPES = 2
GRP_X_IN = 11.2
GRP_Y_IN = 2.0
GRP_W_IN = 2.0
GRP_H_IN = 1.5
GRP_CHILD_X_IN = 1.4
GRP_CHILD_Y_IN = 0.2
GRP_CHILD_W_IN = 1.2
GRP_CHILD_H_IN = 0.8
GRP_SCALE_CH_W_IN = 2.0
GRP_SCALE_CH_H_IN = 1.5
GRP_ROT_60K = 0
NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
BAD_DPI = 0


def _make_linear_gradient_rgb() -> np.ndarray:
    yy, xx = np.mgrid[0:IMG_H, 0:IMG_W].astype(np.float64)
    r = np.clip(GRAD_BASE_R + GRAD_SLOPE_X * xx, 0.0, RGB_MAX_F)
    g = np.clip(GRAD_BASE_G + GRAD_SLOPE_Y * yy, 0.0, RGB_MAX_F)
    b = np.clip(GRAD_BASE_B + GRAD_SLOPE_B_X * xx, 0.0, RGB_MAX_F)
    return np.rint(np.stack([r, g, b], axis=-1)).astype(np.uint8)


def _rmse(arr_a: np.ndarray, arr_b: np.ndarray) -> float:
    diff = arr_a.astype(np.float64) - arr_b.astype(np.float64)
    return float(np.sqrt(np.mean(diff * diff)))


def _inject_grouped_overflow_shape(pptx_path: Path) -> None:
    """Append a real <p:grpSp> with a child shape extending past the right slide edge."""
    with zipfile.ZipFile(pptx_path, "r") as zin:
        items = {info.filename: zin.read(info.filename) for info in zin.infolist()}

    slide_key = "ppt/slides/slide1.xml"
    ET.register_namespace("p", NS_P)
    ET.register_namespace("a", NS_A)
    root = ET.fromstring(items[slide_key])
    sp_tree = root.find(f".//{{{NS_P}}}spTree")
    assert sp_tree is not None

    gx = int(round(GRP_X_IN * EMU_PER_INCH))
    gy = int(round(GRP_Y_IN * EMU_PER_INCH))
    gw = int(round(GRP_W_IN * EMU_PER_INCH))
    gh = int(round(GRP_H_IN * EMU_PER_INCH))
    chw = int(round(GRP_SCALE_CH_W_IN * EMU_PER_INCH))
    chh = int(round(GRP_SCALE_CH_H_IN * EMU_PER_INCH))
    cx = int(round(GRP_CHILD_X_IN * EMU_PER_INCH))
    cy = int(round(GRP_CHILD_Y_IN * EMU_PER_INCH))
    cw = int(round(GRP_CHILD_W_IN * EMU_PER_INCH))
    ch = int(round(GRP_CHILD_H_IN * EMU_PER_INCH))

    grp_xml = (
        f'<p:grpSp xmlns:p="{NS_P}" xmlns:a="{NS_A}">'
        '<p:nvGrpSpPr>'
        '<p:cNvPr id="900" name="OverflowGroup"/>'
        '<p:cNvGrpSpPr/><p:nvPr/>'
        '</p:nvGrpSpPr>'
        '<p:grpSpPr>'
        f'<a:xfrm rot="{GRP_ROT_60K}">'
        f'<a:off x="{gx}" y="{gy}"/><a:ext cx="{gw}" cy="{gh}"/>'
        f'<a:chOff x="0" y="0"/><a:chExt cx="{chw}" cy="{chh}"/>'
        '</a:xfrm>'
        '</p:grpSpPr>'
        '<p:sp>'
        '<p:nvSpPr>'
        '<p:cNvPr id="901" name="GroupedOverflowBox"/>'
        '<p:cNvSpPr/><p:nvPr/>'
        '</p:nvSpPr>'
        '<p:spPr>'
        '<a:xfrm flipH="1">'
        f'<a:off x="{cx}" y="{cy}"/><a:ext cx="{cw}" cy="{ch}"/>'
        '</a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
        '</p:spPr>'
        '</p:sp>'
        '</p:grpSp>'
    )
    sp_tree.append(ET.fromstring(grp_xml))
    items[slide_key] = ET.tostring(root, encoding="utf-8", xml_declaration=True)

    with zipfile.ZipFile(pptx_path, "w", zipfile.ZIP_DEFLATED) as zout:
        for fname, raw in items.items():
            zout.writestr(fname, raw)


class TestFigPptRc4(unittest.TestCase):
    def test_adaptive_gradient_erasure_beats_white_fill_and_respects_skip_boxes(self) -> None:
        clean_grad = _make_linear_gradient_rgb()
        x1, y1, x2, y2 = GRAD_BOX
        sx1, sy1, sx2, sy2 = SKIP_BOX_INNER

        # Verify ring std actually falls inside the 2D least-squares plane band [8, 20)
        ring_patch = clean_grad[y1 - RING_PX_TEST : y2 + RING_PX_TEST, x1 - RING_PX_TEST : x2 + RING_PX_TEST]
        mask = np.ones(ring_patch.shape[:2], dtype=bool)
        mask[RING_PX_TEST : RING_PX_TEST + (y2 - y1), RING_PX_TEST : RING_PX_TEST + (x2 - x1)] = False
        ring_px_rgb = ring_patch[mask].astype(np.float64)
        ring_gray = LUMA_R * ring_px_rgb[:, 0] + LUMA_G * ring_px_rgb[:, 1] + LUMA_B * ring_px_rgb[:, 2]
        ring_std = float(np.std(ring_gray))
        self.assertGreaterEqual(ring_std, RING_STD_PLANE_MIN)
        self.assertLess(ring_std, RING_STD_PLANE_MAX)

        corrupted = clean_grad.copy()
        corrupted[y1:y2, x1:x2] = DARK_INK_RGB
        corrupted[sy1:sy2, sx1:sx2] = DARK_INK_RGB

        erased_arr = adaptive_erase_text_regions(
            corrupted,
            [GRAD_BOX, SKIP_BOX_INNER],
            skip_boxes=[SKIP_REGION],
            ring_px=RING_PX_TEST,
        )
        assert isinstance(erased_arr, np.ndarray)
        adaptive_rmse = _rmse(erased_arr[y1:y2, x1:x2], clean_grad[y1:y2, x1:x2])
        self.assertLess(adaptive_rmse, ADAPTIVE_GRAD_MAX_RMSE)
        # Skipped region must remain 100% untouched
        self.assertEqual(
            int(np.max(np.abs(erased_arr[sy1:sy2, sx1:sx2].astype(np.int32) - corrupted[sy1:sy2, sx1:sx2].astype(np.int32)))),
            ZERO_DIFF,
        )

        # Verify editable_figure_pptx_kit.erase_rects wiring for mode="adaptive" vs mode="solid"
        pil_corrupted = Image.fromarray(corrupted, mode="RGB")
        pil_adaptive = erase_rects(pil_corrupted, [GRAD_BOX], mode="adaptive", ring_px=RING_PX_TEST)
        pil_white = erase_rects(pil_corrupted, [GRAD_BOX], mode="solid")
        adaptive_pil_rmse = _rmse(np.asarray(pil_adaptive)[y1:y2, x1:x2], clean_grad[y1:y2, x1:x2])
        white_rmse = _rmse(np.asarray(pil_white)[y1:y2, x1:x2], clean_grad[y1:y2, x1:x2])
        self.assertLess(adaptive_pil_rmse, ADAPTIVE_GRAD_MAX_RMSE)
        self.assertGreater(white_rmse, WHITE_FILL_MIN_RMSE)
        self.assertLess(adaptive_pil_rmse, white_rmse)

        with self.assertRaises(ValueError):
            erase_rects(pil_corrupted, [GRAD_BOX], mode="invalid_mode")

    def test_adaptive_solid_and_high_texture_modes(self) -> None:
        # Mode 1: solid background (std < 8)
        solid_bg = np.full((IMG_H, IMG_W, 3), SOLID_BG_RGB, dtype=np.uint8)
        x1, y1, x2, y2 = GRAD_BOX
        solid_dirty = solid_bg.copy()
        solid_dirty[y1:y2, x1:x2] = DARK_INK_RGB
        solid_out = adaptive_erase_text_regions(solid_dirty, [GRAD_BOX], ring_px=RING_PX_TEST)
        assert isinstance(solid_out, np.ndarray)
        self.assertLess(_rmse(solid_out[y1:y2, x1:x2], solid_bg[y1:y2, x1:x2]), SOLID_MAX_RMSE)

        # Mode 3: high-variance textured checkerboard (std >= 20 -> cv2 Telea or PIL blur fallback)
        yy, xx = np.mgrid[0:IMG_H, 0:IMG_W]
        checker = (((xx // CHECKER_STEP) + (yy // CHECKER_STEP)) % 2 == 0)
        tex_bg = np.where(checker[:, :, None], CHECKER_HI, CHECKER_LO).astype(np.uint8)
        tex_bg = np.broadcast_to(tex_bg, (IMG_H, IMG_W, 3)).copy()
        tex_dirty = tex_bg.copy()
        tex_dirty[y1:y2, x1:x2] = DARK_INK_RGB
        tex_out = adaptive_erase_text_regions(tex_dirty, [GRAD_BOX], ring_px=RING_PX_TEST)
        assert isinstance(tex_out, np.ndarray)
        self.assertLess(_rmse(tex_out[y1:y2, x1:x2], tex_bg[y1:y2, x1:x2]), _rmse(tex_dirty[y1:y2, x1:x2], tex_bg[y1:y2, x1:x2]))

        with self.assertRaises(ValueError):
            adaptive_erase_text_regions(solid_dirty, [GRAD_BOX], ring_px=0)

    def test_unify_text_box_fonts_vertical_horizontal_and_cjk(self) -> None:
        items = [
            {"bbox": BOX_V1, "text": "吸附能 ΔE"},
            {"bbox": BOX_V2, "text": "过渡态 TS1"},
            {"bbox": BOX_V3, "text": "活化能 Ea"},
            {"bbox": BOX_H1, "text": "300 K"},
            {"bbox": BOX_H2, "text": "400 K"},
            {"bbox": BOX_TITLE, "text": "Catalytic Pathway Overview"},
        ]
        unified = unify_text_box_fonts(items)
        self.assertEqual(len(unified), len(items))

        # Vertical column 0, 1, 2 share one cluster and equal their exact median estimate
        self.assertEqual(unified[0]["cluster_id"], unified[1]["cluster_id"])
        self.assertEqual(unified[1]["cluster_id"], unified[2]["cluster_id"])
        expected_v_med = round(
            float(statistics.median(unified[i]["estimated_font_pt"] for i in (0, 1, 2))), 1
        )
        for idx in (0, 1, 2):
            self.assertAlmostEqual(unified[idx]["unified_font_pt"], expected_v_med, delta=FONT_TOL_PT)

        # Horizontal row 3, 4 share one cluster distinct from vertical column and title
        self.assertEqual(unified[3]["cluster_id"], unified[4]["cluster_id"])
        self.assertNotEqual(unified[3]["cluster_id"], unified[0]["cluster_id"])
        self.assertNotEqual(unified[5]["cluster_id"], unified[0]["cluster_id"])
        self.assertEqual(len({row["cluster_id"] for row in unified}), EXPECTED_CLUSTER_COUNT)

        # Large title keeps a significantly larger font than body labels
        self.assertGreater(
            unified[5]["unified_font_pt"] - unified[0]["unified_font_pt"],
            MIN_TITLE_BODY_GAP_PT,
        )

        # CJK visual em-width constraint shrinks font relative to short ASCII in identical box
        cjk_vs_ascii = unify_text_box_fonts(
            [
                {"bbox": NARROW_BOX, "text": "密度泛函理论计算"},
                {"bbox": (NARROW_BOX[0] + ASCII_OFFSET_X, NARROW_BOX[1], NARROW_BOX[2], NARROW_BOX[3]), "text": "DFT"},
            ]
        )
        self.assertLess(cjk_vs_ascii[0]["estimated_font_pt"], cjk_vs_ascii[1]["estimated_font_pt"])

        with self.assertRaises(ValueError):
            unify_text_box_fonts([{"bbox": (0.0, 0.0, 0.0, 10.0), "text": "bad"}])
        with self.assertRaises(ValueError):
            unify_text_box_fonts(items, pt_ratio=0.0)

    def test_palette_accessibility_wcag_and_cie_lstar(self) -> None:
        # Negative control 1: yellow on white fails WCAG contrast
        bad_yellow = audit_palette_accessibility([YELLOW_LOW_CONTRAST, BLACK_HEX], bg_hex=WHITE_BG)
        self.assertFalse(bad_yellow["passed"])
        self.assertFalse(bad_yellow["contrast_passed"])
        self.assertIn(YELLOW_LOW_CONTRAST, bad_yellow["failing_contrast_colors"])
        self.assertLess(bad_yellow["min_contrast_observed"], YELLOW_CONTRAST_UPPER)

        # Negative control 2: iso-luminant pair fails grayscale CIE-L* delta
        bad_gray = audit_palette_accessibility(ISOLUMINANT_PAIR, bg_hex=WHITE_BG)
        self.assertTrue(bad_gray["contrast_passed"])
        self.assertFalse(bad_gray["grayscale_passed"])
        self.assertFalse(bad_gray["passed"])
        self.assertLess(bad_gray["min_delta_L"], DEFAULT_MIN_DELTA_L)

        # Positive control: Okabe-Ito white-bg palette passes both WCAG >= 3.0 and CIE-L* >= 10.0
        okabe = audit_palette_accessibility(OKABE_ITO_WHITE_BG, bg_hex=WHITE_BG)
        self.assertTrue(okabe["passed"])
        self.assertTrue(okabe["contrast_passed"])
        self.assertTrue(okabe["grayscale_passed"])
        self.assertGreaterEqual(okabe["min_contrast_observed"], WCAG_GRAPHICAL_MIN_CONTRAST)
        self.assertGreaterEqual(okabe["min_delta_L"], DEFAULT_MIN_DELTA_L)

        with self.assertRaises(ValueError):
            audit_palette_accessibility([], bg_hex=WHITE_BG)
        with self.assertRaises(ValueError):
            audit_palette_accessibility(["#ZZZZZZ"], bg_hex=WHITE_BG)

    def test_pptx_affine_bounds_clean_control_and_rotated_grouped_overflow(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)

            # 1. Clean Control: well-contained normal + rotated shapes pass
            clean_pptx = tmp_dir / "clean_control.pptx"
            prs_clean = Presentation()
            prs_clean.slide_width = Inches(SLIDE_W_IN)
            prs_clean.slide_height = Inches(SLIDE_H_IN)
            sld_c = prs_clean.slides.add_slide(prs_clean.slide_layouts[6])
            shp_a = sld_c.shapes.add_shape(
                MSO_SHAPE.RECTANGLE,
                Inches(CLEAN_L_IN),
                Inches(CLEAN_T_IN),
                Inches(CLEAN_W_IN),
                Inches(CLEAN_H_IN),
            )
            shp_a.rotation = CLEAN_ROT_DEG
            sld_c.shapes.add_textbox(
                Inches(CLEAN_L_IN),
                Inches(CLEAN_T_IN + CLEAN_H_IN),
                Inches(CLEAN_W_IN),
                Inches(CLEAN_H_IN),
            )
            prs_clean.save(clean_pptx)

            rep_clean = audit_pptx_affine_bounds(clean_pptx)
            self.assertTrue(rep_clean["passed"])
            self.assertEqual(rep_clean["overflow_count"], ZERO_OVERFLOW)
            self.assertGreaterEqual(rep_clean["total_shapes_checked"], MIN_CHECKED_SHAPES)

            # 2. Rotated-only overflow: unrotated box is inside [0,13.333]x[0,7.5],
            #    but 90-deg rotation swings its top edge past y=0 into negative territory!
            rot_pptx = tmp_dir / "rotated_overflow.pptx"
            prs_rot = Presentation()
            prs_rot.slide_width = Inches(SLIDE_W_IN)
            prs_rot.slide_height = Inches(SLIDE_H_IN)
            sld_r = prs_rot.slides.add_slide(prs_rot.slide_layouts[6])
            rot_shp = sld_r.shapes.add_shape(
                MSO_SHAPE.RECTANGLE,
                Inches(ROT_OV_L_IN),
                Inches(ROT_OV_T_IN),
                Inches(ROT_OV_W_IN),
                Inches(ROT_OV_H_IN),
            )
            rot_shp.rotation = ROT_OV_DEG
            prs_rot.save(rot_pptx)

            rep_rot = audit_pptx_affine_bounds(rot_pptx)
            self.assertFalse(rep_rot["passed"])
            self.assertEqual(rep_rot["overflow_count"], 1)
            self.assertIn("top", rep_rot["overflow_violations"][0]["overflow_edges"])
            self.assertGreater(rep_rot["overflow_violations"][0]["max_overflow_in"], ROT_EXPECTED_MIN_OVERFLOW_IN)

            # 3. Grouped + flipped shape overflow past right edge of slide
            grp_pptx = tmp_dir / "grouped_overflow.pptx"
            prs_grp = Presentation()
            prs_grp.slide_width = Inches(SLIDE_W_IN)
            prs_grp.slide_height = Inches(SLIDE_H_IN)
            prs_grp.slides.add_slide(prs_grp.slide_layouts[6])
            prs_grp.save(grp_pptx)
            _inject_grouped_overflow_shape(grp_pptx)

            rep_grp = audit_pptx_affine_bounds(grp_pptx)
            self.assertFalse(rep_grp["passed"])
            self.assertEqual(rep_grp["overflow_count"], 1)
            self.assertEqual(rep_grp["overflow_violations"][0]["shape_name"], "GroupedOverflowBox")
            self.assertIn("right", rep_grp["overflow_violations"][0]["overflow_edges"])

    def test_svg_to_emf_validation_and_missing_inkscape_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            missing_svg = tmp_dir / "does_not_exist.svg"
            out_emf = tmp_dir / "out.emf"
            with self.assertRaises(FileNotFoundError):
                svg_to_emf(missing_svg, out_emf, dpi=DEFAULT_EMF_DPI)

            valid_svg = tmp_dir / "sample.svg"
            valid_svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"></svg>', encoding="utf-8")
            with self.assertRaises(ValueError):
                svg_to_emf(valid_svg, out_emf, dpi=BAD_DPI)

            with self.assertRaises(RuntimeError) as ctx:
                svg_to_emf(
                    valid_svg,
                    out_emf,
                    dpi=DEFAULT_EMF_DPI,
                    inkscape_bin="nonexistent_inkscape_cli_sentinel",
                )
            self.assertIn("Inkscape", str(ctx.exception))
            self.assertIn("--export-type=emf", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
