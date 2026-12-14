"""Visual review evidence guard, fail-closed VLM JSON parser, Tier-1 veto aggregator, and panel cropper.

Co-located AWF DesignAG helper module (`1.0.0-rc.29`) that hardens visual QA against:
1. TOCTOU artifact drift (pre/post SHA-256 verification of source and rendered files);
2. Rubber-stamp generic observations (blacklist + minimum non-whitespace character floor);
3. VLM JSON parse bleaching (fail-closed `unreviewed` on empty/malformed/non-finite responses);
4. Aesthetic override of faithfulness/readability defects (Tier-1 veto + Tier-2 tie-breaker + A/B swap);
5. Microscopic composite-figure review blindness (deterministic padded zoomed panel cropping).
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple, Union

import numpy as np
from PIL import Image

MIN_OBS_CHARS: int = 12
DEFAULT_PAD_PX: int = 8
HASH_CHUNK_BYTES: int = 1024 * 1024
VLM_SCORE_MIN: float = 0.0
VLM_SCORE_MAX: float = 10.0
PNG_COMPRESS_LEVEL: int = 6
BOX_COORD_COUNT: int = 4
PAIRWISE_SWAP_MODULUS: int = 2

BASE_VISUAL_DIMENSIONS: Tuple[str, ...] = (
    "composition_layout",
    "text_content",
    "object_completeness",
    "render_integrity",
)

GENERIC_OBSERVATIONS: frozenset[str] = frozenset({
    "good",
    "ok",
    "okay",
    "fine",
    "great",
    "nice",
    "clear",
    "clean",
    "lgtm",
    "looks good",
    "looks fine",
    "look good",
    "looks ok",
    "looks okay",
    "looks great",
    "looks clean",
    "all good",
    "everything looks good",
    "pass",
    "passed",
    "passing",
    "reviewed",
    "checked",
    "verified",
    "approved",
    "acceptable",
    "none",
    "nothing",
    "no issues",
    "no issue",
    "no problem",
    "no problems",
    "no errors",
    "no defects",
    "no issues found",
    "no problems found",
    "no changes needed",
    "没问题",
    "没有问题",
    "无问题",
    "通过",
    "已通过",
    "良好",
    "正常",
    "可以",
    "还行",
    "不错",
    "很好",
    "看起来不错",
    "看起来很好",
    "已检查",
    "已审查",
    "已核查",
    "符合要求",
    "无异常",
    "正常显示",
    "无明显问题",
    "无需修改",
})

_PUNCT_SPACE_RE = re.compile(r"[\s.!。！?？,;，；:：_/\-]+")
_WHITESPACE_RE = re.compile(r"\s+")
_CODE_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL | re.IGNORECASE)
_SAFE_LABEL_RE = re.compile(r"[^A-Za-z0-9._-]+")

_SIDE_A_TOKENS: frozenset[str] = frozenset({"Model", "A"})
_SIDE_B_TOKENS: frozenset[str] = frozenset({"Human", "B"})
_NEUTRAL_TOKENS: frozenset[str] = frozenset({"Both are good", "Both are bad", "Tie"})
_VALID_PAIRWISE_TOKENS: frozenset[str] = _SIDE_A_TOKENS | _SIDE_B_TOKENS | _NEUTRAL_TOKENS


def sha256_file(path: Union[str, Path]) -> str:
    """Return hex SHA-256 digest of an existing regular file."""
    target = Path(path).resolve()
    if not target.is_file():
        raise FileNotFoundError(f"Missing regular file for SHA-256: {target}")
    digest = hashlib.sha256()
    with target.open("rb") as handle:
        while True:
            chunk = handle.read(HASH_CHUNK_BYTES)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def capture_artifact_hashes(
    source_path: Union[str, Path],
    rendered_path: Union[str, Path],
) -> Dict[str, str]:
    """Capture pre-review source and rendered SHA-256 digests for TOCTOU verification."""
    return {
        "source_sha256": sha256_file(source_path),
        "rendered_sha256": sha256_file(rendered_path),
    }


def normalize_observation_text(text: str) -> str:
    """Normalize punctuation and whitespace for rubber-stamp matching."""
    return _PUNCT_SPACE_RE.sub(" ", text.strip().lower()).strip()


def compact_observation_length(text: Any) -> int:
    """Return non-whitespace character count of an observation string."""
    if not isinstance(text, str):
        return 0
    return len(_WHITESPACE_RE.sub("", text))


def is_generic_observation(text: Any) -> bool:
    """Return True when an observation is empty, non-string, or a generic rubber-stamp phrase."""
    if not isinstance(text, str):
        return True
    normalized = normalize_observation_text(text)
    if not normalized:
        return True
    return normalized in GENERIC_OBSERVATIONS


def is_specific_observation(text: Any, min_chars: int = MIN_OBS_CHARS) -> bool:
    """Return True only if observation is non-generic and meets the minimum character floor."""
    if not isinstance(text, str):
        return False
    if is_generic_observation(text):
        return False
    return compact_observation_length(text) >= min_chars


def _append_unique(items: List[str], item: str) -> None:
    if item not in items:
        items.append(item)


def _has_arrow_spec(manifest: Mapping[str, Any], elements: Sequence[Any]) -> bool:
    if bool(manifest.get("has_arrows")):
        return True
    shapes = manifest.get("shapes")
    if isinstance(shapes, list):
        for shape in shapes:
            if not isinstance(shape, dict):
                continue
            start_arrow = shape.get("start_arrow")
            end_arrow = shape.get("end_arrow")
            preset = str(shape.get("preset") or "").lower()
            if start_arrow not in {None, "", "none"} or end_arrow not in {None, "", "none"}:
                return True
            if preset.endswith("arrow"):
                return True
    for elem in elements:
        if isinstance(elem, dict) and str(elem.get("type") or "").lower() in {"arrow", "connector", "line"}:
            return True
    return False


def derive_required_dimensions(
    manifest: Optional[Mapping[str, Any]] = None,
    elements: Optional[Sequence[Any]] = None,
) -> List[str]:
    """Derive required visual inspection dimensions from base rules plus element/manifest content."""
    dims: List[str] = list(BASE_VISUAL_DIMENSIONS)
    mf: Mapping[str, Any] = manifest if isinstance(manifest, Mapping) else {}
    elems: Sequence[Any] = elements if isinstance(elements, (list, tuple)) else ()

    if _has_arrow_spec(mf, elems):
        _append_unique(dims, "arrow_geometry")

    has_raster = bool(mf.get("has_raster_assets")) or bool(mf.get("images")) or any(
        isinstance(e, dict) and str(e.get("type") or "").lower() in {"image", "raster", "bitmap"}
        for e in elems
    )
    if has_raster:
        _append_unique(dims, "raster_assets")

    has_formula = bool(mf.get("has_formulas")) or bool(mf.get("formula_inventory")) or any(
        isinstance(e, dict) and str(e.get("type") or "").lower() in {"formula", "equation", "math"}
        for e in elems
    )
    if has_formula:
        _append_unique(dims, "formulas")

    decomp = mf.get("image2ppt_region_decomposition")
    regions = decomp.get("regions") if isinstance(decomp, dict) else mf.get("regions")
    panels = mf.get("panels")
    has_compound = (
        bool(mf.get("has_compound_diagram"))
        or (isinstance(regions, list) and any(isinstance(r, dict) and r.get("compound_diagram") for r in regions))
        or (isinstance(panels, list) and len(panels) > 1)
    )
    if has_compound:
        _append_unique(dims, "compound_diagram")

    has_chart = bool(mf.get("has_charts")) or any(
        isinstance(e, dict) and str(e.get("type") or "").lower() in {"chart", "plot", "axis"}
        for e in elems
    )
    if has_chart:
        _append_unique(dims, "chart_axes_and_data")

    return dims


def _check_toctou_hashes(
    record: Mapping[str, Any],
    cur_source_sha: str,
    cur_rendered_sha: str,
    pre_hashes: Optional[Mapping[str, Any]],
    errors: List[str],
) -> None:
    if record.get("source_sha256") != cur_source_sha:
        errors.append("source_sha256 does not match current source artifact")
    if record.get("rendered_sha256") != cur_rendered_sha:
        errors.append("rendered_sha256 does not match current rendered artifact")

    if "pre_source_sha256" in record and record["pre_source_sha256"] != cur_source_sha:
        errors.append("TOCTOU tamper detected: record pre_source_sha256 differs from current source artifact")
    if "pre_rendered_sha256" in record and record["pre_rendered_sha256"] != cur_rendered_sha:
        errors.append("TOCTOU tamper detected: record pre_rendered_sha256 differs from current rendered artifact")

    if pre_hashes is not None:
        if not isinstance(pre_hashes, Mapping):
            errors.append("pre_hashes must be a mapping with source_sha256 and rendered_sha256")
            return
        if pre_hashes.get("source_sha256") != cur_source_sha:
            errors.append("TOCTOU tamper detected: source artifact changed between pre-check and post-check")
        if pre_hashes.get("rendered_sha256") != cur_rendered_sha:
            errors.append("TOCTOU tamper detected: rendered artifact changed between pre-check and post-check")


def validate_visual_review_evidence(
    record: Any,
    source_path: Union[str, Path],
    rendered_path: Union[str, Path],
    pre_hashes: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Verify TOCTOU artifact hashes, element-driven dimensions, and non-generic observations."""
    errors: List[str] = []
    cur_source_sha: Optional[str] = None
    cur_rendered_sha: Optional[str] = None

    try:
        cur_source_sha = sha256_file(source_path)
    except OSError as exc:
        errors.append(f"source artifact unreadable: {exc}")

    try:
        cur_rendered_sha = sha256_file(rendered_path)
    except OSError as exc:
        errors.append(f"rendered artifact unreadable: {exc}")

    if not isinstance(record, Mapping):
        errors.append("visual review record must be a mapping")
        return {
            "passed": False,
            "status": "FAIL",
            "errors": errors,
            "required_dimensions": list(BASE_VISUAL_DIMENSIONS),
            "verified_hashes": {"source_sha256": cur_source_sha, "rendered_sha256": cur_rendered_sha},
            "toctou_checked": pre_hashes is not None,
        }

    if cur_source_sha is not None and cur_rendered_sha is not None:
        _check_toctou_hashes(record, cur_source_sha, cur_rendered_sha, pre_hashes, errors)

    if record.get("reviewed") is not True:
        errors.append("record.reviewed must be explicitly True")

    required_dims = derive_required_dimensions(
        manifest=record.get("manifest") if isinstance(record.get("manifest"), Mapping) else None,
        elements=record.get("elements") if isinstance(record.get("elements"), (list, tuple)) else None,
    )
    extra_required = record.get("required_dimensions")
    if isinstance(extra_required, list):
        for dim_name in extra_required:
            if isinstance(dim_name, str) and dim_name.strip():
                _append_unique(required_dims, dim_name.strip())

    checks = record.get("checks")
    if checks is None and "dimensions" in record:
        checks = record.get("dimensions")
    if not isinstance(checks, Mapping):
        errors.append("record must contain a checks (or dimensions) mapping")
    else:
        for dim in required_dims:
            if dim not in checks:
                errors.append(f"missing required element-driven dimension: {dim}")
                continue
            obs = checks[dim]
            if is_generic_observation(obs):
                errors.append(f"dimension '{dim}' rejected generic rubber-stamp observation")
            elif compact_observation_length(obs) < MIN_OBS_CHARS:
                errors.append(
                    f"dimension '{dim}' observation shorter than {MIN_OBS_CHARS} non-whitespace characters"
                )
        for dim, obs in checks.items():
            if dim in required_dims:
                continue
            if is_generic_observation(obs):
                errors.append(f"extra dimension '{dim}' rejected generic rubber-stamp observation")
            elif compact_observation_length(obs) < MIN_OBS_CHARS:
                errors.append(
                    f"extra dimension '{dim}' observation shorter than {MIN_OBS_CHARS} non-whitespace characters"
                )

    passed = len(errors) == 0
    return {
        "passed": passed,
        "status": "PASS" if passed else "FAIL",
        "errors": errors,
        "required_dimensions": required_dims,
        "verified_hashes": {
            "source_sha256": cur_source_sha,
            "rendered_sha256": cur_rendered_sha,
        },
        "toctou_checked": pre_hashes is not None,
    }


