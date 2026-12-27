---
name: dxf-generation
description: Generate correct 2D DXF files with Python and ezdxf — units, layers, linetypes, dimension styles, CJK big-font text that does not garble, and output validation. Use when the user asks to generate/export a DXF in code, automate part drawings, or fix a DXF that opens with wrong scale, missing linetypes, or ??? text. Not for manual AutoCAD work (use autocad-drawing).
---

# DXF Generation (Python + ezdxf)

## When to use

- The user wants a DXF produced by code (one part, a parametric family, or a batch).
- An existing DXF opens at the wrong scale, with solid centerlines, or with garbled Chinese text.
- The drawing must be reproducible: same parameters in, same DXF out.

Install: `pip install ezdxf` (pure Python, no CAD kernel needed).

## Non-negotiable setup

1. **Version and units.** Create with `ezdxf.new("R2010")` for maximum compatibility. Set `$INSUNITS = 4` (millimeters) and `$MEASUREMENT = 1` (metric). Model space is always 1:1 mm — never pre-scale geometry for the sheet.
2. **Layers before entities.** Create the standard layer set first (same names as the autocad-drawing skill): `0-CONTOUR` (lineweight 50), `0-CENTER` (red, CENTER linetype, 25), `0-HIDDEN` (yellow, HIDDEN, 25), `0-DIM` (green, 25), `0-TEXT` (cyan, 25), `0-HATCH` (magenta, 25). Lineweights in ezdxf are hundredths of a millimeter (50 = 0.50 mm). Entities reference layers; do not hard-code color/lineweight per entity.
3. **Linetypes must exist.** `CENTER` and `HIDDEN` are not in a fresh document until loaded: `doc.linetypes.load_from_file(...)` or add them via `doc.linetypes.add(...)` with a dash pattern. A layer pointing at a missing linetype renders solid — the classic "my centerlines are solid" bug. Set `$LTSCALE` so dashes read correctly at plot scale (start at 1.0 for mm drawings, adjust after a test plot).
4. **Text style with CJK big font.** Chinese text garbles (`???`) when the style has no big font. Create the style explicitly:

```python
style = doc.styles.new("CN")
style.dxf.font = "simplex.shx"
style.dxf.bigfont = "gbcbig.shx"   # Chinese big font — prevents ??? on open
style.dxf.width = 0.8
```

Use this style for every TEXT/MTEXT and in the dimension style. If the receiving machine lacks `gbcbig.shx`, text still degrades gracefully instead of vanishing.

5. **Dimension style.** One named style, e.g. `MOGRID`: text height 3.5, arrow size 3.5, extension-line offset 1.5, extension beyond dimension line 2, decimal places per tolerance (0 for whole mm, 2 max), text style `CN`. Set it current before adding dimensions.

## Entity selection

| Need | Entity | Notes |
|---|---|---|
| Straight edge | `LINE` | Or one `LWPOLYLINE` for a closed contour — preferred: closed flag guarantees a sealed profile |
| Closed profile | `LWPOLYLINE` (closed) | Add bulge values for arc segments instead of separate ARCs |
| Hole / bore | `CIRCLE` | Diameter in the dimension, radius in the entity — do not mix up |
| Fillet / partial arc | `ARC` | Angles in degrees, CCW from +X |
| Centerline | `LINE` on `0-CENTER` | Extend 3–5 mm past the contour on both ends |
| Note / label | `TEXT` (single line) or `MTEXT` (wrapped) | Style `CN`, height 3.5 (5 for titles) |
| Dimension | `add_linear_dim`, `add_diameter_dim`, `add_radius_dim` | Always `.render()` after adding |
| Section fill | `HATCH` | Pattern `ANSI31`, scale so lines are ~3 mm apart at plot |

## Runnable example — flange plate

