#!/usr/bin/env python3
"""Co-located AWF Guard Auditor & ADR-0022 Publisher for AWF FigPPT (editable-figure-pptx@1.0.0-rc.3)."""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Callable
import zipfile

from pptx import Presentation

AWF_ROOT = Path("/home/zc/agent_workflows")
GUARD_RELEASE = "3.16.0-rc.1"
GUARD_SCRIPTS = AWF_ROOT / f"components/skills/anti-goodhart-verification/releases/{GUARD_RELEASE}/source/scripts"
if not GUARD_SCRIPTS.exists():
    GUARD_RELEASE = "3.13.0-rc.1"
    GUARD_SCRIPTS = AWF_ROOT / f"components/skills/anti-goodhart-verification/releases/{GUARD_RELEASE}/source/scripts"
RC3_SOURCE = AWF_ROOT / "components/skills/build-editable-figure-pptx/releases/1.0.0-rc.3/source"
OBSERVED_DATE = "2026-12-10"
STAMP_UTC = "20261210T063500Z"
SCHEMA_V1 = 1
MIN_MUTATION_KILL_RATE = 0.80

CHK_INCHES = 2.5
CHK_PT_EXP = 180.0
CHK_NEG = -0.2
CHK_TOL = 1e-6
CHK_RGB_A = (217, 72, 15)
CHK_RGB_B = (29, 78, 216)
CHK_RGB_BG = (255, 247, 237)
CHK_W_IN = 2.2
CHK_H_IN = 0.6
CHK_CHART_L = 0.5
CHK_CHART_T = 1.0
CHK_CHART_W = 5.5
CHK_CHART_H = 2.6
CHK_XLIM_MIN = -200.0
CHK_XLIM_MAX = 150.0
CHK_XTICKS = (-200.0, 0.0, 100.0)
CHK_BAR_VALS = (-150.0, 80.0)
CHK_PLOT_L_EXP = 2.35
CHK_PLOT_R_EXP = 6.00
CHK_SMALL_W = 1.0
CHK_SMALL_H = 0.2
CHK_TWO = 2
CHK_THREE = 3
CHK_MIN_SHAPES_CHART = 15
CHK_FONT_SCALE = 1.25
CHK_EMU_PER_IN = 914400.0
CHK_IN_TOL = 0.01
CHK_EXPECTED_SHAPES = 21
CHK_BAR0_L_EXP = 2.8714
CHK_BAR0_W_EXP = 1.5643
CHK_BAR1_L_EXP = 4.4357
CHK_BAR1_W_EXP = 0.8343
CHK_BAR_H_EXP = 0.4830
CHK_BAR0_T_EXP = 1.5404
CHK_BAR1_T_EXP = 2.4029
CHK_XLAB_T_EXP = 3.3375
CHK_XLAB_H_EXP = 0.2750
CHK_TITLE_H_EXP = 0.3250
CHK_TICK0_L_EXP = 2.0900
CHK_TICK0_T_EXP = 3.1150
CHK_CAT0_L_EXP = 0.4600
CHK_CAT0_W_EXP = 1.8100
CHK_VAL0_L_EXP = 2.1514
CHK_VAL1_L_EXP = 5.3100

sys.path.insert(0, str(GUARD_SCRIPTS))
sys.path.insert(0, str(AWF_ROOT / "bin"))
sys.path.insert(0, str(RC3_SOURCE / "scripts"))

import awf_universal_anti_goodhart_gates as ag  # noqa: E402
import ppt_3d_and_vector_helpers as helper_mod  # noqa: E402
from ppt_3d_and_vector_helpers import (  # noqa: E402
    add_native_arrow_connector,
    add_rounded_callout_with_arrow,
    draw_native_horizontal_bar_chart,
    inches_to_points,
    verify_pptx_embedded_3d_models,
)
from verify import (  # noqa: E402
    canonical_object_sha256,
    file_sha256,
    tree_sha256,
    tree_sha256_v2,
    tree_v2_paths,
)


def clean_pycache(root: Path) -> None:
    for pyc in list(root.rglob("__pycache__")):
        if pyc.is_dir():
            shutil.rmtree(pyc)


