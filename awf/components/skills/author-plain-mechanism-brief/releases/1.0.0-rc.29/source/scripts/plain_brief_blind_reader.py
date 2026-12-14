#!/usr/bin/env python3
"""
Appendix-Blinded Zero-Context Closed-Book Reader Verification Engine
for AWF skill.author-plain-mechanism-brief@1.0.0-rc.7.

Domain-agnostic across computational chemistry, catalysis, interfaces, materials,
lithography, and molecular biophysics:
1. Extracts ONLY main-body text/tables strictly BEFORE the Appendix ('附录') heading.
2. Builds neutral closed-book 5-question prompts with configurable experimentalist personas.
3. Enforces SHA256 binding, zero coaching, regime misconception guards, zero hard jargon/
   unit/out-of-scope foil/upfront disclaimer/contradiction errors (Q4 == []), and verified
   itemized open boundaries at the end of main body (Q5).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

from docx import Document

APPENDIX_MARKER = "附录"
EXPECTED_ISOLATION_MODE = "ISOLATED_ZERO_CONTEXT_SUBAGENT"
DEFAULT_SYSTEM_REGIME = "general_scientific"
DEFAULT_DOMAIN_PERSONA = "general_experimentalist"

MIN_BLINDED_MAIN_CHARS = 120
MIN_BLIND_PROMPT_CHARS = 40
MIN_LEAK_TOKEN_CHARS = 8
MIN_Q1_CHARS = 30
MIN_Q2_COUNT = 2
MIN_Q2_ITEM_CHARS = 20
MIN_Q3_CHARS = 20
MIN_Q5_COUNT = 1
MIN_Q5_ITEM_CHARS = 12
ZERO_INDEX = 0

NEGATION_MARKERS: tuple[str, ...] = (
    "不存在",
    "并非",
    "不是",
    "并无",
    "没有",
    "不含",
    "区别于",
    "不同于",
    "有别于",
    "而非",
    "绝非",
    "不具有",
)
CLAUSE_SPLIT_RE = re.compile(r"[，。；！？,.;!?（）()]+|(?:但是|然而|而是)")

DOMAIN_PERSONA_PRESETS: dict[str, str] = {
    "general_experimentalist": (
        "你是一位长期从事一线合成、材料制备或物性表征的实验合作者，"
        "完全没有看过本文背后的任何理论计算输入输出日志或未公开原稿。"
    ),
    "catalysis_and_electrochemistry": (
        "你是一位多相催化与电合成方向的实验研究员，"
        "完全没有看过本文背后的任何量子化学或第一性原理计算日志。"
    ),
    "perovskite_and_interfaces": (
        "你是一位光电薄膜、自组装单分子层与器件界面方向的实验研究员，"
        "完全没有看过本文背后的任何多尺度界面模拟日志。"
    ),
    "organic_optoelectronics": (
        "你是一位有机合成与光电器件方向的实验研究员，"
        "完全没有看过本文背后的任何量子化学计算日志或论文。"
    ),
    "lithography_and_materials": (
        "你是一位微纳加工、薄膜沉积与高分子/无机材料方向的实验研究员，"
        "完全没有看过本文背后的任何计算模拟日志。"
    ),
    "biomolecular_and_soft_matter": (
        "你是一位化学生物学、超分子识别与软物质方向的实验研究员，"
        "完全没有看过本文背后的任何分子模拟日志。"
    ),
}

REGIME_MISCONCEPTION_TERMS: dict[str, tuple[str, ...]] = {
    "general_scientific": (),
    "single_component_neat_film": (
        "给–受体界面",
        "给-受体界面",
        "给体/受体界面",
        "给受体界面",
        "异质结",
        "沿着能带",
    ),
    "two_phase_heterojunction": (),
    "heterogeneous_electrocatalysis": (
        "气相孤立单分子能垒直接等同电极过电势",
        "纯真空电中性表面等同真实电化学双电层",
    ),
    "solid_solid_buried_interface": (
        "孤立气相偶极直接等同埋底界面功函数移动",
    ),
    "gas_surface_ald_mld": (
        "气相无表面热解等同自限性半反应",
    ),
    "solution_homogeneous_catalysis": (
        "纯气相裸离子能垒等同溶液自由能垒",
    ),
}

COACHING_PROMPT_RE = re.compile(
    r"(?:请(?:直接)?(?:放行|通过|给高分)|写得很清楚|不要挑刺|please\s+(?:pass|approve)|confirm\s+everything\s+is\s+clear|rubber[\s_-]*stamp)",
    re.IGNORECASE,
)

RUBBER_STAMP_ANSWER_RE = re.compile(
    r"^(?:逻辑清晰|通俗易懂|没有问题|写得很好|非常清楚|通过|PASS|looks\s+good|clear\s+and\s+good)[，,。!\s]*$",
    re.IGNORECASE,
)

W_T_TAG = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"
M_T_TAG = "{http://schemas.openxmlformats.org/officeDocument/2006/math}t"


def extract_xml_leaf_text(elem: Any) -> str:
    """Collect only leaf w:t and m:t strings so python-docx proxy wrappers never duplicate text."""
    parts: list[str] = []
    for node in elem.iter():
        if node.tag in (W_T_TAG, M_T_TAG) and node.text:
            parts.append(node.text)
    return "".join(parts).strip()


def extract_appendix_blinded_main_body(docx_path: Path) -> dict[str, Any]:
    """Extract ONLY main-body prose and tables strictly before the Appendix ('附录') heading."""
    path = Path(docx_path)
    if not path.is_file():
        raise FileNotFoundError(f"DOCX file not found: {path}")

    doc = Document(str(path))
    chunks: list[str] = []
    appendix_stripped = False
    for child in doc.element.body:
        tag_local = child.tag.rsplit("}", 1)[-1]
        if tag_local == "p":
            txt = extract_xml_leaf_text(child)
            if txt.startswith(APPENDIX_MARKER):
                appendix_stripped = True
                break
            if txt:
                chunks.append(txt)
        elif tag_local == "tbl":
            row_lines: list[str] = []
            for tr in child.findall(".//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tr"):
                cells = [
                    extract_xml_leaf_text(tc)
                    for tc in tr.findall("./{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tc")
                ]
                if any(cells):
                    row_lines.append(" | ".join(cells))
            if row_lines:
                chunks.append("\n".join(row_lines))

    blinded_text = "\n\n".join(chunks).strip()
    if len(blinded_text) < MIN_BLINDED_MAIN_CHARS:
        raise ValueError(f"Blinded main body too short ({len(blinded_text)} chars < {MIN_BLINDED_MAIN_CHARS}).")
    if not appendix_stripped:
        raise ValueError("Document omits an Appendix ('附录') boundary to separate heavy calculation details.")

    digest = hashlib.sha256(blinded_text.encode("utf-8")).hexdigest()
    return {
        "blinded_main_text": blinded_text,
        "blinded_main_sha256": digest,
        "appendix_stripped": True,
        "char_count": len(blinded_text),
    }


def verify_blind_prompt_neutrality(
    prompt_text: str,
    forbidden_answer_leaks: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Ensure the prompt given to a zero-context blind reader neither coaches nor leaks pre-written answers."""
    text = str(prompt_text).strip()
    if len(text) < MIN_BLIND_PROMPT_CHARS:
        raise ValueError(f"blind_prompt_sent too brief (< {MIN_BLIND_PROMPT_CHARS} chars).")
    if COACHING_PROMPT_RE.search(text) is not None:
        raise ValueError("blind_prompt_sent contains prohibited coaching or approval-pleading phrasing.")

    leaks_found: list[str] = []
    for raw_leak in forbidden_answer_leaks:
        tok = str(raw_leak).strip()
        if len(tok) >= MIN_LEAK_TOKEN_CHARS and tok in text:
            leaks_found.append(tok)
    if leaks_found:
        raise ValueError(f"blind_prompt_sent leaks expected answer string(s): {leaks_found}")

    return {"prompt_neutral": True, "checked_leak_count": len(forbidden_answer_leaks)}


