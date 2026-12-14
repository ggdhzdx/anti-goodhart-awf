#!/usr/bin/env python3
"""Preserve and audit live embedded OLE objects (e.g. ChemDraw <w:object> + word/embeddings/*.bin) in DOCX packages."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any
import zipfile

from docx import Document
from lxml import etree

NAMESPACES = {
    "o": "urn:schemas-microsoft-com:office:office",
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
}


def count_ole_objects_and_embeddings(docx_path: Path) -> dict[str, int]:
    """Count <w:object> XML nodes and word/embeddings/* binary streams in a DOCX archive."""
    resolved = docx_path.expanduser().resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"DOCX archive not found: {resolved}")
    with zipfile.ZipFile(resolved) as zf:
        names = set(zf.namelist())
        emb_cnt = sum(1 for n in names if n.startswith("word/embeddings/") and not n.endswith("/"))
        root = etree.fromstring(zf.read("word/document.xml"))
        obj_cnt = int(root.xpath("count(.//w:object)", namespaces=NAMESPACES))
    return {"ole_objects": obj_cnt, "ole_embeddings_count": emb_cnt}


def verify_ole_preservation_parity(
    baseline_ole_objects: int,
    baseline_ole_embeddings: int,
    current_ole_objects: int,
    current_ole_embeddings: int,
    allow_ole_drop: bool = False,
) -> dict[str, bool | int]:
    """Fail-closed verify that live ChemDraw/Visio OLE objects and binary embeddings were not dropped during DOCX rebuild."""
    if min(baseline_ole_objects, baseline_ole_embeddings, current_ole_objects, current_ole_embeddings) < 0:
        raise ValueError("OLE object and embedding counts must be non-negative.")
    obj_delta = int(current_ole_objects) - int(baseline_ole_objects)
    emb_delta = int(current_ole_embeddings) - int(baseline_ole_embeddings)
    if not allow_ole_drop and (obj_delta < 0 or emb_delta < 0):
        raise ValueError(
            f"Live OLE object loss detected: baseline=({baseline_ole_objects} w:object, {baseline_ole_embeddings} embeddings) "
            f"-> current=({current_ole_objects} w:object, {current_ole_embeddings} embeddings)."
        )
    return {
        "ole_parity_ok": True,
        "ole_object_delta": obj_delta,
        "ole_embedding_delta": emb_delta,
    }


def extract_live_ole_paragraphs(doc: Document) -> list[dict[str, Any]]:
    """Clone or detach <w:p> elements containing live <w:object> ChemDraw schemes from an opened Document."""
    ole_items: list[dict[str, Any]] = []
    for idx, para in enumerate(doc.paragraphs):
        objs = para._p.xpath(".//w:object", namespaces=NAMESPACES)
        if objs:
            ole_items.append(
                {
                    "paragraph_index": idx,
                    "ole_count": len(objs),
                    "paragraph_xml_clone": copy.deepcopy(para._p),
                }
            )
    return ole_items
