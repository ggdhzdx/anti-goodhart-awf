---
name: design-anti-goodhart
description: Visual, pedagogical, and slide-deck anti-Goodhart verification and dual-rubric scoring engine (AWF DesignAG / DesignGuard / 设计门禁 / PPT防偷懒) with 18 gates (D1-D18) and TOCTOU visual-review guard. Use when auditing or scoring HTML-PPT, editable PPTX, or visual decks.
---

# AWF DesignAG: Visual, Pedagogical & Presentation Anti-Goodhart Engine (`skill.design-anti-goodhart@1.0.0-rc.29`)

## 1. Canonical Locations & Co-Located Rubric Authorities

- **AWF Authoritative Source (`1.0.0-rc.29`)**:
  - Skill Spec: `Z:\agent_workflows\components\skills\design-anti-goodhart\releases\1.0.0-rc.29\source\SKILL.md`
  - **Visual Review Guard (`rc.29`, `scripts/visual_review_guard.py`)**:
    1. `validate_visual_review_evidence`: verifies pre/post TOCTOU `source_sha256` & `rendered_sha256`, enforces `GENERIC_OBSERVATIONS` blacklist + `MIN_OBS_CHARS=12`, and requires element-driven dimensions.
    2. `parse_vlm_review_json`: fail-closed JSON parser returning `status="unreviewed", reviewed=False, score=None` on empty, malformed, or non-finite output (never bleaches failures to PASS).
    3. `tier_veto_aggregate` + `pairwise_swap_order`: Tier-1 (`faithfulness`, `readability`) hard veto over Tier-2 (`conciseness`, `aesthetics`) with deterministic A/B swap de-biasing.
    4. `crop_panel_regions` & `design_evidence.py` hardening: deterministic padded PNG sub-panel cropping with SHA-256 digests, plus rubber-stamp observation rejection inside signed `verify_review`.
  - Speaker-First Choreography, Content-Driven DOM Spatial Topology Diversity, Simultaneous Interactive Visibility, Zero Decorative Motion & Inherited-`<g>` Intra-SVG Containment Engine: `Z:\agent_workflows\components\skills\design-anti-goodhart\releases\1.0.0-rc.28\source\scripts\design_speaker_choreography_and_layout.py`
  - Dual-Pole Natural Academic Copywriting Guard (`D3` anti-coined-ism & anti-sloganese): `Z:\agent_workflows\components\skills\design-anti-goodhart\releases\1.0.0-rc.28\source\scripts\design_academic_copywriting_guard.py`
  - Automated 18-Gate & Dual-Rubric Engine: `Z:\agent_workflows\components\skills\design-anti-goodhart\releases\1.0.0-rc.28\source\scripts\awf_design_anti_goodhart_gates.py`
  - Tutor Wittgenstein 3-Step De-Shelling, 7-Element Anatomy & Teach-on-Miss Anti-Goodhart Guard: `Z:\agent_workflows\components\skills\design-anti-goodhart\releases\1.0.0-rc.28\source\scripts\design_tutor_pedagogy_guard.py`
  - Universal 5-Scale Physical-Entity Visual Fidelity (recognizing 2.5D shaded radial-gradient atomic vectors), 4-Axis Orthogonal Image Exploration + Gen-1+ Evolution & Two-Stage Text-Masked Blind Object-Recognition Engine: `Z:\agent_workflows\components\skills\design-anti-goodhart\releases\1.0.0-rc.28\source\scripts\design_physical_entity_and_evolution.py`
  - Lossless Clickable Detail Popovers (requiring structured HTML tables/headings/lists inside long modals, banning raw plain-text walls), Multi-Paragraph Dump Prevention & Topological Split Ledger Engine: `Z:\agent_workflows\components\skills\design-anti-goodhart\releases\1.0.0-rc.28\source\scripts\design_lossless_popover_and_split.py`
  - Intra-Slide Semantic Coherence, Bottom-Ballast De-Incentivization, Bare-Noun Card Header Rejection, Outsider Macro-Onboarding & Anti-Collusion Blind Reader Engine: `Z:\agent_workflows\components\skills\design-anti-goodhart\releases\1.0.0-rc.28\source\scripts\design_semantic_coherence.py`
  - Beyond-PDF 4-Rung Background Bridge, Pre-Background Paper-Recipe Leak Guard, Opening Rung-1 Macro-Stakes HTML Grounding, AI Value-vs-Routine Triage & Zero Slide-Count MCQ Validator: `Z:\agent_workflows\components\skills\design-anti-goodhart\releases\1.0.0-rc.28\source\scripts\design_background_bridge.py`
  - Calibrated Low-Density `<=520`-Char Budget, Legible Typography Floors (`>=18px` non-chemical SVG/HTML, `>=22px` HD Card Body, `>=44px` HD Title, RDKit `.mol-svg` exemption, overlay modal/drawer chrome exemption), Per-Slide SVG Echo, `>=80%` Visual Carrier Presence Floor, Hollow Card Underfill & Viewport Auto-Fit Guards: `Z:\agent_workflows\components\skills\design-anti-goodhart\releases\1.0.0-rc.28\source\scripts\design_viewport_and_redundancy.py`
  - 18-Gate Positive/Negative Self-Test Suite: `Z:\agent_workflows\components\skills\design-anti-goodhart\releases\1.0.0-rc.28\source\scripts\awf_design_ag_selftest_suite.py`
