#!/usr/bin/env python3
"""Unit and negative-control tests for AWF FigPPT (build-editable-figure-pptx@1.0.0-rc.3)."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

from pptx import Presentation
from pptx.util import Inches

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from editable_figure_pptx_kit import (  # noqa: E402
    audit_pptx_editable_shapes,
    save_presentation_with_uniform_font,
)
from ppt_3d_and_vector_helpers import (  # noqa: E402
    PT_PER_INCH,
    add_native_arrow_connector,
    add_rounded_callout_with_arrow,
    draw_native_horizontal_bar_chart,
    inches_to_points,
    verify_pptx_embedded_3d_models,
)

TEST_INCHES_VAL = 2.5
TEST_EXPECTED_PT = 180.0
NEG_INCHES = -0.1
EDGE_ORANGE = (217, 72, 15)
TEXT_BROWN = (124, 45, 18)
BG_CREAM = (255, 247, 237)
EDGE_BLUE = (29, 78, 216)
ARROW_X1 = 1.0
ARROW_Y1 = 1.5
ARROW_X2 = 3.0
ARROW_Y2 = 2.5
CALLOUT_L = 0.5
CALLOUT_T = 0.5
CALLOUT_W = 2.4
CALLOUT_H = 0.65
CHART_L = 0.6
CHART_T = 1.2
CHART_W = 5.8
CHART_H = 2.8
XLIM_MIN = -200.0
XLIM_MAX = 150.0
XTICKS_SAMPLE = (-200.0, -100.0, 0.0, 100.0)
BAR_VALUES = (-174.0, 96.0)
EXPECTED_BARS = 2
EXPECTED_PLOT_L = 2.45
EXPECTED_PLOT_R = 6.40
TOL_FLOAT = 1e-6
TWO_MODELS = 2
ZERO_VIOLATIONS = 0
SLIDE_W_IN = 13.333
SLIDE_H_IN = 7.5
MIN_TEXT_SHAPES = 4


class TestFigPptRc3(unittest.TestCase):
    def test_inches_to_points_and_negative_guard(self) -> None:
        self.assertAlmostEqual(inches_to_points(0.0), 0.0, places=6)
        self.assertAlmostEqual(inches_to_points(1.0), PT_PER_INCH, places=6)
        self.assertAlmostEqual(inches_to_points(TEST_INCHES_VAL), TEST_EXPECTED_PT, places=6)
        with self.assertRaises(ValueError):
            inches_to_points(NEG_INCHES)

    def test_native_arrow_callout_and_horizontal_bar_chart_with_yahei_audit(self) -> None:
        prs = Presentation()
        prs.slide_width = Inches(SLIDE_W_IN)
        prs.slide_height = Inches(SLIDE_H_IN)
        sld = prs.slides.add_slide(prs.slide_layouts[6])
        conn = add_native_arrow_connector(sld, ARROW_X1, ARROW_Y1, ARROW_X2, ARROW_Y2, EDGE_ORANGE, dashed=True)
        xml_str = conn._element.xml
        self.assertIn('type="triangle"', xml_str)
        self.assertIn('val="dash"', xml_str)

        shp = add_rounded_callout_with_arrow(
            sld,
            CALLOUT_L,
            CALLOUT_T,
            CALLOUT_W,
            CALLOUT_H,
            "空穴核 DMAC1+\n−395 mV 深坑",
            EDGE_ORANGE,
            TEXT_BROWN,
            BG_CREAM,
            (ARROW_X1, ARROW_Y1),
            (ARROW_X2, ARROW_Y2),
            font_name="Microsoft YaHei",
        )
        self.assertIn("DMAC1+", shp.text_frame.text)

        meta = draw_native_horizontal_bar_chart(
            sld,
            CHART_L,
            CHART_T,
            CHART_W,
            CHART_H,
            "邻近基团静电贡献 (mV)",
            EDGE_ORANGE,
            "静电势贡献 (mV)",
            ("DMAC 邻近", "DTBT 邻近"),
            BAR_VALUES,
            (EDGE_ORANGE, EDGE_BLUE),
            (XLIM_MIN, XLIM_MAX),
            XTICKS_SAMPLE,
            font_name="Microsoft YaHei",
        )
        self.assertEqual(meta["bar_count"], EXPECTED_BARS)
        self.assertAlmostEqual(meta["plot_left_in"], EXPECTED_PLOT_L, delta=TOL_FLOAT)
        self.assertAlmostEqual(meta["plot_right_in"], EXPECTED_PLOT_R, delta=TOL_FLOAT)

        with tempfile.TemporaryDirectory() as tmp:
            out_pptx = Path(tmp) / "test_yahei_native.pptx"
            save_presentation_with_uniform_font(prs, out_pptx, font_name="Microsoft YaHei")
            rep = audit_pptx_editable_shapes(
                out_pptx, min_text_shapes_per_slide=MIN_TEXT_SHAPES, require_font="Microsoft YaHei"
            )
            self.assertTrue(rep["passed"])
            self.assertEqual(len(rep["trns_black_violations"]), ZERO_VIOLATIONS)
            self.assertEqual(rep["all_xml_typefaces"], ["Microsoft YaHei"])

        with self.assertRaises(ValueError):
            add_native_arrow_connector(sld, ARROW_X1, ARROW_Y1, ARROW_X2, ARROW_Y2, EDGE_ORANGE, width_pt=0.0)
        with self.assertRaises(ValueError):
            add_rounded_callout_with_arrow(
                sld, CALLOUT_L, CALLOUT_T, 0.0, CALLOUT_H, "bad", EDGE_ORANGE, TEXT_BROWN, BG_CREAM, (0.0, 0.0), (1.0, 1.0)
            )
        with self.assertRaises(ValueError):
            draw_native_horizontal_bar_chart(
                sld, CHART_L, CHART_T, CHART_W, CHART_H, "t", EDGE_ORANGE, "x",
                ("A",), BAR_VALUES, (EDGE_ORANGE,), (XLIM_MIN, XLIM_MAX), XTICKS_SAMPLE,
            )
        with self.assertRaises(ValueError):
            draw_native_horizontal_bar_chart(
                sld, CHART_L, CHART_T, CHART_W, CHART_H, "t", EDGE_ORANGE, "x",
                ("A", "B"), BAR_VALUES, (EDGE_ORANGE, EDGE_BLUE), (XLIM_MAX, XLIM_MIN), XTICKS_SAMPLE,
            )

    def test_verify_pptx_embedded_3d_models_positive_and_negative(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            empty_pptx = Path(tmp) / "no_3d.pptx"
            Presentation().save(empty_pptx)
            with self.assertRaises(ValueError):
                verify_pptx_embedded_3d_models(empty_pptx, min_models=1)
            with self.assertRaises(ValueError):
                verify_pptx_embedded_3d_models(empty_pptx, min_models=0)

            with_3d = Path(tmp) / "with_3d.pptx"
            with zipfile.ZipFile(empty_pptx, "r") as zin, zipfile.ZipFile(with_3d, "w") as zout:
                for item in zin.infolist():
                    zout.writestr(item, zin.read(item.filename))
                zout.writestr("ppt/media/model3d1.glb", b"glTF\x02\x00\x00\x00")
                zout.writestr("ppt/media/model3d2.glb", b"glTF\x02\x00\x00\x00")

            res = verify_pptx_embedded_3d_models(with_3d, min_models=TWO_MODELS)
            self.assertEqual(res["embedded_3d_count"], TWO_MODELS)
            self.assertEqual(
                res["embedded_3d_paths"],
                ["ppt/media/model3d1.glb", "ppt/media/model3d2.glb"],
            )


if __name__ == "__main__":
    unittest.main()
