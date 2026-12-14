#!/usr/bin/env python3
"""Self-test suite for skill.origin-scientific-plotting@1.0.0-rc.1."""

from __future__ import annotations

import argparse
import math
from pathlib import Path
import struct
import sys
import tempfile
import zlib

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import origin_pub_kit as kit  # noqa: E402

ZERO_INT = 0
ONE_INT = 1
TWO_INT = 2
THREE_INT = 3
FOUR_INT = 4
FIVE_INT = 5
PNG_TEST_W = 16
PNG_TEST_H = 12
PAGE_W_IN = 11.0
PAGE_H_IN = 5.5
BAD_SMALL_PAGE_IN = 0.1
BAD_LARGE_PAGE_IN = 99.0
BAD_NEG_PAGE_IN = -1.0
POLAR_RIGHT_ANGLE_DEG = 90.0
SHA256_HEX_LEN = 64
EXPECTED_PAGE_W = 6600
EXPECTED_PAGE_H = 3300
TOL_DEG = 1.0e-9
THETA_SAMPLES = (0.0, 90.0, 180.0, 270.0)
VAL_SAMPLES = (10.0, 20.0, 30.0, 40.0)
EXPECTED_PHI_CLOSED = (0.0, 90.0, 180.0, 270.0, 360.0)
EXPECTED_VAL_CLOSED = (20.0, 10.0, 40.0, 30.0, 20.0)
CONTOUR_LEVELS = (0.0, 0.25, 0.5, 0.75, 1.0)
LIVE_WIDTH_PX = 1800
LIVE_PAGE_W_IN = 8.0
LIVE_PAGE_H_IN = 5.0
LIVE_X_DATA = (0.0, 1.0, 2.0, 3.0, 4.0)
LIVE_Y_DATA = (1.0, 2.5, 1.8, 3.2, 2.9)
PNG_SIG_LEN = 8
PNG_IHDR_OFFSET = 16
PNG_IHDR_END = 24


def require(condition: bool, message: str) -> None:
    """Fail immediately with AssertionError when condition is False."""
    if not condition:
        raise AssertionError(message)


def _write_minimal_png(path: Path, width: int, height: int, rgb: tuple[int, int, int]) -> None:
    """Write a valid uncompressed-filter RGB PNG file using stdlib zlib."""
    def _chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    raw_row = bytes([ZERO_INT]) + bytes(rgb) * width
    raw_img = raw_row * height
    ihdr = struct.pack(">IIBBBBB", width, height, 8, TWO_INT, ZERO_INT, ZERO_INT, ZERO_INT)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(raw_img))
        + _chunk(b"IEND", b"")
    )
    path.write_bytes(png_bytes)


def test_page_size_conversion() -> None:
    w_u, h_u = kit.inches_to_origin_page(PAGE_W_IN, PAGE_H_IN)
    require((w_u, h_u) == (EXPECTED_PAGE_W, EXPECTED_PAGE_H), f"unexpected page units: {(w_u, h_u)}")

    for bad_w, bad_h in (
        (BAD_NEG_PAGE_IN, PAGE_H_IN),
        (BAD_SMALL_PAGE_IN, PAGE_H_IN),
        (PAGE_W_IN, BAD_LARGE_PAGE_IN),
        (math.nan, PAGE_H_IN),
    ):
        raised = False
        try:
            kit.inches_to_origin_page(bad_w, bad_h)
        except ValueError:
            raised = True
        require(raised, f"expected ValueError for invalid page size {(bad_w, bad_h)}")