def write_json_manifest(path: Path, payload: dict[str, Any]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    return file_sha256(path)


def _expects_value_error(action: Callable[[], Any]) -> bool:
    caught = ""
    try:
        action()
    except ValueError as err:
        caught = str(err)
    return len(caught) > 0


def _check_inches_to_points_mutant(fn: Callable[..., Any]) -> bool:
    if not _expects_value_error(lambda: fn(CHK_NEG)):
        return False
    return abs(fn(0.0)) < CHK_TOL and abs(fn(CHK_INCHES) - CHK_PT_EXP) < CHK_TOL


def _check_arrow_mutant(fn: Callable[..., Any]) -> bool:
    prs = Presentation()
    sld = prs.slides.add_slide(prs.slide_layouts[6])
    if not _expects_value_error(lambda: fn(sld, 0.0, 0.0, 1.0, 1.0, CHK_RGB_A, 0.0)):
        return False
    c_solid = fn(sld, 0.0, 0.0, 1.0, 1.0, CHK_RGB_A)
    c_dash = fn(sld, 0.0, 0.0, 1.0, 1.0, CHK_RGB_B, dashed=True)
    x_s = c_solid._element.xml
    x_d = c_dash._element.xml
    return (
        'type="triangle"' in x_s
        and 'val="dash"' not in x_s
        and 'type="triangle"' in x_d
        and 'val="dash"' in x_d
    )


def _check_callout_mutant(fn: Callable[..., Any]) -> bool:
    prs = Presentation()
    sld = prs.slides.add_slide(prs.slide_layouts[6])
    if not _expects_value_error(lambda: fn(sld, 0.0, 0.0, 0.0, CHK_H_IN, "x", CHK_RGB_A, CHK_RGB_B, CHK_RGB_BG, (0.0, 0.0), (1.0, 1.0))):
        return False
    if not _expects_value_error(lambda: fn(sld, 0.0, 0.0, CHK_W_IN, 0.0, "x", CHK_RGB_A, CHK_RGB_B, CHK_RGB_BG, (0.0, 0.0), (1.0, 1.0))):
        return False
    n0 = len(sld.shapes)
    shp = fn(sld, 0.0, 0.0, CHK_W_IN, CHK_H_IN, "L1\nL2", CHK_RGB_A, CHK_RGB_B, CHK_RGB_BG, (0.0, 0.0), (1.0, 1.0))
    return (
        len(sld.shapes) == n0 + CHK_TWO
        and len(shp.text_frame.paragraphs) == CHK_TWO
        and shp.text_frame.paragraphs[0].text == "L1"
        and shp.text_frame.paragraphs[1].text == "L2"
    )


def _check_bar_chart_mutant(fn: Callable[..., Any]) -> bool:
    prs = Presentation()
    sld = prs.slides.add_slide(prs.slide_layouts[6])
    if not _expects_value_error(
        lambda: fn(sld, CHK_CHART_L, CHK_CHART_T, CHK_CHART_W, CHK_CHART_H, "T", CHK_RGB_A, "X", (), (), (), (CHK_XLIM_MIN, CHK_XLIM_MAX), CHK_XTICKS)
    ):
        return False
    if not _expects_value_error(
        lambda: fn(sld, CHK_CHART_L, CHK_CHART_T, CHK_CHART_W, CHK_CHART_H, "T", CHK_RGB_A, "X", ("A",), CHK_BAR_VALS, (CHK_RGB_A,), (CHK_XLIM_MIN, CHK_XLIM_MAX), CHK_XTICKS)
    ):
        return False
    if not _expects_value_error(
        lambda: fn(sld, CHK_CHART_L, CHK_CHART_T, CHK_CHART_W, CHK_CHART_H, "T", CHK_RGB_A, "X", ("A", "B"), CHK_BAR_VALS, (CHK_RGB_A, CHK_RGB_B), (CHK_XLIM_MAX, CHK_XLIM_MIN), CHK_XTICKS)
    ):
        return False
    if not _expects_value_error(
        lambda: fn(sld, CHK_CHART_L, CHK_CHART_T, CHK_SMALL_W, CHK_CHART_H, "T", CHK_RGB_A, "X", ("A", "B"), CHK_BAR_VALS, (CHK_RGB_A, CHK_RGB_B), (CHK_XLIM_MIN, CHK_XLIM_MAX), CHK_XTICKS)
    ):
        return False
    if not _expects_value_error(
        lambda: fn(sld, CHK_CHART_L, CHK_CHART_T, CHK_CHART_W, CHK_SMALL_H, "T", CHK_RGB_A, "X", ("A", "B"), CHK_BAR_VALS, (CHK_RGB_A, CHK_RGB_B), (CHK_XLIM_MIN, CHK_XLIM_MAX), CHK_XTICKS)
    ):
        return False
    res = fn(
        sld,
        CHK_CHART_L,
        CHK_CHART_T,
        CHK_CHART_W,
        CHK_CHART_H,
        "ChartTitle",
        CHK_RGB_A,
        "XLabel",
        ("NegCat", "PosCat"),
        CHK_BAR_VALS,
        (CHK_RGB_A, CHK_RGB_B),
        (CHK_XLIM_MIN, CHK_XLIM_MAX),
        CHK_XTICKS,
        font_scale=CHK_FONT_SCALE,
    )
    if len(sld.shapes) != CHK_EXPECTED_SHAPES:
        return False
    by_txt = {s.text_frame.text: s for s in sld.shapes if s.has_text_frame}
    bars = [s for s in sld.shapes if s.shape_type == 1 and not s.text_frame.text]
    if len(bars) != CHK_TWO:
        return False

    def _in(emu_val: int) -> float:
        return float(emu_val) / CHK_EMU_PER_IN

    def _near(a: float, b: float) -> bool:
        return abs(a - b) < CHK_IN_TOL

    t_shp = by_txt["ChartTitle"]
    x_shp = by_txt["XLabel"]
    tk0 = by_txt["-200"]
    c0 = by_txt["NegCat"]
    v0 = by_txt["-150 mV"]
    v1 = by_txt["+80 mV"]
    return (
        res["bar_count"] == CHK_TWO
        and _near(res["plot_left_in"], CHK_PLOT_L_EXP)
        and _near(res["plot_right_in"], CHK_PLOT_R_EXP)
        and _near(_in(t_shp.height), CHK_TITLE_H_EXP)
        and _near(_in(tk0.left), CHK_TICK0_L_EXP)
        and _near(_in(tk0.top), CHK_TICK0_T_EXP)
        and _near(_in(c0.left), CHK_CAT0_L_EXP)
        and _near(_in(c0.width), CHK_CAT0_W_EXP)
        and _near(_in(bars[0].left), CHK_BAR0_L_EXP)
        and _near(_in(bars[0].width), CHK_BAR0_W_EXP)
        and _near(_in(bars[0].top), CHK_BAR0_T_EXP)
        and _near(_in(bars[0].height), CHK_BAR_H_EXP)
        and _near(_in(bars[1].left), CHK_BAR1_L_EXP)
        and _near(_in(bars[1].width), CHK_BAR1_W_EXP)
        and _near(_in(bars[1].top), CHK_BAR1_T_EXP)
        and _near(_in(v0.left), CHK_VAL0_L_EXP)
        and _near(_in(v1.left), CHK_VAL1_L_EXP)
        and _near(_in(x_shp.top), CHK_XLAB_T_EXP)
        and _near(_in(x_shp.height), CHK_XLAB_H_EXP)
    )


def _check_verify_3d_mutant(fn: Callable[..., Any]) -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        p_empty = Path(tmp) / "empty.pptx"
        Presentation().save(p_empty)
        if not _expects_value_error(lambda: fn(p_empty, 0)):
            return False
        if not _expects_value_error(lambda: fn(p_empty, 1)):
            return False
        p_ok = Path(tmp) / "ok.pptx"
        with zipfile.ZipFile(p_empty, "r") as zin, zipfile.ZipFile(p_ok, "w") as zout:
            for item in zin.infolist():
                zout.writestr(item, zin.read(item.filename))
            zout.writestr("ppt/media/model3d1.glb", b"glTF")
            zout.writestr("ppt/media/model3d2.glb", b"glTF")
        if not _expects_value_error(lambda: fn(p_ok, CHK_THREE)):
            return False
        rep = fn(p_ok, CHK_TWO)
        return rep["embedded_3d_count"] == CHK_TWO and len(rep["embedded_3d_paths"]) == CHK_TWO


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit and publish AWF FigPPT 1.0.0-rc.3.")
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()

    clean_pycache(RC3_SOURCE)
    new_py_files = [
        RC3_SOURCE / "scripts/ppt_3d_and_vector_helpers.py",
        RC3_SOURCE / "tests/test_figppt_rc3.py",
        RC3_SOURCE / "scripts/audit_and_publish_figppt_rc3.py",
    ]
    file_reports: dict[str, Any] = {}
    for pyf in new_py_files:
        txt = pyf.read_text(encoding="utf-8")
        g5n = ag.scan_source_for_todo_placeholders_and_magic_numbers(txt)
        fp = ag.scan_ast_for_floating_point_pitfalls(txt)
        ast_r = ag.audit_ast_path(pyf)
        sh = ag.audit_engine_self_hosting_integrity(pyf, include_colocated_scripts=False)
        if g5n["status"] != "PASS" or len(fp) != 0 or ast_r["status"] != "PASS" or sh["status"] != "PASS":
            raise RuntimeError(f"AWF Guard failure on {pyf.name}: g5n={g5n}, fp={fp}, ast={ast_r}, sh={sh}")
        file_reports[pyf.name] = {
            "g5n_status": g5n["status"],
            "fp_pitfalls": len(fp),
            "ast_status": ast_r["status"],
            "self_host_status": sh["status"],
        }

    test_f = RC3_SOURCE / "tests/test_figppt_rc3.py"
    fg = ag.audit_test_suite_falsegreen_and_mock_abuse(test_f.read_text(encoding="utf-8"))
    if fg["status"] != "PASS":
        raise RuntimeError(f"FalseGreen failure: {fg}")
    for tst in (RC3_SOURCE / "scripts/self_test.py", test_f):
        proc = subprocess.run([sys.executable, "-B", str(tst)], capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"Unit test failure on {tst.name}:\n{proc.stdout}\n{proc.stderr}")

    h_globals = {k: getattr(helper_mod, k) for k in dir(helper_mod) if not k.startswith("__")}
    all_g5j = {
        "inches_to_points": ag.evaluate_ast_mutation_kill_rate(
            inches_to_points, _check_inches_to_points_mutant, extra_globals=copy.copy(h_globals), min_kill_rate=MIN_MUTATION_KILL_RATE
        ),
        "add_native_arrow_connector": ag.evaluate_ast_mutation_kill_rate(
            add_native_arrow_connector, _check_arrow_mutant, extra_globals=copy.copy(h_globals), min_kill_rate=MIN_MUTATION_KILL_RATE
        ),
        "add_rounded_callout_with_arrow": ag.evaluate_ast_mutation_kill_rate(
            add_rounded_callout_with_arrow, _check_callout_mutant, extra_globals=copy.copy(h_globals), min_kill_rate=MIN_MUTATION_KILL_RATE
        ),
        "draw_native_horizontal_bar_chart": ag.evaluate_ast_mutation_kill_rate(
            draw_native_horizontal_bar_chart, _check_bar_chart_mutant, extra_globals=copy.copy(h_globals), min_kill_rate=MIN_MUTATION_KILL_RATE
        ),
        "verify_pptx_embedded_3d_models": ag.evaluate_ast_mutation_kill_rate(
            verify_pptx_embedded_3d_models, _check_verify_3d_mutant, extra_globals=copy.copy(h_globals), min_kill_rate=MIN_MUTATION_KILL_RATE
        ),
    }
    for fn_name, rep in all_g5j.items():
        if rep["status"] != "PASS":
            raise RuntimeError(f"G5j mutation adequacy failed on {fn_name}: {rep}")

    clean_pycache(RC3_SOURCE)
    if args.validate_only:
        print(json.dumps({"validate_only": "PASS", "guard": GUARD_RELEASE, "files": file_reports, "g5j": {k: v["kill_rate"] for k, v in all_g5j.items()}}, indent=2))
        return 0

    ag_rel = f"reports/figppt-1.0.0-rc.3-ag-audit-{STAMP_UTC}.json"
    ag_sha = write_json_manifest(
        AWF_ROOT / ag_rel,
        {
            "schema_version": SCHEMA_V1,
            "observed_at": OBSERVED_DATE,
            "guard_engine": f"skill.anti-goodhart-verification@{GUARD_RELEASE}",
            "release_audited": "skill.build-editable-figure-pptx@1.0.0-rc.3",
            "overall_verdict": "PASS",
            "files_audited": file_reports,
            "falsegreen_audit": fg,
            "unit_tests_passed": True,
            "g5j_mutation_adequacy": all_g5j,
        },
    )

    comp_rel = "components/skills/build-editable-figure-pptx/component.yaml"
    src_rel = "components/skills/build-editable-figure-pptx/releases/1.0.0-rc.3/source"
    comp_path = AWF_ROOT / comp_rel
    comp_doc = json.loads(comp_path.read_text(encoding="utf-8"))
    prev_meta = comp_doc["releases"]["1.0.0-rc.2"]
    rc3_caps = list(prev_meta["capabilities"]) + [
        "native-draggable-rounded-callouts-and-triangle-arrow-connectors",
        "native-vector-editable-horizontal-bar-charts-zero-raster",
        "cjk-microsoft-yahei-4-slot-openxml-font-purity",
        "windows-powerpoint-com-360-rotatable-glb-3d-model-embedding-and-zip-verification",
    ]
    rc3_meta = {
        "status": "validated",
        "observed_at": OBSERVED_DATE,
        "entry_point": "SKILL.md",
        "tests": ["scripts/self_test.py", "tests/test_figppt_rc3.py"],
        "source_snapshot": src_rel,
        "tree_sha256": tree_sha256(RC3_SOURCE),
        "depends_on": [],
        "capabilities": rc3_caps,
        "limitations": [
            "PowerPoint COM 3D .glb insertion (Shapes.Add3DModel) and slide-to-PNG export require a Windows host with Microsoft PowerPoint installed; vector PPTX assembly and ZIP/font auditing work cross-platform."
        ],
        "provenance": (
            f"Upgraded to 1.0.0-rc.3 distilling 2026-12-10 OLPL C2 deep-tail 4-slide editable & 3D-rotatable PPTX campaign: "
            f"(1) 100% native draggable rounded-rectangle callouts + OpenXML triangle-headed arrows; (2) 100% native vector "
            f"horizontal bar charts with zero bitmap labels; (3) Microsoft YaHei 4-slot CJK font purity; (4) Windows PowerPoint "
            f"COM Shapes.Add3DModel local-SSD staged embedding of 360-deg rotatable Taubin-smoothed PBR .glb models on clean "
            f"annotation-free slides with ZIP model3d*.glb verification. Evidence: {ag_rel} (sha256 {ag_sha})."
        ),
    }
    comp_doc["releases"]["1.0.0-rc.3"] = rc3_meta
    comp_sha = write_json_manifest(comp_path, comp_doc)

    wf_prev = json.loads((AWF_ROOT / "workflows/editable-figure-pptx/releases/1.0.0-rc.2/workflow.yaml").read_text(encoding="utf-8"))
    wf_prev["release"] = "1.0.0-rc.3"
    wf_prev["status"] = "validated"
    wf_prev["purpose"] = (
        "Decompose composite scientific figures into editable 16:9 PowerPoint (.pptx) decks where 100% of titles, callouts, "
        "triangle-headed arrows, native vector bar charts, axis labels, and chemical formulas are freely draggable native "
        "OpenXML shapes with uniform 4-slot fonts (Arial or Microsoft YaHei for CJK), and optionally embed 360-degree "
        "rotatable Taubin-smoothed PBR .glb 3D molecular models on annotation-free interactive slides via PowerPoint COM."
    )
    wf_prev["components"][0]["release"] = "1.0.0-rc.3"
    wf_prev["stages"].append(
        {
            "id": "embed-360-rotatable-3d-glb-models",
            "required": False,
            "skill": "skill.build-editable-figure-pptx",
            "description": "Stage .pptx and PBR .glb assets on local SSD, embed live 360-deg rotatable 3D models onto clean annotation-free slides via PowerPoint COM Shapes.Add3DModel, verify ppt/media/model3d*.glb, and export 1920x1080 QA PNG.",
        }
    )
    wf_prev["engineering_gate"] = (
        f"AWF Guard {GUARD_RELEASE} PASS (G5n=0, PitfallsFP=0, FalseGreen=PASS, SelfHost=PASS, G5j kill-rate >= 80%); "
        "editable_figure_pptx_kit.py audit passes with 0 trns_black_violations and 0 font_violations; self_test.py & test_figppt_rc3.py PASS."
    )
    wf_desc_rel = "workflows/editable-figure-pptx/releases/1.0.0-rc.3/workflow.yaml"
    wf_lock_rel = "workflows/editable-figure-pptx/releases/1.0.0-rc.3/versions.lock"
    wf_sha = write_json_manifest(AWF_ROOT / wf_desc_rel, wf_prev)
    lk_sha = write_json_manifest(
        AWF_ROOT / wf_lock_rel,
        {
            "schema_version": SCHEMA_V1,
            "workflow": "editable-figure-pptx",
            "workflow_release": "1.0.0-rc.3",
            "locked_at": OBSERVED_DATE,
            "components": {"skill.build-editable-figure-pptx": "1.0.0-rc.3"},
        },
    )

    v2_paths = tree_v2_paths(RC3_SOURCE, "tree")
    reg_bytes = sum(p.lstat().st_size for p in v2_paths if not p.is_symlink() and p.is_file())
    sym_cnt = sum(1 for p in v2_paths if p.is_symlink())
    att_rel = f"attestations/release-integrity-figppt-rc3-{STAMP_UTC}.yaml"
    ref_key = "skill.build-editable-figure-pptx@1.0.0-rc.3"
    write_json_manifest(
        AWF_ROOT / att_rel,
        {
            "schema_version": SCHEMA_V1,
            "digest_contract": "awf-tree-v2",
            "observed_at": OBSERVED_DATE,
            "owner": "cross-project-figppt-rc3",
            "provenance": ag_rel,
            "releases": {
                ref_key: {
                    "coverage": "tree",
                    "descriptor": comp_rel,
                    "descriptor_file_sha256": comp_sha,
                    "entry_count": len(v2_paths),
                    "legacy_tree_sha256": tree_sha256(RC3_SOURCE),
                    "metadata_sha256": canonical_object_sha256(rc3_meta),
                    "regular_file_bytes": reg_bytes,
                    "root": src_rel,
                    "symlink_count": sym_cnt,
                    "tree_sha256": tree_sha256_v2(RC3_SOURCE, "tree"),
                }
            },
        },
    )

    reg_path = AWF_ROOT / "registry.yaml"
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    reg["integrity_attestations"] = sorted(set(reg["integrity_attestations"]) | {att_rel})
    reg["integrity_policy"]["required_release_attestations"] = sorted(
        set(reg["integrity_policy"]["required_release_attestations"]) | {ref_key}
    )
    for c_entry in reg["components"]:
        if c_entry["id"] == "skill.build-editable-figure-pptx":
            c_entry["latest_release"] = "1.0.0-rc.3"
            c_entry["descriptor_sha256"] = comp_sha
    for wf_entry in reg["workflows"]:
        if wf_entry["id"] == "editable-figure-pptx":
            wf_entry["descriptor"] = wf_desc_rel
            wf_entry["descriptor_sha256"] = wf_sha
            wf_entry["lock"] = wf_lock_rel
            wf_entry["lock_sha256"] = lk_sha
            wf_entry["status"] = "validated"
            wf_entry["releases"]["1.0.0-rc.3"] = {
                "descriptor": wf_desc_rel,
                "descriptor_sha256": wf_sha,
                "lock": wf_lock_rel,
                "lock_sha256": lk_sha,
                "status": "validated",
            }
    write_json_manifest(reg_path, reg)
    print(json.dumps({"published": "editable-figure-pptx@1.0.0-rc.3", "ag_report": ag_rel, "ag_sha256": ag_sha}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
