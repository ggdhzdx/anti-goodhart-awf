#!/usr/bin/env python3
"""
Native PowerPoint vector callouts, triangle-headed arrow connectors, native editable
horizontal bar charts, and Windows PowerPoint COM 3D .glb embedding helpers
for AWF FigPPT (build-editable-figure-pptx@1.0.0-rc.3).
"""

from __future__ import annotations

import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

from editable_figure_pptx_kit import add_ppt_text, populate_paragraph_with_scripts

RGB = Tuple[int, int, int]
PT_PER_INCH = 72.0
DEFAULT_ARROW_WIDTH_PT = 1.35
DEFAULT_LINE_WIDTH_PT = 0.85
DEFAULT_CALLOUT_RADIUS = 0.16
DEFAULT_CALLOUT_MARGIN_LR = 0.04
DEFAULT_CALLOUT_MARGIN_TB = 0.02
BAR_HEIGHT_FRAC = 0.56
MIN_BAR_WIDTH_IN = 0.02
TICK_LEN_IN = 0.045
TICK_BOX_W_IN = 0.52
TICK_BOX_H_IN = 0.18
TITLE_H_IN = 0.26
TOP_GAP_IN = 0.28
BOT_RESERVE_IN = 0.42
VAL_BOX_W_IN = 0.68
VAL_BOX_PAD_IN = 0.04
XLABEL_OFFSET_IN = 0.21
XLABEL_H_IN = 0.22
ROW_LABEL_FRAC = 0.90
VAL_LABEL_FRAC = 0.84
GRID_COLOR: RGB = (218, 224, 232)
AXIS_COLOR: RGB = (51, 65, 85)
TEXT_DARK: RGB = (15, 23, 42)
TEXT_CAT: RGB = (30, 41, 59)
EXPORT_WIDTH_PX = 1920
EXPORT_HEIGHT_PX = 1080
HALF_SCALE = 0.5
BAR_LINE_PT = 0.60
GRID_LINE_PT = 0.60
SPINE_LINE_PT = 0.90
ZERO_LINE_PT = 1.00
TICK_LINE_PT = 0.80
CALLOUT_FONT_PT = 8.2
CALLOUT_BORDER_PT = 1.25
DEFAULT_LABEL_COL_W_IN = 1.85
TITLE_FONT_PT = 9.2
TICK_FONT_PT = 8.0
CAT_FONT_PT = 8.4
VAL_FONT_PT = 8.2
XLABEL_FONT_PT = 8.3


def inches_to_points(val_in: float) -> float:
    """Convert inches to PowerPoint COM points (72 pt/in)."""
    if val_in < 0.0:
        raise ValueError(f"val_in must be non-negative, got {val_in}.")
    return float(val_in) * PT_PER_INCH


def add_native_arrow_connector(
    slide,
    x1_in: float,
    y1_in: float,
    x2_in: float,
    y2_in: float,
    color: RGB,
    width_pt: float = DEFAULT_ARROW_WIDTH_PT,
    dashed: bool = False,
):
    """Add a draggable PowerPoint straight connector with an OpenXML triangle arrowhead at (x2, y2)."""
    if width_pt <= 0.0:
        raise ValueError("width_pt must be positive.")
    conn = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT,
        Inches(x1_in),
        Inches(y1_in),
        Inches(x2_in),
        Inches(y2_in),
    )
    conn.line.color.rgb = RGBColor(*color)
    conn.line.width = Pt(width_pt)
    ln = conn.line._get_or_add_ln()
    if dashed:
        prst = OxmlElement("a:prstDash")
        prst.set("val", "dash")
        ln.append(prst)
    tail = OxmlElement("a:tailEnd")
    tail.set("type", "triangle")
    tail.set("w", "med")
    tail.set("len", "med")
    ln.append(tail)
    return conn


