#!/usr/bin/env python3
"""Pure-stdlib OOXML redlining, Char-Mass Backstop, dual-mode number conservation, and revision-triad guard."""

from __future__ import annotations

import argparse
from collections import Counter
from decimal import Decimal, InvalidOperation
import difflib
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Mapping, Sequence
import xml.etree.ElementTree as ET
import zipfile


W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
MC_NS = "http://schemas.openxmlformats.org/markup-compatibility/2006"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"

KNOWN_NON_TEXT_NAMESPACES = frozenset(
    {
        "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
        "http://schemas.openxmlformats.org/drawingml/2006/picture",
        "http://schemas.openxmlformats.org/drawingml/2006/chart",
        "http://schemas.openxmlformats.org/drawingml/2006/diagram",
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
        "http://schemas.microsoft.com/office/word/2010/wordml",
        "http://schemas.microsoft.com/office/word/2012/wordml",
        "http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing",
        MC_NS,
    }
)

RAW_TEXT_TAGS = frozenset(
    {
        f"{{{W_NS}}}t",
        f"{{{W_NS}}}delText",
        f"{{{W_NS}}}instrText",
        f"{{{M_NS}}}t",
        f"{{{A_NS}}}t",
    }
)

WML_IGNORED_METADATA_LOCALNAMES = frozenset({
    "pPr", "rPr", "tblPr", "tblGrid", "gridCol", "trPr", "tcPr", "sectPr",
    "sdtPr", "sdtEndPr", "bookmarkStart", "bookmarkEnd", "commentRangeStart",
    "commentRangeEnd", "commentReference", "footnoteReference", "endnoteReference",
    "proofErr", "tab", "br", "cr", "noBreakHyphen", "softHyphen", "sym",
    "lastRenderedPageBreak", "permStart", "permEnd", "fldChar", "drawing",
    "object", "pict", "pgNum", "separator", "continuationSeparator",
    "footnoteRef", "endnoteRef",
})

OMML_IGNORED_METADATA_LOCALNAMES = frozenset({
    "oMathParaPr", "rPr", "fPr", "dPr", "naryPr", "sSubPr", "sSupPr",
    "sSubSupPr", "radPr", "funcPr", "accPr", "barPr", "limLowPr", "limUppPr",
    "mPr", "eqArrPr", "ctrlPr",
})

FOOTNOTE_SEPARATOR_TYPES = frozenset({"separator", "continuationSeparator", "continuationNotice"})

CHAR_MASS_TARGET_PARTS = (
    "word/document.xml",
    "word/footnotes.xml",
    "word/endnotes.xml",
)
COMMENTS_XML_PART = "word/comments.xml"

MAX_MISMATCH_EXAMPLES = 50
SNIPPET_MAX_CHARS = 120
PREVIEW_MAX_CHARS = 200
POLARITY_CONTEXT_WINDOW_CHARS = 64
VALID_NUMBER_MODES = ("strict", "condensed")

STRUCTURAL_TOKEN_PATTERNS = (
    re.compile(
        r"\b(?:Tables?|Tab\.|Figures?|Figs?\.|Schemes?|Equations?|Eqs?\.|Sections?|Secs?\.|"
        r"Models?|Notes?|Steps?|Stages?|Rounds?|Panels?|Cases?|Clusters?|RQs?)\s*"
        r"(?:\(?\s*S?\d+(?:\.\d+)*[a-zA-Z]?\s*\)?)",
        re.IGNORECASE,
    ),
    re.compile(r"\[\s*\d+(?:\s*[-–—,]\s*\d+)*\s*\]"),
    re.compile(r"\(\s*(?:19|20)\d{2}[a-z]?\s*\)"),
    re.compile(r"\bet\s+al\.?,?\s*(?:19|20)\d{2}[a-z]?\b", re.IGNORECASE),
    re.compile(r"\b(?:90|95|99)%\s*(?:CI|confidence\s+interval)\b", re.IGNORECASE),
)

NUMBER_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9_])"
    r"(?P<sign>[+\-\u2212])?"
    r"(?P<mag>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
    r"(?P<exp>[eE][+\-\u2212]?\d+)?"
    r"(?P<pct>%)?"
    r"(?![A-Za-z0-9_])"
)

CLAUSE_BREAK_RE = re.compile(r"[.;:\n]")
CONTRAST_CONNECTOR_RE = re.compile(
    r"\b(?:but|whereas|while|however|although|though|versus|vs\.?|compared\s+(?:to|with))\b",
    re.IGNORECASE,
)

NEGATIVE_POLARITY_CONTEXT_RE = re.compile(
    r"\b(?:"
    r"(?:decreas(?:ed|es|ing)|reduc(?:ed|es|ing)|lower(?:ed|s|ing)|drop(?:ped|s|ping)|"
    r"fell|fall(?:s|ing)?|declin(?:ed|es|ing)|diminish(?:ed|es|ing)|shrank|shrunk|shrink(?:s|ing)?|"
    r"cut|downshift(?:ed|s)?|shifted\s+down|stabiliz(?:ed|es|ing)|exothermic|suppressed)\s+(?:by|of|to\s+below\s+by)?|"
    r"(?:decrease|reduction|drop|decline|loss|penalty|downshift|negative\s+shift)\s+(?:of|in|by)|"
    r"(?:less|lower|smaller|shorter|weaker|below)\s+by"
    r")\b",
    re.IGNORECASE,
)

POSITIVE_POLARITY_CONTEXT_RE = re.compile(
    r"\b(?:"
    r"(?:increas(?:ed|es|ing)|rais(?:ed|es|ing)|rose|ris(?:es|ing)|grew|grow(?:s|ing)?|"
    r"elevat(?:ed|es|ing)|enhanc(?:ed|es|ing)|boost(?:ed|s|ing)|upshift(?:ed|s)?|"
    r"shifted\s+up|endothermic|destabiliz(?:ed|es|ing))\s+(?:by|of)?|"
    r"(?:increase|gain|rise|growth|enhancement|upshift|positive\s+shift)\s+(?:of|in|by)|"
    r"(?:more|higher|greater|larger|longer|stronger|above)\s+by"
    r")\b",
    re.IGNORECASE,
)

