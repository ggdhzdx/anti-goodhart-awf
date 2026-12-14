---
name: edit-scientific-article
description: Edit, polish, and review scientific manuscripts, ESI, grant proposals, and rebuttals for scholarly tone, lossless clarity (check_lossless_clarity.py), conservation (check_revision.py), prose/drift/blind-claim/rebuttal guards (prose_and_review_guard.py), and 4-way figure sync.
---

# Edit scientific articles and grant proposals

Start from the latest authoritative manuscript. If the user has manually edited a
document, treat that version as the source of truth and preserve its changes. Do
not regenerate it from an older Markdown, HTML, LaTeX, or DOCX source without
first reconciling the differences.

Before editing, read [references/writing-principles-zh.md](references/writing-principles-zh.md).
When editing or reviewing a funding proposal (NSFC, NSF, NIH, fellowship, or
foundation grant), also read [references/grant-proposals.md](references/grant-proposals.md).
When learning from user revisions or turning examples into reusable rules, also
read [references/revision-learning.md](references/revision-learning.md).
When running isolated multi-reviewer audits or drafting author rebuttals, also
read [references/isolated-blind-review-and-rebuttal.md](references/isolated-blind-review-and-rebuttal.md).

## Editing workflow

1. Identify the document's genre (journal manuscript, ESI, rebuttal, or **grant
   proposal**), audience, authoritative source, and requested output. Preserve
   the user's scientific terminology verbatim (never cycle synonyms for a defined
   technical concept) unless it is ambiguous or factually inconsistent.
2. When polishing or de-AI-ifying an existing draft (`.tex`, `.md`, `.txt`, or
   `.docx`), run a baseline audit first:
   ```bash
   python scripts/check_revision.py audit <AUTHORITATIVE_DRAFT>
   ```
   to pinpoint candidate AI stock phrases, exaggerated modifiers, undefined coined
   labels, stacked connectives, em-dash overuse, and unresolved placeholders.
3. Build the reader's understanding in dependency order: object and context,
   plain-language meaning, technical definition, method or equation, result,
   interpretation, and consequence.
4. Check every mechanism paragraph for a complete chain: changed cause or
   structure, affected process, observed result, and downstream consequence.
   Match verb strength strictly to evidence strength: reserve `prove` / `证明`
   for mathematical theorems or exact analytical derivations; use `show`,
   `indicate`, or `improve X by A–B% over strongest baseline (Table Y, p < 0.01)`
   for empirical/numerical results; prefer attributed ranges over unstated single
   averages. Never invent missing benchmarks or citations—insert
   `[[EVIDENCE: required data/source]]` and alert the author.
5. Introduce each metric before its first result. Explain in ordinary language
   what physical, chemical, biological, or statistical process it measures and how
   to read an increase or decrease (generalist onboarding), then give symbols,
   equations, parameters, and methodological details. When reporting core
   performance or yield metrics, state the relevant theoretical limit or
   stoichiometric baseline, reference state origin, and background/substrate
   subtraction protocol where applicable.
6. **Enforce 4-way visual panel-by-panel readback and cross-modal precision synchronization**:
   - Never write or revise figure captions or figure-discussion paragraphs from
     memory or older drafts. Visually inspect every final figure file and build a
     panel-by-panel `(a), (b), (c)...` inventory checking:
     (i) exact panel count and left-to-right/top-to-bottom order (never merge two
     separate panels into one label or swap panel letters);
     (ii) exact axis ranges, bounds, units, and legends;
     (iii) exact numbers, slopes, peak positions, and callout labels annotated
     directly inside the graphic (e.g., bar-chart top labels that may be rounded
     relative to raw supplementary tables);
     (iv) exact scale bar values drawn on microscopy/optical photos (distinguishing
     outer vs. inset scale bars; never hallucinate a scale bar that is absent from
     the image);
     (v) exact ordering of comma-separated multi-item table entries (e.g., modes,
     phases, or regimes) so they match the panel/mode sequence in the corresponding figure.
   - Maintain uniform decimal precision for any given physical quantity across all
     sections of the main text, captions, and tables.
   - When figures are updated to a new calculation or experimental batch,
     simultaneously synchronize all numerical values and descriptions across the
     Abstract, Main Text, Figure Captions, and Supporting Information Tables.