def _unreviewed_payload(reason: str, error_code: str) -> Dict[str, Any]:
    return {
        "status": "unreviewed",
        "reviewed": False,
        "score": None,
        "issues": [reason],
        "error": error_code,
    }


def _reject_nonfinite_json_constant(token: str) -> Any:
    raise ValueError(f"Non-finite JSON constant rejected: {token}")


def _extract_string_list(data: Mapping[str, Any], key: str) -> Tuple[Optional[List[str]], Optional[str]]:
    if key not in data:
        return None, None
    raw_val = data[key]
    if not isinstance(raw_val, list):
        return None, f"field '{key}' must be a list of strings"
    cleaned: List[str] = []
    for item in raw_val:
        if not isinstance(item, str) or not item.strip():
            return None, f"field '{key}' contains empty or non-string entry"
        cleaned.append(item.strip())
    return cleaned, None


def parse_vlm_review_json(raw_text: Any) -> Dict[str, Any]:
    """Fail-closed VLM review JSON parser; never bleaches empty or malformed output to PASS."""
    if not isinstance(raw_text, str) or not raw_text.strip():
        return _unreviewed_payload("Empty or non-string VLM review payload", "empty_input")

    candidate = raw_text.strip()
    fence_match = _CODE_FENCE_RE.match(candidate)
    if fence_match is not None:
        candidate = fence_match.group(1).strip()

    try:
        parsed = json.loads(candidate, parse_constant=_reject_nonfinite_json_constant)
    except (ValueError, TypeError) as exc:
        return _unreviewed_payload(f"Malformed VLM review JSON: {exc}", "json_parse_error")

    if not isinstance(parsed, dict):
        return _unreviewed_payload("VLM review JSON root must be an object", "non_object_root")

    raw_score = parsed.get("score")
    score_val: Optional[float] = None
    if raw_score is not None:
        if type(raw_score) is bool or not isinstance(raw_score, (int, float)):
            return _unreviewed_payload("VLM review score must be a finite number", "invalid_score_type")
        f_score = float(raw_score)
        if not math.isfinite(f_score) or not (VLM_SCORE_MIN <= f_score <= VLM_SCORE_MAX):
            return _unreviewed_payload("VLM review score out of [0, 10] or non-finite", "invalid_score_range")
        score_val = f_score

    issues_list, issues_err = _extract_string_list(parsed, "issues")
    if issues_err is not None:
        return _unreviewed_payload(issues_err, "invalid_issues")
    suggestions_list, sugg_err = _extract_string_list(parsed, "critic_suggestions")
    if sugg_err is not None:
        return _unreviewed_payload(sugg_err, "invalid_critic_suggestions")

    merged_issues: List[str] = []
    for src_list in (issues_list, suggestions_list):
        if src_list is not None:
            for item in src_list:
                _append_unique(merged_issues, item)

    raw_verdict = parsed.get("verdict")
    verdict_norm = ""
    if raw_verdict is not None:
        if not isinstance(raw_verdict, str) or not raw_verdict.strip():
            return _unreviewed_payload("VLM review verdict must be a non-empty string", "invalid_verdict")
        verdict_norm = raw_verdict.strip().lower()
        if verdict_norm in {"unreviewed", "error", "unknown"}:
            return _unreviewed_payload(f"VLM review explicitly reported '{verdict_norm}'", "explicit_unreviewed")

    checks_obj = parsed.get("checks")
    has_specific_checks = False
    if checks_obj is not None:
        if not isinstance(checks_obj, dict) or not checks_obj:
            return _unreviewed_payload("VLM review checks must be a non-empty object", "invalid_checks")
        for dim_name, obs in checks_obj.items():
            if not isinstance(dim_name, str) or not is_specific_observation(obs):
                return _unreviewed_payload(
                    f"VLM review check '{dim_name}' failed specificity validation",
                    "generic_or_short_check",
                )
        has_specific_checks = True

    if not merged_issues and score_val is None and not has_specific_checks:
        return _unreviewed_payload(
            "VLM review JSON contains no score, issues, or specific check observations",
            "empty_evaluation_evidence",
        )

    needs_revision = bool(merged_issues) or verdict_norm in {"fail", "needs-revision", "needs_revision", "reject"}
    return {
        "status": "needs-revision" if needs_revision else "reviewed",
        "reviewed": True,
        "score": score_val,
        "issues": merged_issues,
        "error": None,
    }


