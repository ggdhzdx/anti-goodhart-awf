#!/usr/bin/env python3
"""
Verification gates for AWF skill.author-plain-mechanism-brief@1.0.0-rc.8.

Domain-agnostic 12-gate cognitive & scientific self-correction engine:
1-8: Expressive clarity, scope purity, deferred itemized boundaries, unit/semantics ledgers,
     and isolated Appendix-blinded Experimentalist Reader (Q1-Q5)
9-12: Pre-writing evidence admissibility & quarantine (Appendix D / companion register),
      hierarchical subgroup contrast verification, code-grounded Physics Red-Team audit,
      and dual heterogeneous final review (node02 Gemini 4 Carbon High + OpenAI Codex CLI).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

from docx import Document

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import plain_brief_blind_reader as pbbr  # noqa: E402
import plain_brief_evidence_gates as pbeg  # noqa: E402
import plain_brief_reconciliation_and_convergence as pbrc  # noqa: E402

DEFAULT_SYSTEM_REGIME = pbbr.DEFAULT_SYSTEM_REGIME
VALID_SYSTEM_REGIMES: frozenset[str] = frozenset(pbbr.REGIME_MISCONCEPTION_TERMS.keys())

DEFAULT_BANNED_AWKWARD_WORDS: tuple[str, ...] = (
    "串扰",
    "收窄",
    "串通",
)

HEAVY_QC_SOLVER_JARGON_TERMS: tuple[str, ...] = (
    "CP2K",
    "VASP",
    "Gaussian",
    "ORCA",
    "GROMACS",
    "LAMMPS",
    "B3LYP",
    "wB97X",
    "ωB97X",
    "HSE06",
    "def2-SVP",
    "def2-TZVP",
    "RIJCOSX",
    "CPCM",
    "DZVP",
    "MOLOPT",
    "PAW",
    "POTCAR",
    "CI-NEB",
    "BSSE",
    "DIPRO",
    "IFCT",
    "Thole",
    "LBFGS",
    "RESP",
    "Bader",
    "Hirshfeld",
    "Kirchhoff",
    "Lowdin",
    "Löwdin",
    "Mulliken",
    "Wiberg",
    "Clausius",
    "Mossotti",
    "Kohn-Sham",
    "赝势",
    "截断能",
    "布里渊区",
    "倒易空间",
    "投影态密度",
    "逆参与比",
    "不可约表示",
    "诱导偶极",
    "自旋污染",
    "正交化",
    "泛函",
    "基组",
    "哈密顿量",
    "本征矢",
)

MAIN_BODY_BANNED_SOLVER_PROTOCOL_TERMS: tuple[str, ...] = (
    "B3LYP",
    "wB97X",
    "ωB97X",
    "M06-2X",
    "PBE0",
    "CAM-B3LYP",
    "HSE06",
    "PBE-D3",
    "DFT+U",
    "def2-SVP",
    "def2-TZVP",
    "cc-pVDZ",
    "cc-pVTZ",
    "6-31G",
    "6-311G",
    "LANL2DZ",
    "DZVP-MOLOPT",
    "MOLOPT",
    "PAW",
    "POTCAR",
    "INCAR",
    "KPOINTS",
    "Monkhorst-Pack",
    "RIJCOSX",
    "CPCM",
    "IEFPCM",
    "GPW",
    "GAPW",
    "CI-NEB",
    "BSSE",
    "CP2K",
    "VASP",
    "Quantum ESPRESSO",
    "Gaussian 16",
    "ORCA 6",
    "GROMACS",
    "LAMMPS",
    "OpenMM",
    "MACE-MPA",
    "DeePMD",
    "Multiwfn",
    "Tachyon",
)

COINED_BUZZWORD_ANALOGY_TERMS: tuple[str, ...] = (
    "防弹衣",
    "赋能",
    "护城河",
    "组合拳",
    "理论闭环",
    "全链条闭环",
)

CONCRETE_INTUITION_CUES: tuple[str, ...] = (
    "扭", "推", "拉", "扯", "挤", "拆", "隔", "留", "锁", "困",
    "踩", "挖", "撞", "碰", "堵", "卡", "绕", "游", "逃", "撑",
    "散", "贴", "靠", "晃", "抓", "咬", "锚", "塞", "钻", "滑",
    "断", "挡", "铺", "吸", "放", "翘", "弯", "压", "托", "漏",
    "桥", "井", "坑", "坡", "坎", "墙", "网", "岛", "路", "门", "笼",
)

GLOSS_CONNECTORS: tuple[str, ...] = (
    "（", "(", ")", "）", "——", "：", "即", "指", "代表", "表示",
    "称为", "叫作", "简称", "定义为", "衡量", "反映", "能量", "能级",
    "能垒", "自由能", "亲和能", "电离势", "功函数", "过电势", "耦合",
    "速率", "接触率", "覆盖度", "极化", "转移", "发光", "检验", "密度",
    "距离", "间距", "厚度", "面积", "电位", "核心", "侧翼", "界面",
    "表面", "溶剂", "配体", "薄膜", "模型",
)

EXEMPT_ACRONYM_TOKENS: frozenset[str] = frozenset(
    {
        "II", "III", "IV", "VI", "VII", "VIII",
        "SD", "SE", "CI", "UV", "IR", "NMR", "XRD", "XPS",
        "SEM", "TEM", "AFM", "LED", "PH", "VS",
        "DNA", "RNA", "ATP", "CO", "NO", "OH",
    }
)

INTERNAL_STAGE_CODE_RE = re.compile(
    r"\b(?:Stage\s*\d+[A-Za-z]?|Module\s*[A-Z]\d*|Slide\s*\d+)\b",
    re.IGNORECASE,
)
NUMERIC_EVIDENCE_RE = re.compile(r"(?:p\s*[<=>]\s*0\.\d+|[+-]?\d+(?:\.\d+)?)")
STANDALONE_ACRONYM_RE = re.compile(r"(?<![A-Za-z0-9-])([A-Z]{2,})(?![A-Za-z0-9-])")
CJK_CHAR_RE = re.compile(r"[\u4e00-\u9fff]")
DIRECTIONAL_TREND_RE = re.compile(r"(?:加深|变浅|降低|升高|跌|增|拉大|扭开|归零|显著|下降|上升|提高|缩短|拉长|[><+-])")
BOUNDARY_SEMANTICS_RE = re.compile(r"(?:但|一旦|超过|过长|聚成|并非|不能|无法|难以|失效|反而|边界|局限|过稀|塌|仅在|受限于)")

DIMENSIONAL_HEADER_RE = re.compile(
    r"(?:质心距|间距|距离|键长|微调|厚度|膜厚|半径|体积|面积|极化率|角度|键角|二面角|共面角|夹角|晶格常数|"
    r"能量|能级|能隙|能垒|吸附能|结合能|反应能|激活能|迁移能|活化能|配位能|脱附能|自由能|焓|"
    r"亲和能|电离势|重组能|极化能|降能|深井|过电势|电位|功函数|耦合|浪费复合|"
    r"温度|压力|压强|寿命|时间|速率|频率|电流|电压|密度|"
    r"\bEA\b|\bIP\b|\bVAD\b|\bdmin\b|ΔEA|ΔE|ΔG|ΔH)"
)
DIMENSIONLESS_HEADER_RE = re.compile(
    r"(?:占比|比例|接触率|覆盖度|产率|选择性|效率|显著性|检验|权重|无量纲|风险值|小结|评估|表现|"
    r"跨分子数|参与数|P_?spin|振子强度|发光亮度|重叠度|介电常数|"
    r"\\varepsilon_\\infty|ϵ∞|ε∞|原子数|样本|代号|体系|分子|分组|特征|诊断|备注|说明|状态)"
)
EXPLICIT_UNIT_RE = re.compile(
    r"(?:[(（\[/]\s*(?:meV|eV|kcal/mol|kJ/mol|Hartree|Ha|Å³|Å\^3|Å|nm|pm|μm|µm|cm|m|"
    r"V|mV|K|°C|°|deg|rad|ps|ns|μs|µs|ms|s⁻¹|s-1|s|Hz|kHz|MHz|mA/cm²|A/cm²|g/cm³|%|"
    r"a\.u\.|au|Debye|D|e(?=[)）\s,/]|$)))"
)

MIN_HEADING_CHARS = 4
MIN_SECTION_TEXT_CHARS = 15
MIN_MAIN_STORY_SECTIONS = 1
MIN_NUMERIC_TOKENS = 2
MAX_MAIN_DISPLAY_EQUATIONS = 0
MIN_CONCRETE_INTUITION_CUES = 2
ACRONYM_CONTEXT_WINDOW = 36
MIN_CJK_GLOSS_CHARS = 2
MIN_ANALOGY_LEDGER_ITEMS = 2
MIN_ANALOGY_CHARS = 10
MIN_OBS_CHARS = 12
MIN_BOUNDARY_CHARS = 10
MIN_TABLE_DIM = 2
MIN_SEMANTICS_LEDGER_ITEMS = 2
MIN_ARTIFACT_KEY_CHARS = 3
MIN_OBS_DEF_CHARS = 10
MIN_PLAIN_LABEL_CHARS = 2
MIN_QUALIFIER_CHARS = 6

PLAIN_INTUITION_PREFIX = "物理解释"
QUANT_EVIDENCE_PREFIX = "计算证据"
APPENDIX_MARKER = "附录"


def audit_banned_and_misconception_lexicon(
    text_blocks: list[str],
    system_regime: str = DEFAULT_SYSTEM_REGIME,
    extra_banned: tuple[str, ...] = (),
    fail_on_hit: bool = True,
) -> dict[str, Any]:
    """Fail closed if any awkward Chinese word or regime-inappropriate physical phrase appears."""
    regime = str(system_regime).strip()
    if regime not in VALID_SYSTEM_REGIMES:
        raise ValueError(f"Unknown system_regime '{regime}'; expected one of {sorted(VALID_SYSTEM_REGIMES)}.")
    if not isinstance(text_blocks, list) or not any(str(blk).strip() for blk in text_blocks):
        raise ValueError("text_blocks must be a non-empty list containing at least one non-blank string.")

    terms: list[str] = list(DEFAULT_BANNED_AWKWARD_WORDS) + list(pbbr.REGIME_MISCONCEPTION_TERMS[regime])
    for custom in extra_banned:
        cleaned = str(custom).strip()
        if cleaned and cleaned not in terms:
            terms.append(cleaned)

    hits: list[dict[str, Any]] = []
    for idx, blk in enumerate(text_blocks):
        content = str(blk)
        for term in terms:
            if term in content:
                hits.append({"block_index": idx, "term": term})

    if hits and fail_on_hit:
        terms_csv = ", ".join(sorted({str(h["term"]) for h in hits}))
        raise ValueError(f"Forbidden plain-brief term(s) detected ({len(hits)} hit(s)): {terms_csv}")
    return {
        "lexicon_clean": len(hits) == 0,
        "system_regime": regime,
        "blocks_checked": len(text_blocks),
        "hit_count": len(hits),
        "hits": hits,
    }


def audit_dual_layer_storyline_pairing(sections: list[dict[str, str]]) -> dict[str, Any]:
    """Verify every mechanism section pairs plain physical intuition with disk-backed numeric evidence."""
    if not isinstance(sections, list) or len(sections) < MIN_MAIN_STORY_SECTIONS:
        raise ValueError("sections must contain at least one mechanism section dictionary.")

    total_numeric_tokens = 0
    for idx, sec in enumerate(sections, start=1):
        if not isinstance(sec, dict):
            raise ValueError(f"Section {idx} must be a dict with heading, plain_intuition, quantitative_evidence.")
        heading = str(sec.get("heading", "")).strip()
        intuition = str(sec.get("plain_intuition", "")).strip()
        evidence = str(sec.get("quantitative_evidence", "")).strip()

        if len(heading) < MIN_HEADING_CHARS:
            raise ValueError(f"Section {idx} heading is shorter than {MIN_HEADING_CHARS} characters.")
        if INTERNAL_STAGE_CODE_RE.search(heading) is not None:
            raise ValueError(f"Section {idx} heading '{heading}' leaks internal stage/slide codes.")
        if len(intuition) < MIN_SECTION_TEXT_CHARS:
            raise ValueError(f"Section {idx} plain_intuition is too brief (< {MIN_SECTION_TEXT_CHARS} chars).")
        if len(evidence) < MIN_SECTION_TEXT_CHARS:
            raise ValueError(f"Section {idx} quantitative_evidence is too brief (< {MIN_SECTION_TEXT_CHARS} chars).")

        num_hits = NUMERIC_EVIDENCE_RE.findall(evidence)
        if len(num_hits) < MIN_NUMERIC_TOKENS:
            raise ValueError(
                f"Section {idx} quantitative_evidence needs at least {MIN_NUMERIC_TOKENS} numeric tokens, got {len(num_hits)}."
            )
        total_numeric_tokens += len(num_hits)

    return {
        "storyline_pairing_valid": True,
        "section_count": len(sections),
        "total_numeric_evidence_tokens": total_numeric_tokens,
    }


def audit_appendix_declutter_contract(
    main_display_eq_count: int,
    appendix_display_eq_count: int,
    has_appendix_methods: bool,
) -> dict[str, Any]:
    """Enforce zero centered display equations in main prose and require an Appendix methods section."""
    if isinstance(main_display_eq_count, bool) or not isinstance(main_display_eq_count, int):
        raise ValueError("main_display_eq_count must be an integer.")
    if isinstance(appendix_display_eq_count, bool) or not isinstance(appendix_display_eq_count, int):
        raise ValueError("appendix_display_eq_count must be an integer.")
    if main_display_eq_count < 0 or appendix_display_eq_count < 0:
        raise ValueError("Equation counts must be non-negative integers.")
    if main_display_eq_count > MAX_MAIN_DISPLAY_EQUATIONS:
        raise ValueError(
            f"Main body contains {main_display_eq_count} display equation(s); limit is {MAX_MAIN_DISPLAY_EQUATIONS}."
        )
    if not isinstance(has_appendix_methods, bool) or not has_appendix_methods:
        raise ValueError("Plain-language mechanism reports require has_appendix_methods=True.")

    return {
        "appendix_declutter_valid": True,
        "main_display_eq_count": main_display_eq_count,
        "appendix_display_eq_count": appendix_display_eq_count,
        "has_appendix_methods": True,
    }


def audit_intuition_paragraph_jargon_density(intuition_paragraphs: list[str]) -> dict[str, Any]:
    """Ensure paragraphs marked '物理解释' use concrete everyday actions and zero heavy solver jargon."""
    if not isinstance(intuition_paragraphs, list) or not intuition_paragraphs:
        raise ValueError("intuition_paragraphs must be a non-empty list.")

    checked = 0
    for idx, raw_para in enumerate(intuition_paragraphs, start=1):
        txt = str(raw_para).strip()
        if len(txt) < MIN_SECTION_TEXT_CHARS:
            raise ValueError(f"Intuition paragraph {idx} is too short (< {MIN_SECTION_TEXT_CHARS} chars).")
        for term in HEAVY_QC_SOLVER_JARGON_TERMS:
            if term in txt:
                raise ValueError(f"Intuition paragraph {idx} leaks heavy solver jargon '{term}' instead of plain physics.")
        cue_hits = sum(1 for cue in CONCRETE_INTUITION_CUES if cue in txt)
        if cue_hits < MIN_CONCRETE_INTUITION_CUES:
            raise ValueError(
                f"Intuition paragraph {idx} needs >= {MIN_CONCRETE_INTUITION_CUES} concrete physical-action cues, got {cue_hits}."
            )
        checked += 1

    return {"intuition_plainness_valid": True, "paragraphs_checked": checked}


def audit_first_use_acronym_onboarding(
    main_body_blocks: list[str],
    extra_exempt: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Block un-onboarded uppercase acronyms and solver protocol codes from appearing cold in main-body text."""
    if not isinstance(main_body_blocks, list) or not any(str(b).strip() for b in main_body_blocks):
        raise ValueError("main_body_blocks must contain at least one non-blank string.")

    joined = "\n".join(str(b) for b in main_body_blocks if str(b).strip())
    for solver_tok in MAIN_BODY_BANNED_SOLVER_PROTOCOL_TERMS:
        if solver_tok in joined:
            raise ValueError(f"Main body contains solver/protocol detail '{solver_tok}' belonging in Appendix.")

    exempt = set(EXEMPT_ACRONYM_TOKENS) | {str(t).strip() for t in extra_exempt if str(t).strip()}
    seen: set[str] = set()
    onboarded: list[str] = []

    for match in STANDALONE_ACRONYM_RE.finditer(joined):
        tok = match.group(1)
        if tok in exempt or tok in seen:
            continue
        seen.add(tok)
        lo = max(0, match.start() - ACRONYM_CONTEXT_WINDOW)
        hi = min(len(joined), match.end() + ACRONYM_CONTEXT_WINDOW)
        window = joined[lo:match.start()] + joined[match.end():hi]
        cjk_count = len(CJK_CHAR_RE.findall(window))
        has_connector = any(conn in window for conn in GLOSS_CONNECTORS)
        if cjk_count < MIN_CJK_GLOSS_CHARS or not has_connector:
            raise ValueError(f"Acronym '{tok}' appears cold at first mention without nearby Chinese gloss.")
        onboarded.append(tok)

    return {
        "acronym_onboarding_valid": True,
        "onboarded_acronyms": onboarded,
        "onboarded_count": len(onboarded),
    }