7. **Maintain pure continuous journal prose and zero internal work codes**:
   - Write all journal manuscript sections (Abstract, Introduction, Results &
     Discussion, Conclusion, Experimental & Computational Methods, Supporting
     Information text) as continuous scholarly paragraphs. Never use bullet-point
     lists or numbered work-report lists to present results, mechanism factors,
     or methods.
   - Strip all internal project, slide, or task codes (`Slide 15`, `PPT 第 X 页`,
     `P0 / P1 / P2-A / P2-B / P3`, `Route 1–4`, `Step 1–4`) and mixed draft tags
     from headings, tables, captions, and prose.
   - **Pre-Writing Project Jargon Prevention (`GLOSSARY_AND_JARGON_MAP.json` / Source-Side Translation)**: Never translate code comments, helper names, or team nicknames verbatim into scientific prose or flowchart boxes (Type-1 jargon: `高斯核屋顶`, `桥键退休`, `第 0 阶段`, `FIRE 抛光`, `rc9`, naked `.py`/`.json` filenames outside parameter-entry tables). Equally ban **Type-2 invented composite algorithmic acronyms** in overviews, section headings, and flowcharts (e.g., packing `4 壳层 AOM-KRR` + `Kabsch 旋转叠合密度` + `屏蔽泊松有效势` into one overview box before explaining physical intent): every overview diagram and subsection opening MUST pass a **5-second outside-peer comprehensibility check**—state the physical problem and approximation intent first, then introduce low-level algorithm names and equations.
8. Make methods independently reproducible from the stated inputs, versions,
   parameters, sampling rules, analysis definitions, and statistics. Move paths,
   hashes, and internal switches to supplementary or provenance material unless
   they are scientifically meaningful.
9. Cite software and methods at first substantive mention using official
   recommended citations, original method papers, or versioned documentation.
   Replace bracketed citation dumps (`[3, 7, 9, 12, 15]`) with focused comparison
   against the closest prior work. Never invent a citation for a local script.
10. **Mandatory Post-Rewrite Deterministic Invariant Gate (`scripts/check_revision.py`)**:
    - Before delivering any polished, condensed, or revised manuscript (`.tex`,
      `.md`, `.txt`, or `.docx`), execute:
      ```bash
      python scripts/check_revision.py compare <ORIGINAL_FILE> <REVISED_FILE>
      ```
    - Verify `exit code == 0`: **zero unintended changes** to numerical values
      (including minus signs, decimals, and scientific notation), mathematical
      formulas (LaTeX math and native Word `<m:oMath>` OMML), citation keys,
      figure/table/equation cross-references, and formal theorem/definition
      environments.
    - Review all conservation warnings (lost epistemic qualifiers, signed-quantity
      polarity hazards, newly coined labels, and unresolved `[[EVIDENCE: ...]]`
      markers). If a number or citation was intentionally updated at the user's
      request, itemize every intentional change with line/section context in the
      final report.
11. **Pre-Writing Evidence Admissibility, Quarantine Register & Dual Heterogeneous Final Review (rc.13)**:
    - Never cite unoptimized frozen-snapshot fragments, noise-dominated means (`p >= 0.05` claimed as directional trends), electronic-delocalization artifacts (`P_spin > 1.35` for localized polarons), or superseded exploratory screens inside a journal manuscript, ESI, or figures (nor keep them via *"qualitative caveat"* laundering). Quarantine excluded runs outside the submitted manuscript/ESI into project-side `excluded_evidence_register.md` + `evidence_admissibility_ledger.json`.
    - Before making any blanket negative exclusion claim across nested controls, verify hierarchical subgroup contrasts across all calculated observables (`audit_hierarchical_subgroup_contrasts`).
    - Dispatch a Code-Grounded Physics Red-Team auditor (reading raw scripts/CSVs) plus independent **node02 `Gemini 4 Carbon (high)`** and **OpenAI `Codex` (`read-only`)** heterogeneous final reviews before submission/delivery (`blocking_findings == []`).
