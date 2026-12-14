---
name: author-plain-mechanism-brief
description: Author, reorganize, and audit domain-agnostic accessible plain-language scientific mechanism reports and theoretical-to-experimentalist collaborator briefings (实验合作者/外行可读通俗机理报告) under AWF SciWord (scientific-report-authoring@1.0.0-rc.44). Enforces 20 anti-Goodhart cognitive, natural-human-prose, one-argument-one-figure, pre-writing stoichiometric/formula reconciliation & two-round zero-churn convergence gates across 7 layers: (1) Step-0 Pre-Writing Quantitative & Code Reconciliation (`audit_prewriting_reconciliation_ledger`, deterministically verifying gram-scale molecular weight * mmol * yield stoichiometry, dimensional formula conversions like reaction-diffusion thickness & Boltzmann isomer ratios, and master-equation source-code term parity BEFORE drafting v1), (2) Fast Page 1-2 Style Calibration + Four-Zone Low-Cognitive-Load Architecture (`audit_executive_overview_plainness` + `audit_narrative_anti_bloat_and_offloading` + `audit_concrete_action_and_anti_abstract_jargon`), (3) Natural Human Prose & Anti-AI-Tic Gate (`audit_natural_human_prose_and_anti_ai_tics`), (4) Split Single-Argument Figure Placement & Plain Visual-Evidence Grounding (`audit_split_figures_and_standalone_methods`), (5) Pre-Writing Evidence Admissibility & Quarantine + Hierarchical Subgroup Contrast + Scope/Unit/Semantics Ledgers, (6) 4-Auditor Review with Single-Strike External Channel Circuit-Breaker (`audit_external_channel_circuit_breaker`, immediately opening circuit on external 300s precommit abort or outer keyword block instead of multi-round retry loops), and (7) Hard <=2-Round Convergence & Local Bounded Delta-Closeout (`verify_bounded_delta_closeout`, capping full LLM audit rounds at <=2, forbidding post-zero-blocker LLM rounds for hedging wording, and closing out minor gloss/style edits locally in <1s with numeric/heading invariance), governed by skill.anti-goodhart-verification@3.16.0-rc.1 (including Pomodoro progressive-disclosure airlocks `番茄：` / `pomo:`) and delegating DOCX checks, lossless Origin media sync, and Word COM QA to skill.build-scientific-docx@1.0.0-rc.18.
---

# Author Plain-Language Mechanism Briefs (`skill.author-plain-mechanism-brief@1.0.0-rc.29`)

Use this sibling content skill inside **AWF SciWord** (`scientific-report-authoring@1.0.0-rc.44`, locked onto `skill.anti-goodhart-verification@3.16.0-rc.1`, `skill.origin-scientific-plotting@1.0.0-rc.1`, & `skill.build-scientific-docx@1.0.0-rc.18`) whenever delivering theoretical findings to **experimental collaborators, synthetic chemists, process engineers, or cross-disciplinary readers** across any computational chemistry, catalysis, interface, materials, lithography, or molecular physics project.

> **Audience Boundary vs. Computational Reproducibility Guides**:
> - Use `edit-scientific-article` for peer-reviewed journal manuscripts, ESI, rebuttals, and funding proposals.
> - Use `author-plain-mechanism-brief` ONLY for non-computational **experimental collaborators** (where heavy solver protocols and equations are isolated into Section 6 / Appendix).
> - If the report is for **computational researchers / modelers** who need flowcharts, clear step-by-step algorithms, native OMML equations, software parameters, and reproduction instructions, use **`build-scientific-docx`** + **`pomodoro-task-slicer`** instead of `plain_brief_gates.py`.

## Zero-Churn Fast Execution Protocol (`<= 2` Full LLM Rounds Hard Cap)

Never burn 5–7 iterative multi-agent rounds on preventable typos, secondary edit regressions, or LLM hedging nitpicks. Execute strictly in **3 bounded phases**:

1. **Phase 0 — Pre-Writing Code/Manuscript Reconciliation & Inline Local Gate (`< 60s`, `0` Subagents)**:
   - Build `reconciliation_ledger.json` first to deterministically check experimental gram-scale stoichiometry (`MW * mmol * yield_fraction * 1e-3 == reported_mass_g`), analytical unit/dimensional formulas (`reaction_diffusion_mu_um`, `boltzmann_major_pct_298k`, `linear_product`), and simulation source-code equation sink/source terms (`audit_prewriting_reconciliation_ledger`).
   - Calibrate Pages 1–2 tone, generate `v1.docx`, and **inline `audit_docx.py` + local `plain_brief_gates.py` directly at the end of the build script** so `v1.docx` passes 100% of deterministic formatting, acronym-gloss, visual-cue, and math-reconciliation gates before spawning a single subagent.
