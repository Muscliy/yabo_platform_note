#!/usr/bin/env python3
"""Generate the three yabo strategy/indicator process diagrams."""
from __future__ import annotations

import html
import sys
from pathlib import Path

OUT = Path("/Users/leehu/Code/yabo/yabo_platform_note/diagram-design")

PAPER = "#f7f8fa"
PAPER_2 = "#eef1f5"
LANE_TINT = "#f3f4f6"
INK = "#1f2933"
MUTED = "#52606d"
SOFT = "#67707c"
ACCENT = "#0b5ed7"
RULE = "rgba(31,41,51,0.12)"
RULE_SOLID = "#cbd2d9"

CHIP_COLORS = {
    "LS": "#5f7350",
    "DB": "#4e6b8a",
    "TB": "#8f6528",
}
CHIP_LABELS = {
    "LS": "清单 / 分配",
    "DB": "指标数据",
    "TB": "期间指标",
}

LABEL_W = 132
STEP_W = 172
NODE_W = 148
NODE_H = 92
LANE_H = 116
HEADER_H = 44
RIGHT_PAD = 32
LEGEND_H = 96


def esc(value: str) -> str:
    return html.escape(str(value), quote=True)


def text(x, y, value, cls, anchor="middle", extra=""):
    return (
        f'<text x="{x:g}" y="{y:g}" class="{cls}" '
        f'text-anchor="{anchor}"{extra}>{esc(value)}</text>'
    )


def render_chip(x, y, code):
    return (
        f'<rect x="{x:g}" y="{y:g}" width="16" height="8" rx="2" '
        f'fill="{CHIP_COLORS[code]}"/>'
        + text(x + 8, y + 5.5, code, "t-chip")
    )


def render_node(node, geom):
    x = geom["node_x"][node["step"]]
    y = geom["node_y"][node["lane"]]
    cx = x + NODE_W / 2
    focal = bool(node.get("focal"))
    source = bool(node.get("source"))

    if source:
        fill, stroke, sw = PAPER_2, INK, 1.0
        dash = ' stroke-dasharray="5,4"'
        title_cls = "t-node t-node-source"
        role_fill, role_cls = "#e2e6ea", "t-role t-role-source"
    elif focal:
        fill, stroke, sw = "#eef4ff", ACCENT, 1.4
        dash = ""
        title_cls = "t-node t-node-focal"
        role_fill, role_cls = "#dbe7fb", "t-role t-role-focal"
    else:
        fill, stroke, sw = "#ffffff", INK, 1.0
        dash = ""
        title_cls = "t-node"
        role_fill, role_cls = "#e6e9ed", "t-role"

    parts = [
        f'<rect x="{x:g}" y="{y:g}" width="{NODE_W}" height="{NODE_H}" rx="6" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{dash}/>',
        f'<rect x="{x + 8:g}" y="{y + 8:g}" width="28" height="12" rx="2" '
        f'fill="{role_fill}"/>',
        text(x + 22, y + 17, node["key"], role_cls),
        text(cx, y + 34, node["title"], title_cls),
    ]
    for i, line in enumerate(node.get("sub", [])[:2]):
        parts.append(text(cx, y + 52 + i * 14, line, "t-sub"))
    parts.append(text(cx, y + 76, node["tool"], "t-tool"))
    if node.get("cin"):
        parts.append(render_chip(x + 8, y + 82, node["cin"]))
    if node.get("cout"):
        parts.append(render_chip(x + NODE_W - 24, y + 82, node["cout"]))
    return "<g>\n        " + "\n        ".join(parts) + "\n      </g>"