- **Co-Located Authoritative Rubric References**:
  1. **Rubric Mode 1 — Deep Scientific Literature / Optoelectronic HTML-PPT Rubric v3 (`100 pts + R1..R7 up to -15 pts`)**:
     [`references/01_optoelectronic_scoring_criteria_v3.md`](references/01_optoelectronic_scoring_criteria_v3.md) (5 Categories `A–E`, 17 Scoring Items, 15 Domain Knowledge Anchors with $A_i = \text{Weight}_i \times \text{Clarity} \times \text{VisualCoeff}$, derived from 39 real user feedback items across 13 models).
  2. **Rubric Mode 2 — Pedagogical / Popular-Science / Supramolecular 5-Dimension Rubric (`100 pts`)**:
     [`references/02_supermolecule_SCORING_CRITERIA_5dim.md`](references/02_supermolecule_SCORING_CRITERIA_5dim.md) (5 Core Dimensions: Readability & Layout `25`, Narrative Logic & Foreshadowing `20`, Content Richness & Scientific Accuracy `20`, Visual Structure & Diagram Fidelity `20`, Interactive & Dynamic Physics Design `15`).
- **Two-Layer Collaboration with `AWF Guard` (`skill.anti-goodhart-verification@3.8.0-rc.1`)**:
  - **Layer 1 (Shared Core Foundation)**: Reuses `AWF Guard` for general AST anti-shortcut checks, cryptographic SHA256 harness locks (`G6e`), command-receipt freshness (`G6c`), micro-step topological locking (`G6o`), and Red-Blue adversarial payoff decoupling (`G7h`).
  - **Layer 2 (`DesignAG` Domain Capsule)**: Enforces the **18 Presentation, Visual, Geometric, Optical & Pedagogical Anti-Goodhart Gates (`D1`–`D18`)** and **7 Redlines (`R1`–`R7`)** specific to HTML-PPT, PowerPoint (`.pptx`), and scientific visual communication.

---

## 2. Why Presentation & Design Tasks Suffer from Severe Goodhart Collapse

When an LLM is given a textual "PPT / Design Standard", it naturally exploits six low-effort shortcuts (optimizing the surface proxy while destroying visual and cognitive quality):
1. **Pure-Text Card / Arrow-Box Substitution ($V_0$ Shortcut)**: Explaining physical or chemical mechanisms (e.g., TPA/TTA, PEP anticrossing, 18-crown-6 coordination) using only text boxes or `Step 1 -> Step 2` text arrows instead of cropped original paper figures or accurate structural diagrams.
2. **Unrendered LaTeX Source Leakage & Broken DOM Nesting (`R1` / `R2`)**: Writing raw `$S_0$`, `\frac{k_r}{k_{r,0}}`, `$\text{Ba}^{2+}$` in HTML without loading KaTeX/MathJax, or closing a `<div>` with `</p></div>` so a 3-column grid collapses into nested Russian-doll cards.
3. **AI Marketing Clichés, Corner-Quote Abuse & Preachy Meta-Instructional Tone (`C1` / `R5`)**: Using self-media titles (*“五个问题，看懂这篇工作”*), overusing `「抽走」「烧坏」「焊在一起」`, or printing prompt instructions/disclaimers directly on slides (*“先说比较对象，再说提升倍数”*, *“本汇报复述原论文结果…”*, *“13页实验原理”*).
4. **Composite Multi-Panel Figure Dumping vs. Blind PDF Slicing (`B2` / `D1`)**: Either dumping an unsplit 12-panel *Nature* figure onto a half-slide where labels are microscopic (`hy-4`), or blindly slicing PDF rectangles that chop axis titles in half, leave 20%–40% blank margins, or bleed neighboring figure text into the corner (`qwen-3.8`), or stuffing a `2.5:1` wide banner figure into a narrow vertical column.
5. **Hidden Definitions in Speaker Notes & Standalone Glossary Walls (`C2` / `R6`)**: Hiding definitions of `TPA`, `TTA`, `LT90`, `SPP`, `PF` inside hidden `<aside class="notes">` and dropping the raw acronym onto visible slides later; or inserting a jarring 12-grid glossary wall slide mid-deck instead of inline click/hover popovers; or leaving `#teleprompter-panel` permanently expanded on screen (`R6`).
6. **Hollow Animations, Fake Progress Bars & Cartoon Emoji Pollution (`B4` / `D2` / `E1`)**: Defining `@keyframes` in `<style>` without attaching them to elements (`gemini-3.8flash`), drawing fabricated `100% / 78% / 56%` progress bars instead of real experimental dispersion/lifetime curves (`deepseek`), drawing 1D lines without Y-axes (`R3`), or placing cartoon Emojis (`🐢, 🪞, 🗂️, 🧱, 🌀`) on academic slides (`doubao`).