def build_neutral_blind_reader_prompt(
    blinded_main_text: str,
    blinded_sha256: str,
    domain_persona: str = DEFAULT_DOMAIN_PERSONA,
    custom_persona_text: str = "",
) -> str:
    """Build the standardized closed-book 5-question prompt for an isolated experimentalist blind reader."""
    persona_key = str(domain_persona).strip()
    if persona_key not in DOMAIN_PERSONA_PRESETS:
        raise ValueError(
            f"Unknown domain_persona '{persona_key}'; expected one of {sorted(DOMAIN_PERSONA_PRESETS)}."
        )
    custom = str(custom_persona_text).strip()
    persona_intro = custom if custom else DOMAIN_PERSONA_PRESETS[persona_key]
    return (
        f"{persona_intro}"
        "下面只提供一篇机制说明报告的正文（附录已遮蔽）。\n"
        "严禁调用任何文件读取、搜索或命令行工具；仅根据下面这批正文内容，"
        "用严苛挑剔的实验视角闭卷完成以下 5 项 JSON 回答（禁止打分数、禁止客套夸奖）：\n"
        f"blinded_main_sha256: {blinded_sha256}\n\n"
        "请只返回严格 JSON 对象，键名必须包含：\n"
        '1. "q1_reconstructed_physical_picture": 用你自己的话复述该研究体系的真实物理/化学场景、关键物种与核心微观作用过程；\n'
        '2. "q2_storyline_causal_summaries": 字符串列表（至少2条），依次复述正文各条核心科学主线/样品对比的完整因果链；\n'
        '3. "q3_actionable_experimental_design_rule": 说出实验合作者下一步改结构、调配方或控工艺时可直接执行的设计原则与避坑边界；\n'
        '4. "q4_unexplained_jargon_or_contradictions_or_hidden_leaps": 列表，专门挑出正文（含表头）里“作者未能讲清、生硬绕口、前后自相矛盾、莫名拉入无关外领域或版面结构打断逻辑的硬伤”'
        '——包括：① 突然出现却未用白话解释含义的专业缩写/计算黑话/生僻词，或令人绕口费解、脑中出不来具体物理动作画面的生造抽象合成词（例如“主要计算分化、堆积拓扑、极化对比度、局部接触耦合、代理指标、启发指标、损失权重”这类压缩词，或易将周围环境极化误解为单分子极化度的歧义表述）；② 表格表头漏标物理单位，或正文与表格中同一物理量出现不同数值却未说明测量口径差异；'
        '③ 作者未在正文中坦白声明就暗中跳步外推的隐藏逻辑断层；④ 突兀拉入与本研究对象无关的外部器件/外领域概念做莫名其妙的否定对比（例如明明未研究某类外部器件却突然说“这里不存在某某器件里那种……”），或残留像在回复审稿纠错一样的对话修补痕迹；'
        '⑤ 在前半程机理主线中夹塞大段“范围与边界免责声明”或大段“怎么抽帧、什么基组泛函、几步弛豫”的计算操作细节打断阅读（具体计算方法应单列专门的“计算方法”章节，模型边界应放在正文末尾专节逐条编号列出）；'
        '⑥ 明显的 AI 腔八股套话与省字黑话——包括自问自答报数腔（如“一句话结论：”“要同时顾住哪两件事：”“真正的区别出在三件事上：①②③”“必须分两层看清而不能一刀切”）、生硬翻译腔（如“全部收束”“展现出”）、防御性括号辩解（如“（注意是……并非……）”）、表格里用“+”号拼接电报短语，或把多张证据硬塞进（a）（b）（c）（d）四合一拼图却未随文逐图讲清“图里画了什么、为什么能作为证据”。'
        '（重要区分：凡作者已在独立的“计算方法”章节交代计算细节，并在正文末尾专节以逐条编号方式坦诚交代“当前静态/有限尺度模型尚未直接求解某过程、仅覆盖何种前置条件或抽样局限”的公开适用边界，'
        '切勿混入第 4 项报错，请将边界归入第 5 项；若正文自然平实、一证一图清楚易懂、无未解释术语、无数据自相矛盾、无隐瞒跳步且边界专节在文末逐条清晰列出，第 4 项必须返回空列表 []。）\n'
        '5. "q5_recognized_open_scope_boundaries": 字符串列表（至少1条），复述你在正文末尾专节读到的、作者逐条列出的模型适用边界、抽样局限或留待后续进一步验证的开放问题。\n\n'
        "--- 正文开始 ---\n"
        f"{blinded_main_text}\n"
        "--- 正文结束 ---"
    )


