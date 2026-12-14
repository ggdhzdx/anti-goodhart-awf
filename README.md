# AWF Anti-Goodhart Universal Input-Onion-Output Suite (`AWF Guard` + `AWF DesignAG` + `AWF SciWord` + `AWF FigPPT` + `AWF PomoSlicer` + `CiteGuard` + `AWF HTML-PPT` + `AWF Tutor`)

Public, portable multi-workflow distribution of the **Agent Workflow Foundry (AWF)** scientific authoring, figure engineering, and anti-Goodhart verification suite:

> **Module Independence Note**: `AWF HTML-PPT` (`html-ppt@1.0.0-rc.26`) remains pinned to its original immutable dependency closure (`skill.html-ppt@1.0.0-rc.29`, `skill.design-anti-goodhart@1.0.0-rc.27`, `skill.anti-goodhart-verification@3.8.0-rc.1`). All successor releases (`DesignAG@1.0.0-rc.29`, `PomoSlicer@1.0.0-rc.4`, `SciWord@1.0.0-rc.45`, `FigPPT@1.0.0-rc.4`, `tool.citeguard@1.0.0-rc.1`) are published additively alongside preserved historical closures.

## Latest Release Highlights (2026-12-13 Absorption Wave)

1. **`AWF DesignAG` (`design-anti-goodhart@1.0.0-rc.29` / `skill.design-anti-goodhart@1.0.0-rc.29`)**:
   - Adds `scripts/visual_review_guard.py` & hardens `scripts/design_evidence.py`: pre/post TOCTOU `source_sha256` + `rendered_sha256` verification, EN/ZH anti-rubber-stamp `GENERIC_OBSERVATIONS` blacklist + 12-char floor, fail-closed `parse_vlm_review_json` (`status="unreviewed"` on parse/empty error — never bleaches to PASS), Tier-1 (`faithfulness`, `readability`) veto over Tier-2 (`conciseness`, `aesthetics`), random A/B swap pairwise judging, and deterministic zoomed panel cropper (`crop_panel_regions`).
   - Verified with 18/18 new unit/negative/clean-control tests + 61 adversarial evidence negative controls + 18-gate self-test.
2. **`AWF PomoSlicer` (`pomodoro-task-slicer@1.0.0-rc.4` / `skill.pomodoro-task-slicer@1.0.0-rc.4`)**:
   - Micro-step task slicer (`4–9` short-prompt, narrow-input steps, pre-writing jargon/glossary prevention, in-place revision, 0 `_r2/_r3` loop directories).
   - Adds `scripts/context_spine.py` and `pomo_slicer.py context-spine`: SHA-256 cached `<=4,500`-token global manuscript spine (`.md`/`.docx`/`.tex`) separating edit scope from context anchor scope, with **Class B downstream orphan guard** blocking deletion of numbers/figures referenced later in the manuscript.
3. **`AWF SciWord` (`scientific-report-authoring@1.0.0-rc.45`, locked with `AWF Guard 3.16.0-rc.1`)**:
   - **`skill.build-scientific-docx@1.0.0-rc.19`**: Adds `scripts/redlining_and_numbers_guard.py` + `audit_docx.py` hooks: OOXML `RedliningValidator` (reverts only newly added `<w:ins>`/`<w:del>` to catch stealth untracked edits), `Char-Mass Backstop` (`unaccounted_chars == 0`), dual-mode numeric conservation (polarity-verb equivalence `-12.4%` <-> `decreased by 12.4%` + condensed `declared_omitted_to_display` + Class B downstream orphan blocking), and Revision Triad audit (Clean / Tracked-Accepted / Response Letter blocking leftover `"we will..."` promises and `page XX` placeholders).
   - **`skill.edit-scientific-article@1.0.0-rc.17`**: Adds `scripts/prose_and_review_guard.py` + `references/isolated-blind-review-and-rebuttal.md` + `test_clean_control_regression.py` (Test 7 Clean Control + 5 Decoys): 55-paper corpus style metrics & workflow-trace leak detection, `Decimal` precision drift (`0.5` vs `0.50`) & case-sensitive unit drift (`5 mM` vs `5 mm`), SHA-256 blinded deterministic reviewer fact-checker, and OpenReview empirical rebuttal tactics.
   - Locks `skill.author-plain-mechanism-brief@1.0.0-rc.29`, `skill.origin-scientific-plotting@1.0.0-rc.1`, `skill.pomodoro-task-slicer@1.0.0-rc.4`, and `tool.citeguard@1.0.0-rc.1`.
