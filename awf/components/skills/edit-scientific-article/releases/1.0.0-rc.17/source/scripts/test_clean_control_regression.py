#!/usr/bin/env python3
"""Test 7 Clean Control + Decoys regression suite for prose_and_review_guard.py.

Verifies two invariant guarantees for edit-scientific-article@1.0.0-rc.17:
  1. Clean Control (zero false positives): publication-grade chemistry/materials
     prose with legitimate Methods passive voice, domain nominalizations, grounded
     epistemic hedges, mM vs mm distinction, consistent Decimal precision, valid
     reviewer citations, and evidence-backed rebuttals passes with 0 flags.
  2. Deterministic Decoys (100% catch): AI-slop / workflow trace leaks, unsupported
     fabricated numbers, Decimal precision & unit drift, misquoted/unsupported blind
     panel claims, and empty-promise / performative-modesty / open-subquestion
     rebuttals are each deterministically flagged.
"""

from __future__ import annotations

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from prose_and_review_guard import (  # noqa: E402
    SHORT_RUN_MAX_WARN,
    TRAILING_PARTICIPLE_RATIO_WARN,
    audit_decimal_and_unit_drift,
    audit_panel_claims_blind,
    compute_prose_style_metrics,
    evaluate_rebuttal_tactics,
    unsupported_numbers,
)

ZERO = 0
ONE = 1
TWO = 2
THREE = 3
FOUR = 4
EXPECTED_CLEAN_MIN_WORDS = 70
EXPECTED_CLEAN_MIN_SENTENCES = 4
EXPECTED_DECOY_MIN_TRACES = 4


CLEAN_CHEMISTRY_SOURCE = (
    "Interfacial dipole alignment across NiO/Me-4PACz/perovskite junctions was evaluated "
    "at 298.15 K using density functional theory and ultraviolet photoelectron spectroscopy "
    "(Figure 2, Table 1). Self-assembled monolayer films were spin-coated from a 5 mM ethanol "
    "solution onto 5 mm glass substrates to form a 250 nm absorber layer after thermal "
    "recrystallization and surface passivation. The computed adsorption energy reached "
    "-0.62 eV and the valence-band offset decreased by 0.50 eV relative to bare NiO. "
    "Time-resolved photoluminescence decay yielded a carrier lifetime of 485 ns, which "
    "suggests reduced nonradiative recombination and is consistent with lower trap density "
    "(1.4e15 cm^-3, power conversion efficiency 24.6%)."
)

CLEAN_CHEMISTRY_ABSTRACT = (
    "Interfacial dipole alignment across NiO/Me-4PACz/perovskite junctions was evaluated "
    "at 298.15 K using density functional theory and ultraviolet photoelectron spectroscopy "
    "(Figure 2, Table 1). Self-assembled monolayer films were deposited from a 5 mM ethanol "
    "solution onto 5 mm substrates, producing a 250 nm absorber after thermal recrystallization "
    "and surface passivation. The computed adsorption energy reached -0.62 eV, while the "
    "valence-band offset decreased by 0.50 eV relative to bare NiO. Time-resolved "
    "photoluminescence decay yielded a carrier lifetime of 485 ns, which suggests reduced "
    "nonradiative recombination and is consistent with a power conversion efficiency of 24.6%."
)

CLEAN_CHEMISTRY_RESULTS = (
    "As summarized in Table 1 and Figure 2, the adsorption energy of Me-4PACz on NiO "
    "remained -0.62 eV and the valence-band offset shifted by 0.50 eV across all three "
    "supercell models, including both bridge and chelating anchor geometries. Films cast "
    "from the 5 mM precursor solution on 5 mm substrates retained a uniform 250 nm "
    "thickness without pinholes, achieving a 485 ns carrier lifetime and 24.6% efficiency."
)