---

## 3. The 18 Automated DesignAG Gates (`D1`–`D18`) Across 4 Pillars

### Pillar I: Static HTML/DOM/CSS, Copywriting & Acronym $-\infty$ Circuit-Breakers (`D1`–`D6`)

| Gate ID | Gate Name | Target Defect & Rubric Mapping | Enforcement Mechanism |
| :--- | :--- | :--- | :--- |
| **`D1`** | `D1_Zero_Unrendered_LaTeX_Source_Leak` | **Redline `R1`** ($-5$ pts / hard fail): Raw `$...$`, `\frac`, `\tau`, `\text{`, `\propto`, `\Omega` visible on screen | Scans visible DOM text for LaTeX tokens (`\frac`, `\text{`, `\mu`, `\tau`, `\propto`, unescaped `$...$`) and verifies that MathJax/KaTeX scripts + auto-render hooks are present if LaTeX syntax is used; prefers native `<sub>`/`<sup>` + Unicode math symbols. |
| **`D2`** | `D2_HTML_Tag_Balance_And_Grid_Orphan_Guard` | **Redline `R2`** ($-2$/slide) & Supermolecule `1️⃣`: Mismatched `<div>...</p></div>` card collapse & `3+1` grid orphan rows | Parses slide HTML with a strict stack-based tag balancer to catch cross-tag closing errors and audits CSS Grid/Flex card counts against column templates (blocking 4 cards in a 3-column grid producing a `3+1` orphan row). |
| **`D3`** | `D3_Natural_Academic_Copywriting_No_AI_MetaTone` | **`C1` (6 pts) & Redline `R5` ($-2$/hit)**: Marketing clichés, `「...」` abuse, meta-preachy tone, prompt leakage, **AI self-scaffolding labels, bare verbless noun-label card strips (`电子密度 Q 峰` / `热振动椭球 ADP` / `精修残差因子 R1`), or reviewer-bribery tokens** | Scans both slide specs and visible DOM HTML for: (1) corner-quote metaphor abuse ($\ge 4$), (2) WeChat cliché patterns, (3) AI meta-instructional/disclaimer tone, (4) subjectless number titles, (5) raw prompt residue, (6) **AI self-scaffolding / rubric labels**, (7) **bare verbless noun-label multi-card strips (`audit_html_orphan_bottom_strip_and_noun_cards`: requiring step-callout or causal/action predicates on card headers)**, (8) **canvas reviewer-bribery / prompt-injection strings (`审稿提示`, `盲测说明`)**, and (9) **Dual-Pole AI Copywriting Pathologies (`design_academic_copywriting_guard.py`: blocking both Pole A coined `-ism` strawmen `证伪唯……论` / predatory `借……收割整笼` metaphors AND Pole B pop-science contrast slogans `不靠X也能Y` / `不必靠X：` / clickbait `+ 为什么...` `.detail-trigger` buttons / colloquial SVG `<text>` role-play `当捕能天线`)**. |
| **`D4`** | `D4_Acronym_FirstUse_Visible_Definition_And_Popover_Guard` | **`C2` (5 pts)**: Acronyms hidden in `<aside class="notes">`, undefined symbols (`m > 1`), standalone glossary walls, **or fragmented bottom mini-glossary strips** | Tracks first slide index where each domain acronym/symbol appears in **visible** text vs. first visible definition, penalizes definitions hidden only in `.notes`, **blocks both standalone glossary-wall slides AND fragmented bottom 3-card mini-dictionary strips (`mini_glossary_strips`: requiring in-place contextual definitions inside the active mechanism step or sentence)**, and rewards inline click/hover popovers. |
| **`D5`** | `D5_Anti_Emoji_FakeProgressBar_And_AIWatermark_Guard` | **`D2` (3 pts), `B4` (4 pts) & Redline `R4`**: Cartoon Emojis (`🐢🪞🗂️🧱`), fake subjective progress bars, AI sci-fi wallpaper, **unlabelled decorative SVG pulsing rings or bobbing badges lacking physical encoding**, **crude `<circle>`+`<line>` stick figures depicting 5-scale physical entities (`ATOM_ORBITAL` / `MOLECULE_SUPRAMOLECULE` / `NANO_PHASE_MORPHOLOGY` / `DEVICE_EXPERIMENT` / `BIO_MACRO_SYSTEM`), and homogeneous single-gen image-generator clones** | Scans for blacklisted cartoon Emojis and subjective progress bars; **rejects unlabelled decorative SVG rings (`fill="none"`/`stroke-dasharray`) or horizontally bobbing `<g>` badges lacking JS threshold/parameter coupling (`audit_interactive_simultaneous_visibility_and_zero_deco_motion`)**; distinguishes banned unlabeled/neon AI wallpapers (`R4`) from sanctioned **Evolutionary Text-Free Illustration + Crisp Vector Callout Overlays (`>=32px`)**; enforces `audit_physical_entity_visual_fidelity` and `verify_evolutionary_image_tournament_ledger` (requiring `N>=4` orthogonal Gen-0 candidates across `>=3` camera topologies & `>=3` media with prompt Jaccard `<=0.55`, Pillow/NumPy 16x16 RGB diversity, AND `>=1` critique-guided `Gen-1+` evolved candidate with monotonic score ratchet). |
| **`D6`** | `D6_Teleprompter_Hidden_And_Slide_Density_Cadence_Guard` | **Redline `R6` ($-2$) & `C3` (5 pts)**: Always-on teleprompter, `.slide { overflow-y: auto }` text walls, **$<18\text{px}$ visible HTML/CSS or non-chemical inline `<svg>` font**, **$<22\text{px}$ card/body `<p>`/`<li>` font or $<44\text{px}$ slide title on `1920×1080` slides**, **$>520$ visible chars/slide**, **$>18$ substantive non-chemical SVG labels/slide**, **$<80\%$ visual-carrier slide coverage on multi-slide decks**, **intra-`<svg viewBox>` `<text>` clipping**, **mechanical `① ② ③ 全展` step toolbars & uniform 3-beat straitjackets** (while sanctioning sleek named domain `.step-choreo > .step-pill` controls), **dangling `.detail-trigger`/`.modal-btn` buttons or raw unformatted `>=60`-char plain-text modal walls**, hollow `space-between` text boxes, or unfitted fixed-pixel viewport overflow | Verifies `#teleprompter-panel` / `.notes` are hidden by default (`R6`), **visible slide HTML `<style>` & inline `font-size` $\ge 18\text{px}$** (exempting overlay modal/drawer chrome), **body/card `<p>` & `<li>` font-size $\ge 22\text{px}$ and `.slide-title` $\ge 44\text{px}$ on `1920×1080` canvases**, **non-chemical inline `<svg>` effective font size $\ge 18\text{px}$ (exempting RDKit/ACS `.mol-svg` / `xmlns:rdkit`) and `<g>`-inherited intra-`viewBox` `<text>` containment (`audit_svg_internal_text_containment`)**, **single-slide visible character count $\le 520$**, **per-slide SVG-to-card echo auditing**, **`>=80%` visual carrier floor (`<img>`/`<canvas>`/rich `<svg>`) across multi-slide decks (`audit_slide_visual_carrier_presence`)**, **speaker-first adaptive beat counts (`data-max-beat` 1/2/3 with named domain `.step-choreo > .step-pill` sanctioned and `① ② ③ 全展` banned)**, **verifies every `.detail-trigger`/`.modal-btn` resolves to a substantive ($\ge 20$ char) and HTML-structured (for $\ge 60$ chars) backing popover payload (`design_lossless_popover_and_split.py`)**, and enforces `50%/50%` centered dual-axis viewport auto-fit. |

