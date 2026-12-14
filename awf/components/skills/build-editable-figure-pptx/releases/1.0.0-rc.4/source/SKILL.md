---
name: build-editable-figure-pptx
description: Decompose scientific composite figures, plots, and 3D renders into widescreen editable PowerPoint (.pptx) decks (AWF FigPPT / 拆图, 1.0.0-rc.4) with adaptive gradient erasure, font unification, SVG->EMF vectors, WCAG/affine QA, native OpenXML labels, and 360-deg .glb models.
---

# Build Editable Scientific Figure PowerPoint Decks (`AWF FigPPT` / `拆图`, `1.0.0-rc.4`)

Convert multi-panel scientific figures (computational/DFT plots, VMD/Tachyon 3D renders, and experimental composite figures) into **native editable PowerPoint (`.pptx`) decks** where:
1. **Composite Overview + One Sub-Panel Per Slide + Optional Interactive 3D Slide**: Every slide (`13.333 × 7.500 in` 16:9 widescreen) holds either the full multi-panel composite, one enlarged sub-panel `(a), (b), ...` at high resolution, or a dedicated **annotation-free 360° rotatable 3D `.glb` showcase slide**.
2. **Zero Baked-In Text Overlap**: Underlying plot graphics and 3D molecular renders have all text stripped, while **panel labels `(a)–(k)`, axis titles, tick numbers, data values, rounded-rectangle callout badges, triangle-headed arrow connectors, native vector bar charts, legends, and chemical formulas are 100% native PowerPoint textboxes and shapes** that users can click, drag, resize, and reformat directly in PowerPoint.

Read [references/figure-pptx-decomposition-guide.md](references/figure-pptx-decomposition-guide.md) before decomposing figures or building editable PowerPoint decks.

## Required Workflow & Seven Core Engineering Guardrails

1. **Palette PNG Transparency Stripping (`load_clean_rgb` — Anti-Hollow-Text Gate)**:
   - Always composite through `RGBA` onto a fresh opaque RGB canvas using `load_clean_rgb()` from `scripts/editable_figure_pptx_kit.py` and verify via `audit_pptx_editable_shapes()` that zero embedded PNGs carry a `tRNS` transparency chunk on opaque panels.

2. **Computational / Script-Generated Plots (`DataToPptBridge`)**:
   - Render Matplotlib figures with all text removed, or for clean bar/summary charts use **`draw_native_horizontal_bar_chart()`** in `scripts/ppt_3d_and_vector_helpers.py` to build **100% native editable vector PowerPoint bar charts** (spines, dashed gridlines, zero line, bars, value labels, category labels, ticks, and titles with zero raster bitmap).

3. **Experimental 2D Plots (`scan_plot_box_and_ink_gaps` — Dual-Mode Decomposition)**:
   - Support Mode A (`place_relabelled_2d_plot_on_slide`) and Mode B (`place_plot_with_draggable_titles`) with explicit axis-title erasure and horizontal tick-margin preservation.

4. **Native OpenXML Subscripts, Superscripts & 4-Slot Uniform Font Enforcement (`latin` / `ea` / `cs` / `sym` + Theme XML)**:
   - Use `populate_paragraph_with_scripts()` / `add_ppt_text()` (`_{sub}` / `^{sup}` -> `<a:rPr baseline="-25000"|"30000">`) so zero raw `_` or `^` characters survive.
   - Enforce uniform 4-slot fonts via `save_presentation_with_uniform_font(prs, out_path, font_name=...)`: use `"Arial"` for English-only publication figures and **`"Microsoft YaHei"`** for bilingual Chinese+English decks so CJK glyphs, Greek symbols (`ω, Δ, π`), degree signs (`°`), Angstrom (`Å`), and arrows (`→`) render 100% uniformly in Windows PowerPoint with zero `宋体`/`Calibri` fallback.
   - Never use Unicode geometric markers (`●`, `■`) in legends; draw native PowerPoint vector shapes (`MSO_SHAPE.OVAL` / `MSO_SHAPE.RECTANGLE`) paired with independent textboxes (`add_ppt_vector_legend`).

5. **Native Draggable Callout Boxes & Arrow Connectors (`scripts/ppt_3d_and_vector_helpers.py`)**:
   - Use `add_rounded_callout_with_arrow()` to pair rounded-rectangle text shapes (`MSO_SHAPE.ROUNDED_RECTANGLE`) with true native straight arrow connectors (`MSO_CONNECTOR.STRAIGHT` + `<a:tailEnd type="triangle"/>`), and turn off default drop shadows on thin outer panel border frames (`rect.shadow.inherit = False`).

6. **Interactive 360° Rotatable 3D `.glb` Slides via PowerPoint COM (`embed_rotatable_3d_models_powerpoint_com`)**:
   - Pair with `skill.vcube-rendering@1.0.0-rc.6` (`vmd_obj_to_pbr_glb.py`) to obtain Taubin-smoothed translucent PBR `.glb` models with centered `(0, 0, 0)` rotation pivots.
   - Place a dedicated **annotation-free 3D slide** (outer panel titles and bottom legend only, zero internal callouts obscuring 360° rotation).
   - Stage `.pptx` and `.glb` files on local SSD (`tempfile.mkdtemp`), open via an **independent** PowerPoint COM instance (`win32com.client.DispatchEx("PowerPoint.Application")`, never killing user sessions), call `slide.Shapes.Add3DModel(str(glb_path), False, True, left_pt, top_pt, width_pt, height_pt)`, verify `ppt/media/model3d*.glb` inside the saved `.pptx` ZIP, and save to a fresh version filename if the previous `.pptx` is open in PowerPoint.

7. **Automated Package Audit & PowerPoint COM Visual Readback**:
   - Run `python scripts/editable_figure_pptx_kit.py audit OUTPUT.pptx --require-font <Font>` to verify slide dimensions, editable textboxes, 100% single-font purity, and zero `tRNS` violations.
   - Run `python scripts/editable_figure_pptx_kit.py export-png OUTPUT.pptx --out-dir QA_DIR` (or `slide.Export(..., "PNG", 1920, 1080)`) on Windows with Microsoft PowerPoint and **visually inspect EVERY exported slide PNG** (especially 3D model slides!) to catch OBJ index glitches, text overflow, or arrow collisions before delivery.

## New in `1.0.0-rc.4` (`scripts/vector_and_background_kit.py`)
- **3-Mode Adaptive Background Erasure (`adaptive_erase_text_regions` / `erase_rects(..., mode="adaptive")`)**: Switches between ring-mean solid fill (`std < 8`), 3-channel 2D least-squares gradient plane (`8 <= std < 20`), and Telea/PIL-blur inpainting (`std >= 20`), honoring `skip_boxes`.
- **Dual-Constraint CJK/ASCII Font Unification (`unify_text_box_fonts`)**: Estimates OCR text-box font sizes via visual `em`-width/height dual constraints and unifies vertical/horizontal neighbor clusters to their median pt via union-find.
- **Inkscape SVG->EMF Vector Bridge (`svg_to_emf`)**: Exports SVG diagrams to 600 DPI `.emf` via Inkscape CLI (`--export-type=emf --export-dpi=600`) for native PowerPoint "Convert to Shape" ungrouping, with actionable diagnostics if Inkscape is absent.
- **Pure-Stdlib Accessibility & 2D Affine Bounds QA (`audit_palette_accessibility`, `audit_pptx_affine_bounds`)**: Audits WCAG 2.2 sRGB contrast + CIE-L* grayscale legibility (`min_delta_L`) and computes exact 2D affine transforms across grouped/rotated/flipped PPTX shapes to detect canvas overflow.
