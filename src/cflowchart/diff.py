"""Compare two versions of the same function as control-flow graphs.

Why this exists
---------------
A textual diff answers "what characters changed".  A reviewer of control
software needs the other question: *did the branch structure change?*  A
threshold edit (``0.5f`` -> ``0.4f``) and a silently dropped protection
condition look equally small in a normal diff, yet they are not equally
dangerous.

So the comparison happens on the CFG, not on the text:

1. nodes are aligned by statement text (LCS over the node sequence), which
   survives line shifts and unrelated edits elsewhere in the function;
2. every aligned node then has its *outgoing branches* compared -- edge kind,
   edge label and target statement -- with junction nodes treated as
   transparent, so a diamond whose false edge gains one extra hop does not
   look like a structural change;
3. the result separates three kinds of change that a reviewer must not
   conflate: text changed, structure changed, statements added or removed.
"""

from __future__ import annotations

import difflib
from dataclasses import dataclass, field
from typing import Any

from .ir import CFG, Node, NodeKind

#: Node kinds that exist only so that the graph is well formed.  They carry no
#: text, so showing them in a diff would be pure noise.
JUNCTION = NodeKind.MERGE

#: Kinds that decide where control goes.  Adding or removing one of these is a
#: structural change even when the surrounding statements are untouched.
BRANCHING = {
    NodeKind.DECISION,
    NodeKind.LOOP,
    NodeKind.SWITCH,
    NodeKind.CASE,
    NodeKind.LABEL,
}

SAME = "same"
ADDED = "added"
REMOVED = "removed"
CHANGED = "changed"   # same kind, different statement text
FLOW = "flow"         # same statement, different outgoing branches


def _norm(text: str) -> str:
    return " ".join(text.split())


def _key(node: Node) -> tuple[str, str]:
    """Identity used for alignment: what the statement *is*, not where it sits."""
    return (node.kind.value, _norm(node.label))


def _content_nodes(cfg: CFG) -> list[Node]:
    return [n for n in cfg.nodes if n.kind is not JUNCTION]


def _targets(cfg: CFG, node: Node) -> list[tuple[str, str, tuple[str, str]]]:
    """Content targets reachable in one step as ``(kind, label, key)``.

    Junction nodes are walked through rather than reported: a diamond whose
    false edge lands on a merge point and then on ``exit`` has the same target
    as one that lands on ``exit`` directly.  Without this flattening, inserting
    a single statement anywhere would mark every upstream decision as changed.
    """
    found: set[tuple[str, str, tuple[str, str]]] = set()
    seen_merges: set[int] = set()
    queue = list(cfg.successors(node.id))
    budget = 64  # guard against pathological graphs and merge cycles
    while queue and budget > 0:
        budget -= 1
        edge = queue.pop(0)
        target = cfg.nodes[edge.dst]
        if target.kind is JUNCTION:
            if edge.dst in seen_merges:
                continue
            seen_merges.add(edge.dst)
            queue.extend(cfg.successors(edge.dst))
            continue
        found.add((edge.kind.value, edge.label or "", _key(target)))
    return sorted(found)


def _key_map(cfg: CFG) -> dict[tuple[str, str], list[int]]:
    index: dict[tuple[str, str], list[int]] = {}
    for node in cfg.nodes:
        if node.kind is not JUNCTION:
            index.setdefault(_key(node), []).append(node.id)
    return index


def _reaches(cfg: CFG, start_keys: set[tuple[str, str]], goal: tuple[str, str]) -> bool:
    """True when ``goal`` is reachable from any node whose key is in ``start_keys``."""
    index = _key_map(cfg)
    seen: set[int] = set()
    queue: list[int] = [
        node_id for key in start_keys for node_id in index.get(key, [])
    ]
    budget = 512
    while queue and budget > 0:
        budget -= 1
        node_id = queue.pop(0)
        if node_id in seen:
            continue
        seen.add(node_id)
        if _key(cfg.nodes[node_id]) == goal:
            return True
        queue.extend(edge.dst for edge in cfg.successors(node_id))
    return False