def audit_analogy_to_observable_alignment(ledger: list[dict[str, str]]) -> dict[str, Any]:
    """Enforce 3-slot Bridge <-> Observable <-> Breakdown alignment so analogies stay physically faithful."""
    if not isinstance(ledger, list) or len(ledger) < MIN_ANALOGY_LEDGER_ITEMS:
        raise ValueError(f"Analogy ledger requires at least {MIN_ANALOGY_LEDGER_ITEMS} grounded entries.")

    for idx, entry in enumerate(ledger, start=1):
        if not isinstance(entry, dict):
            raise ValueError(f"Ledger entry {idx} must be a dict.")
        bridge = str(entry.get("analogy_bridge", "")).strip()
        obs = str(entry.get("observable_mapping", "")).strip()
        boundary = str(entry.get("breakdown_boundary", "")).strip()

        if len(bridge) < MIN_ANALOGY_CHARS:
            raise ValueError(f"Ledger entry {idx} analogy_bridge too brief (< {MIN_ANALOGY_CHARS} chars).")
        for buzz in COINED_BUZZWORD_ANALOGY_TERMS:
            if buzz in bridge:
                raise ValueError(f"Ledger entry {idx} analogy_bridge uses hollow buzzword '{buzz}'.")
        if len(obs) < MIN_OBS_CHARS:
            raise ValueError(f"Ledger entry {idx} observable_mapping too brief (< {MIN_OBS_CHARS} chars).")
        if not NUMERIC_EVIDENCE_RE.search(obs) or not DIRECTIONAL_TREND_RE.search(obs):
            raise ValueError(f"Ledger entry {idx} observable_mapping must bind both numeric magnitude and physical direction.")
        if len(boundary) < MIN_BOUNDARY_CHARS or not BOUNDARY_SEMANTICS_RE.search(boundary):
            raise ValueError(f"Ledger entry {idx} breakdown_boundary must state where the analogy breaks down.")

    return {"analogy_alignment_valid": True, "entries_verified": len(ledger)}


