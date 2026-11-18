"""Control-flow graph intermediate representation.

The IR is deliberately renderer-agnostic: every backend (DOT, Mermaid, SVG)
consumes the same ``CFG`` object.  Keeping this layer small and stable is what
lets new output formats be added without touching the analysis code.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class NodeKind(str, Enum):
    """Semantic role of a node.

    The set maps onto ISO 5807 / GB 1526 flowchart symbols:

    =========  =====================
    ENTRY      terminator (stadium)
    EXIT       terminator (stadium)
    PROCESS    process (rectangle)
    DECISION   decision (diamond)
    LOOP       loop condition (diamond, back edge)
    SWITCH     multi-way branch (diamond)
    CASE       case selector (small diamond / bar)
    IO         input / output (parallelogram)
    MERGE      junction, carries no text
    LABEL      ``goto`` target
    =========  =====================
    """

    ENTRY = "entry"
    EXIT = "exit"
    PROCESS = "process"
    DECISION = "decision"
    LOOP = "loop"
    SWITCH = "switch"
    CASE = "case"
    IO = "io"
    MERGE = "merge"
    LABEL = "label"


class EdgeKind(str, Enum):
    """Why an edge exists.  Renderers use this to pick line style and colour."""

    NORMAL = "normal"
    TRUE = "true"
    FALSE = "false"
    BACK = "back"                 # loop back edge
    BREAK = "break"
    CONTINUE = "continue"
    GOTO = "goto"
    FALLTHROUGH = "fallthrough"   # switch case without break
    CASE = "case"


@dataclass
class Node:
    """A single node of the control-flow graph."""

    id: int
    kind: NodeKind
    label: str = ""
    start_line: int = 0
    end_line: int = 0
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def span(self) -> tuple[int, int]:
        return (self.start_line, self.end_line)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "kind": self.kind.value,
            "label": self.label,
            "start_line": self.start_line,
            "end_line": self.end_line,
        }


@dataclass
class Edge:
    """A directed transition between two nodes."""

    src: int
    dst: int
    label: str | None = None
    kind: EdgeKind = EdgeKind.NORMAL

    def to_dict(self) -> dict[str, Any]:
        return {
            "src": self.src,
            "dst": self.dst,
            "label": self.label,
            "kind": self.kind.value,
        }


@dataclass
class CFG:
    """Control-flow graph of a single function."""

    name: str
    nodes: list[Node] = field(default_factory=list)
    edges: list[Edge] = field(default_factory=list)
    source_file: str = ""
    start_line: int = 0
    end_line: int = 0

    # -- construction -----------------------------------------------------
    def add_node(
        self,
        kind: NodeKind,
        label: str = "",
        start_line: int = 0,
        end_line: int = 0,
        **meta: Any,
    ) -> Node:
        node = Node(
            id=len(self.nodes),
            kind=kind,
            label=label,
            start_line=start_line,
            end_line=end_line,
            meta=dict(meta),
        )
        self.nodes.append(node)
        return node

    def add_edge(
        self,
        src: int,
        dst: int,
        label: str | None = None,
        kind: EdgeKind = EdgeKind.NORMAL,
    ) -> Edge:
        edge = Edge(src=src, dst=dst, label=label, kind=kind)
        self.edges.append(edge)
        return edge

    # -- access -----------------------------------------------------------
    def node(self, node_id: int) -> Node:
        return self.nodes[node_id]

    @property
    def entry(self) -> Node:
        return self.nodes[0]

    def successors(self, node_id: int) -> list[Edge]:
        return [e for e in self.edges if e.src == node_id]

    def predecessors(self, node_id: int) -> list[Edge]:
        return [e for e in self.edges if e.dst == node_id]

    def unreachable_nodes(self) -> list[Node]:
        """Nodes with no incoming edge, excluding the entry node.

        Used by ``--check`` to flag dead code, which is a common bug class in
        safety-critical control loops.
        """
        return [n for n in self.nodes if n.id != 0 and not self.predecessors(n.id)]

    def validate(self) -> list[str]:
        """Return a list of structural problems; empty means the graph is sane."""
        problems: list[str] = []
        ids = {n.id for n in self.nodes}
        if not self.nodes:
            return ["graph has no nodes"]
        if self.nodes[0].kind is not NodeKind.ENTRY:
            problems.append("node 0 is not an ENTRY node")
        for edge in self.edges:
            if edge.src not in ids:
                problems.append(f"edge references missing source node {edge.src}")
            if edge.dst not in ids:
                problems.append(f"edge references missing target node {edge.dst}")
        for node in self.nodes:
            if node.id != 0 and not self.predecessors(node.id):
                problems.append(f"node {node.id} ({node.kind.value}) is unreachable")
        if not any(n.kind is NodeKind.EXIT for n in self.nodes):
            problems.append("graph has no EXIT node")
        return problems

    def to_dict(self) -> dict[str, Any]:
        return {
            "function": self.name,
            "source_file": self.source_file,
            "start_line": self.start_line,
            "end_line": self.end_line,
            "nodes": [n.to_dict() for n in self.nodes],
            "edges": [e.to_dict() for e in self.edges],
        }

    def statistics(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for node in self.nodes:
            counts[node.kind.value] = counts.get(node.kind.value, 0) + 1
        counts["nodes"] = len(self.nodes)
        counts["edges"] = len(self.edges)
        counts["decisions"] = sum(
            1 for n in self.nodes if n.kind in (NodeKind.DECISION, NodeKind.LOOP, NodeKind.SWITCH)
        )
        return counts