def add_native_rule_line(
    slide,
    x1_in: float,
    y1_in: float,
    x2_in: float,
    y2_in: float,
    color: RGB,
    width_pt: float = DEFAULT_LINE_WIDTH_PT,
    dashed: bool = False,
):
    """Add a clean vector straight line segment (axis spine, zero line, or dashed gridline)."""
    conn = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT,
        Inches(x1_in),
        Inches(y1_in),
        Inches(x2_in),
        Inches(y2_in),
    )
    conn.line.color.rgb = RGBColor(*color)
    conn.line.width = Pt(width_pt)
    if dashed:
        ln = conn.line._get_or_add_ln()
        prst = OxmlElement("a:prstDash")
        prst.set("val", "dash")
        ln.append(prst)
    return conn


def add_rounded_callout_with_arrow(
    slide,
    box_left: float,
    box_top: float,
    box_w: float,
    box_h: float,
    text: str,
    edge_color: RGB,
    text_color: RGB,
    bg_color: RGB,
    arrow_from: Tuple[float, float],
    arrow_to: Tuple[float, float],
    font_size: float = CALLOUT_FONT_PT,
    border_pt: float = CALLOUT_BORDER_PT,
    font_name: str = "Microsoft YaHei",
):
    """Add a native rounded-rectangle callout box paired with a draggable triangle-headed arrow."""
    if box_w <= 0.0 or box_h <= 0.0:
        raise ValueError("Callout box_w and box_h must be positive.")
    add_native_arrow_connector(slide, arrow_from[0], arrow_from[1], arrow_to[0], arrow_to[1], edge_color)
    shp = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(box_left),
        Inches(box_top),
        Inches(box_w),
        Inches(box_h),
    )
    shp.adjustments[0] = DEFAULT_CALLOUT_RADIUS
    shp.fill.solid()
    shp.fill.fore_color.rgb = RGBColor(*bg_color)
    shp.line.color.rgb = RGBColor(*edge_color)
    shp.line.width = Pt(border_pt)
    tf = shp.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = Inches(DEFAULT_CALLOUT_MARGIN_LR)
    tf.margin_right = Inches(DEFAULT_CALLOUT_MARGIN_LR)
    tf.margin_top = Inches(DEFAULT_CALLOUT_MARGIN_TB)
    tf.margin_bottom = Inches(DEFAULT_CALLOUT_MARGIN_TB)
    for idx, line in enumerate(str(text).split("\n")):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        populate_paragraph_with_scripts(p, line, font_size=font_size, bold=True, color=text_color, font_name=font_name)
    return shp