COMMENT_HEADER_RE = re.compile(
    r"^\s*(?:#{1,4}\s*)?(?:\*\*)?"
    r"(?:Reviewer\s*\d+(?:\s*[,:-]\s*(?:Comment|Point|Question|Q|Major|Minor)\s*\d*[\w.-]*)?|"
    r"(?:Comment|Point|Question|Concern|Issue|Remark)\s*\d+[\w.-]*|"
    r"R\d+[.-]\d+|Q\d+)"
    r"(?:\*\*)?\s*[:\-–—]?\s*(?P<rest>.*)$",
    re.IGNORECASE,
)

RESPONSE_HEADER_RE = re.compile(
    r"^\s*(?:#{1,4}\s*)?(?:\*\*)?"
    r"(?:Author(?:'s|s')?\s*(?:Response|Reply)|Response|Reply|Answer|Rebuttal)"
    r"(?:\*\*)?\s*[:\-–—]\s*(?P<rest>.*)$",
    re.IGNORECASE,
)

EMPTY_REPLY_MARKER_RE = re.compile(
    r"^(?:\.{2,}|[-–—]+|n/?a|tbd|tba|pending|none|empty|\[\s*\])$",
    re.IGNORECASE,
)

FUTURE_PROMISE_RE = re.compile(
    r"(?:"
    r"\bwe\s+will\s+(?:[a-z]+\s+){0,2}"
    r"(?:add|include|revise|update|clarify|modify|perform|conduct|run|provide|insert|"
    r"correct|address|expand|replot|redraw|check|verify|incorporate|replace|remove|"
    r"delete|discuss|explain|report|show|present|move|fix|upload|deposit|supply|submit)\b"
    r"|\bwe\s+will\b"
    r"|\bwill\s+be\s+(?:added|included|revised|updated|clarified|modified|performed|"
    r"conducted|provided|inserted|corrected|addressed|expanded|replotted|redrawn|"
    r"incorporated|replaced|removed|deleted|discussed|explained|reported|shown|"
    r"presented|moved|fixed|uploaded|deposited|supplied)\b"
    r"|\bwe\s+(?:plan|intend)\s+to\s+(?:add|include|revise|update|clarify|modify|perform|run|provide)\b"
    r"|\bshall\s+be\s+(?:added|included|revised|updated|clarified|modified|provided)\b"
    r")",
    re.IGNORECASE,
)

UNRESOLVED_LOCATOR_RE = re.compile(
    r"(?:"
    r"\bpages?\s*(?:XX+|TBD|TBA|\?+|N/A)\b"
    r"|\bp{1,2}\.\s*(?:XX+|TBD|TBA|\?+)\b"
    r"|\blines?\s*(?:XX+|TBD|TBA|\?+)\b"
    r"|\b(?:Section|Sec\.|Figure|Fig\.|Table|Eq\.|Equation|Scheme)\s*(?:XX+|TBD|TBA|\?+)\b"
    r"|\[\s*(?:page|p\.|pp\.|line|insert|TBD|TBA|XX+|\x54ODO)[^\]]*\]"
    r"|\b(?:\x54ODO|\x46IXME)\b"
    r")",
    re.IGNORECASE,
)


def _localname(tag: str) -> str:
    if "}" in tag:
        return tag.split("}", 1)[1]
    return tag


def _namespace(tag: str) -> str:
    if tag.startswith("{") and "}" in tag:
        return tag[1:].split("}", 1)[0]
    return ""


def _clip(text: str, limit: int = SNIPPET_MAX_CHARS) -> str:
    compact = " ".join(text.split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 3] + "..."


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _revision_signature(elem: ET.Element) -> tuple[str, str, str, str, str]:
    lname = _localname(elem.tag)
    rev_id = elem.attrib.get(f"{{{W_NS}}}id") or ""
    author = elem.attrib.get(f"{{{W_NS}}}author") or ""
    date = elem.attrib.get(f"{{{W_NS}}}date") or ""
    pieces: list[str] = []
    for sub in elem.iter():
        sub_local = _localname(sub.tag)
        if sub_local in ("t", "delText") and sub.text:
            pieces.append(sub.text)
    return (lname, rev_id, author, date, "".join(pieces))


def _collect_revision_signatures(root: ET.Element) -> Counter[tuple[str, str, str, str, str]]:
    counts: Counter[tuple[str, str, str, str, str]] = Counter()
    for elem in root.iter():
        if elem.tag in (f"{{{W_NS}}}ins", f"{{{W_NS}}}del"):
            counts[_revision_signature(elem)] += 1
    return counts


def _check_ooxml_revision_errors(root: ET.Element) -> list[str]:
    errors: list[str] = []
    for idx, elem in enumerate(root.iter()):
        if elem.tag == f"{{{W_NS}}}del":
            for sub in elem.iter():
                if sub.tag == f"{{{W_NS}}}t" and (sub.text or ""):
                    errors.append(
                        f"Malformed <w:del> #{idx} contains <w:t> instead of <w:delText>: {_clip(sub.text or '')!r}"
                    )
        elif elem.tag == f"{{{W_NS}}}ins":
            for sub in elem.iter():
                if sub.tag == f"{{{W_NS}}}delText" and (sub.text or ""):
                    errors.append(
                        f"Malformed <w:ins> #{idx} contains <w:delText> instead of <w:t>: {_clip(sub.text or '')!r}"
                    )
    return errors


def _paragraph_mark_has_revision(p_elem: ET.Element, target_tag: str) -> ET.Element | None:
    p_pr = p_elem.find(f"{{{W_NS}}}pPr")
    if p_pr is None:
        return None
    r_pr = p_pr.find(f"{{{W_NS}}}rPr")
    if r_pr is None:
        return None
    return r_pr.find(target_tag)