MIN_HEADER_CELLS = 1
MIN_DIM_COUNT = 0
UNIT_STEP = 1
MIN_ACRONYM_LEN = 2

DEFENSIVE_EXTERNAL_FOIL_RE = re.compile(
    r"(?:并?不存在|并非|并不是|这里不是)[^，。；！？\n]{1,32}(?:里那种|中那种|那样的|里的那种|中的那种)"
)
REVISION_META_LEAK_TERMS: tuple[str, ...] = (
    "正如前文纠偏",
    "遵照审稿意见",
    "按照用户指出",
    "此前误写",
    "上一版误将",
    "这里需要澄清并非",
)
CROSS_DOMAIN_DEVICE_FOIL_TERMS: tuple[str, ...] = (
    "太阳能电池",
    "有机光伏",
    "光伏器件",
    "体异质结",
    "双相界面",
    "两相宏观界面",
    "锂离子电池",
    "锂电池",
    "燃料电池",
    "超级电容器",
    "场效应晶体管",
    "光刻胶",
    "酶催化",
    "药物靶点",
)
UNIVERSAL_OBSERVABLE_AND_METHOD_ACRONYMS: frozenset[str] = frozenset(
    {
        "HOMO", "LUMO", "SOMO", "EA", "IP", "WF", "EST", "CT", "ICT", "LE",
        "ISC", "RISC", "TADF", "PLQY", "FWHM", "PES", "MEP", "TS", "RDS",
        "PDS", "TOF", "FE", "PCET", "HER", "OER", "ORR", "CO2RR", "NRR",
        "EDL", "RHE", "SHE", "MD", "AIMD", "DFT", "TDDFT", "QMMM", "KMC",
        "MC", "CM", "VAD", "MLD", "ALD",
    }
)


def audit_project_scope_purity(
    main_body_blocks: list[str],
    onboarded_acronyms: list[str],
    in_scope_acronyms: tuple[str, ...] = (),
    in_scope_domain_terms: tuple[str, ...] = (),
    enforce_acronym_whitelist: bool = False,
) -> dict[str, Any]:
    """Block unstudied external device/field foils, revision meta-leakage, and unwhitelisted acronyms."""
    if not isinstance(main_body_blocks, list) or len(main_body_blocks) < MIN_HEADER_CELLS:
        raise ValueError("main_body_blocks must be a non-empty list.")
    joined = "\n".join(str(b).strip() for b in main_body_blocks if str(b).strip())
    if len(joined) < MIN_SECTION_TEXT_CHARS:
        raise ValueError(f"Main body text too short for scope purity audit (< {MIN_SECTION_TEXT_CHARS} chars).")

    foil_match = DEFENSIVE_EXTERNAL_FOIL_RE.search(joined)
    if foil_match is not None:
        raise ValueError(f"Main body contains defensive external-foil phrasing '{foil_match.group(0)}'; describe the real system positively.")

    for meta_term in REVISION_META_LEAK_TERMS:
        if meta_term in joined:
            raise ValueError(f"Main body leaks chat/revision meta-commentary '{meta_term}'.")

    allowed_terms = {str(t).strip() for t in in_scope_domain_terms if str(t).strip()}
    for dev_term in CROSS_DOMAIN_DEVICE_FOIL_TERMS:
        if dev_term not in allowed_terms and dev_term in joined:
            raise ValueError(
                f"Main body drags in out-of-scope external device/field term '{dev_term}'; "
                "state what the studied system IS positively or whitelist it in in_scope_domain_terms if central."
            )

    checked_acronyms = MIN_DIM_COUNT
    if enforce_acronym_whitelist:
        allowed_acronyms = UNIVERSAL_OBSERVABLE_AND_METHOD_ACRONYMS | {
            str(a).strip() for a in in_scope_acronyms if str(a).strip()
        }
        for raw_tok in onboarded_acronyms:
            tok = str(raw_tok).strip()
            if len(tok) < MIN_ACRONYM_LEN:
                continue
            checked_acronyms = checked_acronyms + UNIT_STEP
            if tok not in allowed_acronyms:
                raise ValueError(
                    f"Acronym '{tok}' is outside declared in_scope_acronyms and universal metrics/methods."
                )

    return {
        "scope_purity_valid": True,
        "blocks_checked": len(main_body_blocks),
        "scoped_acronyms_checked": checked_acronyms,
    }


TOP_NUMBERED_HEADING_RE = re.compile(r"^(\d+)(?!\.\d)\s*[\.、]\s*\S+")
ITEMIZED_BOUNDARY_ITEM_RE = re.compile(r"^(?:\d+\s*[\.、]|（\d+）|\(\d+\))\s*\S+")
BOUNDARY_SECTION_TITLE_KEYWORDS: tuple[str, ...] = (
    "适用范围",
    "适用边界",
    "模型边界",
    "局限",
    "后续验证",
    "开放问题",
    "范围与边界",
)
METHODS_SECTION_TITLE_KEYWORDS: tuple[str, ...] = (
    "计算方法",
    "模拟方法",
    "方法与指标",
    "数据处理说明",
    "理论方法",
)
EARLY_INLINE_DISCLAIMER_TERMS: tuple[str, ...] = (
    "请合作者先看清本研究的范围与边界",
    "先看清本研究的范围与边界",
    "诚实边界说明：",
    "诚实边界说明:",
    "模型边界说明：",
    "计算证据与模型边界：",
    "尚未在本报告静态模型中直接求解",
    "尚未在本静态模型中直接求解",
    "留待后续实验数据汇编补齐",
)
MIN_MAIN_PARAS_FOR_BOUNDARY = 4
MAX_SECTION_HEADING_CHARS = 48
MIN_HEADING_SECTIONS = 2
MIN_BOUNDARY_ITEMS = 2
MIN_BOUNDARY_ITEM_CHARS = 15
MAX_BOUNDARY_INTRO_CHARS = 120


def audit_scope_boundary_placement_and_itemization(main_paragraphs: list[str]) -> dict[str, Any]:
    """Enforce zero upfront boundary walls and an itemized final boundary section before Appendix."""
    if not isinstance(main_paragraphs, list) or len(main_paragraphs) < MIN_MAIN_PARAS_FOR_BOUNDARY:
        raise ValueError(f"main_paragraphs must contain at least {MIN_MAIN_PARAS_FOR_BOUNDARY} paragraphs.")

    heading_indices: list[int] = []
    boundary_sec_indices: list[int] = []
    for idx, raw_p in enumerate(main_paragraphs):
        txt = str(raw_p).strip()
        if TOP_NUMBERED_HEADING_RE.match(txt) is not None and "。" not in txt and len(txt) <= MAX_SECTION_HEADING_CHARS:
            heading_indices.append(idx)
            if any(kw in txt for kw in BOUNDARY_SECTION_TITLE_KEYWORDS):
                boundary_sec_indices.append(idx)

    if len(heading_indices) < MIN_HEADING_SECTIONS:
        raise ValueError(f"Main body must contain at least {MIN_HEADING_SECTIONS} numbered top-level sections.")
    if len(boundary_sec_indices) != UNIT_STEP:
        raise ValueError(
            "Main body must end with a dedicated numbered scope/boundary section (e.g. '5. 本研究的模型适用范围与后续验证边界')."
        )

    b_start = boundary_sec_indices[MIN_DIM_COUNT]
    last_heading_idx = heading_indices[len(heading_indices) - UNIT_STEP]
    if b_start != last_heading_idx:
        raise ValueError(
            "Scope-boundary section must be the final top-level section of the main body right before Appendix."
        )

    for early_p in main_paragraphs[:b_start]:
        early_txt = str(early_p)
        for bad_cue in EARLY_INLINE_DISCLAIMER_TERMS:
            if bad_cue in early_txt:
                raise ValueError(
                    f"Inline scope disclaimer '{bad_cue}' appears before the final boundary section; move it to the itemized closing section."
                )

    item_count = MIN_DIM_COUNT
    for tail_raw in main_paragraphs[b_start + UNIT_STEP :]:
        t_txt = str(tail_raw).strip()
        if not t_txt:
            continue
        if ITEMIZED_BOUNDARY_ITEM_RE.match(t_txt) is not None:
            if len(t_txt) < MIN_BOUNDARY_ITEM_CHARS:
                raise ValueError(f"Boundary item '{t_txt}' is too brief (< {MIN_BOUNDARY_ITEM_CHARS} chars).")
            item_count = item_count + UNIT_STEP
        elif len(t_txt) > MAX_BOUNDARY_INTRO_CHARS:
            raise ValueError(
                f"Scope-boundary paragraph ({len(t_txt)} chars) is not numbered as '1./2./...'; list each limitation clearly one by one."
            )

    if item_count < MIN_BOUNDARY_ITEMS:
        raise ValueError(
            f"Final scope-boundary section must list at least {MIN_BOUNDARY_ITEMS} separate numbered items, got {item_count}."
        )

    return {
        "boundary_placement_valid": True,
        "boundary_section_index": b_start,
        "boundary_items_count": item_count,
    }

