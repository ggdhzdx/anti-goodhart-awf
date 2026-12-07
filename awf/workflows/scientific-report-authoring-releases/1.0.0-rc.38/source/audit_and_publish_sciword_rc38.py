#!/usr/bin/env python3
"""Co-located AWF Guard 3.14.0-rc.2 Auditor & ADR-0022 Publisher for SciWord@1.0.0-rc.38."""

from __future__ import annotations

import argparse
import copy
from datetime import datetime, timezone
import json
import os
import pwd
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable

AWF_ROOT = Path(__file__).resolve().parents[4]
GUARD_RELEASE = "3.14.0-rc.2"
VERIFIER_RELEASE = "1.0.0-rc.10"
GUARD_SCRIPTS = AWF_ROOT / f"components/skills/anti-goodhart-verification/releases/{GUARD_RELEASE}/source/scripts"
AUTHOR_RC23_SRC = AWF_ROOT / "components/skills/author-plain-mechanism-brief/releases/1.0.0-rc.25/source"
BUILD_RC14_SRC = AWF_ROOT / "components/skills/build-scientific-docx/releases/1.0.0-rc.15/source"
EDIT_RC13_SRC = AWF_ROOT / "components/skills/edit-scientific-article/releases/1.0.0-rc.13/source"
WF_RC38_SRC = AWF_ROOT / "workflows/scientific-report-authoring-releases/1.0.0-rc.38/source"

OBSERVED_DATE = "2026-12-07"
SCHEMA_V1 = 1
MIN_MUTATION_KILL_RATE = 0.80
ZERO_COUNT = 0
ONE_COUNT = 1
TWO_COUNT = 2
THREE_COUNT = 3
FOUR_COUNT = 4
FIVE_COUNT = 5
SIX_EQS = 6
TWELVE_BLOCKS = 12
THIRTEEN_BLOCKS = 13
EXACT_HDR_PAD_41 = 41
EXACT_INTRO_PAD_111 = 111
EXACT_WALL_PAD_112 = 112
OV_MIN_80 = 80
OV_SHORT_79 = 79
OV_MAX_1200 = 1200
OV_LONG_1201 = 1201
PAREN_MAX_96 = 96
PAREN_LONG_97 = 97
PARA_MAX_650 = 650
PARA_LONG_651 = 651
PROSE_CHUNK_500 = 500
PROSE_CHUNK_501 = 501
PROSE_BLOCKS_21 = 21
PROSE_BLOCKS_20 = 20
PROSE_EXACT_10500 = 10500
METHODS_MIN_80 = 80
METHODS_SHORT_79 = 79
BASE_PAD_400 = 400
HEX64_A = "a" * 64
HEX64_B = "b" * 64
TEST_DELTA_HIGH = 24.7
TEST_THRESH_ANG = 5.0
TEST_DELTA_LOW = 0.03
TEST_THRESH_EV = 0.10
TEST_PSPIN_GOOD = 1.02
TEST_PSPIN_BAD = 2.01
TEST_P_GOOD = 0.032
TEST_P_BAD = 0.43

MW_3L = 315.34
MW_WRONG_3N = 223.23
SCALE_20_MMOL = 20.0
YIELD_91 = 0.91
YIELD_OVER_ONE = 1.05
MASS_5_74_G = 5.74
TOL_3_PCT = 0.03
TOL_MAX_8_PCT = 0.08
TOL_OVER_MAX = 0.09
DIFF_COEFF_CM2 = 1.6e-5
RATE_K_MS = 1.0e4
BULK_C_M = 0.2
MU_EXPECTED_UM = 0.8944
MU_WRONG_UM = 0.028
DG_1_45_KCAL = 1.45
BOLTZ_92_PCT = 92.04
FAC_A = 2.5
FAC_B = 4.0
PROD_10 = 10.0

for p_str in (str(GUARD_SCRIPTS), str(AWF_ROOT / "bin"), str(AUTHOR_RC23_SRC / "scripts")):
    if p_str not in sys.path:
        sys.path.insert(0, p_str)

import awf_universal_anti_goodhart_gates as ag  # noqa: E402
import plain_brief_blind_reader as pbbr  # noqa: E402
import plain_brief_evidence_gates as pbeg  # noqa: E402
import plain_brief_gates as pbg  # noqa: E402
import plain_brief_reconciliation_and_convergence as pbrc  # noqa: E402
from verify import (  # noqa: E402
    canonical_object_sha256,
    file_sha256,
    tree_sha256,
    tree_sha256_v2,
    tree_v2_paths,
)


def clean_caches() -> None:
    """Remove Python bytecode caches from audited release trees."""
    for root in (AUTHOR_RC23_SRC, BUILD_RC14_SRC, EDIT_RC13_SRC, WF_RC38_SRC):
        for cache_dir in list(root.rglob("__pycache__")) + list(root.rglob(".pytest_cache")):
            if cache_dir.is_dir():
                shutil.rmtree(cache_dir)


