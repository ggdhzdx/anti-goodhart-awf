---
name: origin-scientific-plotting
description: >-
  Generate publication-grade multi-panel scientific figures and editable Origin2024b
  (.opju) engineering workbooks on Windows via originpro COM, enforcing verified page-size,
  layer-coordinate, polar-orientation, matrix-contour, OpenGL 3D, and local-SSD staging
  contracts, and packaging verified Plan-C deliverables for lossless DOCX synchronization.
  Use whenever creating or regenerating scientific Origin figures (.opju + high-DPI PNG),
  fixing Origin-vs-Word visual mismatches, or building Origin-master figure bundles.
---

# Origin Scientific Plotting (`skill.origin-scientific-plotting`)

Authoritative Windows Origin2024b COM plotting skill for **Agent Workflow Foundry (AWF)**.
Decouples Windows-only Origin2024b automation from cross-platform DOCX authoring
(`skill.build-scientific-docx`) so `AWF SciWord`, `AtomFig`, `OPV-MD`, and other workflows
can produce 100% consistent `.opju` engineering masters and high-resolution raster/vector figures.

## 1. Verified Windows Runtime Environment

- **Host Requirement**: Windows workstation with Origin2024b (`C:\Program Files\OriginLab\Origin2024b\Origin64.exe`).
- **Python Bridge**: `F:\vps\origin-word-test-20261017\.venv\Scripts\python.exe` (`originpro 1.1.15`, `OriginExt 1.2.6`),
  or `F:\anaconda3\python.exe` (Python 3.12) with `F:\vps\origin-word-test-20261017\.venv\Lib\site-packages` on `sys.path`.
- Always run Origin automation inside an isolated session (`OriginSession` in `scripts/origin_pub_kit.py`)
  and close only the self-spawned COM instance (`try ... finally: op.exit()`).

## 2. Ten Non-Negotiable Origin2024b Production Contracts

Every generated script must obey these ten field-verified rules (enforced automatically by `scripts/origin_pub_kit.py`):

1. **Page Dimensions Use `600 units/inch`**: `page.width` and `page.height` take `int(round(inches * 600))`
   (default page is `6432 x 4923`). Never pass raw inches (e.g., `9.5`) or pixels (`1100`), which causes
   giant-font or black-frame PNG exports. Use `inches_to_origin_page(w_in, h_in)`.
2. **Never Set `layer.unit = 2`**: Leave default `layer.unit = 1` (`% of page`). Setting `layer.unit = 2`
   pushes layers outside the canvas and produces blank white exports.
3. **Activate Target Layer Before LabTalk & Guard Legend Removal**: Always call `layer.activate()` before
   `lt_exec(...)`, and use `safe_remove_legend(layer)` because `layer.remove_label("Legend")` raises
   `TypeError` when no `Legend` object exists.
4. **Tick & Label Safety**: Never set `layer.x.majorTicks = 1` (sets tick count to 1 rather than tick
   direction). Hide numeric ticks with `layer.x.showLabels = 0;`. Avoid passing `x = 0.0` directly to
   `add_label` (treated as falsy -> auto-centered); center custom tick labels via
   `{name}.x = {x} - {name}.dx/2;`. Never place unescaped apostrophes `'` inside LabTalk `label` commands.
5. **Exact `merge_graph.OXF` Parameter Names**: Always use `build_merge_graph_command(...)` generating:
   `merge_graph option:=project row:=R col:=C keep:=0 arrange:=1 portrait:=0 xgap:=... ygap:=... leftmg:=... rightmg:=... topmg:=... bottommg:=...;`
   Never use invalid aliases (`hgap`, `vgap`, `leftm`, `topm`), which silently no-op.
6. **OpenGL 3D `merge_graph` Guard**: Never run `merge_graph` on OpenGL `GLparafunc` 3D surface graphs
   (hangs headless `Origin64.exe`). Keep individual smooth `GLparafunc` (`Viridis.PAL`) 3D graphs inside
   the `.opju` and use a hybrid **Plan C** workflow when composite 3D overview figures are required.
7. **North-Aligned Crystal Polar Plots**: Convert crystal polar angle $\theta$ (`0 deg = c-axis`) to Origin
   azimuth via `compute_north_aligned_polar_angles(theta_deg, values)` ($\phi_{\mathrm{plot}} = (90 - \theta) \bmod 360$,
   sorted with seamless loop closure), start radial axes at `0`, and place multi-panel titles on a dedicated
   invisible top XY banner layer (`layer.left=0; layer.top=6; layer.width=100; layer.height=12;`).
8. **Matrix & Contour Plot Contracts**: Assign `ms.shape = arr.shape` **before** `ms.from_np2d(arr)`
   (otherwise Origin truncates/pads to `32 x 32`). Always supply `'minors'` in `zlevels` via
   `build_zlevels_spec(levels, minors=4)`. Use installed palettes (`Magma.PAL`, `Thermometer.pal`,
   `Viridis.PAL`). Delete duplicate colorbars with `label -r SPECTRUM1;`; never assign
   `SPECTRUM1.title.text$="..."` (throws COM exception).
9. **Grouped Column Charts**: Plot multiple Y columns sharing one X column with `template="COLUMN"` and
   call `layer.group()` so adjacent bars render side-by-side without overlapping.
10. **Local-SSD Staging & Headless Non-Blocking Execution**: Stage `op.save`, `op.open`, and `save_fig`
    on local `%TEMP%` SSD before copying to SMB (`Z:`), and verify SHA-256 on commit. Never execute
    LabTalk `type -b` (blocks indefinitely on a hidden modal dialog).

## 3. Master-Figure Routing (Plan A vs Plan C)

- **Plan A (Direct Origin Master — Default for all 2D/Polar/Contour/Column/Band/DOS/Phonon Figures)**:
  Generate every publication figure directly from Origin2024b (`width=3000` px) and keep its editable
  source graph in the project `.opju`.
- **Plan C (Hybrid Master for Multi-Panel OpenGL 3D & Atomic Crystal/Polyhedra Panels)**:
  Store all editable individual 3D `GLparafunc` graphs in the `.opju` alongside all 2D Origin masters,
  while retaining specialized atomic/3D composite renders where OpenGL `merge_graph` or VESTA/crystallography
  geometry is required. Record the exact routing per figure in the delivery manifest.

## 4. Handoff to `skill.build-scientific-docx`

After visually inspecting every exported PNG (confirming zero clipped labels, zero overlapping legends,
and exact physical data fidelity), synchronize figures into the manuscript DOCX using
`skill.build-scientific-docx`'s `scripts/sync_docx_media_aspect.py` (strictly `lxml.etree` with
aspect-ratio preservation), then audit SHA-256 parity with `scripts/audit_docx.py --parity-manifest ...`
and package deliverables with `build_plan_c_archive(...)`.

## 5. Self-Test

```bash
python scripts/self_test.py
# Optional live Origin2024b COM smoke test on Windows:
python scripts/self_test.py --live-origin
```