def audit_table_header_units(table_headers: list[list[str]]) -> dict[str, Any]:
    """Ensure every dimensional physical column in main-body data tables specifies an explicit unit."""
    if not isinstance(table_headers, list):
        raise ValueError("table_headers must be a list of header-cell lists.")
    if len(table_headers) == MIN_DIM_COUNT:
        return {"table_header_units_valid": True, "tables_checked": 0, "dimensional_headers_checked": 0}

    checked_dims = MIN_DIM_COUNT
    for t_idx, hdr_row in enumerate(table_headers, start=1):
        if not isinstance(hdr_row, list) or len(hdr_row) < MIN_HEADER_CELLS:
            raise ValueError(f"Table {t_idx} header row must be a non-empty list.")
        for raw_cell in hdr_row:
            cell = str(raw_cell).strip()
            if DIMENSIONLESS_HEADER_RE.search(cell) is not None:
                continue
            if DIMENSIONAL_HEADER_RE.search(cell) is not None:
                checked_dims = checked_dims + UNIT_STEP
                if EXPLICIT_UNIT_RE.search(cell) is None:
                    raise ValueError(f"Table {t_idx} dimensional header '{cell}' is missing an explicit unit (e.g. (meV), (Å)).")

    return {
        "table_header_units_valid": True,
        "tables_checked": len(table_headers),
        "dimensional_headers_checked": checked_dims,
    }


def audit_observable_semantics_ledger(
    ledger: list[dict[str, str]],
    main_body_blocks: list[str],
) -> dict[str, Any]:
    """Bind disk artifact keys and estimator qualifiers cleanly to main-body labels with zero silent collisions."""
    if not isinstance(ledger, list) or len(ledger) < MIN_SEMANTICS_LEDGER_ITEMS:
        raise ValueError(f"Semantics ledger requires at least {MIN_SEMANTICS_LEDGER_ITEMS} variable mappings.")
    if not isinstance(main_body_blocks, list) or not any(str(b).strip() for b in main_body_blocks):
        raise ValueError("main_body_blocks must contain at least one non-blank string.")

    joined = "\n".join(str(b) for b in main_body_blocks if str(b).strip())
    label_to_key: dict[str, str] = {}
    for idx, entry in enumerate(ledger, start=1):
        if not isinstance(entry, dict):
            raise ValueError(f"Semantics ledger entry {idx} must be a dict.")
        art_key = str(entry.get("artifact_key", "")).strip()
        phys_def = str(entry.get("physical_definition", "")).strip()
        plain_label = str(entry.get("plain_label_in_doc", "")).strip()
        qualifier = str(entry.get("estimator_or_state_qualifier", "")).strip()

        if len(art_key) < MIN_ARTIFACT_KEY_CHARS:
            raise ValueError(f"Semantics entry {idx} artifact_key too short (< {MIN_ARTIFACT_KEY_CHARS} chars).")
        if len(phys_def) < MIN_OBS_DEF_CHARS:
            raise ValueError(f"Semantics entry {idx} physical_definition too short (< {MIN_OBS_DEF_CHARS} chars).")
        if len(plain_label) < MIN_PLAIN_LABEL_CHARS:
            raise ValueError(f"Semantics entry {idx} plain_label_in_doc too short (< {MIN_PLAIN_LABEL_CHARS} chars).")
        if len(qualifier) < MIN_QUALIFIER_CHARS:
            raise ValueError(f"Semantics entry {idx} estimator_or_state_qualifier too short (< {MIN_QUALIFIER_CHARS} chars).")
        if plain_label not in joined:
            raise ValueError(f"Semantics entry {idx} plain_label_in_doc '{plain_label}' not found in main body.")

        prior = label_to_key.get(plain_label)
        if prior is not None and prior != art_key:
            raise ValueError(
                f"Plain label '{plain_label}' collides across distinct artifact keys '{prior}' and '{art_key}'."
            )
        label_to_key[plain_label] = art_key

    lookalikes = _extract_semantics_lookalikes(ledger)
    return {
        "semantics_ledger_valid": True,
        "observables_verified": len(ledger),
        "misleading_lookalikes": lookalikes,
    }


def _extract_semantics_lookalikes(ledger: list[dict[str, Any]]) -> tuple[str, ...]:
    collected: list[str] = []
    for idx, entry in enumerate(ledger, start=1):
        raw_lk = entry.get("misleading_lookalike_terms")
        if raw_lk is None:
            continue
        if not isinstance(raw_lk, list):
            raise ValueError(f"Semantics entry {idx} misleading_lookalike_terms must be a list of strings.")
        for item in raw_lk:
            cleaned = str(item).strip()
            if not isinstance(item, str) or len(cleaned) < MIN_PLAIN_LABEL_CHARS:
                raise ValueError(f"Semantics entry {idx} misleading_lookalike_terms item too short (< {MIN_PLAIN_LABEL_CHARS} chars).")
            if cleaned not in collected:
                collected.append(cleaned)
    return tuple(collected)


MIN_OVERVIEW_CHARS = 80
MAX_OVERVIEW_CHARS = 1200
MAX_OVERVIEW_PARENS = 6
MAX_NARRATIVE_PARA_CHARS = 650
MAX_PAREN_SPAN_CHARS = 96
MAX_PARENS_PER_NARRATIVE_PARA = 8
MAX_STORYLINE_PROSE_CHARS = 10500
MIN_METHODS_SECTION_CHARS = 80
MIN_FIG_DISCUSSION_CHARS = 35
MAX_FIG_LOOKBACK_PARAS = 3

PAREN_PAIR_RE = re.compile(r"[（(]([^（）()]*)[）)]")
SUBSECTION_HEADING_RE = re.compile(r"^\d+\.\d+\s*\S+")
CAPTION_OR_TABLE_TITLE_RE = re.compile(r"^(?:图|表)\s*\d+\s*[\.、：:]")
FIG_CAPTION_HEAD_RE = re.compile(r"^图\s*(\d+)\s*[\.、：:]")
COMPOSITE_SUBPANEL_CAPTION_RE = re.compile(r"[（(][a-cA-C][)）].*[（(][b-dB-D][)）]")
OVERVIEW_PARA_PREFIXES: tuple[str, ...] = (
    "内容提要",
    "全文概要",
    "摘要",
    "一页看懂",
    "核心结论",
    "全文导读",
    "导读：",
)
AI_TIC_PHRASES: tuple[str, ...] = (
    "一句话结论",
    "要同时顾住哪",
    "要顾住哪",
    "真正的区别出在",
    "真正的差别出在",
    "必须分两层看清",
    "不能一刀切",
    "全部收束",
    "展现出",
    "固体薄膜系综",
    "前置假设",
)
AI_CIRCLED_ENUM_RE = re.compile(r"①[^②\n]{2,}②")
DEFENSIVE_AI_PAREN_RE = re.compile(r"[（(]\s*(?:注意(?:是|并非)|此处[^（）()\n]{1,20}特指)[^（）()\n]*[）)]")
TELEGRAPH_PLUS_FRAGMENT_RE = re.compile(r"[\u4e00-\u9fff0-9°%]{3,}\s*\+\s*[\u4e00-\u9fff]{2,}")
VISUAL_OBSERVATION_CUES: tuple[str, ...] = (
    "曲线", "实线", "虚线", "柱", "横轴", "纵轴", "上排", "下排",
    "分布", "峰值", "高于", "降到", "升到", "移到", "推开", "增大", "减小",
)
EVIDENCE_REASONING_CUES: tuple[str, ...] = (
    "说明", "证明", "证实", "表明", "意味着", "解释", "可以看到",
    "可以看出", "显示", "可见", "因此", "证据", "对比",
)
OVERVIEW_BANNED_CLUTTER_TERMS: tuple[str, ...] = (
    "Welch",
    "Mann–Whitney",
    "Mann-Whitney",
    "Holm",
    "Bonferroni",
    "置信区间",
    "标准误",
    "聚类",
    "差值之差",
    "p =",
    "p <",
    "p >",
    "±",
)
NARRATIVE_OFFLOADED_STAT_TERMS: tuple[str, ...] = (
    "Holm",
    "Bonferroni",
    "Mann–Whitney",
    "Mann-Whitney",
    "秩和检验",
    "聚类稳健",
    "差值之差",
    "置信区间",
)
META_COMPUTATIONAL_FRAMING_TERMS: tuple[str, ...] = (
    "主要计算分化",
    "计算分化",
    "模拟分化",
    "计算差异落在",
    "模拟差异落在",
    "构效分化",
    "统计分化",
    "关键结构–电子倾向",
    "静态结构–耦合候选解释",
)
SYNTHETIC_META_PROXY_COMPOUNDS: tuple[str, ...] = (
    "代理指标",
    "启发指标",
    "启发式指标",
    "损失权重",
    "暴露权重",
    "耦合暴露",
    "静态暴露",
    "双向混杂",
)
OPAQUE_STORYLINE_ABSTRACT_COMPOUNDS: tuple[str, ...] = (
    "极化对比度",
    "陷阱对比度",
    "深井对比度",
    "能级对比度",
    "电势对比度",
    "吸附对比度",
    "钝化对比度",
    "堆积拓扑",
    "踏脚石拓扑",
    "接触拓扑",
    "传荷拓扑",
    "配位拓扑",
    "网络拓扑",
    "溶剂化拓扑",
    "局部接触耦合",
    "异类耦合",
)
ABSTRACT_NOUN_STACK_CLAIM_RE = re.compile(
    r"(?:分化|差异|区别|成因)(?:主要)?(?:落在|取决于|归结为)[^。；！？\n①1]{1,14}[、][^。；！？\n①1]{1,18}(?:与|和|及)[^。；！？\n①1]{2,14}(?:上|之中)?[。（(]"
)


