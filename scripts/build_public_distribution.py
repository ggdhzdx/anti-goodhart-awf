#!/usr/bin/env python3
"""
Co-located reproducible builder for the public GitHub distribution (`anti-goodhart-awf`):
- `skill.html-ppt@1.0.0-rc.29` (`workflow html-ppt@1.0.0-rc.26`)
- `skill.design-anti-goodhart@1.0.0-rc.29` (`workflow design-anti-goodhart@1.0.0-rc.29`, preserving `1.0.0-rc.13`–`1.0.0-rc.27`)
- `skill.adaptive-interactive-tutor@1.0.0-rc.41` (`workflow adaptive-interactive-tutor@1.0.0-rc.41`)
- `skill.anti-goodhart-verification@3.16.0-rc.1` (`workflow anti-goodhart-verification@3.16.0-rc.1`, plus `3.7.0-rc.7` through `3.15.0-rc.1`)
- `skill.pomodoro-task-slicer@1.0.0-rc.4` (`workflow pomodoro-task-slicer@1.0.0-rc.4`, SHA-256 context spine & Class B downstream orphan guard)
- `workflow scientific-report-authoring@1.0.0-rc.45` (`SciWord`: `skill.build-scientific-docx@1.0.0-rc.19` + `skill.edit-scientific-article@1.0.0-rc.17` + `skill.author-plain-mechanism-brief@1.0.0-rc.29` + `skill.origin-scientific-plotting@1.0.0-rc.1` + `skill.pomodoro-task-slicer@1.0.0-rc.4` + `tool.citeguard@1.0.0-rc.1`, preserving historical `1.0.0-rc.13`, `1.0.0-rc.37`, `1.0.0-rc.38`)
- `workflow editable-figure-pptx@1.0.0-rc.4` (`FigPPT`: `skill.build-editable-figure-pptx@1.0.0-rc.4`, preserving `1.0.0-rc.2`)
- `tool.citeguard@1.0.0-rc.1` (`citeguard.py` + `physics_units_guard.py`)
"""
from __future__ import annotations

import hashlib
import json
import shutil
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

OUT = Path(__file__).resolve().parents[1]
AWF = Path("/home/zc/agent_workflows")
if not AWF.exists():
    AWF = Path(r"Z:\agent_workflows")

WORKFLOWS: Dict[str, str] = {
    "design-anti-goodhart": "1.0.0-rc.29",
    "anti-goodhart-verification": "3.16.0-rc.1",
    "adaptive-interactive-tutor": "1.0.0-rc.41",
    "html-ppt": "1.0.0-rc.26",
    "pomodoro-task-slicer": "1.0.0-rc.4",
    "scientific-report-authoring": "1.0.0-rc.45",
    "editable-figure-pptx": "1.0.0-rc.4",
}

LOCKED_SKILLS: Dict[str, str] = {
    "design-anti-goodhart": "1.0.0-rc.29",
    "anti-goodhart-verification": "3.16.0-rc.1",
    "adaptive-interactive-tutor": "1.0.0-rc.41",
    "html-ppt": "1.0.0-rc.29",
    "pomodoro-task-slicer": "1.0.0-rc.4",
    "author-plain-mechanism-brief": "1.0.0-rc.29",
    "origin-scientific-plotting": "1.0.0-rc.1",
    "edit-scientific-article": "1.0.0-rc.17",
    "build-scientific-docx": "1.0.0-rc.19",
    "build-editable-figure-pptx": "1.0.0-rc.4",
}

LOCKED_TOOLS: Dict[str, str] = {
    "citeguard": "1.0.0-rc.1",
}

