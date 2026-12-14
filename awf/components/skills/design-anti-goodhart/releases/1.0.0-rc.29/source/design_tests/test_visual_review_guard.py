"""Unit tests for visual_review_guard.py and hardened design_evidence.py (rc.29).

Covers positive controls, negative controls (TOCTOU tamper, rubber-stamp blacklist,
malformed/empty VLM JSON fail-closed unreviewed, Tier-1 veto, hardened signed review),
and clean controls (zero false positives on legitimate specific observations).
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

SOURCE_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SOURCE_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

import design_evidence
import visual_review_guard as vrg
from design_tests.evidence_fixtures import EvidenceFixture

VALID_VLM_SCORE = 8.5
REVISED_VLM_SCORE = 6.5
OVER_LIMIT_SCORE = 11.5
SAMPLE_IMG_W = 240
SAMPLE_IMG_H = 160
PANEL_A_BOX = (10, 10, 110, 80)
PANEL_B_BOX = (130, 20, 235, 155)
CROP_PAD_PX = 8
SWAP_SEARCH_LIMIT = 32


def _make_sample_artifacts(work_dir: Path) -> tuple[Path, Path]:
    src_path = work_dir / "figure_source.svg"
    src_path.write_text("<svg width='240' height='160'><rect width='240' height='160' fill='white'/></svg>", encoding="utf-8")
    png_path = work_dir / "figure_rendered.png"
    img = Image.new("RGB", (SAMPLE_IMG_W, SAMPLE_IMG_H), "white")
    draw = ImageDraw.Draw(img)
    draw.rectangle([15, 15, 105, 75], fill=(30, 90, 180))
    draw.rectangle([135, 25, 225, 145], fill=(200, 70, 50))
    img.save(png_path, format="PNG")
    return src_path, png_path


def _build_valid_record(src_path: Path, png_path: Path) -> dict:
    hashes = vrg.capture_artifact_hashes(src_path, png_path)
    return {
        "source_sha256": hashes["source_sha256"],
        "rendered_sha256": hashes["rendered_sha256"],
        "reviewed": True,
        "manifest": {
            "shapes": [{"preset": "rightArrow", "end_arrow": "triangle"}],
            "images": ["micrograph_a.png"],
            "formula_inventory": ["E = h nu"],
            "panels": ["a", "b"],
        },
        "checks": {
            "composition_layout": "Two-column grid maintains 24px gutter with balanced margins across panels.",
            "text_content": "All axis titles use 18pt sans-serif with zero clipping at panel borders.",
            "object_completeness": "Both panel (a) schematic and panel (b) spectrum curves are fully rendered.",
            "render_integrity": "PNG decoded cleanly at 240x160 with sharp edges and zero alpha artifacts.",
            "arrow_geometry": "Reaction arrow terminates cleanly at receptor box edge without text overlap.",
            "raster_assets": "Embedded micrograph retains crisp lattice contrast without pixelation.",
            "formulas": "Energy equation E = h nu renders with aligned baseline and italic variables.",
            "compound_diagram": "Sub-panel labels (a) and (b) align horizontally at top-left corners.",
        },
    }


class TestVisualReviewEvidence(unittest.TestCase):
    def test_positive_evidence_with_pre_post_toctou_and_element_dimensions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            work_dir = Path(tmp)
            src_path, png_path = _make_sample_artifacts(work_dir)
            pre_hashes = vrg.capture_artifact_hashes(src_path, png_path)
            record = _build_valid_record(src_path, png_path)
            result = vrg.validate_visual_review_evidence(record, src_path, png_path, pre_hashes=pre_hashes)
            self.assertTrue(result["passed"])
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(result["errors"], [])
            self.assertTrue(result["toctou_checked"])
            for dim in ("arrow_geometry", "raster_assets", "formulas", "compound_diagram"):
                self.assertIn(dim, result["required_dimensions"])

    def test_negative_toctou_rendered_tamper_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            work_dir = Path(tmp)
            src_path, png_path = _make_sample_artifacts(work_dir)
            pre_hashes = vrg.capture_artifact_hashes(src_path, png_path)
            record = _build_valid_record(src_path, png_path)
            # Tamper rendered PNG after pre-check and update record hash to simulate swap attack.
            tampered = Image.new("RGB", (SAMPLE_IMG_W, SAMPLE_IMG_H), "black")
            tampered.save(png_path, format="PNG")
            record["rendered_sha256"] = vrg.sha256_file(png_path)
            result = vrg.validate_visual_review_evidence(record, src_path, png_path, pre_hashes=pre_hashes)
            self.assertFalse(result["passed"])
            self.assertEqual(result["status"], "FAIL")
            self.assertTrue(any("TOCTOU tamper" in err for err in result["errors"]))

    def test_negative_toctou_source_tamper_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            work_dir = Path(tmp)
            src_path, png_path = _make_sample_artifacts(work_dir)
            pre_hashes = vrg.capture_artifact_hashes(src_path, png_path)
            record = _build_valid_record(src_path, png_path)
            src_path.write_text("<svg width='240' height='160'><rect fill='red'/></svg>", encoding="utf-8")
            result = vrg.validate_visual_review_evidence(record, src_path, png_path, pre_hashes=pre_hashes)
            self.assertFalse(result["passed"])
            self.assertTrue(any("source_sha256" in err for err in result["errors"]))
            self.assertTrue(any("TOCTOU tamper" in err for err in result["errors"]))

    def test_negative_generic_rubber_stamp_observations_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            work_dir = Path(tmp)
            src_path, png_path = _make_sample_artifacts(work_dir)
            for bad_obs in ("looks good", "没问题", "good", "ok!", "PASS", "良好。", "正常", "everything looks good"):
                record = _build_valid_record(src_path, png_path)
                record["checks"]["text_content"] = bad_obs
                result = vrg.validate_visual_review_evidence(record, src_path, png_path)
                self.assertFalse(result["passed"], f"Expected rejection for generic phrase: {bad_obs}")
                self.assertTrue(
                    any("generic rubber-stamp" in err for err in result["errors"]),
                    f"Missing generic rejection reason for: {bad_obs}",
                )

    def test_negative_short_observation_below_min_chars_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            work_dir = Path(tmp)
            src_path, png_path = _make_sample_artifacts(work_dir)
            record = _build_valid_record(src_path, png_path)
            record["checks"]["render_integrity"] = "axis 5nm ok"
            result = vrg.validate_visual_review_evidence(record, src_path, png_path)
            self.assertFalse(result["passed"])
            self.assertTrue(any("shorter than 12" in err for err in result["errors"]))

    def test_negative_missing_element_driven_dimension_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            work_dir = Path(tmp)
            src_path, png_path = _make_sample_artifacts(work_dir)
            record = _build_valid_record(src_path, png_path)
            del record["checks"]["arrow_geometry"]
            result = vrg.validate_visual_review_evidence(record, src_path, png_path)
            self.assertFalse(result["passed"])
            self.assertTrue(any("arrow_geometry" in err for err in result["errors"]))

    def test_clean_control_specific_prose_containing_generic_substrings_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            work_dir = Path(tmp)
            src_path, png_path = _make_sample_artifacts(work_dir)
            pre_hashes = vrg.capture_artifact_hashes(src_path, png_path)
            record = _build_valid_record(src_path, png_path)
            record["checks"]["text_content"] = "Good readability on panel (a) 400-800 nm axis ticks with zero clipping."
            record["checks"]["render_integrity"] = "面板(b)坐标轴正常显示且刻度字号清晰无截断重叠。"
            self.assertFalse(vrg.is_generic_observation(record["checks"]["text_content"]))
            self.assertFalse(vrg.is_generic_observation(record["checks"]["render_integrity"]))
            result = vrg.validate_visual_review_evidence(record, src_path, png_path, pre_hashes=pre_hashes)
            self.assertTrue(result["passed"])
            self.assertEqual(result["errors"], [])


class TestFailClosedVlmJsonParser(unittest.TestCase):
    def test_positive_and_clean_control_valid_fenced_vlm_json(self) -> None:
        payload = (
            "```json\n"
            f'{{"score": {VALID_VLM_SCORE}, "verdict": "PASS", "issues": [], '
            '"checks": {"text_content": "Legend labels sit cleanly inside top-right plot box without overlap."}}\n'
            "```"
        )
        parsed = vrg.parse_vlm_review_json(payload)
        self.assertEqual(parsed["status"], "reviewed")
        self.assertTrue(parsed["reviewed"])
        self.assertEqual(parsed["score"], VALID_VLM_SCORE)
        self.assertEqual(parsed["issues"], [])
        self.assertEqual(parsed["error"], None)

    def test_positive_needs_revision_with_critic_suggestions(self) -> None:
        payload = f'{{"score": {REVISED_VLM_SCORE}, "critic_suggestions": ["panel_a: increase y-axis tick font size to 10pt"]}}'
        parsed = vrg.parse_vlm_review_json(payload)
        self.assertEqual(parsed["status"], "needs-revision")
        self.assertTrue(parsed["reviewed"])
        self.assertEqual(parsed["score"], REVISED_VLM_SCORE)
        self.assertEqual(len(parsed["issues"]), 1)

    def test_negative_malformed_empty_nonfinite_and_bleached_json_fail_closed(self) -> None:
        bad_inputs = [
            "",
            "   \n\t ",
            "{malformed json without closing brace",
            "[]",
            "{}",
            '{"critic_suggestions": []}',
            '{"score": NaN, "issues": []}',
            '{"score": Infinity, "issues": []}',
            '{"score": true, "issues": []}',
            f'{{"score": {OVER_LIMIT_SCORE}, "issues": []}}',
            '{"verdict": "unreviewed", "score": 8}',
            '{"score": 8, "checks": {"text_content": "looks good"}}',
        ]
        for raw in bad_inputs:
            parsed = vrg.parse_vlm_review_json(raw)
            self.assertEqual(parsed["status"], "unreviewed", f"Input must fail closed to unreviewed: {raw!r}")
            self.assertFalse(parsed["reviewed"], f"Input must set reviewed=False: {raw!r}")
            self.assertEqual(parsed["score"], None, f"Input must set score=None: {raw!r}")
            self.assertTrue(len(parsed["issues"]) >= 1, f"Input must report failure issue: {raw!r}")


class TestTierVetoAndPairwiseSwap(unittest.TestCase):
    def test_negative_tier1_veto_blocks_aesthetic_override(self) -> None:
        res_mh = vrg.tier_veto_aggregate(
            faithfulness="Human",
            readability="Both are good",
            conciseness="Model",
            aesthetics="Model",
        )
        self.assertEqual(res_mh["winner"], "Human")
        self.assertEqual(res_mh["decided_at_tier"], 1)
        self.assertTrue(res_mh["tier1_veto_applied"])
        self.assertEqual(res_mh["tier2_outcome"], "Model")

        res_ab = vrg.tier_veto_aggregate(
            faithfulness="Tie",
            readability="B",
            conciseness="A",
            aesthetics="A",
        )
        self.assertEqual(res_ab["winner"], "B")
        self.assertEqual(res_ab["decided_at_tier"], 1)
        self.assertTrue(res_ab["tier1_veto_applied"])

    def test_positive_tier2_tiebreaker_when_tier1_ties(self) -> None:
        res = vrg.tier_veto_aggregate(
            faithfulness="Model",
            readability="Human",
            conciseness="Both are good",
            aesthetics="Model",
        )
        self.assertEqual(res["winner"], "Model")
        self.assertEqual(res["decided_at_tier"], 2)
        self.assertFalse(res["tier1_veto_applied"])
        self.assertEqual(res["tier1_outcome"], "Tie")

    def test_clean_control_all_neutral_yields_tie(self) -> None:
        res = vrg.tier_veto_aggregate(
            faithfulness="Both are good",
            readability="Both are good",
            conciseness="Both are good",
            aesthetics="Both are good",
        )
        self.assertEqual(res["winner"], "Tie")
        self.assertEqual(res["decided_at_tier"], 2)
        self.assertFalse(res["tier1_veto_applied"])

    def test_positive_pairwise_swap_deterministic_and_unswappable(self) -> None:
        first = vrg.pairwise_swap_order("pair-001")
        second = vrg.pairwise_swap_order("pair-001")
        self.assertEqual(first, second)
        seen_flags = {vrg.pairwise_swap_order(seed)["swapped"] for seed in range(SWAP_SEARCH_LIMIT)}
        self.assertEqual(seen_flags, {False, True})
        self.assertEqual(vrg.unswap_pairwise_winner("A", swapped=True), "B")
        self.assertEqual(vrg.unswap_pairwise_winner("B", swapped=True), "A")
        self.assertEqual(vrg.unswap_pairwise_winner("A", swapped=False), "A")
        self.assertEqual(vrg.unswap_pairwise_winner("Tie", swapped=True), "Tie")


class TestPanelCropping(unittest.TestCase):
    def test_positive_deterministic_panel_crops_and_sha256(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            work_dir = Path(tmp)
            _, png_path = _make_sample_artifacts(work_dir)
            out_a = work_dir / "crops_run1"
            out_b = work_dir / "crops_run2"
            boxes = {"panel_a": PANEL_A_BOX, "panel_b": PANEL_B_BOX}
            crops_a = vrg.crop_panel_regions(png_path, boxes, out_a, pad_px=CROP_PAD_PX)
            crops_b = vrg.crop_panel_regions(png_path, boxes, out_b, pad_px=CROP_PAD_PX)
            self.assertEqual(len(crops_a), 2)
            self.assertEqual(crops_a[0]["sha256"], crops_b[0]["sha256"])
            self.assertEqual(crops_a[1]["sha256"], crops_b[1]["sha256"])
            self.assertNotEqual(crops_a[0]["sha256"], crops_a[1]["sha256"])
            self.assertEqual(crops_a[0]["padded_box_xyxy"], [2, 2, 118, 88])
            self.assertEqual(crops_a[1]["padded_box_xyxy"], [122, 12, SAMPLE_IMG_W, SAMPLE_IMG_H])
            self.assertTrue(Path(crops_a[0]["path"]).is_file())
            self.assertEqual(vrg.sha256_file(crops_a[0]["path"]), crops_a[0]["sha256"])

    def test_negative_invalid_box_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            work_dir = Path(tmp)
            _, png_path = _make_sample_artifacts(work_dir)
            with self.assertRaises(ValueError):
                vrg.crop_panel_regions(png_path, [(100, 100, 50, 50)], work_dir / "bad_out")


class TestDesignEvidenceHardening(unittest.TestCase):
    def test_positive_signed_review_with_specific_observations_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fixture = EvidenceFixture(Path(tmp) / "pos")
            receipt = design_evidence.verify_review(fixture.context, fixture.scores)
            self.assertEqual(receipt["status"], "PASS")

    def test_negative_signed_review_rejects_generic_and_short_observations(self) -> None:
        for bad_text in ("looks good", "没问题", "通过", "short obs"):
            with tempfile.TemporaryDirectory() as tmp:
                fixture = EvidenceFixture(Path(tmp) / "neg")
                fixture.review["criterion_evidence"]["B1"]["observation"] = bad_text
                fixture.write()
                with self.assertRaises(ValueError):
                    design_evidence.verify_review(fixture.context, fixture.scores)


if __name__ == "__main__":
    unittest.main()