12. **Three-Tier Lossless Plain-Language Writing for Technical & Computational Guides (rc.16 — Prevention First, Soft Style Warnings, Objective Hard Gates Only)**:
    - **Tier 1 (Pre-Writing Layered Structure — Zero Blocking)**: Separate every technical/computational guide into three clean layers so readability never sacrifices scientific rigor: (a) **Overview & Flowcharts (`0.1`, `X.1`, diagrams)** state only *bottleneck -> approach -> deliverable* in plain language readable within 5 seconds; (b) **Detailed Algorithm & Equations (`X.2`)** open each subsection with 1–2 plain-language sentences giving physical intuition and motivation, unpack dense multi-step actions into crisp causal sentences, anchor each standard technical term with a brief plain gloss at first mention (never stripping the true term name), and present verbatim governing equations; (c) **Parameters & Scale Ledgers (`X.3`, `X.4`)** defer cutoffs, thresholds, atom counts, and validation tables into structured tables rather than stuffing them into dense prose paragraphs.
    - **Tier 2 (Soft Style Warnings — Non-Blocking, Exit Code `0`)**: Run `python scripts/check_lossless_clarity.py <TARGET>` (supporting `.json`, `.md`, `.txt`, `.docx`). Overlong dense sentences (`> 65` visible chars in overviews / `> 85` in body prose) emit non-blocking `WARNING` diagnostics only—never forcing robotic sentence chopping to beat a character counter.
    - **Tier 3 (Objective Hard Gates — Fast `< 0.1s` Exit `1` on Indisputable Defects Only)**: Hard-block strictly on 4 objective bugs: (i) unintended loss of display equations or numeric tokens when `--baseline <ORIGINAL>` is supplied during a plain-language rewrite; (ii) accidental duplicate-word typos (e.g., `全局 全局`, `局域局域`); (iii) unbalanced `{{OMML...}}` placeholders or raw LaTeX tokens leaked outside math; (iv) banned project idioms when `--jargon-ledger <GLOSSARY.json>` is supplied.
13. **Deterministic Prose, Drift, Blind-Claim & Rebuttal Guard (`scripts/prose_and_review_guard.py`, New in rc.17)**:
    - Run `compute_prose_style_metrics` / `unsupported_numbers` to catch AI-slop boosters, trailing evaluative participles, telegraph short-sentence runs, workflow-trace leaks (`the provided results`, `supplied`, `according to the notes`, leftover `→`), and numbers absent from source notes without false-flagging clean chemistry prose.
    - Run `audit_decimal_and_unit_drift` across manuscript/SI files to flag `Decimal` precision drift (`0.5` vs `0.50`) and case-sensitive equivalent-unit drift (`um`/`μm`, `mm`/`cm`) while strictly separating `mM` from `mm`.
    - Run `audit_panel_claims_blind` during 3-blind-reviewer isolation freezes (`references/isolated-blind-review-and-rebuttal.md`) to deterministically verify every verbatim reviewer quote, section/figure reference, and cited number against the manuscript before synthesis.
    - Run `evaluate_rebuttal_tactics` before sending any response letter to block empty future-tense promises, performative modesty without counter-evidence, and unaddressed sub-questions.

## Positive interpretation, scholarly whitelist, and evidence calibration

1. Prioritize direct positive explanations of objects, parameters, trends, and
   physical significance. State plainly what a parameter measures, what the data
   establish, and how to understand the result.
2. Conclude the sentence once meaning is clear. Do not routinely append defensive
   exclusion lists (e.g., avoid habitual strings like "does not represent...",
   "is not claimed as...", "cannot...").
3. Rewrite exclusionary patterns: convert "X does not represent Y; Z is not W"
   into positive statements: "X describes ...; Z provides ...; investigating Y
   or W requires ... evidence".
4. **Preserve legitimate scholarly constructs (do NOT over-correct like a blog humanizer)**:
   - Keep evidence-tied epistemic hedging (`suggests`, `is consistent with`, `may
     indicate`, `appears to`, `可能`, `提示`, `与……一致`) whenever uncertainty is
     genuine—never inflate hedged inferences into unwarranted absolute claims.
   - Retain appropriate passive voice in Experimental/Computational Methods,
     standard first-person plural (`we` / `本文`), semicolons in moderation, and
     exact formal definitions, equations, and repeated technical terms.
5. Retain limiting conditions only when they materially alter conclusions, scope
   of applicability, or scientific judgment, stating them naturally and compactly.
6. Preserve real secondary effects: when one contribution dominates but another
   also changes, write "mainly due to A, accompanied by a smaller B" rather than
   erasing B.

## Natural scholarly voice, de-exaggeration, and grant proposal mode

