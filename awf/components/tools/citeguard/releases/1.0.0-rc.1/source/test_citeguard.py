#!/usr/bin/env python3
"""Unit, negative-control, and clean-control test suite for CiteGuard."""
from __future__ import annotations

import contextlib
import csv
import io
import json
import math
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))

import citeguard  # noqa: E402

SIMILARITY_TOL: float = 1e-6
FUZZY_THRESHOLD: float = 0.85
EXPECTED_EXACT_PAGE: int = 3
EXPECTED_MIN_CLOSE_SIM: float = 0.85
EXPECTED_MAX_EXACT_SIM: float = 1.0


def test_parse_citations_7pass_all_levels_and_code_masking() -> None:
    """Verify all 7 exclusive citation passes and code/email/footnote masking."""
    draft = (
        "```python\n"
        "# Masked code citation [@ignored2020] and 10.1038/ignored-code\n"
        "cite = '[1, 2]' # Smith et al. (2020)\n"
        "```\n"
        "Inline code `@codekey` and email alice@example.com plus footnote[^1] are ignored.\n"
        "\\begin{verbatim}\n\\cite{verb_ignored}\n\\end{verbatim}\n"
        "Zotero key [@ABCD2345, p. 4] and Pandoc [@smith2020; see @jones2019] work.\n"
        "LaTeX \\citep[p. 12]{vaswani2017, devlin2019} and \\nocite{hidden_ref} parsed.\n"
        "Narrative Pandoc @chen2023 showed gains [1, 4-6] with DOI 10.1038/s41586-021-03819-2.\n"
        "Furthermore, M\u00fcller et al. (2022) confirmed earlier trends (Smith & Jones, 2020; Lee 2019).\n\n"
        "## References\n"
        "[1] Alpha et al. First study. 2019.\n"
        "[4] Delta et al. Fourth study. 2021.\n"
        "[5] Epsilon et al. Fifth study. 2022.\n"
        "[6] Zeta et al. Sixth study. 2023.\n"
    )
    res = citeguard.parse_citations_7pass(draft)
    citations = res["citations"]
    kinds = [c["kind"] for c in citations]

    assert "zotero_bracket" in kinds
    assert "pandoc_bracket" in kinds
    assert "latex_cite" in kinds
    assert "bare_at_key" in kinds
    assert "numeric_bracket" in kinds
    assert "bare_doi" in kinds
    assert "narrative_author_year" in kinds
    assert "parenthetical_author_year" in kinds

    all_keys = [k for c in citations for k in c["keys"]]
    assert "ignored2020" not in all_keys
    assert "codekey" not in all_keys
    assert "verb_ignored" not in all_keys
    assert "hidden_ref" not in all_keys
    assert "example.com" not in all_keys

    num_cit = next(c for c in citations if c["kind"] == "numeric_bracket")
    assert num_cit["numbers"] == [1, 4, 5, 6]
    assert "4" in num_cit["resolved_references"]

    doi_cit = next(c for c in citations if c["kind"] == "bare_doi")
    assert doi_cit["doi"] == "10.1038/s41586-021-03819-2"

    narr_cit = next(c for c in citations if c["kind"] == "narrative_author_year")
    assert narr_cit["keys"] == ["muller et al.:2022"]

    paren_cit = next(c for c in citations if c["kind"] == "parenthetical_author_year")
    assert len(paren_cit["keys"]) == 2

    for prev_c, next_c in zip(citations, citations[1:]):
        assert prev_c["span"][1] <= next_c["span"][0]


def test_parse_citations_same_sentence_quote_binding() -> None:
    """Direct quotes in the same sentence bind to their citation; distant quotes stay unbound."""
    draft = (
        'As Smith et al. (2020) observed, "the catalytic turnover frequency increases monotonically with temperature".\n\n'
        'An unattributed sentence states "this orphan quotation has no nearby citation anywhere".\n\n'
        "Another paragraph ends cleanly.\n"
        '"Interfacial dipole engineering suppresses recombination losses across buried junctions." [@jones2021]\n'
    )
    res = citeguard.parse_citations_7pass(draft)
    assert len(res["citations"]) == 2
    assert len(res["quotes"]) == 3
    assert len(res["citations"][0]["quotes"]) == 1
    assert "turnover frequency" in res["citations"][0]["quotes"][0]
    assert res["quotes"][1]["bound_citation_index"] is None
    assert len(res["citations"][1]["quotes"]) == 1
    assert "buried junctions" in res["citations"][1]["quotes"][0]


