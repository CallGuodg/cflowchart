"""Mermaid renderer.

Mermaid output is the low-friction path: paste it into Markdown, Confluence,
Feishu or a GitLab wiki and it renders without installing anything.
"""

from __future__ import annotations

import html
from pathlib import Path
from typing import Sequence

from ..ir import CFG, EdgeKind, Node, NodeKind

_DASHED = {EdgeKind.BREAK, EdgeKind.CONTINUE, EdgeKind.FALLTHROUGH, EdgeKind.GOTO}


def _escape(text: str) -> str:
    return (
        text.replace('"', "#quot;")
        .replace("<", "#lt;")
        .replace(">", "#gt;")
    )


def _wrap(text: str, width: int) -> str:
    """Escape text and wrap it to ``width``, joining lines with ``<br/>``.

    Every branch must run the text through :func:`_escape`.  Mermaid parses
    labels as HTML-ish content, so a bare ``<`` (as in ``if (a < b)``) is
    interpreted as the start of a tag and blows up the whole diagram.
    """
    if len(text) <= width:
        return _escape(text)
    words = text.split(" ")
    lines: list[str] = []
    current = ""
    for word in words:
        if not current:
            current = word
        elif len(current) + 1 + len(word) <= width:
            current += " " + word
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return "<br/>".join(_escape(line) for line in lines)


def _node_decl(node, wrap: int) -> str:
    nid = f"n{node.id}"
    if node.kind is NodeKind.MERGE:
        # Mermaid rejects an empty circle (`n1(())`), but a junction needs to
        # stay visually neutral -- a middle dot is the smallest legal content.
        return f'    {nid}(("·"))'

    width = wrap // 2 if node.kind in (NodeKind.DECISION, NodeKind.LOOP, NodeKind.SWITCH) else wrap
    text = _wrap(node.label, width) if node.label else ""

    if node.kind in (NodeKind.ENTRY, NodeKind.EXIT):
        return f'    {nid}(["{text}"])'
    if node.kind in (NodeKind.DECISION, NodeKind.LOOP, NodeKind.SWITCH):
        return f'    {nid}{{"{text}"}}'
    if node.kind is NodeKind.IO:
        return f'    {nid}[/"{text}"/]'
    return f'    {nid}["{text}"]'


# Highlight classes used by the diff renderer.  Each one restates `color`
# for the same reason the ordinary classes do: a dark Mermaid theme would
# otherwise paint light text onto the pale fill.
#
# These fills are deliberately *saturated* versions of the highlight hues
# (green / red / amber / blue) while the ordinary kind palette above stays
# pale.  A switch/case node is already pale green, so an equally pale "added"
# would be invisible next to it.
_HIGHLIGHT = {
    "added": "fill:#86efac,stroke:#15803d,stroke-width:2.4px",
    "removed": "fill:#fca5a5,stroke:#b91c1c,stroke-width:2.4px",
    "changed": "fill:#fcd34d,stroke:#b45309,stroke-width:2.4px",
    "flow": "fill:#93c5fd,stroke:#1d4ed8,stroke-width:2.4px",
}

# Interface tinting: pale fills one step stronger than the ordinary kind
# palette, plus a 2px border, because a plain `proc` box is white and an
# `entry` box is already pale blue -- the tint has to be distinguishable from
# both without shouting.
#
# `both` is blue fill + green border: the same encoding the editor uses for a
# read-write parameter (blue background, green underline).
_TINT = {
    "in": "fill:#bfdbfe,stroke:#2563eb,stroke-width:2px",
    "out": "fill:#bbf7d0,stroke:#16a34a,stroke-width:2px",
    "both": "fill:#bfdbfe,stroke:#16a34a,stroke-width:2px",
}