---

### Pillar II: Geometric, Optical, Aspect-Ratio & Sub-Panel Cropping Invariant Probes (`D7`–`D12`)

| Gate ID | Gate Name | Target Defect & Rubric Mapping | Enforcement Mechanism |
| :--- | :--- | :--- | :--- |
| **`D7`** | `D7_BoundingBox_ZeroOverlap_And_ZeroClipping_Probe` | **Redline `R2` ($-2$/slide)** & Supermolecule `1️⃣`: Sibling card/text overlap & bottom/axis-title clipping (`kimi-k3` slide 13) | Given rendered element bounding boxes `(x, y, w, h)` on the `1920×1080` slide canvas, asserts pairwise sibling intersection-over-union $\text{IoU}(B_i, B_j) = 0$ and strict canvas containment ($x \ge 0, y \ge 0, x+w \le 1920, y+h \le 1080$) with zero clipped child text. |
| **`D8`** | `D8_Canvas_Whitespace_And_Vertical_CenterOfMass_Balance` | **Supermolecule `1️⃣` (25 pts)**: Top-heavy layout with huge empty lower canvas (`grok-4.7`), overcrowded slides, **or unanchored bottom 3-card ballast strips bolted underneath a top visual solely to game coverage/CoM** | Computes total active bounding-box coverage ratio $\rho_{\text{area}} \in [0.35, 0.80]$ and area-weighted vertical center of mass $Y_{\text{cm}} \in [0.35, 0.65]$, **prefers single-tier full-height visuals (`740–820px`), and rejects unanchored lower-canvas 3+ short-card ballast rows (`audit_boxes_for_bottom_ballast_strip`) as well as $>30\%$ deck-wide `top-visual + bottom-grid` cloning (`D6`/`D8`)**. |
| **`D9`** | `D9_Image_AspectRatio_Layout_Compatibility_Guard` | **`D1` (5 pts)**: Wide banner figure (`AR > 2.0`) stuffed into narrow side-by-side split column (`qwen-3.8` slides 8, 11) | Compares natural image aspect ratio $\text{AR}_{\text{img}} = W_{\text{img}}/H_{\text{img}}$ against container aspect ratio $\text{AR}_{\text{box}}$: requires full-width top/bottom layout for wide figures ($\text{AR}_{\text{img}} \ge 1.85$) and enforces effective image area utilization $\ge 55\%$ of its layout slot (with minimum rendered height $\ge 480\text{px}$ for multi-row figures). |
| **`D10`** | `D10_Subpanel_Crop_Purity_No_Margin_Or_SlicedText_Probe` | **`B2` (5 pts)**: Unsplit 12-panel composite figure (`hy-4`) OR blind PDF crop with $>20\%$ white margin, black border lines, sliced axis labels, or neighbor-figure bleed (`qwen-3.8`) | Audits cropped figure images/specs: (1) limits sub-panel count per slide to $\le 2$ coupled panels (`One Sub-Panel Per Slide` rule), (2) scans outer strips for $>15\%$ blank PDF margin whitespace or stray black margin rules, and (3) checks the `2px` perimeter border for non-background ink density $>2\%$ (catching sliced-in-half titles/axis labels or neighbor figure text remnants). |
| **`D11`** | `D11_Figure_Text_Explicit_Referencing_Coupling_Guard` | **`B1` (4 pts) & `B3` (7 pts)**: Zero paper figures (`grok-4.7`) OR text-figure disconnect / missing sub-panel crop (`hy-4`, `qwen-3.8`) | Verifies that original paper figures (`Fig. 1–5`, `ED Fig.`) are present (`B1`), that the cropped sub-panel ID matches the sub-panel discussed in text (`B3`), and that the slide text contains explicit directional reading anchors (*“左图/右图/上排/下排/第一列/第三列/横轴/纵轴/实线/虚线/星形/读图顺序”*). |
| **`D12`** | `D12_WCAG_Contrast_And_Visual_Restraint_Probe` | **`D2` (3 pts)**: Illegible low-contrast text, garish cyberpunk neon glow (`deepseek`), or font fallback | Computes WCAG 2.1 relative luminance contrast ratio $(L_{\max}+0.05)/(L_{\min}+0.05) \ge 4.5$ for body text ($\ge 3.0$ for large titles) and flags excessive neon text-shadow/box-shadow glow in academic presentations. |