def test_opaque_key_generation_and_hallucination_filter() -> None:
    """PaperQA-style opaque keys are deterministic and hallucinated keys are stripped."""
    key_a = citeguard.generate_opaque_citation_key("10.1038/s41586-021-03819-2#chunk1")
    key_b = citeguard.generate_opaque_citation_key("10.1038/s41586-021-03819-2#chunk1")
    key_fake = "pqac-deadbeef"
    assert key_a == key_b
    assert key_a.startswith("pqac-")
    assert len(key_a) == len("pqac-00000000")

    answer = f"The barrier drops by 0.25 eV ({key_a}, {key_fake})."
    filtered = citeguard.filter_hallucinated_opaque_keys(answer, [key_a])
    assert key_a in filtered["sanitized_text"]
    assert key_fake not in filtered["sanitized_text"]
    assert filtered["valid_keys_used"] == [key_a]
    assert filtered["hallucinated_keys_removed"] == [key_fake]


def test_negative_control_hyphenated_pdf_quote_exact_page() -> None:
    """Negative control: cross-line hyphenation & ligature on page 3 match exact page 3."""
    pages = [
        "Page 1 abstract discussing general perovskite solar cell stability.",
        "Page 2 experimental setup with standard annealing protocols.",
        (
            "In our thermal stability tests, thermal decom-\n"
            "  position of the organic cation was suppressed via ef\ufb01cient\n"
            "  interface passivation at elevated temperatures."
        ),
        "Page 4 references and supplementary tables.",
    ]
    quote = (
        "thermal decomposition of the organic cation was suppressed "
        "via efficient interface passivation at elevated temperatures"
    )
    res = citeguard.verify_quote_in_pages(quote, pages, fuzzy_threshold=FUZZY_THRESHOLD)
    assert res["match_type"] == "exact"
    assert res["page"] == EXPECTED_EXACT_PAGE
    assert res["end_page"] == EXPECTED_EXACT_PAGE
    assert math.isclose(res["similarity"], EXPECTED_MAX_EXACT_SIM, abs_tol=SIMILARITY_TOL)
    assert "decom-" in res["matched_excerpt"]


def test_negative_control_altered_quote_close_match_and_missing() -> None:
    """Negative control: mildly altered quote -> close_match; fabricated quote -> missing."""
    pages = [
        "Introduction covering DFT calculations on transition metal oxides.",
        (
            "The adsorption energy of molecular oxygen on the stepped platinum surface "
            "decreases linearly with increasing surface strain across all tested slabs."
        ),
    ]
    close_quote = (
        "The adsorption energy of molecular oxygen on the stepped platinum facet "
        "decreases linearly with increasing surface strain across all tested slabs."
    )
    close_res = citeguard.verify_quote_in_pages(close_quote, pages, fuzzy_threshold=FUZZY_THRESHOLD)
    assert close_res["match_type"] == "close_match"
    assert close_res["page"] == 2
    assert EXPECTED_MIN_CLOSE_SIM <= close_res["similarity"] < EXPECTED_MAX_EXACT_SIM

    missing_quote = (
        "Quantum tunneling of lithium ions completely vanishes above room temperature "
        "in amorphous silicon dioxide nanowires."
    )
    missing_res = citeguard.verify_quote_in_pages(
        missing_quote, pages, fuzzy_threshold=FUZZY_THRESHOLD
    )
    assert missing_res["match_type"] == "missing"
    assert missing_res["page"] is None
    assert missing_res["similarity"] < FUZZY_THRESHOLD


def test_negative_control_secondary_citation_stripped() -> None:
    """Negative control: inline secondary citations stripped while Miller index [001] kept."""
    excerpt = (
        "As demonstrated by Foo et al. (2019), oxygen vacancy formation on the [001] facet "
        "lowers the barrier by 0.42 eV (Smith et al., 2020; Lee & Park, 2018) [1, 4-6] "
        "and agrees with earlier benchmarks \\cite{chen2017} [@zhao2021]."
    )
    res = citeguard.strip_secondary_citations(excerpt)
    cleaned = res["cleaned_text"]
    assert res["removed_count"] == 5
    assert "Foo et al." not in cleaned
    assert "Smith et al." not in cleaned
    assert "[1, 4-6]" not in cleaned
    assert "\\cite{chen2017}" not in cleaned
    assert "[@zhao2021]" not in cleaned
    assert "[001]" in cleaned
    assert "0.42 eV" in cleaned