def _normalize_pairwise_label(label: Any, dim_name: str) -> Tuple[str, str]:
    """Validate pairwise judge label and return (canonical_side, vocabulary_family)."""
    if not isinstance(label, str) or not label.strip():
        raise ValueError(f"Dimension '{dim_name}' must be a non-empty pairwise outcome string")
    cleaned = label.strip()
    if cleaned not in _VALID_PAIRWISE_TOKENS:
        raise ValueError(f"Unsupported pairwise outcome '{cleaned}' for dimension '{dim_name}'")
    if cleaned == "Model":
        return "SIDE_1", "model_human"
    if cleaned == "Human":
        return "SIDE_2", "model_human"
    if cleaned == "A":
        return "SIDE_1", "ab"
    if cleaned == "B":
        return "SIDE_2", "ab"
    return "NEUTRAL", "neutral"


def _resolve_tier_pair(side_left: str, side_right: str) -> str:
    if side_left == side_right:
        return "TIE" if side_left == "NEUTRAL" else side_left
    if side_left == "SIDE_1" and side_right == "NEUTRAL":
        return "SIDE_1"
    if side_right == "SIDE_1" and side_left == "NEUTRAL":
        return "SIDE_1"
    if side_left == "SIDE_2" and side_right == "NEUTRAL":
        return "SIDE_2"
    if side_right == "SIDE_2" and side_left == "NEUTRAL":
        return "SIDE_2"
    return "TIE"