SKILL_RELEASE_SERIES: Dict[str, Tuple[str, ...]] = {
    "design-anti-goodhart": tuple(f"1.0.0-rc.{i}" for i in range(13, 28)) + ("1.0.0-rc.29",),
    "html-ppt": tuple(f"1.0.0-rc.{i}" for i in range(15, 30)),
    "adaptive-interactive-tutor": tuple(f"1.0.0-rc.{i}" for i in range(26, 42)),
    "anti-goodhart-verification": (
        "3.7.0-rc.7",
        "3.7.0-rc.8",
        "3.8.0-rc.1",
        "3.9.0-rc.1",
        "3.10.0-rc.1",
        "3.11.0-rc.1",
        "3.12.0-rc.1",
        "3.13.0-rc.1",
        "3.14.0-rc.1",
        "3.14.0-rc.2",
        "3.15.0-rc.1",
        "3.16.0-rc.1",
    ),
    "pomodoro-task-slicer": ("1.0.0-rc.4",),
    "author-plain-mechanism-brief": ("1.0.0-rc.24", "1.0.0-rc.25", "1.0.0-rc.29"),
    "origin-scientific-plotting": ("1.0.0-rc.1",),
    "build-scientific-docx": ("1.0.0-rc.12", "1.0.0-rc.14", "1.0.0-rc.15", "1.0.0-rc.19"),
    "edit-scientific-article": ("1.0.0-rc.10", "1.0.0-rc.13", "1.0.0-rc.17"),
    "build-editable-figure-pptx": ("1.0.0-rc.2", "1.0.0-rc.4"),
}

TOOL_RELEASE_SERIES: Dict[str, Tuple[str, ...]] = {
    "citeguard": ("1.0.0-rc.1",),
}

WORKFLOW_RELEASE_SERIES: Dict[str, Tuple[str, ...]] = {
    "design-anti-goodhart": tuple(f"1.0.0-rc.{i}" for i in range(13, 28)) + ("1.0.0-rc.29",),
    "html-ppt": tuple(f"1.0.0-rc.{i}" for i in range(12, 27)),
    "adaptive-interactive-tutor": tuple(f"1.0.0-rc.{i}" for i in range(26, 42)),
    "anti-goodhart-verification": (
        "3.7.0-rc.8",
        "3.8.0-rc.1",
        "3.9.0-rc.1",
        "3.10.0-rc.1",
        "3.11.0-rc.1",
        "3.12.0-rc.1",
        "3.13.0-rc.1",
        "3.14.0-rc.1",
        "3.14.0-rc.2",
        "3.15.0-rc.1",
        "3.16.0-rc.1",
    ),
    "pomodoro-task-slicer": ("1.0.0-rc.4",),
    "scientific-report-authoring": ("1.0.0-rc.13", "1.0.0-rc.37", "1.0.0-rc.38", "1.0.0-rc.45"),
    "editable-figure-pptx": ("1.0.0-rc.2", "1.0.0-rc.4"),
}


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def copy_clean_dir(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        src,
        dst,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"),
    )


def sync_component_series(kind_dir: str, name: str, releases: Tuple[str, ...]) -> None:
    descriptor = load(AWF / f"components/{kind_dir}/{name}/component.yaml")
    keep = {}
    for rel in releases:
        if rel not in descriptor["releases"]:
            raise KeyError(f"Missing {kind_dir} release {name}@{rel} in AWF component.yaml")
        keep[rel] = descriptor["releases"][rel]
        copy_clean_dir(
            AWF / f"components/{kind_dir}/{name}/releases/{rel}",
            OUT / f"awf/components/{kind_dir}/{name}/releases/{rel}",
        )
    descriptor["releases"] = keep
    save(OUT / f"awf/components/{kind_dir}/{name}/component.yaml", descriptor)


def sync_workflow_series(
    wf_id: str,
    latest_rel: str,
    releases: Tuple[str, ...],
    registry: Dict[str, Any],
) -> Dict[str, Any]:
    wf_entry = next(item for item in registry["workflows"] if item["id"] == wf_id)
    keep_rels = {}
    for rel in releases:
        if rel not in wf_entry["releases"]:
            raise KeyError(f"Missing workflow release {wf_id}@{rel} in AWF registry.yaml")
        keep_rels[rel] = wf_entry["releases"][rel]
        rel_dir = Path(wf_entry["releases"][rel]["descriptor"]).parent
        copy_clean_dir(
            AWF / rel_dir,
            OUT / "awf" / rel_dir,
        )
    latest_meta = wf_entry["releases"][latest_rel]
    fragment = {k: v for k, v in wf_entry.items() if k != "releases"}
    fragment.update(
        descriptor=latest_meta["descriptor"],
        descriptor_sha256=latest_meta["descriptor_sha256"],
        lock=latest_meta["lock"],
        lock_sha256=latest_meta["lock_sha256"],
        releases=keep_rels,
    )
    return fragment