def test_negative_control_evidence_table_honesty_contradictions_blocked() -> None:
    """Negative control: abstract-only supported claim and page-without-quote are blocked."""
    rows = [
        {
            "item_key": "K001",
            "study": "Smith 2021",
            "finding": "Catalyst improves yield by 20%.",
            "quotation": "",
            "page": "",
            "coverage": "abstract",
            "support": "supported",
        },
        {
            "item_key": "K002",
            "study": "Lee 2022",
            "finding": "Band gap widens to 1.65 eV.",
            "quotation": "",
            "page": "p. 7",
            "coverage": "passage",
            "support": "supported",
        },
        {
            "item_key": "K003",
            "study": "Chen 2023",
            "finding": "Unavailable PDF.",
            "quotation": "Should not exist when unavailable.",
            "page": "",
            "coverage": "unavailable",
            "support": "unverified",
        },
    ]
    res = citeguard.lint_evidence_table(rows)
    assert res["passed"] is False
    codes = {err["code"] for err in res["errors"]}
    assert "HONESTY_CONTRADICTION_NON_PASSAGE_SUPPORT" in codes
    assert "PAGE_WITHOUT_QUOTATION" in codes
    assert "PASSAGE_WITHOUT_QUOTATION" in codes
    assert "UNAVAILABLE_WITH_QUOTATION" in codes
    assert res["coverage_counts"]["abstract"] == 1
    assert res["support_counts"]["supported"] == 2


def test_negative_control_csv_formula_injection_and_negative_number_preserved() -> None:
    """Negative control: Excel formula triggers neutralized while pure -1.42 is untouched."""
    rows = [
        {
            "item_key": "K1",
            "delta_e_ev": "-1.42",
            "offset_ev": "+0.05",
            "finding": "=cmd|' /C calc'!A0",
            "note": "@SUM(1+1)*cmd|' /C calc'!A0",
            "extra": "-cmd|' /C calc'!A0",
        }
    ]
    res = citeguard.format_safe_csv(rows)
    assert res["guarded_count"] == 3
    parsed_rows = list(csv.DictReader(io.StringIO(res["csv_text"])))
    assert len(parsed_rows) == 1
    row = parsed_rows[0]
    assert row["delta_e_ev"] == "-1.42"
    assert row["offset_ev"] == "+0.05"
    assert row["finding"].startswith("'=")
    assert row["note"].startswith("'@")
    assert row["extra"].startswith("'-")


def test_negative_control_bibtex_nested_braces_ids_dupes_and_tortured_phrases() -> None:
    """Negative control: nested braces stay intact; bad IDs, dupes, tortured phrases caught."""
    bib = (
        "@article{jumper2021,\n"
        "  title = {Highly Accurate Protein Structure Prediction with {AlphaFold} and {DFT+U}},\n"
        "  author = {Jumper, John},\n"
        "  year = {2021},\n"
        "  doi = {10.1038/s41586-021-03819-2},\n"
        "  pmid = {34265844}\n"
        "}\n"
        "@article{jumper2021_dup,\n"
        "  title = {Highly Accurate Protein Structure Prediction with AlphaFold and DFT+U!},\n"
        "  author = {Jumper, John},\n"
        "  year = {2021},\n"
        "  doi = {https://doi.org/10.1038/s41586-021-03819-2}\n"
        "}\n"
        "@article{papermill2024,\n"
        "  title = {Counterfeit Consciousness and Colossal Information for Bosom Peril Diagnosis},\n"
        "  author = {Fake, Author},\n"
        "  year = {2024},\n"
        "  doi = {10.1000/xyz123},\n"
        "  pmid = {012345},\n"
        "  isbn = {978-0-306-40615-9}\n"
        "}\n"
        "@book{badisbn10,\n"
        "  title = {Broken Checksum Book},\n"
        "  author = {Anon, Writer},\n"
        "  year = {2020},\n"
        "  isbn = {0-306-40615-3}\n"
        "}\n"
    )
    res = citeguard.audit_bibtex_and_integrity(bib)
    assert res["passed"] is False
    assert res["entry_count"] == 4
    first_title = res["entries"][0]["fields"]["title"]
    assert "{AlphaFold}" in first_title
    assert "{DFT+U}" in first_title

    issue_codes = [item["code"] for item in res["identifier_issues"]]
    assert "INVALID_DOI" in issue_codes
    assert "INVALID_PMID" in issue_codes
    assert issue_codes.count("INVALID_ISBN") == 2

    assert len(res["duplicates"]["dois"]) == 1
    assert len(res["duplicates"]["titles"]) == 1

    tp_phrases = {sig["tortured_phrase"] for sig in res["tortured_phrase_signals"]}
    assert "counterfeit consciousness" in tp_phrases
    assert "colossal information" in tp_phrases
    assert "bosom peril" in tp_phrases
    assert all(sig["signal_id"].startswith("tp-") for sig in res["tortured_phrase_signals"])