1. **Eliminate exaggerated, overly absolute, and grandiose framing (去夸张化与去绝对化表述)**:
   - Never use hyperbolic, absolute, or pompous wording in academic manuscripts or
     Supporting Information:
     - Replace `"从根本上解释了 / 从根本上克服了 / 从根本上消除了"` with `"解释了 / 改善了 / 缓解了"`;
     - Replace grandiose architectural slogans like `"三支柱动力学微观机理 / 三大动力学支柱"`
       and `"第一/第二/第三动力学支柱 (支柱一/二/三)"` with measured phrases such as
       `"动力学微观机理 / 三个方面的因素"` and `"第一个有利因素 / 第二个因素 / 第三个因素"`;
     - Replace absolute verbs/adverbs like `"彻底打通 / 彻底消除 / 彻底截断 / 彻底失活"`,
       `"完全囚禁 / 完全锁定 / 完全恢复 / 完全不同"`, and `"严格处于 / 直接证明 / 本质区别"`
       with evidence-calibrated phrasing (`"改善了连通性 / 缓解了 / 受阻 / 抑制了持续扩展"`,
       `"主要局域于 / 恢复至接近初始水平 / 明显不同"`, `"分布在…区间 / 表明（支持了） / 差异"`);
     - Replace `"100% 暴露 / 100% 开放 / zero steady-state current"` with exact finite-sample statistics
       or rigorous physical scope (e.g., `"所采样的 N 种构象均保持开放（N/N）"`, `"do not contribute to long-range percolating current"`);
     - Replace promotional adjectives like `"全面超越 / 全面降低 / 超长循环 / 极具应用前景"`
       with objective descriptions (`"优于 / 在所测条件下均有所降低 / 长周期稳定 / 具有较好的应用潜力"`).
2. **Eliminate AI clichés, stock openers, participial tails, and fabricated metaphors**:
   - Strip LLM stock vocabulary (`delve`, `underscore`, `intricate`, `tapestry`,
     `testament`, `pivotal`, `seamless`, `paves the way`, `In recent years...`,
     `It is worth noting that`), superficial `-ing` evaluation tails
     (`, highlighting/underscoring...`), cue colons (`The key insight is:`), and
     em-dash punctuation overuse.
   - Never invent flashy metaphors, commercial buzzwords, or undefined coined
     system labels in scientific prose or grant proposals (such as “实时对账”,
     “死弹簧”, “瘦身铠甲”, “防弹衣”, “全链条闭环”, “理论闭环”, “从源头上”, “无缝衔接”,
     “底层逻辑”, “精准赋能”, “深耕”, or repetitive four-part hyphenated slogans).
   - Express mechanisms using concrete, unadorned physical, chemical, or
     algorithmic actions.
3. **Grant proposal mode (`Vision + Feasibility`, first-pages primacy & parallel de-dominoed aims)**:
   - Follow [references/grant-proposals.md](references/grant-proposals.md): unlike
     a finished paper, a proposal sells **vision plus feasibility**. Preserve
     credible long-term vision while enforcing **`claim <-> feasibility`**.
   - Front-load the opening 1–3 pages with the concrete bottleneck and its cost,
     a **falsifiable central hypothesis** (never timid `explore whether possibly`),
     one-sentence core innovation, parallel aims, and concrete payoff.
   - Rewrite `method-as-aim` (`Apply MD/ML to X`) into question- or outcome-framed
     aims, and eliminate **dominoed aims** (where Aim 2/3 collapse if Aim 1 fails)
     by making aims parallel and independently valuable or stating explicit
     fallback routes.
   - Translate engineering background into concrete physical and economic trade-offs,
     explain governing equation terms in 1–2 plain sentences nearby, and explicitly
     articulate methodological/structural homology when prior publications are in
     adjacent systems. Never invent preliminary data, prior funding, or support letters.

Project-specific molecule names, symbols, thresholds, and physical hypotheses
are examples, not global writing rules. Verify scientific claims independently;
good prose does not turn a plausible mechanism into evidence.

## Artifact-First Ground-Truth Provenance & ESI Rigor (rc.7)

1. **Parse Disk Artifacts Before Writing Methods or ESI (`Artifact-First, Never Template-First`)**:
   - When authoring or revising Computational/Experimental Methods, Supplementary Notes, or Supplementary Tables, never write protocols (temperatures, pressures, barostats, thermostats, cutoffs, time steps, trajectory lengths, system sizes, atom counts, or fitting errors) from LLM literature conventions or static high-level READMEs.
   - Always inspect and programmatically parse the actual solver/instrument input and output files on disk first, and verify that every number in prose, tables, and figure panels is 100% traceable to disk artifacts.
   - Never use synthetic/schematic random functions (`rng.normal`, `rng.uniform`, `np.cos`, `np.piecewise`) to fake validation parity plots, scans, or convergence trajectories; plot the exact arrays parsed from disk.
2. **Standalone Unpacked ESI Notes, Split Display Equations & 100% English Tables**:
   - Every Supplementary Note (`Note S#1`, `Note S#2`, ...) must be a standalone section with its own heading, full mathematical equations (strictly ONE equation per centered display line, never merging two equations with `\qquad` or commas), symbol-by-symbol physical definitions immediately following each equation, and its own dedicated 100% English Supplementary Table (`Table S#1`, `Table S#2`, ...) when writing English manuscripts/ESIs.

## Universal Scientific Rigor & Referee Defense Gates (Generalized in rc.10–rc.11)

