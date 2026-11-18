"""Graphviz DOT renderer.

Node shapes follow ISO 5807 / GB 1526:

===========  ==================
terminator   rounded box
process      box
decision     diamond
loop         diamond (back edge)
I/O          parallelogram
===========  ==================

Junction (``MERGE``) nodes are drawn as tiny points.  They carry no text and
exist purely so that branch merging stays structurally correct -- a diamond
without an ``else`` still needs somewhere for its false edge to land.
"""

from __future__ import annotations

from ..ir import CFG, EdgeKind, NodeKind

_SHAPE = {
    NodeKind.ENTRY: "box",
    NodeKind.EXIT: "box",
    NodeKind.PROCESS: "box",
    NodeKind.DECISION: "diamond",
    NodeKind.LOOP: "diamond",
    NodeKind.SWITCH: "diamond",
    NodeKind.CASE: "box",
    NodeKind.IO: "parallelogram",
    NodeKind.MERGE: "point",
    NodeKind.LABEL: "box",
}

_FILL = {
    NodeKind.ENTRY: "#dbeafe",
    NodeKind.EXIT: "#e5e7eb",
    NodeKind.DECISION: "#fef3c7",
    NodeKind.LOOP: "#fef3c7",
    NodeKind.SWITCH: "#dcfce7",
    NodeKind.CASE: "#dcfce7",
    NodeKind.IO: "#ede9fe",
    NodeKind.LABEL: "#f3f4f6",
}

_EDGE_STYLE = {
    EdgeKind.NORMAL: ("solid", "#374151"),
    EdgeKind.TRUE: ("solid", "#374151"),
    EdgeKind.FALSE: ("solid", "#374151"),
    EdgeKind.CASE: ("solid", "#374151"),
    EdgeKind.BACK: ("bold", "#9ca3af"),
    EdgeKind.BREAK: ("dashed", "#9ca3af"),
    EdgeKind.CONTINUE: ("dashed", "#9ca3af"),
    EdgeKind.FALLTHROUGH: ("dotted", "#9ca3af"),
    EdgeKind.GOTO: ("dotted", "#6b7280"),
}


def _esc(text: str) -> str:
    """Escape for a DOT double-quoted string.

    Backslashes and quotes are escaped first, then real newlines are turned
    into DOT's ``\\n`` line-break escape *afterwards* -- doing it the other way
    round would double-escape the escape.
    """
    return (
        text.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
    )


def _wrap(text: str, width: int) -> str:
    """Hard-wrap a label so diamonds do not become absurdly wide."""
    if len(text) <= width:
        return text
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
    # break any single token longer than the width
    folded: list[str] = []
    for line in lines:
        while len(line) > width:
            folded.append(line[:width])
            line = line[width:]
        folded.append(line)
    return "\n".join(folded)


# Diff highlighting: a matched node that changed gets a warm border, an added
# one a green border, and a decision whose branches moved a blue one.  The fill
# is replaced as well so the colours read at a glance in a black-and-white
# printout of a review packet.
_HIGHLIGHT = {
    "added": ("#dcfce7", "#15803d"),
    "removed": ("#fee2e2", "#b91c1c"),
    "changed": ("#fde68a", "#b45309"),
    "flow": ("#dbeafe", "#1d4ed8"),
}


def _node_attrs(node, wrap: int, highlight: str | None = None) -> str:
    shape = _SHAPE.get(node.kind, "box")
    attrs = [f'shape={shape}']

    if node.kind is NodeKind.MERGE:
        attrs += [
            "width=0.12",
            "height=0.12",
            'color="#4b5563"',
            'fillcolor="#4b5563"',
            "style=filled",
        ]
        return ", ".join(attrs)

    label_width = wrap // 2 if shape == "diamond" else wrap
    label = _wrap(node.label, label_width) if node.label else ""
    attrs.append(f'label="{_esc(label)}"')

    fill = _FILL.get(node.kind)
    if highlight and highlight in _HIGHLIGHT:
        fill, stroke = _HIGHLIGHT[highlight]
        attrs += ["style=filled", f'fillcolor="{fill}"', f'color="{stroke}"', "penwidth=2.2"]
    elif fill:
        style = "filled"
        if node.kind in (NodeKind.ENTRY, NodeKind.EXIT):
            style = "rounded,filled"
        if node.kind is NodeKind.LABEL:
            style = "rounded,dashed,filled"
        attrs += [f'style="{style}"', f'fillcolor="{fill}"']

    if node.start_line:
        span = f"line {node.start_line}"
        if node.end_line and node.end_line != node.start_line:
            span += f"-{node.end_line}"
        attrs.append(f'tooltip="{span}"')

    return ", ".join(attrs)