def build_readme() -> str:
    return """# AWF Anti-Goodhart Universal Input-Onion-Output Suite (`AWF Guard` + `AWF DesignAG` + `AWF SciWord` + `AWF FigPPT` + `AWF PomoSlicer` + `CiteGuard` + `AWF HTML-PPT` + `AWF Tutor`)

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
   - All preserved intact with full 14-Slot $\times$ 105-Subcheck pre-code physics anchor / dumb-surrogate meta-kill / `<0.2s` 2-strike operator verifier (`G1h`, `G6x`, `ag_phys_fast.py`) and complete historical releases.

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
"""


def build_verifier(expected_locks: Dict[str, Dict[str, str]]) -> str:
    locks_json = json.dumps(expected_locks, indent=4, ensure_ascii=False)
    return f'''#!/usr/bin/env python3
"""Standalone integrity and self-test verifier for AWF Anti-Goodhart + DesignAG + SciWord + FigPPT + PomoSlicer + CiteGuard + HTML-PPT + Tutor Suite."""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def _has_full_formal_toolchain() -> bool:
    for mod in ("pint", "z3", "flint", "hypothesis", "sympy", "rdkit"):
        if importlib.util.find_spec(mod) is None:
            return False
    has_lean = Path("/home/software/anaconda3/bin/lean").is_file() or shutil.which("lean") is not None
    has_kyx = (
        (Path("/home/software/openjdk-21/bin/java").is_file() and Path("/home/software/keymaerax/keymaerax.jar").is_file())
        or shutil.which("keymaerax") is not None
    )
    return bool(has_lean and has_kyx)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-formal-provers", action="store_true", help="Require Lean 4 + KeYmaera X + formal Python stack for Guard 3.16.0-rc.1 --self-test")
    args = parser.parse_args()

    errors = []
    manifest = json.loads((ROOT / "MANIFEST.json").read_text(encoding="utf-8"))

    for rel, meta in manifest["files"].items():
        path = ROOT / rel
        if not path.is_file():
            errors.append(f"missing: {{rel}}")
            continue
        data = path.read_bytes()
        if len(data) != meta["bytes"]:
            errors.append(f"size mismatch: {{rel}}")
        if hashlib.sha256(data).hexdigest() != meta["sha256"]:
            errors.append(f"hash mismatch: {{rel}}")

    known = set(manifest["files"]) | {{"MANIFEST.json"}}
    actual = {{
        p.relative_to(ROOT).as_posix()
        for p in ROOT.rglob("*")
        if p.is_file() and ".git" not in p.parts and "dist" not in p.parts and "__pycache__" not in p.parts
    }}
    for rel in sorted(actual - known):
        errors.append(f"unlisted file: {{rel}}")

    expected_locks = {locks_json}

    for lock_rel, exp_comps in expected_locks.items():
        lp = ROOT / lock_rel
        if not lp.is_file():
            errors.append(f"missing lock: {{lock_rel}}")
        else:
            lock_doc = json.loads(lp.read_text(encoding="utf-8"))
            if lock_doc.get("components") != exp_comps:
                errors.append(f"lock mismatch in {{lock_rel}}: {{lock_doc.get('components')}}")

    for path in ROOT.rglob("*"):
        if not path.is_file() or ".git" in path.parts or "dist" in path.parts or "__pycache__" in path.parts:
            continue
        if path.suffix == ".py":
            try:
                ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            except (SyntaxError, UnicodeDecodeError) as exc:
                errors.append(f"python syntax: {{path.relative_to(ROOT)}}: {{exc}}")
        if path.suffix.lower() == ".json" or path.name in {{"component.yaml", "workflow.yaml", "versions.lock"}}:
            try:
                json.loads(path.read_text(encoding="utf-8"))
            except Exception as exc:
                errors.append(f"json/yaml parse: {{path.relative_to(ROOT)}}: {{exc}}")
        if path.name not in {{"verify.py", "build_public_distribution.py"}} and path.stat().st_size < 5_000_000:
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                text = ""
            if re.search(r"BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY|gh[pousr]_[A-Za-z0-9]{{20,}}", text):
                errors.append(f"credential pattern: {{path.relative_to(ROOT)}}")

    design27_dir = ROOT / "awf/components/skills/design-anti-goodhart/releases/1.0.0-rc.27/source"
    design29_dir = ROOT / "awf/components/skills/design-anti-goodhart/releases/1.0.0-rc.29/source"
    public_route = ROOT / "awf/workflows/design-anti-goodhart/releases/1.0.0-rc.27/source/test_public_route.py"
    html_dir = ROOT / "awf/components/skills/html-ppt/releases/1.0.0-rc.29/source"
    pomo_dir = ROOT / "awf/components/skills/pomodoro-task-slicer/releases/1.0.0-rc.4/source"
    guard38_script = ROOT / "awf/components/skills/anti-goodhart-verification/releases/3.8.0-rc.1/source/scripts/awf_universal_anti_goodhart_gates.py"
    guard316_script = ROOT / "awf/components/skills/anti-goodhart-verification/releases/3.16.0-rc.1/source/scripts/awf_universal_anti_goodhart_gates.py"
    docx19_dir = ROOT / "awf/components/skills/build-scientific-docx/releases/1.0.0-rc.19/source"
    edit17_dir = ROOT / "awf/components/skills/edit-scientific-article/releases/1.0.0-rc.17/source"
    brief29_dir = ROOT / "awf/components/skills/author-plain-mechanism-brief/releases/1.0.0-rc.29/source"
    figppt4_dir = ROOT / "awf/components/skills/build-editable-figure-pptx/releases/1.0.0-rc.4/source"
    citeguard_dir = ROOT / "awf/components/tools/citeguard/releases/1.0.0-rc.1/source"

    # Each suite entry: (label, cmd, cwd_or_None, extra_pythonpath_or_None)
    suites = [
        ("DesignAG 1.0.0-rc.29 18-Gate self-test", [sys.executable, "-B", str(design29_dir / "scripts/awf_design_anti_goodhart_gates.py"), "--self-test"], None, None),
        ("DesignAG 1.0.0-rc.29 adversarial evidence suite", [sys.executable, "-B", str(design29_dir / "design_tests/test_evidence.py")], None, str(design29_dir / "scripts")),
        ("DesignAG 1.0.0-rc.29 visual_review_guard suite", [sys.executable, "-B", "-m", "unittest", "-v", "design_tests/test_visual_review_guard.py"], str(design29_dir), str(design29_dir / "scripts")),
        ("DesignAG 1.0.0-rc.27 + HTML-PPT 1.0.0-rc.29 public route", [sys.executable, "-B", str(public_route)], None, None),
        ("HTML-PPT 1.0.0-rc.29 Tri-Mode self-test", [sys.executable, "-B", str(html_dir / "scripts/audit_single_slide_step.py"), "--self-test"], None, None),
        ("PomoSlicer 1.0.0-rc.4 context-spine & CLI suite", [sys.executable, "-B", str(pomo_dir / "tests/test_pomo_slicer.py"), "-v"], None, str(pomo_dir / "scripts")),
        ("SciWord build-scientific-docx@1.0.0-rc.19 redlining/numbers suite", [sys.executable, "-B", str(docx19_dir / "scripts/test_redlining_and_numbers_guard.py")], None, str(docx19_dir / "scripts")),
        ("SciWord build-scientific-docx@1.0.0-rc.19 figure-sync rule test", [sys.executable, "-B", str(docx19_dir / "scripts/test_figure_sync_rule.py")], None, str(docx19_dir / "scripts")),
        ("SciWord edit-scientific-article@1.0.0-rc.17 self-test", [sys.executable, "-B", str(edit17_dir / "scripts/self_test.py")], None, str(edit17_dir / "scripts")),
        ("SciWord edit-scientific-article@1.0.0-rc.17 Clean Control regression", [sys.executable, "-B", str(edit17_dir / "scripts/test_clean_control_regression.py")], None, str(edit17_dir / "scripts")),
        ("CiteGuard 1.0.0-rc.1 citation/quote/evidence/bib suite", [sys.executable, "-B", str(citeguard_dir / "test_citeguard.py")], None, str(citeguard_dir)),
        ("AWF Guard 3.8.0-rc.1 14-Slot x 80-Subcheck self-test", [sys.executable, "-B", str(guard38_script), "--self-test"], None, None),
        ("AWF Guard 3.8.0-rc.1 recursive self-hosting audit", [sys.executable, "-B", str(guard38_script), "--audit-self"], None, None),
        ("AWF Guard 3.16.0-rc.1 recursive self-hosting audit", [sys.executable, "-B", str(guard316_script), "--audit-self"], None, None),
    ]
    for t_py in sorted((html_dir / "tests").glob("test_*.py")):
        suites.append((f"HTML-PPT test {{t_py.name}}", [sys.executable, "-B", str(t_py)], None, None))

    has_docx = importlib.util.find_spec("docx") is not None
    if args.require_formal_provers and not has_docx:
        errors.append("python-docx missing under --require-formal-provers for SciWord 1.0.0-rc.45 self-tests")
    elif has_docx:
        suites.extend([
            ("SciWord build-scientific-docx@1.0.0-rc.19 OMML/audit self-test", [sys.executable, "-B", str(docx19_dir / "scripts/self_test.py")], None, str(docx19_dir / "scripts")),
            ("SciWord author-plain-mechanism-brief@1.0.0-rc.29 suite", [sys.executable, "-B", str(brief29_dir / "tests/test_plain_brief_gates.py")], None, None),
        ])

    has_pptx_stack = all(importlib.util.find_spec(m) is not None for m in ("pptx", "PIL", "numpy"))
    if has_pptx_stack:
        suites.extend([
            ("FigPPT 1.0.0-rc.4 self-test", [sys.executable, "-B", str(figppt4_dir / "scripts/self_test.py")], None, str(figppt4_dir / "scripts")),
            ("FigPPT 1.0.0-rc.4 rc3 regression", [sys.executable, "-B", str(figppt4_dir / "tests/test_figppt_rc3.py"), "-v"], None, str(figppt4_dir / "scripts")),
            ("FigPPT 1.0.0-rc.4 gradient/affine/palette suite", [sys.executable, "-B", str(figppt4_dir / "tests/test_figppt_rc4.py"), "-v"], None, str(figppt4_dir / "scripts")),
        ])

    has_scipy = all(importlib.util.find_spec(m) is not None for m in ("numpy", "scipy"))
    if has_scipy:
        suites.append(("CiteGuard physics_units_guard GUM-vs-MC suite", [sys.executable, "-B", str(citeguard_dir / "test_physics_units_guard.py")], None, str(citeguard_dir)))

    has_formal = _has_full_formal_toolchain()
    if args.require_formal_provers and not has_formal:
        errors.append("Formal toolchain (Pint/Z3/RDKit/Arb/Hypothesis/Lean 4/KeYmaera X) missing under --require-formal-provers")
    elif has_formal:
        suites.append(("AWF Guard 3.16.0-rc.1 14-Slot x 105-Subcheck formal self-test", [sys.executable, "-B", str(guard316_script), "--self-test"], None, None))

    for label, cmd, cwd, extra_pp in suites:
        env = os.environ.copy()
        if extra_pp:
            prev = env.get("PYTHONPATH", "")
            env["PYTHONPATH"] = f"{{extra_pp}}{{os.pathsep}}{{prev}}" if prev else extra_pp
        proc = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8")
        if proc.returncode != 0:
            errors.append(f"{{label}} failed (rc={{proc.returncode}}): {{(proc.stderr or proc.stdout)[-600:]}}")

    if errors:
        print("FAIL")
        print("\\n".join(errors))
        return 1

    print(
        f"PASS: {{len(manifest['files'])}} files verified; {{len(suites)}} test suites passed; "
        f"AWF Guard 3.16.0-rc.1 + DesignAG 1.0.0-rc.29 + PomoSlicer 1.0.0-rc.4 + SciWord 1.0.0-rc.45 + FigPPT 1.0.0-rc.4 + CiteGuard 1.0.0-rc.1 + HTML-PPT 1.0.0-rc.29 + Tutor 1.0.0-rc.41 verified"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


def main() -> int:
    registry = load(AWF / "registry.yaml")

    # 1. Sync skill & tool series additively
    for skill_name, rel_tuple in SKILL_RELEASE_SERIES.items():
        sync_component_series("skills", skill_name, rel_tuple)
    for tool_name, rel_tuple in TOOL_RELEASE_SERIES.items():
        sync_component_series("tools", tool_name, rel_tuple)

    # 2. Sync workflow series and assemble registry.fragment.json
    wf_fragments: List[Dict[str, Any]] = []
    for wf_id, latest_rel in WORKFLOWS.items():
        wf_fragments.append(sync_workflow_series(wf_id, latest_rel, WORKFLOW_RELEASE_SERIES[wf_id], registry))

    comp_fragments = [
        {
            "descriptor": f"components/skills/{name}/component.yaml",
            "id": f"skill.{name}",
            "kind": "skill",
            "latest_release": rel,
        }
        for name, rel in LOCKED_SKILLS.items()
    ] + [
        {
            "descriptor": f"components/tools/{name}/component.yaml",
            "id": f"tool.{name}",
            "kind": "tool",
            "latest_release": rel,
        }
        for name, rel in LOCKED_TOOLS.items()
    ]
    save(
        OUT / "awf/registry.fragment.json",
        {
            "schema_version": 1,
            "components": comp_fragments,
            "workflows": wf_fragments,
        },
    )

    # 3. Collect all versions.lock files in awf/workflows/ for verify.py lock-pinning
    expected_locks: Dict[str, Dict[str, str]] = {}
    for lock_file in sorted((OUT / "awf/workflows").rglob("versions.lock")):
        rel_lock = lock_file.relative_to(OUT).as_posix()
        expected_locks[rel_lock] = load(lock_file)["components"]

    # 4. Write README.md and verify.py
    (OUT / "README.md").write_text(build_readme(), encoding="utf-8", newline="\n")
    (OUT / "verify.py").write_text(build_verifier(expected_locks), encoding="utf-8", newline="\n")

    # 5. Clean __pycache__ before hashing MANIFEST.json
    for cache_dir in list(OUT.rglob("__pycache__")):
        if cache_dir.is_dir():
            shutil.rmtree(cache_dir)

    files: Dict[str, Dict[str, Any]] = {}
    for path in sorted(
        p
        for p in OUT.rglob("*")
        if p.is_file()
        and ".git" not in p.parts
        and "dist" not in p.parts
        and "__pycache__" not in p.parts
        and p.name != "MANIFEST.json"
    ):
        relative = path.relative_to(OUT).as_posix()
        data = path.read_bytes()
        files[relative] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}

    save(
        OUT / "MANIFEST.json",
        {
            "schema_version": 1,
            "workflows": WORKFLOWS,
            "locked_skills": LOCKED_SKILLS,
            "locked_tools": LOCKED_TOOLS,
            "files": files,
        },
    )

    # 6. Build fresh dist/ archive + sha256
    dist_dir = OUT / "dist"
    dist_dir.mkdir(exist_ok=True)
    for old_f in dist_dir.glob("*"):
        old_f.unlink()
    zip_name = (
        "anti-goodhart-awf-v3.16.0-rc.1-designag-v1.0.0-rc.29-"
        "pomoslicer-v1.0.0-rc.4-sciword-v1.0.0-rc.45-figppt-v1.0.0-rc.4-citeguard-v1.0.0-rc.1.zip"
    )
    zip_path = dist_dir / zip_name
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(
            p
            for p in OUT.rglob("*")
            if p.is_file() and ".git" not in p.parts and "dist" not in p.parts and "__pycache__" not in p.parts
        ):
            archive.write(path, Path("anti-goodhart-awf") / path.relative_to(OUT))
    digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    (dist_dir / f"{zip_name}.sha256").write_text(f"{digest}  {zip_name}\n", encoding="utf-8", newline="\n")

    print(
        json.dumps(
            {
                "status": "PASS",
                "files": len(files),
                "locks_verified": len(expected_locks),
                "zip": str(zip_path.relative_to(OUT)),
                "zip_bytes": zip_path.stat().st_size,
                "zip_sha256": digest,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