def test_north_aligned_polar() -> None:
    phi, vals = kit.compute_north_aligned_polar_angles(THETA_SAMPLES, VAL_SAMPLES, close_loop=True)
    require(len(phi) == FIVE_INT and len(vals) == FIVE_INT, f"unexpected polar length: {len(phi)}")
    for got, exp in zip(phi, EXPECTED_PHI_CLOSED):
        require(abs(got - exp) <= TOL_DEG, f"polar azimuth mismatch: got {got}, expected {exp}")
    for got, exp in zip(vals, EXPECTED_VAL_CLOSED):
        require(abs(got - exp) <= TOL_DEG, f"polar value mismatch: got {got}, expected {exp}")

    phi_open, vals_open = kit.compute_north_aligned_polar_angles(THETA_SAMPLES, VAL_SAMPLES, close_loop=False)
    require(len(phi_open) == FOUR_INT and len(vals_open) == FOUR_INT, "close_loop=False must not append closure")

    for bad_args in (([], []), ([0.0, POLAR_RIGHT_ANGLE_DEG], [1.0]), ([math.inf], [1.0])):
        raised = False
        try:
            kit.compute_north_aligned_polar_angles(bad_args[ZERO_INT], bad_args[ONE_INT])
        except ValueError:
            raised = True
        require(raised, f"expected ValueError for invalid polar inputs {bad_args}")


def test_zlevels_spec() -> None:
    spec = kit.build_zlevels_spec(CONTOUR_LEVELS, minors=FOUR_INT)
    require(spec["minors"] == FOUR_INT, f"unexpected minors: {spec}")
    require(len(spec["levels"]) == FIVE_INT and spec["levels"][-ONE_INT] == 1.0, f"unexpected levels: {spec}")

    for bad_levels, bad_minors in (
        ((0.5,), FOUR_INT),
        ((0.0, 0.5, 0.5, 1.0), FOUR_INT),
        ((0.0, 1.0), -ONE_INT),
        ((0.0, math.nan), FOUR_INT),
    ):
        raised = False
        try:
            kit.build_zlevels_spec(bad_levels, minors=bad_minors)
        except ValueError:
            raised = True
        require(raised, f"expected ValueError for invalid zlevels {(bad_levels, bad_minors)}")


def test_labtalk_and_merge_graph_guardrails() -> None:
    cmd = kit.build_merge_graph_command(
        rows=TWO_INT,
        cols=THREE_INT,
        xgap=3.0,
        ygap=4.0,
        leftmg=5.0,
        rightmg=2.0,
        topmg=3.0,
        bottommg=4.0,
    )
    require("option:=project" in cmd and "xgap:=3" in cmd and "leftmg:=5" in cmd, f"bad cmd: {cmd}")
    ok_res = kit.validate_labtalk_command(cmd, has_opengl_3d=False)
    require(ok_res["valid"] is True and len(ok_res["violations"]) == ZERO_INT, f"valid cmd rejected: {ok_res}")

    blocked_cases = (
        ("type -b %H;", False, "forbidden_modal_type_b"),
        ("layer.unit = 2;", False, "forbidden_layer_unit_2"),
        ("layer.x.majorTicks = 1;", False, "forbidden_majorTicks_override_1"),
        ('SPECTRUM1.title.text$ = "ELF";', False, "forbidden_spectrum_title_text_assignment"),
        ("merge_graph option:=project row:=1 col:=2 hgap:=4 leftm:=5;", False, "invalid_merge_graph_oxf_parameter"),
        (cmd, True, "forbidden_merge_graph_on_opengl_3d"),
    )
    for bad_cmd, is_3d, expected_code in blocked_cases:
        res = kit.validate_labtalk_command(bad_cmd, has_opengl_3d=is_3d)
        require(
            res["valid"] is False and expected_code in res["violations"],
            f"expected {expected_code} for {bad_cmd!r}, got {res}",
        )

    raised_3d = False
    try:
        kit.build_merge_graph_command(
            rows=ONE_INT,
            cols=TWO_INT,
            xgap=2.0,
            ygap=2.0,
            leftmg=4.0,
            rightmg=2.0,
            topmg=2.0,
            bottommg=2.0,
            has_opengl_3d=True,
        )
    except ValueError:
        raised_3d = True
    require(raised_3d, "expected ValueError when building merge_graph for OpenGL 3D")


