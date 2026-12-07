# Content and evidence for HTML presentations

## Story planning

Start from what the audience should be able to explain, decide, or do after the presentation. Build a sequence that earns that outcome rather than arranging pages only by topic.

For technical and scientific teaching, a useful sequence often moves through:

1. Why the problem matters in its real setting.
2. What system, people, equipment, or material take part.
3. What happens during one operating or reasoning step.
4. Where the data or structures come from and how they are checked.
5. What calculations or models do with those inputs.
6. How candidate results are compared and what evidence supports the conclusion.
7. What the result means for the larger process and what remains an open question.

This is a planning aid. Choose, combine, or reorder stages to match the audience and evidence. Give each page a specific job and a clear transition into the next page.

## One page, one main point

Before styling a page, write down:

- The page's purpose.
- Its main point in one sentence.
- The evidence, example, or action that makes the point understandable.
- What the audience should carry into the next page.

Use a direct title that tells the audience what the page establishes or what action it explains. A question is useful when the audience is meant to predict or investigate; an action statement is usually clearer for an operating procedure. Avoid replacing the actual task with abstract commentary about the presentation.

### Use concrete scientific titles

For a scientific teaching page, prefer one of these title forms:

- a concrete object and phenomenon: “18-crown-6 与 K⁺：尺寸匹配够不够？”
- a direct scientific question: “结合自由能怎样决定结合强弱？”
- a concise relationship: “多种相互作用要在同一个构象中同时成立”
- an experimental decision: “怎样设计实验来检验尺寸匹配？”

The title should sound natural when a lecturer reads it aloud. Do not use the title to announce the lesson workflow or an assistant's reasoning. Phrases such as “先把研究对象说清楚”, “追踪一条可验证的因果链”, “把今天的解释压缩成两句话”, and “最有价值的实验” describe presentation management rather than the chemistry. Move that information into the subtitle, interaction label, or presenter note.

Before accepting a title, card assertion, SVG label, or popover trigger, ask:

1. Does it name the real molecule, material, measurement, phenomenon, or decision?
2. Does it state or ask one thing the learner can discuss?
3. Would it still sound natural if printed in a textbook table of contents or spoken by a domain PI?

### Dual-Pole Natural Academic Copywriting Law (Gate D3)

Under low-density (`<= 260` visible chars) constraints, avoid **both** poles of unnatural AI phrasing:

- **Pole A — Coined `-ism` Strawmen & Hyperbolic Verb Stacking (Forbidden)**: Never coin pseudo-philosophical nouns such as `证伪唯光吸收截面论` / `打破唯结晶度论` / `超越唯效率论`, or stack predatory metaphors such as `借……收割整笼……` / `暴力收割` / `降维打击`. State the controlled variable directly (`在恒定光吸收截面下`, `在相同结晶度下`).
- **Pole B — Pop-Science Contrast Sloganese, Clickbait Triggers & Role-Play Labels (Forbidden)**: When simplifying dense jargon, never swing into marketing/TED-talk contrast slogans (`不靠 X 也能 Y：...`, `不必靠 X：...就能...`, `不用 X 照样 Y`), sensationalist colon hooks (`颠覆认知：...`, `反直觉突破：...`), clickbait `.detail-trigger` button text (`+ 为什么吸光几乎不变` / `+ 凭什么...`), or colloquial anthropomorphic SVG `<text>` labels (`当捕能天线`, `充当搬运工`, `吃掉缺陷`).
- **Required Calm Academic Form**: Write calm, direct declarative statements (`[具体修饰/体系] 在 [受控基线条件] 下通过 [物理化学机制] 触发/提升 [定量结果]`), and label `.detail-trigger` buttons with the concrete derivation, dataset, or control experiment (`+ 92 eV 截面核算`, `+ 变温能垒拟合`).

## Make evidence legible

Represent information according to its source and status:

| Information | How to present it |
|---|---|
| Published or supplied fact | Keep the wording within what the cited source states. |
| Measured or computed result | Name the data source, method, conditions, and relevant units. |
| Derived value | Show the input values and the transformation needed to reproduce it. |
| Interpretation | Connect it to the evidence and label it as an interpretation. |
| Teaching example or schematic | Mark it as illustrative and keep it visually distinct from source results. |
| Unresolved item | State what is known and what evidence would settle the remaining question. |

Put a concise source beside the chart, image, number, or conclusion it supports. A shared page footer can carry full citation details, provided the audience can still associate each claim with its source. Keep source notes readable and avoid repeating the same provenance statement in several visual regions.

For scientific methods, introduce unfamiliar ideas in reader order: ordinary-language purpose, physical or process picture, mathematical method, assumptions and range of use, comparison with alternatives, then practical implementation. Include a concrete input and output so the audience can follow what a method actually did.

## Explain operations as observable actions

For an operational page, show the input, action, decision rule, and resulting file or state. Explain what the operator or program does at the step where it occurs. If a person must confirm an automated result, identify the report or visual evidence used and the exact review action.