def _branches_moved(old: CFG, old_node: Node, new: CFG, new_node: Node) -> bool:
    """Did control actually leave this node somewhere else?

    A node with a single successor has no branch to disagree about: control
    falls through, and which statement comes next is decided by insertion and
    deletion -- both of which are reported on their own.  Comparing that target
    would flag "the next line down" as a branch change on every edit.

    Real branch points are compared per edge role (``true`` / ``false`` /
    ``case 3``), and a target that moved is tolerated in two cases, because in
    both the change is already visible elsewhere in the report:

    * the old target no longer exists (a statement was deleted), or the new one
      did not exist (a statement was inserted);
    * the old target is still reachable downstream from the new one, which is
      what an insertion *on* that branch looks like.

    What is left is the case a reviewer must not miss: two statements that both
    exist, with the branch now going to the other one.
    """
    old_targets = _targets(old, old_node)
    if len(old_targets) <= 1 and len(_targets(new, new_node)) <= 1:
        old_role = {(kind, label) for kind, label, _ in old_targets}
        new_role = {(kind, label) for kind, label, _ in _targets(new, new_node)}
        return old_role != new_role

    old_roles: dict[tuple[str, str], set[tuple[str, str]]] = {}
    for kind, label, key in old_targets:
        old_roles.setdefault((kind, label), set()).add(key)
    new_roles: dict[tuple[str, str], set[tuple[str, str]]] = {}
    for kind, label, key in _targets(new, new_node):
        new_roles.setdefault((kind, label), set()).add(key)

    if set(old_roles) != set(new_roles):
        return True

    old_existing = set(_key_map(old))
    new_existing = set(_key_map(new))

    for role, old_keys in old_roles.items():
        new_keys = new_roles[role]
        for old_key in old_keys:
            if old_key not in new_existing or old_key in new_keys:
                continue
            if _reaches(new, new_keys, old_key):
                continue
            return True
        for new_key in new_keys:
            if new_key not in old_existing or new_key in old_keys:
                continue
            if _reaches(old, old_keys, new_key):
                continue
            return True
    return False


@dataclass
class NodeChange:
    """One entry of the diff: a node kept, added, removed or modified."""

    status: str
    old: Node | None = None
    new: Node | None = None
    reasons: tuple[str, ...] = ()

    @property
    def node(self) -> Node:
        # Added nodes only exist on the new side, removed ones only on the old.
        return self.new if self.new is not None else self.old  # type: ignore[return-value]

    @property
    def kind(self) -> NodeKind:
        return self.node.kind

    @property
    def is_structural(self) -> bool:
        if self.status == FLOW:
            return True
        if self.status in (ADDED, REMOVED):
            return self.kind in BRANCHING
        return False

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "kind": self.kind.value,
            "reasons": list(self.reasons),
            "old_line": self.old.start_line if self.old else None,
            "new_line": self.new.start_line if self.new else None,
            "old_label": self.old.label if self.old else None,
            "new_label": self.new.label if self.new else None,
        }


@dataclass
class DiffResult:
    old: CFG
    new: CFG
    changes: list[NodeChange] = field(default_factory=list)

    # -- summary ----------------------------------------------------------
    def counts(self) -> dict[str, int]:
        tally = {SAME: 0, ADDED: 0, REMOVED: 0, CHANGED: 0, FLOW: 0}
        for change in self.changes:
            tally[change.status] = tally.get(change.status, 0) + 1
        return tally

    @property
    def changed(self) -> bool:
        return any(c.status != SAME for c in self.changes)

    @property
    def structure_changed(self) -> bool:
        """True when control flow moved, not merely when text did."""
        if self.old.statistics().get("decisions", 0) != self.new.statistics().get("decisions", 0):
            return True
        return any(c.is_structural for c in self.changes)

    def highlight(self) -> dict[str, list[int]]:
        """Node ids of the *new* graph grouped by status, for the renderers."""
        buckets: dict[str, list[int]] = {ADDED: [], CHANGED: [], FLOW: []}
        for change in self.changes:
            if change.new is not None and change.status in buckets:
                buckets[change.status].append(change.new.id)
        return buckets

    def removed_nodes(self) -> list[Node]:
        return [c.old for c in self.changes if c.status == REMOVED and c.old is not None]

    def to_dict(self) -> dict[str, Any]:
        return {
            "function": self.new.name,
            "old": {
                "source_file": self.old.source_file,
                "lines": [self.old.start_line, self.old.end_line],
                "stats": self.old.statistics(),
            },
            "new": {
                "source_file": self.new.source_file,
                "lines": [self.new.start_line, self.new.end_line],
                "stats": self.new.statistics(),
            },
            "summary": self.counts(),
            "changed": self.changed,
            "structure_changed": self.structure_changed,
            "changes": [c.to_dict() for c in self.changes],
        }


