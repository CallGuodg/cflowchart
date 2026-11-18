"""Mermaid renderer.

Mermaid output is the low-friction path: paste it into Markdown, Confluence,
Feishu or a GitLab wiki and it renders without installing anything.
"""

from __future__ import annotations

from ..ir import CFG, EdgeKind, NodeKind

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


def render_mermaid(cfg: CFG, title: str | None = None, wrap: int = 46, style: bool = True) -> str:
    """Render the CFG as a Mermaid ``flowchart`` definition."""
    direction = "TD"
    lines = [f"flowchart {direction}"]

    for node in cfg.nodes:
        lines.append(_node_decl(node, wrap))

    lines.append("")
    for edge in cfg.edges:
        arrow = "-.->" if edge.kind in _DASHED else "-->"
        if edge.label:
            lines.append(f'    n{edge.src} {arrow}|"{_escape(edge.label)}"| n{edge.dst}')
        else:
            lines.append(f"    n{edge.src} {arrow} n{edge.dst}")

    if style:
        lines.append("")
        lines.append("    classDef entry fill:#dbeafe,stroke:#374151,stroke-width:1px")
        lines.append("    classDef exitn fill:#e5e7eb,stroke:#374151,stroke-width:1px")
        lines.append("    classDef proc fill:#ffffff,stroke:#374151,stroke-width:1px")
        lines.append("    classDef dec fill:#fef3c7,stroke:#b45309,stroke-width:1px")
        lines.append("    classDef sw fill:#dcfce7,stroke:#15803d,stroke-width:1px")
        lines.append("    classDef io fill:#ede9fe,stroke:#6d28d9,stroke-width:1px")

        buckets: dict[str, list[str]] = {}
        for node in cfg.nodes:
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

    if title:
        lines.insert(0, f"---\ntitle: {title}\n---")

    return "\n".join(lines) + "\n"


_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>
  html, body {{ margin: 0; padding: 0; background: #fbfbfd; }}
  body {{ font-family: -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif; }}
  header {{ padding: 14px 22px; border-bottom: 1px solid #e5e7eb; background: #fff;
            display: flex; align-items: baseline; gap: 12px; }}
  header h1 {{ font-size: 15px; margin: 0; font-weight: 600; color: #111827; }}
  header span {{ font-size: 12px; color: #6b7280; }}
  #canvas {{ padding: 24px; overflow: auto; text-align: center; }}
  .hint {{ color: #9ca3af; font-size: 12px; padding: 40px; }}
</style>
</head>
<body>
<header>
  <h1>{title}</h1>
  <span>{stats}</span>
</header>
<div id="canvas"><div class="mermaid">
{diagram}
</div></div>
<script type="module">
  import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.esm.min.mjs';
  mermaid.initialize({{ startOnLoad: true, theme: 'neutral',
    flowchart: {{ curve: 'linear', nodeSpacing: 40, rankSpacing: 45 }} }});
</script>
<noscript><div class="hint">Enable JavaScript to render the diagram.</div></noscript>
</body>
</html>
"""


def render_html(cfg: CFG, title: str | None = None, wrap: int = 46) -> str:
    """Render a standalone HTML page that draws the diagram with Mermaid.js."""
    stats = cfg.statistics()
    summary = (
        f"{stats.get('nodes', 0)} nodes · {stats.get('edges', 0)} edges · "
        f"{stats.get('decisions', 0)} branches"
    )
    diagram = render_mermaid(cfg, wrap=wrap, style=True)
    return _HTML_TEMPLATE.format(
        title=title or cfg.name or "control flow",
        stats=summary,
        diagram=diagram,
    )