def _extract_paragraph_view_text(
    p_elem: ET.Element,
    mode: str,
    baseline_revs: Counter[tuple[str, str, str, str, str]] | None,
    stats: dict[str, int],
) -> tuple[str, bool]:
    """Extract paragraph text in 'accepted' or 'revert_new' mode and report whether paragraph was newly inserted."""
    parts: list[str] = []
    field_state: dict[str, int | bool] = {"depth": 0, "in_result": False}
    has_new_ins_mark = False
    has_del_mark = False

    if mode == "revert_new":
        p_ins = _paragraph_mark_has_revision(p_elem, f"{{{W_NS}}}ins")
        if p_ins is not None:
            sig = _revision_signature(p_ins)
            if baseline_revs is not None and baseline_revs[sig] > 0:
                baseline_revs[sig] -= 1
            else:
                has_new_ins_mark = True
                stats["ins_reverted"] += 1
    elif mode == "accepted":
        if _paragraph_mark_has_revision(p_elem, f"{{{W_NS}}}del") is not None:
            has_del_mark = True

    def walk(node: ET.Element, in_reverted_del: bool = False) -> None:
        for child in node:
            tag = child.tag
            if tag == f"{{{W_NS}}}pPr" or tag == f"{{{W_NS}}}rPr":
                continue
            if tag == f"{{{W_NS}}}moveFrom":
                continue
            if tag == f"{{{MC_NS}}}Fallback":
                continue
            if tag == f"{{{W_NS}}}fldChar":
                ftype = child.attrib.get(f"{{{W_NS}}}fldCharType") or ""
                if ftype == "begin":
                    field_state["depth"] = int(field_state["depth"]) + 1
                    field_state["in_result"] = False
                elif ftype == "separate":
                    field_state["in_result"] = True
                elif ftype == "end":
                    new_depth = max(0, int(field_state["depth"]) - 1)
                    field_state["depth"] = new_depth
                    if new_depth == 0:
                        field_state["in_result"] = False
                continue
            if tag == f"{{{W_NS}}}instrText":
                continue
            if tag == f"{{{W_NS}}}ins":
                if mode == "revert_new":
                    sig = _revision_signature(child)
                    if baseline_revs is not None and baseline_revs[sig] > 0:
                        baseline_revs[sig] -= 1
                        walk(child, in_reverted_del=in_reverted_del)
                    else:
                        stats["ins_reverted"] += 1
                else:
                    walk(child, in_reverted_del=in_reverted_del)
                continue
            if tag == f"{{{W_NS}}}del":
                if mode == "revert_new":
                    sig = _revision_signature(child)
                    if baseline_revs is not None and baseline_revs[sig] > 0:
                        baseline_revs[sig] -= 1
                    else:
                        stats["del_reverted"] += 1
                        walk(child, in_reverted_del=True)
                continue
            if tag == f"{{{W_NS}}}t" or tag == f"{{{M_NS}}}t":
                if int(field_state["depth"]) > 0 and not bool(field_state["in_result"]):
                    continue
                if child.text:
                    parts.append(child.text)
                continue
            if tag == f"{{{W_NS}}}delText":
                if in_reverted_del and child.text:
                    parts.append(child.text)
                continue
            if tag == f"{{{W_NS}}}tab":
                parts.append("\t")
                continue
            if tag in (f"{{{W_NS}}}br", f"{{{W_NS}}}cr"):
                parts.append("\n")
                continue
            if tag == f"{{{W_NS}}}noBreakHyphen":
                parts.append("-")
                continue
            if tag in (f"{{{W_NS}}}drawing", f"{{{W_NS}}}object", f"{{{W_NS}}}pict"):
                continue
            walk(child, in_reverted_del=in_reverted_del)

    walk(p_elem)
    text = "".join(parts)
    drop_paragraph = (mode == "revert_new" and has_new_ins_mark and text == "") or (
        mode == "accepted" and has_del_mark and text == ""
    )
    return text, drop_paragraph


def _extract_document_paragraphs(
    docx_path: Path,
    mode: str = "accepted",
    baseline_revs: Counter[tuple[str, str, str, str, str]] | None = None,
) -> tuple[list[str], dict[str, int], list[str]]:
    stats = {"ins_reverted": 0, "del_reverted": 0}
    paragraphs: list[str] = []
    revision_errors: list[str] = []
    with zipfile.ZipFile(docx_path, "r") as archive:
        xml_bytes = archive.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    revision_errors.extend(_check_ooxml_revision_errors(root))
    body = root.find(f"{{{W_NS}}}body")
    if body is None:
        return paragraphs, stats, revision_errors

    def walk_blocks(container: ET.Element) -> None:
        for child in container:
            tag = child.tag
            if tag == f"{{{W_NS}}}p":
                text, drop_p = _extract_paragraph_view_text(child, mode, baseline_revs, stats)
                if not drop_p:
                    paragraphs.append(text)
            elif tag == f"{{{W_NS}}}tbl":
                for row in child.findall(f"{{{W_NS}}}tr"):
                    for cell in row.findall(f"{{{W_NS}}}tc"):
                        walk_blocks(cell)
            elif tag == f"{{{W_NS}}}sdt":
                sdt_content = child.find(f"{{{W_NS}}}sdtContent")
                if sdt_content is not None:
                    walk_blocks(sdt_content)
            elif tag in (f"{{{W_NS}}}ins", f"{{{W_NS}}}moveTo"):
                if mode == "revert_new" and tag == f"{{{W_NS}}}ins":
                    sig = _revision_signature(child)
                    if baseline_revs is not None and baseline_revs[sig] > 0:
                        baseline_revs[sig] -= 1
                        walk_blocks(child)
                    else:
                        stats["ins_reverted"] += 1
                else:
                    walk_blocks(child)
            elif tag == f"{{{W_NS}}}del":
                if mode == "revert_new":
                    sig = _revision_signature(child)
                    if baseline_revs is not None and baseline_revs[sig] > 0:
                        baseline_revs[sig] -= 1
                    else:
                        stats["del_reverted"] += 1
                        walk_blocks(child)

    walk_blocks(body)
    return paragraphs, stats, revision_errors


