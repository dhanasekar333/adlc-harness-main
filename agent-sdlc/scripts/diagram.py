#!/usr/bin/env python3
"""Plan flow diagram: check the Mermaid source and render it as an inline SVG for the decision brief.

Mermaid is the source of truth (docs/<KEY>/plan-diagram.md). The SVG is rendered from the same nodes and edges
by this script, so the brief and the markdown always show the same flow. Standard library only.

Supported Mermaid subset (anything else is a check error, so nothing is silently dropped):
  flowchart TD|TB|BT|LR|RL      (or `graph`)
  A[Rectangle]   B(Rounded)   C([Stadium])   D{Decision}
  A --> B   A -->|label| B   A -- label --> B   A --> B --> C   %% comment
Grounding: every node label must share a word (4+ letters, compared by first 5 letters) with plan.md, so the diagram cannot invent steps.

Usage:
  diagram.py --key K check            validate docs/K/plan-diagram.md (exit 1 on error)
  diagram.py --key K svg              write docs/K/plan-diagram.svg (exit 1 on error)
Palette (standard project colours, shared with the brief): fill #EEF4FF, stroke #3B5BDB, text #1F2937, decision fill #FFF4E5.
"""
from __future__ import annotations

import argparse
import html
import re
import sys
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sdlc_common import docs_path, emit, load_config  # noqa: E402

MAX_NODES = 40
HEADER = re.compile(r"^(flowchart|graph)\s+(TD|TB|BT|LR|RL)?\s*$", re.I)
NODE = re.compile(r"""^(\w+)\s*(?:\(\[(.*?)\]\)|\(\((.*?)\)\)|\[(.*?)\]|\((.*?)\)|\{(.*?)\})?$""")
FENCE = re.compile(r"```mermaid\s*\n(.*?)```", re.S)
WORD = re.compile(r"[A-Za-z]{4,}")
COLOURS = {"fill": "#EEF4FF", "stroke": "#3B5BDB", "text": "#1F2937", "decision": "#FFF4E5"}


def extract(md: str):
    m = FENCE.search(md)
    return m.group(1) if m else None


def parse(src: str) -> dict:
    """Return {direction, nodes: {id: {label, shape}}, order: [ids], edges: [(a, b, label)], errors: []}."""
    out = {"direction": "TD", "nodes": {}, "order": [], "edges": [], "errors": []}
    lines = [l.strip() for l in src.splitlines()]
    lines = [l for l in lines if l and not l.startswith("%%")]
    if not lines:
        out["errors"].append("diagram is empty")
        return out
    h = HEADER.match(lines[0])
    if not h:
        out["errors"].append("first line must be `flowchart TD` (or LR), got: " + lines[0][:60])
        return out
    out["direction"] = (h.group(2) or "TD").upper()
    for line in lines[1:]:
        line = re.sub(r"--\s+([^|>\-]+?)\s+-->", r"-->|\1|", line)  # `-- label -->` form
        parts = line.split("-->")
        prev = None
        for i, part in enumerate(parts):
            label = None
            if i > 0:
                m = re.match(r"\s*\|([^|]*)\|\s*(.*)$", part)
                if m:
                    label, part = m.group(1).strip(), m.group(2)
            node = NODE.match(part.strip())
            if not node:
                out["errors"].append(f"cannot read node '{part.strip()[:40]}' in line: {line[:60]}")
                prev = None
                continue
            nid = node.group(1)
            text = next((g for g in node.groups()[1:] if g is not None), None)
            if node.group(2) is not None:
                shape = "stadium"
            elif node.group(3) is not None or node.group(5) is not None:
                shape = "round"
            elif node.group(6) is not None:
                shape = "decision"
            else:
                shape = "rect"
            if text is not None:
                label_text = text.strip().strip('"')
                if nid in out["nodes"] and out["nodes"][nid]["label"] != label_text:
                    out["errors"].append(f"node {nid} defined twice with different labels")
                out["nodes"][nid] = {"label": label_text or nid, "shape": shape}
            elif nid not in out["nodes"]:
                out["nodes"][nid] = {"label": nid, "shape": "rect"}
            if nid not in out["order"]:
                out["order"].append(nid)
            if prev is not None:
                out["edges"].append((prev, nid, label))
            prev = nid
    if not out["edges"]:
        out["errors"].append("diagram has no edges (a flow needs at least one --> between steps)")
    if len(out["nodes"]) > MAX_NODES:
        out["errors"].append(f"too many nodes ({len(out['nodes'])} > {MAX_NODES}); split the plan into sub-flows")
    return out