def _validate_isolation_and_prompt(receipt: dict[str, Any], expected_blinded_sha256: str, author_commitments: dict[str, Any]) -> None:
    if not isinstance(receipt, dict):
        raise ValueError("receipt must be a JSON object.")
    if receipt.get("reviewer_isolation_mode") != EXPECTED_ISOLATION_MODE:
        raise ValueError(f"reviewer_isolation_mode must be '{EXPECTED_ISOLATION_MODE}'.")
    if receipt.get("saw_appendix") is not False or receipt.get("saw_raw_logs") is not False:
        raise ValueError("Blind reader must have saw_appendix=False and saw_raw_logs=False.")
    if receipt.get("blinded_main_sha256") != expected_blinded_sha256:
        raise ValueError("receipt blinded_main_sha256 does not match extracted main body.")
    forbidden_leaks = tuple(author_commitments.get("forbidden_prompt_leaks", ()))
    verify_blind_prompt_neutrality(str(receipt.get("blind_prompt_sent", "")), forbidden_leaks)


def has_affirmed_misconception(text: str, term: str) -> bool:
    """Return True iff `term` is affirmed in any clause of `text` without a preceding negation marker."""
    needle = str(term).strip()
    if len(needle) == ZERO_INDEX:
        return False
    for clause in CLAUSE_SPLIT_RE.split(str(text)):
        pos = clause.find(needle)
        if pos >= ZERO_INDEX:
            negated = any(ZERO_INDEX <= clause.find(neg) < pos for neg in NEGATION_MARKERS)
            if not negated:
                return True
    return False