def _edge_attrs(edge) -> str:
    style, color = _EDGE_STYLE.get(edge.kind, ("solid", "#374151"))
    attrs = [f'style={style}', f'color="{color}"']

    # A CASE node already shows the selector value in its own box, so repeating
    # it on the incoming edge is redundant -- and Graphviz parks those labels
    # far away from the line they belong to.
    label = edge.label
    if edge.kind is EdgeKind.CASE:
        label = None

    if label:
        if edge.kind is EdgeKind.BACK:
            # Back-edge labels drift into empty space when drawn as midpoint
            # labels; anchoring them at the tail keeps them next to the source.
            attrs.insert(0, f'taillabel=" {_esc(label)} "')
        else:
            attrs.insert(0, f'label=" {_esc(label)} "')
    return ", ".join(attrs)


def render_dot(
    cfg: CFG,
    title: str | None = None,
    wrap: int = 46,
    splines: str = "polyline",
    highlight: dict[str, list[int]] | None = None,
) -> str:
    """Render the CFG as Graphviz DOT source.

    ``highlight`` maps a status (``added`` / ``changed`` / ``flow``) to node
    ids that should stand out; the diff view is the only caller.
    """
    graph_name = _esc(title or cfg.name or "cfg")
    marks: dict[int, str] = {}
    for status, ids in (highlight or {}).items():
        if status in _HIGHLIGHT:
            for node_id in ids:
                marks[node_id] = status

    lines = [
        f'digraph "{graph_name}" {{',
        '  graph [rankdir=TB,',
        f'         splines={splines},',
        '         nodesep=0.45, ranksep=0.55,',
        '         pad=0.3, margin=0.1,',
        '         bgcolor="white"];',
        '  node  [fontname="Helvetica", fontsize=10, penwidth=1.1,',
        '         margin="0.12,0.06"];',
        '  edge  [fontname="Helvetica", fontsize=9, arrowsize=0.7, penwidth=1.0];',
        "",
    ]

    for node in cfg.nodes:
        lines.append(f'  n{node.id} [{_node_attrs(node, wrap, marks.get(node.id))}];')

    lines.append("")
    for edge in cfg.edges:
        lines.append(f'  n{edge.src} -> n{edge.dst} [{_edge_attrs(edge)}];')

    lines.append("}")
    return "\n".join(lines) + "\n"


# Where the installers put `dot` without touching PATH.  On Windows the
# installer's "add to PATH" box is easy to miss, and a user who did install
# Graphviz should not be told it is missing.
_DOT_CANDIDATES = (
    r"%ProgramFiles%\Graphviz\bin\dot.exe",
    r"%ProgramFiles(x86)%\Graphviz\bin\dot.exe",
    r"%LOCALAPPDATA%\Programs\Graphviz\bin\dot.exe",
    "/opt/homebrew/bin/dot",
    "/usr/local/bin/dot",
    "/usr/bin/dot",
)


def _find_dot() -> str | None:
    """Locate the Graphviz binary, on PATH or in a default install location."""
    import os
    import shutil

    found = shutil.which("dot")
    if found:
        return found
    for pattern in _DOT_CANDIDATES:
        path = os.path.expandvars(pattern)
        if "%" in path:          # the variable is unset; expandvars left it
            continue
        if os.path.isfile(path):
            return path
    return None


def dot_to_svg(source: str) -> str:
    """Run Graphviz over DOT source.

    Raises :class:`RuntimeError` with install instructions when Graphviz is
    missing, rather than silently producing nothing.
    """
    import subprocess

    dot_binary = _find_dot()
    if dot_binary is None:
        raise RuntimeError(
            "Graphviz 'dot' was not found. Install it and retry:\n"
            "  winget install --id Graphviz.Graphviz -e\n"
            "  choco install graphviz\n"
            "  apt install graphviz\n"
            "No Graphviz? `-F html --inline-mermaid` draws the same graph in a\n"
            "self-contained page with Mermaid bundled, and `-F dot` / `-F mermaid`\n"
            "emit source for other tools."
        )

    result = subprocess.run(
        [dot_binary, "-Tsvg"],
        input=source.encode("utf-8"),
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"dot failed: {result.stderr.decode('utf-8', 'replace')}")
    return result.stdout.decode("utf-8")


def render_svg(
    cfg: CFG,
    title: str | None = None,
    wrap: int = 46,
    splines: str = "polyline",
    highlight: dict[str, list[int]] | None = None,
) -> str:
    """Render to SVG by shelling out to the ``dot`` binary."""
    return dot_to_svg(render_dot(cfg, title=title, wrap=wrap, splines=splines, highlight=highlight))
