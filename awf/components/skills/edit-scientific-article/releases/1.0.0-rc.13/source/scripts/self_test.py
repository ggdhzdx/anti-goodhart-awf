#!/usr/bin/env python3
"""
Positive and negative-control regression suite for `scripts/check_revision.py`
across LaTeX (`.tex`), Markdown (`.md`, EN & ZH), and Word (`.docx` OMML).
"""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from check_revision import (  # noqa: E402
    DEFAULT_LEXICON,
    Lexicon,
    ManuscriptDoc,
    evaluate_audit,
    run_compare,
)


def build_minimal_docx(path: Path, body_xml_inner: str) -> None:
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
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">'
        f"<w:body>{body_xml_inner}</w:body></w:document>"
    )
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/document.xml", doc_xml)


def test_check_revision_suite() -> int:
    lex = Lexicon(DEFAULT_LEXICON)
    max_en = 35
    max_zh = 90

    with tempfile.TemporaryDirectory() as tmp:
        tdir = Path(tmp)

        # 1. LaTeX positive + negative controls
        orig_tex = tdir / "orig.tex"
        rev_tex_ok = tdir / "rev_ok.tex"
        rev_tex_round = tdir / "rev_round.tex"
        rev_tex_sign = tdir / "rev_sign.tex"
        rev_tex_cite = tdir / "rev_cite.tex"
        rev_tex_math = tdir / "rev_math.tex"
        rev_tex_thm = tdir / "rev_thm.tex"

        base_tex_text = (
            "\\documentclass{article}\n"
            "\\begin{document}\n"
            "\\section{Introduction}\n"
            "In recent years, interfacial engineering has attracted increasing attention "
            "\\cite{Wang2023, Liu2024}, paving the way for a new paradigm.\n"
            "At 298.15 K, the adsorption energy reaches -14.38 kcal/mol ($E_{\\mathrm{ads}} = -0.62$ eV) "
            "in \\ref{fig:rdf}, highlighting its pivotal role.\n"
            "\\begin{theorem}\n"
            "For every bounded kernel $K$, the variance converges at rate $O(n^{-1})$.\n"
            "\\end{theorem}\n"
            "\\end{document}\n"
        )
        clean_tex_text = (
            "\\documentclass{article}\n"
            "\\begin{document}\n"
            "\\section{Introduction}\n"
            "Interfacial dipole alignment governs charge injection across oxide contacts "
            "\\cite{Wang2023, Liu2024}.\n"
            "At 298.15 K, the adsorption energy is \u221214.38 kcal/mol ($E_{\\mathrm{ads}} = -0.62$ eV) "
            "in \\ref{fig:rdf}.\n"
            "\\begin{theorem}\n"
            "For every bounded kernel $K$, the variance converges at rate $O(n^{-1})$.\n"
            "\\end{theorem}\n"
            "\\end{document}\n"
        )
        orig_tex.write_text(base_tex_text, encoding="utf-8")
        rev_tex_ok.write_text(clean_tex_text, encoding="utf-8")
        rev_tex_round.write_text(clean_tex_text.replace("\u221214.38", "-14.4"), encoding="utf-8")
        rev_tex_sign.write_text(clean_tex_text.replace("\u221214.38", "14.38"), encoding="utf-8")
        rev_tex_cite.write_text(clean_tex_text.replace("Wang2023, Liu2024", "Wang2023"), encoding="utf-8")
        rev_tex_math.write_text(clean_tex_text.replace("E_{\\mathrm{ads}}", "E_{\\mathrm{tot}}"), encoding="utf-8")
        rev_tex_thm.write_text(clean_tex_text.replace("bounded kernel", "positive kernel"), encoding="utf-8")

        code_ok, res_ok = run_compare(str(orig_tex), str(rev_tex_ok), lex, max_en, max_zh, False, False)
        assert code_ok == 0 and res_ok["invariants_pass"] is True, f"Expected LaTeX PASS, got {res_ok}"

        for bad_path, inv_key in (
            (rev_tex_round, "numbers"),
            (rev_tex_sign, "numbers"),
            (rev_tex_cite, "citations"),
            (rev_tex_math, "math"),
            (rev_tex_thm, "formal_statements"),
        ):
            bad_code, bad_res = run_compare(str(orig_tex), str(bad_path), lex, max_en, max_zh, False, False)
            assert bad_code == 1, f"Negative control {bad_path.name} unexpectedly passed"
            assert bad_res["invariants"][inv_key]["unchanged"] is False, f"Expected {inv_key} drift on {bad_path.name}"

        # 2. Markdown citation range, xref normalization, qualifier loss & polarity check
        orig_md = tdir / "orig.md"
        rev_md_ok = tdir / "rev_ok.md"
        rev_md_warn = tdir / "rev_warn.md"
        rev_md_badxref = tdir / "rev_badxref.md"

        orig_md.write_text(
            "The barrier suggests conformational locking within the sampled window [3-5] (Figure 3a, Table S2).\n"
            "The driving force {{OMML_INLINE: |\\Delta G|}} increases by 12.5%.\n",
            encoding="utf-8",
        )
        rev_md_ok.write_text(
            "The barrier suggests conformational locking within the sampled window [3, 4, 5] (Fig. 3a, Table S2).\n"
            "The driving force {{OMML_INLINE: |\\Delta G|}} increases by 12.5%.\n",
            encoding="utf-8",
        )
        rev_md_warn.write_text(
            "A lower \\Delta G proves conformational locking [3, 4, 5] (Fig. 3a, Table S2).\n"
            "The driving force {{OMML_INLINE: |\\Delta G|}} increases by 12.5%.\n",
            encoding="utf-8",
        )
        rev_md_badxref.write_text(
            "The barrier suggests conformational locking within the sampled window [3, 5] (Fig. 3b, Table S2).\n"
            "The driving force {{OMML_INLINE: |\\Delta G|}} increases by 12.5%.\n",
            encoding="utf-8",
        )

        md_code, md_res = run_compare(str(orig_md), str(rev_md_ok), lex, max_en, max_zh, False, False)
        assert md_code == 0 and md_res["invariants_pass"] is True, f"Expected Markdown PASS, got {md_res}"

        warn_code, warn_res = run_compare(str(orig_md), str(rev_md_warn), lex, max_en, max_zh, False, False)
        assert warn_code == 0
        lost_q = {item["qualifier"] for item in warn_res["warnings"]["lost_qualifiers"]}
        assert "suggests" in lost_q and "within the sampled" in lost_q, f"Missing qualifier warning: {lost_q}"
        assert len(warn_res["warnings"]["polarity_ambiguities"]) >= 1, "Missing polarity ambiguity warning"

        bx_code, bx_res = run_compare(str(orig_md), str(rev_md_badxref), lex, max_en, max_zh, False, False)
        assert bx_code == 1
        assert bx_res["invariants"]["citations"]["unchanged"] is False
        assert bx_res["invariants"]["cross_references"]["unchanged"] is False

        # 3. Chinese AI-tell & SciWord exaggerated-claim audit
        zh_md = tdir / "draft_zh.md"
        zh_md.write_text(
            "近年来，随着有机光伏的快速发展，三支柱动力学微观机理彻底消除了能量损失，"
            "克服了传统力场的死弹簧缺陷并实现了实时对账 [[EVIDENCE: 补充实验寿命]]。\n",
            encoding="utf-8",
        )
        zh_doc = ManuscriptDoc(str(zh_md))
        zh_audit = evaluate_audit(zh_doc, lex, max_en, max_zh)
        zh_cats = {c["category"]: c["count"] for c in zh_audit["lexicon_categories"]}
        assert zh_cats["zh_boilerplate"] >= 1
        assert zh_cats["zh_exaggerated"] >= 2
        assert zh_cats["zh_figurative"] >= 2
        assert zh_audit["ready_to_submit"] is False

        # 4. DOCX native OMML & superscript citation conservation
        docx_orig = tdir / "orig.docx"
        docx_ok = tdir / "rev_ok.docx"
        docx_bad_omml = tdir / "rev_bad_omml.docx"

        omml_kbt = (
            "<m:oMath><m:sSub><m:e><m:r><m:t>k</m:t></m:r></m:e>"
            "<m:sub><m:r><m:t>B</m:t></m:r></m:sub></m:sSub>"
            "<m:r><m:t>T</m:t></m:r></m:oMath>"
        )
        omml_mut = omml_kbt.replace("<m:t>B</m:t>", "<m:t>A</m:t>")
        sup_13 = '<w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:t>1-3</w:t></w:r>'
        sup_exp = '<w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:t>1,2,3</w:t></w:r>'

        build_minimal_docx(
            docx_orig,
            f"<w:p><w:r><w:t>In recent years, thermal energy </w:t></w:r>{omml_kbt}"
            f"<w:r><w:t> equals 25.7 meV</w:t></w:r>{sup_13}<w:r><w:t>.</w:t></w:r></w:p>",
        )
        build_minimal_docx(
            docx_ok,
            f"<w:p><w:r><w:t>At room temperature, thermal energy </w:t></w:r>{omml_kbt}"
            f"<w:r><w:t> is 25.7 meV</w:t></w:r>{sup_exp}<w:r><w:t>.</w:t></w:r></w:p>",
        )
        build_minimal_docx(
            docx_bad_omml,
            f"<w:p><w:r><w:t>At room temperature, thermal energy </w:t></w:r>{omml_mut}"
            f"<w:r><w:t> is 25.7 meV</w:t></w:r>{sup_exp}<w:r><w:t>.</w:t></w:r></w:p>",
        )

        dx_ok_code, dx_ok_res = run_compare(str(docx_orig), str(docx_ok), lex, max_en, max_zh, False, False)
        assert dx_ok_code == 0 and dx_ok_res["invariants_pass"] is True, f"DOCX PASS failed: {dx_ok_res}"

        dx_bad_code, dx_bad_res = run_compare(str(docx_orig), str(docx_bad_omml), lex, max_en, max_zh, False, False)
        assert dx_bad_code == 1 and dx_bad_res["invariants"]["math"]["unchanged"] is False

    print("PASS: all positive & negative-control self-tests succeeded (.tex, .md, .docx OMML).")
    return 0


if __name__ == "__main__":
    raise SystemExit(test_check_revision_suite())