---

### Pillar III: Pedagogical Causal Chain, Interactive Physics Fidelity & Micro-Step Storyboard Anchor (`D13`–`D16`)

| Gate ID | Gate Name | Target Defect & Rubric Mapping | Enforcement Mechanism |
| :--- | :--- | :--- | :--- |
| **`D13`** | `D13_Narrative_Arc_Background_PriorArt_And_Foreshadowing_Guard` | **`A1` (8 pts), `A2` (4 pts) & Supermolecule `2️⃣` (20 pts)**: Missing macro background (`opus-5.5` skipping what PHOLED is), PDF-tunnel-vision skipping foundational context omitted by raw papers, 1-slide compressed background, premature paper-recipe leak (`3-PMPCl` on Slide 01), opening Rung-1 band-formalism jump (`间接带隙 / S–Q` before real-world stakes), missing Prior Art, or clue-free blind guessing (`kimi-k3.1`) | Verifies the mandatory 4-stage pedagogical arc AND **HTML-Level Beyond-PDF 4-Rung Onboarding Fidelity (`verify_domain_background_bridge_capsule` + `audit_slide_html_background_onboarding_fidelity`)**: (1) diagnoses foundational gaps omitted by the raw PDF (`pdf_omitted_background_gaps`), (2) delivers a plain-language bird's-eye primer free of internal AWF codewords (`outside_pdf_onboarding_primer`), (3) synthesizes all 4 rungs (`rung1_macro_industry_stakes` $\to$ `rung2_canonical_working_principle` + custom SVG/interactive schematic plan $\to$ `rung3_core_jargon_translations` $\to$ `rung4_prior_art_deadlock`), (4) enforces $\ge 3$ dedicated `V2/V3` background slides on full-paper decks, (5) **scans pre-background cover slides (`pos < min(bg_indices)`) and Rung 1–2 slides against `extract_paper_specific_recipe_tokens` (`3-PMPCl`, `4-PMPCl`, `PDISNN`) and premature substituent ring anatomy (`3-N吡啶`, `哌嗪环`, `ΔG = ΔH`)**, and (6) **verifies the opening `background_rung == 1` slide grounds `rung1_macro_industry_stakes` in visible HTML without jumping prematurely into $\ge 2$ narrow sub-domain band/quantum formalism terms (`间接带隙`, `直接带隙`, `S–Q 极限`)**. |
| **`D14`** | `D14_Causal_Why_Chain_And_Control_Pair_Tradeoff_Guard` | **`A3` (14 pts), `A4` (7 pts), `A5` (8 pts), `A6` (5 pts) & Redline `R7`**: Bare arrow conclusions without explaining *Why*, missing molecular structures, or conflated baselines | Audits whether mechanism slides explicitly answer the underlying physical/mathematical **Why** questions (e.g., why ETL & SPP resonate, why anticrossing $\sqrt{(\Delta E/2)^2+g^2}>0$ instead of crossing, why flattened dispersion $\text{ODoS} \propto |dE/dk_x|^{-1}$ accelerates EML decay, why low-$Q$ cavity prevents viewing-angle color shift), verifies presence of molecular structures (`A4`), and checks controlled-variable pairing (`2.5x / 4.4x / 2.2x` vs `5.3x` vs `10-14x` normalized) + `Lifetime-Color-Efficiency` trade-off analysis (`A6`). |
| **`D15`** | `D15_Interactive_Widget_Physics_Linkage_And_Anti_Hollow_Animation_Guard` | **`E1` (7 pts), `E2` (3 pts) & Supermolecule `5️⃣` (15 pts)**: Defined-but-unused `@keyframes` (`gemini-3.8flash`), static fake sliders, **splitting coupled interactive readouts across sequential beats**, **decorative unsemantic pulsing/bobbing animations**, reversed physics (`kimiK3` SHG), or missing Quiz | Cross-checks all `@keyframes <name>` declarations in `<style>` against `animation` bindings, **enforces Simultaneous Interactive Visibility (`audit_interactive_simultaneous_visibility_and_zero_deco_motion`: interactive slider/parameter slides must display 100% of coupled output meters simultaneously at Beat 1, `data-max-beat == 1`) & Zero Decorative Motion (banning unanchored SVG pulsing rings or bobbing badges lacking physical process/state coupling)**, verifies interactive sliders compute coupled physical updates, checks propagation direction, and checks for interactive Quiz (`E2`). |
| **`D16`** | `D16_Slide_Storyboard_MicroStep_And_Layout_Diversity_Anchor` | **Design-Layer `G6o` + Tri-Mode Execution Anchor + Real DOM Spatial Topology Diversity + Speaker-Adaptive Pacing + Tutor 3-Step Wittgenstein & 7-Element Anti-Goodhart Guard**: One-shot or multi-slide batch generation decay, **2-column split-card monocultures (`>50%` or `>=3` consecutive slides) or fake `layout_archetype` string spoofing**, **Beat-3 `#0f172a` dark-navy card cloning**, **uniform 3-beat straitjackets (`[3,3,3,3]`)**, rubber-stamp re-grilling (`"听懂了吗"`), hollow 1-sentence analogy strings, skipping `Teach-on-Miss` closure in `TDD` mode, forcing unread-PDF users to blindly guess unfamiliar module names, or asking slide-count MCQs | Requires a pre-generation `SlideStoryboardManifest` AND **audits real per-slide DOM structural topology (`audit_dom_layout_topology_diversity`: blocking `>50%` / `>=3` consecutive `RIGID_TWO_COLUMN_SPLIT_CARD` slides, `layout_archetype` spoofing, and Beat-3 `#0f172a` dark-card cloning) + speaker-adaptive beat pacing (`audit_speaker_adaptive_pacing_and_chrome`)**; strictly enforces **1-Slide-Per-Step (`max_slides_generated_per_step == 1`)**, **1-Hop Slide Topological Lock**, **Tutor Wittgenstein 3-Step De-Shelling + 7-Element Anatomy & `Teach-on-Miss + Isomorphic Re-Grill`**, **Zero Slide-Count MCQ Law**, **Unread-PDF AI Value-vs-Routine Triage**, **Context-Ready Onion Trunk Peeling**, and **Tri-Mode verification**. |