```python
import math
import ezdxf
from ezdxf import units

doc = ezdxf.new("R2010")
doc.units = units.MM
doc.header["$MEASUREMENT"] = 1

# Linetypes
doc.linetypes.add("CENTER", pattern=[2.0, 1.25, -0.25, 0.25, -0.25],
                  description="Center ____ _ ____ _ ____")
doc.linetypes.add("HIDDEN", pattern=[0.6, 0.3, -0.3],
                  description="Hidden __ __ __")

# Layers: name -> (color, linetype, lineweight in 1/100 mm)
for name, color, lt, lw in [
    ("0-CONTOUR", 7, "Continuous", 50),
    ("0-CENTER", 1, "CENTER", 25),
    ("0-HIDDEN", 2, "HIDDEN", 25),
    ("0-DIM", 3, "Continuous", 25),
    ("0-TEXT", 4, "Continuous", 25),
]:
    layer = doc.layers.new(name)
    layer.dxf.color = color
    layer.dxf.linetype = lt
    layer.dxf.lineweight = lw

# CJK-safe text style
style = doc.styles.new("CN")
style.dxf.font = "simplex.shx"
style.dxf.bigfont = "gbcbig.shx"
style.dxf.width = 0.8

# Dimension style
dimstyle = doc.dimstyles.new("MOGRID")
dimstyle.dxf.dimtxt = 3.5      # text height
dimstyle.dxf.dimasz = 3.5      # arrow size
dimstyle.dxf.dimexo = 1.5      # extension line offset
dimstyle.dxf.dimexe = 2.0      # extension beyond dim line
dimstyle.dxf.dimtxsty = "CN"
doc.header["$DIMSTYLE"] = "MOGRID"

msp = doc.modelspace()

# Parameters (mm)
OD, BORE, PCD, HOLE_D, N = 160.0, 60.0, 130.0, 14.0, 6

# Geometry: outer, bore, bolt holes
msp.add_circle((0, 0), OD / 2, dxfattribs={"layer": "0-CONTOUR"})
msp.add_circle((0, 0), BORE / 2, dxfattribs={"layer": "0-CONTOUR"})
for i in range(N):
    a = math.radians(i * 360 / N)
    x, y = PCD / 2 * math.cos(a), PCD / 2 * math.sin(a)
    msp.add_circle((x, y), HOLE_D / 2, dxfattribs={"layer": "0-CONTOUR"})
    msp.add_line((-x * 1.15, -y * 1.15), (x * 1.15, y * 1.15),
                 dxfattribs={"layer": "0-CENTER"}) if i < N // 2 else None

# Main centerlines, extending past the contour
ext = OD / 2 + 5
msp.add_line((-ext, 0), (ext, 0), dxfattribs={"layer": "0-CENTER"})
msp.add_line((0, -ext), (0, ext), dxfattribs={"layer": "0-CENTER"})

# Dimensions (render() is mandatory)
msp.add_diameter_dim(center=(0, 0), radius=OD / 2, angle=45,
                     override={"dimstyle": "MOGRID"},
                     dxfattribs={"layer": "0-DIM"}).render()
msp.add_diameter_dim(center=(0, 0), radius=BORE / 2, angle=135,
                     override={"dimstyle": "MOGRID"},
                     dxfattribs={"layer": "0-DIM"}).render()

msp.add_text("法兰盘 FLANGE", height=5,
             dxfattribs={"layer": "0-TEXT", "style": "CN"}
             ).set_placement((-OD / 2, -OD / 2 - 15))

doc.saveas("flange.dxf")
print("saved flange.dxf")
```

## Output validation checklist

Run before delivering any generated DXF:

1. **Reopen and audit**: `doc = ezdxf.readfile(path)` then `doc.audit()` — zero errors required; print fixes if any.
2. **Units**: `$INSUNITS == 4`; bounding box of modelspace matches the part's overall size in mm (compute from entity extents, compare with parameters).
3. **Layers**: every entity's layer is in the standard set; no entity left on layer `0` except by explicit design.
4. **Linetypes**: `CENTER`/`HIDDEN` exist in the linetype table and are referenced by their layers.
5. **Text**: every TEXT/MTEXT uses style `CN`; style's bigfont is `gbcbig.shx`.
6. **Dimensions rendered**: count DIMENSION entities equals the number added; unrendered dimensions show as nothing in some viewers.
7. **Closed profiles**: contours that must seal (for CNC/laser) are closed `LWPOLYLINE`s, not loose LINEs that merely touch.

## Do not

- Do not scale geometry to sheet size; 1:1 mm in model space, always.
- Do not set per-entity colors/lineweights to "make it look right" — fix the layer.
- Do not skip `.render()` on dimensions.
- Do not emit Chinese text with the default `Standard` style.
- Do not use `SPLINE` for geometry that is really lines/arcs; downstream CAM hates it.
- Do not overwrite the user's source DXF in place; write a new file (or `_v2`) unless told otherwise.

## Acceptance criteria

1. File reopens in ezdxf audit with zero errors and in a viewer (AutoCAD/ZWCAD/GstarCAD/LibreCAD) without repair prompts.
2. Overall extents equal the specified part size; hole count/diameters/PCD match parameters (verify by querying CIRCLE entities, not by eye).
3. Centerlines dashed, hidden lines dashed, contour heavy — visible difference at plot.
4. Chinese text displays as Chinese, not `???`.
5. All dimensions visible with correct values and the `MOGRID` style.