def check(md: str, plan_text: str = "") -> dict:
    src = extract(md)
    if src is None:
        return {"ok": False, "errors": ["plan-diagram.md has no ```mermaid block"], "nodes": 0, "edges": 0}
    g = parse(src)
    errors = list(g["errors"])
    if plan_text and not g["errors"]:
        plan_stems = {w.lower()[:5] for w in WORD.findall(plan_text)}  # stems: "matches" matches "match"
        for nid in g["order"]:
            words = {w.lower()[:5] for w in WORD.findall(g["nodes"][nid]["label"])}
            if words and not (words & plan_stems):
                errors.append(f"node '{g['nodes'][nid]['label']}' does not match any word in plan.md (ungrounded step)")
    return {"ok": not errors, "errors": errors, "nodes": len(g["nodes"]), "edges": len(g["edges"])}


def _layers(g: dict) -> dict:
    """Longest-path layering. Back edges (cycles, e.g. a review loop) are ignored for layering and drawn dashed."""
    succ = {n: [] for n in g["order"]}
    for a, b, _ in g["edges"]:
        succ[a].append(b)
    state, back = {}, set()

    def dfs(u):
        state[u] = 1
        for v in succ[u]:
            if state.get(v) == 1:
                back.add((u, v))
            elif v not in state:
                dfs(v)
        state[u] = 2

    for n in g["order"]:
        if n not in state:
            dfs(n)
    level = {n: 0 for n in g["order"]}
    for _ in range(len(g["order"]) + 1):
        changed = False
        for a, b, _ in g["edges"]:
            if (a, b) in back:
                continue
            if level[b] < level[a] + 1:
                level[b], changed = level[a] + 1, True
        if not changed:
            break
    return {"level": level, "back": back}


