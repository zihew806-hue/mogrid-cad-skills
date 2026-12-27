#!/usr/bin/env python3
"""MoGrid CAD MCP server — the execution hand for MoGrid CAD Skills.

Skills (../skills) teach an agent *how* to draw; this server lets the agent
*do* it: parametric flange / stepped-shaft / bracket-plate DXF generation and
drawing checks, locally, no backend, no account.

Conventions follow skills/dxf-generation: DXF R2010, millimeters 1:1 in
model space, standard layers (0-CONTOUR / 0-CENTER / 0-HIDDEN / 0-DIM /
0-TEXT / 0-HATCH), CENTER/HIDDEN linetypes loaded explicitly, CJK big-font
text style "CN" (gbcbig.shx), dimension style "MOGRID".

Run:  python server.py            (stdio transport, for MCP hosts)
"""

from __future__ import annotations

import math
import os
from collections import Counter
from typing import Any

import ezdxf
from ezdxf import units

# --- MCP SDK compatibility -------------------------------------------------
# mcp 1.x:  from mcp.server.fastmcp import FastMCP
# mcp 2.x:  FastMCP was renamed to MCPServer (mcp.server.mcpserver)
try:  # mcp >= 2.0
    from mcp.server.mcpserver import MCPServer as _ServerClass
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as _ServerClass  # type: ignore[assignment]

mcp = _ServerClass("mogrid-cad")

# --- Drawing standard (shared with skills/dxf-generation) ------------------

LAYERS = [
    # name, color, linetype, lineweight (1/100 mm)
    ("0-CONTOUR", 7, "Continuous", 50),
    ("0-CENTER", 1, "CENTER", 25),
    ("0-HIDDEN", 2, "HIDDEN", 25),
    ("0-DIM", 3, "Continuous", 25),
    ("0-TEXT", 4, "Continuous", 25),
    ("0-HATCH", 6, "Continuous", 25),
]


def _new_doc() -> ezdxf.document.Drawing:
    """Fresh R2010 document, mm units, standard layers/styles loaded."""
    doc = ezdxf.new("R2010")
    doc.units = units.MM  # $INSUNITS = 4
    doc.header["$MEASUREMENT"] = 1
    doc.header["$LTSCALE"] = 1.0

    if "CENTER" not in doc.linetypes:
        doc.linetypes.add(
            "CENTER",
            pattern=[2.0, 1.25, -0.25, 0.25, -0.25],
            description="Center ____ _ ____ _ ____",
        )
    if "HIDDEN" not in doc.linetypes:
        doc.linetypes.add(
            "HIDDEN", pattern=[0.6, 0.3, -0.3], description="Hidden __ __ __"
        )

    for name, color, linetype, lineweight in LAYERS:
        layer = doc.layers.new(name)
        layer.dxf.color = color
        layer.dxf.linetype = linetype
        layer.dxf.lineweight = lineweight

    style = doc.styles.new("CN")
    style.dxf.font = "simplex.shx"
    style.dxf.bigfont = "gbcbig.shx"  # CJK big font: no ??? on open
    style.dxf.width = 0.8

    dimstyle = doc.dimstyles.new("MOGRID")
    dimstyle.dxf.dimtxt = 3.5
    dimstyle.dxf.dimasz = 3.5
    dimstyle.dxf.dimexo = 1.5
    dimstyle.dxf.dimexe = 2.0
    dimstyle.dxf.dimtxsty = "CN"
    doc.header["$DIMSTYLE"] = "MOGRID"
    return doc


def _save(doc: ezdxf.document.Drawing, output_path: str) -> dict[str, Any]:
    path = os.path.abspath(os.path.expanduser(output_path))
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    doc.saveas(path)
    msp = doc.modelspace()
    return {
        "path": path,
        "size_bytes": os.path.getsize(path),
        "entity_count": len(msp),
        "dimension_count": len(msp.query("DIMENSION")),
        "units": "mm",
        "dxf_version": "R2010",
    }


def _centerline(msp, p1, p2) -> None:
    msp.add_line(p1, p2, dxfattribs={"layer": "0-CENTER"})