def test_negative_control_extract_pdf_missing_file() -> None:
    """Negative control: extract_pdf_pages raises FileNotFoundError on nonexistent PDF."""
    missing_path = Path("/nonexistent_dir_citeguard_test/missing.pdf")
    raised = False
    try:
        citeguard.extract_pdf_pages(missing_path)
    except FileNotFoundError:
        raised = True
    assert raised is True


def test_clean_control_evidence_table_and_csv() -> None:
    """Clean control: honest passage-grounded evidence table passes with zero issues."""
    rows = [
        {
            "item_key": "K100",
            "study": "Jumper 2021",
            "finding": "Atomic-accuracy protein structure prediction.",
            "quotation": "AlphaFold regularly achieves accuracy competitive with experiment.",
            "page": "p. 583",
            "page_exact": True,
            "coverage": "passage",
            "support": "supported",
            "delta_e_ev": "-1.42",
        },
        {
            "item_key": "K101",
            "study": "Pending 2025",
            "finding": "Abstract notes improved stability.",
            "quotation": "",
            "page": "",
            "page_exact": False,
            "coverage": "abstract",
            "support": "unverified",
            "delta_e_ev": "-0.85",
        },
    ]
    lint_res = citeguard.lint_evidence_table(rows)
    assert lint_res["passed"] is True
    assert lint_res["error_count"] == 0
    assert lint_res["warning_count"] == 0

    csv_res = citeguard.format_safe_csv(rows)
    assert csv_res["guarded_count"] == 0
    assert "-1.42" in csv_res["csv_text"]


def test_clean_control_bibtex_valid_ids_and_legitimate_prose() -> None:
    """Clean control: valid nested BibTeX with valid DOI/PMID/ISBN-10/13 passes cleanly."""
    bib = (
        "@article{jumper2021,\n"
        "  title = {Highly Accurate Protein Structure Prediction with {AlphaFold}},\n"
        "  author = {Jumper, John and Evans, Richard},\n"
        "  journal = {Nature},\n"
        "  year = {2021},\n"
        "  doi = {10.1038/s41586-021-03819-2},\n"
        "  pmid = {34265844},\n"
        "  abstract = {Artificial intelligence and deep learning accelerate X-ray diffraction analysis.}\n"
        "}\n"
        "@book{textbook10,\n"
        "  title = {Quantum Chemistry Foundations},\n"
        "  author = {Szabo, Attila},\n"
        "  year = {1996},\n"
        "  isbn = {0-306-40615-2}\n"
        "}\n"
        "@book{textbook13,\n"
        "  title = {Molecular Electronic Structure Theory},\n"
        "  author = {Helgaker, Trygve},\n"
        "  year = {2000},\n"
        "  isbn = {978-0-306-40615-7}\n"
        "}\n"
    )
    res = citeguard.audit_bibtex_and_integrity(bib)
    assert res["passed"] is True
    assert res["entry_count"] == 3
    assert len(res["parse_errors"]) == 0
    assert len(res["identifier_issues"]) == 0
    assert len(res["duplicates"]["citekeys"]) == 0
    assert len(res["duplicates"]["dois"]) == 0
    assert len(res["duplicates"]["titles"]) == 0
    assert len(res["tortured_phrase_signals"]) == 0