def render_mermaid(
    cfg: CFG,
    title: str | None = None,
    wrap: int = 46,
    style: bool = True,
    highlight: dict[str, list[int]] | None = None,
    removed: Sequence[Node] | None = None,
    tint: dict[int, str] | None = None,
) -> str:
    """Render the CFG as a Mermaid ``flowchart`` definition.

    ``highlight`` marks nodes that a caller wants called out (the diff view
    uses ``added`` / ``changed`` / ``flow``); highlighted nodes lose their
    ordinary kind class so the two colours never fight over the same node.

    ``removed`` lists statements that existed in the baseline but not in this
    graph.  They cannot be coloured in place -- they are gone -- so they go
    into a dashed red cluster of their own.  A comparison that only shows what
    survived would hide exactly the change a reviewer is looking for.

    ``tint`` maps node id to ``in`` / ``out`` / ``both`` for the interface
    view.  A diff wins over a tint for the same node: the diff is about this
    edit, the tint is about the function, and mixing the two colours on one
    box produces a shade that means neither.
    """
    direction = "TD"
    lines = [f"flowchart {direction}"]

    for node in cfg.nodes:
        lines.append(_node_decl(node, wrap))

    lines.append("")
    for edge in cfg.edges:
        arrow = "-.->" if edge.kind in _DASHED else "-->"
        # The CASE node already carries the selector value in its own box, so
        # repeating it on the incoming edge just doubles every case label.
        label = None if edge.kind is EdgeKind.CASE else edge.label
        if label:
            lines.append(f'    n{edge.src} {arrow}|"{_escape(label)}"| n{edge.dst}')
        else:
            lines.append(f"    n{edge.src} {arrow} n{edge.dst}")

    # Ghost ids are prefixed so they can never collide with the live `n<id>`
    # namespace, whatever ids the new graph happens to use.
    ghosts: list[str] = []
    if removed:
        lines.append("")
        lines.append('    subgraph gone["✕ 基线版本里有、现在已删除"]')
        lines.append("        direction TB")
        for index, node in enumerate(removed):
            text = _wrap(node.label, wrap) if node.label else node.kind.value
            lines.append(f'        g{index}["✕ {text}"]')
            ghosts.append(f"g{index}")
        lines.append("    end")

    if style:
        lines.append("")
        # `color` is set explicitly on every class: the fills are pale on
        # purpose, so a dark Mermaid theme (which switches label text to #ccc)
        # must not repaint the text light-on-light and make labels disappear.
        ink = "color:#1f2937"
        lines.append(f"    classDef entry fill:#dbeafe,stroke:#374151,stroke-width:1px,{ink}")
        lines.append(f"    classDef exitn fill:#e5e7eb,stroke:#374151,stroke-width:1px,{ink}")
        lines.append(f"    classDef proc fill:#ffffff,stroke:#374151,stroke-width:1px,{ink}")
        lines.append(f"    classDef dec fill:#fef3c7,stroke:#b45309,stroke-width:1px,{ink}")
        lines.append(f"    classDef sw fill:#dcfce7,stroke:#15803d,stroke-width:1px,{ink}")
        lines.append(f"    classDef io fill:#ede9fe,stroke:#6d28d9,stroke-width:1px,{ink}")

        buckets: dict[str, list[str]] = {}
        marked: dict[int, str] = {}
        for status, ids in (highlight or {}).items():
            if status not in _HIGHLIGHT:
                continue
            for node_id in ids:
                marked[node_id] = status

        tinted: dict[str, list[str]] = {}
        for node_id, level in (tint or {}).items():
            if level in _TINT and node_id not in marked:
                tinted.setdefault(level, []).append(f"n{node_id}")
        tint_ids = {nid for ids in tinted.values() for nid in ids}

        for node in cfg.nodes:
            if node.id in marked:
                continue
            if f"n{node.id}" in tint_ids:
                continue
            css = {
                NodeKind.ENTRY: "entry",
                NodeKind.EXIT: "exitn",
                NodeKind.DECISION: "dec",
                NodeKind.LOOP: "dec",
                NodeKind.SWITCH: "sw",
                NodeKind.CASE: "sw",
                NodeKind.IO: "io",
                NodeKind.PROCESS: "proc",
            }.get(node.kind)
            if css:
                buckets.setdefault(css, []).append(f"n{node.id}")
        for css, ids in buckets.items():
            lines.append(f"    class {','.join(ids)} {css}")

        for level, ids in tinted.items():
            lines.append(f"    classDef iovar_{level} {_TINT[level]},color:#1f2937")
            lines.append(f"    class {','.join(ids)} iovar_{level}")

        for status, spec in _HIGHLIGHT.items():
            ids = [f"n{i}" for i, s in marked.items() if s == status]
            if not ids:
                continue
            lines.append(f"    classDef d{status} {spec},color:#1f2937")
            lines.append(f"    class {','.join(ids)} d{status}")

        if ghosts:
            # Dashed and red on both the boxes and the cluster: a ghost must
            # never read as part of the current flow.
            lines.append(
                "    classDef dghost fill:#fee2e2,stroke:#b91c1c,stroke-width:1.4px,"
                "stroke-dasharray:5 3,color:#7f1d1d"
            )
            lines.append(f"    class {','.join(ghosts)} dghost")
            lines.append(
                "    style gone fill:#fff5f5,stroke:#f87171,stroke-width:1px,"
                "stroke-dasharray:4 3,color:#991b1b"
            )

    if title:
        lines.insert(0, f"---\ntitle: {title}\n---")

    return "\n".join(lines) + "\n"