def render_arrow(arrow, geom, nodes, prefix):
    src = nodes[arrow["from"]]
    dst = nodes[arrow["to"]]
    sx = geom["node_x"][src["step"]] + NODE_W
    sy = geom["node_y"][src["lane"]] + NODE_H / 2

    if src["lane"] == dst["lane"]:
        dx = geom["node_x"][dst["step"]]
        path = f"M {sx:g},{sy:g} H {dx:g}"
    else:
        dcx = geom["node_x"][dst["step"]] + NODE_W / 2
        if dst["lane"] > src["lane"]:
            dtop = geom["node_y"][dst["lane"]]
            path = (
                f"M {sx:g},{sy:g} H {dcx - 8:g} "
                f"Q {dcx:g},{sy:g} {dcx:g},{sy + 8:g} V {dtop:g}"
            )
        else:
            dbot = geom["node_y"][dst["lane"]] + NODE_H
            path = (
                f"M {sx:g},{sy:g} H {dcx - 8:g} "
                f"Q {dcx:g},{sy:g} {dcx:g},{sy - 8:g} V {dbot:g}"
            )

    style = arrow["style"]
    if style == "accent":
        stroke, width, marker = ACCENT, 1.4, f"{prefix}-arrow-accent"
        dash = ""
    elif style == "trigger":
        stroke, width, marker = MUTED, 1.0, f"{prefix}-arrow"
        dash = ' stroke-dasharray="4,3"'
    else:
        stroke, width, marker = MUTED, 1.0, f"{prefix}-arrow"
        dash = ""

    return (
        f'<path d="{path}" fill="none" stroke="{stroke}" '
        f'stroke-width="{width}"{dash} marker-end="url(#{marker})"/>'
    )


def render_legend(spec, geom, prefix):
    vw = geom["vw"]
    top = geom["legend_top"]
    row1, row2, row3 = top + 22, top + 52, top + 80

    out = [
        f'<line x1="0" y1="{top:g}" x2="{vw:g}" y2="{top:g}" '
        f'stroke="{INK}" stroke-opacity="0.12" stroke-width="0.8"/>',
        text(136, row1 + 1, "步骤", "t-legend-strong", "start"),
    ]

    x = 190
    for j, label in enumerate(spec["steps"]):
        focal = j == spec["focal_step"]
        fill = ACCENT if focal else INK
        out.append(
            f'<rect x="{x:g}" y="{row1 - 11:g}" width="24" height="16" rx="8" '
            f'fill="{fill}" fill-opacity="{0.20 if focal else 0.12}"/>'
        )
        out.append(
            text(x + 12, row1 + 1, f"{j + 1:02d}",
                 "t-stepnum t-stepnum-focal" if focal else "t-stepnum")
        )
        out.append(
            text(x + 30, row1 + 1, label,
                 "t-legend t-legend-accent" if focal else "t-legend", "start")
        )
        x += 84

    out.append(text(136, row2 + 1, "数据类型", "t-legend-strong", "start"))
    x = 220
    for code in spec["chips"]:
        out.append(render_chip(x, row2 - 8, code))
        out.append(text(x + 22, row2 + 1, CHIP_LABELS[code], "t-legend", "start"))
        x += 124

    out.append(text(136, row3 + 1, "流向", "t-legend-strong", "start"))
    x = 190
    for style, label in spec["flow_legend"]:
        if style == "accent":
            stroke, width, dash, marker = ACCENT, 1.4, "", f"{prefix}-arrow-accent"
        elif style == "trigger":
            stroke, width, dash, marker = MUTED, 1.0, ' stroke-dasharray="4,3"', f"{prefix}-arrow"
        else:
            stroke, width, dash, marker = MUTED, 1.0, "", f"{prefix}-arrow"
        out.append(
            f'<line x1="{x:g}" y1="{row3 - 4:g}" x2="{x + 32:g}" y2="{row3 - 4:g}" '
            f'stroke="{stroke}" stroke-width="{width}"{dash} marker-end="url(#{marker})"/>'
        )
        out.append(text(x + 40, row3 + 1, label, "t-legend", "start"))
        x += 168

    out.append(text(vw - 32, row3 + 1, "左 → 右为时间顺序", "t-note", "end"))
    return "\n      ".join(out)