def draw_native_horizontal_bar_chart(
    slide,
    left: float,
    top: float,
    w: float,
    h: float,
    title: str,
    title_color: RGB,
    xlabel: str,
    categories: Sequence[str],
    values: Sequence[float],
    colors: Sequence[RGB],
    xlim: Tuple[float, float],
    xticks: Sequence[float],
    label_col_w: float = DEFAULT_LABEL_COL_W_IN,
    unit_suffix: str = " mV",
    font_scale: float = 1.0,
    font_name: str = "Microsoft YaHei",
) -> Dict[str, Any]:
    """
    Draw a 100% native editable horizontal bar chart in PowerPoint (zero raster bitmap):
    every bar, axis spine, dashed gridline, tick, category label, value label, and title
    is a native draggable PowerPoint vector shape or textbox.
    """
    n_cat = len(categories)
    if n_cat == 0 or len(values) != n_cat or len(colors) != n_cat:
        raise ValueError("categories, values, and colors must have identical non-zero length.")
    xmin, xmax = float(xlim[0]), float(xlim[1])
    if xmax <= xmin:
        raise ValueError(f"xlim xmax ({xmax}) must exceed xmin ({xmin}).")
    if w <= label_col_w or h <= (TOP_GAP_IN + BOT_RESERVE_IN) * font_scale:
        raise ValueError("Chart bounding box too small for label column and axis margins.")

    add_ppt_text(
        slide, left, top, w, TITLE_H_IN * font_scale, title,
        font_size=TITLE_FONT_PT * font_scale, bold=True, color=title_color, font_name=font_name,
    )

    plot_l = left + label_col_w
    plot_r = left + w
    plot_w = plot_r - plot_l
    plot_t = top + TOP_GAP_IN * font_scale
    plot_b = top + h - BOT_RESERVE_IN * font_scale
    plot_h = plot_b - plot_t

    def x_in(val: float) -> float:
        return plot_l + (val - xmin) / (xmax - xmin) * plot_w

    for tk in xticks:
        gx = x_in(float(tk))
        if abs(float(tk)) > 0.0:
            add_native_rule_line(slide, gx, plot_t, gx, plot_b, GRID_COLOR, width_pt=GRID_LINE_PT, dashed=True)
        add_native_rule_line(slide, gx, plot_b, gx, plot_b + TICK_LEN_IN, AXIS_COLOR, width_pt=TICK_LINE_PT)
        tk_txt = str(int(tk)) if float(tk).is_integer() else f"{tk:g}"
        add_ppt_text(
            slide, gx - TICK_BOX_W_IN * HALF_SCALE, plot_b + VAL_BOX_PAD_IN, TICK_BOX_W_IN, TICK_BOX_H_IN * font_scale,
            tk_txt, font_size=TICK_FONT_PT * font_scale, color=AXIS_COLOR, align=PP_ALIGN.CENTER, font_name=font_name,
        )

    add_native_rule_line(slide, plot_l, plot_b, plot_r, plot_b, AXIS_COLOR, width_pt=SPINE_LINE_PT)
    add_native_rule_line(slide, plot_l, plot_t, plot_l, plot_b, AXIS_COLOR, width_pt=SPINE_LINE_PT)
    x0 = x_in(0.0)
    if plot_l <= x0 <= plot_r:
        add_native_rule_line(slide, x0, plot_t, x0, plot_b, AXIS_COLOR, width_pt=ZERO_LINE_PT)
    else:
        x0 = plot_l

    row_h = plot_h / n_cat
    bar_h = row_h * BAR_HEIGHT_FRAC
    for i, (cat, val, col) in enumerate(zip(categories, values, colors)):
        yc = plot_t + (i + HALF_SCALE) * row_h
        add_native_rule_line(slide, plot_l - TICK_LEN_IN, yc, plot_l, yc, AXIS_COLOR, width_pt=TICK_LINE_PT)
        add_ppt_text(
            slide, left - VAL_BOX_PAD_IN, yc - row_h * ROW_LABEL_FRAC * HALF_SCALE,
            label_col_w - VAL_BOX_PAD_IN, row_h * ROW_LABEL_FRAC,
            cat, font_size=CAT_FONT_PT * font_scale, bold=True, color=TEXT_CAT, align=PP_ALIGN.RIGHT, font_name=font_name,
        )
        xv = x_in(float(val))
        bx = min(x0, xv)
        bw = max(MIN_BAR_WIDTH_IN, abs(xv - x0))
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(bx), Inches(yc - bar_h * HALF_SCALE), Inches(bw), Inches(bar_h))
        bar.fill.solid()
        bar.fill.fore_color.rgb = RGBColor(*col)
        bar.line.color.rgb = RGBColor(*AXIS_COLOR)
        bar.line.width = Pt(BAR_LINE_PT)

        val_txt = f"{val:+.0f}{unit_suffix}"
        if val < 0.0:
            add_ppt_text(
                slide, bx - VAL_BOX_W_IN - VAL_BOX_PAD_IN, yc - row_h * VAL_LABEL_FRAC * HALF_SCALE,
                VAL_BOX_W_IN, row_h * VAL_LABEL_FRAC, val_txt,
                font_size=VAL_FONT_PT * font_scale, bold=True, color=TEXT_DARK, align=PP_ALIGN.RIGHT, font_name=font_name,
            )
        else:
            add_ppt_text(
                slide, bx + bw + VAL_BOX_PAD_IN, yc - row_h * VAL_LABEL_FRAC * HALF_SCALE,
                VAL_BOX_W_IN, row_h * VAL_LABEL_FRAC, val_txt,
                font_size=VAL_FONT_PT * font_scale, bold=True, color=TEXT_DARK, align=PP_ALIGN.LEFT, font_name=font_name,
            )

    add_ppt_text(
        slide, plot_l, plot_b + XLABEL_OFFSET_IN * font_scale, plot_w, XLABEL_H_IN * font_scale,
        xlabel, font_size=XLABEL_FONT_PT * font_scale, color=AXIS_COLOR, align=PP_ALIGN.CENTER, font_name=font_name,
    )
    return {"bar_count": n_cat, "plot_left_in": plot_l, "plot_right_in": plot_r}


