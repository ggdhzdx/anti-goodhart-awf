#!/usr/bin/env python3
"""Reusable Origin2024b COM plotting contracts, guardrails, and Plan-C packager."""

from __future__ import annotations

import hashlib
import math
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from typing import Any, Mapping, Sequence
import zipfile

ORIGIN_UNITS_PER_INCH = 600
DEFAULT_EXPORT_WIDTH_PX = 3000
MIN_EXPORT_WIDTH_PX = 1200
MAX_PAGE_INCHES = 40.0
MIN_PAGE_INCHES = 0.5

FULL_CIRCLE_DEG = 360.0
NORTH_AZIMUTH_DEG = 90.0
DEFAULT_ZLEVEL_MINORS = 4
MIN_CONTOUR_LEVELS = 2
HASH_CHUNK_BYTES = 65536
ZERO_INT = 0
ONE_INT = 1
TWO_INT = 2
ZERO_FLOAT = 0.0
MAX_MARGIN_PCT = 45.0
MAX_GAP_PCT = 40.0

DEFAULT_ORIGIN_VENV_SITE_PACKAGES = Path(
    r"F:\vps\origin-word-test-20261017\.venv\Lib\site-packages"
)

_MODAL_TYPE_B_RE = re.compile(r"(?:^|[;\s])type\s+-b(?:\s|$|;)", re.IGNORECASE)
_LAYER_UNIT_TWO_RE = re.compile(r"\blayer\.unit\s*=\s*2\b", re.IGNORECASE)
_MAJOR_TICKS_ONE_RE = re.compile(r"\blayer\.[xyz]\.majorTicks\s*=\s*1\b", re.IGNORECASE)
_SPECTRUM_TITLE_SET_RE = re.compile(r"\bSPECTRUM\d*\.title\.text\$", re.IGNORECASE)
_MERGE_GRAPH_RE = re.compile(r"\bmerge_graph\b", re.IGNORECASE)
_INVALID_MERGE_PARAM_RE = re.compile(
    r"\b(?:hgap|vgap|leftm|rightm|topm|bottomm)\s*:=",
    re.IGNORECASE,
)


