#!/usr/bin/env python3
"""Lossless lxml.etree DOCX media replacement with exact aspect-ratio & namespace preservation.

Replaces embedded figures inside word/media/* while updating both <wp:extent> and
<pic:spPr>/<a:xfrm>/<a:ext> EMU dimensions to match each replacement image's true pixel
aspect ratio (with optional height capping for tall multi-panel figures). Uses lxml.etree
exclusively so all unused xmlns:* declarations referenced by mc:Ignorable stay intact
and Microsoft Word desktop COM opens the output cleanly without corruption dialogs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
from typing import Any, Mapping
import zipfile

from lxml import etree

EMU_PER_INCH = 914400
DEFAULT_MAX_HEIGHT_IN = 8.6
MIN_MAX_HEIGHT_IN = 1.0
MAX_MAX_HEIGHT_IN = 20.0
HASH_CHUNK_BYTES = 65536
ZERO_INT = 0
ONE_INT = 1
TWO_INT = 2
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PNG_SIG_LEN = 8
PNG_IHDR_OFFSET = 16
PNG_IHDR_END = 24
MEDIA_PREFIX = "word/media/"

NS_MAIN = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS_REL_OFFICE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_REL_PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
NS_WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS_PIC = "http://schemas.openxmlformats.org/drawingml/2006/picture"
NS_MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"

XPATH_NS = {
    "w": NS_MAIN,
    "r": NS_REL_OFFICE,
    "wp": NS_WP,
    "a": NS_A,
    "pic": NS_PIC,
}


def sha256_bytes(data: bytes) -> str:
    """Return lowercase hexadecimal SHA-256 digest of bytes."""
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    """Return lowercase hexadecimal SHA-256 digest of a file on disk."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(HASH_CHUNK_BYTES)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def normalize_media_member(key: str) -> str:
    """Normalize a media key like 'image1.png' or 'media/image1.png' to 'word/media/image1.png'."""
    cleaned = key.replace("\\", "/").lstrip("/")
    if cleaned.startswith(MEDIA_PREFIX):
        return cleaned
    if cleaned.startswith("media/"):
        return f"word/{cleaned}"
    return f"{MEDIA_PREFIX}{cleaned}"


def read_image_pixel_size(path: Path) -> tuple[int, int]:
    """Read (width_px, height_px) from PNG header directly or fall back to Pillow."""
    raw_head = path.read_bytes()
    if len(raw_head) >= PNG_IHDR_END and raw_head[:PNG_SIG_LEN] == PNG_SIGNATURE:
        width_px, height_px = struct.unpack(">II", raw_head[PNG_IHDR_OFFSET:PNG_IHDR_END])
        if width_px <= ZERO_INT or height_px <= ZERO_INT:
            raise ValueError(f"Invalid PNG pixel dimensions {(width_px, height_px)} in {path}")
        return int(width_px), int(height_px)
    try:
        from PIL import Image  # type: ignore[import-not-found]
    except ImportError as exc:
        raise ValueError(f"Non-PNG image requires Pillow to inspect pixel dimensions: {path}") from exc
    with Image.open(path) as img:
        width_px, height_px = img.size
    if width_px <= ZERO_INT or height_px <= ZERO_INT:
        raise ValueError(f"Invalid image pixel dimensions {(width_px, height_px)} in {path}")
    return int(width_px), int(height_px)


def compute_aspect_emu(
    orig_cx: int,
    width_px: int,
    height_px: int,
    max_height_in: float = DEFAULT_MAX_HEIGHT_IN,
) -> tuple[int, int]:
    """Compute (new_cx, new_cy) in EMU preserving width_px:height_px with height cap."""
    if orig_cx <= ZERO_INT or width_px <= ZERO_INT or height_px <= ZERO_INT:
        raise ValueError("EMU extent and pixel dimensions must be strictly positive.")
    if not math.isfinite(max_height_in) or max_height_in < MIN_MAX_HEIGHT_IN or max_height_in > MAX_MAX_HEIGHT_IN:
        raise ValueError(f"max_height_in out of range [{MIN_MAX_HEIGHT_IN}, {MAX_MAX_HEIGHT_IN}]: {max_height_in}")

    max_cy = int(round(max_height_in * EMU_PER_INCH))
    new_cx = int(orig_cx)
    new_cy = int(round(new_cx * (height_px / width_px)))
    if new_cy > max_cy:
        new_cy = max_cy
        new_cx = int(round(max_cy * (width_px / height_px)))
    return max(ONE_INT, new_cx), max(ONE_INT, new_cy)