def to_svg(g: dict) -> str:
    lay = _layers(g)
    horiz = g["direction"] in ("LR", "RL")
    flip = g["direction"] in ("BT", "RL")
    box_h, gap_layer, gap_in = 44, 70, 28
    boxes = {}
    for nid in g["order"]:
        meta = g["nodes"][nid]
        lines = textwrap.wrap(meta["label"], 26) or [nid]
        w = min(260, max(110, 8 * max(len(x) for x in lines) + 36))
        h = max(box_h, 18 * len(lines) + 18)
        if meta["shape"] == "decision":
            w, h = w + 30, h + 22
        boxes[nid] = {"w": w, "h": h, "lines": lines, "shape": meta["shape"]}
    layer_w = max(b["w"] for b in boxes.values())
    layer_h = max(b["h"] for b in boxes.values())
    by_level = {}
    for nid in g["order"]:
        by_level.setdefault(lay["level"][nid], []).append(nid)
    # position each node: along the layer axis (level) and across it (offset)
    cross_total = 0
    across = {}
    for lv in sorted(by_level):
        ids = by_level[lv]
        size = lambda nid: boxes[nid]["h"] if horiz else boxes[nid]["w"]  # noqa: E731
        span = sum(size(n) for n in ids) + gap_in * (len(ids) - 1)
        cross_total = max(cross_total, span)
        offset = 0
        for nid in ids:
            across[nid] = offset + size(nid) / 2
            offset += size(nid) + gap_in
    depth = max(by_level) + 1
    if horiz:
        W = 40 + depth * layer_w + (depth - 1) * gap_layer
        H = 40 + cross_total
    else:
        W = 40 + cross_total
        H = 40 + depth * layer_h + (depth - 1) * gap_layer

    def boundary(nid, other):
        # Stop the arrow at the box edge (diamonds: at the vertex line), so the arrowhead is visible.
        (cx, cy), (ox, oy) = centre(nid), centre(other)
        dx, dy = ox - cx, oy - cy
        if dx == 0 and dy == 0:
            return cx, cy
        b = boxes[nid]
        hw, hh = b['w'] / 2, b['h'] / 2
        if b['shape'] == 'decision':
            k = abs(dx) / hw + abs(dy) / hh
        else:
            k = max(abs(dx) / hw, abs(dy) / hh)
        t = 1 / k
        return cx + t * dx, cy + t * dy

    def centre(nid):
        lv = lay["level"][nid]
        if horiz:
            x = 20 + lv * (layer_w + gap_layer) + layer_w / 2
            y = 20 + across[nid]
            return (W - x if flip else x), y
        y = 20 + lv * (layer_h + gap_layer) + layer_h / 2
        x = 20 + across[nid]
        return x, (H - y if flip else y)

    c = COLOURS
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Plan flow diagram" '
             f'viewBox="0 0 {W:.0f} {H:.0f}" width="100%" style="max-width:{W:.0f}px;height:auto">',
             "<title>Plan flow diagram</title>",
             '<defs><marker id="arrow" viewBox="0 0 10 10" refX="10" refY="5" markerUnits="userSpaceOnUse" markerWidth="10" markerHeight="10" orient="auto">'
             f'<path d="M0,0 L10,5 L0,10 z" fill="{c["stroke"]}"/></marker></defs>']
    for a, b, label in g["edges"]:
        (x1, y1), (x2, y2) = boundary(a, b), boundary(b, a)
        dash = ' stroke-dasharray="6 4"' if (a, b) in lay["back"] else ""
        parts.append(f'<line data-edge="{html.escape(a)}-{html.escape(b)}" x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                     f'stroke="{c["stroke"]}" stroke-width="1.6"{dash} marker-end="url(#arrow)"/>')
        if label:
            parts.append(f'<text x="{(x1 + x2) / 2 + 6:.1f}" y="{(y1 + y2) / 2 - 4:.1f}" font-size="12" fill="{c["text"]}" '
                         f'font-family="system-ui,sans-serif">{html.escape(label)}</text>')
    for nid in g["order"]:
        b = boxes[nid]
        x, y = centre(nid)
        w, h = b["w"], b["h"]
        fill = c["decision"] if b["shape"] == "decision" else c["fill"]
        if b["shape"] == "decision":
            pts = f"{x:.1f},{y - h / 2:.1f} {x + w / 2:.1f},{y:.1f} {x:.1f},{y + h / 2:.1f} {x - w / 2:.1f},{y:.1f}"
            shape = f'<polygon points="{pts}" fill="{fill}" stroke="{c["stroke"]}" stroke-width="1.6"/>'
        else:
            rx = 22 if b["shape"] == "stadium" else 10 if b["shape"] == "round" else 4
            shape = (f'<rect x="{x - w / 2:.1f}" y="{y - h / 2:.1f}" width="{w}" height="{h}" rx="{rx}" '
                     f'fill="{fill}" stroke="{c["stroke"]}" stroke-width="1.6"/>')
        first_y = y - (len(b["lines"]) - 1) * 9 + 4.5
        texts = "".join(f'<tspan x="{x:.1f}" dy="{0 if i == 0 else 18}">{html.escape(t)}</tspan>'
                        for i, t in enumerate(b["lines"]))
        parts.append(f'<g data-node="{html.escape(nid)}">{shape}<text x="{x:.1f}" y="{first_y:.1f}" text-anchor="middle" '
                     f'font-size="13" fill="{c["text"]}" font-family="system-ui,sans-serif">{texts}</text></g>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True)
    ap.add_argument("action", choices=["check", "svg"])
    ns = ap.parse_args(argv)
    cfg = load_config()
    d = docs_path(cfg, ns.key)
    md_path = d / "plan-diagram.md"
    if not md_path.is_file():
        emit({"ok": False, "errors": [f"{md_path.name} not found"]})
        return 1
    md = md_path.read_text(encoding="utf-8")
    plan = (d / "plan.md").read_text(encoding="utf-8") if (d / "plan.md").is_file() else ""
    res = check(md, plan)
    if ns.action == "check" or not res["ok"]:
        emit(res)
        return 0 if res["ok"] else 1
    svg = to_svg(parse(extract(md)))
    (d / "plan-diagram.svg").write_text(svg, encoding="utf-8", newline="\n")
    emit({"ok": True, "file": "plan-diagram.svg", "nodes": res["nodes"], "edges": res["edges"]})
    return 0


if __name__ == "__main__":
    sys.exit(main())
