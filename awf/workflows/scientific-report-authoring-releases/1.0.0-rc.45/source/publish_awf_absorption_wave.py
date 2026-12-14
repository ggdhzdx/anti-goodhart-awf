#!/usr/bin/env python3
"""Co-located AWF Guard 3.16.0-rc.1 Auditor & ADR-0022 Publisher for the 6-Patch Absorption Wave."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
import pwd
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

AWF_ROOT = next(p for p in Path(__file__).resolve().parents if (p / "registry.yaml").is_file())
GUARD_RELEASE = "3.16.0-rc.1"
VERIFIER_RELEASE = "1.0.0-rc.11"
OBSERVED_DATE = "2026-12-13"
SCHEMA_V1 = 1
ZERO_VAL = 0
TWO_VAL = 2
MAX_DESC_CHARS = 300

WF_SRC_REL = "workflows/scientific-report-authoring-releases/1.0.0-rc.45/source"
WF_SRC = AWF_ROOT / WF_SRC_REL
GUARD_SCRIPTS = AWF_ROOT / f"components/skills/anti-goodhart-verification/releases/{GUARD_RELEASE}/source/scripts"

for p_str in (str(GUARD_SCRIPTS), str(AWF_ROOT / "bin")):
    if p_str not in sys.path:
        sys.path.insert(0, p_str)

import awf_universal_anti_goodhart_gates as ag  # noqa: E402
from verify import (  # noqa: E402
    canonical_object_sha256,
    file_sha256,
    tree_sha256,
    tree_sha256_v2,
    tree_v2_paths,
)

COMPONENT_SPECS = [
    {
        "id": "skill.design-anti-goodhart",
        "kind": "skill",
        "release": "1.0.0-rc.29",
        "comp_rel": "components/skills/design-anti-goodhart/component.yaml",
        "src_rel": "components/skills/design-anti-goodhart/releases/1.0.0-rc.29/source",
        "entry_point": "SKILL.md",
        "tests": ["design_tests/test_evidence.py", "design_tests/test_visual_review_guard.py"],
        "audit_files": [
            "scripts/visual_review_guard.py",
            "scripts/design_evidence.py",
            "design_tests/test_visual_review_guard.py",
        ],
        "falsegreen_tests": ["design_tests/test_visual_review_guard.py"],
        "test_cmds": [
            ["design_tests/test_evidence.py"],
            ["-m", "unittest", "-v", "design_tests/test_visual_review_guard.py"],
            ["scripts/awf_design_anti_goodhart_gates.py", "--self-test"],
        ],
        "capabilities": [
            "hash-bound-toctou-anti-rubber-stamp-visual-qa-guard",
            "fail-closed-vlm-json-review-parser-unreviewed-no-bleach",
            "tier1-veto-pairwise-swap-judge-and-zoomed-panel-cropper",
        ],
        "limitations": [
            "Automated visual evidence checks prove byte integrity and non-generic observations, not scientific truth.",
        ],
    },
    {
        "id": "skill.pomodoro-task-slicer",
        "kind": "skill",
        "release": "1.0.0-rc.4",
        "comp_rel": "components/skills/pomodoro-task-slicer/component.yaml",
        "src_rel": "components/skills/pomodoro-task-slicer/releases/1.0.0-rc.4/source",
        "entry_point": "SKILL.md",
        "tests": ["tests/test_pomo_slicer.py"],
        "audit_files": ["scripts/context_spine.py", "scripts/pomo_slicer.py", "tests/test_pomo_slicer.py"],
        "falsegreen_tests": ["tests/test_pomo_slicer.py"],
        "test_cmds": [["tests/test_pomo_slicer.py", "-v"]],
        "capabilities": [
            "micro-step-prompt-and-input-budget-slicer",
            "sha256-cached-context-spine-edit-scope-vs-anchor-scope",
            "class-b-downstream-orphan-number-and-anchor-guard",
        ],
        "limitations": [
            "Designed for modular reports, writing, plotting, and engineering; reserve blind-holdout airlock for solver benchmarks.",
        ],
    },
    {
        "id": "skill.build-scientific-docx",
        "kind": "skill",
        "release": "1.0.0-rc.19",
        "comp_rel": "components/skills/build-scientific-docx/component.yaml",
        "src_rel": "components/skills/build-scientific-docx/releases/1.0.0-rc.19/source",
        "entry_point": "SKILL.md",
        "tests": [
            "scripts/self_test.py",
            "scripts/test_figure_sync_rule.py",
            "scripts/test_redlining_and_numbers_guard.py",
        ],
        "audit_files": [
            "scripts/redlining_and_numbers_guard.py",
            "scripts/audit_docx.py",
            "scripts/test_redlining_and_numbers_guard.py",
        ],
        "falsegreen_tests": ["scripts/test_redlining_and_numbers_guard.py"],
        "test_cmds": [
            ["scripts/self_test.py"],
            ["scripts/test_figure_sync_rule.py"],
            ["scripts/test_redlining_and_numbers_guard.py"],
        ],
        "capabilities": [
            "native-omml-docx-authoring-and-media-aspect-sync",
            "ooxml-redlining-stealth-edit-validator-and-char-mass-backstop",
            "dual-mode-polarity-and-class-b-downstream-orphan-numeric-guard",
            "revision-triad-clean-tracked-response-auditor",
        ],
        "limitations": [
            "Desktop Word COM rendering requires Windows Microsoft Word; OOXML redlining/char-mass/triad audits run cross-platform.",
        ],
    },
    {
        "id": "skill.edit-scientific-article",
        "kind": "skill",
        "release": "1.0.0-rc.17",
        "comp_rel": "components/skills/edit-scientific-article/component.yaml",
        "src_rel": "components/skills/edit-scientific-article/releases/1.0.0-rc.17/source",
        "entry_point": "SKILL.md",
        "tests": ["scripts/self_test.py", "scripts/test_clean_control_regression.py"],
        "audit_files": ["scripts/prose_and_review_guard.py", "scripts/test_clean_control_regression.py"],
        "falsegreen_tests": ["scripts/test_clean_control_regression.py"],
        "test_cmds": [["scripts/self_test.py"], ["scripts/test_clean_control_regression.py"]],
        "capabilities": [
            "corpus-calibrated-prose-style-and-workflow-trace-guard",
            "decimal-precision-and-case-sensitive-unit-drift-audit",
            "blinded-zero-tool-reviewer-claim-fact-checker",
            "clean-control-and-decoy-anti-overflagging-regression-suite",
        ],
        "limitations": [
            "Deterministic style and claim checks catch mechanical tells and misquotes; scientific novelty requires expert judgment.",
        ],
    },
    {
        "id": "skill.build-editable-figure-pptx",
        "kind": "skill",
        "release": "1.0.0-rc.4",
        "comp_rel": "components/skills/build-editable-figure-pptx/component.yaml",
        "src_rel": "components/skills/build-editable-figure-pptx/releases/1.0.0-rc.4/source",
        "entry_point": "SKILL.md",
        "tests": ["scripts/self_test.py", "tests/test_figppt_rc3.py", "tests/test_figppt_rc4.py"],
        "audit_files": [
            "scripts/vector_and_background_kit.py",
            "scripts/editable_figure_pptx_kit.py",
            "tests/test_figppt_rc4.py",
        ],
        "falsegreen_tests": ["tests/test_figppt_rc4.py"],
        "test_cmds": [
            ["scripts/self_test.py"],
            ["tests/test_figppt_rc3.py", "-v"],
            ["tests/test_figppt_rc4.py", "-v"],
        ],
        "capabilities": [
            "three-mode-adaptive-gradient-background-text-erasure",
            "svg-to-600dpi-emf-native-vector-ungroup-bridge",
            "visual-em-union-find-font-unification",
            "pure-stdlib-2d-affine-pptx-overflow-and-wcag-ciel-palette-audit",
        ],
        "limitations": [
            "SVG-to-EMF requires local Inkscape CLI; PowerPoint COM PNG export requires Windows PowerPoint.",
        ],
    },
    {
        "id": "tool.citeguard",
        "kind": "tool",
        "release": "1.0.0-rc.1",
        "comp_rel": "components/tools/citeguard/component.yaml",
        "src_rel": "components/tools/citeguard/releases/1.0.0-rc.1/source",
        "entry_point": "citeguard.py",
        "tests": ["test_citeguard.py", "test_physics_units_guard.py"],
        "audit_files": [
            "citeguard.py",
            "test_citeguard.py",
            "physics_units_guard.py",
            "test_physics_units_guard.py",
        ],
        "falsegreen_tests": ["test_citeguard.py", "test_physics_units_guard.py"],
        "test_cmds": [["test_citeguard.py"], ["test_physics_units_guard.py"]],
        "capabilities": [
            "seven-pass-citation-parser-and-hough-voting-pdf-quote-verifier",
            "secondary-citation-stripper-and-opaque-key-anti-hallucination",
            "evidence-table-honesty-linter-and-csv-formula-injection-guard",
            "brace-depth-bibtex-integrity-and-tortured-phrase-scanner",
            "codata-physical-plausibility-and-gum-vs-correlated-mc-uncertainty",
        ],
        "limitations": [
            "PDF text extraction uses PyMuPDF (fitz) when installed; scanned image PDFs require OCR before quote verification.",
        ],
    },
]


def clean_caches() -> None:
    """Remove Python bytecode caches across all target release source trees."""
    roots = [WF_SRC] + [AWF_ROOT / spec["src_rel"] for spec in COMPONENT_SPECS]
    for base in roots:
        if not base.exists():
            continue
        for cache_dir in list(base.rglob("__pycache__")) + list(base.rglob(".pytest_cache")):
            if cache_dir.is_dir():
                shutil.rmtree(cache_dir)


def write_json(path: Path, payload: dict[str, Any]) -> str:
    """Write deterministic UTF-8 JSON and return its SHA-256 hex digest."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=TWO_VAL) + "\n", encoding="utf-8")
    return file_sha256(path)