---

### Pillar IV: Dual-Rubric Quantitative Scoring & Red-Blue Visual Adversarial Audit (`D17`–`D18`)

1. **`D17_DualRubric_Quantitative_Scorer`**:
   - **Mode 1 (`optoelectronic_v3`)**:
     - Computes **Category A (`46 pts` across 15 knowledge anchors)** using the exact multiplicative anti-Goodhart law from [`01_optoelectronic_scoring_criteria_v3.md`](references/01_optoelectronic_scoring_criteria_v3.md):
       $$\text{Score}(A) = \sum_{k=1}^{15} w_k \times C_{\text{clarity}}(k) \times \min\left(1.0,\ \frac{V_{\text{observed}}(k)}{V_{\text{required}}(k)}\right)$$
       where $C_{\text{clarity}} \in \{S:1.0,\ A:0.75,\ B:0.5,\ C:0.25,\ D:0.0\}$ and $V_{\text{visual}} \in \{V_0\text{ pure text / AI deco}:0.3,\ V_1\text{ crude CSS/Emoji/fake bar}:0.5,\ V_2\text{ clean cropped paper fig / accurate diagram}:0.8,\ V_3\text{ figure + interactive/stepwise physics animation}:1.0\}$.
       - **Note**: Under this multiplicative law, a slide that explains a $V_3$-required concept using only pure text ($V_0 = 0.3$) is mathematically capped at **$30\%$ of the points**, making pure-text laziness unprofitable!
     - Computes **Category B (`20 pts`: `B1=4, B2=5, B3=7, B4=4`)**, **Category C (`16 pts`: `C1=6, C2=5, C3=5`)**, **Category D (`8 pts`: `D1=5, D2=3`)**, **Category E (`10 pts`: `E1=7, E2=3`)**, and deducts **Redlines `R1`–`R7` (capped at `-15 pts`)** with strict de-duplication (each defect penalized once according to Section IV of `01_optoelectronic_scoring_criteria_v3.md`).
   - **Mode 2 (`supermolecule_5dim`)**:
     - Computes the 5-Dimension score (`100 pts` total) from [`02_supermolecule_SCORING_CRITERIA_5dim.md`](references/02_supermolecule_SCORING_CRITERIA_5dim.md):
       1. `dim1_readability_layout` (`25 pts`)
       2. `dim2_narrative_logic` (`20 pts`)
       3. `dim3_richness_accuracy` (`20 pts`)
       4. `dim4_visual_structure_fidelity` (`20 pts`)
       5. `dim5_interactive_dynamic_design` (`15 pts`)