def _decode_side(canonical_side: str, family: str) -> str:
    if canonical_side == "TIE":
        return "Tie"
    if family == "ab":
        return "A" if canonical_side == "SIDE_1" else "B"
    return "Model" if canonical_side == "SIDE_1" else "Human"


def tier_veto_aggregate(
    faithfulness: str,
    readability: str,
    conciseness: str,
    aesthetics: str,
) -> Dict[str, Any]:
    """Two-tier hierarchical veto aggregation: Tier-1 (faithfulness, readability) vetoes Tier-2."""
    raw_dims = {
        "faithfulness": faithfulness,
        "readability": readability,
        "conciseness": conciseness,
        "aesthetics": aesthetics,
    }
    parsed = {name: _normalize_pairwise_label(val, name) for name, val in raw_dims.items()}
    families = {fam for _, fam in parsed.values() if fam != "neutral"}
    if len(families) > 1:
        raise ValueError("Do not mix Model/Human labels with A/B labels in one tier_veto_aggregate call")
    vocab_family = next(iter(families)) if families else "model_human"

    tier1_canon = _resolve_tier_pair(parsed["faithfulness"][0], parsed["readability"][0])
    tier2_canon = _resolve_tier_pair(parsed["conciseness"][0], parsed["aesthetics"][0])

    tier1_label = _decode_side(tier1_canon, vocab_family)
    tier2_label = _decode_side(tier2_canon, vocab_family)

    if tier1_canon != "TIE":
        decided_tier = 1
        winner = tier1_label
        veto_applied = True
        reasoning = (
            f"Tier1({faithfulness}, {readability}) -> {tier1_label} "
            f"[Veto applied; Tier2({conciseness}, {aesthetics})={tier2_label} cannot override]"
        )
    else:
        decided_tier = 2
        winner = tier2_label
        veto_applied = False
        reasoning = (
            f"Tier1({faithfulness}, {readability}) -> Tie; "
            f"Tier2({conciseness}, {aesthetics}) -> {tier2_label} [Tie-breaker]"
        )

    return {
        "winner": winner,
        "decided_at_tier": decided_tier,
        "tier1_outcome": tier1_label,
        "tier2_outcome": tier2_label,
        "tier1_veto_applied": veto_applied,
        "dimensions": raw_dims,
        "reasoning": reasoning,
    }