def check_skill_desc_limit(src_root: Path) -> int:
    """Verify SKILL.md YAML description stays within 300 characters."""
    skill_md = src_root / "SKILL.md"
    if not skill_md.is_file():
        return ZERO_VAL
    lines = skill_md.read_text(encoding="utf-8").splitlines()
    for line in lines[:20]:
        if line.startswith("description:"):
            raw = line.split(":", 1)[1].strip().strip('"').strip("'")
            if len(raw) > MAX_DESC_CHARS:
                raise RuntimeError(f"SKILL.md description too long ({len(raw)} > {MAX_DESC_CHARS}): {skill_md}")
            return len(raw)
    raise RuntimeError(f"Missing description frontmatter in {skill_md}")


def audit_python_file(pyf: Path) -> dict[str, Any]:
    """Run AWF Guard 3.16.0-rc.1 static checks on a single Python file."""
    txt = pyf.read_text(encoding="utf-8")
    g5n = ag.scan_source_for_todo_placeholders_and_magic_numbers(txt)
    fp = ag.scan_ast_for_floating_point_pitfalls(txt)
    ast_r = ag.audit_ast_path(pyf)
    sh = ag.audit_engine_self_hosting_integrity(pyf, include_colocated_scripts=False)
    if g5n["status"] != "PASS" or len(fp) != ZERO_VAL or ast_r["status"] != "PASS" or sh["status"] != "PASS":
        raise RuntimeError(f"AWF Guard failure on {pyf}: g5n={g5n}, fp={fp}, ast={ast_r}, sh={sh}")
    return {"g5n": g5n["status"], "fp": len(fp), "ast": ast_r["status"], "self_host": sh["status"]}