2. **`D18_RedBlue_Visual_Adversarial_Critic_Protocol` (with Anti-Collusion Zero-Context Blind Reader Reconstruction, Outsider Macro-Onboarding & Two-Stage Text-Masked Blind Object Recognition)**:
   - Enforces decoupled Red-Blue multimodal verification, **Anti-Collusion Blind Reader Topological & Outsider Onboarding Verification (`verify_anti_collusion_blind_reader_audit`)**, AND **Two-Stage Text-Masked Blind Object Recognition (`verify_two_stage_blind_object_recognition`)**: in Stage A, all visible text/labels on rendered PNGs are hidden via CSS (`text_masked_png_sha256 != full_slide_png_sha256`) so the isolated `READONLY_PNG_BLIND_SUBAGENT` cannot guess crude doodles by reading labels ("看字猜图") and must independently identify every physical entity at `craft_tier in {T2_SCIENTIFIC_STRUCTURAL_VECTOR, T3_EDITORIAL_OR_3D_RENDER}` with zero `LOW_AMBIGUOUS_GEOMETRY` / `T0_STICK_DOODLE` / `T1_FLAT_ICON`; in Stage B, the critic verifies zero AI pseudo-text inside bitmap artwork and clean leader-line targeting on the full rendered slide.

---

## 4. CLI Usage

```bash
# 1. Run the 18-Gate + Dual-Rubric Positive/Negative Self-Test Suite
python /home/zc/agent_workflows/components/skills/design-anti-goodhart/releases/1.0.0-rc.28/source/scripts/awf_design_anti_goodhart_gates.py --self-test

# 2. Run Self-Hosting Dogfood Integrity Audit on DesignAG scripts (via AWF Guard 3.8.0-rc.1)
python /home/zc/agent_workflows/components/skills/design-anti-goodhart/releases/1.0.0-rc.28/source/scripts/awf_design_anti_goodhart_gates.py --audit-self

# 3. Audit an HTML presentation file directly against D1/D2/D3/D5/D6 static subset
python /home/zc/agent_workflows/components/skills/design-anti-goodhart/releases/1.0.0-rc.28/source/scripts/awf_design_anti_goodhart_gates.py --audit-html path/to/deck.html
```

## D17/D18 evidence hardening contract (2026-12-11)

Resolved composition: Tutor Skill/Workflow `1.0.0-rc.42`, DesignAG Skill/Workflow
`1.0.0-rc.28`, HTML-PPT Skill `1.0.0-rc.30` / Workflow `1.0.0-rc.27`,
Guard `3.8.0-rc.1`, repository verifier `1.0.0-rc.4`.

1. D17 no longer invents missing grades. All 15 knowledge criteria, all B-E
   grades, five dimensions, readability penalties and R1-R7 assessments are
   explicit. Weights and required modalities are fixed to the co-located rubric;
   NaN/Inf, booleans as scores, negative counts, duplicate criteria and out-of-range
   values fail. The threshold cannot be below 80; final HTML-PPT requires 85.
   Any redline prevents acceptance even if the numerical score remains high.