When a quantity or total matters, show how it was formed. When a process includes branches, show the conditions and outcomes on both paths. Keep the source method distinct from any extra teaching explanation introduced to make it easier to follow.

## Ground abstract methods in the concrete system

When a page teaches an algorithm, optimization, screening rule, ranking method, or decision procedure, do not stop at generic labels such as `candidate A`, `objective 1`, `score`, or `better`. A learner should not have to infer what those placeholders mean in the current system.

Before the generic definition or formula, state the concrete-system semantics:

1. **Object or candidate** — say what one point, row, node, trajectory, design, or alternative physically represents.
2. **Inputs** — name the actual measured, computed, predicted, or supplied quantities used by the method.
3. **Objectives and directions** — give every variable, unit when applicable, whether it is minimized, maximized, constrained, or targeted, and what moving in the preferred direction means physically.
4. **Operation** — express the method first as `object + action + result`, using direct verbs such as delete, retain, rank, fit, compare, predict, or allocate.
5. **Output** — identify whether the method produces a value, model, feasible set, shortlist, ranking, next action, or final decision.
6. **Non-answers and downstream steps** — state what the method does not decide and which later rule, person, calculation, or experiment completes the workflow.

For multi-stage selection, separate formal optimization variables from post-filters, constraints, heuristics, uncertainty gates, feasibility checks, and expert review. Do not draw all criteria as axes or call them all objectives when the source method applies them sequentially.

For multi-objective and Pareto diagrams in particular:

- label axes with the real variables and preferred directions, not `objective 1` and `objective 2`;
- say what one point represents;
- use at least one concrete dominance comparison and one genuine trade-off comparison;
- mathematically verify that plotted coordinates satisfy every claimed dominance or non-dominance relationship;
- distinguish the non-dominated set from a ranked list, unique optimum, acquisition priority, or execution batch;
- mark synthetic coordinates as teaching illustrations and keep source-derived values traceable.

Use a generic toy example only when the real system would overload the learner. If so, map every toy object and variable back to the real system on the same page or the immediately following page.

### Acceptance check

A zero-background learner should be able to answer all of these after viewing the page:

- What is one candidate or data point here?
- What exact quantities are compared?
- Which direction is preferred, and why?
- What does this method remove, retain, calculate, or rank?
- What concrete output goes to the next step?
- What decision remains unresolved?

If any answer is absent, the page is not yet concrete enough even if its generic definition and formula are correct.

## Record feedback as a learning loop

Use a compact feedback record with four parts:

1. User's original request or correction.
2. The viewing, learning, or operation issue it addresses.
3. The page change that resolves it.
4. The transferable rule, with its scope stated.

Keep project-specific decisions in project records. Promote a rule into shared guidance only when it describes a reusable decision and the examples support its scope. Where multiple layouts could work, preserve the user's chosen direction as a project preference rather than presenting it as the only valid design.

### Speaker-Situation Choreography & Content-Driven Spatial Archetypes (`DesignAG` Gates `D5` / `D6` / `D15` / `D16`)

1. **Choose DOM spatial geometry from the rhetorical move — never force every page into a twin 2-column box**:
   - **Full-Stage Visual + Coordinate Pins (`FULL_STAGE_CALLOUT_PINS`)**: For macro anatomy / device interface failure modes where the full scene leads the eye;
   - **Asymmetric Simultaneous Contrast (`ASYMMETRIC_CONTRAST_ARENA` + `data-keep-past="full"`)**: For `A vs B` deadlocks and mechanism comparisons where both comparison poles remain at `1.0` opacity simultaneously;
   - **1-Beat Live Instrument Console (`LIVE_INSTRUMENT_CONSOLE`, `data-max-beat="1"`)**: For interactive sliders and parameter controls—100% of coupled readouts, indicators, and regime presets (`requestAnimationFrame` smooth transitions) must be simultaneously visible on frame 0 without step-hiding;
   - **Two-Tier Causal / Macromolecular Sheet (`TWO_TIER_CAUSAL_SHEET`)**: For sequential self-assembly, templating, or stoichiometric ratios;
   - **Monoculture & `#0f172a` Cloning Cap**: Rigid 2-column split cards must stay `<= 50%` of the deck (`<= 2` consecutive slides), and Beat-3 `#0f172a` dark-navy summary cards must never clone across consecutive slides.
2. **Speaker-Adaptive Beats without Toolbar Clutter**: Vary `data-max-beat` (`1`, `2`, `3`, ...) naturally with how a live presenter speaks the slide; never stamp `① ② ③ 全展` button toolbars, and omit beat dots completely on `1`-beat slides.
3. **Zero Decorative Motion**: Never place unlabelled pulsing circles or horizontally bobbing badges on static molecular structures; every animation must encode a concrete physical state or threshold-coupled process (`#au-bubbles` above electrolysis threshold, parameter-driven displacement).