def file_sha256(path: Path) -> str:
    """Return lowercase hexadecimal SHA-256 digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(HASH_CHUNK_BYTES)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def inches_to_origin_page(width_in: float, height_in: float) -> tuple[int, int]:
    """Convert figure page size in inches to Origin2024b 600-units/inch integers."""
    if not (math.isfinite(width_in) and math.isfinite(height_in)):
        raise ValueError("Origin page dimensions must be finite numbers.")
    if width_in < MIN_PAGE_INCHES or height_in < MIN_PAGE_INCHES:
        raise ValueError(
            f"Origin page dimensions must be >= {MIN_PAGE_INCHES} in; got ({width_in}, {height_in})."
        )
    if width_in > MAX_PAGE_INCHES or height_in > MAX_PAGE_INCHES:
        raise ValueError(
            f"Origin page dimensions must be <= {MAX_PAGE_INCHES} in; got ({width_in}, {height_in})."
        )
    return (
        int(round(width_in * ORIGIN_UNITS_PER_INCH)),
        int(round(height_in * ORIGIN_UNITS_PER_INCH)),
    )


def compute_north_aligned_polar_angles(
    theta_deg: Sequence[float],
    values: Sequence[float],
    close_loop: bool = True,
) -> tuple[list[float], list[float]]:
    """Map crystal polar angle theta (0 deg = c-axis) to North-aligned Origin azimuth.

    Applies phi_plot = (90 - theta) mod 360, sorts ascending by phi_plot, and appends
    a closure point at phi_plot[0] + 360 when close_loop is True.
    """
    if len(theta_deg) != len(values):
        raise ValueError("theta_deg and values must have equal length.")
    if len(theta_deg) == ZERO_INT:
        raise ValueError("theta_deg and values must be non-empty.")

    pairs: list[tuple[float, float]] = []
    for raw_theta, raw_val in zip(theta_deg, values):
        th_f = float(raw_theta)
        val_f = float(raw_val)
        if not (math.isfinite(th_f) and math.isfinite(val_f)):
            raise ValueError("Polar angles and values must be finite.")
        phi_plot = (NORTH_AZIMUTH_DEG - th_f) % FULL_CIRCLE_DEG
        pairs.append((phi_plot, val_f))

    pairs.sort(key=lambda item: item[ZERO_INT])
    out_phi = [item[ZERO_INT] for item in pairs]
    out_val = [item[ONE_INT] for item in pairs]

    if close_loop:
        out_phi.append(out_phi[ZERO_INT] + FULL_CIRCLE_DEG)
        out_val.append(out_val[ZERO_INT])
    return out_phi, out_val


def build_zlevels_spec(
    levels: Sequence[float],
    minors: int = DEFAULT_ZLEVEL_MINORS,
) -> dict[str, Any]:
    """Build a validated Origin contour zlevels dictionary with mandatory minors key."""
    if not isinstance(minors, int) or isinstance(minors, bool) or minors < ZERO_INT:
        raise ValueError("zlevels minors must be a non-negative integer.")
    if len(levels) < MIN_CONTOUR_LEVELS:
        raise ValueError(f"zlevels requires at least {MIN_CONTOUR_LEVELS} contour levels.")

    clean_levels: list[float] = []
    for raw_lvl in levels:
        lvl = float(raw_lvl)
        if not math.isfinite(lvl):
            raise ValueError("Contour levels must be finite floats.")
        if clean_levels and lvl <= clean_levels[-ONE_INT]:
            raise ValueError("Contour levels must be strictly increasing.")
        clean_levels.append(lvl)
    return {"minors": minors, "levels": clean_levels}


def validate_labtalk_command(cmd: str, has_opengl_3d: bool = False) -> dict[str, Any]:
    """Validate a LabTalk command string against Origin2024b headless hang/corruption pitfalls."""
    violations: list[str] = []
    if not isinstance(cmd, str) or not cmd.strip():
        violations.append("empty_labtalk_command")
        return {"valid": False, "violations": violations}

    if _MODAL_TYPE_B_RE.search(cmd):
        violations.append("forbidden_modal_type_b")
    if _LAYER_UNIT_TWO_RE.search(cmd):
        violations.append("forbidden_layer_unit_2")
    if _MAJOR_TICKS_ONE_RE.search(cmd):
        violations.append("forbidden_majorTicks_override_1")
    if _SPECTRUM_TITLE_SET_RE.search(cmd):
        violations.append("forbidden_spectrum_title_text_assignment")
    if _MERGE_GRAPH_RE.search(cmd):
        if has_opengl_3d:
            violations.append("forbidden_merge_graph_on_opengl_3d")
        if _INVALID_MERGE_PARAM_RE.search(cmd):
            violations.append("invalid_merge_graph_oxf_parameter")
    return {"valid": len(violations) == ZERO_INT, "violations": violations}


def build_merge_graph_command(
    rows: int,
    cols: int,
    xgap: float,
    ygap: float,
    leftmg: float,
    rightmg: float,
    topmg: float,
    bottommg: float,
    keep: int = ZERO_INT,
    arrange: int = ONE_INT,
    portrait: int = ZERO_INT,
    has_opengl_3d: bool = False,
) -> str:
    """Build a verified Origin2024b merge_graph.OXF LabTalk command string."""
    if has_opengl_3d:
        raise ValueError("merge_graph is forbidden on OpenGL 3D (GLparafunc) graphs.")
    if rows < ONE_INT or cols < ONE_INT:
        raise ValueError("merge_graph rows and cols must be >= 1.")
    for label, margin in (
        ("leftmg", leftmg),
        ("rightmg", rightmg),
        ("topmg", topmg),
        ("bottommg", bottommg),
    ):
        if not math.isfinite(margin) or margin < ZERO_FLOAT or margin > MAX_MARGIN_PCT:
            raise ValueError(f"merge_graph {label} out of range [0, {MAX_MARGIN_PCT}]: {margin}")
    for label, gap in (("xgap", xgap), ("ygap", ygap)):
        if not math.isfinite(gap) or gap < ZERO_FLOAT or gap > MAX_GAP_PCT:
            raise ValueError(f"merge_graph {label} out of range [0, {MAX_GAP_PCT}]: {gap}")
    if keep not in (ZERO_INT, ONE_INT) or arrange not in (ZERO_INT, ONE_INT) or portrait not in (ZERO_INT, ONE_INT):
        raise ValueError("merge_graph boolean flags keep/arrange/portrait must be 0 or 1.")

    cmd = (
        f"merge_graph option:=project row:={rows} col:={cols} "
        f"keep:={keep} arrange:={arrange} portrait:={portrait} "
        f"xgap:={xgap:g} ygap:={ygap:g} "
        f"leftmg:={leftmg:g} rightmg:={rightmg:g} topmg:={topmg:g} bottommg:={bottommg:g};"
    )
    check = validate_labtalk_command(cmd, has_opengl_3d=False)
    if not check["valid"]:
        raise ValueError(f"Generated invalid merge_graph command: {check['violations']}")
    return cmd


def stage_path_to_local_temp(target_path: Path, temp_root: Path) -> Path:
    """Return a deterministic local-SSD staged path under temp_root for SMB-safe Origin I/O."""
    temp_root.mkdir(parents=True, exist_ok=True)
    safe_name = target_path.name
    if not safe_name:
        raise ValueError("target_path must include a file name.")
    return temp_root / safe_name


def commit_staged_file(staged_path: Path, dest_path: Path) -> str:
    """Copy a local-SSD staged artifact to dest_path and verify exact SHA-256 parity."""
    if not staged_path.is_file():
        raise FileNotFoundError(f"Staged file does not exist: {staged_path}")
    src_sha = file_sha256(staged_path)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(staged_path, dest_path)
    dst_sha = file_sha256(dest_path)
    if dst_sha != src_sha:
        raise IOError(f"SHA-256 mismatch committing {staged_path} -> {dest_path}: {src_sha} != {dst_sha}")
    return dst_sha


def build_plan_c_archive(
    output_zip: Path,
    file_entries: Sequence[tuple[str, Path]],
    required_sha256: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Package Origin .opju workbooks and master figures into a verified Plan-C ZIP archive.

    If required_sha256 maps archive member names to expected SHA-256 hex digests (for example,
    hashes extracted from synchronized DOCX word/media/* entries), every required entry must
    match byte-for-byte or ValueError is raised.
    """
    if len(file_entries) == ZERO_INT:
        raise ValueError("file_entries must contain at least one file.")

    seen_arcnames: set[str] = set()
    manifest: dict[str, dict[str, Any]] = {}
    output_zip.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(output_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for arcname, src_path in file_entries:
            norm_arc = arcname.replace("\\", "/").lstrip("/")
            if not norm_arc or norm_arc in seen_arcnames:
                raise ValueError(f"Invalid or duplicate archive entry name: {arcname!r}")
            if not src_path.is_file():
                raise FileNotFoundError(f"Archive source file missing: {src_path}")
            seen_arcnames.add(norm_arc)
            src_digest = file_sha256(src_path)
            zf.write(src_path, arcname=norm_arc)
            manifest[norm_arc] = {
                "sha256": src_digest,
                "bytes": src_path.stat().st_size,
            }

    parity_mismatches: list[str] = []
    if required_sha256 is not None:
        for req_name, expected_hex in required_sha256.items():
            norm_req = req_name.replace("\\", "/").lstrip("/")
            entry = manifest.get(norm_req)
            if entry is None:
                parity_mismatches.append(f"missing:{norm_req}")
            elif entry["sha256"].lower() != expected_hex.lower():
                parity_mismatches.append(
                    f"mismatch:{norm_req}:{entry['sha256']}!={expected_hex}"
                )

    with zipfile.ZipFile(output_zip, "r") as zchk:
        bad_member = zchk.testzip()
        if bad_member is not None:
            raise IOError(f"ZIP CRC verification failed on member: {bad_member}")

    return {
        "pass": len(parity_mismatches) == ZERO_INT,
        "archive": str(output_zip),
        "archive_bytes": output_zip.stat().st_size,
        "archive_sha256": file_sha256(output_zip),
        "entry_count": len(manifest),
        "parity_checked": len(required_sha256) if required_sha256 is not None else ZERO_INT,
        "parity_mismatches": parity_mismatches,
        "entries": manifest,
    }


def _import_originpro(venv_site_packages: Path | None = None) -> Any:
    """Import originpro on Windows, optionally appending the verified venv site-packages."""
    if os.name != "nt":
        raise RuntimeError("Origin2024b COM automation requires Windows.")
    candidate = venv_site_packages or DEFAULT_ORIGIN_VENV_SITE_PACKAGES
    if candidate.is_dir() and str(candidate) not in sys.path:
        sys.path.append(str(candidate))
    import originpro as op  # type: ignore[import-not-found]

    return op


class OriginSession:
    """Isolated Windows Origin2024b COM session enforcing AWF plotting guardrails."""

    def __init__(
        self,
        visible: bool = False,
        venv_site_packages: Path | None = None,
    ) -> None:
        self.visible = visible
        self.venv_site_packages = venv_site_packages
        self.op: Any = None
        self._temp_dir_obj: tempfile.TemporaryDirectory[str] | None = None
        self.temp_root: Path | None = None

    def __enter__(self) -> "OriginSession":
        self.op = _import_originpro(self.venv_site_packages)
        self._temp_dir_obj = tempfile.TemporaryDirectory(prefix="awf-origin-stage-")
        self.temp_root = Path(self._temp_dir_obj.name)
        self.op.set_show(self.visible)
        self.op.new()
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        if self.op is not None:
            try:
                self.op.exit()
            finally:
                self.op = None
        if self._temp_dir_obj is not None:
            self._temp_dir_obj.cleanup()
            self._temp_dir_obj = None
            self.temp_root = None

    def safe_lt_exec(
        self,
        target: Any,
        cmd: str,
        has_opengl_3d: bool = False,
    ) -> None:
        """Validate LabTalk command against headless hang/corruption rules before executing."""
        check = validate_labtalk_command(cmd, has_opengl_3d=has_opengl_3d)
        if not check["valid"]:
            raise ValueError(f"Blocked unsafe LabTalk command ({check['violations']}): {cmd}")
        if hasattr(target, "activate"):
            target.activate()
        target.lt_exec(cmd)

    @staticmethod
    def safe_remove_legend(layer: Any) -> bool:
        """Remove Legend only if present (avoids Origin TypeError on fresh layers)."""
        if layer.label("Legend") is not None:
            layer.remove_label("Legend")
            return True
        return False

    @staticmethod
    def set_page_size_inches(graph: Any, width_in: float, height_in: float) -> tuple[int, int]:
        """Set Origin graph page size using verified 600-units/inch conversion."""
        w_units, h_units = inches_to_origin_page(width_in, height_in)
        graph.width = w_units
        graph.height = h_units
        return w_units, h_units

    @staticmethod
    def set_matrix_from_2d(matrix_sheet: Any, arr_2d: Any) -> None:
        """Assign matrix_sheet.shape before loading 2D array to prevent 32x32 truncation."""
        matrix_sheet.shape = arr_2d.shape
        matrix_sheet.from_np2d(arr_2d)

    def export_png_via_temp(
        self,
        graph: Any,
        dest_png: Path,
        width_px: int = DEFAULT_EXPORT_WIDTH_PX,
    ) -> str:
        """Export graph PNG to local SSD temp directory, then commit to dest_png with SHA-256 check."""
        if width_px < MIN_EXPORT_WIDTH_PX:
            raise ValueError(f"Export width_px must be >= {MIN_EXPORT_WIDTH_PX}; got {width_px}.")
        if self.temp_root is None:
            raise RuntimeError("OriginSession must be entered as a context manager.")
        staged = stage_path_to_local_temp(dest_png, self.temp_root)
        graph.save_fig(str(staged), type="png", width=width_px)
        return commit_staged_file(staged, dest_png)

    def save_opju_via_temp(self, dest_opju: Path) -> str:
        """Save current Origin project to local SSD temp directory, then commit to dest_opju."""
        if self.op is None or self.temp_root is None:
            raise RuntimeError("OriginSession must be entered as a context manager.")
        staged = stage_path_to_local_temp(dest_opju, self.temp_root)
        self.op.save(str(staged))
        return commit_staged_file(staged, dest_opju)