def test_clean_control_chemistry_prose_zero_false_positives() -> None:
    """Test 7 Clean Control: well-written chemistry prose yields 0 false-positive flags."""
    style = compute_prose_style_metrics(CLEAN_CHEMISTRY_ABSTRACT)
    assert style["passed"] is True
    assert style["flags"] == []
    assert style["word_count"] >= EXPECTED_CLEAN_MIN_WORDS
    assert style["sentence_count"] >= EXPECTED_CLEAN_MIN_SENTENCES
    assert style["workflow_trace_count"] == ZERO
    assert style["booster_count"] == ZERO
    assert style["self_praise_count"] == ZERO
    assert style["trailing_participle_ratio"] <= TRAILING_PARTICIPLE_RATIO_WARN
    assert style["short_run_max"] < SHORT_RUN_MAX_WARN
    assert style["hedge_count"] >= TWO

    num_audit = unsupported_numbers(CLEAN_CHEMISTRY_ABSTRACT, CLEAN_CHEMISTRY_SOURCE)
    assert num_audit["passed"] is True
    assert num_audit["unsupported"] == []
    assert num_audit["unsupported_count"] == ZERO

    drift = audit_decimal_and_unit_drift(
        {"abstract.md": CLEAN_CHEMISTRY_ABSTRACT, "results.md": CLEAN_CHEMISTRY_RESULTS}
    )
    assert drift["passed"] is True
    assert drift["drift_count"] == ZERO
    assert drift["decimal_precision_drifts"] == []
    assert drift["unit_drifts"] == []

    claims = [
        {
            "seat": "R1",
            "claim_id": "W1",
            "claim_text": (
                'In Figure 2 and Table 1, the manuscript states "The computed adsorption energy '
                'reached -0.62 eV" and reports a 485 ns carrier lifetime.'
            ),
        }
    ]
    blind = audit_panel_claims_blind(CLEAN_CHEMISTRY_ABSTRACT, claims)
    assert blind["passed"] is True
    assert blind["verified_count"] == ONE
    assert blind["misquoted_count"] == ZERO
    assert blind["unsupported_count"] == ZERO
    assert blind["claims"][ZERO]["blind_id"] == "c001"

    rebuttal = evaluate_rebuttal_tactics(
        [
            {
                "item_id": "R1-Q1",
                "reviewer_comment": (
                    "Did thermal annealing alter the NiO work function? "
                    "How sensitive is the adsorption energy to slab thickness?"
                ),
                "author_response": (
                    "We have added UPS measurements after thermal annealing in Section 3.2 "
                    "(Table 1), showing that the NiO work function changes by less than 0.04 eV. "
                    "We also tested 4-layer and 6-layer slab thickness models in Note S2, where "
                    "the adsorption energy varies by only 0.02 eV (-0.62 eV vs -0.64 eV)."
                ),
            }
        ]
    )
    assert rebuttal["passed"] is True
    assert rebuttal["flagged_item_count"] == ZERO
    assert rebuttal["empty_promise_count"] == ZERO
    assert rebuttal["performative_modesty_count"] == ZERO
    assert rebuttal["unaddressed_subquestion_count"] == ZERO


def test_decoy_ai_slop_and_workflow_trace_caught() -> None:
    """Decoy 1: AI clichés, boosters, trailing participles, telegraph runs, and workflow leaks."""
    slop_draft = (
        "In this work, we delve into the pivotal role of interfacial passivation, "
        "highlighting its seamless performance across devices. "
        "According to the notes, the provided results undeniably prove that the supplied data "
        "completely eliminates recombination, underscoring a paradigm shift that paves the way "
        "for future solar cells, thereby enabling unprecedented stability. "
        "Gap \u2192 method \u2192 result. "
        "Films stayed flat. Losses dropped fast. Yield rose sharply. Devices lasted long."
    )
    style = compute_prose_style_metrics(slop_draft)
    assert style["passed"] is False
    assert style["workflow_trace_count"] >= EXPECTED_DECOY_MIN_TRACES
    assert style["self_praise_count"] >= THREE
    assert style["booster_count"] >= TWO
    assert style["trailing_participle_count"] >= THREE
    assert style["short_run_max"] >= FOUR
    flag_codes = {item["code"] for item in style["flags"]}
    assert "workflow_trace_leak" in flag_codes
    assert "excessive_short_sentence_run" in flag_codes
    assert "booster_overclaim" in flag_codes
    assert "ai_self_praise" in flag_codes
    assert "ai_trailing_participle" in flag_codes


def test_decoy_unsupported_numbers_caught() -> None:
    """Decoy 2: fabricated numbers caught while chemical formulas and source values pass."""
    draft = (
        "Using TiO2 and CH3NH3PbI3 at 298.15 K, the adsorption energy reached -0.62 eV "
        "in Figure 2 [1, 2] (2024), while optical retention reached 94.7% over 18.3 ms."
    )
    audit = unsupported_numbers(draft, CLEAN_CHEMISTRY_SOURCE)
    assert audit["passed"] is False
    assert audit["unsupported_count"] == TWO
    assert "94.7%" in audit["unsupported"]
    assert "18.3" in audit["unsupported"]
    assert "-0.62" not in audit["unsupported"]
    assert "298.15" not in audit["unsupported"]


