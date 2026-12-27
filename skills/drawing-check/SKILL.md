---
name: drawing-check
description: Pre-delivery self-check for 2D engineering drawings — dimension completeness, layers and lineweights, title block, scale, plot setup — with a fixed report format. Use when the user asks to check/review a drawing, before submitting DWG/DXF for manufacture, coursework, or review, or when a drawing "looks fine" but has not been verified. Works on DXF files via ezdxf inspection or on AutoCAD drawings by guided manual checks.
---

# Drawing Check

## When to use

- Before a drawing leaves the building: manufacturing, coursework submission, client review.
- The user asks "is this drawing OK / complete / ready?"
- After generating a DXF with the dxf-generation skill (run this as the acceptance pass).

Check in the order below. Report every failure with its location (entity, layer, or dimension), not just a count. A check that cannot be performed (e.g. no title block in file) is reported as **N/A with reason**, never silently skipped.

## 1. Dimension completeness

- [ ] Overall size dimensioned in every view (length, width, height as applicable).
- [ ] Every hole: diameter + position from a datum (or PCD + count + clocking). No hole located only by "looks centered".
- [ ] Every fillet radius and chamfer called out, or covered by a general note ("unmarked fillets R2, chamfers C1").
- [ ] Dimension chain closes: segment dimensions sum to the overall dimension in each direction. Do the arithmetic; do not eyeball it.
- [ ] No duplicate dimensions of the same feature; no dimension to a hidden line when a visible edge exists.
- [ ] Diameter (`Ø`) used for full circles, radius (`R`) for arcs/fillets — never the reverse.
- [ ] Tolerances present where fit matters (bores, shafts, hole positions for mating parts); absence flagged, not assumed.
- [ ] Dimension text readable at plot scale (≥2.5 mm plotted height) and not overlapping geometry.

## 2. Layers and lineweights

- [ ] All entities on the standard layers (`0-CONTOUR`, `0-CENTER`, `0-HIDDEN`, `0-DIM`, `0-TEXT`, `0-HATCH`); nothing stray on layer `0` or `Defpoints`.
- [ ] Entity color/linetype/lineweight = ByLayer throughout. Hard-coded properties are failures — they break plot styles.
- [ ] Contour lineweight (0.50 mm) visibly heavier than center/hidden/dim (0.25 mm) in a test plot or PDF export.
- [ ] Centerlines dashed (CENTER linetype loaded), extend 3–5 mm past their contour, present for every circle/arc/symmetry axis.
- [ ] Hidden lines dashed (HIDDEN), used only where the edge is truly hidden in that view.
- [ ] No construction geometry left in the delivered file (or isolated on a non-plotting layer, stated in the report).

## 3. Geometry sanity

- [ ] Contours closed: profiles are closed polylines or sealed loops (gap check ≤0.01 mm) — mandatory for laser/CNC profiles.
- [ ] No duplicate/overlapping entities (same line drawn twice plots darker and breaks CAM).
- [ ] Symmetry claims verified numerically: mirrored features equidistant from the centerline within 0.01 mm.
- [ ] Holes do not break edges: ligament ≥3 mm (general) and edge distance ≥1.5× hole diameter for mounting holes.
- [ ] Model space 1:1 in millimeters; units header `$INSUNITS = 4`. A Ø160 flange measuring 160 units — not 6.3 (inches) or 160000 (microns).

## 4. Title block and notes

- [ ] Title block present with: part name, part number, material, scale, sheet size, drawn/checked names, date, revision.
- [ ] General notes cover: unmarked fillets/chamfers, surface finish if relevant, units ("ALL DIMENSIONS IN MM"), tolerance standard (e.g. ISO 2768-m) if used.
- [ ] Revision matches the file name revision; change history updated if the drawing was modified.
- [ ] Text style CJK-safe where Chinese appears (bigfont `gbcbig.shx`); no `???` anywhere. Open the file and look — this failure is invisible in entity counts.

## 5. Scale and plot setup

- [ ] Sheet size stated (A4/A3…) and drawing scale is a standard ratio (1:1, 1:2, 2:1, 1:2.5…) shown in the title block.
- [ ] Plot area = sheet/layout extents, not "display" — re-plotting must reproduce the same sheet.
- [ ] Plot style maps layers to intended weights (or monochrome with lineweights from layers); test-export a PDF and inspect it, do not trust the screen.
- [ ] Margins/border per standard; title block inside the border, bottom-right.
- [ ] PDF export checked at 100%: text legible, centerline dashes visible, nothing clipped at edges.

## Inspecting a DXF in code

```python
import ezdxf
from collections import Counter

doc = ezdxf.readfile("part.dxf")
auditor = doc.audit()
print("audit errors:", len(auditor.errors))

msp = doc.modelspace()
print("units ($INSUNITS):", doc.header.get("$INSUNITS"))  # expect 4 = mm
print("entities by type:", Counter(e.dxftype() for e in msp))
print("entities by layer:", Counter(e.dxf.layer for e in msp))

# Hard-coded properties (should be ByLayer: color 256, lineweight -1)
bad = [e for e in msp
       if e.dxf.color not in (256,) or e.dxf.lineweight not in (-1,)]
print("entities with hard-coded color/lineweight:", len(bad))

# Closed-profile check
for e in msp.query("LWPOLYLINE"):
    if not e.closed:
        print("open polyline on layer", e.dxf.layer)

# Text styles in use (CJK check)
for e in msp.query("TEXT MTEXT"):
    style = doc.styles.get(e.dxf.style)
    print(e.dxf.text[:30], "| style:", e.dxf.style,
          "| bigfont:", style.dxf.bigfont if style else "MISSING")
```

## Report format

Always deliver the check in this shape:

```markdown
# Drawing Check — <file> (rev <X>)

Verdict: PASS / PASS WITH NOTES / FAIL

## Failures (must fix)
- [DIM] Hole pattern: 6×Ø14 dimensioned, PCD missing — position not fully defined.
- [LAYER] 14 entities on layer 0 with hard-coded color.

## Warnings (should fix)
- [TEXT] Title block material field empty.

## Passed
- Dimension chain X: 30+45+25+20 = 120 = overall ✓
- Units mm, model 1:1, extents 160×160 ✓
- Centerlines dashed, extend past contour ✓

## Not checked
- Plot PDF not exported (no plotter config in file) — verify manually.
```

## Do not

- Do not report PASS from entity counts alone; open/render the drawing (or PDF) and look at it.
- Do not fix silently while checking — report first, fix on request, then re-run the failed items.
- Do not mark items N/A to make the report green; N/A requires a stated reason.
- Do not check a copy and deliver a different file; the checked file name + revision go in the report header.

## Acceptance criteria

1. Every section above has an explicit result: pass, fail, warning, or N/A-with-reason.
2. Dimension-chain arithmetic and units/extents numbers are shown, not asserted.
3. Failures name the entity/layer/dimension so the fix is unambiguous.
4. Verdict follows the failures: any must-fix item ⇒ FAIL, however good the rest looks.