def _diff_paragraph_lists(
    expected_paragraphs: list[str],
    actual_paragraphs: list[str],
    expected_label: str,
    actual_label: str,
) -> list[dict[str, Any]]:
    mismatches: list[dict[str, Any]] = []
    matcher = difflib.SequenceMatcher(a=expected_paragraphs, b=actual_paragraphs, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        if tag == "replace":
            span = max(i2 - i1, j2 - j1)
            for offset in range(span):
                orig_txt = expected_paragraphs[i1 + offset] if (i1 + offset) < i2 else ""
                act_txt = actual_paragraphs[j1 + offset] if (j1 + offset) < j2 else ""
                mismatches.append(
                    {
                        "paragraph_index": i1 + offset,
                        "kind": "modified",
                        expected_label: orig_txt,
                        actual_label: act_txt,
                    }
                )
        elif tag == "insert":
            for j in range(j1, j2):
                mismatches.append(
                    {
                        "paragraph_index": i1,
                        "kind": "untracked_insertion",
                        expected_label: "",
                        actual_label: actual_paragraphs[j],
                    }
                )
        elif tag == "delete":
            for i in range(i1, i2):
                mismatches.append(
                    {
                        "paragraph_index": i,
                        "kind": "untracked_deletion",
                        expected_label: expected_paragraphs[i],
                        actual_label: "",
                    }
                )
        if len(mismatches) >= MAX_MISMATCH_EXAMPLES:
            break
    return mismatches[:MAX_MISMATCH_EXAMPLES]


def audit_ooxml_redlining(original_docx: Path | str, revised_docx: Path | str) -> dict[str, Any]:
    """Revert only newly added <w:ins>/<w:del> revisions in revised_docx and diff against original_docx."""
    orig_path = Path(original_docx).expanduser().resolve()
    rev_path = Path(revised_docx).expanduser().resolve()

    with zipfile.ZipFile(orig_path, "r") as orig_archive:
        orig_root = ET.fromstring(orig_archive.read("word/document.xml"))
    baseline_revs = _collect_revision_signatures(orig_root)

    original_paragraphs, _, orig_rev_errors = _extract_document_paragraphs(
        orig_path, mode="accepted", baseline_revs=None
    )
    reverted_paragraphs, rev_stats, rev_errors = _extract_document_paragraphs(
        rev_path, mode="revert_new", baseline_revs=Counter(baseline_revs)
    )
    stealth_edits = _diff_paragraph_lists(
        original_paragraphs,
        reverted_paragraphs,
        expected_label="original_text",
        actual_label="reverted_text",
    )
    all_rev_errors = orig_rev_errors + rev_errors
    passed = (len(stealth_edits) == 0) and (len(all_rev_errors) == 0)
    return {
        "pass": passed,
        "original_docx": str(orig_path),
        "revised_docx": str(rev_path),
        "original_paragraph_count": len(original_paragraphs),
        "reverted_paragraph_count": len(reverted_paragraphs),
        "tracked_insertions_reverted": rev_stats["ins_reverted"],
        "tracked_deletions_reverted": rev_stats["del_reverted"],
        "stealth_edit_count": len(stealth_edits),
        "stealth_edits": stealth_edits,
        "ooxml_revision_errors": all_rev_errors,
    }


def _count_raw_xml_char_mass(root: ET.Element) -> int:
    total = 0
    for elem in root.iter():
        if elem.tag in RAW_TEXT_TAGS:
            if elem.text:
                total += len(elem.text)
            continue
        if len(elem) == 0 and elem.text and elem.text.strip():
            ns = _namespace(elem.tag)
            lname = _localname(elem.tag)
            if ns not in KNOWN_NON_TEXT_NAMESPACES and ns != A_NS:
                if ns == W_NS and lname in WML_IGNORED_METADATA_LOCALNAMES:
                    continue
                if ns == M_NS and lname in OMML_IGNORED_METADATA_LOCALNAMES:
                    continue
                total += len(elem.text)
    return total


def _account_subtree_raw_chars(elem: ET.Element) -> int:
    return _count_raw_xml_char_mass(elem)


def _extract_math_visible_chars(
    math_elem: ET.Element,
    visible_chunks: list[str],
    counters: dict[str, int],
) -> None:
    for child in math_elem:
        tag = child.tag
        lname = _localname(tag)
        if tag == f"{{{M_NS}}}t" or tag == f"{{{W_NS}}}t":
            if child.text:
                visible_chunks.append(child.text)
                counters["visible"] += len(child.text)
        elif tag in (f"{{{W_NS}}}del", f"{{{W_NS}}}moveFrom"):
            counters["deleted"] += _account_subtree_raw_chars(child)
        elif tag == f"{{{W_NS}}}delText":
            if child.text:
                counters["deleted"] += len(child.text)
        elif tag == f"{{{W_NS}}}instrText":
            if child.text:
                counters["field_instruction"] += len(child.text)
        elif _namespace(tag) == M_NS and lname in OMML_IGNORED_METADATA_LOCALNAMES:
            continue
        elif tag == f"{{{W_NS}}}rPr":
            continue
        else:
            _extract_math_visible_chars(child, visible_chunks, counters)


def _extract_paragraph_char_mass(
    p_elem: ET.Element,
    visible_chunks: list[str],
    counters: dict[str, int],
    unknown_nodes: list[str],
) -> None:
    field_state: dict[str, int | bool] = {"depth": 0, "in_result": False}

    def walk_run(r_elem: ET.Element) -> None:
        for child in r_elem:
            tag = child.tag
            lname = _localname(tag)
            if tag == f"{{{W_NS}}}fldChar":
                ftype = child.attrib.get(f"{{{W_NS}}}fldCharType") or ""
                if ftype == "begin":
                    field_state["depth"] = int(field_state["depth"]) + 1
                    field_state["in_result"] = False
                elif ftype == "separate":
                    field_state["in_result"] = True
                elif ftype == "end":
                    new_depth = max(0, int(field_state["depth"]) - 1)
                    field_state["depth"] = new_depth
                    if new_depth == 0:
                        field_state["in_result"] = False
            elif tag == f"{{{W_NS}}}t":
                text = child.text or ""
                if int(field_state["depth"]) > 0 and not bool(field_state["in_result"]):
                    counters["field_instruction"] += len(text)
                else:
                    visible_chunks.append(text)
                    counters["visible"] += len(text)
            elif tag == f"{{{W_NS}}}delText":
                counters["deleted"] += len(child.text or "")
            elif tag == f"{{{W_NS}}}instrText":
                counters["field_instruction"] += len(child.text or "")
            elif tag == f"{{{MC_NS}}}AlternateContent":
                walk_alternate_content(child)
            elif _namespace(tag) == W_NS and lname in WML_IGNORED_METADATA_LOCALNAMES:
                continue
            else:
                unknown_nodes.append(tag)

    def walk_alternate_content(ac_elem: ET.Element) -> None:
        for child in ac_elem:
            if child.tag == f"{{{MC_NS}}}Choice":
                walk_inline(child)
            elif child.tag == f"{{{MC_NS}}}Fallback":
                counters["fallback"] += _account_subtree_raw_chars(child)
            else:
                unknown_nodes.append(child.tag)

    def walk_inline(container: ET.Element) -> None:
        for child in container:
            tag = child.tag
            lname = _localname(tag)
            if tag == f"{{{W_NS}}}r":
                walk_run(child)
            elif tag in (f"{{{W_NS}}}hyperlink", f"{{{W_NS}}}fldSimple", f"{{{W_NS}}}ins", f"{{{W_NS}}}moveTo"):
                walk_inline(child)
            elif tag == f"{{{W_NS}}}sdt":
                sdt_content = child.find(f"{{{W_NS}}}sdtContent")
                if sdt_content is not None:
                    walk_inline(sdt_content)
            elif tag in (f"{{{W_NS}}}del", f"{{{W_NS}}}moveFrom"):
                counters["deleted"] += _account_subtree_raw_chars(child)
            elif tag in (f"{{{M_NS}}}oMathPara", f"{{{M_NS}}}oMath"):
                _extract_math_visible_chars(child, visible_chunks, counters)
            elif tag == f"{{{MC_NS}}}AlternateContent":
                walk_alternate_content(child)
            elif _namespace(tag) == W_NS and lname in WML_IGNORED_METADATA_LOCALNAMES:
                continue
            else:
                unknown_nodes.append(tag)

    walk_inline(p_elem)


def _extract_block_container_char_mass(
    container: ET.Element,
    visible_chunks: list[str],
    counters: dict[str, int],
    unknown_nodes: list[str],
) -> None:
    for child in container:
        tag = child.tag
        lname = _localname(tag)
        if tag == f"{{{W_NS}}}p":
            _extract_paragraph_char_mass(child, visible_chunks, counters, unknown_nodes)
        elif tag == f"{{{W_NS}}}tbl":
            for tbl_child in child:
                if tbl_child.tag == f"{{{W_NS}}}tr":
                    for tr_child in tbl_child:
                        if tr_child.tag == f"{{{W_NS}}}tc":
                            _extract_block_container_char_mass(tr_child, visible_chunks, counters, unknown_nodes)
                        elif _namespace(tr_child.tag) == W_NS and _localname(tr_child.tag) in WML_IGNORED_METADATA_LOCALNAMES:
                            continue
                        else:
                            unknown_nodes.append(tr_child.tag)
                elif _namespace(tbl_child.tag) == W_NS and _localname(tbl_child.tag) in WML_IGNORED_METADATA_LOCALNAMES:
                    continue
                else:
                    unknown_nodes.append(tbl_child.tag)
        elif tag == f"{{{W_NS}}}sdt":
            sdt_content = child.find(f"{{{W_NS}}}sdtContent")
            if sdt_content is not None:
                _extract_block_container_char_mass(sdt_content, visible_chunks, counters, unknown_nodes)
        elif tag in (f"{{{W_NS}}}ins", f"{{{W_NS}}}moveTo"):
            _extract_block_container_char_mass(child, visible_chunks, counters, unknown_nodes)
        elif tag in (f"{{{W_NS}}}del", f"{{{W_NS}}}moveFrom"):
            counters["deleted"] += _account_subtree_raw_chars(child)
        elif _namespace(tag) == W_NS and lname in WML_IGNORED_METADATA_LOCALNAMES:
            continue
        else:
            unknown_nodes.append(tag)


def audit_docx_char_mass_backstop(docx_path: Path | str) -> dict[str, Any]:
    """Verify visible text + explicitly accounted discards equal 100% of raw XML char mass."""
    path = Path(docx_path).expanduser().resolve()
    visible_chunks: list[str] = []
    counters = {
        "visible": 0,
        "deleted": 0,
        "field_instruction": 0,
        "fallback": 0,
        "separator": 0,
    }
    raw_total_chars = 0
    unknown_nodes: list[str] = []
    parts_audited: list[str] = []
    excluded_comment_metadata_chars = 0

    with zipfile.ZipFile(path, "r") as archive:
        names = set(archive.namelist())
        if COMMENTS_XML_PART in names:
            comments_root = ET.fromstring(archive.read(COMMENTS_XML_PART))
            excluded_comment_metadata_chars = _count_raw_xml_char_mass(comments_root)

        for part_name in CHAR_MASS_TARGET_PARTS:
            if part_name not in names:
                continue
            parts_audited.append(part_name)
            part_root = ET.fromstring(archive.read(part_name))
            if part_name == "word/document.xml":
                body = part_root.find(f"{{{W_NS}}}body")
                if body is not None:
                    raw_total_chars += _count_raw_xml_char_mass(body)
                    _extract_block_container_char_mass(body, visible_chunks, counters, unknown_nodes)
            else:
                note_tag = f"{{{W_NS}}}footnote" if part_name.endswith("footnotes.xml") else f"{{{W_NS}}}endnote"
                raw_total_chars += _count_raw_xml_char_mass(part_root)
                for note in part_root:
                    if note.tag != note_tag:
                        unknown_nodes.append(note.tag)
                        continue
                    note_type = note.attrib.get(f"{{{W_NS}}}type") or ""
                    if note_type in FOOTNOTE_SEPARATOR_TYPES:
                        counters["separator"] += _account_subtree_raw_chars(note)
                    else:
                        _extract_block_container_char_mass(note, visible_chunks, counters, unknown_nodes)

    accounted_discarded = (
        counters["deleted"]
        + counters["field_instruction"]
        + counters["fallback"]
        + counters["separator"]
    )
    unaccounted_chars = raw_total_chars - (counters["visible"] + accounted_discarded)
    visible_text = "".join(visible_chunks)
    return {
        "pass": unaccounted_chars == 0,
        "docx_path": str(path),
        "parts_audited": parts_audited,
        "raw_total_chars": raw_total_chars,
        "extracted_visible_chars": counters["visible"],
        "accounted_discarded_chars": accounted_discarded,
        "discarded_breakdown": {
            "deleted": counters["deleted"],
            "field_instruction": counters["field_instruction"],
            "fallback": counters["fallback"],
            "separator": counters["separator"],
        },
        "excluded_comment_metadata_chars": excluded_comment_metadata_chars,
        "unaccounted_chars": unaccounted_chars,
        "unknown_nodes_seen": sorted(set(unknown_nodes)),
        "visible_text_sha256": _sha256_text(visible_text),
        "visible_text_preview": _clip(visible_text, PREVIEW_MAX_CHARS),
    }


def _mask_structural_tokens(text: str) -> str:
    masked = text
    for pattern in STRUCTURAL_TOKEN_PATTERNS:
        masked = pattern.sub(lambda m: " " * (m.end() - m.start()), masked)
    return masked


def _canonical_decimal(mag_str: str, exp_str: str) -> Decimal:
    cleaned_mag = mag_str.replace(",", "")
    cleaned_exp = exp_str.replace("\u2212", "-")
    try:
        return Decimal(f"{cleaned_mag}{cleaned_exp}").normalize()
    except InvalidOperation:
        return Decimal(cleaned_mag)


def _infer_context_polarity(masked_text: str, start_idx: int) -> tuple[int, str]:
    win_start = max(0, start_idx - POLARITY_CONTEXT_WINDOW_CHARS)
    window = masked_text[win_start:start_idx]
    breaks = list(CLAUSE_BREAK_RE.finditer(window))
    if breaks:
        window = window[breaks[-1].end():]
    contrasts = list(CONTRAST_CONNECTOR_RE.finditer(window))
    if contrasts:
        window = window[contrasts[-1].end():]

    neg_matches = list(NEGATIVE_POLARITY_CONTEXT_RE.finditer(window))
    pos_matches = list(POSITIVE_POLARITY_CONTEXT_RE.finditer(window))
    neg_end = neg_matches[-1].end() if neg_matches else -1
    pos_end = pos_matches[-1].end() if pos_matches else -1
    if neg_end > pos_end and neg_matches:
        return -1, neg_matches[-1].group(0).strip()
    if pos_end > neg_end and pos_matches:
        return 1, pos_matches[-1].group(0).strip()
    return 0, ""


def _extract_number_records(text: str) -> list[dict[str, Any]]:
    masked = _mask_structural_tokens(text)
    records: list[dict[str, Any]] = []
    for match in NUMBER_TOKEN_RE.finditer(masked):
        sign_raw = match.group("sign") or ""
        start = match.start()
        if sign_raw in ("-", "\u2212") and start > 0 and masked[start - 1] in "0123456789%":
            sign_raw = ""
            token_start = match.start("mag")
        else:
            token_start = start

        mag_str = match.group("mag")
        exp_str = match.group("exp") or ""
        pct_str = match.group("pct") or ""
        raw_token = masked[token_start:match.end()]
        mag_dec = _canonical_decimal(mag_str, exp_str)
        is_pct = bool(pct_str)

        if sign_raw in ("-", "\u2212"):
            explicit_sign = -1
            eff_pol = -1
            pol_source = "sign"
            verb_phrase = ""
        elif sign_raw == "+":
            explicit_sign = 1
            eff_pol = 1
            pol_source = "sign"
            verb_phrase = ""
        else:
            explicit_sign = 0
            eff_pol, verb_phrase = _infer_context_polarity(masked, token_start)
            pol_source = "verb" if eff_pol != 0 else "unsigned"

        records.append(
            {
                "raw": raw_token,
                "mag": mag_dec,
                "is_pct": is_pct,
                "explicit_sign": explicit_sign,
                "eff_pol": eff_pol,
                "pol_source": pol_source,
                "verb_phrase": verb_phrase,
                "display_phrase": f"{verb_phrase} {raw_token}".strip() if verb_phrase else raw_token,
            }
        )
    return records


def _polarities_compatible(pol_a: int, pol_b: int) -> bool:
    if pol_a == pol_b:
        return True
    if pol_a == -1 or pol_b == -1:
        return False
    return True


def _parse_reference_number_keys(raw_spec: str) -> tuple[str, tuple[Decimal, bool, int] | None]:
    stripped = raw_spec.strip()
    recs = _extract_number_records(stripped)
    if not recs:
        return stripped, None
    first = recs[0]
    return stripped, (first["mag"], first["is_pct"], first["eff_pol"])


def _record_matches_spec(rec: dict[str, Any], raw_key: str, parsed_key: tuple[Decimal, bool, int] | None) -> bool:
    if rec["raw"] == raw_key or rec["display_phrase"] == raw_key:
        return True
    if parsed_key is None:
        return False
    k_mag, k_pct, k_pol = parsed_key
    if rec["mag"] != k_mag or rec["is_pct"] != k_pct:
        return False
    if k_pol == 0:
        return True
    return rec["eff_pol"] == k_pol


def verify_dual_mode_numbers(
    source_text: str,
    revised_text: str,
    mode: str = "strict",
    declared_omitted_to_display: Mapping[str, str] | None = None,
    valid_displays: Sequence[str] | None = None,
    downstream_referenced_numbers: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Verify number conservation in 'strict' (polarity-verb equivalence) or 'condensed' (display-mapped + no Class B orphans) mode."""
    if mode not in VALID_NUMBER_MODES:
        raise ValueError(f"Unsupported mode {mode!r}; expected one of {VALID_NUMBER_MODES}")

    src_records = _extract_number_records(source_text)
    rev_records = _extract_number_records(revised_text)

    used_rev_indices: set[int] = set()
    matched_src_indices: set[int] = set()
    polarity_equivalences: list[dict[str, str]] = []
    polarity_flips: list[dict[str, str]] = []

    for s_idx, s_rec in enumerate(src_records):
        exact_candidate: int | None = None
        equiv_candidate: int | None = None
        for r_idx, r_rec in enumerate(rev_records):
            if r_idx in used_rev_indices:
                continue
            if s_rec["mag"] == r_rec["mag"] and s_rec["is_pct"] == r_rec["is_pct"]:
                if _polarities_compatible(s_rec["eff_pol"], r_rec["eff_pol"]):
                    if s_rec["explicit_sign"] == r_rec["explicit_sign"] and s_rec["eff_pol"] == r_rec["eff_pol"]:
                        exact_candidate = r_idx
                        break
                    if equiv_candidate is None:
                        equiv_candidate = r_idx
        chosen = exact_candidate if exact_candidate is not None else equiv_candidate
        if chosen is not None:
            used_rev_indices.add(chosen)
            matched_src_indices.add(s_idx)
            r_rec = rev_records[chosen]
            if s_rec["explicit_sign"] != r_rec["explicit_sign"] and s_rec["eff_pol"] == r_rec["eff_pol"]:
                polarity_equivalences.append(
                    {"source": s_rec["display_phrase"], "revised": r_rec["display_phrase"]}
                )

    for s_idx, s_rec in enumerate(src_records):
        if s_idx in matched_src_indices:
            continue
        for r_idx, r_rec in enumerate(rev_records):
            if r_idx in used_rev_indices:
                continue
            if s_rec["mag"] == r_rec["mag"] and s_rec["is_pct"] == r_rec["is_pct"]:
                if not _polarities_compatible(s_rec["eff_pol"], r_rec["eff_pol"]):
                    used_rev_indices.add(r_idx)
                    matched_src_indices.add(s_idx)
                    polarity_flips.append(
                        {"source": s_rec["display_phrase"], "revised": r_rec["display_phrase"]}
                    )
                    break

    omitted_records = [src_records[i] for i in range(len(src_records)) if i not in matched_src_indices]
    introduced_numbers = [rev_records[j]["display_phrase"] for j in range(len(rev_records)) if j not in used_rev_indices]

    valid_mapped_omissions: list[dict[str, str]] = []
    unmapped_omissions: list[str] = []
    invalid_display_mappings: list[dict[str, str]] = []
    class_b_downstream_orphans: list[str] = []

    if mode == "condensed":
        valid_display_set = {str(d).strip() for d in (valid_displays or ()) if str(d).strip()}
        downstream_specs = [
            _parse_reference_number_keys(str(item)) for item in (downstream_referenced_numbers or ())
        ]
        declared_entries = [
            (_parse_reference_number_keys(str(k)), str(v).strip())
            for k, v in (declared_omitted_to_display or {}).items()
        ]
        for o_rec in omitted_records:
            is_downstream = any(
                _record_matches_spec(o_rec, raw_k, parsed_k) for raw_k, parsed_k in downstream_specs
            )
            if is_downstream:
                class_b_downstream_orphans.append(o_rec["display_phrase"])
                continue
            matched_display: str | None = None
            for (raw_k, parsed_k), disp_target in declared_entries:
                if _record_matches_spec(o_rec, raw_k, parsed_k):
                    matched_display = disp_target
                    break
            if matched_display is None:
                unmapped_omissions.append(o_rec["display_phrase"])
            elif matched_display not in valid_display_set:
                invalid_display_mappings.append(
                    {"number": o_rec["display_phrase"], "declared_display": matched_display}
                )
            else:
                valid_mapped_omissions.append(
                    {"number": o_rec["display_phrase"], "display": matched_display}
                )
        passed = (
            len(polarity_flips) == 0
            and len(introduced_numbers) == 0
            and len(class_b_downstream_orphans) == 0
            and len(unmapped_omissions) == 0
            and len(invalid_display_mappings) == 0
        )
    else:
        passed = (
            len(polarity_flips) == 0
            and len(introduced_numbers) == 0
            and len(omitted_records) == 0
        )

    return {
        "pass": passed,
        "mode": mode,
        "source_number_count": len(src_records),
        "revised_number_count": len(rev_records),
        "polarity_equivalences": polarity_equivalences,
        "polarity_flips": polarity_flips,
        "introduced_numbers": introduced_numbers,
        "omitted_numbers": [r["display_phrase"] for r in omitted_records],
        "valid_mapped_omissions": valid_mapped_omissions,
        "unmapped_omissions": unmapped_omissions,
        "invalid_display_mappings": invalid_display_mappings,
        "class_b_downstream_orphans": class_b_downstream_orphans,
    }


def _parse_author_reply_entries(response_text: str) -> list[dict[str, str]]:
    if not response_text or not response_text.strip():
        return []
    lines = response_text.splitlines()
    has_structured_headers = any(
        COMMENT_HEADER_RE.match(ln) or RESPONSE_HEADER_RE.match(ln) for ln in lines
    )
    if not has_structured_headers:
        author_lines = [ln for ln in lines if not ln.lstrip().startswith(">")]
        return [{"entry_id": "entry_1", "reply_text": "\n".join(author_lines).strip()}]

    entries: list[dict[str, str]] = []
    current_entry_id: str | None = None
    in_reply = False
    reply_buf: list[str] = []
    entry_seq = 0

    for line in lines:
        resp_match = RESPONSE_HEADER_RE.match(line)
        if resp_match:
            if current_entry_id is None:
                entry_seq += 1
                current_entry_id = f"entry_{entry_seq}"
            elif in_reply:
                entries.append({"entry_id": current_entry_id, "reply_text": "\n".join(reply_buf).strip()})
                reply_buf = []
                entry_seq += 1
                current_entry_id = f"entry_{entry_seq}"
            in_reply = True
            rest = resp_match.group("rest").strip()
            if rest:
                reply_buf.append(rest)
            continue

        comm_match = COMMENT_HEADER_RE.match(line)
        if comm_match:
            if current_entry_id is not None:
                entries.append({"entry_id": current_entry_id, "reply_text": "\n".join(reply_buf).strip()})
            entry_seq += 1
            current_entry_id = f"entry_{entry_seq}"
            in_reply = False
            reply_buf = []
            continue

        if in_reply and not line.lstrip().startswith(">"):
            reply_buf.append(line)

    if current_entry_id is not None:
        entries.append({"entry_id": current_entry_id, "reply_text": "\n".join(reply_buf).strip()})
    return entries


def audit_revision_triad(
    clean_docx: Path | str,
    tracked_docx: Path | str,
    response_text: str,
) -> dict[str, Any]:
    """Audit Clean DOCX vs Tracked-Accepted view and scan author response entries for promises/empty replies/unresolved locators."""
    clean_path = Path(clean_docx).expanduser().resolve()
    tracked_path = Path(tracked_docx).expanduser().resolve()

    clean_paragraphs, _, clean_rev_errors = _extract_document_paragraphs(clean_path, mode="accepted")
    tracked_accepted_paragraphs, _, tracked_rev_errors = _extract_document_paragraphs(
        tracked_path, mode="accepted"
    )
    clean_vs_tracked_mismatches = _diff_paragraph_lists(
        clean_paragraphs,
        tracked_accepted_paragraphs,
        expected_label="clean_text",
        actual_label="tracked_accepted_text",
    )

    entries = _parse_author_reply_entries(response_text)
    unanswered_entries: list[dict[str, str]] = []
    unfulfilled_promises: list[dict[str, str]] = []
    placeholder_locators: list[dict[str, str]] = []

    if not entries:
        unanswered_entries.append(
            {
                "code": "TRIAD_UNANSWERED_ENTRY",
                "entry_id": "response_document",
                "detail": "Response text is empty.",
            }
        )
    else:
        for entry in entries:
            eid = entry["entry_id"]
            rtxt = entry["reply_text"].strip()
            if not rtxt or EMPTY_REPLY_MARKER_RE.match(rtxt):
                unanswered_entries.append(
                    {
                        "code": "TRIAD_UNANSWERED_ENTRY",
                        "entry_id": eid,
                        "detail": f"Empty or unresolved author reply for {eid}.",
                    }
                )
                continue
            for m_prom in FUTURE_PROMISE_RE.finditer(rtxt):
                unfulfilled_promises.append(
                    {
                        "code": "TRIAD_FINAL_UNFULFILLED_PROMISE",
                        "entry_id": eid,
                        "match": m_prom.group(0),
                        "snippet": _clip(rtxt),
                    }
                )
            for m_loc in UNRESOLVED_LOCATOR_RE.finditer(rtxt):
                placeholder_locators.append(
                    {
                        "code": "TRIAD_FINAL_PLACEHOLDER_LOCATOR",
                        "entry_id": eid,
                        "match": m_loc.group(0),
                        "snippet": _clip(rtxt),
                    }
                )

    passed = (
        len(clean_vs_tracked_mismatches) == 0
        and len(clean_rev_errors) == 0
        and len(tracked_rev_errors) == 0
        and len(unanswered_entries) == 0
        and len(unfulfilled_promises) == 0
        and len(placeholder_locators) == 0
    )
    return {
        "pass": passed,
        "clean_docx": str(clean_path),
        "tracked_docx": str(tracked_path),
        "clean_paragraph_count": len(clean_paragraphs),
        "tracked_accepted_paragraph_count": len(tracked_accepted_paragraphs),
        "clean_vs_tracked_mismatches": clean_vs_tracked_mismatches,
        "ooxml_revision_errors": clean_rev_errors + tracked_rev_errors,
        "author_reply_entry_count": len(entries),
        "unanswered_entries": unanswered_entries,
        "unfulfilled_promises": unfulfilled_promises,
        "placeholder_locators": placeholder_locators,
    }


def _build_cli_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_red = sub.add_parser("redlining", help="Revert new Track Changes and catch stealth untracked edits")
    p_red.add_argument("original_docx", type=Path)
    p_red.add_argument("revised_docx", type=Path)

    p_cm = sub.add_parser("char-mass", help="Verify DOCX Char-Mass Backstop (unaccounted_chars == 0)")
    p_cm.add_argument("docx_path", type=Path)

    p_num = sub.add_parser("numbers", help="Verify dual-mode number conservation")
    p_num.add_argument("source_file", type=Path)
    p_num.add_argument("revised_file", type=Path)
    p_num.add_argument("--mode", choices=VALID_NUMBER_MODES, default="strict")
    p_num.add_argument("--mapping-json", type=Path)
    p_num.add_argument("--valid-display", action="append", default=[])
    p_num.add_argument("--downstream-number", action="append", default=[])

    p_tri = sub.add_parser("triad", help="Verify Clean vs Tracked-Accepted parity and Response Letter completeness")
    p_tri.add_argument("clean_docx", type=Path)
    p_tri.add_argument("tracked_docx", type=Path)
    p_tri.add_argument("response_file", type=Path)
    return parser


def main() -> int:
    args = _build_cli_parser().parse_args()
    if args.command == "redlining":
        report = audit_ooxml_redlining(args.original_docx, args.revised_docx)
    elif args.command == "char-mass":
        report = audit_docx_char_mass_backstop(args.docx_path)
    elif args.command == "numbers":
        mapping = json.loads(args.mapping_json.read_text(encoding="utf-8")) if args.mapping_json else None
        report = verify_dual_mode_numbers(
            args.source_file.read_text(encoding="utf-8"),
            args.revised_file.read_text(encoding="utf-8"),
            mode=args.mode,
            declared_omitted_to_display=mapping,
            valid_displays=args.valid_display,
            downstream_referenced_numbers=args.downstream_number,
        )
    else:
        report = audit_revision_triad(
            args.clean_docx,
            args.tracked_docx,
            args.response_file.read_text(encoding="utf-8"),
        )
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if report["pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