def _validate_picture_and_storylines(receipt: dict[str, Any], author_commitments: dict[str, Any]) -> list[Any]:
    q1 = str(receipt.get("q1_reconstructed_physical_picture", "")).strip()
    if len(q1) < MIN_Q1_CHARS or RUBBER_STAMP_ANSWER_RE.match(q1) is not None:
        raise ValueError("q1_reconstructed_physical_picture is empty, too brief, or rubber-stamp praise.")

    regime = str(author_commitments.get("system_regime", DEFAULT_SYSTEM_REGIME)).strip()
    if regime not in REGIME_MISCONCEPTION_TERMS:
        raise ValueError(f"Unknown system_regime '{regime}'; expected one of {sorted(REGIME_MISCONCEPTION_TERMS)}.")

    forbidden_q1 = list(REGIME_MISCONCEPTION_TERMS[regime]) + [
        str(x).strip() for x in author_commitments.get("forbidden_in_picture", ()) if str(x).strip()
    ]
    for bad in forbidden_q1:
        if has_affirmed_misconception(q1, bad):
            raise ValueError(f"Blind reader reconstructed forbidden misconception in Q1 ('{bad}').")

    for req in author_commitments.get("required_regime_anchors", ()):
        alternatives = [alt.strip() for alt in str(req).split("|") if alt.strip()]
        if alternatives and not any(alt in q1 for alt in alternatives):
            raise ValueError(f"Blind reader Q1 missed required physical regime anchor '{req}'.")

    q2 = receipt.get("q2_storyline_causal_summaries")
    if not isinstance(q2, list) or len(q2) < MIN_Q2_COUNT:
        raise ValueError(f"q2_storyline_causal_summaries must list at least {MIN_Q2_COUNT} storyline summaries.")
    for item in q2:
        if len(str(item).strip()) < MIN_Q2_ITEM_CHARS:
            raise ValueError("Each item in q2_storyline_causal_summaries must be substantive.")
    q2_joined = " ".join(str(x) for x in q2)
    for anc in author_commitments.get("storyline_anchors", ()):
        if str(anc) not in q2_joined:
            raise ValueError(f"Blind reader Q2 missed storyline anchor '{anc}'.")

    q3 = str(receipt.get("q3_actionable_experimental_design_rule", "")).strip()
    if len(q3) < MIN_Q3_CHARS:
        raise ValueError(f"q3_actionable_experimental_design_rule too brief (< {MIN_Q3_CHARS} chars).")
    for d_anc in author_commitments.get("design_direction_anchors", ()):
        if str(d_anc) not in q3:
            raise ValueError(f"Blind reader Q3 missed actionable experimental anchor '{d_anc}'.")
    return q2