Whenever authoring, editing, or auditing a scientific manuscript or Electronic Supporting Information (ESI) across any discipline, enforce all 9 domain-agnostic rigor gates before delivery:
1. **Single-Source-of-Truth Metric Concordance**: Every core physical, chemical, or statistical quantity must be 100% identical in value, unit, and definition across the Abstract, Main Text, Figure Panels, Figure Captions, Supplementary Notes, and Supplementary Tables.
2. **Zero Synthetic Validation Data & Complete Model Parameterization Disclosure**: All parity plots, calibration curves, and distributions must plot 100% real data arrays from disk (zero synthetic `np.random.normal` scatter), and any parameterized model or force field must disclose all fitted degrees of freedom, boundary/capping rules, and validation errors.
3. **Formula Plug-In Arithmetic Closure ($\le 0.1$ Unit Tolerance)**: Every formula accompanied by numerical inputs and a stated output must be verified by direct arithmetic plug-in so the formula left-hand side equals the reported right-hand side and figure values within rounding precision.
4. **Multi-Factor Causal Decomposition Synchronization**: When figure panels or analyses decompose a property change into multiple contributing factors, the accompanying prose, numbered equation, and table must present the exact same decomposition dimensions.
5. **Multi-Replica Uncertainty & Statistical Synchronization**: All ensemble means $\pm$ SD, hypothesis-test $p$-values, and effect sizes across main text, figures, Notes, and Tables must be read from a single authoritative statistical summary ledger, never mixing single-configuration extrema with ensemble averages.
6. **Static Reference vs. Dynamic Ensemble Separation**: Strictly distinguish single-structure/0 K static reference geometries from finite-temperature dynamic ensemble distributions. Define specialized structural notation at first mention.
7. **Normalization & Continuum Definition Consistency**: Use standard physical and statistical definitions (avoiding duplicate normalization when probability weights already sum to unity).
8. **Lossless Semantic Compression & Pre-emptive Referee Defense**:
   - **Lossy-Compression 3-Point Audit**: (i) *No Qualifier Stripping*; (ii) *No Sign–Adjective Polarity Inversion*; (iii) *No Single-Panel Causal Contamination*.
   - **Pre-emptive Novelty & Control Defense**: Frame subtle structural/process variations as clean mechanistic probes uncovering counterintuitive structure–property relationships; highlight baseline comparisons from existing data when symmetric negative controls are absent; phrase close simulation–experiment agreement with measured scholarly conventions.
9. **Deterministic Post-Rewrite Invariant Conservation (`scripts/check_revision.py`, New in rc.11)**: Every prose-polishing, de-AI-ifying, or word-count-compression pass on `.tex`, `.md`, `.txt`, or `.docx` files must pass `python scripts/check_revision.py compare ORIGINAL REVISED` with zero unapproved changes to numbers, equations/OMML, citations, cross-references, or formal statements, and zero unresolved `[[EVIDENCE: ...]]` markers.

## Multi-Role Iterative Peer-Review Closed-Loop Protocol (Generalized in rc.10)

When executing an iterative review-and-revision closed loop on a manuscript (`RevRound1` $\to$ `RevRound2` $\to$ `RevRound3`), evaluate and revise sequentially across 4 complementary referee roles until full convergence:
1. **Role 1 (Domain Senior Referee — Big Picture, Novelty & Counterintuitive Framing)**: Audit whether the core hypothesis, mechanistic probe framing (or parallel-aim feasibility in grant proposals), and counterintuitive insights meet top-journal/panel standards; pre-emptively defend against "incremental modification" or "missing control" critiques using existing ground-truth data.
2. **Role 2 (Theoretical & Mechanistic Referee — Physical Rigor & Lossless Compression)**: Audit all equations, thermodynamic signs, descriptor definitions, static-vs-ensemble distinctions, and multi-scale causal chains; eliminate qualifier stripping, sign inversions, and post-hoc fitting phrasing.
3. **Role 3 (Experimental & Cross-Check Auditor — 4-Way Numerical, Visual & Invariant Concordance)**: Verify 100% numerical identity across prose, tables, figure callout labels, and SI, and run `scripts/check_revision.py compare` to guarantee zero unintended number/citation/equation drift across revision rounds.
4. **Role 4 (Associate Editor — Structure, Typography, Word-Count Convergence & Track-Changes Delivery)**: Merge redundant section-closing summary paragraphs, unify template typography, complete front/back-matter items, converge cleanly to the target word-count budget, and deliver both clean versioned `.docx` files and a Word native **Track Changes + Right-Margin Rationale Comments** document.
