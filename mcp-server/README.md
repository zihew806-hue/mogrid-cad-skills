# MoGrid CAD MCP Server

The execution hand for [MoGrid CAD Skills](../README.md): skills teach your
agent *how* to draw, this MCP server lets it *do* it — parametric DXF
generation and drawing checks, 100% local, no account, no backend.

Every drawing follows the pack standard: DXF R2010, millimeters 1:1,
standard layers (`0-CONTOUR` / `0-CENTER` / `0-HIDDEN` / `0-DIM` /
`0-TEXT` / `0-HATCH`), dashed centerlines, CJK big-font text (`gbcbig.shx`,
no `???`), rendered dimensions.

## Tools

| Tool | What it does |
|---|---|
| `draw_flange(outer_diameter, bore_diameter, bolt_circle_diameter, hole_diameter, hole_count, output_path)` | Flange plate front view: outer/bore/bolt circles, evenly spaced holes, diameter dimensions, hole callout |
| `draw_stepped_shaft(segments, output_path)` | Stepped shaft side view from `[[diameter, length], ...]` segments: closed profile, per-segment length + overall dimensions, Ø notes |
| `draw_bracket_plate(width, height, hole_diameter, hole_margin, output_path)` | Rectangular plate with 4 corner holes: closed contour, centerlines, width/height/hole-spacing dimensions |
| `check_drawing(path)` | Inspect a DXF: layers, entity counts by type/layer, dimension count, closed profiles, ezdxf audit, human-readable issues list |

All dimensions are millimeters. Invalid geometry (holes breaking out of the
plate, bore larger than the bolt circle, non-positive sizes) is rejected
with a clear error instead of producing a bad drawing.

## Install

Requires Python 3.10+.

```bash
git clone https://github.com/zihew806-hue/mogrid-cad-skills.git
cd mogrid-cad-skills/mcp-server
```

With [uv](https://docs.astral.sh/uv/) (recommended — no manual venv):

```bash
uv run --with mcp --with ezdxf python server.py
```

Or with pip:

```bash
pip install -r requirements.txt
python server.py
```

The server speaks MCP over stdio; you normally don't run it by hand — your
agent host launches it via the config below. (Compatible with both
`mcp` 1.x `FastMCP` and `mcp` 2.x `MCPServer`.)

## Connect your agent

Replace `/ABSOLUTE/PATH/TO/mogrid-cad-skills` with your clone path
(on Windows use forward slashes or escaped backslashes in JSON).

**Claude Code** — `.mcp.json` in your project (or `claude mcp add`):

```json
{
  "mcpServers": {
    "mogrid-cad": {
      "command": "uv",
      "args": ["run", "--with", "mcp", "--with", "ezdxf",
               "python", "/ABSOLUTE/PATH/TO/mogrid-cad-skills/mcp-server/server.py"]
    }
  }
}
```

**Codex** — `~/.codex/config.toml`:

```toml
[mcp_servers.mogrid-cad]
command = "uv"
args = ["run", "--with", "mcp", "--with", "ezdxf",
        "python", "/ABSOLUTE/PATH/TO/mogrid-cad-skills/mcp-server/server.py"]
```

**Cursor** — `.cursor/mcp.json` in your project:

```json
{
  "mcpServers": {
    "mogrid-cad": {
      "command": "uv",
      "args": ["run", "--with", "mcp", "--with", "ezdxf",
               "python", "/ABSOLUTE/PATH/TO/mogrid-cad-skills/mcp-server/server.py"]
    }
  }
}
```

No uv? Use your Python directly after `pip install -r requirements.txt`:
`"command": "python", "args": ["/ABSOLUTE/PATH/TO/.../mcp-server/server.py"]`.

## Example conversation

> **You:** Draw a flange plate: OD 160, bore Ø60, 6× Ø14 holes on PCD 130.
> Save it to `drawings/flange.dxf`, then check it.
>
> **Agent:** *(calls `draw_flange`, then `check_drawing`)*
> Done — `drawings/flange.dxf` (26 KB, 28 entities, 3 diameter dimensions).
> Check passed: mm units, standard layers, 0 audit errors, no issues.

> **You:** Stepped shaft, segments Ø30×40, Ø45×60, Ø30×40, to `shaft.dxf`.
>
> **Agent:** *(calls `draw_stepped_shaft`)* Total length 140 mm, closed
> profile, 4 dimensions. Saved.

Pair it with the skills in [`../skills`](../skills): the agent reads the
parametric-parts recipe, calls the matching tool, then verifies with
`check_drawing` before claiming the drawing is done.

## License

MIT © 2026 MoGrid Kit. See [../LICENSE](../LICENSE).
