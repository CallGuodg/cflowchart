"""Renderers for the control-flow diff.

Three shapes of output, each for a different reader:

``text``    a terminal / CI log report -- the canonical list of changes.
``dot``     the *new* graph with changed nodes highlighted, plus a legend
            listing what was removed (removed nodes have no place in the new
            graph, so they cannot simply be drawn in it).
``html``    before and after side by side, which is the version a reviewer
            actually wants to look at.
"""

from __future__ import annotations

import html

from ..diff import ADDED, CHANGED, FLOW, REMOVED, DiffResult
from ..ir import Node
from .dot import dot_to_svg, render_dot
from .mermaid import (
    _CDN_BOOTSTRAP,
    _INLINE_BOOTSTRAP,
    _load_mermaid_js,
    render_mermaid,
)

_STATUS_CLASS = {ADDED: "c-add", REMOVED: "c-del", CHANGED: "c-mod", FLOW: "c-flow"}


def _clean(text: str, limit: int = 90) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else flat[: limit - 1] + "…"


def _legend_label(nodes: list[Node], limit: int = 12) -> str:
    """Graphviz HTML-like label listing removed statements."""
    rows = [
        '<tr><td align="left" balign="left"><font color="#b91c1c"><b>removed</b></font></td></tr>'
    ]
    for node in nodes[:limit]:
        line = f"L{node.start_line}" if node.start_line else "?"
        rows.append(
            '<tr><td align="left" balign="left">'
            f'<font color="#7f1d1d">{html.escape(line)}</font>  '
            f"{html.escape(_clean(node.label, 64))}"
            "</td></tr>"
        )
    if len(nodes) > limit:
        rows.append(
            f'<tr><td align="left" balign="left">{len(nodes) - limit} more…</td></tr>'
        )
    return (
        "<<table border=\"0\" cellborder=\"0\" cellspacing=\"2\" cellpadding=\"1\">"
        + "".join(rows)
        + "</table>>"
    )


def render_diff_dot(
    result: DiffResult,
    title: str | None = None,
    wrap: int = 46,
    splines: str = "polyline",
) -> str:
    """DOT of the new graph, coloured by status, with a legend for removals."""
    heading = title or f"{result.new.name} (diff)"
    dot = render_dot(
        result.new,
        title=heading,
        wrap=wrap,
        splines=splines,
        highlight=result.highlight(),
    )

    removed = result.removed_nodes()
    if not removed:
        return dot

    legend = (
        "  legend [shape=plaintext, margin=0.12,"
        f" label={_legend_label(removed)}];\n"
    )
    # The renderer closes the graph on the final line; splice the legend in
    # just before that brace rather than duplicating the whole emitter.
    head, _, tail = dot.rpartition("}")
    return f"{head}{legend}}}{tail}"


def render_diff_svg(
    result: DiffResult,
    title: str | None = None,
    wrap: int = 46,
    splines: str = "polyline",
) -> str:
    return dot_to_svg(render_diff_dot(result, title=title, wrap=wrap, splines=splines))


def render_diff_mermaid(
    result: DiffResult,
    title: str | None = None,
    wrap: int = 46,
) -> str:
    """Mermaid source of the new graph with changes highlighted.

    Removal is listed as a Mermaid comment: a removed statement has no node in
    the new graph, and dangling nodes would wreck the layout.  Use the HTML or
    text format when removals need to be visible.
    """
    text = render_mermaid(
        result.new,
        title=title,
        wrap=wrap,
        style=True,
        highlight=result.highlight(),
    )
    removed = result.removed_nodes()
    if removed:
        lines = ["", "%% removed in this change (not drawn):"]
        # A Mermaid comment is plain text: HTML entities would show up
        # literally, so the label is not escaped here.
        lines.extend(f"%%   L{n.start_line}  {_clean(n.label, 70)}" for n in removed)
        text = text.rstrip("\n") + "\n" + "\n".join(lines) + "\n"
    return text