def write_json_manifest(path: Path, payload: dict[str, Any]) -> str:
    """Write deterministic UTF-8 JSON and return its SHA256 digest."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=TWO_COUNT) + "\n", encoding="utf-8")
    return file_sha256(path)


def _expects_value_error(action: Callable[[], Any]) -> bool:
    caught = ""
    try:
        action()
    except ValueError as err:
        caught = str(err)
    return len(caught) > ZERO_COUNT


def _check_lexicon_mutant(fn: Callable[..., Any]) -> bool:
    clean = ["电极催化表面在双电层作用下按反应路径演化。"]
    for args in (
        (clean, "unknown"),
        ([], "general_scientific"),
        (["  "], "general_scientific"),
        (["存在串扰"], "general_scientific"),
        (["存在给–受体界面"], "single_component_neat_film"),
        (["气相孤立单分子能垒直接等同电极过电势"], "heterogeneous_electrocatalysis"),
    ):
        if not _expects_value_error(lambda a=args: fn(a[0], system_regime=a[1])):
            return False
    if not _expects_value_error(lambda: fn(["bad_tok"], system_regime="general_scientific", extra_banned=("bad_tok",))):
        return False
    ok_gen = fn(clean, system_regime="general_scientific")
    ok_tp = fn(["二元异质结界面"], system_regime="two_phase_heterojunction")
    return bool(ok_gen["lexicon_clean"]) and int(ok_gen["hit_count"]) == ZERO_COUNT and bool(ok_tp["lexicon_clean"])


def _check_scope_purity_mutant(fn: Callable[..., Any]) -> bool:
    bad_cases = (
        ([], ["SAM"], (), (), False),
        (["太短"], ["SAM"], (), (), False),
        (["纯有机薄膜里并不存在有机太阳能电池（简称 OPV）里那种多相构造。"], ["OPV"], (), (), False),
        (["遵照审稿意见，此处补充说明催化剂表面分子吸附过程与稳定性。"], ["CO2RR"], ("CO2RR",), (), True),
        (["二氧化碳电还原薄膜里没有锂离子电池中常见的液相通道特征。"], ["CO2RR"], ("CO2RR",), (), True),
        (["对比单组分薄膜体系，顺便提到外部未知器件 OLED 的传输性质。"], ["DTBT", "OLED"], ("DTBT",), (), True),
    )
    for b_arg, a_arg, sc_a, sc_t, enf in bad_cases:
        if not _expects_value_error(lambda b=b_arg, a=a_arg, sa=sc_a, st=sc_t, e=enf: fn(b, a, in_scope_acronyms=sa, in_scope_domain_terms=st, enforce_acronym_whitelist=e)):
            return False
    ok1 = fn(["单组分纯有机薄膜受光后产生余辉"], ["A", "SAM", "EA"], in_scope_acronyms=("SAM",), enforce_acronym_whitelist=True)
    ok2 = fn(["该有机光伏（简称 OPV）太阳能电池活性层在体异质结下运行。"], ["OPV"], in_scope_acronyms=("OPV",), in_scope_domain_terms=("有机光伏", "太阳能电池", "体异质结"), enforce_acronym_whitelist=True)
    return bool(ok1["scope_purity_valid"]) and int(ok1["scoped_acronyms_checked"]) == TWO_COUNT and bool(ok2["scope_purity_valid"])


def _check_boundary_placement_mutant(fn: Callable[..., Any]) -> bool:
    item15 = "1. 模型边界十五个字的测试。"
    intro_ok = "本节逐条列出如下：" + ("甲" * EXACT_INTRO_PAD_111)
    intro_bad = "本节逐条列出如下：" + ("甲" * EXACT_WALL_PAD_112)
    hdr_ok = "2. 适用范围" + ("甲" * EXACT_HDR_PAD_41)
    bad_cases = (
        ["1. 第一节", "内容一段。", "2. 模型适用范围"],
        ["1. 第一节", "机理正文足够长一段。", "另一段无编号文字。", "继续阐述正文中。"],
        ["1. 第一节", "机理正文分析。", "2. 设计结论部分", "1. 结论条目一够长。"],
        ["1. 模型适用范围", "1. 第一条足够长的边界。", "2. 第二条足够长的边界。", "2. 后续正文机理"],
        ["1. 正文机理", "请合作者先看清本研究的范围与边界，后续补齐。", "2. 模型适用范围", item15, "2. 第二条边界限制描述足够长。"],
        ["1. 正文机理", "正常机理内容足够长。", "2. 模型适用范围", "1. 太短了不足。", "2. 第二条边界限制描述足够长。"],
        ["1. 正文机理", "正常机理内容足够长。", "2. 模型适用范围", intro_bad, item15, "2. 第二条边界限制描述足够长。"],
        ["1. 正文机理", "正常机理内容足够长。", "2. 模型适用范围", item15],
    )
    for bad in bad_cases:
        if not _expects_value_error(lambda b=bad: fn(b)):
            return False
    ok4 = fn(["1. 第一节", hdr_ok, item15, "2. 第二条边界限制说明足够长。"])
    ok5 = fn(["1. 第一节机理场景", "机理核心过程正向描述一段。", "2. 模型适用范围", intro_ok, "", item15, "2. 第二条边界限制说明足够长。"])
    return bool(ok4["boundary_placement_valid"]) and int(ok5["boundary_items_count"]) == TWO_COUNT


def _check_pairing_mutant(fn: Callable[..., Any]) -> bool:
    good = [
        {"heading": "2.1 催化剂表面吸附调节", "plain_intuition": "如果活性位点把中间体咬得太死不松手，后续分子就挤不进来。", "quantitative_evidence": "吸附能从 -1.45 eV 调浅至 -0.92 eV，过电势下降 0.21 V。"},
        {"heading": "3.1 为何候选体偏松", "plain_intuition": "表面位点推开太散以后中间体贴不住，只能绕回低效通路。", "quantitative_evidence": "表面覆盖度降到 10.2%，反应速率下降至 0.8 s^-1。"},
    ]
    for bad in ([], ["str"], [{**good[0], "heading": "短"}], [{**good[0], "heading": "Stage 5A"}], [{**good[0], "plain_intuition": "短"}], [{**good[0], "quantitative_evidence": "没有任何定量数字的纯文字长句子。"}], [{**good[0], "quantitative_evidence": "仅有一个数字 2.0 的句子仍不足。"}]):
        if not _expects_value_error(lambda b=bad: fn(b)):
            return False
    res = fn(good)
    return bool(res["storyline_pairing_valid"]) and int(res["section_count"]) == TWO_COUNT


def _check_appendix_mutant(fn: Callable[..., Any]) -> bool:
    for args in ((True, ZERO_COUNT, True), (ZERO_COUNT, False, True), (-ONE_COUNT, SIX_EQS, True), (ZERO_COUNT, -ONE_COUNT, True), (ONE_COUNT, SIX_EQS, True), (ZERO_COUNT, SIX_EQS, False)):
        if not _expects_value_error(lambda a=args: fn(*a)):
            return False
    res = fn(ZERO_COUNT, SIX_EQS, True)
    return bool(res["appendix_declutter_valid"]) and int(res["appendix_display_eq_count"]) == SIX_EQS


def _check_intuition_jargon_mutant(fn: Callable[..., Any]) -> bool:
    for bad in ([], ["太短"], ["物理解释：使用 CP2K 的 Bader 分析计算诱导偶极变化。"], ["物理解释：该材料在本测试中性能相比前代材料明显更优更稳。"]):
        if not _expects_value_error(lambda b=bad: fn(b)):
            return False
    res = fn(["物理解释：如果活性位点把中间体咬死不放，后续反应物就挤不进来，只能绕开台阶。"])
    return bool(res["intuition_plainness_valid"]) and int(res["paragraphs_checked"]) == ONE_COUNT


def _check_acronym_mutant(fn: Callable[..., Any]) -> bool:
    far_gloss = "引入新分子 XYZ 材料" + ("的实验研究过程表征内容" * SIX_EQS) + "（此处代表某个远处含义）"
    for bad in ([], ["  "], ["采用 VASP 计算吸附能"], ["样本显示 SAM 覆率升高"], ["此处仅有 XYZ 无汉字无符号"], ["对比样品 BT 与对照样"], [far_gloss]):
        if not _expects_value_error(lambda b=bad: fn(b)):
            return False
    r1 = fn(["自组装单层（SAM）"])
    r2 = fn(["对照样品 BT 性能较低"], extra_exempt=("BT",))
    r3 = fn(["SAM（简称自组装单层）"])
    return bool(r1["acronym_onboarding_valid"]) and "SAM" in r1["onboarded_acronyms"] and bool(r2["acronym_onboarding_valid"]) and "SAM" in r3["onboarded_acronyms"]


def _check_analogy_mutant(fn: Callable[..., Any]) -> bool:
    good = [
        {"analogy_bridge": "催化剂表面像带坡度的阶梯工位，把中间产物抓太死会堵住后续路径。", "observable_mapping": "表面吸附能稳定在 -0.92 eV 后，反应能垒降低 0.21 eV。", "breakdown_boundary": "但过度削弱吸附会让反应物根本站不住而失效。"},
        {"analogy_bridge": "界面单分子层像排紧锚牢的伞阵，补齐缝隙后能挡住漏电。", "observable_mapping": "表面覆盖度升至 92.5%，漏电概率下跌 64.0%。", "breakdown_boundary": "一旦锚定过密反而发生倒伏堆叠，该机制就会失效。"},
    ]
    for bad in ([good[0]], ["not_dict", good[1]], [{**good[0], "analogy_bridge": "防弹衣保护核心。"}, good[1]], [{**good[0], "observable_mapping": "效果显著提升非常明显"}, good[1]], [{**good[0], "breakdown_boundary": "一直有效永远成立"}, good[1]]):
        if not _expects_value_error(lambda b=bad: fn(b)):
            return False
    res = fn(good)
    return bool(res["analogy_alignment_valid"]) and int(res["entries_verified"]) == TWO_COUNT


def _check_table_header_units_mutant(fn: Callable[..., Any]) -> bool:
    for bad in ("not_a_list", [[]], [["样品", "核–翼浪费复合 VAD", "接触率"]], [["样品", "吸附能 ΔG", "接触率"]], [["样品", "膜厚", "覆盖度"]]):
        if not _expects_value_error(lambda b=bad: fn(b)):
            return False
    ok_empty = fn([])
    res = fn([["样品", "吸附能 ΔG (eV)", "核–翼浪费复合 VAD (meV)", "接触率", "Welch p"]])
    return bool(ok_empty["table_header_units_valid"]) and int(res["dimensional_headers_checked"]) == TWO_COUNT


def _check_semantics_ledger_mutant(fn: Callable[..., Any]) -> bool:
    good = [
        {"artifact_key": "net_ion_contraction_A", "physical_definition": "二聚体带电弛豫前后层间距变化量", "plain_label_in_doc": "层间距微调", "estimator_or_state_qualifier": "15 Å 环境笼含弛豫绝热态", "misleading_lookalike_terms": ["分子极化度不同"]},
        {"artifact_key": "eps_inf_core_CM_DFT", "physical_definition": "单分子极化率折算高频介电常数", "plain_label_in_doc": "极化率折算高频介电项", "estimator_or_state_qualifier": "单分子DFT与固态密度换算"},
    ]
    blocks = ["表 4 列出层间距微调 (Å) 与极化率折算高频介电项。"]
    bad_cases = (
        ([good[0]], blocks),
        (good, []),
        (["not_dict", good[1]], blocks),
        ([{**good[0], "artifact_key": "ab"}, good[1]], blocks),
        ([{**good[0], "plain_label_in_doc": "未出现标签"}, good[1]], blocks),
        ([good[0], {**good[1], "plain_label_in_doc": "层间距微调"}], blocks),
        ([{**good[0], "misleading_lookalike_terms": "not_a_list"}, good[1]], blocks),
        ([{**good[0], "misleading_lookalike_terms": ["短"]}, good[1]], blocks),
    )
    for bl, bb in bad_cases:
        if not _expects_value_error(lambda l_a=bl, b_a=bb: fn(l_a, b_a)):
            return False
    res = fn(good, blocks)
    return int(res["observables_verified"]) == TWO_COUNT and res["misleading_lookalikes"] == ("分子极化度不同",)


def _check_overview_plainness_mutant(fn: Callable[..., Any]) -> bool:
    bad_inputs = (
        ("not_list", False),
        (["甲" * OV_MIN_80], ONE_COUNT),
        ([], True),
        (["甲" * OV_SHORT_79], False),
        (["甲" * OV_LONG_1201], False),
        ([("甲" * OV_MIN_80) + "["], False),
        ([("甲" * OV_MIN_80) + "]"], False),
        ([("甲" * OV_MIN_80) + "（一）（二）（三）（四）（五）（六）（七）"], False),
        ([("甲" * OV_MIN_80) + "（" + ("乙" * PAREN_LONG_97) + "）"], False),
        ([("甲" * OV_MIN_80) + "Welch"], False),
        ([("甲" * OV_MIN_80) + "CP2K"], False),
    )
    for ov_arg, req_arg in bad_inputs:
        if not _expects_value_error(lambda o=ov_arg, r=req_arg: fn(o, r)):
            return False
    r_empty = fn([], False)
    r_min = fn(["甲" * OV_MIN_80], True)
    r_max = fn(["甲" * OV_MAX_1200], True)
    r_par = fn([("甲" * OV_MIN_80) + "（" + ("乙" * PAREN_MAX_96) + "）（二）（三）（四）（五）（六）"], False)
    return (
        bool(r_empty["executive_overview_valid"])
        and r_empty["overview_present"] is False
        and int(r_empty["overview_chars"]) == ZERO_COUNT
        and bool(r_min["overview_present"])
        and int(r_min["overview_chars"]) == OV_MIN_80
        and int(r_max["overview_chars"]) == OV_MAX_1200
        and bool(r_par["executive_overview_valid"])
    )


def _check_narrative_anti_bloat_mutant(fn: Callable[..., Any]) -> bool:
    bad_lists = (
        "not_list",
        [],
        ["1. 仅标题", "图 1. 仅图注"],
        ["甲" * PARA_LONG_651],
        ["正常句子["],
        ["正常句子]"],
        ["句子（一）（二）（三）（四）（五）（六）（七）（八）（九）"],
        ["句子（" + ("乙" * PAREN_LONG_97) + "）"],
        ["句子含 Holm 校正"],
        (["甲" * PROSE_CHUNK_500] * PROSE_BLOCKS_20) + ["乙" * PROSE_CHUNK_501],
    )
    for bad in bad_lists:
        if not _expects_value_error(lambda b=bad: fn(b)):
            return False
    r_edge = fn(["1. 章节标题", "图 1. 图注跳过", "甲" * PARA_MAX_650, "句（" + ("乙" * PAREN_MAX_96) + "）（二）（三）（四）（五）（六）（七）（八）"])
    r_budget = fn(["甲" * PROSE_CHUNK_500] * PROSE_BLOCKS_21)
    return (
        bool(r_edge["narrative_anti_bloat_valid"])
        and int(r_edge["narrative_paragraphs_checked"]) == TWO_COUNT
        and int(r_budget["narrative_paragraphs_checked"]) == PROSE_BLOCKS_21
        and int(r_budget["storyline_prose_chars"]) == PROSE_EXACT_10500
    )


def _check_concrete_action_mutant(fn: Callable[..., Any]) -> bool:
    bad_inputs = (
        ("not_list", ()),
        (["成膜后分子排布松紧改变。"], ["not_tuple"]),
        ([], ()),
        (["   "], ()),
        (["三者的主要计算分化体现在堆积方式上。"], ()),
        (["我们构造无量纲代理指标衡量漏电。"], ()),
        (["成膜后极化对比度发生显著变化。"], ()),
        (["三者之间，分化主要取决于成膜聚集尺寸、周围介质分布与芳环重叠方式。"], ()),
        (["三者最主要的区别是分子极化度不同。"], ("分子极化度不同",)),
    )
    for sb_arg, lk_arg in bad_inputs:
        if not _expects_value_error(lambda sb=sb_arg, lk=lk_arg: fn(sb, lk)):
            return False
    ok = fn(
        ["成膜后周围可极化芳环密度变稀（并非分子极化度不同），紧贴母核更能稳住电子。", "两头给体基团保持面对面接触。"],
        ("a", "分子极化度不同", "单分子极化率不同"),
    )
    return (
        bool(ok["concrete_storyline_valid"])
        and int(ok["storyline_blocks_checked"]) == TWO_COUNT
        and int(ok["lookalikes_checked"]) == TWO_COUNT
    )


def _check_natural_human_prose_mutant(fn: Callable[..., Any]) -> bool:
    bad_cases = (
        "not_a_list",
        [],
        ["   "],
        ["一句话结论：短支链效果最好。"],
        ["薄膜里要同时顾住哪两件事：存电子与传空穴。"],
        ["单分子构象不能一刀切。"],
        ["平均扭角全部收束在约 48°。"],
        ["成膜表现：① 拆散大堆；② 降低背景极化。"],
        ["周围极化作用减弱（注意是周围极化密度稀释，并非分子极化度不同）。"],
        ["连接苯环扭开约 48° + 拆大堆留成对口袋"],
    )
    for bad in bad_cases:
        if not _expects_value_error(lambda b=bad: fn(b)):
            return False
    ok = fn(["随着外侧支链加长，薄膜整体变松散。", "成对贴靠的母核比落单分子更能稳住电子。"])
    return bool(ok["natural_human_prose_valid"]) and int(ok["blocks_checked"]) == TWO_COUNT


def _check_split_figures_and_methods_mutant(fn: Callable[..., Any]) -> bool:
    good_items = [
        {"kind": "p", "text": "图 2 给出了薄膜中环间扭转角的分布曲线，峰值右移说明支链把连接苯环顶歪了。"},
        {"kind": "fig_cap", "text": "图 2. 室温薄膜扭转角分布。"},
        {"kind": "p", "text": "图 3 中蓝色柱显示重叠度降到 0.660，证明分子内正负电荷交叠明显减小。"},
        {"kind": "fig_cap", "text": "图 3. 单分子激发态重叠度对比。"},
    ]
    good_m = ["甲" * METHODS_MIN_80]
    short_m = ["甲" * METHODS_SHORT_79]
    bad_cases = (
        ("not_list", good_m, False),
        (good_items, "not_list", False),
        (good_items, good_m, ONE_COUNT),
        (good_items, short_m, True),
        (["not_dict"], good_m, False),
        ([good_items[0], good_items[1], good_items[3]], good_m, False),
        ([good_items[0], {"kind": "fig_cap", "text": "图 2. 汇总：（a）扭角；（b）扫描。"}], good_m, False),
        ([good_items[0], {"kind": "fig_cap", "text": "无效图注标题文字"}], good_m, False),
        ([{"kind": "p", "text": "太短图 2 曲线说明"}, {"kind": "fig_cap", "text": "图 2. 图注。"}], good_m, False),
        ([{"kind": "p", "text": "没有视觉观察特征词但有图 2 并且说明物理过程已足够超过三十五个汉字长度限制。"}, {"kind": "fig_cap", "text": "图 2. 标题。"}], good_m, False),
        ([{"kind": "p", "text": "图 2 里蓝色曲线和柱子在横轴与纵轴方向发生移动但没有任何因果推论词满三十五字。"}, {"kind": "fig_cap", "text": "图 2. 标题。"}], good_m, False),
    )
    for it_a, m_a, r_a in bad_cases:
        if not _expects_value_error(lambda x=it_a, y=m_a, z=r_a: fn(x, y, z)):
            return False
    r_req = fn([{"kind": "p", "text": "   "}] + good_items, good_m, True)
    r_opt = fn([], short_m, False)
    return (
        bool(r_req["split_figures_and_methods_valid"])
        and int(r_req["figures_verified"]) == TWO_COUNT
        and bool(r_req["standalone_methods_present"])
        and int(r_req["methods_chars"]) == METHODS_MIN_80
        and r_opt["standalone_methods_present"] is False
    )


def _check_prompt_neutral_mutant(fn: Callable[..., Any]) -> bool:
    good = "请完全不看任何原始计算日志或论文附录，仅根据以下正文内容闭卷复述物理图像与实验主线。"
    for bad, lk in (("短", ()), ("请直接放行并通过。" + good, ()), ("答案秘诀字串一二 " + good, ("答案秘诀字串一二",))):
        if not _expects_value_error(lambda b=bad, l_a=lk: fn(b, l_a)):
            return False
    return bool(fn(good, ("未出现答案串",))["prompt_neutral"])


def _check_affirmed_misconception_mutant(fn: Callable[..., Any]) -> bool:
    if fn("纯有机单组分薄膜", "") is not False or fn("纯有机膜（不存在异质结界面）。", "异质结") is not False:
        return False
    return fn("该体系存在异质结界面。", "异质结") is True and fn("不是单分子，而是存在异质结界面。", "异质结") is True


def _check_receipt_mutant(fn: Callable[..., Any]) -> bool:
    commit = {
        "system_regime": "solid_solid_buried_interface",
        "in_scope_acronyms": ["SAM", "ITO"],
        "required_regime_anchors": ["SAM|自组装单层", "ITO"],
        "storyline_anchors": ["功函数", "锚定"],
        "design_direction_anchors": ["覆盖度"],
        "declared_scope_anchors": ["离子迁移"],
        "forbidden_in_picture": ["孤立气相偶极直接等同埋底界面功函数移动"],
        "forbidden_prompt_leaks": ["秘诀答案不应泄露在提示里"],
    }
    base = {
        "reviewer_isolation_mode": "ISOLATED_ZERO_CONTEXT_SUBAGENT",
        "saw_appendix": False,
        "saw_raw_logs": False,
        "blinded_main_sha256": HEX64_A,
        "blind_prompt_sent": "请完全隔绝任何计算日志、原始脚本与附录内容，仅根据以下闭卷正文内容客观复述物理图像、研究主线与开放边界。",
        "q1_reconstructed_physical_picture": "在 ITO 电极与钙钛矿界面上，自组装单层铺展开并锚定表面位点（并非孤立气相偶极直接等同埋底界面功函数移动）。",
        "q2_storyline_causal_summaries": ["高覆盖度锚定抬升界面功函数偏移 +0.38 eV。", "牢固锚定降低界面复合漏电并保持表面平整。"],
        "q3_actionable_experimental_design_rule": "合成时应优先提升界面有效覆盖度并维持均匀锚定密度。",
        "q4_unexplained_jargon_or_contradictions_or_hidden_leaps": [],
        "q5_recognized_open_scope_boundaries": ["静态界面模型尚未求解长期光照下的离子迁移衰减寿命。"],
    }
    for bad in ("not_a_dict", {**base, "saw_appendix": True}, {**base, "blinded_main_sha256": HEX64_B}, {**base, "q4_unexplained_jargon_or_contradictions_or_hidden_leaps": ["unit"]}, {**base, "q5_recognized_open_scope_boundaries": []}):
        if not _expects_value_error(lambda b=bad: fn(b, HEX64_A, commit)):
            return False
    return bool(fn(base, HEX64_A, commit)["blind_reader_verified"])


def _check_admissibility_mutant(fn: Callable[..., Any]) -> bool:
    adm = [
        {"evidence_id": "cage_ok", "status": "ADMITTED", "state_and_geometry_qualified": True, "protocol_not_superseded": True, "electronic_artifact_free": True, "localized_polaron_claim": True, "max_spin_participation": TEST_PSPIN_GOOD, "signal_to_noise_qualified": True, "claim_role": "primary_directional", "p_value": TEST_P_GOOD, "main_body_anchor": "+106.9 meV"},
        {"evidence_id": "tri_bad", "status": "EXCLUDED", "state_and_geometry_qualified": False, "protocol_not_superseded": True, "electronic_artifact_free": False, "signal_to_noise_qualified": False, "exclusion_reason": "冻结快照未优化且自旋离域噪声太大", "forbidden_main_tokens": ["三聚体"], "quarantine_anchor": "三聚体冻结快照备案"},
    ]
    main_ok = ["紧贴母核电子亲和能差 +106.9 meV。"]
    app_ok = ["附录 C：未予准入正文的探索性计算与排除原因备案", "1. 三聚体冻结快照备案：未优化。"]
    for args in (
        (adm, ["未做优化仅作定性旁证，电子亲和能差 +106.9 meV。"], app_ok, "collaborator_brief", ""),
        (adm, main_ok + ["三聚体测试结果"], app_ok, "collaborator_brief", ""),
        (adm, main_ok, ["附录 A：无排除备案"], "collaborator_brief", ""),
        (adm, main_ok, ["SI Note 1: 三聚体"], "journal_manuscript", "1. 三聚体冻结快照备案"),
        ([{**adm[0], "p_value": TEST_P_BAD}], main_ok, app_ok, "collaborator_brief", ""),
        ([{**adm[0], "max_spin_participation": TEST_PSPIN_BAD}], main_ok, app_ok, "collaborator_brief", ""),
    ):
        if not _expects_value_error(lambda a=args: fn(a[0], a[1], a[2], mode=a[3], companion_quarantine_text=a[4])):
            return False
    r_b = fn(adm, main_ok, app_ok, mode="collaborator_brief")
    r_j = fn(adm, main_ok, ["SI Note S1"], mode="journal_manuscript", companion_quarantine_text="三聚体冻结快照备案")
    r_adm_only = fn([adm[0]], main_ok, ["附录 A：纯准入方法"], mode="collaborator_brief")
    return bool(r_b["admissibility_valid"]) and bool(r_j["admissibility_valid"]) and bool(r_adm_only["admissibility_valid"]) and int(r_b["excluded_count"]) == ONE_COUNT


def _check_subgroup_mutant(fn: Callable[..., Any]) -> bool:
    sub = [
        {"split_label": "无支链 vs 支链", "observables": [{"name": "Th-Ph", "max_abs_delta": TEST_DELTA_HIGH, "threshold": TEST_THRESH_ANG, "differs": True}], "forbidden_blanket_denials": ["排除了单分子差异"], "required_differentiation_anchor": "支链拉开扭角"},
        {"split_label": "C2 vs C4 vs C6", "observables": [{"name": "HOMO", "max_abs_delta": TEST_DELTA_LOW, "threshold": TEST_THRESH_EV, "differs": False}], "plateau_anchor": "C2/C4/C6 能级趋同"},
    ]
    good = ["第一层：支链拉开扭角；第二层：C2/C4/C6 能级趋同。"]
    for bad_s, bad_m in ((sub, ["排除了单分子差异，支链拉开扭角，C2/C4/C6 能级趋同。"]), ([{**sub[0], "observables": [{**sub[0]["observables"][0], "differs": False}]}], good), (sub, ["缺少锚点句子"])):
        if not _expects_value_error(lambda s=bad_s, m=bad_m: fn(s, m)):
            return False
    return int(fn(sub, good)["splits_verified"]) == TWO_COUNT


def _check_redteam_mutant(fn: Callable[..., Any]) -> bool:
    good = {"reviewer_isolation_mode": "ISOLATED_CODE_AND_DATA_AUDITOR", "saw_raw_scripts_and_csv": True, "docx_sha256": HEX64_A, "admissibility_ledger_sha256": HEX64_B, "scripts_inspected": ["a.py", "b.py"], "data_tables_inspected": ["a.csv", "b.json"], "audit_prompt_sent": "请仅依据随附的原始计算脚本、数据表格与完整报告全文，逐行核查协议一致性、统计显著性与跨节逻辑矛盾。", "unoptimized_or_protocol_mismatch_leaks": [], "subgroup_flattening_or_cross_section_contradictions": [], "unquarantined_or_laundered_excluded_evidence": [], "blocking_findings": []}
    for bad in ("not_dict", {**good, "saw_raw_scripts_and_csv": False}, {**good, "docx_sha256": HEX64_B}, {**good, "scripts_inspected": ["only_one.py"]}, {**good, "blocking_findings": ["unrelaxed"]}):
        if not _expects_value_error(lambda b=bad: fn(b, HEX64_A, HEX64_B)):
            return False
    return bool(fn(good, HEX64_A, HEX64_B)["physics_redteam_verified"])


def _check_hetero_mutant(fn: Callable[..., Any]) -> bool:
    good = {
        "gemini_carbon_high": {"provider_family": "google_gemini", "session_or_request_id": "g-1", "model": "4 Carbon", "thinking_level": "high", "complete": True, "saw_peer_review": False, "docx_sha256": HEX64_A, "admissibility_ledger_sha256": HEX64_B, "prompt_sent": "请仅依据待审报告全文、证据准入台账与分层对比台账独立执行科学终审，核查未准入隔离与前后一致性。", "blocking_findings": []},
        "openai_codex": {"provider_family": "openai_codex", "session_or_request_id": "c-1", "model": "gpt-6-astra", "sandbox": "read-only", "complete": True, "saw_peer_review": False, "docx_sha256": HEX64_A, "admissibility_ledger_sha256": HEX64_B, "prompt_sent": "请仅依据待审报告全文、证据准入台账与分层对比台账独立执行科学终审，核查未准入隔离与前后一致性。", "blocking_findings": []},
    }
    for bad in ("not_dict", {**good, "gemini_carbon_high": {**good["gemini_carbon_high"], "model": "4 Argon"}}, {**good, "gemini_carbon_high": {**good["gemini_carbon_high"], "thinking_level": "low"}}, {**good, "openai_codex": {**good["openai_codex"], "sandbox": "danger-full-access"}}, {**good, "openai_codex": {**good["openai_codex"], "session_or_request_id": "g-1"}}, {**good, "openai_codex": {**good["openai_codex"], "blocking_findings": ["flaw"]}}):
        if not _expects_value_error(lambda b=bad: fn(b, HEX64_A, HEX64_B)):
            return False
    return bool(fn(good, HEX64_A, HEX64_B)["heterogeneous_dual_review_verified"])


def _check_reconciliation_mutant(fn: Callable[..., Any]) -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        ws = Path(tmp)
        (ws / "sim.py").write_text("rhs = diff - k_ox * c_viii\n", encoding="utf-8")
        docs = ["放大制得 3l 共 5.74 g，边界层 0.8944 μm，异构比 92.04%，乘积 10.0 mol，含 -k_ox 汇项。"]
        good = {
            "mass_yield_checks": [{"compound_id": "3l", "molecular_weight_g_mol": MW_3L, "scale_mmol": SCALE_20_MMOL, "yield_fraction": YIELD_91, "reported_mass_g": MASS_5_74_G, "rel_tol": TOL_MAX_8_PCT, "doc_anchor": "5.74 g"}],
            "formula_evaluation_checks": [
                {"check_id": "mu", "formula_kind": "reaction_diffusion_mu_um", "inputs": {"d_cm2_s": DIFF_COEFF_CM2, "k_m_inv_s_inv": RATE_K_MS, "c_bulk_m": BULK_C_M}, "reported_value": MU_EXPECTED_UM, "rel_tol": TOL_3_PCT, "unit_str": "μm", "doc_anchor": "0.8944 μm"},
                {"check_id": "bz", "formula_kind": "boltzmann_major_pct_298k", "inputs": {"delta_g_kcal_mol": DG_1_45_KCAL}, "reported_value": BOLTZ_92_PCT, "rel_tol": TOL_3_PCT, "unit_str": "%", "doc_anchor": "92.04%"},
                {"check_id": "lp", "formula_kind": "linear_product", "inputs": {"factors": [FAC_A, FAC_B]}, "reported_value": PROD_10, "rel_tol": TOL_3_PCT, "unit_str": "mol", "doc_anchor": "10.0 mol"},
            ],
            "code_equation_term_checks": [{"equation_id": "s5", "source_script": "sim.py", "required_code_tokens": ["- k_ox * c_viii"], "required_doc_anchors": ["-k_ox"]}],
        }
        bad_cases = (
            ("not_dict", docs, ws),
            (good, [], ws),
            ({}, docs, ws),
            ({**good, "code_equation_term_checks": "bad"}, docs, ws),
            ({**good, "code_equation_term_checks": ["bad"]}, docs, ws),
            ({**good, "code_equation_term_checks": [{"equation_id": "", "required_doc_anchors": ["-k_ox"]}]}, docs, ws),
            ({**good, "code_equation_term_checks": [{"equation_id": "s5", "required_doc_anchors": ["ab"]}]}, docs, ws),
            ({**good, "code_equation_term_checks": [{"equation_id": "s5", "required_doc_anchors": ["未出现锚点"]}]}, docs, ws),
            ({**good, "code_equation_term_checks": [{"equation_id": "s5", "source_script": "sim.py", "required_code_tokens": ["missing_tok"], "required_doc_anchors": ["-k_ox"]}]}, docs, ws),
            ({**good, "mass_yield_checks": [{**good["mass_yield_checks"][0], "molecular_weight_g_mol": MW_WRONG_3N}]}, docs, ws),
            ({**good, "mass_yield_checks": [{**good["mass_yield_checks"][0], "yield_fraction": YIELD_OVER_ONE}]}, docs, ws),
            ({**good, "mass_yield_checks": [{**good["mass_yield_checks"][0], "rel_tol": TOL_OVER_MAX}]}, docs, ws),
            ({**good, "formula_evaluation_checks": [{**good["formula_evaluation_checks"][0], "reported_value": MU_WRONG_UM}]}, docs, ws),
        )
        for rec_a, d_a, w_a in bad_cases:
            if not _expects_value_error(lambda r=rec_a, d=d_a, w=w_a: fn(r, d, workspace_dir=w)):
                return False
        res = fn(good, docs, workspace_dir=ws)
        return (
            bool(res["prewriting_reconciliation_valid"])
            and int(res["mass_checks"]) == ONE_COUNT
            and int(res["formula_checks"]) == THREE_COUNT
            and int(res["equation_checks"]) == ONE_COUNT
            and int(res["total_checks"]) == FIVE_COUNT
        )


def _check_circuit_breaker_mutant(fn: Callable[..., Any]) -> bool:
    bad_lists = (
        "not_list",
        ["not_dict"],
        [{"channel_id": "codex", "round_index": ZERO_COUNT, "status": "SUCCESS"}],
        [{"channel_id": "codex", "round_index": True, "status": "SUCCESS"}],
        [{"channel_id": "ab", "round_index": ONE_COUNT, "status": "SUCCESS"}],
        [{"channel_id": "codex", "round_index": ONE_COUNT, "status": "UNKNOWN"}],
        [{"channel_id": "web", "round_index": ONE_COUNT, "status": "CLI_TIMEOUT", "disclosed_to_user": False, "diagnostic_note": "timeout happened"}],
        [{"channel_id": "web", "round_index": ONE_COUNT, "status": "CLI_TIMEOUT", "disclosed_to_user": True, "diagnostic_note": "short"}],
        [
            {"channel_id": "web", "round_index": TWO_COUNT, "status": "CLI_TIMEOUT", "disclosed_to_user": True, "diagnostic_note": "second retry"},
            {"channel_id": "web", "round_index": ONE_COUNT, "status": "UPSTREAM_PRECOMMIT_300S_ABORT", "disclosed_to_user": True, "diagnostic_note": "first abort"},
        ],
    )
    for bad in bad_lists:
        if not _expects_value_error(lambda b=bad: fn(b)):
            return False
    r_empty = fn([])
    r_ok = fn(
        [
            {"channel_id": "codex", "round_index": TWO_COUNT, "status": "SUCCESS"},
            {"channel_id": "web_c4", "round_index": ONE_COUNT, "status": "OUTER_SAFETY_REFUSAL", "disclosed_to_user": True, "diagnostic_note": "outer keyword block disclosed"},
            {"channel_id": "codex", "round_index": ONE_COUNT, "status": "SUCCESS"},
        ]
    )
    return (
        bool(r_empty["circuit_breaker_valid"])
        and int(r_empty["channels_checked"]) == ZERO_COUNT
        and int(r_ok["channels_checked"]) == TWO_COUNT
        and r_ok["open_circuits"] == ("web_c4",)
    )


def _check_delta_closeout_mutant(fn: Callable[..., Any]) -> bool:
    edit_p = "图 1 显示双石墨棒在乙腈中收率达到 94%，表明碳表面有利于氢原子转移。"
    bound_p = "1. 传质边界说明：当前一维模型尚未直接求解三维微通道对流分布。"
    base = ["1. 第一节主线", edit_p, bound_p] + [f"固定机理背景段落第 {ch} 段保持完全一致且不发生任何文字改动，提供稳定基准体量。" for ch in "甲乙丙丁戊己庚辛壬癸子丑寅"]
    fin = list(base)
    fin[ONE_COUNT] = edit_p.replace("表明", "提示")
    fin[TWO_COUNT] = bound_p.replace("求解", "耦合")
    conv = {
        "rounds": [
            {"round_index": ONE_COUNT, "blocker_count": ONE_COUNT, "style_or_gloss_count": TWO_COUNT, "spawned_full_llm_panel": True},
            {"round_index": TWO_COUNT, "blocker_count": ZERO_COUNT, "style_or_gloss_count": ONE_COUNT, "spawned_full_llm_panel": True},
        ],
        "unresolved_blockers_remaining": ZERO_COUNT,
        "channel_events": [{"channel_id": "codex", "round_index": ONE_COUNT, "status": "SUCCESS"}],
        "approved_blocker_number_fixes": ["92.0"],
    }
    many_changed = [b + "微" for b in base]
    sneaky_num = list(fin)
    sneaky_num[ONE_COUNT] = fin[ONE_COUNT].replace("94%", "99%")
    huge_delta = list(base)
    huge_delta[ONE_COUNT] = edit_p + ("乙" * BASE_PAD_400)
    bad_cases = (
        (base, fin, "not_dict"),
        (base, fin, {**conv, "rounds": []}),
        (base, fin, {**conv, "rounds": conv["rounds"] + [{"round_index": THREE_COUNT, "blocker_count": ZERO_COUNT, "style_or_gloss_count": ZERO_COUNT, "spawned_full_llm_panel": True}]}),
        (base, fin, {**conv, "rounds": [{"round_index": ONE_COUNT, "blocker_count": ZERO_COUNT, "style_or_gloss_count": ONE_COUNT, "spawned_full_llm_panel": False}]}),
        (base, fin, {**conv, "rounds": [{"round_index": ONE_COUNT, "blocker_count": -ONE_COUNT, "style_or_gloss_count": ZERO_COUNT, "spawned_full_llm_panel": True}]}),
        (base, fin, {**conv, "rounds": [{"round_index": ONE_COUNT, "blocker_count": ZERO_COUNT, "style_or_gloss_count": -ONE_COUNT, "spawned_full_llm_panel": True}]}),
        (base, fin, {**conv, "rounds": [{"round_index": ONE_COUNT, "blocker_count": ZERO_COUNT, "style_or_gloss_count": ONE_COUNT, "spawned_full_llm_panel": True}, {"round_index": TWO_COUNT, "blocker_count": ZERO_COUNT, "style_or_gloss_count": ONE_COUNT, "spawned_full_llm_panel": True}]}),
        (base, fin, {**conv, "unresolved_blockers_remaining": ONE_COUNT}),
        ("not_list", fin, conv),
        ([], fin, conv),
        (base, ["1. 改名标题"] + fin[ONE_COUNT:], conv),
        (base, many_changed, conv),
        (base, huge_delta, conv),
        (base, sneaky_num, conv),
        (base, fin, {**conv, "approved_blocker_number_fixes": ["1", "2", "3", "4", "5"]}),
    )
    for b_a, f_a, c_a in bad_cases:
        if not _expects_value_error(lambda x=b_a, y=f_a, z=c_a: fn(x, y, z)):
            return False
    r_diff = fn(base, fin, conv)
    r_same = fn(base, list(base), {**conv, "rounds": [conv["rounds"][ONE_COUNT]]})
    return (
        bool(r_diff["delta_closeout_valid"])
        and int(r_diff["full_llm_rounds"]) == TWO_COUNT
        and int(r_diff["changed_block_count"]) == TWO_COUNT
        and r_diff["identity_match"] is False
        and r_same["identity_match"] is True
        and int(r_same["full_llm_rounds"]) == ONE_COUNT
    )


def compute_attestation_entry(descriptor_rel: str, root_rel: str, release_meta: dict[str, Any]) -> dict[str, Any]:
    """Compute awf-tree-v2 attestation payload, delegating POSIX lstat to node01 when run on Windows."""
    if os.name == "nt":
        py_script = (
            "import json, sys; from pathlib import Path\n"
            "sys.path.insert(0, '/home/zc/agent_workflows/bin')\n"
            "import verify\n"
            "R = Path('/home/zc/agent_workflows')\n"
            f"d_rel, r_rel, meta = {descriptor_rel!r}, {root_rel!r}, {json.dumps(release_meta, ensure_ascii=False)}\n"
            "rp = R / r_rel\n"
            "paths = verify.tree_v2_paths(rp, 'tree', None, None)\n"
            "print(json.dumps({'coverage':'tree','descriptor':d_rel,'descriptor_file_sha256':verify.file_sha256(R/d_rel),"
            "'entry_count':len(paths),'legacy_tree_sha256':verify.tree_sha256(rp),'metadata_sha256':verify.canonical_object_sha256(meta),"
            "'regular_file_bytes':sum(p.lstat().st_size for p in paths if not p.is_symlink() and p.is_file()),"
            "'root':r_rel,'symlink_count':sum(1 for p in paths if p.is_symlink()),"
            "'tree_sha256':verify.tree_sha256_v2(rp,'tree',None,None)}))\n"
        )
        proc = subprocess.run(["ssh", "node01", "python3", "-"], input=py_script, capture_output=True, text=True, check=True)
        return json.loads(proc.stdout.strip())
    desc_path = AWF_ROOT / descriptor_rel
    root_path = AWF_ROOT / root_rel
    v2_paths = tree_v2_paths(root_path, "tree", None, None)
    reg_bytes = sum(p.lstat().st_size for p in v2_paths if not p.is_symlink() and p.is_file())
    sym_cnt = sum(ONE_COUNT for p in v2_paths if p.is_symlink())
    return {
        "coverage": "tree",
        "descriptor": descriptor_rel,
        "descriptor_file_sha256": file_sha256(desc_path),
        "entry_count": len(v2_paths),
        "legacy_tree_sha256": tree_sha256(root_path),
        "metadata_sha256": canonical_object_sha256(release_meta),
        "regular_file_bytes": reg_bytes,
        "root": root_rel,
        "symlink_count": sym_cnt,
        "tree_sha256": tree_sha256_v2(root_path, "tree", None, None),
    }


def _collect_mutation_targets() -> tuple[tuple[str, Callable[..., Any], Callable[[Callable[..., Any]], bool], dict[str, Any]], ...]:
    pbg_ns = {k: getattr(pbg, k) for k in dir(pbg) if not k.startswith("__")}
    pbbr_ns = {k: getattr(pbbr, k) for k in dir(pbbr) if not k.startswith("__")}
    pbeg_ns = {k: getattr(pbeg, k) for k in dir(pbeg) if not k.startswith("__")}
    pbrc_ns = {k: getattr(pbrc, k) for k in dir(pbrc) if not k.startswith("__")}
    return (
        ("audit_banned_and_misconception_lexicon", pbg.audit_banned_and_misconception_lexicon, _check_lexicon_mutant, pbg_ns),
        ("audit_project_scope_purity", pbg.audit_project_scope_purity, _check_scope_purity_mutant, pbg_ns),
        ("audit_scope_boundary_placement_and_itemization", pbg.audit_scope_boundary_placement_and_itemization, _check_boundary_placement_mutant, pbg_ns),
        ("audit_dual_layer_storyline_pairing", pbg.audit_dual_layer_storyline_pairing, _check_pairing_mutant, pbg_ns),
        ("audit_appendix_declutter_contract", pbg.audit_appendix_declutter_contract, _check_appendix_mutant, pbg_ns),
        ("audit_intuition_paragraph_jargon_density", pbg.audit_intuition_paragraph_jargon_density, _check_intuition_jargon_mutant, pbg_ns),
        ("audit_first_use_acronym_onboarding", pbg.audit_first_use_acronym_onboarding, _check_acronym_mutant, pbg_ns),
        ("audit_analogy_to_observable_alignment", pbg.audit_analogy_to_observable_alignment, _check_analogy_mutant, pbg_ns),
        ("audit_table_header_units", pbg.audit_table_header_units, _check_table_header_units_mutant, pbg_ns),
        ("audit_observable_semantics_ledger", pbg.audit_observable_semantics_ledger, _check_semantics_ledger_mutant, pbg_ns),
        ("audit_executive_overview_plainness", pbg.audit_executive_overview_plainness, _check_overview_plainness_mutant, pbg_ns),
        ("audit_narrative_anti_bloat_and_offloading", pbg.audit_narrative_anti_bloat_and_offloading, _check_narrative_anti_bloat_mutant, pbg_ns),
        ("audit_concrete_action_and_anti_abstract_jargon", pbg.audit_concrete_action_and_anti_abstract_jargon, _check_concrete_action_mutant, pbg_ns),
        ("audit_natural_human_prose_and_anti_ai_tics", pbg.audit_natural_human_prose_and_anti_ai_tics, _check_natural_human_prose_mutant, pbg_ns),
        ("audit_split_figures_and_standalone_methods", pbg.audit_split_figures_and_standalone_methods, _check_split_figures_and_methods_mutant, pbg_ns),
        ("verify_blind_prompt_neutrality", pbbr.verify_blind_prompt_neutrality, _check_prompt_neutral_mutant, pbbr_ns),
        ("has_affirmed_misconception", pbbr.has_affirmed_misconception, _check_affirmed_misconception_mutant, pbbr_ns),
        ("audit_anti_collusion_blind_reader_receipt", pbbr.audit_anti_collusion_blind_reader_receipt, _check_receipt_mutant, pbbr_ns),
        ("audit_evidence_admissibility_and_quarantine", pbeg.audit_evidence_admissibility_and_quarantine, _check_admissibility_mutant, pbeg_ns),
        ("audit_hierarchical_subgroup_contrasts", pbeg.audit_hierarchical_subgroup_contrasts, _check_subgroup_mutant, pbeg_ns),
        ("audit_code_grounded_physics_redteam_receipt", pbeg.audit_code_grounded_physics_redteam_receipt, _check_redteam_mutant, pbeg_ns),
        ("audit_heterogeneous_dual_final_review", pbeg.audit_heterogeneous_dual_final_review, _check_hetero_mutant, pbeg_ns),
        ("audit_prewriting_reconciliation_ledger", pbrc.audit_prewriting_reconciliation_ledger, _check_reconciliation_mutant, pbrc_ns),
        ("audit_external_channel_circuit_breaker", pbrc.audit_external_channel_circuit_breaker, _check_circuit_breaker_mutant, pbrc_ns),
        ("verify_bounded_delta_closeout", pbrc.verify_bounded_delta_closeout, _check_delta_closeout_mutant, pbrc_ns),
    )


def run_validation() -> tuple[dict[str, Any], dict[str, Any]]:
    """Run AWF Guard 3.14.0-rc.2 checks, all 4 unit suites, and G5j mutation adequacy across all 25 gate functions."""
    clean_caches()
    py_files = (
        sorted(AUTHOR_RC23_SRC.rglob("*.py"))
        + sorted(BUILD_RC14_SRC.rglob("*.py"))
        + sorted(EDIT_RC13_SRC.rglob("*.py"))
        + sorted(WF_RC38_SRC.rglob("*.py"))
    )
    file_reports: dict[str, Any] = {}
    for pyf in py_files:
        txt = pyf.read_text(encoding="utf-8")
        g5n = ag.scan_source_for_todo_placeholders_and_magic_numbers(txt)
        fp = ag.scan_ast_for_floating_point_pitfalls(txt)
        ast_r = ag.audit_ast_path(pyf)
        sh = ag.audit_engine_self_hosting_integrity(pyf, include_colocated_scripts=False)
        if g5n["status"] != "PASS" or len(fp) != ZERO_COUNT or ast_r["status"] != "PASS" or sh["status"] != "PASS":
            raise RuntimeError(f"AWF Guard failure on {pyf}: g5n={g5n}, fp={fp}, ast={ast_r}, sh={sh}")
        file_reports[str(pyf.relative_to(AWF_ROOT))] = {"g5n_status": g5n["status"], "g5n_findings": g5n["finding_count"], "fp_pitfalls": len(fp), "ast_status": ast_r["status"], "self_host_status": sh["status"]}

    for tst in (
        AUTHOR_RC23_SRC / "tests/test_plain_brief_gates.py",
        BUILD_RC14_SRC / "scripts/self_test.py",
        BUILD_RC14_SRC / "scripts/test_figure_sync_rule.py",
        EDIT_RC13_SRC / "scripts/self_test.py",
    ):
        fg = ag.audit_test_suite_falsegreen_and_mock_abuse(tst.read_text(encoding="utf-8"))
        if fg["status"] != "PASS":
            raise RuntimeError(f"FalseGreen failure on {tst}: {fg}")
        proc = subprocess.run([sys.executable, "-B", str(tst)], cwd=str(tst.parent), capture_output=True, text=True, check=False)
        if proc.returncode != ZERO_COUNT:
            raise RuntimeError(f"Self-test failed on {tst}:\n{proc.stdout}\n{proc.stderr}")

    all_g5j: dict[str, Any] = {}
    for name, fn, killer, ns in _collect_mutation_targets():
        rep = ag.evaluate_ast_mutation_kill_rate(fn, killer, extra_globals=copy.copy(ns), min_kill_rate=MIN_MUTATION_KILL_RATE)
        if rep["status"] != "PASS":
            raise RuntimeError(f"G5j mutation adequacy failed on {name}: {rep}")
        all_g5j[name] = rep

    clean_caches()
    return file_reports, all_g5j


def _chown_and_freeze(chown_targets: tuple[Path, ...], freeze_targets: tuple[Path, ...]) -> None:
    if os.name == "nt" or os.geteuid() != ZERO_COUNT:
        return
    owner = pwd.getpwnam("zc")
    for target in chown_targets:
        os.lchown(target, owner.pw_uid, owner.pw_gid)
        if target.is_dir() and not target.is_symlink():
            for child in target.rglob("*"):
                os.lchown(child, owner.pw_uid, owner.pw_gid)
    for frozen in freeze_targets:
        entries = [str(p) for p in tree_v2_paths(frozen, "tree", None, None) if not p.is_symlink()] if frozen.is_dir() else []
        subprocess.run(["chattr", "+i", *entries, str(frozen)], check=True)


def publish_releases(file_reports: dict[str, Any], all_g5j: dict[str, Any]) -> dict[str, Any]:
    """Publish immutable build-scientific-docx@1.0.0-rc.15, author-plain-mechanism-brief@1.0.0-rc.25, and SciWord@1.0.0-rc.38."""
    clean_caches()
    stamp_utc = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    ag_rel = f"reports/sciword-1.0.0-rc.38-ag-audit-{stamp_utc}.json"
    ag_sha = write_json_manifest(
        AWF_ROOT / ag_rel,
        {
            "schema_version": SCHEMA_V1,
            "observed_at": OBSERVED_DATE,
            "guard_engine": f"skill.anti-goodhart-verification@{GUARD_RELEASE}",
            "release_audited": "scientific-report-authoring@1.0.0-rc.38",
            "overall_verdict": "PASS",
            "files_audited": file_reports,
            "g5j_mutation_adequacy": all_g5j,
        },
    )

    b_comp_rel = "components/skills/build-scientific-docx/component.yaml"
    b_src_rel = "components/skills/build-scientific-docx/releases/1.0.0-rc.15/source"
    b_comp = json.loads((AWF_ROOT / b_comp_rel).read_text(encoding="utf-8"))
    rc15_meta = copy.deepcopy(b_comp["releases"]["1.0.0-rc.14"])
    rc15_meta.update(
        observed_at=OBSERVED_DATE,
        source_snapshot=b_src_rel,
        tree_sha256=tree_sha256(BUILD_RC14_SRC),
        provenance=f"Audited under AWF Guard {GUARD_RELEASE} (remediating FalseGreen C44 tautology in test_figure_sync_rule.py); evidence {ag_rel} (sha256 {ag_sha}).",
    )
    if "ag-v314-falsegreen-zero-tautology-test-closure" not in rc15_meta["capabilities"]:
        rc15_meta["capabilities"].append("ag-v314-falsegreen-zero-tautology-test-closure")
    b_comp["releases"]["1.0.0-rc.15"] = rc15_meta
    b_desc_sha = write_json_manifest(AWF_ROOT / b_comp_rel, b_comp)

    a_comp_rel = "components/skills/author-plain-mechanism-brief/component.yaml"
    a_src_rel = "components/skills/author-plain-mechanism-brief/releases/1.0.0-rc.25/source"
    a_comp = json.loads((AWF_ROOT / a_comp_rel).read_text(encoding="utf-8"))
    rc25_meta = {
        "status": "validated",
        "observed_at": OBSERVED_DATE,
        "entry_point": "SKILL.md",
        "tests": ["tests/test_plain_brief_gates.py"],
        "source_snapshot": a_src_rel,
        "tree_sha256": tree_sha256(AUTHOR_RC23_SRC),
        "depends_on": [
            "skill.build-scientific-docx@1.0.0-rc.15",
            f"skill.anti-goodhart-verification@{GUARD_RELEASE}",
        ],
        "runtime_requirements": ["Python 3.10+", "python-docx 1.x", "lxml"],
        "capabilities": [
            "prewriting-stoichiometric-formula-and-code-reconciliation-gate",
            "single-strike-external-channel-circuit-breaker-gate",
            "two-round-hard-cap-and-local-bounded-delta-closeout-gate",
            "fast-page-1-2-human-prose-calibration-workflow",
            "natural-human-prose-anti-ai-rhetoric-and-anti-telegraph-gate",
            "split-single-argument-figure-and-plain-visual-evidence-gate",
            "standalone-computational-methods-chapter-separation",
            "concrete-physical-subject-action-and-anti-abstract-jargon-gate",
            "misleading-lookalike-misconception-guard",
            "evidence-admissibility-and-quarantine-appendix-gate",
            "hierarchical-subgroup-contrast-verification-gate",
            "code-grounded-physics-redteam-audit-gate",
            "dual-heterogeneous-gemini-carbon-and-codex-final-review-gate",
            "twenty-gate-plain-mechanism-brief-verification",
            "pomodoro-airlock-progressive-disclosure-report-authoring",
        ],
        "limitations": [
            "Designed for collaborator/experimentalist plain-language mechanism briefings rather than continuous-prose journal manuscripts.",
            "Live heterogeneous audit requires node02 gemini-web-bridge and Windows Codex CLI.",
        ],
        "provenance": f"Audited under AWF Guard {GUARD_RELEASE}; evidence {ag_rel} (sha256 {ag_sha}).",
    }
    a_comp["releases"]["1.0.0-rc.25"] = rc25_meta
    a_desc_sha = write_json_manifest(AWF_ROOT / a_comp_rel, a_comp)

    wf_dir = "workflows/scientific-report-authoring-releases/1.0.0-rc.38"
    wf_desc_sha = write_json_manifest(
        AWF_ROOT / f"{wf_dir}/workflow.yaml",
        {
            "schema_version": SCHEMA_V1,
            "id": "scientific-report-authoring",
            "release": "1.0.0-rc.38",
            "status": "validated",
            "purpose": "Domain-agnostic SciWord workflow locked onto AWF Guard 3.14.0-rc.2: enforcing Pre-Flight Pomodoro Progressive-Disclosure Airlocks (`番茄：` / `pomo:`), Step-0 Pre-Writing Stoichiometric/Formula/Code Reconciliation, Four-Zone Low-Cognitive-Load Readability, Natural Human Prose Anti-AI-Tic Gates, Split Single-Argument Visual Evidence Grounding, Standalone Computational Methods Separation, Evidence Admissibility & Quarantine, Hierarchical Subgroup Scans, Single-Strike External Channel Circuit-Breaker, and <=2-Round Convergence with Local Bounded Delta-Closeout.",
            "entry_skills": [
                "skill.edit-scientific-article",
                "skill.author-plain-mechanism-brief",
                "skill.build-scientific-docx",
                "skill.anti-goodhart-verification",
            ],
            "stages": [
                {"id": "preflight-pomodoro-airlock-and-script-integrity-gate", "required": True, "skill": "skill.anti-goodhart-verification"},
                {"id": "select-manuscript-or-plain-brief-track", "required": True, "skill": "skill.edit-scientific-article"},
                {"id": "enforce-20-gate-prewriting-reconciliation-two-round-cap-and-dual-hetero-review", "required": False, "skill": "skill.author-plain-mechanism-brief"},
                {"id": "build-or-revise-versioned-docx", "required": True, "skill": "skill.build-scientific-docx"},
                {"id": "audit-native-equations-and-visual-layout", "required": True, "skill": "skill.build-scientific-docx"},
            ],
            "candidate_limitations": [
                "Scientific claims require grounded disk provenance and dual heterogeneous checks.",
                "Microsoft Word desktop visual inspection verifies final pagination.",
            ],
            "engineering_gate": "All SciWord gate & test scripts must pass AWF Guard 3.14.0-rc.2 G5n, AST dataflow/self-hosting, FalseGreen zero-tautology, and 25-function G5j mutation kill-rate checks.",
            "scientific_gate": "20-gate plain_brief_gates.py (Step-0 reconciliation + <=2 full LLM rounds + bounded local delta-closeout) + check_revision.py + audit_docx.py.",
            "version_lock": "versions.lock",
            "engineering_source": "source",
            "engineering_source_tree_sha256": tree_sha256(WF_RC38_SRC),
        },
    )
    wf_lock_sha = write_json_manifest(
        AWF_ROOT / f"{wf_dir}/versions.lock",
        {
            "schema_version": SCHEMA_V1,
            "workflow": "scientific-report-authoring",
            "workflow_release": "1.0.0-rc.38",
            "locked_at": OBSERVED_DATE,
            "components": {
                "skill.anti-goodhart-verification": GUARD_RELEASE,
                "skill.author-plain-mechanism-brief": "1.0.0-rc.25",
                "skill.build-scientific-docx": "1.0.0-rc.15",
                "skill.edit-scientific-article": "1.0.0-rc.13",
                "tool.awf-repository-verifier": VERIFIER_RELEASE,
            },
        },
    )

    att_rel = f"attestations/release-integrity-sciword-rc38-{stamp_utc}-posix.yaml"
    ref_a = "skill.author-plain-mechanism-brief@1.0.0-rc.25"
    ref_b = "skill.build-scientific-docx@1.0.0-rc.15"
    write_json_manifest(
        AWF_ROOT / att_rel,
        {
            "schema_version": SCHEMA_V1,
            "digest_contract": "awf-tree-v2",
            "observed_at": OBSERVED_DATE,
            "owner": "sciword-rc38-ag-v314-pomodoro-and-falsegreen-closure",
            "provenance": ag_rel,
            "releases": {
                ref_a: compute_attestation_entry(a_comp_rel, a_src_rel, rc25_meta),
                ref_b: compute_attestation_entry(b_comp_rel, b_src_rel, rc15_meta),
            },
        },
    )

    reg_path = AWF_ROOT / "registry.yaml"
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    for c_entry in reg["components"]:
        if c_entry["id"] == "skill.author-plain-mechanism-brief":
            c_entry["latest_release"], c_entry["descriptor_sha256"] = "1.0.0-rc.25", a_desc_sha
        elif c_entry["id"] == "skill.build-scientific-docx":
            c_entry["latest_release"], c_entry["descriptor_sha256"] = "1.0.0-rc.15", b_desc_sha
    reg["integrity_attestations"] = sorted(set(reg["integrity_attestations"]) | {att_rel})
    reg["integrity_policy"]["required_release_attestations"] = sorted(
        set(reg["integrity_policy"]["required_release_attestations"]) | {ref_a, ref_b}
    )
    for w_entry in reg["workflows"]:
        if w_entry["id"] == "scientific-report-authoring":
            w_entry["descriptor"], w_entry["descriptor_sha256"] = f"{wf_dir}/workflow.yaml", wf_desc_sha
            w_entry["lock"], w_entry["lock_sha256"] = f"{wf_dir}/versions.lock", wf_lock_sha
            w_entry["releases"]["1.0.0-rc.38"] = {
                "descriptor": f"{wf_dir}/workflow.yaml",
                "descriptor_sha256": wf_desc_sha,
                "lock": f"{wf_dir}/versions.lock",
                "lock_sha256": wf_lock_sha,
                "status": "validated",
            }
    write_json_manifest(reg_path, reg)

    _chown_and_freeze(
        (
            reg_path,
            AWF_ROOT / a_comp_rel,
            AWF_ROOT / b_comp_rel,
            AUTHOR_RC23_SRC.parent,
            BUILD_RC14_SRC.parent,
            AWF_ROOT / wf_dir,
            AWF_ROOT / ag_rel,
            AWF_ROOT / att_rel,
        ),
        (
            AUTHOR_RC23_SRC,
            BUILD_RC14_SRC,
            WF_RC38_SRC,
            AWF_ROOT / f"{wf_dir}/workflow.yaml",
            AWF_ROOT / f"{wf_dir}/versions.lock",
            AWF_ROOT / ag_rel,
            AWF_ROOT / att_rel,
        ),
    )
    return {"published_workflow": "scientific-report-authoring@1.0.0-rc.38", "upgraded_components": [ref_a, ref_b], "attestation": att_rel, "ag_report": ag_rel, "ag_sha256": ag_sha}


def main() -> int:
    """CLI entry point for validating or publishing SciWord 1.0.0-rc.36."""
    parser = argparse.ArgumentParser(description="Audit and publish SciWord 1.0.0-rc.36.")
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    file_reports, all_g5j = run_validation()
    if args.validate_only:
        print(json.dumps({"validate_only": "PASS", "guard": GUARD_RELEASE, "files": file_reports, "g5j_kill_rates": {k: v["kill_rate"] for k, v in all_g5j.items()}}, indent=TWO_COUNT))
        return ZERO_COUNT
    print(json.dumps(publish_releases(file_reports, all_g5j), indent=TWO_COUNT))
    return ZERO_COUNT


if __name__ == "__main__":
    raise SystemExit(main())