2. **Phase 1 — Concurrent Audit Round 1 (and Round 2 ONLY if `blocker_count > 0`)**:
   - Triage every auditor comment strictly into **`BLOCKER`** (wrong number, dimensional slip, equation term omission, structure misassignment, single-variable logic flaw, or leaked excluded run) vs. **`STYLE_OR_GLOSS`** (hedging verb preference like `"表明" -> "与……相容"` or minor wording polish).
   - **Single-Strike External Channel Circuit-Breaker (`audit_external_channel_circuit_breaker`)**: If an external web/CLI channel hits `UPSTREAM_PRECOMMIT_300S_ABORT`, `OUTER_SAFETY_REFUSAL`, or `CLI_TIMEOUT`, record `disclosed_to_user: true` and **open the circuit immediately** — never retry a hung/blocked external channel across subsequent rounds.
   - **Hard Cap (`MAX_FULL_AUDIT_ROUNDS = 2`) & Blocker-Zero Stop Rule**: Once `blocker_count == 0`, **STOP spawning full LLM panels immediately**. Never exceed `2` full LLM audit rounds.
3. **Phase 2 — 1-Second Local Bounded Delta-Closeout (`verify_bounded_delta_closeout`, `0` Extra Subagents)**:
   - After applying final `STYLE_OR_GLOSS` wording or acronym-gloss polish (`v_base.docx -> v_final.docx`), **DO NOT re-run any LLM subagents**.
   - Run `plain_brief_gates.py --docx <v_final.docx> --baseline-audited-docx <v_base.docx> --convergence-ledger <convergence.json> ...` to verify heading invariance, bounded edit footprint (`<= 12` blocks, `<= 8%` char delta), strict numeric-token invariance (`0` un-audited new numbers), and `0` local gate regressions in `< 1s`.

### Micro-Step Pomodoro Execution (`番茄：<报告任务>` / `pomo:` via `pomodoro-task-slicer`)

Do **NOT** use `pomodoro_airlock.py` (`readonly_hashes` file-freezing / SMB `rglob` snapshots) or create sibling `_r2/_r3/_final` directories for writing tasks. Use **`skill.pomodoro-task-slicer`** (`scripts/pomo_slicer.py`):
- **`POMO-00` (Pre-Writing Glossary & Two-Type Jargon Prevention)**: Initialize `EXECUTION_LEDGER.json` + `GLOSSARY_AND_JARGON_MAP.json` via `pomo_slicer.py init <dir> --with-glossary`, translating both Type-1 script nicknames (`roof`, `retire`, `polish`, `rcX`, `stage_0`) AND Type-2 invented composite algorithmic acronyms (`AOM-KRR`, `Kabsch 旋转叠合密度`, `屏蔽泊松有效势` in overview boxes) into purpose-first scientific language BEFORE spawning writing subagents. Every flowchart and overview section must pass a 5-second outside-peer comprehensibility check without requiring a lookup table.
- **`POMO-01..N` (Independent Section/Figure Extraction)**: Slice each report stage into a `<= 25`-line prompt injecting the positive glossary/banlist alongside only its `1–5` source files into isolated short-lived subagents (`stages/stage0X.json`), verifying numbers and running `pomo_slicer.py preflight-jargon` before rendering figures or DOCX.
- **Assembly & Diff Review**: Assemble `.docx` once, fix any flagged issue **in place**, cap full-panel review at `<= 2` rounds (Round 2 diff-only; freeze any channel once `blockers == 0`, synonym-equivalent blind-reader paraphrases never trigger re-runs), and stop immediately if a step fails twice.

## Seventeen Core Domain-Agnostic Cognitive, Natural-Prose & Self-Correction Laws (+ 3 Zero-Churn Gates)

