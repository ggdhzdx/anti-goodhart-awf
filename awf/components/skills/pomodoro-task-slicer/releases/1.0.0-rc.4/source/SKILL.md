---
name: pomodoro-task-slicer
description: "Micro-Step Task Slicer (番茄 / 配合番茄 / 新番茄 / pomo) for multi-stage reports, docs, plotting, and modular engineering. Slices work into 4–9 short-prompt (<=25 lines), narrow-input (<=5 files) steps with pre-writing glossary, SHA-256 context spine, in-place edits, and 2-strike stops."
---

# Pomodoro Micro-Step Task Slicer (`pomodoro-task-slicer`)

> **Core Philosophy (`真·番茄` — Source-Side Cognitive Load Reduction)**  
> Do NOT load a giant 10+ step prompt with 30 files into one giant context and then slap 20 post-hoc locks on top.  
> Instead, slice the project into small, concrete micro-steps where each step receives a short, crystal-clear instruction and only the `1–5` files it actually needs. When every step is simple and focused, the agent succeeds directly on the first pass without needing to Goodhart or loop.

## Four Mandatory Rules

1. **Pre-Writing Jargon & Code-Idiom Prevention (`POMO-00` — Source-Side Glossary BEFORE Drafting)**:
   - Run `python scripts/pomo_slicer.py init <project_dir> --with-glossary` before any extraction or drafting step.
   - Populate `GLOSSARY_AND_JARGON_MAP.json` **first** (`symbol_glossary` for all domain symbols/abbreviations + `code_to_physics_map` translating both **Type-1 internal script nicknames** such as `roof` / `retire` / `polish` / `stage_0` AND **Type-2 invented composite algorithmic acronyms** such as `4 壳层 AOM-KRR` / `Kabsch 旋转叠合密度` / `屏蔽泊松有效势` into standard physics/purpose language + `banned_project_idioms`).
   - **5-Second Purpose-First Rule for Overviews & Flowcharts**: Global architecture diagrams, stage flowcharts, table summaries, and section headings MUST state **what physical problem is solved and what action is performed** so an outside computational peer understands them within 5 seconds WITHOUT consulting `Table 0-2`. Defer low-level algorithm/approximation names (`AOM-KRR`, `Kabsch`, `Woodcock`, `screened Poisson`) to the `X.2` detailed methods subsections, always preceded by a one-sentence explanation of why that approximation is needed.
   - Inject this glossary/banlist positively into every `POMO-01..N` subagent prompt so internal nicknames NEVER enter drafts or flowcharts in the first place.
   - Run `python scripts/pomo_slicer.py preflight-jargon <project_dir> stages/*.json <fig_script.py> --require-glossary` **before** rendering figures or assembling DOCX.
2. **Micro-Step Ledger (`EXECUTION_LEDGER.json` & `EXECUTION_LEDGER.md`)**:
   - Decompose any task with `>= 3` deliverables or stages into `4–9` ordered micro-steps (`POMO-00`, `POMO-01`, ...).
   - Every micro-step declares `title_zh`, `input_files` (`<= 6` files), `prompt_lines` (`<= 30`), `output_artifact`, and `status` (`PENDING` / `IN_PROGRESS` / `DONE`).
3. **Short Prompt & Narrow Input Discipline**:
   - Keep each subagent or script step prompt `<= 25` lines.
   - Feed ONLY the `1–5` files belonging to that micro-step; forbid recursive directory crawls (`rglob("*")`) over network shares.
4. **Isolated Short-Lived Execution & In-Place Revision (`0` Loop Directories)**:
   - Run independent extraction, calculation, or plotting micro-steps via focused short-lived subagents or deterministic Python scripts that write clean JSON/Markdown/PNG artifacts directly to disk, returning concise structured payloads to the parent coordinator.
   - Edit artifacts **in place** when fixing errors or polishing wording. Never freeze inputs with `readonly_hashes` locks on writing/plotting/engineering tasks (reserve `pomodoro_airlock.py` strictly for blind-holdout solver benchmarks).
   - **Hard Loop Ban**: Strictly forbid creating sibling `_r2`, `_r3`, ..., `_final` campaign directories to reset retry counters. Max `1` targeted verification pass after final assembly; if any single micro-step fails twice, **STOP** and escalate to the user.

## Lightweight CLI (`scripts/pomo_slicer.py`)

Run in `< 0.1s` with zero network-drive `rglob`:
- `python scripts/pomo_slicer.py init <project_dir> --with-glossary`
- `python scripts/pomo_slicer.py preflight-jargon <project_dir> stages/*.json --require-glossary`
- `python scripts/pomo_slicer.py mark <project_dir> --pomo-id POMO-01 --status DONE --artifact stages/stage01.json`
- `python scripts/pomo_slicer.py verify <project_dir>` (checks `<= 6` recommended / `<= 12` max input files/step, `<= 30` prompt lines, `retry_count <= 2`, and `0` `_r2/_r3` loop directories)
- `python scripts/pomo_slicer.py context-spine <project_dir> <manuscript> --section <heading>` (builds SHA-256 cached `CONTEXT_SPINE.json` <= 4500 tokens enforcing `Edit Scope != Context Anchor Scope` for `.md`/`.docx`/`.tex`)
  - Records figure/table/equation anchors, defined symbols/units, and `downstream_dependencies` referenced in later sections; reuses cache on matching `source_sha256` and flags stale caches automatically.
  - Append `--check-revised <revised.txt>` (or call `context_spine.check_scoped_edit_orphans`) to block Class B downstream orphans when a downstream-referenced number or display anchor is deleted.