def _pair(
    old: CFG,
    old_node: Node,
    new: CFG,
    new_node: Node,
) -> NodeChange:
    reasons: list[str] = []
    if old_node.kind is not new_node.kind or _norm(old_node.label) != _norm(new_node.label):
        reasons.append("label")
    if _branches_moved(old, old_node, new, new_node):
        reasons.append("flow")

    if not reasons:
        return NodeChange(SAME, old_node, new_node)
    status = FLOW if reasons == ["flow"] else CHANGED
    return NodeChange(status, old_node, new_node, tuple(reasons))


def _similarity(left: Node, right: Node) -> float:
    return difflib.SequenceMatcher(
        None, _norm(left.label), _norm(right.label), autojunk=False
    ).ratio()


def _pair_threshold(node: Node) -> float:
    """How similar two statements must be to count as "this became that".

    Conditions get a stricter bar than ordinary statements.  Short conditions
    share a lot of syntax -- ``ilimit > 30.0f`` and ``vout > 52.0f`` agree on
    ``>) 3`` and ``.0f`` and score 0.54 -- so the loose bar pairs a *dropped*
    protection branch with an *unrelated new* one and reports it as a text
    edit.  That is the one mistake this report exists to prevent: the graph
    shape is identical, and only the pairing hides that a branch was swapped.
    A genuinely retuned threshold keeps almost every character (0.92 and up),
    so it still pairs.
    """
    return 0.7 if node.kind in BRANCHING else 0.5


def _pair_block(
    old: CFG,
    new: CFG,
    old_seq: list[Node],
    new_seq: list[Node],
    i1: int,
    i2: int,
    j1: int,
    j2: int,
) -> list[NodeChange]:
    """Align a replaced block by label similarity, strongest pairs first.

    ``difflib`` reports ``duty = f(v);`` -> ``duty = f(v) + ff(t);`` as one
    delete plus one insert.  Pairing them into a single "changed" line is the
    whole point of a review: the reviewer wants to see *what the statement
    became*, not two lines that each look new.  Pairing is restricted to equal
    node kinds -- matching a decision against a process statement would invent
    a relationship that is not there.
    """
    candidates: list[tuple[float, int, int]] = []
    for i in range(i1, i2):
        for j in range(j1, j2):
            if old_seq[i].kind is not new_seq[j].kind:
                continue
            score = _similarity(old_seq[i], new_seq[j])
            if score >= _pair_threshold(old_seq[i]):
                candidates.append((score, i, j))
    candidates.sort(key=lambda item: (-item[0], item[1], item[2]))

    used_old: set[int] = set()
    used_new: set[int] = set()
    pairs: list[tuple[int, int]] = []
    for _, i, j in candidates:
        if i in used_old or j in used_new:
            continue
        used_old.add(i)
        used_new.add(j)
        pairs.append((i, j))

    # Report in source order so the reader can follow the function top to
    # bottom; a similarity-ranked order would scramble it.
    block = [
        _pair(old, old_seq[i], new, new_seq[j])
        for i, j in sorted(pairs)
    ]
    block.extend(NodeChange(REMOVED, old_seq[i]) for i in range(i1, i2) if i not in used_old)
    block.extend(NodeChange(ADDED, None, new_seq[j]) for j in range(j1, j2) if j not in used_new)
    # Order by where the entry lands in the new file, so the reader still
    # walks the function top to bottom inside a rewritten block.
    block.sort(
        key=lambda c: (
            (c.new.start_line if c.new is not None else c.old.start_line if c.old else 0),
            1 if c.status == ADDED else 0,
        )
    )
    return block


