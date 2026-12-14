#!/usr/bin/env python3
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
            errors.append(f"missing: {rel}")
            continue
        data = path.read_bytes()
        if len(data) != meta["bytes"]:
            errors.append(f"size mismatch: {rel}")
        if hashlib.sha256(data).hexdigest() != meta["sha256"]:
            errors.append(f"hash mismatch: {rel}")

    known = set(manifest["files"]) | {"MANIFEST.json"}
    actual = {
        p.relative_to(ROOT).as_posix()
        for p in ROOT.rglob("*")
        if p.is_file() and ".git" not in p.parts and "dist" not in p.parts and "__pycache__" not in p.parts
    }
    for rel in sorted(actual - known):
        errors.append(f"unlisted file: {rel}")

    expected_locks = {
    "awf/workflows/adaptive-interactive-tutor/releases/1.0.0-rc.26/versions.lock": {
        "skill.adaptive-interactive-tutor": "1.0.0-rc.26",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "skill.design-anti-goodhart": "1.0.0-rc.13",
        "skill.html-ppt": "1.0.0-rc.15",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/adaptive-interactive-tutor/releases/1.0.0-rc.27/versions.lock": {
        "skill.adaptive-interactive-tutor": "1.0.0-rc.27",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "skill.design-anti-goodhart": "1.0.0-rc.14",
        "skill.html-ppt": "1.0.0-rc.16",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/adaptive-interactive-tutor/releases/1.0.0-rc.28/versions.lock": {
        "skill.adaptive-interactive-tutor": "1.0.0-rc.28",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "skill.design-anti-goodhart": "1.0.0-rc.15",
        "skill.html-ppt": "1.0.0-rc.17",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/adaptive-interactive-tutor/releases/1.0.0-rc.29/versions.lock": {
        "skill.adaptive-interactive-tutor": "1.0.0-rc.29",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "skill.design-anti-goodhart": "1.0.0-rc.16",
        "skill.html-ppt": "1.0.0-rc.18",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/adaptive-interactive-tutor/releases/1.0.0-rc.30/versions.lock": {
        "skill.adaptive-interactive-tutor": "1.0.0-rc.30",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "skill.design-anti-goodhart": "1.0.0-rc.17",
        "skill.html-ppt": "1.0.0-rc.19",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/adaptive-interactive-tutor/releases/1.0.0-rc.31/versions.lock": {
        "skill.adaptive-interactive-tutor": "1.0.0-rc.31",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "skill.design-anti-goodhart": "1.0.0-rc.18",
        "skill.html-ppt": "1.0.0-rc.20",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/adaptive-interactive-tutor/releases/1.0.0-rc.32/versions.lock": {
        "skill.adaptive-interactive-tutor": "1.0.0-rc.32",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "skill.design-anti-goodhart": "1.0.0-rc.19",
        "skill.html-ppt": "1.0.0-rc.21",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/adaptive-interactive-tutor/releases/1.0.0-rc.33/versions.lock": {
        "skill.adaptive-interactive-tutor": "1.0.0-rc.33",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "skill.design-anti-goodhart": "1.0.0-rc.20",
        "skill.html-ppt": "1.0.0-rc.22",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/adaptive-interactive-tutor/releases/1.0.0-rc.34/versions.lock": {
        "skill.adaptive-interactive-tutor": "1.0.0-rc.34",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "skill.design-anti-goodhart": "1.0.0-rc.21",
        "skill.html-ppt": "1.0.0-rc.23",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/adaptive-interactive-tutor/releases/1.0.0-rc.35/versions.lock": {
        "skill.adaptive-interactive-tutor": "1.0.0-rc.35",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "skill.design-anti-goodhart": "1.0.0-rc.22",
        "skill.html-ppt": "1.0.0-rc.24",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/adaptive-interactive-tutor/releases/1.0.0-rc.36/versions.lock": {
        "skill.adaptive-interactive-tutor": "1.0.0-rc.36",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "skill.design-anti-goodhart": "1.0.0-rc.23",
        "skill.html-ppt": "1.0.0-rc.25",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/adaptive-interactive-tutor/releases/1.0.0-rc.37/versions.lock": {
        "skill.adaptive-interactive-tutor": "1.0.0-rc.37",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "skill.design-anti-goodhart": "1.0.0-rc.24",
        "skill.html-ppt": "1.0.0-rc.26",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/adaptive-interactive-tutor/releases/1.0.0-rc.38/versions.lock": {
        "skill.adaptive-interactive-tutor": "1.0.0-rc.38",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "skill.design-anti-goodhart": "1.0.0-rc.25",
        "skill.html-ppt": "1.0.0-rc.27",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/adaptive-interactive-tutor/releases/1.0.0-rc.39/versions.lock": {
        "skill.adaptive-interactive-tutor": "1.0.0-rc.39",
        "skill.anti-goodhart-verification": "3.8.0-rc.1",
        "skill.design-anti-goodhart": "1.0.0-rc.25",
        "skill.html-ppt": "1.0.0-rc.27",
        "tool.awf-repository-verifier": "1.0.0-rc.4"
    },
    "awf/workflows/adaptive-interactive-tutor/releases/1.0.0-rc.40/versions.lock": {
        "skill.adaptive-interactive-tutor": "1.0.0-rc.40",
        "skill.anti-goodhart-verification": "3.8.0-rc.1",
        "skill.design-anti-goodhart": "1.0.0-rc.26",
        "skill.html-ppt": "1.0.0-rc.28",
        "tool.awf-repository-verifier": "1.0.0-rc.4"
    },
    "awf/workflows/adaptive-interactive-tutor/releases/1.0.0-rc.41/versions.lock": {
        "skill.adaptive-interactive-tutor": "1.0.0-rc.41",
        "skill.anti-goodhart-verification": "3.8.0-rc.1",
        "skill.design-anti-goodhart": "1.0.0-rc.27",
        "skill.html-ppt": "1.0.0-rc.29",
        "tool.awf-repository-verifier": "1.0.0-rc.4"
    },
    "awf/workflows/anti-goodhart-verification/releases/3.10.0-rc.1/versions.lock": {
        "skill.anti-goodhart-verification": "3.10.0-rc.1",
        "skill.manage-agent-workflows": "1.0.2",
        "tool.awf-repository-verifier": "1.0.0-rc.6"
    },
    "awf/workflows/anti-goodhart-verification/releases/3.11.0-rc.1/versions.lock": {
        "skill.anti-goodhart-verification": "3.11.0-rc.1",
        "skill.manage-agent-workflows": "1.0.2",
        "tool.awf-repository-verifier": "1.0.0-rc.7"
    },
    "awf/workflows/anti-goodhart-verification/releases/3.12.0-rc.1/versions.lock": {
        "skill.anti-goodhart-verification": "3.12.0-rc.1",
        "skill.manage-agent-workflows": "1.0.2",
        "tool.awf-repository-verifier": "1.0.0-rc.8"
    },
    "awf/workflows/anti-goodhart-verification/releases/3.13.0-rc.1/versions.lock": {
        "skill.anti-goodhart-verification": "3.13.0-rc.1",
        "skill.manage-agent-workflows": "1.0.2",
        "tool.awf-repository-verifier": "1.0.0-rc.9"
    },
    "awf/workflows/anti-goodhart-verification/releases/3.14.0-rc.1/versions.lock": {
        "skill.anti-goodhart-verification": "3.14.0-rc.1",
        "skill.manage-agent-workflows": "1.0.2",
        "tool.awf-repository-verifier": "1.0.0-rc.10"
    },
    "awf/workflows/anti-goodhart-verification/releases/3.14.0-rc.2/versions.lock": {
        "skill.anti-goodhart-verification": "3.14.0-rc.2",
        "skill.manage-agent-workflows": "1.0.2",
        "tool.awf-repository-verifier": "1.0.0-rc.10"
    },
    "awf/workflows/anti-goodhart-verification/releases/3.15.0-rc.1/versions.lock": {
        "skill.anti-goodhart-verification": "3.15.0-rc.1",
        "skill.manage-agent-workflows": "1.0.2",
        "tool.awf-repository-verifier": "1.0.0-rc.10"
    },
    "awf/workflows/anti-goodhart-verification/releases/3.16.0-rc.1/versions.lock": {
        "skill.anti-goodhart-verification": "3.16.0-rc.1",
        "skill.manage-agent-workflows": "1.0.2",
        "tool.awf-repository-verifier": "1.0.0-rc.11"
    },
    "awf/workflows/anti-goodhart-verification/releases/3.7.0-rc.8/versions.lock": {
        "skill.anti-goodhart-verification": "3.7.0-rc.8",
        "skill.manage-agent-workflows": "1.0.2",
        "tool.awf-repository-verifier": "1.0.0-rc.3"
    },
    "awf/workflows/anti-goodhart-verification/releases/3.8.0-rc.1/versions.lock": {
        "skill.anti-goodhart-verification": "3.8.0-rc.1",
        "skill.manage-agent-workflows": "1.0.2",
        "tool.awf-repository-verifier": "1.0.0-rc.4"
    },
    "awf/workflows/anti-goodhart-verification/releases/3.9.0-rc.1/versions.lock": {
        "skill.anti-goodhart-verification": "3.9.0-rc.1",
        "skill.manage-agent-workflows": "1.0.2",
        "tool.awf-repository-verifier": "1.0.0-rc.5"
    },
    "awf/workflows/design-anti-goodhart/releases/1.0.0-rc.13/versions.lock": {
        "skill.design-anti-goodhart": "1.0.0-rc.13",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/design-anti-goodhart/releases/1.0.0-rc.14/versions.lock": {
        "skill.design-anti-goodhart": "1.0.0-rc.14",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/design-anti-goodhart/releases/1.0.0-rc.15/versions.lock": {
        "skill.design-anti-goodhart": "1.0.0-rc.15",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/design-anti-goodhart/releases/1.0.0-rc.16/versions.lock": {
        "skill.design-anti-goodhart": "1.0.0-rc.16",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/design-anti-goodhart/releases/1.0.0-rc.17/versions.lock": {
        "skill.design-anti-goodhart": "1.0.0-rc.17",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/design-anti-goodhart/releases/1.0.0-rc.18/versions.lock": {
        "skill.design-anti-goodhart": "1.0.0-rc.18",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/design-anti-goodhart/releases/1.0.0-rc.19/versions.lock": {
        "skill.design-anti-goodhart": "1.0.0-rc.19",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/design-anti-goodhart/releases/1.0.0-rc.20/versions.lock": {
        "skill.design-anti-goodhart": "1.0.0-rc.20",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/design-anti-goodhart/releases/1.0.0-rc.21/versions.lock": {
        "skill.design-anti-goodhart": "1.0.0-rc.21",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/design-anti-goodhart/releases/1.0.0-rc.22/versions.lock": {
        "skill.design-anti-goodhart": "1.0.0-rc.22",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/design-anti-goodhart/releases/1.0.0-rc.23/versions.lock": {
        "skill.design-anti-goodhart": "1.0.0-rc.23",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/design-anti-goodhart/releases/1.0.0-rc.24/versions.lock": {
        "skill.design-anti-goodhart": "1.0.0-rc.24",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/design-anti-goodhart/releases/1.0.0-rc.25/versions.lock": {
        "skill.design-anti-goodhart": "1.0.0-rc.25",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/design-anti-goodhart/releases/1.0.0-rc.26/versions.lock": {
        "skill.design-anti-goodhart": "1.0.0-rc.26",
        "skill.anti-goodhart-verification": "3.8.0-rc.1",
        "tool.awf-repository-verifier": "1.0.0-rc.4"
    },
    "awf/workflows/design-anti-goodhart/releases/1.0.0-rc.27/versions.lock": {
        "skill.design-anti-goodhart": "1.0.0-rc.27",
        "skill.anti-goodhart-verification": "3.8.0-rc.1",
        "tool.awf-repository-verifier": "1.0.0-rc.4"
    },
    "awf/workflows/design-anti-goodhart/releases/1.0.0-rc.29/versions.lock": {
        "skill.design-anti-goodhart": "1.0.0-rc.29",
        "skill.anti-goodhart-verification": "3.16.0-rc.1",
        "tool.awf-repository-verifier": "1.0.0-rc.11"
    },
    "awf/workflows/editable-figure-pptx/releases/1.0.0-rc.2/versions.lock": {
        "skill.build-editable-figure-pptx": "1.0.0-rc.2"
    },
    "awf/workflows/editable-figure-pptx/releases/1.0.0-rc.4/versions.lock": {
        "skill.build-editable-figure-pptx": "1.0.0-rc.4",
        "skill.design-anti-goodhart": "1.0.0-rc.29",
        "skill.anti-goodhart-verification": "3.16.0-rc.1",
        "tool.awf-repository-verifier": "1.0.0-rc.11"
    },
    "awf/workflows/html-ppt/releases/1.0.0-rc.12/versions.lock": {
        "skill.html-ppt": "1.0.0-rc.15",
        "skill.design-anti-goodhart": "1.0.0-rc.13",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/html-ppt/releases/1.0.0-rc.13/versions.lock": {
        "skill.html-ppt": "1.0.0-rc.16",
        "skill.design-anti-goodhart": "1.0.0-rc.14",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/html-ppt/releases/1.0.0-rc.14/versions.lock": {
        "skill.html-ppt": "1.0.0-rc.17",
        "skill.design-anti-goodhart": "1.0.0-rc.15",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/html-ppt/releases/1.0.0-rc.15/versions.lock": {
        "skill.html-ppt": "1.0.0-rc.18",
        "skill.design-anti-goodhart": "1.0.0-rc.16",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/html-ppt/releases/1.0.0-rc.16/versions.lock": {
        "skill.html-ppt": "1.0.0-rc.19",
        "skill.design-anti-goodhart": "1.0.0-rc.17",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/html-ppt/releases/1.0.0-rc.17/versions.lock": {
        "skill.html-ppt": "1.0.0-rc.20",
        "skill.design-anti-goodhart": "1.0.0-rc.18",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/html-ppt/releases/1.0.0-rc.18/versions.lock": {
        "skill.html-ppt": "1.0.0-rc.21",
        "skill.design-anti-goodhart": "1.0.0-rc.19",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/html-ppt/releases/1.0.0-rc.19/versions.lock": {
        "skill.html-ppt": "1.0.0-rc.22",
        "skill.design-anti-goodhart": "1.0.0-rc.20",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/html-ppt/releases/1.0.0-rc.20/versions.lock": {
        "skill.html-ppt": "1.0.0-rc.23",
        "skill.design-anti-goodhart": "1.0.0-rc.21",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/html-ppt/releases/1.0.0-rc.21/versions.lock": {
        "skill.html-ppt": "1.0.0-rc.24",
        "skill.design-anti-goodhart": "1.0.0-rc.22",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/html-ppt/releases/1.0.0-rc.22/versions.lock": {
        "skill.html-ppt": "1.0.0-rc.25",
        "skill.design-anti-goodhart": "1.0.0-rc.23",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/html-ppt/releases/1.0.0-rc.23/versions.lock": {
        "skill.html-ppt": "1.0.0-rc.26",
        "skill.design-anti-goodhart": "1.0.0-rc.24",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/html-ppt/releases/1.0.0-rc.24/versions.lock": {
        "skill.html-ppt": "1.0.0-rc.27",
        "skill.design-anti-goodhart": "1.0.0-rc.25",
        "skill.anti-goodhart-verification": "3.7.0-rc.7",
        "tool.awf-repository-verifier": "1.0.0-rc.2"
    },
    "awf/workflows/html-ppt/releases/1.0.0-rc.25/versions.lock": {
        "skill.html-ppt": "1.0.0-rc.28",
        "skill.design-anti-goodhart": "1.0.0-rc.26",
        "skill.anti-goodhart-verification": "3.8.0-rc.1",
        "tool.awf-repository-verifier": "1.0.0-rc.4"
    },
    "awf/workflows/html-ppt/releases/1.0.0-rc.26/versions.lock": {
        "skill.html-ppt": "1.0.0-rc.29",
        "skill.design-anti-goodhart": "1.0.0-rc.27",
        "skill.anti-goodhart-verification": "3.8.0-rc.1",
        "tool.awf-repository-verifier": "1.0.0-rc.4"
    },
    "awf/workflows/pomodoro-task-slicer/releases/1.0.0-rc.4/versions.lock": {
        "skill.pomodoro-task-slicer": "1.0.0-rc.4",
        "skill.anti-goodhart-verification": "3.16.0-rc.1",
        "skill.manage-agent-workflows": "1.0.2",
        "tool.awf-repository-verifier": "1.0.0-rc.11"
    },
    "awf/workflows/scientific-report-authoring/releases/1.0.0-rc.13/versions.lock": {
        "skill.build-scientific-docx": "1.0.0-rc.12",
        "skill.edit-scientific-article": "1.0.0-rc.10"
    },
    "awf/workflows/scientific-report-authoring-releases/1.0.0-rc.37/versions.lock": {
        "skill.author-plain-mechanism-brief": "1.0.0-rc.24",
        "skill.build-scientific-docx": "1.0.0-rc.14",
        "skill.edit-scientific-article": "1.0.0-rc.13"
    },
    "awf/workflows/scientific-report-authoring-releases/1.0.0-rc.38/versions.lock": {
        "skill.anti-goodhart-verification": "3.14.0-rc.2",
        "skill.author-plain-mechanism-brief": "1.0.0-rc.25",
        "skill.build-scientific-docx": "1.0.0-rc.15",
        "skill.edit-scientific-article": "1.0.0-rc.13",
        "tool.awf-repository-verifier": "1.0.0-rc.10"
    },
    "awf/workflows/scientific-report-authoring-releases/1.0.0-rc.45/versions.lock": {
        "skill.anti-goodhart-verification": "3.16.0-rc.1",
        "skill.author-plain-mechanism-brief": "1.0.0-rc.29",
        "skill.pomodoro-task-slicer": "1.0.0-rc.4",
        "skill.origin-scientific-plotting": "1.0.0-rc.1",
        "skill.build-scientific-docx": "1.0.0-rc.19",
        "skill.edit-scientific-article": "1.0.0-rc.17",
        "tool.awf-repository-verifier": "1.0.0-rc.11",
        "tool.citeguard": "1.0.0-rc.1"
    }
}

    for lock_rel, exp_comps in expected_locks.items():
        lp = ROOT / lock_rel
        if not lp.is_file():
            errors.append(f"missing lock: {lock_rel}")
        else:
            lock_doc = json.loads(lp.read_text(encoding="utf-8"))
            if lock_doc.get("components") != exp_comps:
                errors.append(f"lock mismatch in {lock_rel}: {lock_doc.get('components')}")

    for path in ROOT.rglob("*"):
        if not path.is_file() or ".git" in path.parts or "dist" in path.parts or "__pycache__" in path.parts:
            continue
        if path.suffix == ".py":
            try:
                ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            except (SyntaxError, UnicodeDecodeError) as exc:
                errors.append(f"python syntax: {path.relative_to(ROOT)}: {exc}")
        if path.suffix.lower() == ".json" or path.name in {"component.yaml", "workflow.yaml", "versions.lock"}:
            try:
                json.loads(path.read_text(encoding="utf-8"))
            except Exception as exc:
                errors.append(f"json/yaml parse: {path.relative_to(ROOT)}: {exc}")
        if path.name not in {"verify.py", "build_public_distribution.py"} and path.stat().st_size < 5_000_000:
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                text = ""
            if re.search(r"BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY|gh[pousr]_[A-Za-z0-9]{20,}", text):
                errors.append(f"credential pattern: {path.relative_to(ROOT)}")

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
        suites.append((f"HTML-PPT test {t_py.name}", [sys.executable, "-B", str(t_py)], None, None))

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
            env["PYTHONPATH"] = f"{extra_pp}{os.pathsep}{prev}" if prev else extra_pp
        proc = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8")
        if proc.returncode != 0:
            errors.append(f"{label} failed (rc={proc.returncode}): {(proc.stderr or proc.stdout)[-600:]}")

    if errors:
        print("FAIL")
        print("\n".join(errors))
        return 1

    print(
        f"PASS: {len(manifest['files'])} files verified; {len(suites)} test suites passed; "
        f"AWF Guard 3.16.0-rc.1 + DesignAG 1.0.0-rc.29 + PomoSlicer 1.0.0-rc.4 + SciWord 1.0.0-rc.45 + FigPPT 1.0.0-rc.4 + CiteGuard 1.0.0-rc.1 + HTML-PPT 1.0.0-rc.29 + Tutor 1.0.0-rc.41 verified"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