def verify_docx_media_parity(
    docx_path: Path,
    expected_media_sha256: Mapping[str, str],
) -> dict[str, Any]:
    """Verify that word/media/* inside docx_path matches expected SHA-256 digests."""
    if not docx_path.is_file():
        raise FileNotFoundError(f"DOCX file not found: {docx_path}")

    actual_hashes: dict[str, str] = {}
    mismatches: list[str] = []
    with zipfile.ZipFile(docx_path, "r") as zf:
        member_names = set(zf.namelist())
        for raw_key, exp_hex in expected_media_sha256.items():
            member = normalize_media_member(raw_key)
            if member not in member_names:
                mismatches.append(f"missing:{member}")
                continue
            got_hex = sha256_bytes(zf.read(member))
            actual_hashes[member] = got_hex
            if got_hex.lower() != exp_hex.strip().lower():
                mismatches.append(f"mismatch:{member}:{got_hex}!={exp_hex}")

    return {
        "pass": len(mismatches) == ZERO_INT,
        "checked": len(expected_media_sha256),
        "mismatches": mismatches,
        "actual_sha256": actual_hashes,
    }


def replace_docx_media_preserve_aspect(
    src_docx: Path,
    dst_docx: Path,
    media_map: Mapping[str, Path | str],
    max_height_in: float = DEFAULT_MAX_HEIGHT_IN,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Replace word/media/* entries in src_docx, preserving aspect ratios and XML namespaces."""
    if not src_docx.is_file():
        raise FileNotFoundError(f"Source DOCX not found: {src_docx}")
    if not overwrite and src_docx.resolve() == dst_docx.resolve():
        raise ValueError("Refusing to overwrite source DOCX in place without overwrite=True.")
    if len(media_map) == ZERO_INT:
        raise ValueError("media_map must specify at least one replacement image.")

    normalized_map: dict[str, Path] = {}
    dim_map: dict[str, tuple[int, int]] = {}
    expected_hashes: dict[str, str] = {}
    replacement_bytes: dict[str, bytes] = {}

    for raw_key, raw_path in media_map.items():
        member = normalize_media_member(raw_key)
        img_path = Path(raw_path)
        if not img_path.is_file():
            raise FileNotFoundError(f"Replacement image not found for {member}: {img_path}")
        dim_map[member] = read_image_pixel_size(img_path)
        img_data = img_path.read_bytes()
        replacement_bytes[member] = img_data
        expected_hashes[member] = sha256_bytes(img_data)
        normalized_map[member] = img_path

    with zipfile.ZipFile(src_docx, "r") as zin:
        all_members = zin.namelist()
        member_set = set(all_members)
        for member in normalized_map:
            if member not in member_set:
                raise KeyError(f"Target media entry {member!r} does not exist in {src_docx}")
        if "word/document.xml" not in member_set or "word/_rels/document.xml.rels" not in member_set:
            raise ValueError(f"Incomplete DOCX package (missing document.xml or rels): {src_docx}")

        rels_root = etree.fromstring(zin.read("word/_rels/document.xml.rels"))
        rid_to_member: dict[str, str] = {}
        for rel in rels_root.findall(f"{{{NS_REL_PKG}}}Relationship"):
            rid = rel.get("Id", "")
            target = rel.get("Target", "")
            if rid and target:
                norm_target = normalize_media_member(target)
                if norm_target in normalized_map:
                    rid_to_member[rid] = norm_target

        doc_root = etree.fromstring(zin.read("word/document.xml"))
        mc_ignorable = doc_root.get(f"{{{NS_MC}}}Ignorable", "")
        root_nsmap_keys = sorted(k for k in doc_root.nsmap if k is not None)

        updates: list[dict[str, Any]] = []
        for drawing in doc_root.xpath(".//w:drawing", namespaces=XPATH_NS):
            blips = drawing.xpath(".//a:blip", namespaces=XPATH_NS)
            matched_member: str | None = None
            matched_rid: str | None = None
            for blip in blips:
                rid = blip.get(f"{{{NS_REL_OFFICE}}}embed", "")
                if rid in rid_to_member:
                    matched_member = rid_to_member[rid]
                    matched_rid = rid
                    break
            if matched_member is None:
                continue

            w_px, h_px = dim_map[matched_member]
            wp_extents = drawing.xpath(".//wp:extent", namespaces=XPATH_NS)
            pic_exts = drawing.xpath(".//pic:spPr/a:xfrm/a:ext", namespaces=XPATH_NS)
            if not wp_extents:
                continue

            orig_cx = int(wp_extents[ZERO_INT].get("cx", str(ZERO_INT)))
            orig_cy = int(wp_extents[ZERO_INT].get("cy", str(ZERO_INT)))
            if orig_cx <= ZERO_INT:
                continue
            new_cx, new_cy = compute_aspect_emu(orig_cx, w_px, h_px, max_height_in=max_height_in)
            for ext in wp_extents:
                ext.set("cx", str(new_cx))
                ext.set("cy", str(new_cy))
            for ext in pic_exts:
                ext.set("cx", str(new_cx))
                ext.set("cy", str(new_cy))
            updates.append(
                {
                    "member": matched_member,
                    "rid": matched_rid,
                    "pixel_size": [w_px, h_px],
                    "old_emu": [orig_cx, orig_cy],
                    "new_emu": [new_cx, new_cy],
                }
            )

        updated_doc_xml = etree.tostring(
            doc_root,
            encoding="UTF-8",
            xml_declaration=True,
            standalone=True,
        )

        dst_docx.parent.mkdir(parents=True, exist_ok=True)
        tmp_dst = dst_docx.with_suffix(dst_docx.suffix + ".tmp")
        with zipfile.ZipFile(tmp_dst, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == "word/document.xml":
                    zout.writestr(item, updated_doc_xml)
                elif item.filename in replacement_bytes:
                    zout.writestr(item, replacement_bytes[item.filename])
                else:
                    zout.writestr(item, zin.read(item.filename))
        tmp_dst.replace(dst_docx)

    parity = verify_docx_media_parity(dst_docx, expected_hashes)
    if not parity["pass"]:
        raise IOError(f"Post-write media SHA-256 parity failed: {parity['mismatches']}")

    return {
        "pass": True,
        "source_docx": str(src_docx),
        "output_docx": str(dst_docx),
        "replaced_count": len(replacement_bytes),
        "drawings_updated": len(updates),
        "preserved_mc_ignorable": mc_ignorable,
        "preserved_nsmap_count": len(root_nsmap_keys),
        "media_sha256": expected_hashes,
        "updates": updates,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--docx", type=Path, required=True, help="Source DOCX path")
    parser.add_argument("--out", type=Path, required=True, help="Output DOCX path")
    parser.add_argument(
        "--map-json",
        type=Path,
        required=True,
        help="JSON mapping word/media/imageX.png (or imageX.png) -> local replacement image path",
    )
    parser.add_argument(
        "--max-height-in",
        type=float,
        default=DEFAULT_MAX_HEIGHT_IN,
        help="Maximum image height in inches before proportional width downscaling",
    )
    parser.add_argument("--overwrite", action="store_true", help="Allow overwriting --docx in place")
    parser.add_argument("--json-out", type=Path, help="Optional JSON summary output path")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    raw_map = json.loads(args.map_json.read_text(encoding="utf-8"))
    if not isinstance(raw_map, dict):
        raise ValueError("--map-json must contain a JSON object mapping media names to image paths.")
    report = replace_docx_media_preserve_aspect(
        args.docx,
        args.out,
        raw_map,
        max_height_in=args.max_height_in,
        overwrite=args.overwrite,
    )
    payload = json.dumps(report, ensure_ascii=False, indent=TWO_INT, sort_keys=True)
    print(payload)
    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(payload + "\n", encoding="utf-8")
    return ZERO_INT if report["pass"] else TWO_INT


if __name__ == "__main__":
    raise SystemExit(main())
