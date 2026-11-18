"""Lower a function AST into a control-flow graph.

The builder is a recursive descent over statements.  Each ``build_*`` method
takes the set of predecessor node ids, wires its own nodes into the graph, and
returns the set of exit node ids.  Returning an empty list means "control never
continues past this statement" (``return``, ``break``, ``continue``, ``goto``).

Three pieces of state make the tricky cases work:

``break_stack``
    A stack of ``_BreakCtx``; ``switch`` and loops both push.  ``break`` always
    binds to the innermost entry, which is why a ``break`` inside a ``switch``
    nested in a loop correctly leaves the switch, not the loop.

``loop_stack``
    Only loops push here, so ``continue`` skips past any intervening ``switch``.

``pending_*``
    ``break`` / ``continue`` cannot be wired immediately -- the merge node they
    jump to does not exist yet.  They are recorded and resolved when the
    enclosing construct closes.  This is also what lets ``goto`` target a label
    that appears later in the function.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from tree_sitter import Node as TSNode

from .ir import CFG, EdgeKind, Node, NodeKind
from .parser import FunctionInfo, walk

#: Calls treated as input/output symbols in ISO 5807 terms.
IO_FUNCTIONS = {
    "printf", "fprintf", "sprintf", "snprintf", "puts", "putchar", "fputs",
    "scanf", "fscanf", "sscanf", "getchar", "gets", "fgets", "fwrite", "fread",
}

_MAX_LABEL = 240


def squash(text: str, limit: int | None = _MAX_LABEL) -> str:
    """Collapse whitespace and optionally truncate."""
    flat = re.sub(r"\s+", " ", text).strip()
    if limit is not None and len(flat) > limit:
        return flat[: limit - 3].rstrip() + "..."
    return flat


@dataclass
class _BreakCtx:
    """Tracks unresolved jumps for one enclosing loop or switch."""

    pending_breaks: list[int] = field(default_factory=list)
    pending_continues: list[int] = field(default_factory=list)


class CFGBuilder:
    """Builds a :class:`~cflowchart.ir.CFG` from a parsed function."""

    def __init__(self, line_offset: int = 0) -> None:
        self.cfg = CFG(name="")
        self.line_offset = line_offset
        self.break_stack: list[_BreakCtx] = []
        self.loop_stack: list[_BreakCtx] = []
        self.goto_pending: list[tuple[int, str]] = []
        self.label_nodes: dict[str, Node] = {}
        self.exit_node_id: int | None = None

    # -- public entry point ----------------------------------------------
    def build(self, func: FunctionInfo) -> CFG:
        self.cfg.name = func.name
        # Same offset arithmetic the nodes use: a snippet is parsed with filler
        # lines in front so that reported line numbers match the real file.
        self.cfg.start_line = max(func.start_line - self.line_offset, 1)
        self.cfg.end_line = max(func.end_line - self.line_offset, 1)
        body = func.node.child_by_field_name("body")

        entry = self._new(NodeKind.ENTRY, func.signature, func.node)
        exit_node = self._new(NodeKind.EXIT, "return", func.node)
        self.exit_node_id = exit_node.id

        if body is not None:
            self._prescan_labels(body)
            exits = self._build(body, [entry.id])
            for src in exits:
                self.cfg.add_edge(src, exit_node.id)
        else:
            self.cfg.add_edge(entry.id, exit_node.id)

        self._resolve_gotos()
        return self.cfg

    # -- infrastructure ---------------------------------------------------
    def _new(
        self,
        kind: NodeKind,
        label: str,
        ts_node: TSNode | None = None,
        **meta,
    ) -> Node:
        start = end = 0
        if ts_node is not None:
            start = max(ts_node.start_point[0] + 1 - self.line_offset, 1)
            end = max(ts_node.end_point[0] + 1 - self.line_offset, 1)
        return self.cfg.add_node(kind, label, start, end, **meta)

    def _link(
        self,
        preds: list[int],
        dst: int,
        label: str | None = None,
        kind: EdgeKind = EdgeKind.NORMAL,
    ) -> None:
        for src in preds:
            self.cfg.add_edge(src, dst, label, kind)

    def _merge(self, ts_node: TSNode | None = None) -> Node:
        return self._new(NodeKind.MERGE, "", ts_node)

    def _cond_text(self, node: TSNode | None) -> str:
        if node is None:
            return "true"
        if node.type == "parenthesized_expression" and len(node.named_children) == 1:
            return squash(node.named_children[0].text.decode("utf-8"))
        return squash(node.text.decode("utf-8"))

    def _children(self, node: TSNode) -> list[TSNode]:
        """Named children that carry control flow (comments excluded)."""
        return [c for c in node.named_children if c.type != "comment"]

    def _stmt_label(self, node: TSNode) -> str:
        text = squash(node.text.decode("utf-8"))
        if text.endswith(";"):
            text = text[:-1].rstrip()
        return text

    # -- label prescan ----------------------------------------------------
    def _prescan_labels(self, body: TSNode) -> None:
        """Create placeholder nodes for every label before building.

        Without this pass a backward ``goto`` could not reference a label that
        has not been visited yet, and forward gotos would duplicate nodes.
        """
        for node in walk(body):
            if node.type != "labeled_statement":
                continue
            children = node.named_children
            if not children:
                continue
            name = children[0].text.decode("utf-8")
            if name not in self.label_nodes:
                self.label_nodes[name] = self._new(NodeKind.LABEL, name, children[0])

    def _resolve_gotos(self) -> None:
        for src, name in self.goto_pending:
            target = self.label_nodes.get(name)
            if target is not None:
                self.cfg.add_edge(src, target.id, name, EdgeKind.GOTO)

    # -- dispatcher -------------------------------------------------------
    def _build(
        self,
        node: TSNode,
        preds: list[int],
        label: str | None = None,
        kind: EdgeKind = EdgeKind.NORMAL,
    ) -> list[int]:
        # A label is reachable even when fall-through has died, because a
        # `goto` elsewhere in the function may jump to it.  Every other
        # statement with no predecessor is genuinely dead code.
        if not preds and node.type != "labeled_statement":
            return []
        # Comments are named children in tree-sitter but carry no control flow.
        if node.type == "comment":
            return preds
        handler = _DISPATCH.get(node.type)
        if handler is not None:
            return handler(self, node, preds, label, kind)
        return self._build_process(node, preds, label, kind)

    def _build_sequence(
        self,
        statements: list[TSNode],
        preds: list[int],
        label: str | None = None,
        kind: EdgeKind = EdgeKind.NORMAL,
    ) -> list[int]:
        current = preds
        cur_label, cur_kind = label, kind
        for stmt in statements:
            # Keep scanning past unreachable statements so that a label further
            # down can still be picked up by an earlier goto.
            if not current and stmt.type != "labeled_statement":
                continue
            current = self._build(stmt, current, cur_label, cur_kind)
            cur_label, cur_kind = None, EdgeKind.NORMAL
        return current

    # -- statements -------------------------------------------------------
    def _build_compound(self, node, preds, label, kind):
        statements = self._children(node)
        if not statements:
            merge = self._merge(node)
            self._link(preds, merge.id, label, kind)
            return [merge.id]
        return self._build_sequence(statements, preds, label, kind)

    def _build_process(self, node, preds, label, kind):
        text = self._stmt_label(node)
        node_kind = self._classify(node, text)
        process = self._new(node_kind, text, node)
        self._link(preds, process.id, label, kind)
        return [process.id]

    def _classify(self, node: TSNode, text: str) -> NodeKind:
        if node.type == "expression_statement":
            for child in node.named_children:
                if child.type == "call_expression":
                    fn = child.child_by_field_name("function")
                    if fn is not None and fn.text.decode() in IO_FUNCTIONS:
                        return NodeKind.IO
        return NodeKind.PROCESS

    def _build_if(self, node, preds, label, kind):
        condition = node.child_by_field_name("condition")
        decision = self._new(
            NodeKind.DECISION, self._cond_text(condition), condition or node
        )
        self._link(preds, decision.id, label, kind)

        consequence = node.child_by_field_name("consequence")
        then_exits = self._build(consequence, [decision.id], "T", EdgeKind.TRUE)

        alternative = node.child_by_field_name("alternative")
        else_children = self._children(alternative) if alternative is not None else []
        if else_children:
            else_stmt = else_children[0]
            else_exits = self._build(else_stmt, [decision.id], "F", EdgeKind.FALSE)
        else:
            merge = self._merge(node)
            self._link([decision.id], merge.id, "F", EdgeKind.FALSE)
            else_exits = [merge.id]

        return then_exits + else_exits

    def _build_for(self, node, preds, label, kind):
        initializer = node.child_by_field_name("initializer")
        condition = node.child_by_field_name("condition")
        update = node.child_by_field_name("update")
        body = node.child_by_field_name("body")

        current = preds
        cur_label, cur_kind = label, kind
        if initializer is not None:
            init_node = self._new(NodeKind.PROCESS, self._stmt_label(initializer), initializer)
            self._link(current, init_node.id, cur_label, cur_kind)
            current = [init_node.id]
            cur_label, cur_kind = None, EdgeKind.NORMAL

        loop = self._new(NodeKind.LOOP, self._cond_text(condition), condition or node)
        self._link(current, loop.id, cur_label, cur_kind)

        ctx = _BreakCtx()
        self.break_stack.append(ctx)
        self.loop_stack.append(ctx)

        body_exits = self._build(body, [loop.id], "T", EdgeKind.TRUE) if body is not None else []

        has_update = update is not None and (body_exits or ctx.pending_continues)
        if has_update:
            update_node = self._new(NodeKind.PROCESS, self._stmt_label(update), update)
            self._link(body_exits, update_node.id)
            self._link(ctx.pending_continues, update_node.id)
            back_sources = [update_node.id]
        else:
            self._link(ctx.pending_continues, loop.id)
            back_sources = list(body_exits)

        for src in back_sources:
            self.cfg.add_edge(src, loop.id, None, EdgeKind.BACK)

        self.break_stack.pop()
        self.loop_stack.pop()
        return self._close_loop(loop, ctx, node, "F")

    def _build_while(self, node, preds, label, kind):
        condition = node.child_by_field_name("condition")
        body = node.child_by_field_name("body")

        loop = self._new(NodeKind.LOOP, self._cond_text(condition), condition or node)
        self._link(preds, loop.id, label, kind)

        ctx = _BreakCtx()
        self.break_stack.append(ctx)
        self.loop_stack.append(ctx)

        body_exits = self._build(body, [loop.id], "T", EdgeKind.TRUE) if body is not None else []
        self._link(ctx.pending_continues, loop.id)
        for src in body_exits:
            self.cfg.add_edge(src, loop.id, None, EdgeKind.BACK)

        self.break_stack.pop()
        self.loop_stack.pop()
        return self._close_loop(loop, ctx, node, "F")

    def _build_do(self, node, preds, label, kind):
        body = node.child_by_field_name("body")
        condition = node.child_by_field_name("condition")

        start = self._merge(node)
        self._link(preds, start.id, label, kind)

        ctx = _BreakCtx()
        self.break_stack.append(ctx)
        self.loop_stack.append(ctx)

        body_exits = self._build(body, [start.id]) if body is not None else [start.id]

        check = self._new(NodeKind.LOOP, self._cond_text(condition), condition or node)
        # Falling out of the body into the condition test is unconditional --
        # labelling this edge "T" would wrongly imply the condition was already
        # evaluated and passed.
        self._link(body_exits, check.id)
        self._link(ctx.pending_continues, check.id)
        self.cfg.add_edge(check.id, start.id, "T", EdgeKind.BACK)

        self.break_stack.pop()
        self.loop_stack.pop()

        merge = self._merge(node)
        self._link([check.id], merge.id, "F", EdgeKind.FALSE)
        self._link(ctx.pending_breaks, merge.id, None, EdgeKind.BREAK)
        return [merge.id]

    def _close_loop(self, loop: Node, ctx: _BreakCtx, ts_node: TSNode, false_label: str):
        merge = self._merge(ts_node)
        self._link([loop.id], merge.id, false_label, EdgeKind.FALSE)
        self._link(ctx.pending_breaks, merge.id, None, EdgeKind.BREAK)
        return [merge.id]

    def _build_switch(self, node, preds, label, kind):
        condition = node.child_by_field_name("condition")
        body = node.child_by_field_name("body")

        switch = self._new(
            NodeKind.SWITCH, f"switch {self._cond_text(condition)}", condition or node
        )
        self._link(preds, switch.id, label, kind)

        cases: list[tuple[TSNode, Node, TSNode | None]] = []
        has_default = False
        if body is not None:
            for child in body.named_children:
                if child.type != "case_statement":
                    continue
                value = child.child_by_field_name("value")
                case_label = squash(value.text.decode("utf-8")) if value is not None else "default"
                has_default = has_default or value is None
                case_node = self._new(NodeKind.CASE, case_label, child)
                self.cfg.add_edge(switch.id, case_node.id, case_label, EdgeKind.CASE)
                cases.append((child, case_node, value))

        ctx = _BreakCtx()
        self.break_stack.append(ctx)

        dangling: list[int] = []
        for index, (case_ts, case_node, value) in enumerate(cases):
            value_id = value.id if value is not None else None
            statements = [
                c for c in self._children(case_ts)
                if value_id is None or c.id != value_id
            ]
            case_exits = self._build_sequence(statements, [case_node.id])
            if not case_exits:
                continue
            if index + 1 < len(cases):
                next_node = cases[index + 1][1]
                self._link(case_exits, next_node.id, "fallthrough", EdgeKind.FALLTHROUGH)
            else:
                dangling.extend(case_exits)

        self.break_stack.pop()

        merge = self._merge(node)
        self._link(dangling, merge.id)
        self._link(ctx.pending_breaks, merge.id, None, EdgeKind.BREAK)
        if not has_default:
            self.cfg.add_edge(switch.id, merge.id, "default", EdgeKind.CASE)
        return [merge.id]

    def _build_break(self, node, preds, label, kind):
        if not self.break_stack:
            raise ValueError(
                f"break outside loop/switch at line {node.start_point[0] + 1}"
            )
        self.break_stack[-1].pending_breaks.extend(preds)
        return []

    def _build_continue(self, node, preds, label, kind):
        if not self.loop_stack:
            raise ValueError(
                f"continue outside loop at line {node.start_point[0] + 1}"
            )
        self.loop_stack[-1].pending_continues.extend(preds)
        return []

    def _build_return(self, node, preds, label, kind):
        text = self._stmt_label(node)
        ret = self._new(NodeKind.PROCESS, text, node, is_return=True)
        self._link(preds, ret.id, label, kind)
        if self.exit_node_id is not None:
            self.cfg.add_edge(ret.id, self.exit_node_id)
        return []

    def _build_goto(self, node, preds, label, kind):
        target_node = node.child_by_field_name("label")
        name = squash(target_node.text.decode("utf-8")) if target_node is not None else "?"
        jump = self._new(NodeKind.PROCESS, f"goto {name}", node, is_goto=True)
        self._link(preds, jump.id, label, kind)
        self.goto_pending.append((jump.id, name))
        return []

    def _build_labeled(self, node, preds, label, kind):
        children = self._children(node)
        if not children:
            return preds
        name = children[0].text.decode("utf-8")
        holder = self.label_nodes.get(name)
        if holder is None:
            return preds
        self._link(preds, holder.id, label, kind)
        rest = children[1:]
        if not rest:
            return [holder.id]
        return self._build(rest[0], [holder.id])


_DISPATCH = {
    "compound_statement": CFGBuilder._build_compound,
    "if_statement": CFGBuilder._build_if,
    "for_statement": CFGBuilder._build_for,
    "while_statement": CFGBuilder._build_while,
    "do_statement": CFGBuilder._build_do,
    "switch_statement": CFGBuilder._build_switch,
    "break_statement": CFGBuilder._build_break,
    "continue_statement": CFGBuilder._build_continue,
    "return_statement": CFGBuilder._build_return,
    "goto_statement": CFGBuilder._build_goto,
    "labeled_statement": CFGBuilder._build_labeled,
    "else_clause": lambda self, n, p, l, k: self._build(n.named_children[0], p, l, k)
    if n.named_children
    else p,
}


def build_cfg(func: FunctionInfo, line_offset: int = 0) -> CFG:
    """Convenience wrapper: build a CFG for one function."""
    builder = CFGBuilder(line_offset=line_offset)
    return builder.build(func)