def test_decoy_decimal_precision_and_unit_drift_caught() -> None:
    """Decoy 3: Decimal precision drift and um/μm + mm/cm drift caught without flagging mM vs mm."""
    files = {
        "abstract.md": (
            "The valence-band offset was 0.5 eV for films cast from 5 mM precursor onto "
            "a 5 mm substrate with a 500 um active channel and 10 mm contact pitch."
        ),
        "results.md": (
            "Detailed fitting gave a valence-band offset of 0.50 eV on a 0.5 mm active "
            "channel (500 \u03bcm nominal width) and 1 cm contact pitch with 5 mM electrolyte."
        ),
    }
    drift = audit_decimal_and_unit_drift(files)
    assert drift["passed"] is False
    assert len(drift["decimal_precision_drifts"]) >= ONE
    precision_anchors = {d["canonical_value"] for d in drift["decimal_precision_drifts"]}
    assert "0.5" in precision_anchors

    unit_kinds = {u["kind"] for u in drift["unit_drifts"]}
    assert "unit_notation_drift" in unit_kinds
    assert "equivalent_unit_drift" in unit_kinds
    for entry in drift["unit_drifts"]:
        assert "mM" not in entry["units_observed"]


def test_decoy_blind_panel_claims_misquoted_and_unsupported_caught() -> None:
    """Decoy 4: blinded panel audit catches absent quotations, missing refs, and wrong numbers."""
    claims = [
        {
            "seat": "R1",
            "claim_id": "W1",
            "claim_text": (
                'The authors claim "all defects are eliminated at 700 K" in Section 2, '
                "contradicting standard thermodynamics."
            ),
        },
        {
            "seat": "R2",
            "claim_id": "W2",
            "claim_text": (
                "Figure 9 reports an unrealistic barrier of 412 meV without error bars."
            ),
        },
        {
            "seat": "R3",
            "claim_id": "W3",
            "claim_text": (
                'Table 1 documents "The computed adsorption energy reached -0.62 eV" '
                "together with a 24.6% efficiency."
            ),
        },
    ]
    blind = audit_panel_claims_blind(CLEAN_CHEMISTRY_ABSTRACT, claims)
    assert blind["passed"] is False
    assert blind["total_claims"] == THREE
    assert blind["verified_count"] == ONE
    assert blind["misquoted_count"] == ONE
    assert blind["unsupported_count"] == ONE
    blind_ids = [row["blind_id"] for row in blind["claims"]]
    assert blind_ids == ["c001", "c002", "c003"]
    for row in blind["claims"]:
        assert "seat" not in row
    verdicts = {row["verdict"] for row in blind["claims"]}
    assert verdicts == {"verified", "misquoted", "unsupported"}


def test_decoy_rebuttal_empty_promise_modesty_and_open_subquestion_caught() -> None:
    """Decoy 5: empty future promises, performative modesty, and open sub-questions caught."""
    items = [
        {
            "item_id": "R1-W1",
            "reviewer_comment": "Please include long-term thermal stability aging tests.",
            "author_response": (
                "Thank you for this insightful suggestion. We will add long-term thermal "
                "stability aging tests in our future work."
            ),
        },
        {
            "item_id": "R2-W1",
            "reviewer_comment": "Is the interfacial dipole trend robust?",
            "author_response": (
                "We humbly apologize and agree that our work is merely preliminary, "
                "so we have toned down our claims across the manuscript."
            ),
        },
        {
            "item_id": "R3-W1",
            "reviewer_comment": (
                "How was the XPS binding energy calibrated? "
                "What solvent evaporation rate controlled film crystallization?"
            ),
            "author_response": (
                "We have added the XPS binding energy calibration protocol in Section 2.3 "
                "(Table 1), referencing adventitious carbon at 284.8 eV."
            ),
        },
    ]
    rebuttal = evaluate_rebuttal_tactics(items)
    assert rebuttal["passed"] is False
    assert rebuttal["total_items"] == THREE
    assert rebuttal["flagged_item_count"] == THREE
    assert rebuttal["empty_promise_count"] == ONE
    assert rebuttal["performative_modesty_count"] == ONE
    assert rebuttal["unaddressed_subquestion_count"] == ONE
    issue_sets = {row["item_id"]: set(row["issues"]) for row in rebuttal["items"]}
    assert "empty_future_promise" in issue_sets["R1-W1"]
    assert "performative_modesty_without_counter_evidence" in issue_sets["R2-W1"]
    assert "unaddressed_subquestion" in issue_sets["R3-W1"]


def run_all_tests() -> int:
    tests = [
        test_clean_control_chemistry_prose_zero_false_positives,
        test_decoy_ai_slop_and_workflow_trace_caught,
        test_decoy_unsupported_numbers_caught,
        test_decoy_decimal_precision_and_unit_drift_caught,
        test_decoy_blind_panel_claims_misquoted_and_unsupported_caught,
        test_decoy_rebuttal_empty_promise_modesty_and_open_subquestion_caught,
    ]
    for fn in tests:
        fn()
    print(f"PASS: test_clean_control_regression ({len(tests)}/{len(tests)} tests passed, 0 false positives)")
    return ZERO


if __name__ == "__main__":
    sys.exit(run_all_tests())