def render_svg(spec):
    prefix = spec["slug"]
    n_steps = len(spec["steps"])
    n_lanes = len(spec["lanes"])
    vw = LABEL_W + n_steps * STEP_W + RIGHT_PAD
    legend_top = HEADER_H + n_lanes * LANE_H
    vh = legend_top + LEGEND_H

    cx = [LABEL_W + STEP_W / 2 + j * STEP_W for j in range(n_steps)]
    node_x = [c - NODE_W / 2 for c in cx]
    lane_top = [HEADER_H + k * LANE_H for k in range(n_lanes)]
    node_y = [t + (LANE_H - NODE_H) / 2 for t in lane_top]
    geom = {
        "vw": vw,
        "vh": vh,
        "legend_top": legend_top,
        "cx": cx,
        "node_x": node_x,
        "lane_top": lane_top,
        "node_y": node_y,
    }

    nodes = {(n["lane"], n["step"]): n for n in spec["nodes"]}

    parts = [
        f'<svg class="diagram-svg w{vw}" viewBox="0 0 {vw} {vh}" xmlns="http://www.w3.org/2000/svg" '
        f'role="img" aria-labelledby="{spec["slug"]}-title {spec["slug"]}-desc">',
        f'  <title id="{spec["slug"]}-title">{esc(spec["title"])}</title>',
        f'  <desc id="{spec["slug"]}-desc">{esc(spec["desc"])}</desc>',
        "  <defs>",
        f'    <pattern id="{prefix}-dots" width="22" height="22" patternUnits="userSpaceOnUse">',
        f'      <circle cx="11" cy="11" r="0.8" fill="{INK}" fill-opacity="0.10"/>',
        "    </pattern>",
        f'    <marker id="{prefix}-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{MUTED}"/></marker>',
        f'    <marker id="{prefix}-arrow-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{ACCENT}"/></marker>',
        "  </defs>",
        f'  <rect width="{vw}" height="{vh}" fill="{PAPER}"/>',
    ]

    for k in range(n_lanes):
        if k % 2 == 0:
            parts.append(
                f'  <rect x="{LABEL_W}" y="{lane_top[k]:g}" width="{vw - LABEL_W}" '
                f'height="{LANE_H}" fill="{LANE_TINT}"/>'
            )
    parts.append(
        f'  <rect width="{vw}" height="{vh}" fill="url(#{prefix}-dots)" opacity="0.55"/>'
    )

    for k in range(n_lanes):
        parts.append(
            f'  <line x1="0" y1="{lane_top[k]:g}" x2="{vw}" y2="{lane_top[k]:g}" '
            f'stroke="{INK}" stroke-opacity="0.12" stroke-width="0.8"/>'
        )
    parts.append(
        f'  <line x1="0" y1="{legend_top:g}" x2="{vw}" y2="{legend_top:g}" '
        f'stroke="{INK}" stroke-opacity="0.12" stroke-width="0.8"/>'
    )
    parts.append(
        f'  <line x1="{LABEL_W}" y1="{HEADER_H}" x2="{LABEL_W}" y2="{legend_top:g}" '
        f'stroke="{INK}" stroke-opacity="0.20" stroke-width="1"/>'
    )

    for j, label in enumerate(spec["steps"]):
        focal = j == spec["focal_step"]
        fill = ACCENT if focal else INK
        parts.append(
            f'  <rect x="{cx[j] - 14:g}" y="8" width="28" height="16" rx="8" '
            f'fill="{fill}" fill-opacity="{0.20 if focal else 0.12}"/>'
        )
        parts.append(
            text(cx[j], 20, f"{j + 1:02d}",
                 "t-stepnum t-stepnum-focal" if focal else "t-stepnum")
        )
        parts.append(
            text(cx[j], 38, label,
                 "t-step t-step-focal" if focal else "t-step")
        )

    for k, lane in enumerate(spec["lanes"]):
        mid = lane_top[k] + LANE_H / 2
        parts.append(text(66, mid - 2, lane["name"], "t-lane"))
        parts.append(text(66, mid + 15, lane["module"], "t-lanemod"))

    for arrow in spec["arrows"]:
        parts.append("  " + render_arrow(arrow, geom, nodes, prefix))

    for node in spec["nodes"]:
        parts.append("  " + render_node(node, geom))

    parts.append("  " + render_legend(spec, geom, prefix))
    parts.append("</svg>")
    return "\n".join(parts), vw, vh

def iso(x, y, z, ox, oy):
    return ox + x - y, oy + (x + y) / 2 - z


def fmt(value):
    return f"{value:g}"


def points_attr(points):
    return " ".join(f"{fmt(x)},{fmt(y)}" for x, y in points)