2. D17/D18 require separately authorized Ed25519 renderer and reviewer receipts.
   The runner supplies its public-key trust policy, expected artifact paths and
   run ID outside the user bundle. There are NO default trusted production keys.
   Never auto-trust a key embedded in a submission or copy test authorities into
   production. A trusted runner and isolated signer keys are the security boundary.
3. Receipts bind the exact HTML and PNG bytes, capture profile, static slide
   selector/index/state, complete frame coverage, complete rubric payload and
   31 criterion observations. Missing/corrupt/non-PNG/wrong-size images, altered
   source, copied PNGs across frames, stale run IDs, unsigned edits, unknown keys,
   same renderer/reviewer key and partial review coverage do not pass.
4. Supported profile is `offline-static-slide-initial-v1`: normalized explicit
   html/head/body; exact offline CSP from `design_capture_profile.CSP_META` as a
   direct head child before active content; all resources embedded as data/inline
   content; no executable scripts or event handlers. Duplicate attributes and
   non-void self-closing tags are rejected (use explicit SVG closing tags too).
   Static `.slide` elements are
   counted from actual HTML; each initial frame must be captured. Without `.slide`,
   the single `html` frame is used. Identical PNGs across frames require additional
   review. JavaScript-generated views and interaction state coverage are unsupported
   by this profile and remain REVIEW_REQUIRED, not automatically accepted.
5. Structural assembly is a draft milestone. HTML-PPT's per-slide path runs ten
   applicable checks; `assemble_verified_deck` reports `presentation_acceptance:
   REVIEW_REQUIRED`. Final acceptance uses `--verify-deck-evidence` and all 18 gates.
   Direct `run_all_18_design_gates` also rejects bundle HTML that differs from the
   actual reviewed artifact. No alternate public entry point may bypass binding.

### Trust and domain limits

Signatures prove who attested to which bytes; they do not prove a renderer executed
correctly, an auditor truly looked, scientific truth, or independence of judgment.
The renderer must actually capture each declared frame; the reviewer must inspect
the captures and record observations. D1-D16 still accept some caller-supplied
metadata. This release tests force-PASS mutations for D17/D18, not all 18 gates.
The fixed knowledge rubric is the bundled optoelectronic rubric; adapting it to
another domain requires an explicitly reviewed rubric successor, not caller-chosen
weights. Guard scientific validation remains a separate requirement.

### API and CLI

`run_all_18_design_gates(bundle, evidence_context=context)` accepts a context with
`manifest_path`, `trust_policy_path`, `expected_artifacts` (artifact ID to HTML path)
and `run_id`. The signed manifest has `render` and `review` envelopes, each with
`payload` and a base64 Ed25519 `signature` over UTF-8 canonical JSON (sorted keys,
compact separators, ensure_ascii=False, allow_nan=False). The policy schema is
`{"schema_version":1,"renderers":{"ID":"BASE64_RAW_PUBLIC_KEY"},"reviewers":{"ID":"BASE64_RAW_PUBLIC_KEY"}}`.
Keys identify separately authorized roles. Signature generation belongs to the
trusted renderer/reviewer processes, never to the untrusted deck producer.

The renderer payload contains schema_version, run_id, renderer_id, renderer,
capture_profile, and artifacts. Each artifact includes artifact_id, html_path,
html_sha256, png_path, png_sha256, width, height, resources=[], and
frame={selector,index,state}. Reviewer payload contains schema_version, run_id,
reviewer_id, render_payload_sha256, score_payload_sha256, reviewed_artifact_ids,
verdict, findings, and criterion_evidence. Each criterion observation names its
artifact_ids and a nonempty observation. All artifacts must be cited somewhere.

```text
python -B scripts/awf_design_anti_goodhart_gates.py --self-test
python -B scripts/awf_design_anti_goodhart_gates.py --audit-self
python -B design_tests/test_evidence.py
```

For final HTML-PPT acceptance, invoke its pinned script:

```text
python -B scripts/audit_single_slide_step.py --verify-deck-evidence deck.html --review-bundle bundle.json --evidence-manifest evidence.json --trust-policy trusted-public-keys.json --review-run-id RUN_ID --review-targets targets.json
```

The trusted runner must own the last three arguments and target mapping. Passing
attacker-chosen values there invalidates the trust boundary. See DesignAG
`references/evidence-contract.md` and source modules for the exact schema. Synthetic
fixtures create ephemeral in-memory keys and explicitly do not grant production trust.

All engineering scripts for this coordinated release are physically co-located at
`workflows/design-anti-goodhart/releases/1.0.0-rc.28/source/`; include that directory
and locked component trees when packaging. Current releases remain immutable.