0. **Four-Zone Low-Cognitive-Load Architecture (`audit_executive_overview_plainness` + `audit_narrative_anti_bloat_and_offloading` + `audit_split_figures_and_standalone_methods`)**:
   - **Zone 1 (Page-1 `内容提要` Overview, `80..1,200` chars)**: Precedes Section `1.` when `--require-full-self-audit` is active, written in connected natural paragraphs (`0` `[...]` brackets, `0` solver acronyms, `0` `Welch`/`Holm`/`p =`/`±`/`置信区间`) plus an optional compact qualitative summary table written in complete clauses (zero `+` fragments).
   - **Zone 2 (Sections `1..M` Solver-Free Mechanism & Design Storyline, `<= 650` chars/paragraph, `<= 10,500` total storyline chars)**: Put physical entities as the grammatical subject performing concrete actions. Ban meta-computational framing (`主要计算分化`), synthetic meta-proxy labels (`代理指标`, `启发指标`, `损失权重`), compressed abstract compounds (`极化对比度`, `堆积拓扑`, `局部接触耦合`), bare 3-noun stacks (`分化落在 A、B 与 C 上`), and affirmed lookalike misconceptions (`misleading_lookalike_terms`). Keep all solver/functional/basis/sampling machinery out of Zone 2.
   - **Zone 3 (Dedicated Standalone `计算方法` Section)**: Immediately after the mechanism/design storyline, explain *how* the simulations, quantum-chemical calculations, sampling schemes, cutoffs, and estimators were computed.
   - **Zone 4 (Closing Itemized `适用范围与后续验证边界` Section + `附录`)**: Houses multi-test statistical intervals, unsolved kinetic/spin limits, centered OMML display equations, and `未予准入正文的探索性计算与排除原因备案`.

1. **Natural Human Prose & Anti-AI-Tic Gate (`audit_natural_human_prose_and_anti_ai_tics`)**:
   - Ban `一句话结论`, `要同时顾住哪`, `真正的区别出在`, `必须分两层看清`, `不能一刀切`, inline `①...②...` counting lists in narrative prose, translationese (`全部收束`, `展现出`, `固体薄膜系综`, `前置假设`), defensive parenthetical apologies (`（注意是……并非……）`), and `+`-chained Chinese fragments.

2. **Split Single-Argument Figures & Plain Visual-Evidence Grounding (`audit_split_figures_and_standalone_methods`)**:
   - Split evidence into standalone single-argument figures placed right underneath the citing paragraph, explaining both `VISUAL_OBSERVATION_CUES` and `EVIDENCE_REASONING_CUES`.

3. **Pre-Writing Quantitative & Stoichiometric Reconciliation (`audit_prewriting_reconciliation_ledger`)**:
   - Verify `mass_yield_checks`, `formula_evaluation_checks`, and `code_equation_term_checks` against raw scripts and experimental tables before launching any LLM review.

4. **Pre-Writing Evidence Admissibility & Anti-Disclaimer-Laundering Quarantine (`audit_evidence_admissibility_and_quarantine`)**:
   - Strip `EXCLUDED` runs 100% from main body and figures, isolating them into `未予准入正文的探索性计算与排除原因备案` in the Appendix.

5. **Hierarchical Subgroup x Full-Variable Scans (`audit_hierarchical_subgroup_contrasts`)**:
   - Prevent blanket denials when any sub-branch differs (`|delta| >= threshold`).

6. **Positive Scene Grounding, Deferred Boundaries, Acronym Onboarding, Table Units, Semantics & Analogy Ledgers**:
   - Enforce `audit_project_scope_purity`, `audit_scope_boundary_placement_and_itemization`, `audit_first_use_acronym_onboarding`, `audit_table_header_units`, `audit_observable_semantics_ledger`, `audit_analogy_to_observable_alignment`, and `audit_appendix_declutter_contract`.

7. **Bounded `<= 2`-Round 4-Auditor Convergence, Single-Strike Circuit-Breaker & Local Delta-Closeout**:
   - Run Blind Experimentalist Reader + Code-Grounded Physics Red-Team + `node02` Gemini `4 Carbon (high)` + Windows OpenAI Codex CLI under `MAX_FULL_AUDIT_ROUNDS = 2`, `audit_external_channel_circuit_breaker`, and `verify_bounded_delta_closeout`.

8. **Complete 20-Gate Self-Audit & Zero-Re-Run Closeout Command**:
   ```powershell
   python -X utf8 scripts/plain_brief_gates.py --docx <FINAL.docx> --baseline-audited-docx <AUDITED_BASE.docx> --reconciliation-ledger <RECONCILE.json> --convergence-ledger <CONVERGENCE.json> --regime <REGIME> --analogy-ledger <ANALOGY.json> --semantics-ledger <SEMANTICS.json> --blind-receipt <BLIND.json> --author-commitments <COMMITMENTS.json> --admissibility-ledger <ADMISSIBILITY.json> --subgroup-ledger <SUBGROUP.json> --physics-redteam-receipt <REDTEAM.json> --hetero-review-receipt <HETERO.json> --require-full-self-audit
   ```
   Read [references/plain-mechanism-report-blueprint.md](references/plain-mechanism-report-blueprint.md) for cross-domain templates and examples.