def _note(msp, text: str, pos, height: float = 5.0) -> None:
    msp.add_text(
        text, height=height, dxfattribs={"layer": "0-TEXT", "style": "CN"}
    ).set_placement(pos)


def _positive(name: str, value: float) -> float:
    value = float(value)
    if value <= 0:
        raise ValueError(f"{name} must be > 0, got {value}")
    return value


# --- Tools ------------------------------------------------------------------


def draw_flange(
    outer_diameter: float,
    bore_diameter: float,
    bolt_circle_diameter: float,
    hole_diameter: float,
    hole_count: int,
    output_path: str,
) -> dict[str, Any]:
    """Draw a flange plate (front view) and save it as DXF.

    Args:
        outer_diameter: Flange outer diameter in mm.
        bore_diameter: Center bore diameter in mm (must be < bolt circle).
        bolt_circle_diameter: Pitch circle diameter (PCD) of the bolt holes, mm.
        hole_diameter: Diameter of each bolt hole in mm.
        hole_count: Number of evenly spaced bolt holes (>= 2), first hole at top.
        output_path: Where to write the .dxf file (parent dirs are created).

    Returns:
        Dict with path, size_bytes, entity_count, dimension_count, units,
        dxf_version, and the echoed parameters.
    """
    od = _positive("outer_diameter", outer_diameter)
    bore = _positive("bore_diameter", bore_diameter)
    pcd = _positive("bolt_circle_diameter", bolt_circle_diameter)
    hole_d = _positive("hole_diameter", hole_diameter)
    n = int(hole_count)
    if n < 2:
        raise ValueError(f"hole_count must be >= 2, got {n}")
    if not bore < pcd < od:
        raise ValueError("require bore_diameter < bolt_circle_diameter < outer_diameter")
    if pcd / 2 + hole_d / 2 >= od / 2:
        raise ValueError("bolt holes break out of the flange outer edge")
    if pcd / 2 - hole_d / 2 <= bore / 2:
        raise ValueError("bolt holes break into the center bore")

    doc = _new_doc()
    msp = doc.modelspace()

    msp.add_circle((0, 0), od / 2, dxfattribs={"layer": "0-CONTOUR"})
    msp.add_circle((0, 0), bore / 2, dxfattribs={"layer": "0-CONTOUR"})
    # Bolt circle as a centerline circle
    msp.add_circle((0, 0), pcd / 2, dxfattribs={"layer": "0-CENTER"})

    for i in range(n):
        a = math.radians(90 + i * 360 / n)  # first hole at top
        x, y = pcd / 2 * math.cos(a), pcd / 2 * math.sin(a)
        msp.add_circle((x, y), hole_d / 2, dxfattribs={"layer": "0-CONTOUR"})
        ext = hole_d / 2 + 3
        _centerline(msp, (x - ext, y), (x + ext, y))
        _centerline(msp, (x, y - ext), (x, y + ext))

    ext = od / 2 + 5
    _centerline(msp, (-ext, 0), (ext, 0))
    _centerline(msp, (0, -ext), (0, ext))

    for radius, angle in ((od / 2, 45), (bore / 2, 135), (pcd / 2, 225)):
        msp.add_diameter_dim(
            center=(0, 0),
            radius=radius,
            angle=angle,
            dimstyle="MOGRID",
            dxfattribs={"layer": "0-DIM"},
        ).render()

    _note(msp, f"{n}x Ø{hole_d:g} 均布", (-od / 2, -od / 2 - 12))
    _note(msp, "法兰盘 FLANGE", (-od / 2, -od / 2 - 22))

    result = _save(doc, output_path)
    result["parameters"] = {
        "outer_diameter": od,
        "bore_diameter": bore,
        "bolt_circle_diameter": pcd,
        "hole_diameter": hole_d,
        "hole_count": n,
    }
    return result