def verify_pptx_embedded_3d_models(pptx_path: Path, min_models: int = 1) -> Dict[str, Any]:
    """Verify that a saved .pptx ZIP contains embedded ppt/media/model3d*.glb assets."""
    if min_models < 1:
        raise ValueError("min_models must be >= 1.")
    with zipfile.ZipFile(pptx_path, "r") as zf:
        models = sorted(n for n in zf.namelist() if "model3d" in n.lower() or n.lower().endswith(".glb"))
    if len(models) < min_models:
        raise ValueError(f"Expected >= {min_models} embedded 3D models in {pptx_path.name}, found {len(models)}.")
    return {"embedded_3d_count": len(models), "embedded_3d_paths": models}


def embed_rotatable_3d_models_powerpoint_com(
    pptx_path: Path,
    slide_index_1based: int,
    placements: Sequence[Tuple[Path, float, float, float, float]],
    qa_png_out: Path | None = None,
) -> Dict[str, Any]:
    """
    Windows-only: stage .pptx and .glb files on local SSD, embed 360-deg rotatable 3D models
    via an independent PowerPoint COM session (`Shapes.Add3DModel`), verify embedded ZIP media,
    and optionally export the slide to 1920x1080 PNG for mandatory visual readback.
    """
    if slide_index_1based < 1 or not placements:
        raise ValueError("slide_index_1based must be >= 1 and placements must be non-empty.")
    import win32com.client  # local import so Linux unit tests never require pywin32

    tmp_dir = Path(tempfile.mkdtemp(prefix="figppt3d_"))
    try:
        local_pptx = tmp_dir / pptx_path.name
        shutil.copy2(pptx_path, local_pptx)
        staged: List[Tuple[Path, float, float, float, float]] = []
        for glb_p, l_in, t_in, w_in, h_in in placements:
            dst = tmp_dir / glb_p.name
            shutil.copy2(glb_p, dst)
            staged.append((dst, l_in, t_in, w_in, h_in))

        ppt = win32com.client.DispatchEx("PowerPoint.Application")
        pres = None
        shape_names: List[str] = []
        try:
            pres = ppt.Presentations.Open(str(local_pptx), ReadOnly=False, Untitled=False, WithWindow=False)
            sld = pres.Slides(slide_index_1based)
            for dst, l_in, t_in, w_in, h_in in staged:
                shp = sld.Shapes.Add3DModel(
                    str(dst),
                    False,
                    True,
                    inches_to_points(l_in),
                    inches_to_points(t_in),
                    inches_to_points(w_in),
                    inches_to_points(h_in),
                )
                shape_names.append(str(shp.Name))
            pres.Save()
            if qa_png_out is not None:
                qa_png_out.parent.mkdir(parents=True, exist_ok=True)
                local_png = tmp_dir / qa_png_out.name
                sld.Export(str(local_png), "PNG", EXPORT_WIDTH_PX, EXPORT_HEIGHT_PX)
                shutil.copy2(local_png, qa_png_out)
        finally:
            if pres is not None:
                pres.Close()
            ppt.Quit()

        zip_check = verify_pptx_embedded_3d_models(local_pptx, min_models=len(staged))
        shutil.copy2(local_pptx, pptx_path)
        return {"shape_names": shape_names, **zip_check}
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