4. **`AWF FigPPT` (`editable-figure-pptx@1.0.0-rc.4` / `skill.build-editable-figure-pptx@1.0.0-rc.4`)**:
   - Adds `scripts/vector_and_background_kit.py`: 3-mode adaptive background text erasure (solid mean / 2D least-squares gradient plane `np.linalg.lstsq` / Telea inpaint + `skip_boxes`, ~848x lower RMSE on gradients), Inkscape 600 DPI SVG→`.emf` native PowerPoint ungroup bridge, visual CJK/ASCII `em` union-find font unification, pure-stdlib 2D affine PPTX canvas-overflow auditor (grouped/rotated/flipped shapes), and zero-Matplotlib WCAG 2.2 + CIE-$L^*$ grayscale palette auditor.
5. **`tool.citeguard@1.0.0-rc.1`** (zero-bloat standalone CLI under `awf/components/tools/citeguard/releases/1.0.0-rc.1/source/`):
   - **`citeguard.py`**: 7-pass exclusive-span citation parser, NFKC + cross-line hyphenation repair + Hough word-offset voting PDF quote verifier (`fitz`/PyMuPDF), secondary-citation stripper ("Telephone Game" defense) + `pqac-<8hex>` opaque keys, evidence-table honesty linter + Excel CSV formula-injection guard, brace-depth BibTeX / DOI / PMID / ISBN-10/13 validator & tortured-phrase scanner.
   - **`physics_units_guard.py`**: CODATA-anchored (`scipy.constants`) physical plausibility bands + dimensionless regimes (`Re`, `Pe`, `Kn`), plus dual-track JCGM 100 GUM vs JCGM 101 correlated Cholesky Monte Carlo nonlinearity detector.
6. **`AWF Guard` (`anti-goodhart-verification@3.16.0-rc.1`)**, **`AWF HTML-PPT V3` (`html-ppt@1.0.0-rc.26` / `skill@1.0.0-rc.29`)**, & **`AWF Tutor V16` (`adaptive-interactive-tutor@1.0.0-rc.41`)**:
   - All preserved intact with full 14-Slot $	imes$ 105-Subcheck pre-code physics anchor / dumb-surrogate meta-kill / `<0.2s` 2-strike operator verifier (`G1h`, `G6x`, `ag_phys_fast.py`) and complete historical releases.

## Quick Verification

```bash
# 1. Verify full repository manifest, SHA256 hashes, locks, AST syntax, zero-secret scan, and run all self-tests
python -B verify.py

# 2. Run new 2026-12-13 absorption-wave suites directly
python -B awf/components/skills/design-anti-goodhart/releases/1.0.0-rc.29/source/design_tests/test_visual_review_guard.py
python -B awf/components/skills/pomodoro-task-slicer/releases/1.0.0-rc.4/source/tests/test_pomo_slicer.py -v
python -B awf/components/skills/build-scientific-docx/releases/1.0.0-rc.19/source/scripts/test_redlining_and_numbers_guard.py
python -B awf/components/skills/edit-scientific-article/releases/1.0.0-rc.17/source/scripts/test_clean_control_regression.py
python -B awf/components/skills/build-editable-figure-pptx/releases/1.0.0-rc.4/source/tests/test_figppt_rc4.py -v
python -B awf/components/tools/citeguard/releases/1.0.0-rc.1/source/test_citeguard.py
python -B awf/components/tools/citeguard/releases/1.0.0-rc.1/source/test_physics_units_guard.py

# 3. Run AWF Guard 3.16.0-rc.1 CLI & full self-audit
python -B awf/components/skills/anti-goodhart-verification/releases/3.16.0-rc.1/source/scripts/ag_phys_fast.py --help
python -B awf/components/skills/anti-goodhart-verification/releases/3.16.0-rc.1/source/scripts/awf_universal_anti_goodhart_gates.py --audit-self
```
