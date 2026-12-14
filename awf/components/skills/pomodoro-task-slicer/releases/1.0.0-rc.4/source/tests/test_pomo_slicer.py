#!/usr/bin/env python3
"""Unit, negative-control, and clean-control tests for `pomodoro-task-slicer` CLI & context spine."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import context_spine  # noqa: E402
import pomo_slicer  # noqa: E402

ZERO_VAL = 0
ONE_VAL = 1
TWO_VAL = 2
BAD_PROMPT_LINES = 45
TOO_MANY_INPUTS = 13
TIGHT_TOKEN_BUDGET = 480
DEFAULT_BUDGET = 4500
REPEAT_SENTENCE_COUNT = 25

SAMPLE_MD_MANUSCRIPT = """# Abstract

Self-assembled monolayer (SAM) passivation improves buried perovskite interfaces.

# 1. Introduction

Prior work (Smith et al., 2023) studied buried hole-transport contacts using density functional theory (DFT).
A baseline reference energy of 0.55 eV was reported in earlier literature [1-3].

# 2. Methods

All periodic calculations used PBE+D3 with cutoff E_cut = 520 eV and 300 K thermal sampling.
Interface stability is defined by Eq. (1) in Table 1.

# 3. Results

As shown in Fig. 2 and summarized in Table 1, the chemisorbed SAM lowers the interfacial defect energy by -1.42 eV
and raises the device efficiency to 24.8% with a local bond distance of 3.75 Å.
The dipole shift is captured by Eq. (1).

# 4. Discussion

Consistent with Fig. 2, the -1.42 eV stabilization suppresses non-radiative recombination and explains
why the 24.8% efficiency recorded in Table 1 outperforms untreated controls.

# 5. Conclusion

The SAM architecture achieves 24.8% efficiency via a -1.42 eV energetic stabilization.
"""

SAMPLE_TEX_MANUSCRIPT = r"""% Leading LaTeX comment with ignored 888.8 eV value
\begin{abstract}
We model work function (WF) tuning on oxide surfaces.
\end{abstract}

\section{Results}
In Fig.~\ref{fig:1}, the work function shifts by -0.68 eV and reaches 21.5\% efficiency
with an intermediate spacing of 4.12 \AA{} (see Table 2).

