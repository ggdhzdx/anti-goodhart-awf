# Isolated Blind Peer Review, Steel-Man Defense, and Rebuttal Tactics (rc.17)

Use this protocol alongside `scripts/prose_and_review_guard.py` whenever running multi-reviewer pre-submission audits or drafting point-by-point author rebuttals.

## 1. Three-Blind-Reviewer Isolation Freeze

1. **Immutable Review Package**: Freeze the manuscript, figures, tables, and SI into a read-only bundle stripped of prior review conclusions, author excuses, or meta-commentary.
2. **Parallel Isolated Blind Reviews**: Launch 3 independent reviewer contexts in parallel (Domain Senior, Theory/Methodology, Experimental/Data Auditor). Reviewers must never see each other's reports or prior rounds.
3. **Raw Report Freeze**: Record SHA-256 hashes of all 3 raw reports immediately after generation. Never edit or deduplicate raw reviewer outputs to manufacture artificial diversity.
4. **Deterministic Forensic Backstop**: Before editorial synthesis, run `audit_panel_claims_blind(manuscript_text, reviewer_claims)` to SHA-256 blind reviewer seat identities (`c001..cNNN`) and deterministically verify every verbatim quote, Section/Figure/Table reference, and cited numerical value against the manuscript. Drop or flag `absent_quotation`, `missing_reference`, and `misreported_number` hallucinations before acting on a critique.

## 2. Sub-Claim Atomization and Whole-Paper Steel-Man Defense

1. **Atomize Bundled Weaknesses**: Split every multi-part critique into atomic sub-claims (`SC-1`, `SC-2`, ...) before computing cross-reviewer consensus.
2. **Transport Severity Verbatim**: Preserve each reviewer's original severity without silent inflation or dilution; treat silence from other reviewers strictly as `not-mentioned`, never as disagreement.
3. **Whole-Paper Steel-Man Defense**: Before accepting any major substantive critique as requiring manuscript surgery, run an independent whole-paper defender against the full manuscript and frozen claim spine, classifying the critique under one of five grounds:
   - `addressed-in-text` (already resolved elsewhere; add a forward cross-reference rather than rewriting),
   - `out-of-scope` (demands a separate study outside stated boundaries),
   - `would-drift-anchor` (applying the suggestion would contradict or weaken a verified headline result),
   - `severity-overstated` (valid minor clarification mislabeled as major), or
   - `charge-stands` (genuine gap requiring concrete revision or new evidence).

## 3. OpenReview Six-Mindset Rebuttal Rules

Empirical clustering of peer-review trajectories identifies six reviewer mindsets:
- **High-conversion clusters**: `C3 Precision-Constructive` (36.1% score-up) and `C4 Mild-Skeptical` (18.7% score-up).
- **Resistant / confirming clusters**: `C0 Authoritative-Negative`, `C5 Harsh-Negative`, `C1 Mild-Constructive`, `C2 Concise-Positive`.

Follow the highest positive effect-size tactics (`structure_quality` $d = 1.107$, `paper_grounding` $d = 1.074$, `clarification_quality` $d = 1.070$) using the four-part template **Acknowledge → Direct Answer → Quantitative Evidence / New Data → Exact Revision Locator**:

1. **Ban Empty Future-Tense Promises** (`vague_future_work` $d = -0.727$, `overpromise_risk` $d = -0.432$): Never reply *"we will add this in future work"* or leave `Section TBD` locators; either complete the revision/analysis now or justify boundaries with existing data.
2. **Ban Performative Modesty**: Never weaken or apologize away evidence-backed conclusions merely to appear humble. Revise a claim only when genuine counter-evidence or statistical uncertainty warrants narrowing its scope.
3. **Enforce Atomic Sub-Question Closure**: A bundled reviewer comment remains open until every constituent sub-question is explicitly answered with grounded evidence (`evaluate_rebuttal_tactics`).