def test_staging_and_plan_c_archive(root: Path) -> None:
    stage_dir = root / "ssd_stage"
    smb_dir = root / "smb_dest"
    fig_name = "Fig1_Master.png"
    staged_png = kit.stage_path_to_local_temp(smb_dir / fig_name, stage_dir)
    _write_minimal_png(staged_png, PNG_TEST_W, PNG_TEST_H, (24, 96, 180))
    committed_sha = kit.commit_staged_file(staged_png, smb_dir / fig_name)
    require(committed_sha == kit.file_sha256(smb_dir / fig_name), "committed SHA mismatch")

    opju_path = smb_dir / "Master_Work.opju"
    opju_path.write_bytes(b"ORIGIN_OPJU_HEADER_TEST_BYTES")

    zip_ok = root / "plan_c_ok.zip"
    rep_ok = kit.build_plan_c_archive(
        zip_ok,
        [("figures/Fig1_Master.png", smb_dir / fig_name), ("origin/Master_Work.opju", opju_path)],
        required_sha256={"figures/Fig1_Master.png": committed_sha},
    )
    require(rep_ok["pass"] is True and rep_ok["entry_count"] == TWO_INT, f"archive pass expected: {rep_ok}")
    require(rep_ok["parity_checked"] == ONE_INT and len(rep_ok["parity_mismatches"]) == ZERO_INT, f"bad parity: {rep_ok}")

    zip_bad = root / "plan_c_bad.zip"
    rep_bad = kit.build_plan_c_archive(
        zip_bad,
        [("figures/Fig1_Master.png", smb_dir / fig_name)],
        required_sha256={"figures/Fig1_Master.png": "0" * SHA256_HEX_LEN},
    )
    require(rep_bad["pass"] is False and len(rep_bad["parity_mismatches"]) == ONE_INT, f"expected parity fail: {rep_bad}")


def test_live_origin_smoke(root: Path) -> None:
    """Optional live Windows Origin2024b COM smoke test (run via --live-origin)."""
    out_png = root / "live_smoke.png"
    out_opju = root / "live_smoke.opju"
    with kit.OriginSession(visible=False) as sess:
        wks = sess.op.new_sheet("w", lname="SmokeData")
        wks.from_list(ZERO_INT, list(LIVE_X_DATA), "X")
        wks.from_list(ONE_INT, list(LIVE_Y_DATA), "Y")
        gr = sess.op.new_graph(lname="SmokeGraph", template="LINE")
        sess.set_page_size_inches(gr, LIVE_PAGE_W_IN, LIVE_PAGE_H_IN)
        ly = gr[ZERO_INT]
        ly.add_plot(wks, coly=ONE_INT, colx=ZERO_INT, type="line")
        ly.rescale()
        sess.safe_remove_legend(ly)
        sess.safe_lt_exec(ly, "layer.x.showLabels=1;")
        png_sha = sess.export_png_via_temp(gr, out_png, width_px=LIVE_WIDTH_PX)
        opju_sha = sess.save_opju_via_temp(out_opju)
    raw = out_png.read_bytes()
    require(len(raw) > PNG_IHDR_END and raw[:PNG_SIG_LEN] == b"\x89PNG\r\n\x1a\n", "invalid live Origin PNG")
    w_px, h_px = struct.unpack(">II", raw[PNG_IHDR_OFFSET:PNG_IHDR_END])
    require(w_px == LIVE_WIDTH_PX and h_px > ZERO_INT, f"unexpected live PNG dimensions: {(w_px, h_px)}")
    require(len(png_sha) == SHA256_HEX_LEN and len(opju_sha) == SHA256_HEX_LEN and out_opju.stat().st_size > ZERO_INT, "live opju/png SHA invalid")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run origin-scientific-plotting self-tests.")
    parser.add_argument("--live-origin", action="store_true", help="Also run Windows Origin2024b COM smoke test")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory(prefix="origin-skill-self-test-") as td:
        root = Path(td)
        test_page_size_conversion()
        test_north_aligned_polar()
        test_zlevels_spec()
        test_labtalk_and_merge_graph_guardrails()
        test_staging_and_plan_c_archive(root)
        if args.live_origin:
            test_live_origin_smoke(root)
    print("origin-scientific-plotting self-test: PASS")
    return ZERO_INT


if __name__ == "__main__":
    raise SystemExit(main())