def test_clean_control_secondary_strip_no_citations() -> None:
    """Clean control: scientific text without citations is unchanged."""
    clean_excerpt = (
        "The [001] rutile facet exhibits an adsorption energy of -1.42 eV "
        "(measured at 300 K) and correspondence goes to user@institute.edu."
    )
    res = citeguard.strip_secondary_citations(clean_excerpt)
    assert res["removed_count"] == 0
    assert res["cleaned_text"] == clean_excerpt


def test_cli_subcommands_end_to_end() -> None:
    """Verify all 5 CLI subcommands parse, verify-quote, strip-secondary, lint-evidence, audit-bib."""
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp = Path(tmp_str)
        draft_path = tmp / "draft.md"
        draft_path.write_text("Recent work [@smith2020] confirmed the effect.", encoding="utf-8")

        pages_path = tmp / "pages.json"
        pages_path.write_text(
            json.dumps(["Intro page.", "Thermal decom-\n position stopped cleanly."]),
            encoding="utf-8",
        )

        excerpt_path = tmp / "excerpt.txt"
        excerpt_path.write_text("Data confirm this trend (Lee et al., 2020).", encoding="utf-8")

        ev_path = tmp / "evidence.json"
        ev_csv = tmp / "safe.csv"
        ev_path.write_text(
            json.dumps(
                [
                    {
                        "item_key": "K1",
                        "coverage": "passage",
                        "support": "supported",
                        "quotation": "Exact verified quote here.",
                        "page": "2",
                        "val": "-1.42",
                    }
                ]
            ),
            encoding="utf-8",
        )

        bib_path = tmp / "refs.bib"
        bib_path.write_text(
            "@article{k1, title={{AlphaFold} Benchmark}, doi={10.1038/s41586-021-03819-2}, year={2021}}",
            encoding="utf-8",
        )

        def _run_cli(argv: list[str]) -> tuple[int, dict[str, object]]:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = citeguard.main(argv)
            return rc, json.loads(buf.getvalue())

        rc1, out1 = _run_cli(["parse", str(draft_path)])
        assert rc1 == 0
        assert len(out1["citations"]) == 1

        rc2, out2 = _run_cli(
            ["verify-quote", "--quote", "Thermal decomposition stopped cleanly", "--pages-json", str(pages_path), "--strict"]
        )
        assert rc2 == 0
        assert out2["match_type"] == "exact"
        assert out2["page"] == 2

        rc3, out3 = _run_cli(["strip-secondary", str(excerpt_path)])
        assert rc3 == 0
        assert out3["removed_count"] == 1

        rc4, out4 = _run_cli(["lint-evidence", str(ev_path), "--csv-out", str(ev_csv), "--strict"])
        assert rc4 == 0
        assert out4["passed"] is True
        assert ev_csv.is_file()

        rc5, out5 = _run_cli(["audit-bib", str(bib_path), "--strict"])
        assert rc5 == 0
        assert out5["passed"] is True


def run_all_tests() -> int:
    """Execute every test function in deterministic order and report pass count."""
    test_fns = [
        test_parse_citations_7pass_all_levels_and_code_masking,
        test_parse_citations_same_sentence_quote_binding,
        test_opaque_key_generation_and_hallucination_filter,
        test_negative_control_hyphenated_pdf_quote_exact_page,
        test_negative_control_altered_quote_close_match_and_missing,
        test_negative_control_secondary_citation_stripped,
        test_negative_control_evidence_table_honesty_contradictions_blocked,
        test_negative_control_csv_formula_injection_and_negative_number_preserved,
        test_negative_control_bibtex_nested_braces_ids_dupes_and_tortured_phrases,
        test_negative_control_extract_pdf_missing_file,
        test_clean_control_evidence_table_and_csv,
        test_clean_control_bibtex_valid_ids_and_legitimate_prose,
        test_clean_control_secondary_strip_no_citations,
        test_cli_subcommands_end_to_end,
    ]
    for fn in test_fns:
        fn()
    print(f"PASS: {len(test_fns)}/{len(test_fns)} citeguard tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_all_tests())