def draw_stepped_shaft(
    segments: list[list[float]],
    output_path: str,
) -> dict[str, Any]:
    """Draw a stepped shaft (side view, axis horizontal) and save it as DXF.

    Args:
        segments: List of [diameter, length] pairs in mm, ordered left to
            right along the axis, e.g. [[30, 40], [45, 60], [30, 40]].
            At least one segment; every diameter/length must be > 0.
        output_path: Where to write the .dxf file (parent dirs are created).

    Returns:
        Dict with path, size_bytes, entity_count, dimension_count, units,
        dxf_version, total_length, and the echoed segments.
    """
    if not segments:
        raise ValueError("segments must contain at least one [diameter, length] pair")
    segs: list[tuple[float, float]] = []
    for i, seg in enumerate(segments):
        if len(seg) != 2:
            raise ValueError(f"segments[{i}] must be [diameter, length], got {seg!r}")
        segs.append(
            (_positive(f"segments[{i}].diameter", seg[0]),
             _positive(f"segments[{i}].length", seg[1]))
        )

    total = sum(length for _, length in segs)
    max_r = max(d for d, _ in segs) / 2

    doc = _new_doc()
    msp = doc.modelspace()

    # Closed stepped profile, symmetric about the axis (y = 0), x from 0..total
    top: list[tuple[float, float]] = []
    x = 0.0
    for d, length in segs:
        top.append((x, d / 2))
        top.append((x + length, d / 2))
        x += length
    bottom = [(px, -py) for px, py in reversed(top)]
    msp.add_lwpolyline(
        top + bottom, close=True, dxfattribs={"layer": "0-CONTOUR"}
    )

    _centerline(msp, (-5, 0), (total + 5, 0))

    # Segment length dimensions below, diameter notes above each segment
    x = 0.0
    for d, length in segs:
        msp.add_linear_dim(
            base=(x, -max_r - 12),
            p1=(x, -d / 2),
            p2=(x + length, -d / 2),
            dimstyle="MOGRID",
            dxfattribs={"layer": "0-DIM"},
        ).render()
        _note(msp, f"Ø{d:g}", (x + length / 2 - 6, d / 2 + 4), height=3.5)
        x += length

    # Overall length dimension further below
    msp.add_linear_dim(
        base=(0, -max_r - 24),
        p1=(0, -max_r),
        p2=(total, -max_r),
        dimstyle="MOGRID",
        dxfattribs={"layer": "0-DIM"},
    ).render()

    _note(msp, "阶梯轴 STEPPED SHAFT", (0, -max_r - 38))

    result = _save(doc, output_path)
    result["total_length"] = total
    result["parameters"] = {"segments": [[d, length] for d, length in segs]}
    return result


def draw_bracket_plate(
    width: float,
    height: float,
    hole_diameter: float,
    hole_margin: float,
    output_path: str,
) -> dict[str, Any]:
    """Draw a rectangular bracket plate with 4 corner holes, save as DXF.

    Args:
        width: Plate width (X) in mm.
        height: Plate height (Y) in mm.
        hole_diameter: Diameter of each of the 4 holes in mm.
        hole_margin: Distance from each plate edge to the hole centers, mm.
            Must leave the holes fully inside the plate.
        output_path: Where to write the .dxf file (parent dirs are created).

    Returns:
        Dict with path, size_bytes, entity_count, dimension_count, units,
        dxf_version, hole_centers, and the echoed parameters.
    """
    w = _positive("width", width)
    h = _positive("height", height)
    hole_d = _positive("hole_diameter", hole_diameter)
    margin = _positive("hole_margin", hole_margin)
    if margin - hole_d / 2 <= 0:
        raise ValueError("hole_margin too small: holes break out of the plate edge")
    if 2 * margin >= min(w, h):
        raise ValueError("hole_margin too large for this plate size")

    doc = _new_doc()
    msp = doc.modelspace()

    x0, y0, x1, y1 = -w / 2, -h / 2, w / 2, h / 2
    msp.add_lwpolyline(
        [(x0, y0), (x1, y0), (x1, y1), (x0, y1)],
        close=True,
        dxfattribs={"layer": "0-CONTOUR"},
    )

    centers = [
        (x0 + margin, y0 + margin),
        (x1 - margin, y0 + margin),
        (x1 - margin, y1 - margin),
        (x0 + margin, y1 - margin),
    ]
    for cx, cy in centers:
        msp.add_circle((cx, cy), hole_d / 2, dxfattribs={"layer": "0-CONTOUR"})
        ext = hole_d / 2 + 3
        _centerline(msp, (cx - ext, cy), (cx + ext, cy))
        _centerline(msp, (cx, cy - ext), (cx, cy + ext))

    _centerline(msp, (x0 - 5, 0), (x1 + 5, 0))
    _centerline(msp, (0, y0 - 5), (0, y1 + 5))

    msp.add_linear_dim(
        base=(x0, y0 - 12), p1=(x0, y0), p2=(x1, y0),
        dimstyle="MOGRID", dxfattribs={"layer": "0-DIM"},
    ).render()
    msp.add_linear_dim(
        base=(x1 + 12, y0), p1=(x1, y0), p2=(x1, y1),
        angle=90, dimstyle="MOGRID", dxfattribs={"layer": "0-DIM"},
    ).render()
    # Hole spacing dimensions (center to center)
    msp.add_linear_dim(
        base=(x0 + margin, y1 + 12),
        p1=(x0 + margin, y1 - margin), p2=(x1 - margin, y1 - margin),
        dimstyle="MOGRID", dxfattribs={"layer": "0-DIM"},
    ).render()

    _note(msp, f"4x Ø{hole_d:g}", (x0, y0 - 24))
    _note(msp, "支架板 BRACKET PLATE", (x0, y0 - 34))

    result = _save(doc, output_path)
    result["hole_centers"] = [[cx, cy] for cx, cy in centers]
    result["parameters"] = {
        "width": w,
        "height": h,
        "hole_diameter": hole_d,
        "hole_margin": margin,
    }
    return result