def render_exploded(spec):
    slug = spec["slug"]
    vw, vh = 1000, 640
    ox, oy = 320, 380
    W, D, T = 240, 160, 28

    def P(x, y, z):
        return iso(x, y, z, ox, oy)

    parts = sorted(spec["parts"], key=lambda part: part["z"])
    top_z = max(part["z"] for part in parts) + T

    parts_svg = [
        f'<svg class="diagram-svg w{vw}" viewBox="0 0 {vw} {vh}" xmlns="http://www.w3.org/2000/svg" '
        f'role="img" aria-labelledby="{slug}-title {slug}-desc">',
        f'  <title id="{slug}-title">{esc(spec["title"])}</title>',
        f'  <desc id="{slug}-desc">{esc(spec["desc"])}</desc>',
        "  <defs>",
        f'    <pattern id="{slug}-dots" width="22" height="22" patternUnits="userSpaceOnUse">',
        f'      <circle cx="11" cy="11" r="0.8" fill="{INK}" fill-opacity="0.10"/>',
        "    </pattern>",
        "  </defs>",
        f'  <rect width="{vw}" height="{vh}" fill="{PAPER}"/>',
        f'  <rect width="{vw}" height="{vh}" fill="url(#{slug}-dots)" opacity="0.55"/>',
    ]

    # Trace lines behind every part: through the two screen extremes of the bottom slab.
    for x, y in ((0, D), (W, 0)):
        x1, y1 = P(x, y, T)
        x2, y2 = P(x, y, top_z - T)
        parts_svg.append(
            f'  <line x1="{fmt(x1)}" y1="{fmt(y1)}" x2="{fmt(x2)}" y2="{fmt(y2)}" '
            f'stroke="{INK}" stroke-opacity="0.28" stroke-width="0.8" stroke-dasharray="4,3"/>'
        )

    for part in parts:
        z0 = part["z"]
        z1 = z0 + T
        focal = bool(part.get("focal"))
        if focal:
            top_fill, left_fill, right_fill = "#eef4ff", "#e3edfd", "#d5e3fb"
            inset_stroke = ACCENT
        else:
            top_fill, left_fill, right_fill = "#fbfbfc", "#f2f3f5", "#e6e8ec"
            inset_stroke = INK

        left = [P(W, D, z1), P(0, D, z1), P(0, D, z0), P(W, D, z0)]
        right = [P(W, 0, z1), P(W, D, z1), P(W, D, z0), P(W, 0, z0)]
        top = [P(0, 0, z1), P(W, 0, z1), P(W, D, z1), P(0, D, z1)]

        parts_svg.append(f'  <polygon points="{points_attr(left)}" fill="{left_fill}"/>')
        parts_svg.append(f'  <polygon points="{points_attr(right)}" fill="{right_fill}"/>')
        parts_svg.append(f'  <polygon points="{points_attr(top)}" fill="{top_fill}"/>')

        for ix0, iy0, ix1, iy1 in part.get("insets", []):
            inset = [P(ix0, iy0, z1), P(ix1, iy0, z1), P(ix1, iy1, z1), P(ix0, iy1, z1)]
            parts_svg.append(
                f'  <polygon points="{points_attr(inset)}" fill="#ffffff" '
                f'stroke="{inset_stroke}" stroke-opacity="0.45" stroke-width="0.7"/>'
            )

        for a, b in ((P(W, 0, z1), P(W, D, z1)), (P(W, D, z1), P(0, D, z1))):
            parts_svg.append(
                f'  <line x1="{fmt(a[0])}" y1="{fmt(a[1])}" x2="{fmt(b[0])}" y2="{fmt(b[1])}" '
                f'stroke="{INK}" stroke-opacity="0.55" stroke-width="0.8"/>'
            )

        silhouette = [
            P(0, 0, z1), P(W, 0, z1), P(W, 0, z0), P(W, D, z0),
            P(0, D, z0), P(0, D, z1), P(0, 0, z1),
        ]
        parts_svg.append(
            f'  <polygon points="{points_attr(silhouette)}" fill="none" '
            f'stroke="{INK}" stroke-width="1.2" stroke-linejoin="round"/>'
        )

    for part in sorted(parts, key=lambda part: -part["z"]):
        zmid = part["z"] + T / 2
        sx, sy = P(W, 0, zmid)
        focal = bool(part.get("focal"))
        dot = ACCENT if focal else MUTED
        leader = ACCENT if focal else MUTED
        sub_cls = "t-exp-sub t-exp-sub-focal" if focal else "t-exp-sub"
        parts_svg.append(f'  <circle cx="{fmt(sx)}" cy="{fmt(sy)}" r="2" fill="{dot}"/>')
        parts_svg.append(
            f'  <line x1="{fmt(sx + 6)}" y1="{fmt(sy)}" x2="588" y2="{fmt(sy)}" '
            f'stroke="{leader}" stroke-width="0.8" stroke-opacity="0.7"/>'
        )
        parts_svg.append(text(600, sy - 2, part["name"], "t-exp-name", "start"))
        parts_svg.append(text(600, sy + 16, part["sub"], sub_cls, "start"))

    parts_svg.append("</svg>")
    return "\n".join(parts_svg), vw, vh


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>__PAGE_TITLE__</title>
<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600&family=Geist+Mono:wght@400;500;600&family=Instrument+Serif:ital@0;1&family=Noto+Sans+SC:wght@400;500;600&family=Noto+Serif+SC:wght@400&display=swap" rel="stylesheet">
<style>
  *, *::before, *::after { box-sizing: border-box; }
  :root {
    --paper: #f7f8fa;
    --paper-2: #eef1f5;
    --ink: #1f2933;
    --muted: #52606d;
    --soft: #67707c;
    --accent: #0b5ed7;
    --rule: rgba(31, 41, 51, 0.12);
    --rule-solid: #cbd2d9;
    --font-sans: 'Geist', 'Noto Sans SC', 'PingFang SC', 'Microsoft YaHei', system-ui, sans-serif;
    --font-serif: 'Instrument Serif', 'Noto Serif SC', 'Songti SC', serif;
    --font-mono: 'Geist Mono', ui-monospace, monospace;
  }
  html { background: var(--paper); }
  body {
    margin: 0;
    background: var(--paper);
    color: var(--ink);
    font-family: var(--font-sans);
    -webkit-font-smoothing: antialiased;
    text-rendering: optimizeLegibility;
  }
  .frame { max-width: 1500px; margin: 0 auto; padding: 3rem 2rem 2.5rem; }
  .eyebrow {
    margin: 0;
    font-family: var(--font-mono);
    font-size: 0.66rem;
    font-weight: 500;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: var(--muted);
  }
  h1 {
    margin: 0.55rem 0 0;
    font-family: var(--font-serif);
    font-size: 1.75rem;
    font-weight: 400;
    letter-spacing: -0.01em;
    line-height: 1.25;
    color: var(--ink);
  }
  .lede {
    max-width: 72ch;
    margin: 1rem 0 0;
    color: var(--muted);
    font-size: 1rem;
    line-height: 1.75;
  }
  .diagram-container {
    width: 100%;
    margin-top: 2rem;
    overflow-x: auto;
    border: 1px solid var(--rule);
    border-radius: 8px;
    background: var(--paper-2);
    padding: 8px;
  }
  svg { width: 100%; min-width: __MIN_W__px; display: block; border-radius: 4px; background: var(--paper); }
  .note {
    display: flex;
    justify-content: space-between;
    gap: 1rem;
    flex-wrap: wrap;
    margin-top: 1.5rem;
    padding-top: 1rem;
    border-top: 1px solid var(--rule);
    color: var(--soft);
    font-size: 0.75rem;
    line-height: 1.6;
  }
  .mono { font-family: var(--font-mono); }
  .t-node { font-family: var(--font-sans); font-size: 12px; font-weight: 600; fill: #1f2933; }
  .t-node-focal { fill: #0b5ed7; }
  .t-node-source { fill: #52606d; }
  .t-sub { font-family: var(--font-sans); font-size: 12px; font-weight: 400; fill: #52606d; }
  .t-tool { font-family: var(--font-mono); font-size: 9px; font-weight: 400; fill: #67707c; }
  .t-role { font-family: var(--font-mono); font-size: 7px; font-weight: 600; fill: #1f2933; }
  .t-role-focal { fill: #0b5ed7; }
  .t-role-source { fill: #52606d; }
  .t-chip { font-family: var(--font-mono); font-size: 5px; font-weight: 700; fill: #ffffff; }
  .t-stepnum { font-family: var(--font-mono); font-size: 10px; font-weight: 600; fill: #1f2933; }
  .t-stepnum-focal { fill: #0b5ed7; }
  .t-step { font-family: var(--font-sans); font-size: 12px; font-weight: 600; fill: #52606d; }
  .t-step-focal { fill: #0b5ed7; }
  .t-lane { font-family: var(--font-sans); font-size: 12px; font-weight: 600; fill: #1f2933; }
  .t-lanemod { font-family: var(--font-mono); font-size: 8px; font-weight: 400; fill: #67707c; letter-spacing: 0.06em; }
  .t-legend { font-family: var(--font-sans); font-size: 12px; font-weight: 400; fill: #52606d; }
  .t-legend-strong { font-family: var(--font-sans); font-size: 12px; font-weight: 600; fill: #1f2933; }
  .t-legend-accent { fill: #0b5ed7; }
  .t-note { font-family: var(--font-sans); font-size: 10px; font-weight: 400; fill: #67707c; }
  .t-exp-name { font-family: var(--font-sans); font-size: 16px; font-weight: 600; fill: #1f2933; }
  .t-exp-sub { font-family: var(--font-sans); font-size: 12px; font-weight: 400; fill: #52606d; }
  .t-exp-sub-focal { fill: #0b5ed7; }
  @media (max-width: 640px) {
    .frame { padding: 2rem 1rem 1.75rem; }
    h1 { font-size: 1.5rem; }
    .lede { font-size: 0.95rem; }
  }
  @media print {
    .diagram-container { overflow-x: visible; border: 0; padding: 0; background: transparent; }
    svg { min-width: 0; border: 0; }
    body { background: #fff; }
  }
</style>
</head>
<body>
  <main class="frame">
    <header>
      <p class="eyebrow">__EYEBROW__</p>
      <h1>__H1__</h1>
      <p class="lede">__LEDE__</p>
    </header>
    <div class="diagram-container">
__SVG__
    </div>
    <footer class="note">
      <span>来源：<span class="mono">yabo_strategy</span> / <span class="mono">custom_hr_indicator</span> · 依据 <span class="mono">docs/ARCH.md</span> 与 <span class="mono">PRODUCT_GUIDE.md</span></span>
      <span><span class="mono">2026-10-19</span> · diagram-design</span>
    </footer>
  </main>
</body>
</html>
"""



def build_single(spec, out_dir):
    if spec.get("kind") == "exploded":
        svg, vw, vh = render_exploded(spec)
    else:
        svg, vw, vh = render_svg(spec)
    page = (
        HTML_TEMPLATE
        .replace("__PAGE_TITLE__", esc(spec["title"] + " · " + spec["eyebrow"]))
        .replace("__MIN_W__", str(vw))
        .replace("__EYEBROW__", esc(spec["eyebrow"]))
        .replace("__H1__", esc(spec["title"]))
        .replace("__LEDE__", esc(spec["lede"]))
        .replace("__SVG__", svg)
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f'{spec["slug"]}.html'
    path.write_text(page, encoding="utf-8")
    return path, vw, vh


def indent_svg(svg):
    return "\n".join("        " + line for line in svg.splitlines())


def build_page(specs, path):
    by_slug = {spec["slug"]: spec for spec in specs}
    exploded_spec = by_slug["strategy-indicator-exploded"]
    strategy_spec = by_slug["strategy-flow"]
    indicator_spec = by_slug["indicator-flow"]

    exploded_svg, ew, eh = render_exploded(exploded_spec)
    strategy_svg, sw, sh = render_svg(strategy_spec)
    indicator_svg, iw, ih = render_svg(indicator_spec)

    template_path = OUT / "_build" / "guide_template.html"
    template = template_path.read_text(encoding="utf-8")
    page = (
        template
        .replace("__EXPLODED_SVG__", indent_svg(exploded_svg))
        .replace("__STRATEGY_SVG__", indent_svg(strategy_svg))
        .replace("__INDICATOR_SVG__", indent_svg(indicator_svg))
    )
    path.write_text(page, encoding="utf-8")
    return path, [
        (exploded_spec["slug"], ew, eh),
        (strategy_spec["slug"], sw, sh),
        (indicator_spec["slug"], iw, ih),
    ]


EXPLODED = {
    "kind": "exploded",
    "slug": "strategy-indicator-exploded",
    "eyebrow": "EXPLODED AXONOMETRIC",
    "title": "三层结构：战略、指标、操作",
    "desc": "爆炸轴测图：战略层、指标层、操作层是同一个系统的三个部分，从上到下拆开；指标层是交接层。",
    "lede": "三层是同一个系统的三个部分：战略在上，指标在中，操作在下。中间层是交接层。",
    "parts": [
        {"name": "战略层", "sub": "SWOT · TOWS · 年度目标", "z": 256,
         "insets": [(28, 28, 112, 76), (128, 28, 212, 76), (28, 88, 212, 132)]},
        {"name": "指标层", "sub": "模板 · 周期 · 下发", "z": 128, "focal": True,
         "insets": [(28, 28, 76, 132), (96, 28, 144, 132), (164, 28, 212, 132)]},
        {"name": "操作层", "sub": "填报 · 评分 · 看板", "z": 0,
         "insets": [(28, 28, 76, 72), (96, 28, 144, 72), (164, 28, 212, 72),
                    (28, 88, 76, 132), (96, 88, 144, 132), (164, 88, 212, 132)]},
    ],
}


STRATEGY = {
    "slug": "strategy-flow",
    "section_id": "strategy",
    "section_eyebrow": "图 02 · YABO_STRATEGY",
    "eyebrow": "PROCESS · YABO_STRATEGY",
    "title": "战略模块：从 SWOT 到目标复盘",
    "desc": "战略目标生成公司/部门根指标；根指标填报后形成目标达成率和 12 月投影；员工年度表只读，不汇总到达成率。",
    "lede": "战略目标如何落到公司/部门根指标，再由根指标填报回到目标复盘。员工分配与评分见指标流程。",
    "lanes": [
        {"name": "战略负责人", "module": "yabo_strategy"},
        {"name": "指标管理员", "module": "custom_hr_indicator"},
    ],
    "steps": ["SWOT", "TOWS", "战略目标", "生成指标", "根指标填报", "目标复盘"],
    "focal_step": 4,
    "chips": ["LS", "DB", "TB"],
    "flow_legend": [("normal", "流程流转"), ("accent", "模块交接")],
    "nodes": [
        {"lane": 0, "step": 0, "key": "STG", "title": "SWOT 因素",
         "sub": ["S / W / O / T", "公司或个人分析"], "tool": "SWOT analysis", "cout": "LS"},
        {"lane": 0, "step": 1, "key": "STG", "title": "TOWS 战略",
         "sub": ["SO / WO / ST / WT", "增长·扭转·多元·防御"], "tool": "tows.strategy",
         "cin": "LS", "cout": "LS"},
        {"lane": 0, "step": 2, "key": "STG", "title": "战略目标",
         "sub": ["负责人 · 年度 · 模板", "公司 / 部门指标"], "tool": "yabo.strategy.goal",
         "cin": "LS", "cout": "DB"},
        {"lane": 1, "step": 3, "key": "IND", "title": "生成周期指标",
         "sub": ["12 / 4 / 1 期", "公司 / 部门根指标"], "tool": "generation wizard",
         "cin": "DB", "cout": "TB", "focal": True},
        {"lane": 1, "step": 4, "key": "IND", "title": "根指标填报",
         "sub": ["公司 / 部门指标", "实际值 → 达成率"], "tool": "company / department",
         "cin": "TB", "cout": "TB"},
        {"lane": 0, "step": 5, "key": "STG", "title": "目标复盘",
         "sub": ["12 月投影 · 达成率", "员工年度表（只读）"], "tool": "goal dashboard",
         "cin": "TB"},
    ],
    "arrows": [
        {"from": (0, 0), "to": (0, 1), "style": "normal"},
        {"from": (0, 1), "to": (0, 2), "style": "normal"},
        {"from": (0, 2), "to": (1, 3), "style": "accent"},
        {"from": (1, 3), "to": (1, 4), "style": "accent"},
        {"from": (1, 4), "to": (0, 5), "style": "normal"},
    ],
}


INDICATOR = {
    "slug": "indicator-flow",
    "section_id": "indicator",
    "section_eyebrow": "图 03 · CUSTOM_HR_INDICATOR",
    "eyebrow": "PROCESS · CUSTOM_HR_INDICATOR",
    "title": "指标模块：从模板到指标看板",
    "desc": "指标模块从战略目标接入，经模板、生成、下发、填报、自评与逐级评分，最终汇入指标看板；实际值不向上汇总。",
    "lede": "指标数据如何从模板流到员工，再经评分汇入看板。左侧虚线是来自战略模块的输入。",
    "lanes": [
        {"name": "战略模块", "module": "yabo_strategy"},
        {"name": "指标管理员", "module": "custom_hr_indicator"},
        {"name": "员工", "module": "operations"},
        {"name": "领导", "module": "operations"},
    ],
    "steps": ["战略输入", "指标模板", "生成指标", "下发分配", "实际填报", "员工自评", "逐级评分", "指标看板"],
    "focal_step": 3,
    "chips": ["LS", "DB", "TB"],
    "flow_legend": [("normal", "流程流转"), ("trigger", "模块输入 / 触发"), ("accent", "模块交接")],
    "nodes": [
        {"lane": 0, "step": 0, "key": "STG", "title": "战略目标",
         "sub": ["来源：战略模块", "负责人 · 年度 · 模板"], "tool": "yabo.strategy.goal",
         "cout": "DB", "source": True},
        {"lane": 1, "step": 1, "key": "IND", "title": "指标模板",
         "sub": ["公司 / 部门 / 岗位", "月 / 季 / 年"], "tool": "custom_hr_indicator",
         "cin": "DB", "cout": "LS"},
        {"lane": 1, "step": 2, "key": "IND", "title": "生成周期指标",
         "sub": ["12 / 4 / 1 期", "定量：三档阈值"], "tool": "generation wizard",
         "cin": "LS", "cout": "TB"},
        {"lane": 1, "step": 3, "key": "IND", "title": "分配下发",
         "sub": ["部门可再下发", "三级都可给员工"], "tool": "distribution wizard",
         "cin": "TB", "cout": "LS"},
        {"lane": 2, "step": 4, "key": "EMP", "title": "实际填报",
         "sub": ["行内录入实际值", "0 与未填分开"], "tool": "my indicators",
         "cin": "LS", "cout": "TB", "focal": True},
        {"lane": 2, "step": 5, "key": "EMP", "title": "员工自评",
         "sub": ["逐项评分 · 评语", "权重合计 100%"], "tool": "scoring dialog",
         "cin": "TB", "cout": "LS"},
        {"lane": 3, "step": 6, "key": "LDR", "title": "逐级评分",
         "sub": ["直属 → 上上级", "待办自动流转"], "tool": "todo / team",
         "cin": "LS", "cout": "LS"},
        {"lane": 1, "step": 7, "key": "IND", "title": "指标看板",
         "sub": ["五档健康 · 评分链路", "下钻 · 导出"], "tool": "cockpit",
         "cin": "LS"},
    ],
    "arrows": [
        {"from": (0, 0), "to": (1, 1), "style": "trigger"},
        {"from": (1, 1), "to": (1, 2), "style": "normal"},
        {"from": (1, 2), "to": (1, 3), "style": "normal"},
        {"from": (1, 3), "to": (2, 4), "style": "accent"},
        {"from": (2, 4), "to": (2, 5), "style": "accent"},
        {"from": (2, 5), "to": (3, 6), "style": "normal"},
        {"from": (3, 6), "to": (1, 7), "style": "normal"},
    ],
}



def validate(spec):
    if spec.get("kind") == "exploded":
        parts = spec["parts"]
        assert 2 <= len(parts) <= 5, f"parts: {len(parts)}"
        assert sum(1 for part in parts if part.get("focal")) == 1, "focal part"
        zs = [part["z"] for part in parts]
        assert len(set(zs)) == len(zs), "part z values must be unique"
        for part in parts:
            assert part.get("name") and part.get("sub")
            for inset in part.get("insets", []):
                x0, y0, x1, y1 = inset
                assert 0 <= x0 < x1 <= 240 and 0 <= y0 < y1 <= 160, inset
        return True
    seen = set()
    for node in spec["nodes"]:
        key = (node["lane"], node["step"])
        assert key not in seen, f"duplicate node {key}"
        seen.add(key)
        assert 0 <= node["lane"] < len(spec["lanes"]), key
        assert 0 <= node["step"] < len(spec["steps"]), key
        for code in (node.get("cin"), node.get("cout")):
            assert code is None or code in CHIP_COLORS, code
    focal_nodes = [n for n in spec["nodes"] if n.get("focal")]
    assert len(focal_nodes) == 1, f"focal nodes: {len(focal_nodes)}"
    assert 0 <= spec["focal_step"] < len(spec["steps"])
    for arrow in spec["arrows"]:
        assert arrow["from"] in seen, arrow
        assert arrow["to"] in seen, arrow
        assert arrow["style"] in {"normal", "accent", "trigger"}, arrow
    return True


def main():
    for spec in (EXPLODED, STRATEGY, INDICATOR):
        validate(spec)
    page, sizes = build_page((EXPLODED, STRATEGY, INDICATOR), OUT / "index.html")
    print(f"{page.name}:")
    for slug, vw, vh in sizes:
        print(f"  {slug}: {vw}x{vh}")
    if "--singles" in sys.argv:
        singles = OUT / "_build" / "singles"
        for spec in (EXPLODED, STRATEGY, INDICATOR):
            path, vw, vh = build_single(spec, singles)
            print(f"  {path.relative_to(OUT)}: {vw}x{vh}")
    else:
        print("  (单图未生成；需要时加 --singles)")
    return page


if __name__ == "__main__":
    main()