_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>@@TITLE@@</title>
<style>
  html, body { margin: 0; padding: 0; background: #fbfbfd; }
  body { font-family: -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif; }
  header { padding: 14px 22px; border-bottom: 1px solid #e5e7eb; background: #fff;
           display: flex; align-items: baseline; gap: 12px; }
  header h1 { font-size: 15px; margin: 0; font-weight: 600; color: #111827; }
  header span { font-size: 12px; color: #6b7280; }
  #canvas { padding: 24px; overflow: auto; text-align: center; }
  .hint { color: #9ca3af; font-size: 12px; padding: 40px; }
</style>
</head>
<body>
<header>
  <h1>@@TITLE@@</h1>
  <span>@@SUMMARY@@</span>
</header>
<div id="canvas"><div class="mermaid">
@@DIAGRAM@@
</div></div>
@@BOOTSTRAP@@
<noscript><div class="hint">Enable JavaScript to render the diagram.</div></noscript>
</body>
</html>
"""

# The template is filled by token replacement rather than str.format: the
# optional inlined Mermaid bundle is ~3.3 MB of JavaScript, and every brace in
# it would have to be doubled to survive .format().
_CDN_BOOTSTRAP = """<script type="module">
  import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.esm.min.mjs';
  mermaid.initialize({
    startOnLoad: false,
    theme: 'neutral',
    flowchart: { curve: 'linear', nodeSpacing: 40, rankSpacing: 45 }
  });
  await mermaid.run({ querySelector: '.mermaid' });
</script>"""

_INLINE_BOOTSTRAP = """<script>@@MERMAID_JS@@</script>
<script>
  mermaid.initialize({
    startOnLoad: false,
    theme: 'neutral',
    flowchart: { curve: 'linear', nodeSpacing: 40, rankSpacing: 45 }
  });
  mermaid.run({ querySelector: '.mermaid' });
</script>"""

_VENDOR_JS = Path(__file__).resolve().parent.parent / "web_assets" / "mermaid.min.js"


def mermaid_js_available() -> bool:
    """True when the Mermaid bundle is vendored locally (offline mode usable)."""
    return _VENDOR_JS.is_file()


def _load_mermaid_js() -> str:
    if not _VENDOR_JS.is_file():
        raise RuntimeError(
            "the vendored Mermaid bundle is missing: "
            f"{_VENDOR_JS}\n"
            "--inline-mermaid needs it to produce a page that works without "
            "network access.  Restore it with:\n"
            "  curl -L -o "
            f'"{_VENDOR_JS}" '
            "https://cdn.jsdelivr.net/npm/mermaid@10.9.8/dist/mermaid.min.js"
        )
    return _VENDOR_JS.read_text(encoding="utf-8")


def render_html(
    cfg: CFG,
    title: str | None = None,
    wrap: int = 46,
    inline_mermaid: bool = False,
    mermaid_js: str | None = None,
) -> str:
    """Render a standalone HTML page that draws the diagram with Mermaid.js.

    By default the page imports Mermaid from a CDN, which keeps the file small
    but leaves it blank on an air-gapped machine.  ``inline_mermaid`` embeds
    the bundle instead so the page renders with no network at all; the cost is
    a ~3.3 MB file.
    """
    stats = cfg.statistics()
    summary = (
        f"{stats.get('nodes', 0)} nodes · {stats.get('edges', 0)} edges · "
        f"{stats.get('decisions', 0)} branches"
    )
    diagram = render_mermaid(cfg, wrap=wrap, style=True)
    page_title = html.escape(title or cfg.name or "control flow")

    if inline_mermaid:
        bundle = mermaid_js if mermaid_js is not None else _load_mermaid_js()
        bootstrap = _INLINE_BOOTSTRAP.replace("@@MERMAID_JS@@", bundle)
    else:
        bootstrap = _CDN_BOOTSTRAP

    return (
        _HTML_TEMPLATE.replace("@@TITLE@@", page_title)
        .replace("@@SUMMARY@@", html.escape(summary))
        .replace("@@BOOTSTRAP@@", bootstrap)
        .replace("@@DIAGRAM@@", diagram)
    )