def diff_cfgs(old: CFG, new: CFG) -> DiffResult:
    """Align two control-flow graphs of the same function."""
    old_seq = _content_nodes(old)
    new_seq = _content_nodes(new)

    matcher = difflib.SequenceMatcher(
        a=[_key(n) for n in old_seq],
        b=[_key(n) for n in new_seq],
        autojunk=False,
    )

    changes: list[NodeChange] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            changes.extend(
                _pair(old, old_seq[i1 + k], new, new_seq[j1 + k])
                for k in range(i2 - i1)
            )
        elif tag == "delete":
            changes.extend(NodeChange(REMOVED, n) for n in old_seq[i1:i2])
        elif tag == "insert":
            changes.extend(NodeChange(ADDED, None, n) for n in new_seq[j1:j2])
        else:
            changes.extend(
                _pair_block(
                    old, new, old_seq, new_seq, i1, i2, j1, j2
                )
            )

    return DiffResult(old=old, new=new, changes=changes)


# -- text report ---------------------------------------------------------

_MARK = {ADDED: "+", REMOVED: "-", CHANGED: "~", FLOW: "~"}


def _plural(count: int, noun: str) -> str:
    if count == 1:
        return f"1 {noun}"
    suffix = "es" if noun.endswith(("ch", "sh", "s", "x")) else "s"
    return f"{count} {noun}{suffix}"


def _lines(node: Node | None) -> str:
    if node is None or not node.start_line:
        return "-"
    if node.end_line and node.end_line != node.start_line:
        return f"L{node.start_line}-{node.end_line}"
    return f"L{node.start_line}"


def render_diff_text(result: DiffResult, context: bool = True) -> str:
    """Unified-diff-shaped report, meant for terminals and CI logs."""
    old, new = result.old, result.new
    tally = result.counts()
    old_stats, new_stats = old.statistics(), new.statistics()

    out: list[str] = [
        f"--- {old.source_file or '<old>'}  {old.name}  "
        f"({_plural(old_stats.get('nodes', 0), 'node')}, "
        f"{_plural(old_stats.get('decisions', 0), 'branch')})",
        f"+++ {new.source_file or '<new>'}  {new.name}  "
        f"({_plural(new_stats.get('nodes', 0), 'node')}, "
        f"{_plural(new_stats.get('decisions', 0), 'branch')})",
    ]

    if not result.changed:
        out.append("identical control flow: no statements or branches differ")
        return "\n".join(out) + "\n"

    out.append(
        f"summary: +{tally[ADDED]} -{tally[REMOVED]} "
        f"~{tally[CHANGED] + tally[FLOW]} "
        f"({tally[CHANGED]} text, {tally[FLOW]} branch) "
        f"| nodes {old_stats.get('nodes', 0)} -> {new_stats.get('nodes', 0)} "
        f"| branches {old_stats.get('decisions', 0)} -> {new_stats.get('decisions', 0)}"
    )
    out.append(
        "control flow: CHANGED" if result.structure_changed
        else "control flow: unchanged (only statement text moved)"
    )
    out.append("")

    if not context:
        return "\n".join(out) + "\n"

    rows = [c for c in result.changes if c.status != SAME]
    old_width = max([len(_lines(c.old)) for c in rows] + [3])
    new_width = max([len(_lines(c.new)) for c in rows] + [3])
    kind_width = max([len(c.kind.value) for c in rows] + [4])

    out.append(
        f"  {'old':<{old_width}}  {'new':<{new_width}}  "
        f"{'kind':<{kind_width}}  change"
    )
    for change in rows:
        mark = _MARK.get(change.status, " ")
        label = change.node.label or f"<{change.kind.value}>"
        label = " ".join(label.split())
        note = ""
        if change.status == FLOW:
            note = "  [branch structure changed]"
        elif change.status == CHANGED:
            old_label = " ".join((change.old.label if change.old else "").split())
            note = f"  (was: {old_label})"
        elif change.status == REMOVED:
            note = "  [removed]"
        elif change.status == ADDED:
            note = "  [added]"
        out.append(
            f"{mark} {_lines(change.old):<{old_width}}  {_lines(change.new):<{new_width}}  "
            f"{change.kind.value:<{kind_width}}  {label}{note}"
        )

    return "\n".join(out) + "\n"