def run_validation() -> dict[str, Any]:
    """Validate all 6 component trees and this publisher script under AWF Guard 3.16.0-rc.1."""
    clean_caches()
    summary: dict[str, Any] = {"guard": GUARD_RELEASE, "components": {}, "publisher_audit": audit_python_file(Path(__file__))}
    for spec in COMPONENT_SPECS:
        src_root = AWF_ROOT / spec["src_rel"]
        desc_len = check_skill_desc_limit(src_root) if spec["kind"] == "skill" else ZERO_VAL
        file_results: dict[str, Any] = {}
        for rel_py in spec["audit_files"]:
            file_results[rel_py] = audit_python_file(src_root / rel_py)
        fg_results: dict[str, Any] = {}
        for rel_t in spec["falsegreen_tests"]:
            fg = ag.audit_test_suite_falsegreen_and_mock_abuse((src_root / rel_t).read_text(encoding="utf-8"))
            if fg["status"] != "PASS":
                raise RuntimeError(f"FalseGreen failure on {src_root / rel_t}: {fg}")
            fg_results[rel_t] = fg["status"]
        for cmd_tail in spec["test_cmds"]:
            env = os.environ.copy()
            scripts_dir = src_root / "scripts"
            env["PYTHONPATH"] = str(scripts_dir) if scripts_dir.is_dir() else str(src_root)
            proc = subprocess.run(
                [sys.executable, "-B", *cmd_tail],
                cwd=str(src_root),
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode != ZERO_VAL:
                raise RuntimeError(f"Test failed ({spec['id']} {cmd_tail}):\n{proc.stdout}\n{proc.stderr}")
        summary["components"][f"{spec['id']}@{spec['release']}"] = {
            "desc_len": desc_len,
            "files": file_results,
            "falsegreen": fg_results,
            "tests": "PASS",
        }
    clean_caches()
    return summary


def _chown_and_freeze(chown_targets: list[Path], freeze_targets: list[Path]) -> None:
    if os.name == "nt" or os.geteuid() != ZERO_VAL:
        return
    owner = pwd.getpwnam("zc")
    for target in chown_targets:
        if not target.exists():
            continue
        os.lchown(target, owner.pw_uid, owner.pw_gid)
        if target.is_dir() and not target.is_symlink():
            for child in target.rglob("*"):
                os.lchown(child, owner.pw_uid, owner.pw_gid)
    for frozen in freeze_targets:
        if not frozen.exists():
            continue
        entries = [str(p) for p in tree_v2_paths(frozen, "tree", None, None) if not p.is_symlink()] if frozen.is_dir() else []
        subprocess.run(["chattr", "+i", *entries, str(frozen)], check=True)


def update_components_and_attestation(
    val_report: dict[str, Any],
    stamp: str,
    rep_rel: str,
    rep_sha: str,
    reg: dict[str, Any],
) -> tuple[str, list[Path], list[Path]]:
    """Register all 6 components and write unified awf-tree-v2 integrity attestation."""
    att_releases: dict[str, Any] = {}
    chown_list: list[Path] = []
    freeze_list: list[Path] = []
    for spec in COMPONENT_SPECS:
        src_root = AWF_ROOT / spec["src_rel"]
        comp_path = AWF_ROOT / spec["comp_rel"]
        meta: dict[str, Any] = {
            "status": "validated",
            "observed_at": OBSERVED_DATE,
            "entry_point": spec["entry_point"],
            "tests": spec["tests"],
            "source_snapshot": spec["src_rel"],
            "tree_sha256": tree_sha256(src_root),
            "depends_on": [],
            "capabilities": spec["capabilities"],
            "limitations": spec["limitations"],
            "provenance": f"Audited under AWF Guard {GUARD_RELEASE}; evidence {rep_rel} (sha256 {rep_sha}).",
        }
        if spec["kind"] == "skill":
            meta["runtime_requirements"] = ["UTF-8 Markdown Skill loader", "Python 3.9+"]
        if comp_path.is_file():
            comp_doc = json.loads(comp_path.read_text(encoding="utf-8"))
        else:
            comp_doc = {"schema_version": SCHEMA_V1, "id": spec["id"], "kind": spec["kind"], "releases": {}}
        comp_doc["releases"][spec["release"]] = meta
        comp_sha = write_json(comp_path, comp_doc)

        existing = next((c for c in reg["components"] if c["id"] == spec["id"]), None)
        if existing is None:
            reg["components"].append(
                {
                    "id": spec["id"],
                    "kind": spec["kind"],
                    "descriptor": spec["comp_rel"],
                    "descriptor_sha256": comp_sha,
                    "latest_release": spec["release"],
                }
            )
            reg["components"].sort(key=lambda x: x["id"])
        else:
            existing["descriptor"] = spec["comp_rel"]
            existing["descriptor_sha256"] = comp_sha
            existing["latest_release"] = spec["release"]

        ref = f"{spec['id']}@{spec['release']}"
        entries = tree_v2_paths(src_root, "tree", None, None)
        att_releases[ref] = {
            "coverage": "tree",
            "descriptor": spec["comp_rel"],
            "descriptor_file_sha256": comp_sha,
            "entry_count": len(entries),
            "legacy_tree_sha256": tree_sha256(src_root),
            "metadata_sha256": canonical_object_sha256(meta),
            "regular_file_bytes": sum(p.lstat().st_size for p in entries if p.is_file() and not p.is_symlink()),
            "root": spec["src_rel"],
            "symlink_count": sum(p.is_symlink() for p in entries),
            "tree_sha256": tree_sha256_v2(src_root, "tree", None, None),
        }
        reg["integrity_policy"]["required_release_attestations"] = sorted(
            set(reg["integrity_policy"]["required_release_attestations"]) | {ref}
        )
        chown_list.extend([comp_path, src_root.parent])
        freeze_list.append(src_root)

    att_rel = f"attestations/release-integrity-awf-absorption-wave-{stamp}.yaml"
    write_json(
        AWF_ROOT / att_rel,
        {
            "schema_version": SCHEMA_V1,
            "digest_contract": "awf-tree-v2",
            "observed_at": OBSERVED_DATE,
            "owner": "awf-absorption-wave-20261213",
            "provenance": rep_rel,
            "releases": att_releases,
        },
    )
    reg["integrity_attestations"] = sorted(set(reg["integrity_attestations"]) | {att_rel})
    chown_list.append(AWF_ROOT / att_rel)
    freeze_list.append(AWF_ROOT / att_rel)
    return att_rel, chown_list, freeze_list


def update_workflow_release(
    reg: dict[str, Any],
    wf_id: str,
    prev_rel: str,
    new_rel: str,
    new_dir_rel: str,
    purpose_suffix: str,
    lock_components: dict[str, str],
    eng_src_sha: str,
) -> tuple[list[Path], list[Path]]:
    """Create successor immutable workflow.yaml + versions.lock and advance registry pointer."""
    entry = next(w for w in reg["workflows"] if w["id"] == wf_id)
    prev_wf_doc = json.loads((AWF_ROOT / entry["releases"][prev_rel]["descriptor"]).read_text(encoding="utf-8"))
    new_wf_doc = dict(prev_wf_doc)
    new_wf_doc["release"] = new_rel
    new_wf_doc["status"] = "validated"
    new_wf_doc["purpose"] = f"{prev_wf_doc['purpose']} {purpose_suffix}".strip()
    new_wf_doc["engineering_source"] = WF_SRC_REL
    new_wf_doc["engineering_source_tree_sha256"] = eng_src_sha
    if "components" in new_wf_doc and isinstance(new_wf_doc["components"], list):
        for comp_item in new_wf_doc["components"]:
            cid = comp_item["id"]
            if cid in lock_components:
                comp_item["release"] = lock_components[cid]

    wf_rel = f"{new_dir_rel}/workflow.yaml"
    lock_rel = f"{new_dir_rel}/versions.lock"
    wf_sha = write_json(AWF_ROOT / wf_rel, new_wf_doc)
    lock_sha = write_json(
        AWF_ROOT / lock_rel,
        {
            "schema_version": SCHEMA_V1,
            "workflow": wf_id,
            "workflow_release": new_rel,
            "locked_at": OBSERVED_DATE,
            "components": lock_components,
        },
    )
    wf_ref = {
        "descriptor": wf_rel,
        "descriptor_sha256": wf_sha,
        "lock": lock_rel,
        "lock_sha256": lock_sha,
        "status": "validated",
    }
    entry.update(**wf_ref)
    entry.setdefault("releases", {})[new_rel] = wf_ref.copy()
    return [AWF_ROOT / new_dir_rel], [AWF_ROOT / wf_rel, AWF_ROOT / lock_rel]


def publish(val_report: dict[str, Any]) -> dict[str, Any]:
    """Publish all 6 components and 4 successor workflows atomically and freeze on Linux root."""
    clean_caches()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    rep_rel = f"reports/awf-absorption-wave-20261213-ag-audit-{stamp}.json"
    rep_sha = write_json(AWF_ROOT / rep_rel, {"observed_at": OBSERVED_DATE, **val_report})

    reg_path = AWF_ROOT / "registry.yaml"
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    att_rel, chown_list, freeze_list = update_components_and_attestation(val_report, stamp, rep_rel, rep_sha, reg)

    eng_src_sha = tree_sha256(WF_SRC)
    wf_upgrades = [
        (
            "design-anti-goodhart",
            "1.0.0-rc.28",
            "1.0.0-rc.29",
            "workflows/design-anti-goodhart/releases/1.0.0-rc.29",
            "rc.29 adds visual_review_guard.py (TOCTOU SHA-256 binding, anti-rubber-stamp blacklist, fail-closed unreviewed VLM parser, Tier-1 veto, zoomed panel cropper).",
            {
                "skill.design-anti-goodhart": "1.0.0-rc.29",
                "skill.anti-goodhart-verification": GUARD_RELEASE,
                "tool.awf-repository-verifier": VERIFIER_RELEASE,
            },
        ),
        (
            "pomodoro-task-slicer",
            "1.0.0-rc.3",
            "1.0.0-rc.4",
            "workflows/pomodoro-task-slicer/releases/1.0.0-rc.4",
            "rc.4 adds context_spine.py and `context-spine` CLI (SHA-256 cached global spine and Class B downstream orphan guard).",
            {
                "skill.pomodoro-task-slicer": "1.0.0-rc.4",
                "skill.anti-goodhart-verification": GUARD_RELEASE,
                "skill.manage-agent-workflows": "1.0.2",
                "tool.awf-repository-verifier": VERIFIER_RELEASE,
            },
        ),
        (
            "editable-figure-pptx",
            "1.0.0-rc.3",
            "1.0.0-rc.4",
            "workflows/editable-figure-pptx/releases/1.0.0-rc.4",
            "rc.4 adds vector_and_background_kit.py (3-mode gradient background erasure, SVG-to-600dpi-EMF bridge, visual-em union-find font unification, 2D affine PPTX bounds audit, WCAG/CIE-L* palette check).",
            {
                "skill.build-editable-figure-pptx": "1.0.0-rc.4",
                "skill.design-anti-goodhart": "1.0.0-rc.29",
                "skill.anti-goodhart-verification": GUARD_RELEASE,
                "tool.awf-repository-verifier": VERIFIER_RELEASE,
            },
        ),
        (
            "scientific-report-authoring",
            "1.0.0-rc.44",
            "1.0.0-rc.45",
            "workflows/scientific-report-authoring-releases/1.0.0-rc.45",
            "rc.45 locks build-scientific-docx@1.0.0-rc.19 (OOXML redlining stealth-edit validator, Char-Mass Backstop, dual-mode numeric & revision triad guard), edit-scientific-article@1.0.0-rc.17 (corpus prose guard, Decimal/unit drift, blinded reviewer fact-checker, Clean Control regression), pomodoro-task-slicer@1.0.0-rc.4, and tool.citeguard@1.0.0-rc.1.",
            {
                "skill.anti-goodhart-verification": GUARD_RELEASE,
                "skill.author-plain-mechanism-brief": "1.0.0-rc.29",
                "skill.pomodoro-task-slicer": "1.0.0-rc.4",
                "skill.origin-scientific-plotting": "1.0.0-rc.1",
                "skill.build-scientific-docx": "1.0.0-rc.19",
                "skill.edit-scientific-article": "1.0.0-rc.17",
                "tool.awf-repository-verifier": VERIFIER_RELEASE,
                "tool.citeguard": "1.0.0-rc.1",
            },
        ),
    ]
    for wid, prev_r, new_r, dir_r, suffix, lock_c in wf_upgrades:
        c_paths, f_paths = update_workflow_release(reg, wid, prev_r, new_r, dir_r, suffix, lock_c, eng_src_sha)
        chown_list.extend(c_paths)
        freeze_list.extend(f_paths)

    write_json(reg_path, reg)
    chown_list.extend([reg_path, AWF_ROOT / rep_rel, WF_SRC])
    freeze_list.extend([WF_SRC, AWF_ROOT / rep_rel])
    _chown_and_freeze(chown_list, freeze_list)
    return {
        "published_workflows": [f"{w[0]}@{w[2]}" for w in wf_upgrades],
        "published_components": [f"{s['id']}@{s['release']}" for s in COMPONENT_SPECS],
        "attestation": att_rel,
        "report": rep_rel,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit and publish AWF 6-Patch Absorption Wave.")
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    rep = run_validation()
    if args.validate_only:
        print(json.dumps(rep, indent=TWO_VAL, ensure_ascii=False))
        return ZERO_VAL
    print(json.dumps(publish(rep), indent=TWO_VAL, ensure_ascii=False))
    return ZERO_VAL


if __name__ == "__main__":
    raise SystemExit(main())