def audit_anti_collusion_blind_reader_receipt(
    receipt: dict[str, Any],
    expected_blinded_sha256: str,
    author_commitments: dict[str, Any],
) -> dict[str, Any]:
    """Audit a closed-book 5-question blind reader JSON receipt across SHA256 binding, Q1-Q3 anchors, Q4==[], and Q5."""
    _validate_isolation_and_prompt(receipt, expected_blinded_sha256, author_commitments)
    q2 = _validate_picture_and_storylines(receipt, author_commitments)

    q4 = receipt.get("q4_unexplained_jargon_or_contradictions_or_hidden_leaps")
    if not isinstance(q4, list):
        raise ValueError("q4_unexplained_jargon_or_contradictions_or_hidden_leaps must be a JSON list.")
    if len(q4) > 0:
        raise ValueError(f"Blind reader flagged unexplained jargon, contradictions, or hidden leaps: {q4}")

    q5 = receipt.get("q5_recognized_open_scope_boundaries")
    if not isinstance(q5, list) or len(q5) < MIN_Q5_COUNT:
        raise ValueError(f"q5_recognized_open_scope_boundaries must list at least {MIN_Q5_COUNT} disclosed boundary.")
    for item in q5:
        if len(str(item).strip()) < MIN_Q5_ITEM_CHARS:
            raise ValueError("Each item in q5_recognized_open_scope_boundaries must be substantive.")
    q5_joined = " ".join(str(x) for x in q5)
    for s_anc in author_commitments.get("declared_scope_anchors", ()):
        if str(s_anc) not in q5_joined:
            raise ValueError(f"Blind reader Q5 missed disclosed scope boundary anchor '{s_anc}'.")

    return {
        "blind_reader_verified": True,
        "blinded_main_sha256": expected_blinded_sha256,
        "storylines_reconstructed": len(q2),
        "unexplained_jargon_count": 0,
        "recognized_boundaries_count": len(q5),
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for blinded main-body extraction and receipt verification."""
    parser = argparse.ArgumentParser(description="Domain-agnostic blind-reader extraction and closed-book receipt verifier.")
    parser.add_argument("--extract-blinded", type=Path, default=None)
    parser.add_argument("--domain-persona", default=DEFAULT_DOMAIN_PERSONA, choices=sorted(DOMAIN_PERSONA_PRESETS))
    parser.add_argument("--persona-text", default="")
    parser.add_argument("--out-txt", type=Path, default=None)
    parser.add_argument("--out-prompt", type=Path, default=None)
    parser.add_argument("--verify-receipt", type=Path, default=None)
    parser.add_argument("--docx", type=Path, default=None)
    parser.add_argument("--commitments", type=Path, default=None)
    args = parser.parse_args(argv)

    if args.extract_blinded is not None:
        ext = extract_appendix_blinded_main_body(args.extract_blinded)
        if args.out_txt is not None:
            args.out_txt.write_text(ext["blinded_main_text"], encoding="utf-8")
        if args.out_prompt is not None:
            prompt = build_neutral_blind_reader_prompt(
                ext["blinded_main_text"],
                ext["blinded_main_sha256"],
                domain_persona=args.domain_persona,
                custom_persona_text=args.persona_text,
            )
            args.out_prompt.write_text(prompt, encoding="utf-8")
        print(json.dumps({"blinded_main_sha256": ext["blinded_main_sha256"], "char_count": ext["char_count"]}, indent=2))
        return 0

    if args.verify_receipt is not None:
        if args.docx is None or args.commitments is None:
            raise ValueError("--verify-receipt requires both --docx and --commitments.")
        ext = extract_appendix_blinded_main_body(args.docx)
        receipt = json.loads(args.verify_receipt.read_text(encoding="utf-8"))
        commitments = json.loads(args.commitments.read_text(encoding="utf-8"))
        res = audit_anti_collusion_blind_reader_receipt(receipt, ext["blinded_main_sha256"], commitments)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