\section{Discussion}
The -0.68 eV shift in Table 2 directly drives the 21.5\% gain.
"""


def _write_minimal_docx(target_path: Path) -> None:
    """Create a valid minimal OOXML `.docx` archive with headings, prose, table, and tracked deletion."""
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/>'
        "</Relationships>"
    )
    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        "<w:body>"
        '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>1. Introduction</w:t></w:r></w:p>'
        "<w:p><w:r><w:t>Charge density difference (CDD) maps guide interface engineering.</w:t></w:r></w:p>"
        '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>2. Results</w:t></w:r></w:p>'
        "<w:p>"
        "<w:r><w:t>Figure 3 shows an adsorption energy of -1.85 eV and coverage of 91.2% </w:t></w:r>"
        "<w:del><w:r><w:delText>999.9 eV deleted draft value </w:delText></w:r></w:del>"
        "<w:r><w:instrText>REF Eq. 99</w:instrText></w:r>"
        "<w:r><w:t>with local spacing 2.94 Å.</w:t></w:r>"
        "</w:p>"
        "<w:tbl><w:tr>"
        "<w:tc><w:p><w:r><w:t>Table 1</w:t></w:r></w:p></w:tc>"
        "<w:tc><w:p><w:r><w:t>-1.85 eV</w:t></w:r></w:p></w:tc>"
        "</w:tr></w:tbl>"
        '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>3. Discussion</w:t></w:r></w:p>'
        "<w:p><w:r><w:t>Both Fig. 3 and Table 1 confirm the -1.85 eV stabilization at 91.2% coverage.</w:t></w:r></w:p>"
        "</w:body>"
        "</w:document>"
    )
    with zipfile.ZipFile(target_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/document.xml", document_xml)


class TestPomoSlicer(unittest.TestCase):
    """Positive and negative regression coverage for micro-step Pomodoro ledger CLI."""

    def test_init_mark_and_verify_happy_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "valid_campaign"
            self.assertEqual(pomo_slicer.cmd_init(proj, with_glossary=True), ZERO_VAL)
            self.assertTrue((proj / "GLOSSARY_AND_JARGON_MAP.json").is_file())
            glossary_p = proj / "GLOSSARY_AND_JARGON_MAP.json"
            self.assertEqual(
                pomo_slicer.cmd_mark(proj, "POMO-00", "DONE", glossary_p.name, False),
                ZERO_VAL,
            )
            artifact = proj / "stage01.json"
            artifact.write_text('{"s1_logic_paras": ["通过二维高斯加权包络估计表层原子可及深度。"]}\n', encoding="utf-8")
            self.assertEqual(
                pomo_slicer.cmd_mark(proj, "POMO-01", "DONE", "stage01.json", False),
                ZERO_VAL,
            )
            self.assertEqual(pomo_slicer.cmd_verify(proj), ZERO_VAL)
            self.assertEqual(pomo_slicer.cmd_preflight_jargon(proj, [artifact], require_glossary=True), ZERO_VAL)

    def test_preflight_jargon_blocks_internal_metaphors_and_code_tokens(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "jargon_campaign"
            pomo_slicer.cmd_init(proj, with_glossary=True)
            gfile = proj / "GLOSSARY_AND_JARGON_MAP.json"
            gdata = json.loads(gfile.read_text(encoding="utf-8"))
            gdata["banned_project_idioms"] = ["自造暗语"]
            gfile.write_text(json.dumps(gdata, ensure_ascii=False, indent=2), encoding="utf-8")

            bad_stage = proj / "stage01.json"
            bad_stage.write_text(
                json.dumps(
                    {
                        "s1_logic_paras": ["采用高斯核屋顶与 Si-O-Si 桥键退休策略并输出 model_rc9.json"],
                        "s3_repro_rows": [["步骤", "脚本", "Atomistic-3D-grid.f90"]],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            self.assertEqual(pomo_slicer.cmd_preflight_jargon(proj, [bad_stage], require_glossary=True), ONE_VAL)

            custom_bad = proj / "stage02.json"
            custom_bad.write_text('{"s1_logic_paras": ["这里漏出了自造暗语。"]}', encoding="utf-8")
            self.assertEqual(pomo_slicer.cmd_preflight_jargon(proj, [custom_bad], require_glossary=True), ONE_VAL)

            clean_stage = proj / "stage03.json"
            clean_stage.write_text(
                json.dumps(
                    {
                        "s1_logic_paras": ["采用局域二维高斯核表面包络模型并将已氧化边移出候选队列。"],
                        "s3_repro_rows": [["模块", "Atomistic-3D-grid.f90", "允许出现在复现参数表中"]],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            self.assertEqual(pomo_slicer.cmd_preflight_jargon(proj, [clean_stage], require_glossary=True), ZERO_VAL)

    def test_rejects_sibling_loop_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "campaign_r2"
            pomo_slicer.cmd_init(proj)
            self.assertEqual(pomo_slicer.cmd_verify(proj), ONE_VAL)

    def test_rejects_oversized_prompt_and_inputs_and_missing_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "bad_campaign"
            pomo_slicer.cmd_init(proj)
            lp = proj / "EXECUTION_LEDGER.json"
            data = json.loads(lp.read_text(encoding="utf-8"))
            data["steps"][ZERO_VAL]["prompt_lines"] = BAD_PROMPT_LINES
            data["steps"][ZERO_VAL]["input_files"] = [f"f{i}.txt" for i in range(TOO_MANY_INPUTS)]
            data["steps"][ZERO_VAL]["status"] = "DONE"
            data["steps"][ZERO_VAL]["output_artifact"] = "missing.docx"
            lp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            self.assertEqual(pomo_slicer.cmd_verify(proj), ONE_VAL)

    def test_rejects_missing_retry_count_and_excess_retries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "retry_campaign"
            pomo_slicer.cmd_init(proj)
            pomo_slicer.cmd_mark(proj, "POMO-01", "IN_PROGRESS", None, True)
            pomo_slicer.cmd_mark(proj, "POMO-01", "IN_PROGRESS", None, True)
            self.assertEqual(pomo_slicer.cmd_verify(proj), ZERO_VAL)
            pomo_slicer.cmd_mark(proj, "POMO-01", "IN_PROGRESS", None, True)
            self.assertEqual(pomo_slicer.cmd_verify(proj), ONE_VAL)

            lp = proj / "EXECUTION_LEDGER.json"
            data = json.loads(lp.read_text(encoding="utf-8"))
            del data["steps"][ONE_VAL]["retry_count"]
            lp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            self.assertEqual(pomo_slicer.cmd_verify(proj), ONE_VAL)
            with self.assertRaises(ValueError):
                pomo_slicer.cmd_mark(proj, "POMO-01", "FAILED", None, True)


class TestContextSpine(unittest.TestCase):
    """Positive, negative-control, and clean-control coverage for context_spine & Class B orphan guard."""

    def test_markdown_spine_extracts_anchors_symbols_and_downstream_deps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "md_campaign"
            proj.mkdir()
            ms = proj / "manuscript.md"
            ms.write_text(SAMPLE_MD_MANUSCRIPT, encoding="utf-8")

            spine = context_spine.build_context_spine(
                manuscript_path=ms,
                target_section="Results",
                max_tokens=DEFAULT_BUDGET,
                project_dir=proj,
            )
            self.assertEqual(spine["target_section"], "3. Results")
            self.assertEqual(spine["cache_status"], "BUILT")
            self.assertTrue(spine["within_budget"])
            self.assertLessEqual(spine["token_estimate"], DEFAULT_BUDGET)
            self.assertTrue((proj / context_spine.SPINE_CACHE_FILENAME).is_file())

            scopes = {row["heading"]: row["scope"] for row in spine["section_outline"]}
            self.assertEqual(scopes["3. Results"], "mutable")
            self.assertEqual(scopes["4. Discussion"], "frozen")
            self.assertEqual(scopes["1. Introduction"], "frozen")

            self.assertIn("Fig. 2", spine["anchors"]["target_section_displays"])
            self.assertIn("Table 1", spine["anchors"]["target_section_displays"])
            self.assertIn("Eq. 1", spine["anchors"]["target_section_displays"])

            sym_names = {entry["symbol"] for entry in spine["defined_symbols"]}
            self.assertIn("SAM", sym_names)
            self.assertIn("DFT", sym_names)
            self.assertIn("eV", spine["units"])
            self.assertIn("%", spine["units"])

            dep_keys = {dep["key"] for dep in spine["downstream_dependencies"]}
            self.assertIn("anchor:Fig. 2", dep_keys)
            self.assertIn("anchor:Table 1", dep_keys)
            self.assertIn("num:1.42|eV", dep_keys)
            self.assertIn("num:24.8|%", dep_keys)
            self.assertNotIn("num:3.75|Å", dep_keys)
            self.assertNotIn("num:0.55|eV", dep_keys)

    def test_negative_control_deleted_downstream_number_and_anchor_caught(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ms = Path(tmp) / "manuscript.md"
            ms.write_text(SAMPLE_MD_MANUSCRIPT, encoding="utf-8")
            spine = context_spine.build_context_spine(ms, "Results")

            # Negative control 1: delete downstream-referenced `-1.42 eV` from target section.
            bad_num_revision = (
                "As shown in Fig. 2 and summarized in Table 1, the chemisorbed SAM improves the "
                "buried contact and raises device efficiency to 24.8% (Eq. (1))."
            )
            num_report = context_spine.check_scoped_edit_orphans(spine, bad_num_revision)
            self.assertFalse(num_report["pass"])
            self.assertEqual(num_report["orphan_class"], context_spine.CLASS_B_ORPHAN_CODE)
            self.assertEqual(num_report["orphan_count"], ONE_VAL)
            self.assertEqual(num_report["orphans"][ZERO_VAL]["key"], "num:1.42|eV")
            self.assertEqual(num_report["orphans"][ZERO_VAL]["kind"], "numeric")

            # Negative control 2: delete downstream-referenced `Fig. 2` anchor from target section.
            bad_anchor_revision = (
                "As summarized in Table 1, the chemisorbed SAM lowers defect energy by -1.42 eV "
                "and raises efficiency to 24.8%."
            )
            anchor_report = context_spine.check_scoped_edit_orphans(spine, bad_anchor_revision)
            self.assertFalse(anchor_report["pass"])
            self.assertEqual(anchor_report["orphan_class"], context_spine.CLASS_B_ORPHAN_CODE)
            self.assertEqual(anchor_report["orphan_count"], ONE_VAL)
            self.assertEqual(anchor_report["orphans"][ZERO_VAL]["key"], "anchor:Fig. 2")
            self.assertEqual(anchor_report["orphans"][ZERO_VAL]["kind"], "anchor")

    def test_clean_control_polarity_rewording_and_non_downstream_deletion_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ms = Path(tmp) / "manuscript.md"
            ms.write_text(SAMPLE_MD_MANUSCRIPT, encoding="utf-8")
            spine = context_spine.build_context_spine(ms, "Results")

            # Clean control: reword `-1.42 eV` -> `a lowering of 1.42 eV`, keep `24.8%`, `Fig. 2`, `Table 1`,
            # and legitimately omit non-downstream local number `3.75 Å`.
            clean_revision = (
                "As illustrated in Figure 2 and Table 1, the SAM produces a lowering of 1.42 eV "
                "in defect energy and reaches 24.8% efficiency."
            )
            report = context_spine.check_scoped_edit_orphans(spine, clean_revision)
            self.assertTrue(report["pass"])
            self.assertEqual(report["orphan_class"], "NONE")
            self.assertEqual(report["orphan_count"], ZERO_VAL)

    def test_negative_control_stale_sha256_cache_detected_and_rebuilt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "cache_campaign"
            proj.mkdir()
            ms = proj / "manuscript.md"
            ms.write_text(SAMPLE_MD_MANUSCRIPT, encoding="utf-8")

            first = context_spine.build_context_spine(ms, "Results", project_dir=proj)
            self.assertEqual(first["cache_status"], "BUILT")
            old_sha = first["source_sha256"]

            second = context_spine.build_context_spine(ms, "Results", project_dir=proj)
            self.assertEqual(second["cache_status"], "HIT")
            self.assertEqual(second["source_sha256"], old_sha)

            fresh_check = context_spine.verify_spine_freshness(
                proj / context_spine.SPINE_CACHE_FILENAME,
                ms,
            )
            self.assertTrue(fresh_check["fresh"])
            self.assertFalse(fresh_check["stale"])

            # Mutate manuscript bytes on disk to trigger deterministic staleness detection.
            ms.write_text(SAMPLE_MD_MANUSCRIPT + "\nAdditional post-edit note.\n", encoding="utf-8")
            stale_check = context_spine.verify_spine_freshness(
                proj / context_spine.SPINE_CACHE_FILENAME,
                ms,
            )
            self.assertFalse(stale_check["fresh"])
            self.assertTrue(stale_check["stale"])
            self.assertEqual(stale_check["recorded_sha256"], old_sha)
            self.assertNotEqual(stale_check["live_sha256"], old_sha)

            rebuilt = context_spine.build_context_spine(ms, "Results", project_dir=proj)
            self.assertEqual(rebuilt["cache_status"], "STALE_REBUILT")
            self.assertEqual(rebuilt["previous_source_sha256"], old_sha)
            self.assertEqual(rebuilt["source_sha256"], stale_check["live_sha256"])

    def test_docx_and_tex_parsing_and_ooxml_deleted_text_exclusion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "fmt_campaign"
            proj.mkdir()
            docx_path = proj / "paper.docx"
            _write_minimal_docx(docx_path)

            docx_spine = context_spine.build_context_spine(docx_path, "Results", project_dir=proj)
            self.assertEqual(docx_spine["manuscript_format"], ".docx")
            self.assertEqual(docx_spine["target_section"], "2. Results")
            dep_keys = {dep["key"] for dep in docx_spine["downstream_dependencies"]}
            self.assertIn("anchor:Fig. 3", dep_keys)
            self.assertIn("anchor:Table 1", dep_keys)
            self.assertIn("num:1.85|eV", dep_keys)
            self.assertIn("num:91.2|%", dep_keys)
            # Deleted tracked text (999.9 eV) and instrText (Eq. 99) must never leak.
            self.assertNotIn("999.9 eV", docx_spine["target_section_numbers"])
            self.assertNotIn("Eq. 99", docx_spine["anchors"]["all_displays"])

            tex_path = proj / "paper.tex"
            tex_path.write_text(SAMPLE_TEX_MANUSCRIPT, encoding="utf-8")
            tex_spine = context_spine.build_context_spine(tex_path, "Results")
            self.assertEqual(tex_spine["manuscript_format"], ".tex")
            tex_dep_keys = {dep["key"] for dep in tex_spine["downstream_dependencies"]}
            self.assertIn("num:0.68|eV", tex_dep_keys)
            self.assertIn("num:21.5|%", tex_dep_keys)
            self.assertIn("anchor:Table 2", tex_dep_keys)
            self.assertNotIn("888.8 eV", tex_spine["target_section_numbers"])

    def test_token_budget_trimming_and_cli_subcommand(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "cli_campaign"
            proj.mkdir()
            ms = proj / "long_manuscript.md"
            filler = " ".join(["Detailed mechanistic calibration prose for surface stability."] * REPEAT_SENTENCE_COUNT)
            long_md = (
                f"# 1. Introduction\n\n{filler}\n\n{filler}\n\n"
                f"# 2. Methods\n\n{filler}\n\n{filler}\n\n"
                f"# 3. Results\n\nFig. 2 reports -1.42 eV stabilization.\n\n"
                f"# 4. Discussion\n\n{filler} As shown in Fig. 2, -1.42 eV governs passivation.\n\n"
                f"# 5. Conclusion\n\n{filler}\n"
            )
            ms.write_text(long_md, encoding="utf-8")

            trimmed_spine = context_spine.build_context_spine(
                ms,
                "Results",
                max_tokens=TIGHT_TOKEN_BUDGET,
                project_dir=proj,
            )
            self.assertTrue(trimmed_spine["trimmed"])
            self.assertTrue(trimmed_spine["within_budget"])
            self.assertLessEqual(trimmed_spine["token_estimate"], TIGHT_TOKEN_BUDGET)
            self.assertEqual(len(trimmed_spine["downstream_dependencies"]), TWO_VAL)

            # Verify CLI subcommand end-to-end (build + orphan pass + orphan fail).
            cli_script = SCRIPTS_DIR / "pomo_slicer.py"
            proc_build = subprocess.run(
                [sys.executable, str(cli_script), "context-spine", str(proj), str(ms), "--section", "Results"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_build.returncode, ZERO_VAL)
            build_payload = json.loads(proc_build.stdout)
            self.assertTrue(build_payload["pass"])
            self.assertEqual(build_payload["downstream_dependency_count"], TWO_VAL)

            bad_rev = proj / "revised_bad.txt"
            bad_rev.write_text("Fig. 2 shows improved surface passivation without the numeric value.", encoding="utf-8")
            proc_fail = subprocess.run(
                [
                    sys.executable,
                    str(cli_script),
                    "context-spine",
                    str(proj),
                    str(ms),
                    "--section",
                    "Results",
                    "--check-revised",
                    str(bad_rev),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_fail.returncode, ONE_VAL)
            fail_payload = json.loads(proc_fail.stdout)
            self.assertFalse(fail_payload["pass"])
            self.assertEqual(fail_payload["orphan_check"]["orphan_class"], context_spine.CLASS_B_ORPHAN_CODE)

            # Missing section negative control via CLI.
            self.assertEqual(pomo_slicer.cmd_context_spine(proj, ms, "Nonexistent Section"), ONE_VAL)


if __name__ == "__main__":
    unittest.main()
