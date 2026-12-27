---
name: autocad-drawing
description: AutoCAD 2D drawing discipline for agents — fixed drawing order, core command set, exact-dimension input, layer standard, and DWG save versions. Use when the user asks to draw a part in AutoCAD, write an AutoCAD script (.scr), give step-by-step AutoCAD commands, or fix a drawing that was drawn in the wrong order. Not for 3D modeling or for generating DXF files in code (use dxf-generation).
---

# AutoCAD Drawing

## When to use

- The user wants a 2D part drawn in AutoCAD (manually, by script, or by remote control).
- The user asks for the exact command sequence for a plate, flange, shaft, bracket, or similar mechanical part.
- A drawing exists but dimensions do not close, holes are off-center, or trimming destroyed the contour — redraw it in the order below instead of patching.

## Fixed drawing order (never reorder)

1. **Overall size first.** Establish the bounding dimensions before any detail. Draw a construction rectangle or the outer envelope at exact size.
2. **Centerlines / datums.** Horizontal and vertical centerlines through the main bore or symmetry axes. Every hole position is measured from a datum, never from another hole.
3. **Outer contour.** The silhouette of the part, at final size, on the contour layer.
4. **Holes and internal structure.** Circles, slots, pockets, steps — positioned from the datums in step 2.
5. **Trim and fillet.** `TR` for trimming, `F` for fillets, `CHA` for chamfers. Only after all intersecting geometry exists.
6. **Dimensions and text last.** Dimensioning earlier guarantees rework; dimensioning is also the verification pass (see Acceptance).
7. **Check and save.** Zoom extents, verify, save (see Save rules).

Why: each step's geometry becomes the snap reference for the next. Drawing detail before datums is the single most common cause of off-center holes and non-closing dimension chains.

## Core command set

| Command | Use | Notes |
|---|---|---|
| `L` | Line | Type length + angle, or `@dx,dy` relative coordinates |
| `REC` | Rectangle | First corner, then `@width,height` |
| `C` | Circle | Center, then `D` + diameter (prefer diameter over radius for holes) |
| `A` | Arc | 3-point or center-start-end; confirm direction before accepting |
| `TR` | Trim | Select cutting edges first, Enter, then click the parts to remove |
| `O` | Offset | Wall thickness, parallel contours; type the distance, don't eyeball |
| `MI` | Mirror | Draw half of a symmetric part, mirror about the centerline |
| `CO` | Copy | Repeated holes/features; prefer polar/rectangular array for bolt circles |
| `M` | Move | Always with a base point snapped to a datum |
| `E` | Erase | Construction geometry cleanup before dimensioning |
| `DLI` | Linear dimension | Horizontal/vertical distances |
| `DRA` | Radius dimension | Fillets and arcs (`R`) |
| `DDI` | Diameter dimension | Holes and bores (`Ø`) |

Keys: `F3` object snap on/off (keep ON; snap to center/endpoint/intersection, never to "nearest" for datums), `F8` ortho on/off (ON for horizontal/vertical runs), `Esc` cancel current command, `Ctrl+Z` undo one step.

## Exact-dimension input

- **Never click to place geometry that has a specified size.** Type it.
- Rectangle 100×60 from origin: `REC` → `0,0` → `@100,60`.
- Centered Ø30 hole in that plate: `C` → `50,30` → `D` → `30`.
- Relative coordinates: `@dx,dy`. Polar: `@length<angle` (degrees, 0° = +X, counterclockwise positive).
- Bolt circle: place the first hole at angle 0 on the PCD radius, then polar array (`ARRAYPOLAR`) with item count = hole count, fill angle 360°. Do not compute each hole's XY by hand.
- After drawing, `Z` → `E` (zoom extents) and confirm the part fills the view symmetrically around its datums.

## Layer standard

| Layer | Content | Color | Linetype | Lineweight |
|---|---|---|---|---|
| `0-CONTOUR` | Visible outlines | White/black | Continuous | 0.50 mm |
| `0-CENTER` | Centerlines | Red | CENTER (long dash) | 0.25 mm |
| `0-HIDDEN` | Hidden edges | Yellow | HIDDEN (dashed) | 0.25 mm |
| `0-DIM` | Dimensions, leaders | Green | Continuous | 0.25 mm |
| `0-TEXT` | Notes, title block text | Cyan | Continuous | 0.25 mm |
| `0-HATCH` | Section hatching | Magenta | Continuous | 0.25 mm |

Rules: geometry color/linetype/lineweight = **ByLayer**, always. Centerlines extend 3–5 mm beyond the contour they belong to. One part, one layer set — do not invent per-feature layers.

## Save rules

- Save as **DWG**. For exchange with older AutoCAD / ZWCAD / GstarCAD, `SAVEAS` to **AutoCAD 2010** (2013 if the receiver is current; 2004 only if explicitly requested — it drops newer entities).
- If the drawing was opened from DXF or built by running a `.scr`, `Ctrl+S` writes back to that format — use `SAVEAS` and pick DWG explicitly.
- File name: `<part-number>_<part-name>_v<revision>.dwg`, ASCII only, no spaces.
- Before saving: purge construction geometry, zoom extents, set the contour layer current.

## Do not

- Do not dimension before the geometry is final.
- Do not place holes by clicking near the right spot, and do not snap datums to "nearest".
- Do not draw both halves of a symmetric part — draw one, `MI` it, then check the mirror axis is the true centerline.
- Do not put dimensions, text, or centerlines on the contour layer.
- Do not scale the geometry to fit the sheet; scale the viewport / plot scale instead. Model space is always 1:1 in millimeters.
- Do not accept a fillet/trim result without looking at it — both fail silently into wrong-side geometry.

## Acceptance criteria

Before reporting the drawing done, verify and state:

1. Overall dimensions match the specification exactly (read them back from the dimension text, not from memory).
2. Every hole diameter and position is dimensioned from a datum; bolt circles show PCD + hole count (e.g. `6×Ø14 on Ø130 PCD`).
3. Dimension chain closes: segment dimensions sum to the overall dimension.
4. Centerlines present for every circle/arc and symmetry axis, extending past the contour.
5. All entities on the standard layers, properties ByLayer.
6. File saved as DWG in the agreed version, reopens without errors, zoom-extents shows the whole part.
