# MoGrid CAD Skills

![MCP Compatible](https://img.shields.io/badge/MCP-Compatible-blue) ![Agensi Live](https://img.shields.io/badge/Agensi-5_Skills_Live-purple) ![License](https://img.shields.io/badge/License-MIT-lightgrey)

> 让机械工程师用自然语言驱动 AI Agent 完成 AutoCAD 绘图、DXF 生成、参数化零件与图纸检查——把工程意图变成可制造的 CAD 文件。
>
> **30 秒开始：** 克隆本仓库 → 把 `skills/` 复制到你的 Agent 技能目录（见 Install）→ 直接说：“生成法兰盘 DXF，外径120、内径60、厚12，6个M8孔在100分度圆均布，并检查标注遗漏。”

给 AI 编程 Agent 的工程制图与 CAD 自动化技能包 — 开源免费，MoGrid 出品。

**Agent skills for engineering drawing and CAD automation.** MoGrid CAD Skills teaches AI coding agents (Claude Code, Codex, Cursor, Antigravity, and any tool that reads `SKILL.md` files) how to produce correct, checkable 2D engineering drawings: AutoCAD command workflows, DXF generation with Python/ezdxf, parametric common parts, and drawing self-checks.

Generic skill collections teach agents to code. This pack teaches them to *draw* — dimension chains that close, holes that stay symmetric, layers and lineweights that survive plotting, and Chinese text that does not turn into `???` on open.

## Skills

| Skill | What it does | Trigger examples |
|---|---|---|
| [`autocad-drawing`](skills/autocad-drawing/SKILL.md) | AutoCAD drawing discipline: fixed drawing order, core command set, exact-dimension input, layer standard, DWG save versions | "Draw this plate in AutoCAD", "write an AutoCAD script (.scr)" |
| [`dxf-generation`](skills/dxf-generation/SKILL.md) | Generate DXF files with Python + ezdxf: units, layers, linetypes, dimension styles, CJK big-font setup, output validation | "Generate a DXF of…", "export this part as DXF" |
| [`parametric-parts`](skills/parametric-parts/SKILL.md) | Parametric recipes for flange plates, stepped shafts, bracket plates, and simplified gears: parameter tables, drawing steps, geometry checks | "Draw a flange, OD 160, 6 holes", "stepped shaft drawing" |
| [`drawing-check`](skills/drawing-check/SKILL.md) | Pre-delivery drawing self-check: dimension completeness, layers/lineweights, title block, scale, plot setup, report format | "Check this drawing", "is this DWG ready to submit?" |

Every skill ships with YAML frontmatter (`name` / `description` with trigger conditions), concrete steps, a **Do not** list of known failure modes, and acceptance criteria the agent must verify before claiming the drawing is done.

## Also on Agensi — 5 skills live

Prefer one-click install? Five MoGrid skills are live on [Agensi](https://agensi.io) (search “MoGrid”):

- **MoGrid Parametric Parts** — flanges & stepped shafts: https://agensi.io/skills/mogrid-parametric-parts-flanges-stepped-shafts
- **MoGrid DXF Generation** — correct 2D DXF with Python/ezdxf: https://agensi.io/skills/mogrid-dxf-generation-correct-2d-dxf-with-python-ezdxf
- **MoGrid AutoCAD Drawing**, **MoGrid Drawing Check**, and **MoGrid Remote Agent** — search “MoGrid” on Agensi.

Same free core as this repo; Agensi is just another install channel.

## 30-second example

**You:** “Draw a flange plate: OD 120 mm, bore Ø60, thickness 12, 6× M8 holes on PCD 100. Export DXF and check for missing dimensions.”

**Agent (parametric-parts + dxf-generation + drawing-check):** generates the DXF, then reports hole count/diameter/PCD and inner/outer dimension completeness, and flags what still needs your confirmation (material, tolerance grade, surface finish) before manufacturing release.

**You:** “Thickness 16, holes M10, regenerate.” — parameters update, everything else stays put.

## Install

Clone the repo, then copy the `skills/` folders into your agent's skills directory:

```bash
git clone https://github.com/zihew806-hue/mogrid-cad-skills.git
cd mogrid-cad-skills
```

**Claude Code** (project-level or user-level):

```bash
mkdir -p .claude/skills && cp -r skills/* .claude/skills/
# or, for all projects:
mkdir -p ~/.claude/skills && cp -r skills/* ~/.claude/skills/
```

**Codex** (project-level or user-level):

```bash
mkdir -p .codex/skills && cp -r skills/* .codex/skills/
# or, for all projects:
mkdir -p ~/.codex/skills && cp -r skills/* ~/.codex/skills/
```

**Cursor**: copy the skill folders into `.cursor/skills/` in your project (or `~/.cursor/skills/` for user-level). If your Cursor version uses rules instead, point a rule at the relevant `SKILL.md` — the files are plain Markdown with frontmatter and work as context either way.

**Antigravity / other agents**: place the `skills/` folders wherever your tool loads agent skills or instruction files from; no build step, no dependencies.

Then just ask, for example: *"Use the parametric-parts skill to draw a flange plate: OD 160 mm, bore Ø60, 6× Ø14 holes on PCD 130, thickness 16. Generate the DXF."*

## MCP Server — the execution hand

Skills are the instruction manual （说明书）; the bundled
**[MoGrid CAD MCP server](mcp-server/README.md)** is the execution hand
（执行手）. Instead of writing ezdxf code from scratch, your agent calls
tools directly:

- `draw_flange` — flange plate DXF from OD / bore / PCD / hole parameters
- `draw_stepped_shaft` — stepped shaft DXF from `[diameter, length]` segments
- `draw_bracket_plate` — 4-hole bracket plate DXF
- `check_drawing` — layers, entity/dimension counts, closed profiles, audit

Same drawing standard as the skills (R2010, mm, standard layers, CJK-safe
text), 100% local. Install and Claude Code / Codex / Cursor config:
[mcp-server/README.md](mcp-server/README.md).

## Part of the MoGrid family

MoGrid builds small, single-purpose, local-first tools that are free and unlimited:

- **MoGrid TableGrab** — extract tables, lists, and card layouts from any webpage to Markdown / TSV / CSV / XLSX.
- **MoGrid ChatGrab** — export ChatGPT / Claude / Gemini conversations to Markdown / TXT / JSON.
- **MoGrid CAD Skills** (this repo) — engineering-drawing skills for AI coding agents.

Same rules across the family: free core, no account, no backend, your data stays on your machine.

## Pro vertical packs (coming soon)

The free pack covers general 2D mechanical drawing. Planned Pro packs go vertical:

- **Sheet metal** — bend allowance, flat patterns, bend tables
- **Mold & die** — ejector layouts, cooling channels, standard components
- **Architectural plans** — wall/door/window standards, room schedules
- **BIM family parameters** — parametric family tables and type catalogs

Star/watch this repo to get notified when the first Pro pack ships.

## FAQ

**I don't write scripts. Can I use this?** Yes — describe sizes and requirements in natural language; the agent picks the skill/MCP tool. You verify parameters and the drawing-check report.

**Can drawing-check replace professional review / GB sign-off?** No. It is a pre-delivery self-check for common omissions and consistency issues. Formal release still needs an engineer.

**Repo vs Agensi — what's the difference?** Same capability base. This repo is Skills + CAD MCP for local agents; Agensi is the one-click install channel.

**Unsupported part or CAD version issue?** Open an issue with reproduction parameters (desensitized) and your CAD/agent versions.

## License

MIT © 2026 MoGrid Kit. See [LICENSE](LICENSE). Use it in commercial projects, fork it, ship drawings made with it — no attribution required in the drawings themselves, a link back is appreciated.