def audit_concrete_action_and_anti_abstract_jargon(
    storyline_blocks: list[str],
    misleading_lookalikes: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Block synthetic abstract noun-stacks, meta-proxy labels, and affirmed lookalike misconceptions in storyline blocks."""
    if not isinstance(storyline_blocks, list) or not isinstance(misleading_lookalikes, tuple):
        raise ValueError("storyline_blocks must be a list and misleading_lookalikes must be a tuple.")
    clean_blocks = [str(blk).strip() for blk in storyline_blocks if str(blk).strip()]
    if len(clean_blocks) < MIN_HEADER_CELLS:
        raise ValueError("storyline_blocks must contain at least one non-empty string.")
    joined = "\n".join(clean_blocks)

    for meta_tok in META_COMPUTATIONAL_FRAMING_TERMS:
        if meta_tok in joined:
            raise ValueError(f"Storyline uses meta-computational framing '{meta_tok}'; put physical entities as the subject.")
    for proxy_tok in SYNTHETIC_META_PROXY_COMPOUNDS:
        if proxy_tok in joined:
            raise ValueError(f"Storyline uses synthetic meta-proxy compound '{proxy_tok}'; name the direct physical quantity.")
    for opaque_tok in OPAQUE_STORYLINE_ABSTRACT_COMPOUNDS:
        if opaque_tok in joined:
            raise ValueError(f"Storyline uses compressed abstract compound '{opaque_tok}'; state concrete physical action/depth.")
    stack_hit = ABSTRACT_NOUN_STACK_CLAIM_RE.search(joined)
    if stack_hit is not None:
        raise ValueError(f"Storyline stacks bare abstract nouns ('{stack_hit.group(0)}'); explain each physical factor in natural connected sentences.")

    checked_lk = MIN_DIM_COUNT
    for raw_lk in misleading_lookalikes:
        lk_tok = str(raw_lk).strip()
        if len(lk_tok) < MIN_PLAIN_LABEL_CHARS:
            continue
        checked_lk = checked_lk + UNIT_STEP
        if pbbr.has_affirmed_misconception(joined, lk_tok):
            raise ValueError(f"Storyline affirms ambiguous lookalike phrase '{lk_tok}'; distinguish the true physical mechanism.")

    return {
        "concrete_storyline_valid": True,
        "storyline_blocks_checked": len(clean_blocks),
        "lookalikes_checked": checked_lk,
    }


def audit_natural_human_prose_and_anti_ai_tics(prose_blocks: list[str]) -> dict[str, Any]:
    """Block AI rhetorical self-Q&A, finger-counting templates, defensive parentheticals, and '+' telegraph fragments."""
    if not isinstance(prose_blocks, list):
        raise ValueError("prose_blocks must be a list of strings.")
    clean_blocks = [str(blk).strip() for blk in prose_blocks if str(blk).strip()]
    if len(clean_blocks) < MIN_HEADER_CELLS:
        raise ValueError("prose_blocks must contain at least one non-empty string.")
    joined = "\n".join(clean_blocks)

    for tic in AI_TIC_PHRASES:
        if tic in joined:
            raise ValueError(f"Prose contains AI rhetoric or translationese '{tic}'; rewrite in calm, natural human Chinese.")
    if AI_CIRCLED_ENUM_RE.search(joined) is not None:
        raise ValueError("Prose uses inline '①...②...' finger-counting template; connect ideas naturally across sentences.")
    if DEFENSIVE_AI_PAREN_RE.search(joined) is not None:
        raise ValueError("Prose contains defensive parenthetical disclaimer; state the positive physical fact directly in the main clause.")
    if TELEGRAPH_PLUS_FRAGMENT_RE.search(joined) is not None:
        raise ValueError("Prose or table squeezes Chinese clauses with '+' telegraph fragments; write complete natural clauses.")

    return {
        "natural_human_prose_valid": True,
        "blocks_checked": len(clean_blocks),
    }


def audit_split_figures_and_standalone_methods(
    storyline_items: list[dict[str, str]],
    methods_blocks: list[str],
    require_standalone_methods: bool = False,
) -> dict[str, Any]:
    """Enforce standalone single-argument figures explained plainly in context plus a dedicated '计算方法' section."""
    if not isinstance(storyline_items, list) or not isinstance(methods_blocks, list) or not isinstance(require_standalone_methods, bool):
        raise ValueError("storyline_items and methods_blocks must be lists and require_standalone_methods must be a bool.")

    methods_txt = "\n".join(str(b).strip() for b in methods_blocks if str(b).strip())
    methods_present = len(methods_txt) >= MIN_METHODS_SECTION_CHARS
    if require_standalone_methods and not methods_present:
        raise ValueError("Missing or too-brief standalone '计算方法' section; separate 'how it was calculated' from mechanism storyline.")

    all_story_paras: list[str] = []
    for raw_it in storyline_items:
        if not isinstance(raw_it, dict):
            raise ValueError("Each storyline_items entry must be a dict with 'kind' and 'text'.")
        if raw_it.get("kind") == "p" and str(raw_it.get("text", "")).strip():
            all_story_paras.append(str(raw_it.get("text", "")).strip())

    prev_was_fig = False
    fig_count = MIN_DIM_COUNT
    for it in storyline_items:
        kind = str(it.get("kind", "")).strip()
        txt = str(it.get("text", "")).strip()
        if not txt:
            continue
        if kind == "fig_cap":
            if prev_was_fig:
                raise ValueError("Consecutive figures appear without an intervening plain-language explanation paragraph.")
            if COMPOSITE_SUBPANEL_CAPTION_RE.search(txt) is not None:
                raise ValueError("Composite multi-panel figure detected; split into standalone single-argument figures placed at each point.")
            fig_m = FIG_CAPTION_HEAD_RE.match(txt)
            if fig_m is None:
                raise ValueError(f"Invalid figure caption header: '{txt}'.")
            fig_num = fig_m.group(UNIT_STEP)
            citing = [p for p in all_story_paras if f"图 {fig_num}" in p or f"图{fig_num}" in p]
            citing_txt = "\n".join(citing)
            if len(citing_txt) < MIN_FIG_DISCUSSION_CHARS:
                raise ValueError(f"Figure 图 {fig_num} lacks a substantive plain-language explanation in the storyline.")
            combined_txt = citing_txt + "\n" + txt
            has_vis = any(vc in citing_txt for vc in VISUAL_OBSERVATION_CUES)
            has_reason = any(rc in combined_txt for rc in EVIDENCE_REASONING_CUES)
            if not has_vis or not has_reason:
                raise ValueError(f"Figure 图 {fig_num} explanation must state both what is visually observed and why it serves as evidence.")
            prev_was_fig = True
            fig_count = fig_count + UNIT_STEP
        elif kind == "p":
            prev_was_fig = False

    return {
        "split_figures_and_methods_valid": True,
        "figures_verified": fig_count,
        "standalone_methods_present": methods_present,
        "methods_chars": len(methods_txt),
    }


def audit_executive_overview_plainness(
    overview_blocks: list[str],
    require_overview: bool = False,
) -> dict[str, Any]:
    """Enforce a concise, zero-clutter Page-1 plain-language overview before Section 1."""
    if not isinstance(overview_blocks, list) or not isinstance(require_overview, bool):
        raise ValueError("overview_blocks must be a list and require_overview must be a bool.")
    ov_txt = "\n".join(str(b).strip() for b in overview_blocks if str(b).strip())
    ov_len = len(ov_txt)
    if ov_len == MIN_DIM_COUNT:
        if require_overview:
            raise ValueError("Missing Page-1 plain-language overview block before Section 1.")
        return {"executive_overview_valid": True, "overview_present": False, "overview_chars": MIN_DIM_COUNT}
    if ov_len < MIN_OVERVIEW_CHARS or ov_len > MAX_OVERVIEW_CHARS:
        raise ValueError(
            f"Page-1 overview length ({ov_len} chars) must stay within [{MIN_OVERVIEW_CHARS}, {MAX_OVERVIEW_CHARS}]."
        )
    if "[" in ov_txt or "]" in ov_txt:
        raise ValueError("Page-1 overview forbids square-bracket nested glosses '[...]'.")
    spans = PAREN_PAIR_RE.findall(ov_txt)
    if len(spans) > MAX_OVERVIEW_PARENS or any(len(sp) > MAX_PAREN_SPAN_CHARS for sp in spans):
        raise ValueError("Page-1 overview exceeds parenthetical count/length budget; keep plain prose uninterrupted.")
    for term in OVERVIEW_BANNED_CLUTTER_TERMS + HEAVY_QC_SOLVER_JARGON_TERMS:
        if term in ov_txt:
            raise ValueError(f"Page-1 overview contains statistical/solver clutter '{term}'; defer to main tables/Section 5.")
    return {"executive_overview_valid": True, "overview_present": True, "overview_chars": ov_len}


def _is_narrative_storyline_para(txt: str) -> bool:
    if not txt:
        return False
    if "。" not in txt and len(txt) <= MAX_SECTION_HEADING_CHARS:
        if TOP_NUMBERED_HEADING_RE.match(txt) is not None or SUBSECTION_HEADING_RE.match(txt) is not None:
            return False
    return CAPTION_OR_TABLE_TITLE_RE.match(txt) is None


def audit_narrative_anti_bloat_and_offloading(pre_boundary_paragraphs: list[str]) -> dict[str, Any]:
    """Prevent second-order Goodhart prose bloat and inline statistical-hedging walls in Sections 1..N-1."""
    if not isinstance(pre_boundary_paragraphs, list):
        raise ValueError("pre_boundary_paragraphs must be a list of paragraph strings.")
    checked = MIN_DIM_COUNT
    storyline_chars = MIN_DIM_COUNT
    for raw_p in pre_boundary_paragraphs:
        txt = str(raw_p).strip()
        if not _is_narrative_storyline_para(txt):
            continue
        p_len = len(txt)
        if p_len > MAX_NARRATIVE_PARA_CHARS:
            raise ValueError(f"Narrative paragraph ({p_len} chars) exceeds {MAX_NARRATIVE_PARA_CHARS}-char anti-bloat cap.")
        if "[" in txt or "]" in txt:
            raise ValueError("Narrative paragraph forbids nested square-bracket hedges '[...]'; move caveats to Section 5.")
        spans = PAREN_PAIR_RE.findall(txt)
        if len(spans) > MAX_PARENS_PER_NARRATIVE_PARA or any(len(sp) > MAX_PAREN_SPAN_CHARS for sp in spans):
            raise ValueError("Narrative paragraph exceeds parenthetical count/length cap; offload caveats to Section 5/Appendix.")
        for st_term in NARRATIVE_OFFLOADED_STAT_TERMS:
            if st_term in txt:
                raise ValueError(f"Statistical-hedging term '{st_term}' belongs in the final Boundary section or Appendix.")
        checked = checked + UNIT_STEP
        storyline_chars = storyline_chars + p_len
    if checked == MIN_DIM_COUNT:
        raise ValueError("pre_boundary_paragraphs must contain at least one narrative storyline paragraph.")
    if storyline_chars > MAX_STORYLINE_PROSE_CHARS:
        raise ValueError(f"Storyline prose total ({storyline_chars} chars) exceeds {MAX_STORYLINE_PROSE_CHARS}-char budget.")
    return {
        "narrative_anti_bloat_valid": True,
        "narrative_paragraphs_checked": checked,
        "storyline_prose_chars": storyline_chars,
    }


def _is_top_section_heading(txt: str) -> bool:
    return bool(txt and TOP_NUMBERED_HEADING_RE.match(txt) is not None and "。" not in txt and len(txt) <= MAX_SECTION_HEADING_CHARS)


def _is_boundary_section_heading(txt: str) -> bool:
    return _is_top_section_heading(txt) and any(kw in txt for kw in BOUNDARY_SECTION_TITLE_KEYWORDS)


def _is_methods_section_heading(txt: str) -> bool:
    return _is_top_section_heading(txt) and any(kw in txt for kw in METHODS_SECTION_TITLE_KEYWORDS)


def _collect_main_vs_appendix(doc: Document) -> dict[str, Any]:
    all_blocks: list[str] = []
    main_blocks: list[str] = []
    storyline_blocks: list[str] = []
    storyline_items: list[dict[str, str]] = []
    methods_blocks: list[str] = []
    appendix_blocks: list[str] = []
    main_paragraphs: list[str] = []
    overview_blocks: list[str] = []
    main_table_headers: list[list[str]] = []
    intuition_paras: list[str] = []
    evidence_paras: list[str] = []
    has_appendix = False
    in_appendix = False
    in_methods_sec = False
    in_boundary_sec = False
    seen_first_sec = False
    first_sec_idx = MIN_DIM_COUNT
    methods_sec_idx = -UNIT_STEP
    main_eqs = 0
    app_eqs = 0

    for child in doc.element.body:
        tag_local = child.tag.rsplit("}", 1)[-1]
        if tag_local == "p":
            txt = pbbr.extract_xml_leaf_text(child)
            if txt.startswith(APPENDIX_MARKER):
                has_appendix = True
                in_appendix = True
            if txt:
                all_blocks.append(txt)
                if in_appendix:
                    appendix_blocks.append(txt)
                else:
                    if _is_boundary_section_heading(txt):
                        in_boundary_sec = True
                        in_methods_sec = False
                    elif _is_methods_section_heading(txt):
                        in_methods_sec = True
                        if methods_sec_idx < MIN_DIM_COUNT:
                            methods_sec_idx = len(main_paragraphs)
                    elif _is_top_section_heading(txt):
                        in_methods_sec = False
                    if not seen_first_sec and _is_top_section_heading(txt):
                        seen_first_sec = True
                        first_sec_idx = len(main_paragraphs)
                    elif not seen_first_sec and any(txt.startswith(pfx) for pfx in OVERVIEW_PARA_PREFIXES):
                        overview_blocks.append(txt)
                    main_blocks.append(txt)
                    main_paragraphs.append(txt)
                    if in_methods_sec and not _is_methods_section_heading(txt):
                        methods_blocks.append(txt)
                    if not in_methods_sec and not in_boundary_sec:
                        storyline_blocks.append(txt)
                        if seen_first_sec:
                            if FIG_CAPTION_HEAD_RE.match(txt) is not None:
                                storyline_items.append({"kind": "fig_cap", "text": txt})
                            elif _is_narrative_storyline_para(txt):
                                storyline_items.append({"kind": "p", "text": txt})
                    if PLAIN_INTUITION_PREFIX in txt:
                        intuition_paras.append(txt)
                    if QUANT_EVIDENCE_PREFIX in txt:
                        evidence_paras.append(txt)
        elif tag_local == "tbl":
            trs = child.findall(".//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tr")
            prev_main_len = len(main_blocks)
            first_row_cells = _extract_table_rows(trs, in_appendix, all_blocks, main_blocks, appendix_blocks)
            if not in_appendix and in_methods_sec and not in_boundary_sec:
                methods_blocks.extend(main_blocks[prev_main_len:])
            if not in_appendix and not in_methods_sec and not in_boundary_sec:
                storyline_blocks.extend(main_blocks[prev_main_len:])
            if not in_appendix and not seen_first_sec and (len(trs) == UNIT_STEP or len(first_row_cells) == UNIT_STEP):
                overview_blocks.extend(main_blocks[prev_main_len:])
            if not in_appendix and len(trs) >= MIN_TABLE_DIM and len(first_row_cells) >= MIN_TABLE_DIM:
                main_table_headers.append(first_row_cells)

        eq_cnt = len(child.findall(".//{http://schemas.openxmlformats.org/officeDocument/2006/math}oMathPara"))
        if eq_cnt > 0:
            app_eqs += eq_cnt if in_appendix else 0
            main_eqs += 0 if in_appendix else eq_cnt

    for sec in doc.sections:
        for p in list(sec.header.paragraphs) + list(sec.footer.paragraphs):
            all_blocks.append(p.text)

    return {
        "all_blocks": all_blocks,
        "main_blocks": main_blocks,
        "storyline_blocks": storyline_blocks,
        "storyline_items": storyline_items,
        "methods_blocks": methods_blocks,
        "methods_sec_idx": methods_sec_idx,
        "appendix_blocks": appendix_blocks,
        "main_paragraphs": main_paragraphs,
        "overview_blocks": overview_blocks,
        "first_sec_idx": first_sec_idx,
        "main_table_headers": main_table_headers,
        "intuition_paras": intuition_paras,
        "evidence_paras": evidence_paras,
        "has_appendix": has_appendix,
        "main_eqs": main_eqs,
        "app_eqs": app_eqs,
    }


def _extract_table_rows(
    trs: list[Any],
    in_appendix: bool,
    all_blocks: list[str],
    main_blocks: list[str],
    appendix_blocks: list[str],
) -> list[str]:
    first_row_cells: list[str] = []
    for r_idx, tr in enumerate(trs):
        cells = [
            pbbr.extract_xml_leaf_text(tc)
            for tc in tr.findall("./{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tc")
        ]
        if r_idx == 0:
            first_row_cells = cells
        joined_row = " | ".join(c for c in cells if c)
        if joined_row:
            all_blocks.append(joined_row)
            if in_appendix:
                appendix_blocks.append(joined_row)
            else:
                main_blocks.append(joined_row)
    return first_row_cells


def _load_optional_commitments(commitments_path: Path | None) -> dict[str, Any] | None:
    if commitments_path is None:
        return None
    return json.loads(Path(commitments_path).read_text(encoding="utf-8"))


def _run_scope_and_ledger_checks(
    region: dict[str, Any],
    docx_path: Path,
    onboarded: list[str],
    analogy_ledger_path: Path | None,
    semantics_ledger_path: Path | None,
    blind_receipt_path: Path | None,
    commitments: dict[str, Any] | None,
    cli_scope_acronyms: tuple[str, ...],
    cli_scope_terms: tuple[str, ...],
) -> tuple[list[str], int, int, bool]:
    failures: list[str] = []
    scope_acronyms_checked = 0
    scope_acronyms: tuple[str, ...] = cli_scope_acronyms
    scope_terms: tuple[str, ...] = cli_scope_terms
    enforce_whitelist = bool(cli_scope_acronyms)

    if isinstance(commitments, dict):
        if "in_scope_acronyms" not in commitments or not isinstance(commitments.get("in_scope_acronyms"), list):
            failures.append("scope_purity: author_commitments must declare an 'in_scope_acronyms' list")
        else:
            scope_acronyms = tuple(commitments.get("in_scope_acronyms", ())) + cli_scope_acronyms
            scope_terms = tuple(commitments.get("in_scope_domain_terms", ())) + cli_scope_terms
            enforce_whitelist = True

    if not failures:
        try:
            sp_res = audit_project_scope_purity(
                region["main_blocks"],
                onboarded,
                in_scope_acronyms=scope_acronyms,
                in_scope_domain_terms=scope_terms,
                enforce_acronym_whitelist=enforce_whitelist,
            )
            scope_acronyms_checked = int(sp_res["scoped_acronyms_checked"])
        except ValueError as err:
            failures.append(f"scope_purity: {err}")

    if analogy_ledger_path is not None:
        try:
            audit_analogy_to_observable_alignment(json.loads(Path(analogy_ledger_path).read_text(encoding="utf-8")))
        except (ValueError, json.JSONDecodeError) as err:
            failures.append(f"analogy_alignment: {err}")

    sem_verified = 0
    sem_lookalikes: tuple[str, ...] = ()
    if semantics_ledger_path is not None:
        try:
            s_res = audit_observable_semantics_ledger(
                json.loads(Path(semantics_ledger_path).read_text(encoding="utf-8")),
                region["main_blocks"],
            )
            sem_verified = int(s_res["observables_verified"])
            sem_lookalikes = tuple(s_res["misleading_lookalikes"])
        except (ValueError, json.JSONDecodeError) as err:
            failures.append(f"semantics_ledger: {err}")

    blind_ok = False
    if blind_receipt_path is not None:
        if commitments is None:
            failures.append("blind_reader: --author-commitments is required alongside --blind-receipt")
        else:
            try:
                ext = pbbr.extract_appendix_blinded_main_body(docx_path)
                receipt = json.loads(Path(blind_receipt_path).read_text(encoding="utf-8"))
                pbbr.audit_anti_collusion_blind_reader_receipt(receipt, ext["blinded_main_sha256"], commitments)
                blind_ok = True
            except (ValueError, json.JSONDecodeError) as err:
                failures.append(f"blind_reader: {err}")
    return failures, scope_acronyms_checked, sem_verified, blind_ok, sem_lookalikes


def _run_reconciliation_and_convergence_gates(
    region: dict[str, Any],
    docx_path: Path,
    reconciliation_ledger_path: Path | None,
    reconciliation_workspace: Path | None,
    convergence_ledger_path: Path | None,
    baseline_audited_docx_path: Path | None,
) -> tuple[list[str], dict[str, Any], Path]:
    failures: list[str] = []
    meta: dict[str, Any] = {
        "prewriting_reconciliation_checks": 0,
        "convergence_rounds_verified": 0,
        "delta_closeout_verified": False,
    }
    receipt_docx_target = Path(docx_path)

    if reconciliation_ledger_path is not None:
        try:
            rec_obj = json.loads(Path(reconciliation_ledger_path).read_text(encoding="utf-8"))
            rec_res = pbrc.audit_prewriting_reconciliation_ledger(
                rec_obj,
                region["all_blocks"],
                workspace_dir=reconciliation_workspace,
            )
            meta["prewriting_reconciliation_checks"] = int(rec_res["total_checks"])
        except (ValueError, json.JSONDecodeError, OSError) as err:
            failures.append(f"prewriting_reconciliation: {err}")

    if baseline_audited_docx_path is not None and convergence_ledger_path is None:
        failures.append("convergence_ledger: --convergence-ledger is required alongside --baseline-audited-docx")
    elif convergence_ledger_path is not None:
        try:
            conv_obj = json.loads(Path(convergence_ledger_path).read_text(encoding="utf-8"))
            base_doc_p = Path(baseline_audited_docx_path) if baseline_audited_docx_path is not None else Path(docx_path)
            if not base_doc_p.is_file():
                raise ValueError(f"Baseline audited DOCX not found: {base_doc_p}")
            base_reg = _collect_main_vs_appendix(Document(str(base_doc_p)))
            dc_res = pbrc.verify_bounded_delta_closeout(base_reg["all_blocks"], region["all_blocks"], conv_obj)
            meta["convergence_rounds_verified"] = int(dc_res["full_llm_rounds"])
            meta["delta_closeout_verified"] = True
            receipt_docx_target = base_doc_p
        except (ValueError, json.JSONDecodeError, OSError) as err:
            failures.append(f"convergence_and_delta_closeout: {err}")

    return failures, meta, receipt_docx_target


def _run_evidence_and_audit_gates(
    region: dict[str, Any],
    docx_path: Path,
    admissibility_ledger_path: Path | None,
    subgroup_ledger_path: Path | None,
    physics_redteam_receipt_path: Path | None,
    hetero_review_receipt_path: Path | None,
    companion_quarantine_path: Path | None,
    admissibility_mode: str,
) -> tuple[list[str], dict[str, Any]]:
    failures: list[str] = []
    meta: dict[str, Any] = {
        "admitted_evidence_checked": 0,
        "excluded_evidence_quarantined": 0,
        "subgroup_splits_verified": 0,
        "physics_redteam_verified": False,
        "heterogeneous_dual_review_verified": False,
    }
    docx_sha = hashlib.sha256(Path(docx_path).read_bytes()).hexdigest().lower()
    adm_sha = ""
    comp_txt = Path(companion_quarantine_path).read_text(encoding="utf-8") if companion_quarantine_path is not None else ""

    if admissibility_ledger_path is not None:
        try:
            adm_bytes = Path(admissibility_ledger_path).read_bytes()
            adm_sha = hashlib.sha256(adm_bytes).hexdigest().lower()
            adm_res = pbeg.audit_evidence_admissibility_and_quarantine(
                json.loads(adm_bytes.decode("utf-8")),
                region["main_blocks"],
                region["appendix_blocks"],
                mode=admissibility_mode,
                companion_quarantine_text=comp_txt,
            )
            meta["admitted_evidence_checked"] = int(adm_res["admitted_count"])
            meta["excluded_evidence_quarantined"] = int(adm_res["excluded_count"])
        except (ValueError, json.JSONDecodeError) as err:
            failures.append(f"evidence_admissibility: {err}")

    if subgroup_ledger_path is not None:
        try:
            sg_res = pbeg.audit_hierarchical_subgroup_contrasts(
                json.loads(Path(subgroup_ledger_path).read_text(encoding="utf-8")),
                region["main_blocks"],
            )
            meta["subgroup_splits_verified"] = int(sg_res["splits_verified"])
        except (ValueError, json.JSONDecodeError) as err:
            failures.append(f"subgroup_contrasts: {err}")

    if physics_redteam_receipt_path is not None:
        if not adm_sha:
            failures.append("physics_redteam: --admissibility-ledger is required alongside --physics-redteam-receipt")
        else:
            try:
                pbeg.audit_code_grounded_physics_redteam_receipt(
                    json.loads(Path(physics_redteam_receipt_path).read_text(encoding="utf-8")),
                    docx_sha,
                    adm_sha,
                )
                meta["physics_redteam_verified"] = True
            except (ValueError, json.JSONDecodeError) as err:
                failures.append(f"physics_redteam: {err}")

    if hetero_review_receipt_path is not None:
        if not adm_sha:
            failures.append("heterogeneous_review: --admissibility-ledger is required alongside --hetero-review-receipt")
        else:
            try:
                pbeg.audit_heterogeneous_dual_final_review(
                    json.loads(Path(hetero_review_receipt_path).read_text(encoding="utf-8")),
                    docx_sha,
                    adm_sha,
                )
                meta["heterogeneous_dual_review_verified"] = True
            except (ValueError, json.JSONDecodeError) as err:
                failures.append(f"heterogeneous_review: {err}")

    return failures, meta


def _run_readability_anti_bloat_checks(
    region: dict[str, Any],
    b_start: int,
    require_full_self_audit: bool,
    misleading_lookalikes: tuple[str, ...] = (),
) -> tuple[list[str], dict[str, Any]]:
    failures: list[str] = []
    meta: dict[str, Any] = {
        "overview_present": False,
        "overview_chars": MIN_DIM_COUNT,
        "narrative_paragraphs_checked": MIN_DIM_COUNT,
        "storyline_prose_chars": MIN_DIM_COUNT,
        "concrete_storyline_blocks_checked": MIN_DIM_COUNT,
        "natural_human_prose_blocks_checked": MIN_DIM_COUNT,
        "split_figures_verified": MIN_DIM_COUNT,
        "standalone_methods_present": False,
    }
    try:
        ov_res = audit_executive_overview_plainness(
            region["overview_blocks"],
            require_overview=require_full_self_audit,
        )
        meta["overview_present"] = bool(ov_res["overview_present"])
        meta["overview_chars"] = int(ov_res["overview_chars"])
    except ValueError as err:
        failures.append(f"executive_overview: {err}")

    first_idx = int(region["first_sec_idx"])
    m_idx = int(region["methods_sec_idx"])
    story_end = min(m_idx, b_start) if m_idx >= MIN_DIM_COUNT else b_start
    pre_boundary = region["main_paragraphs"][first_idx:story_end]
    try:
        nb_res = audit_narrative_anti_bloat_and_offloading(pre_boundary)
        meta["narrative_paragraphs_checked"] = int(nb_res["narrative_paragraphs_checked"])
        meta["storyline_prose_chars"] = int(nb_res["storyline_prose_chars"])
    except ValueError as err:
        failures.append(f"narrative_anti_bloat: {err}")

    try:
        cs_res = audit_concrete_action_and_anti_abstract_jargon(
            region["storyline_blocks"],
            misleading_lookalikes=misleading_lookalikes,
        )
        meta["concrete_storyline_blocks_checked"] = int(cs_res["storyline_blocks_checked"])
    except ValueError as err:
        failures.append(f"concrete_storyline: {err}")

    try:
        hp_res = audit_natural_human_prose_and_anti_ai_tics(region["storyline_blocks"])
        meta["natural_human_prose_blocks_checked"] = int(hp_res["blocks_checked"])
    except ValueError as err:
        failures.append(f"natural_human_prose: {err}")

    try:
        sf_res = audit_split_figures_and_standalone_methods(
            region["storyline_items"],
            region["methods_blocks"],
            require_standalone_methods=require_full_self_audit,
        )
        meta["split_figures_verified"] = int(sf_res["figures_verified"])
        meta["standalone_methods_present"] = bool(sf_res["standalone_methods_present"])
    except ValueError as err:
        failures.append(f"split_figures_and_methods: {err}")

    return failures, meta


def audit_docx_plain_brief_file(
    docx_path: Path,
    system_regime: str = DEFAULT_SYSTEM_REGIME,
    extra_banned: tuple[str, ...] = (),
    extra_exempt: tuple[str, ...] = (),
    in_scope_acronyms: tuple[str, ...] = (),
    in_scope_domain_terms: tuple[str, ...] = (),
    analogy_ledger_path: Path | None = None,
    semantics_ledger_path: Path | None = None,
    blind_receipt_path: Path | None = None,
    commitments_path: Path | None = None,
    admissibility_ledger_path: Path | None = None,
    subgroup_ledger_path: Path | None = None,
    physics_redteam_receipt_path: Path | None = None,
    hetero_review_receipt_path: Path | None = None,
    companion_quarantine_path: Path | None = None,
    admissibility_mode: str = "collaborator_brief",
    require_full_self_audit: bool = False,
    reconciliation_ledger_path: Path | None = None,
    reconciliation_workspace: Path | None = None,
    convergence_ledger_path: Path | None = None,
    baseline_audited_docx_path: Path | None = None,
) -> dict[str, Any]:
    """Run all rc.23 cognitive-alignment, prewriting-reconciliation, 2-round convergence, and dual-hetero gates."""
    path = Path(docx_path)
    if not path.is_file():
        raise FileNotFoundError(f"DOCX file not found: {path}")

    commitments: dict[str, Any] | None = None
    failures: list[str] = []
    try:
        commitments = _load_optional_commitments(commitments_path)
    except (ValueError, json.JSONDecodeError) as err:
        failures.append(f"author_commitments: {err}")

    merged_exempt = tuple(extra_exempt) + tuple(
        commitments.get("exempt_acronyms", ()) if isinstance(commitments, dict) else ()
    )
    region = _collect_main_vs_appendix(Document(str(path)))
    lex = audit_banned_and_misconception_lexicon(
        region["all_blocks"], system_regime=system_regime, extra_banned=extra_banned, fail_on_hit=False
    )
    if lex["hits"]:
        failures.append(f"forbidden_terms: {', '.join(sorted({str(h['term']) for h in lex['hits']}))}")

    for fn_call, tag in (
        (lambda: audit_appendix_declutter_contract(region["main_eqs"], region["app_eqs"], region["has_appendix"]), "appendix_declutter"),
        (lambda: audit_table_header_units(region["main_table_headers"]), "table_header_units"),
    ):
        try:
            fn_call()
        except ValueError as err:
            failures.append(f"{tag}: {err}")

    if region["intuition_paras"]:
        try:
            audit_intuition_paragraph_jargon_density(region["intuition_paras"])
        except ValueError as err:
            failures.append(f"intuition_jargon: {err}")

    storyline_num_hits = NUMERIC_EVIDENCE_RE.findall("\n".join(region["storyline_blocks"]))
    if len(storyline_num_hits) < MIN_NUMERIC_TOKENS:
        failures.append("missing_quantitative_evidence: storyline needs quantitative disk-backed numbers")

    onboarded: list[str] = []
    try:
        acr_res = audit_first_use_acronym_onboarding(region["storyline_blocks"], extra_exempt=merged_exempt)
        onboarded = list(acr_res["onboarded_acronyms"])
    except ValueError as err:
        failures.append(f"acronym_onboarding: {err}")

    boundary_items_checked = 0
    b_start = len(region["main_paragraphs"])
    try:
        bp_res = audit_scope_boundary_placement_and_itemization(region["main_paragraphs"])
        boundary_items_checked = int(bp_res["boundary_items_count"])
        b_start = int(bp_res["boundary_section_index"])
    except ValueError as err:
        failures.append(f"boundary_placement: {err}")

    rc_failures, rc_meta, receipt_docx_target = _run_reconciliation_and_convergence_gates(
        region,
        path,
        reconciliation_ledger_path,
        reconciliation_workspace,
        convergence_ledger_path,
        baseline_audited_docx_path,
    )
    failures.extend(rc_failures)

    opt_failures, scope_acronyms_checked, sem_verified, blind_ok, sem_lookalikes = _run_scope_and_ledger_checks(
        region, receipt_docx_target, onboarded, analogy_ledger_path, semantics_ledger_path,
        blind_receipt_path, commitments, in_scope_acronyms, in_scope_domain_terms,
    )
    commit_lookalikes = tuple(
        commitments.get("misleading_lookalike_terms", ()) if isinstance(commitments, dict) else ()
    )
    rb_failures, rb_meta = _run_readability_anti_bloat_checks(
        region, b_start, require_full_self_audit, misleading_lookalikes=sem_lookalikes + commit_lookalikes
    )
    failures.extend(rb_failures)
    failures.extend(opt_failures)

    ev_failures, ev_meta = _run_evidence_and_audit_gates(
        region, receipt_docx_target, admissibility_ledger_path, subgroup_ledger_path,
        physics_redteam_receipt_path, hetero_review_receipt_path,
        companion_quarantine_path, admissibility_mode,
    )
    failures.extend(ev_failures)

    if require_full_self_audit:
        req_pairs = (
            ("analogy_ledger", analogy_ledger_path),
            ("semantics_ledger", semantics_ledger_path),
            ("blind_receipt", blind_receipt_path),
            ("author_commitments", commitments_path),
            ("admissibility_ledger", admissibility_ledger_path),
            ("subgroup_ledger", subgroup_ledger_path),
            ("physics_redteam_receipt", physics_redteam_receipt_path),
            ("hetero_review_receipt", hetero_review_receipt_path),
        )
        missing = [k for k, v in req_pairs if v is None]
        if missing:
            failures.append(f"require_full_self_audit missing required inputs: {', '.join(missing)}")

    return {
        "pass": len(failures) == 0,
        "docx_path": str(path),
        "system_regime": system_regime,
        "lexicon_hit_count": int(lex["hit_count"]),
        "intuition_paragraphs_checked": len(region["intuition_paras"]),
        "main_tables_checked": len(region["main_table_headers"]),
        "onboarded_acronyms": onboarded,
        "scope_acronyms_checked": scope_acronyms_checked,
        "boundary_items_checked": boundary_items_checked,
        "semantics_observables_verified": sem_verified,
        "main_display_eq_count": region["main_eqs"],
        "appendix_display_eq_count": region["app_eqs"],
        "has_appendix": region["has_appendix"],
        "blind_reader_verified": blind_ok,
        **rb_meta,
        **ev_meta,
        **rc_meta,
        "failures": failures,
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for auditing collaborator plain-language mechanism brief DOCX files."""
    parser = argparse.ArgumentParser(description="Audit collaborator plain-language mechanism brief DOCX files (rc.23).")
    parser.add_argument("--docx", type=Path, required=True)
    parser.add_argument("--regime", default=DEFAULT_SYSTEM_REGIME, choices=sorted(VALID_SYSTEM_REGIMES))
    parser.add_argument("--extra-banned", nargs="*", default=[])
    parser.add_argument("--extra-exempt", nargs="*", default=[])
    parser.add_argument("--in-scope-acronyms", nargs="*", default=[])
    parser.add_argument("--in-scope-terms", nargs="*", default=[])
    parser.add_argument("--analogy-ledger", type=Path, default=None)
    parser.add_argument("--semantics-ledger", type=Path, default=None)
    parser.add_argument("--blind-receipt", type=Path, default=None)
    parser.add_argument("--author-commitments", type=Path, default=None)
    parser.add_argument("--admissibility-ledger", type=Path, default=None)
    parser.add_argument("--subgroup-ledger", type=Path, default=None)
    parser.add_argument("--physics-redteam-receipt", type=Path, default=None)
    parser.add_argument("--hetero-review-receipt", type=Path, default=None)
    parser.add_argument("--companion-quarantine", type=Path, default=None)
    parser.add_argument("--admissibility-mode", default="collaborator_brief", choices=sorted(pbeg.VALID_ADMISSIBILITY_MODES))
    parser.add_argument("--reconciliation-ledger", type=Path, default=None)
    parser.add_argument("--reconciliation-workspace", type=Path, default=None)
    parser.add_argument("--convergence-ledger", type=Path, default=None)
    parser.add_argument("--baseline-audited-docx", type=Path, default=None)
    parser.add_argument("--require-full-self-audit", action="store_true")
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args(argv)

    result = audit_docx_plain_brief_file(
        args.docx,
        system_regime=args.regime,
        extra_banned=tuple(args.extra_banned),
        extra_exempt=tuple(args.extra_exempt),
        in_scope_acronyms=tuple(args.in_scope_acronyms),
        in_scope_domain_terms=tuple(args.in_scope_terms),
        analogy_ledger_path=args.analogy_ledger,
        semantics_ledger_path=args.semantics_ledger,
        blind_receipt_path=args.blind_receipt,
        commitments_path=args.author_commitments,
        admissibility_ledger_path=args.admissibility_ledger,
        subgroup_ledger_path=args.subgroup_ledger,
        physics_redteam_receipt_path=args.physics_redteam_receipt,
        hetero_review_receipt_path=args.hetero_review_receipt,
        companion_quarantine_path=args.companion_quarantine,
        admissibility_mode=args.admissibility_mode,
        require_full_self_audit=args.require_full_self_audit,
        reconciliation_ledger_path=args.reconciliation_ledger,
        reconciliation_workspace=args.reconciliation_workspace,
        convergence_ledger_path=args.convergence_ledger,
        baseline_audited_docx_path=args.baseline_audited_docx,
    )
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.json_out is not None:
        args.json_out.write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