def pairwise_swap_order(seed: Union[int, str]) -> Dict[str, Any]:
    """Deterministic position-bias A/B swap schedule derived from SHA-256 of seed."""
    if type(seed) is bool or not isinstance(seed, (int, str)):
        raise ValueError("seed must be an int or str")
    digest_bytes = hashlib.sha256(f"designag-ab-swap:{seed}".encode("utf-8")).digest()
    swapped = (digest_bytes[0] % PAIRWISE_SWAP_MODULUS) == 1
    order = ("B", "A") if swapped else ("A", "B")
    return {
        "seed": seed,
        "swapped": swapped,
        "order": order,
        "slot_to_candidate": {"left": order[0], "right": order[1]},
        "candidate_to_slot": {order[0]: "left", order[1]: "right"},
    }


def unswap_pairwise_winner(slot_winner: str, swapped: bool) -> str:
    """Map presented slot winner ('A'/'B' or 'left'/'right') back to original candidate ID."""
    if not isinstance(swapped, bool):
        raise ValueError("swapped must be a boolean")
    cleaned = slot_winner.strip() if isinstance(slot_winner, str) else ""
    if cleaned in _NEUTRAL_TOKENS:
        return cleaned
    if cleaned in {"A", "left"}:
        return "B" if swapped else "A"
    if cleaned in {"B", "right"}:
        return "A" if swapped else "B"
    raise ValueError(f"Unsupported slot winner: {slot_winner}")