_DIFF_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>@@TITLE@@</title>
<style>
  html, body { margin: 0; padding: 0; background: #f6f7f9; }
  body { font-family: -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif; color: #111827; }
  header { padding: 12px 20px; background: #fff; border-bottom: 1px solid #e5e7eb;
           display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }
  header h1 { font-size: 15px; margin: 0; font-weight: 600; }
  .verdict { font-size: 12px; font-weight: 600; padding: 3px 10px; border-radius: 999px; }
  .verdict.flow { background: #fee2e2; color: #991b1b; }
  .verdict.text { background: #fef3c7; color: #92400e; }
  .verdict.same { background: #dcfce7; color: #166534; }
  .meta { font-size: 12px; color: #6b7280; }
  .legend { display: flex; gap: 12px; font-size: 11.5px; color: #4b5563; margin-left: auto; }
  .legend i { display: inline-block; width: 10px; height: 10px; border-radius: 2px;
              border: 1px solid #9ca3af; margin-right: 4px; vertical-align: -1px; }
  .pane { display: grid; grid-template-columns: 1fr 1fr; gap: 1px; background: #e5e7eb; }
  .col { background: #fbfbfd; min-width: 0; }
  .col h2 { font-size: 12px; margin: 0; padding: 8px 14px; color: #4b5563;
            background: #fff; border-bottom: 1px solid #eef0f3; font-weight: 600;
            display: flex; justify-content: space-between; }
  .canvas { padding: 18px; overflow: auto; max-height: min(72vh, 760px);
            overscroll-behavior: contain; text-align: center; }
  .changes { background: #fff; border-top: 1px solid #e5e7eb; padding: 10px 16px 22px; }
  .changes h2 { font-size: 12.5px; margin: 8px 0; color: #374151; }
  table { border-collapse: collapse; font-size: 12px; width: 100%; }
  td { padding: 3px 8px; border-bottom: 1px solid #f3f4f6; vertical-align: top; }
  td.line { color: #9ca3af; font-variant-numeric: tabular-nums; white-space: nowrap; }
  td.kind { color: #6b7280; white-space: nowrap; }
  tr.c-add td.label { color: #166534; }
  tr.c-del td.label { color: #991b1b; }
  tr.c-mod td.label { color: #92400e; }
  tr.c-flow td.label { color: #1d4ed8; }
  td.label { font-family: ui-monospace, Consolas, monospace; }
  .none { color: #6b7280; font-size: 12px; }
</style>
</head>
<body>
<header>
  <h1>@@TITLE@@</h1>
  <span class="verdict @@VERDICT_CLASS@@">@@VERDICT@@</span>
  <span class="meta">@@SUMMARY@@</span>
  <span class="legend">@@LEGEND@@</span>
</header>
<div class="pane">
  <section class="col">
    <h2><span>before</span><span>@@OLD_META@@</span></h2>
    <div class="canvas"><div class="mermaid">
@@OLD_DIAGRAM@@
    </div></div>
  </section>
  <section class="col">
    <h2><span>after</span><span>@@NEW_META@@</span></h2>
    <div class="canvas"><div class="mermaid">
@@NEW_DIAGRAM@@
    </div></div>
  </section>
</div>
<section class="changes">
  <h2>changes</h2>
  @@TABLE@@
</section>
@@BOOTSTRAP@@
</body>
</html>
"""

_LEGEND = (
    '<span><i style="background:#dcfce7;border-color:#15803d"></i>added</span>'
    '<span><i style="background:#fee2e2;border-color:#b91c1c"></i>removed</span>'
    '<span><i style="background:#fde68a;border-color:#b45309"></i>text changed</span>'
    '<span><i style="background:#dbeafe;border-color:#1d4ed8"></i>branches changed</span>'
)


def _table(result: DiffResult) -> str:
    rows = [c for c in result.changes if c.status != "same"]
    if not rows:
        return '<div class="none">两个版本的控制流完全一致。</div>'

    body: list[str] = []
    for change in rows:
        cls = _STATUS_CLASS.get(change.status, "c-mod")
        old_line = f"L{change.old.start_line}" if change.old and change.old.start_line else "-"
        new_line = f"L{change.new.start_line}" if change.new and change.new.start_line else "-"
        label = html.escape(_clean(change.node.label, 120) or f"<{change.kind.value}>")
        note = ""
        if change.status == CHANGED and change.old is not None:
            note = (
                '<span style="color:#9ca3af"> ← '
                + html.escape(_clean(change.old.label, 90))
                + "</span>"
            )
        body.append(
            f'<tr class="{cls}"><td class="line">{old_line}</td>'
            f'<td class="line">{new_line}</td>'
            f'<td class="kind">{change.kind.value}</td>'
            f'<td class="label">{label}{note}</td></tr>'
        )
    return (
        '<table><tr><td class="line">old</td><td class="line">new</td>'
        '<td class="kind">kind</td><td class="kind">change</td></tr>'
        + "".join(body)
        + "</table>"
    )


def render_diff_html(
    result: DiffResult,
    title: str | None = None,
    wrap: int = 46,
    inline_mermaid: bool = False,
    mermaid_js: str | None = None,
) -> str:
    """Two diagrams side by side plus the change table."""
    old, new = result.old, result.new
    tally = result.counts()

    if not result.changed:
        verdict, verdict_class = "identical", "same"
    elif result.structure_changed:
        verdict, verdict_class = "control flow CHANGED", "flow"
    else:
        verdict, verdict_class = "text only", "text"

    summary = (
        f"+{tally[ADDED]} -{tally[REMOVED]} "
        f"~{tally[CHANGED] + tally[FLOW]} · "
        f"branches {old.statistics().get('decisions', 0)} → {new.statistics().get('decisions', 0)}"
    )

    old_meta = f"{old.statistics().get('nodes', 0)} nodes · L{old.start_line}-{old.end_line}"
    new_meta = f"{new.statistics().get('nodes', 0)} nodes · L{new.start_line}-{new.end_line}"

    removed_ids = [c.old.id for c in result.changes if c.status == REMOVED and c.old is not None]
    old_diagram = render_mermaid(old, wrap=wrap, style=True, highlight={REMOVED: removed_ids})
    new_diagram = render_mermaid(new, wrap=wrap, style=True, highlight=result.highlight())

    if inline_mermaid:
        bundle = mermaid_js if mermaid_js is not None else _load_mermaid_js()
        bootstrap = _INLINE_BOOTSTRAP.replace("@@MERMAID_JS@@", bundle)
    else:
        bootstrap = _CDN_BOOTSTRAP

    return (
        _DIFF_TEMPLATE.replace("@@TITLE@@", html.escape(title or f"{new.name} · control-flow diff"))
        .replace("@@VERDICT_CLASS@@", verdict_class)
        .replace("@@VERDICT@@", html.escape(verdict))
        .replace("@@SUMMARY@@", html.escape(summary))
        .replace("@@LEGEND@@", _LEGEND)
        .replace("@@OLD_META@@", html.escape(old_meta))
        .replace("@@NEW_META@@", html.escape(new_meta))
        .replace("@@OLD_DIAGRAM@@", old_diagram)
        .replace("@@NEW_DIAGRAM@@", new_diagram)
        .replace("@@TABLE@@", _table(result))
        .replace("@@BOOTSTRAP@@", bootstrap)
    )