def check_drawing(path: str) -> dict[str, Any]:
    """Inspect a DXF file and return a structured check report.

    Args:
        path: Path to an existing .dxf file.

    Returns:
        Dict with: path, dxf_version, units ($INSUNITS code), layers (names
        present in the layer table), entity_count, entities_by_type,
        entities_by_layer, dimension_count, closed_profiles (count of closed
        LWPOLYLINE/POLYLINE contours), audit_errors (ezdxf audit error count),
        and issues (human-readable problems found, empty if clean).
    """
    full = os.path.abspath(os.path.expanduser(path))
    if not os.path.isfile(full):
        raise ValueError(f"file not found: {full}")

    doc = ezdxf.readfile(full)
    msp = doc.modelspace()
    entities = list(msp)

    by_type = Counter(e.dxftype() for e in entities)
    by_layer = Counter(e.dxf.layer for e in entities)
    closed = sum(
        1
        for e in entities
        if e.dxftype() in ("LWPOLYLINE", "POLYLINE") and e.is_closed
    )
    auditor = doc.audit()
    insunits = doc.header.get("$INSUNITS", 0)

    issues: list[str] = []
    if insunits != 4:
        issues.append(f"$INSUNITS is {insunits}, expected 4 (millimeters)")
    if by_type.get("DIMENSION", 0) == 0:
        issues.append("no DIMENSION entities: drawing is not dimensioned")
    standard = {name for name, *_ in LAYERS}
    stray = sorted(set(by_layer) - standard - {"0"})
    if stray:
        issues.append(f"entities on non-standard layers: {', '.join(stray)}")
    if by_layer.get("0"):
        issues.append(f"{by_layer['0']} entities left on layer 0")
    if auditor.errors:
        issues.append(f"ezdxf audit reports {len(auditor.errors)} errors")

    return {
        "path": full,
        "size_bytes": os.path.getsize(full),
        "dxf_version": doc.dxfversion,
        "units_insunits": insunits,
        "layers": sorted(layer.dxf.name for layer in doc.layers),
        "entity_count": len(entities),
        "entities_by_type": dict(sorted(by_type.items())),
        "entities_by_layer": dict(sorted(by_layer.items())),
        "dimension_count": by_type.get("DIMENSION", 0),
        "closed_profiles": closed,
        "audit_errors": len(auditor.errors),
        "issues": issues,
    }


# Register tools (plain functions stay directly callable for tests/scripts)
for _fn in (draw_flange, draw_stepped_shaft, draw_bracket_plate, check_drawing):
    mcp.tool()(_fn)


def main() -> None:
    mcp.run()  # stdio transport


if __name__ == "__main__":
    main()