def _normalize_box_items(boxes_xyxy: Any) -> List[Tuple[str, Tuple[float, float, float, float]]]:
    items: List[Tuple[str, Any]] = []
    if isinstance(boxes_xyxy, Mapping):
        for raw_key, box in boxes_xyxy.items():
            safe_key = _SAFE_LABEL_RE.sub("_", str(raw_key).strip()).strip("_")
            if not safe_key:
                raise ValueError("Panel label must contain at least one alphanumeric character")
            items.append((safe_key, box))
    elif isinstance(boxes_xyxy, (list, tuple)):
        for idx, box in enumerate(boxes_xyxy, start=1):
            items.append((f"panel_{idx:02d}", box))
    else:
        raise ValueError("boxes_xyxy must be a non-empty sequence or mapping of (x0, y0, x1, y1) boxes")

    if not items:
        raise ValueError("boxes_xyxy must not be empty")

    validated: List[Tuple[str, Tuple[float, float, float, float]]] = []
    seen_labels: set[str] = set()
    for label, box in items:
        if label in seen_labels:
            raise ValueError(f"Duplicate sanitized panel label: {label}")
        seen_labels.add(label)
        if not isinstance(box, (list, tuple)) or len(box) != BOX_COORD_COUNT:
            raise ValueError(f"Box for '{label}' must have exactly 4 coordinates (x0, y0, x1, y1)")
        coords: List[float] = []
        for coord in box:
            if type(coord) is bool or not isinstance(coord, (int, float)) or not math.isfinite(float(coord)):
                raise ValueError(f"Box for '{label}' contains non-finite or non-numeric coordinate")
            coords.append(float(coord))
        x0, y0, x1, y1 = coords
        if x1 <= x0 or y1 <= y0:
            raise ValueError(f"Box for '{label}' must satisfy x1 > x0 and y1 > y0")
        validated.append((label, (x0, y0, x1, y1)))
    return validated


def crop_panel_regions(
    image_path: Union[str, Path],
    boxes_xyxy: Any,
    out_dir: Union[str, Path],
    pad_px: int = DEFAULT_PAD_PX,
) -> List[Dict[str, Any]]:
    """Deterministically crop zoomed sub-panel regions with padding and return PNG paths + SHA-256."""
    if type(pad_px) is bool or not isinstance(pad_px, int) or pad_px < 0:
        raise ValueError("pad_px must be a non-negative integer")

    src_path = Path(image_path).resolve()
    src_sha = sha256_file(src_path)
    normalized_boxes = _normalize_box_items(boxes_xyxy)

    dest_dir = Path(out_dir).resolve()
    dest_dir.mkdir(parents=True, exist_ok=True)

    results: List[Dict[str, Any]] = []
    with Image.open(src_path) as img:
        img.load()
        width, height = img.size
        for label, (x0, y0, x1, y1) in normalized_boxes:
            if x1 <= 0 or y1 <= 0 or x0 >= width or y0 >= height:
                raise ValueError(f"Box for '{label}' lies completely outside image bounds {width}x{height}")
            cx0 = max(0, int(math.floor(x0)) - pad_px)
            cy0 = max(0, int(math.floor(y0)) - pad_px)
            cx1 = min(width, int(math.ceil(x1)) + pad_px)
            cy1 = min(height, int(math.ceil(y1)) + pad_px)
            if cx1 <= cx0 or cy1 <= cy0:
                raise ValueError(f"Clamped crop box for '{label}' has zero area")

            cropped = img.crop((cx0, cy0, cx1, cy1))
            gray_arr = np.asarray(cropped.convert("L"), dtype=np.float64)
            mean_luma = float(np.mean(gray_arr))

            out_path = dest_dir / f"{label}.png"
            cropped.save(out_path, format="PNG", compress_level=PNG_COMPRESS_LEVEL, optimize=False)
            crop_sha = sha256_file(out_path)

            results.append({
                "panel_id": label,
                "path": str(out_path),
                "sha256": crop_sha,
                "source_sha256": src_sha,
                "source_box_xyxy": [int(math.floor(x0)), int(math.floor(y0)), int(math.ceil(x1)), int(math.ceil(y1))],
                "padded_box_xyxy": [cx0, cy0, cx1, cy1],
                "width": int(cropped.width),
                "height": int(cropped.height),
                "mean_luminance": mean_luma,
            })
    return results
