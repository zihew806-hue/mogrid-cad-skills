---
name: parametric-parts
description: Parametric drawing recipes for common mechanical parts — flange plates, stepped shafts, bracket plates, simplified gears — with parameter tables, step-by-step geometry construction, and geometry checks. Use when the user asks to draw a flange, shaft, bracket, gear, or similar standard part from dimensions, or wants a reusable parameter-driven drawing. Pair with dxf-generation for file output or autocad-drawing for manual/scripted AutoCAD.
---

# Parametric Parts

## When to use

- The user gives dimensions for a standard part and wants the drawing (DXF, AutoCAD script, or command sequence).
- A family of similar parts must be generated from a parameter table.
- A part drawing exists but holes are asymmetric, the contour is not closed, or the dimension chain does not sum — rebuild from parameters.

## Method (all parts)

1. **Extract the parameter table first.** List every driving dimension with name, value, unit (mm). If a required parameter is missing, ask or state the assumed default explicitly — never silently invent a fit-critical size.
2. **Pick the datum.** Flange/bracket: part center. Shaft: left end face + axis. Gear: gear center. All positions derive from the datum.
3. **Draw in the fixed order**: overall envelope → centerlines → outer contour → holes/internal features → trim/fillet → dimensions last.
4. **Run the geometry checks** (per part below) before dimensioning; dimensioning is the final verification, not the first.
5. **Name outputs from parameters**: `flange_OD160_PCD130_6xD14.dxf` — a human can audit the file without opening it.

## 1. Flange plate （法兰盘）

| Parameter | Symbol | Example |
|---|---|---|
| Outer diameter | OD | 160 |
| Bore diameter | BORE | 60 |
| Bolt circle diameter | PCD | 130 |
| Hole diameter | HOLE_D | 14 |
| Hole count | N | 6 |
| Thickness (note only in plan view) | T | 16 |

Steps:
1. Centerlines: horizontal + vertical through origin, extending OD/2 + 5.
2. Circles: OD and BORE at origin (contour layer).
3. First hole at angle 0: center (PCD/2, 0), diameter HOLE_D. Remaining holes by polar array, N items over 360° — or compute `x = PCD/2·cos(k·360/N)`, `y = PCD/2·sin(k·360/N)` in code. Never place holes by eye.
4. Hole centerlines: radial lines through opposite hole pairs (even N) extending past the OD.
5. Dimensions: ØOD, ØBORE, PCD (as a diameter dimension on a construction circle or a leader note `6×Ø14 EQS on Ø130 PCD`), one hole Ø with count prefix. Thickness goes in the title block / note, not the plan view.

Checks: holes do not break the bore or OD edge — `(PCD − HOLE_D)/2 > BORE/2 + 3` and `(PCD + HOLE_D)/2 < OD/2 − 3` (≥3 mm ligament). Hole angular spacing = 360/N exactly; first hole on +X axis unless the user specifies a clocking angle.

## 2. Stepped shaft （阶梯轴）

| Parameter | Example |
|---|---|
| Segments (length × diameter, left→right) | 30×Ø30, 45×Ø40, 25×Ø30, 20×Ø25 |
| Keyway (segment, width × depth) | seg 2, 12×5 |
| Chamfers | C1.5 on both ends |
| Fillets at shoulders | R2 |

Steps:
1. Axis centerline horizontal, extending past both ends.
2. Draw the **half-profile** above the axis: start at (0,0), step right by segment lengths, up/down by radius changes. One closed polyline for the half silhouette.
3. Mirror about the axis for the full contour, or draw the full profile as one closed polyline using ±radius — in code, the full closed polyline is safer.
4. Shoulder fillets R2 at diameter steps (skip where a mating part seats — ask if unsure); end chamfers C1.5 as 45° cuts.
5. Keyway: in the side view show as hidden lines; add a section view (A–A) if the keyway size must be inspected. Do not fake it in the main view.
6. Dimensions: each segment length from the left datum face (chain) **plus** overall length; each diameter as Ø on its segment; keyway width/depth in the section.

Checks: segment lengths sum to overall length exactly. Diameters strictly alternate as specified — a "step" with equal neighbors is a parameter error, flag it. Radius used in geometry, diameter in dimension text; mixing them is the classic 2× shaft bug.

## 3. Bracket plate （支架板）

| Parameter | Example |
|---|---|
| Plate width × height | 120 × 80 |
| Corner fillets | R10 (top), R5 (bottom) |
| Mounting holes | 4× Ø9 at inset 15 from each edge |
| Center bore / slot | Ø32 bore, or slot 40×12 |
| Thickness (note) | 8 |

Steps:
1. Envelope rectangle 120×80 centered on origin (so symmetry is free): corners (−60,−40) to (60,40).
2. Centerlines both axes.
3. Corner fillets per spec.
4. Holes at (±(W/2−inset), ±(H/2−inset)) — compute, do not click. Center bore at origin.
5. Dimensions: overall W×H, hole inset from datum edges (or hole-to-hole spacing both ways), hole Ø with count, bore Ø, fillet radii.

Checks: hole edge distance ≥ 1.5× hole diameter from plate edges (15 ≥ 13.5 ✓ in the example). Hole pattern symmetric about both axes. Fillet radius < inset, or the fillet eats the hole — flag if violated.

## 4. Simplified gear （齿轮简图）

| Parameter | Symbol | Example |
|---|---|---|
| Module | m | 3 |
| Teeth | z | 24 |
| Pressure angle | α | 20° |
| Bore / keyway | — | Ø30, keyway 8 |
| Face width (note) | b | 24 |

Derived (standard spur gear, no profile shift):
- Pitch diameter `d = m·z` = 72
- Tip diameter `da = m·(z+2)` = 78
- Root diameter `df = m·(z−2.5)` = 64.5

Steps (simplified representation per drafting standard — do **not** draw involute teeth unless explicitly asked):
1. Tip circle Øda: contour layer, solid.
2. Pitch circle Ød: center layer (phantom/chain line) — this is the defining circle, always shown.
3. Root circle Ødf: hidden layer (or omitted in section view per standard).
4. Bore Ø30 + keyway rectangle (width 8, depth per standard table for Ø30 shaft: t1 = 3.3 in hub).
5. Parameter table on the drawing: module, teeth, pressure angle, pitch diameter, accuracy grade if given. A gear drawing without the parameter table is incomplete.
6. Dimensions: Øda, bore Ø, keyway width/depth; pitch diameter via the table + chain circle, not a linear dimension.

Checks: da > d > df and differences match formulas (da−d = 2m, d−df = 2.5m). If the user supplies da/df that disagree with m/z, stop and ask — one of them is wrong.

## Do not

- Do not hard-code one-off coordinates when a parameter exists; every coordinate must trace back to the table.
- Do not draw gear teeth as triangles to "look like a gear" in a production drawing.
- Do not omit the ligament/edge-distance checks; a hole breaking an edge is a scrap part.
- Do not dimension the same feature twice (e.g. PCD both as circle dimension and as hole coordinates) — over-dimensioning creates contradictions on revision.
- Do not assume fits/tolerances (H7/g6 etc.) the user did not specify; dimension nominal and flag the missing tolerance.

## Acceptance criteria

1. Parameter table printed back to the user with the drawing; every value in the drawing matches it.
2. Contour closed (single closed polyline or verified sealed loop), holes symmetric about the stated datums.
3. Dimension chain sums to overall size; no duplicated or missing driving dimensions.
4. Part-specific checks above pass, with the arithmetic shown for ligaments/edge distances/gear diameters.
5. Output file name encodes the key parameters.
