#!/usr/bin/env python3
"""Positive, clean-control, and negative-control tests for redlining_and_numbers_guard.py and audit_docx.py hooks."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import zipfile

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import audit_docx  # noqa: E402
import redlining_and_numbers_guard as guard  # noqa: E402


CONTENT_TYPES_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/>'
    '<Override PartName="/word/document.xml" '
    'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
    "</Types>"
)

RELS_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" '
    'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
    'Target="word/document.xml"/>'
    "</Relationships>"
)

DOC_XML_HEADER = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
    'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" '
    'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">'
    "<w:body>"
)
DOC_XML_FOOTER = "</w:body></w:document>"


def _write_minimal_docx(
    out_path: Path,
    body_xml: str,
    extra_parts: dict[str, str] | None = None,
) -> Path:
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", CONTENT_TYPES_XML)
        zf.writestr("_rels/.rels", RELS_XML)
        zf.writestr("word/document.xml", DOC_XML_HEADER + body_xml + DOC_XML_FOOTER)
        if extra_parts:
            for part_name, xml_text in extra_parts.items():
                zf.writestr(part_name, xml_text)
    return out_path


def test_clean_control_valid_track_changes_passes() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        orig_body = (
            "<w:p><w:r><w:t>The barrier height is 0.42 eV in vacuum.</w:t></w:r></w:p>"
            "<w:tbl><w:tr><w:tc><w:p><w:r><w:t>Cell alpha</w:t></w:r></w:p></w:tc></w:tr></w:tbl>"
        )
        revised_body = (
            "<w:p>"
            "<w:r><w:t>The barrier height is </w:t></w:r>"
            '<w:del w:id="1" w:author="Editor" w:date="2026-01-01T00:00:00Z">'
            "<w:r><w:delText>0.42 eV</w:delText></w:r></w:del>"
            '<w:ins w:id="2" w:author="Editor" w:date="2026-01-01T00:00:00Z">'
            "<w:r><w:t>0.38 eV</w:t></w:r></w:ins>"
            "<w:r><w:t> in vacuum.</w:t></w:r>"
            "</w:p>"
            "<w:tbl><w:tr><w:tc><w:p>"
            "<w:r><w:t>Cell </w:t></w:r>"
            '<w:del w:id="3" w:author="Editor" w:date="2026-01-01T00:00:00Z">'
            "<w:r><w:delText>alpha</w:delText></w:r></w:del>"
            '<w:ins w:id="4" w:author="Editor" w:date="2026-01-01T00:00:00Z">'
            "<w:r><w:t>beta</w:t></w:r></w:ins>"
            "</w:p></w:tc></w:tr></w:tbl>"
        )
        orig_docx = _write_minimal_docx(tmp_dir / "orig.docx", orig_body)
        rev_docx = _write_minimal_docx(tmp_dir / "revised_tracked.docx", revised_body)

        res = guard.audit_ooxml_redlining(orig_docx, rev_docx)
        assert res["pass"] is True
        assert res["stealth_edit_count"] == 0
        assert res["tracked_insertions_reverted"] == 2
        assert res["tracked_deletions_reverted"] == 2
        assert res["ooxml_revision_errors"] == []


def test_negative_control_stealth_untracked_edit_caught() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        orig_body = (
            "<w:p><w:r><w:t>Adsorption energy equals -1.25 eV on TiO2.</w:t></w:r></w:p>"
            "<w:p><w:r><w:t>Second unchanged sentence.</w:t></w:r></w:p>"
        )
        stealth_body = (
            "<w:p><w:r><w:t>Adsorption energy equals -1.95 eV on TiO2.</w:t></w:r></w:p>"
            "<w:p><w:r><w:t>Second unchanged sentence.</w:t></w:r></w:p>"
        )
        orig_docx = _write_minimal_docx(tmp_dir / "orig.docx", orig_body)
        stealth_docx = _write_minimal_docx(tmp_dir / "stealth.docx", stealth_body)

        res = guard.audit_ooxml_redlining(orig_docx, stealth_docx)
        assert res["pass"] is False
        assert res["stealth_edit_count"] == 1
        assert res["stealth_edits"][0]["kind"] == "modified"
        assert "-1.25 eV" in res["stealth_edits"][0]["original_text"]
        assert "-1.95 eV" in res["stealth_edits"][0]["reverted_text"]


def test_negative_control_malformed_wdel_with_wt_caught() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        orig_body = "<w:p><w:r><w:t>Old word here.</w:t></w:r></w:p>"
        bad_del_body = (
            "<w:p>"
            '<w:del w:id="1" w:author="Bot"><w:r><w:t>Old</w:t></w:r></w:del>'
            "<w:r><w:t> word here.</w:t></w:r>"
            "</w:p>"
        )
        orig_docx = _write_minimal_docx(tmp_dir / "orig.docx", orig_body)
        bad_docx = _write_minimal_docx(tmp_dir / "bad_del.docx", bad_del_body)

        res = guard.audit_ooxml_redlining(orig_docx, bad_docx)
        assert res["pass"] is False
        assert len(res["ooxml_revision_errors"]) == 1
        assert "Malformed <w:del>" in res["ooxml_revision_errors"][0]


def test_clean_control_char_mass_backstop_zero_unaccounted() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        body_xml = (
            "<w:p>"
            "<w:r><w:t>Visible prose </w:t></w:r>"
            '<w:del w:id="1"><w:r><w:delText>removed</w:delText></w:r></w:del>'
            '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
            "<w:r><w:instrText> REF _Ref123 </w:instrText></w:r>"
            '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
            "<w:r><w:t>Table 1</w:t></w:r>"
            '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
            "<m:oMath><m:r><m:t>E=mc</m:t></m:r></m:oMath>"
            "</w:p>"
            "<w:tbl><w:tr><w:tc><w:p><w:r><w:t>CellVal</w:t></w:r></w:p></w:tc></w:tr></w:tbl>"
        )
        footnotes_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:footnotes xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:footnote w:type="separator" w:id="-1"><w:p><w:r><w:t>---</w:t></w:r></w:p></w:footnote>'
            '<w:footnote w:id="1"><w:p><w:r><w:t>Note text</w:t></w:r></w:p></w:footnote>'
            "</w:footnotes>"
        )
        comments_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:comments xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:comment w:id="0"><w:p><w:r><w:t>Comment only metadata</w:t></w:r></w:p></w:comment>'
            "</w:comments>"
        )
        docx_path = _write_minimal_docx(
            tmp_dir / "char_mass_clean.docx",
            body_xml,
            extra_parts={
                "word/footnotes.xml": footnotes_xml,
                "word/comments.xml": comments_xml,
            },
        )
        res = guard.audit_docx_char_mass_backstop(docx_path)
        expected_visible = len("Visible prose ") + len("Table 1") + len("E=mc") + len("CellVal") + len("Note text")
        assert res["pass"] is True
        assert res["unaccounted_chars"] == 0
        assert res["extracted_visible_chars"] == expected_visible
        assert res["discarded_breakdown"]["deleted"] == len("removed")
        assert res["discarded_breakdown"]["field_instruction"] == len(" REF _Ref123 ")
        assert res["discarded_breakdown"]["separator"] == len("---")
        assert res["excluded_comment_metadata_chars"] == len("Comment only metadata")


def test_negative_control_unknown_xml_node_char_mass_loss_caught() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        hidden_payload = "LostTextInsideUnknownNode"
        body_xml = (
            "<w:p><w:r><w:t>Normal paragraph.</w:t></w:r></w:p>"
            f"<w:unknownBox><w:t>{hidden_payload}</w:t></w:unknownBox>"
        )
        docx_path = _write_minimal_docx(tmp_dir / "char_mass_loss.docx", body_xml)

        res = guard.audit_docx_char_mass_backstop(docx_path)
        assert res["pass"] is False
        assert res["unaccounted_chars"] == len(hidden_payload)
        assert any("unknownBox" in tag for tag in res["unknown_nodes_seen"])


def test_clean_control_strict_polarity_verb_equivalence_passes() -> None:
    src = "In Table 2, the efficiency shift was -12.4% and the barrier changed by -0.35 eV [1-3]."
    rev = "In Table 2, efficiency decreased by 12.4% and the barrier was lowered by 0.35 eV [1-3]."
    res = guard.verify_dual_mode_numbers(src, rev, mode="strict")
    assert res["pass"] is True
    assert res["polarity_flips"] == []
    assert res["omitted_numbers"] == []
    assert res["introduced_numbers"] == []
    assert len(res["polarity_equivalences"]) == 2

    rev_to_src = guard.verify_dual_mode_numbers(rev, src, mode="strict")
    assert rev_to_src["pass"] is True
    assert len(rev_to_src["polarity_equivalences"]) == 2


def test_negative_control_strict_polarity_flip_blocked() -> None:
    src = "The barrier shift was -0.35 eV and current changed by -12.4%."
    rev_flipped = "The barrier shift was +0.35 eV and current increased by 12.4%."
    res = guard.verify_dual_mode_numbers(src, rev_flipped, mode="strict")
    assert res["pass"] is False
    assert len(res["polarity_flips"]) == 2


def test_condensed_mode_valid_mapping_and_negative_controls() -> None:
    src = "The reaction barriers are 14.2 kcal/mol (Cu), 18.6 kcal/mol (Ni), and 22.9 kcal/mol (Co)."
    rev = "The lowest barrier is 14.2 kcal/mol for Cu, with other metals summarized in Table 2."

    ok_res = guard.verify_dual_mode_numbers(
        src,
        rev,
        mode="condensed",
        declared_omitted_to_display={"18.6": "Table 2", "22.9": "Table 2"},
        valid_displays=["Table 2", "Figure 3"],
        downstream_referenced_numbers=["14.2"],
    )
    assert ok_res["pass"] is True
    assert len(ok_res["valid_mapped_omissions"]) == 2
    assert ok_res["class_b_downstream_orphans"] == []

    unmapped_res = guard.verify_dual_mode_numbers(
        src,
        rev,
        mode="condensed",
        declared_omitted_to_display={"18.6": "Table 2"},
        valid_displays=["Table 2"],
        downstream_referenced_numbers=[],
    )
    assert unmapped_res["pass"] is False
    assert unmapped_res["unmapped_omissions"] == ["22.9"]

    fake_display_res = guard.verify_dual_mode_numbers(
        src,
        rev,
        mode="condensed",
        declared_omitted_to_display={"18.6": "Table 2", "22.9": "Table 99"},
        valid_displays=["Table 2"],
        downstream_referenced_numbers=[],
    )
    assert fake_display_res["pass"] is False
    assert len(fake_display_res["invalid_display_mappings"]) == 1
    assert fake_display_res["invalid_display_mappings"][0]["declared_display"] == "Table 99"

    class_b_res = guard.verify_dual_mode_numbers(
        src,
        rev,
        mode="condensed",
        declared_omitted_to_display={"18.6": "Table 2", "22.9": "Table 2"},
        valid_displays=["Table 2"],
        downstream_referenced_numbers=["18.6"],
    )
    assert class_b_res["pass"] is False
    assert class_b_res["class_b_downstream_orphans"] == ["18.6"]


def test_revision_triad_clean_and_negative_controls() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        clean_body = "<w:p><w:r><w:t>Final revised adsorption energy is -0.82 eV.</w:t></w:r></w:p>"
        tracked_body = (
            "<w:p>"
            "<w:r><w:t>Final revised adsorption energy is </w:t></w:r>"
            '<w:del w:id="1"><w:r><w:delText>-0.75 eV</w:delText></w:r></w:del>'
            '<w:ins w:id="2"><w:r><w:t>-0.82 eV</w:t></w:r></w:ins>'
            "<w:r><w:t>.</w:t></w:r>"
            "</w:p>"
        )
        drifted_clean_body = "<w:p><w:r><w:t>Final revised adsorption energy is -0.99 eV.</w:t></w:r></w:p>"

        clean_docx = _write_minimal_docx(tmp_dir / "clean.docx", clean_body)
        tracked_docx = _write_minimal_docx(tmp_dir / "tracked.docx", tracked_body)
        drifted_docx = _write_minimal_docx(tmp_dir / "drifted.docx", drifted_clean_body)

        good_response = (
            "Reviewer 1, Comment 1: Will the authors clarify the adsorption energy on page 4?\n"
            "Response: We have revised Section 3.1 (page 4, lines 12-16) to report -0.82 eV.\n"
        )
        ok_triad = guard.audit_revision_triad(clean_docx, tracked_docx, good_response)
        assert ok_triad["pass"] is True
        assert ok_triad["clean_vs_tracked_mismatches"] == []
        assert ok_triad["unanswered_entries"] == []
        assert ok_triad["unfulfilled_promises"] == []
        assert ok_triad["placeholder_locators"] == []

        bad_response = (
            "Reviewer 1, Comment 1: Please add the convergence table.\n"
            "Response: We will add the convergence table on page XX and details will be added at p. TBD.\n"
            "Reviewer 1, Comment 2: Clarify k-point mesh.\n"
            "Response:\n"
        )
        bad_triad = guard.audit_revision_triad(clean_docx, tracked_docx, bad_response)
        assert bad_triad["pass"] is False
        assert len(bad_triad["unfulfilled_promises"]) == 2
        assert len(bad_triad["placeholder_locators"]) == 2
        assert len(bad_triad["unanswered_entries"]) == 1

        drift_triad = guard.audit_revision_triad(drifted_docx, tracked_docx, good_response)
        assert drift_triad["pass"] is False
        assert len(drift_triad["clean_vs_tracked_mismatches"]) == 1


def test_audit_docx_cli_hooks_integration() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        orig_docx = _write_minimal_docx(
            tmp_dir / "base.docx",
            "<w:p><w:r><w:t>Baseline value is 1.50 eV.</w:t></w:r></w:p>",
        )
        tracked_docx = _write_minimal_docx(
            tmp_dir / "tracked.docx",
            "<w:p>"
            "<w:r><w:t>Baseline value is </w:t></w:r>"
            '<w:del w:id="1"><w:r><w:delText>1.50 eV</w:delText></w:r></w:del>'
            '<w:ins w:id="2"><w:r><w:t>1.45 eV</w:t></w:r></w:ins>'
            "<w:r><w:t>.</w:t></w:r>"
            "</w:p>",
        )
        stealth_docx = _write_minimal_docx(
            tmp_dir / "stealth.docx",
            "<w:p><w:r><w:t>Baseline value is 9.99 eV.</w:t></w:r></w:p>",
        )

        clean_report = audit_docx.audit(
            tracked_docx,
            audit_redlining_baseline=orig_docx,
            audit_char_mass=True,
        )
        assert clean_report["checks"]["ooxml_redlining_zero_stealth_edits"] is True
        assert clean_report["checks"]["docx_char_mass_backstop"] is True

        stealth_report = audit_docx.audit(
            stealth_docx,
            audit_redlining_baseline=orig_docx,
            audit_char_mass=True,
        )
        assert stealth_report["pass"] is False
        assert stealth_report["checks"]["ooxml_redlining_zero_stealth_edits"] is False
        assert stealth_report["checks"]["docx_char_mass_backstop"] is True


def main() -> int:
    tests = [
        test_clean_control_valid_track_changes_passes,
        test_negative_control_stealth_untracked_edit_caught,
        test_negative_control_malformed_wdel_with_wt_caught,
        test_clean_control_char_mass_backstop_zero_unaccounted,
        test_negative_control_unknown_xml_node_char_mass_loss_caught,
        test_clean_control_strict_polarity_verb_equivalence_passes,
        test_negative_control_strict_polarity_flip_blocked,
        test_condensed_mode_valid_mapping_and_negative_controls,
        test_revision_triad_clean_and_negative_controls,
        test_audit_docx_cli_hooks_integration,
    ]
    for fn in tests:
        fn()
    print(f"PASS: all {len(tests)} tests in test_redlining_and_numbers_guard.py passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
