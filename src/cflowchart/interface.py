"""Which variables cross the function boundary, in which direction.

A control loop is read the same way every time: what comes in, what goes out,
and where the return value is produced.  The signature answers half of that;
the body answers the half that actually bites during review -- a pointer
parameter is only an *output* if some statement writes through it, and a
parameter that is never read is a leftover from a refactor nobody finished.

This is a syntactic read of the tree, not a type checker:

* A parameter counts as written when its name appears inside the left-hand
  side of an assignment or under ``++`` / ``--``.  ``*out = x``, ``p->field =
  x``, ``buf[i] = x`` and ``p[i].field = x`` all qualify, because in every
  case the caller's memory changes.
* A bare ``p = x`` does **not** count: that rebinds the local copy of the
  pointer and the caller sees nothing.  Getting this wrong in the other
  direction would label every sanitised pointer as an output.
* Types are copied verbatim from the declaration.  ``const char *`` is not
  resolved to a string, and no typedef is followed; the reviewer wants to see
  the code they wrote, not our opinion of it.
* The body of one function is scanned.  Calls that write through a pointer
  passed to *another* function are invisible here -- that requires a call
  graph, and pretending otherwise would be worse than saying nothing.

Line numbers are relative to the source the user pasted, exactly like the CFG,
so a row in the UI can jump to the line it came from.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Iterable

from tree_sitter import Node as TSNode

from .ir import CFG, NodeKind
from .parser import FunctionInfo, walk

#: Assignment operators.  tree-sitter C reports ``+=`` and friends as an
#: ``assignment_expression`` too, so one check covers all of them.
_ASSIGN = "assignment_expression"
_UPDATE = "update_expression"

_DIR_LABEL = {
    "in": "输入",
    "out": "输出",
    "inout": "读写",
    "unused": "未使用",
}

_IDENT_CHAR = re.compile(r"[A-Za-z0-9_]")


def _idents(node: TSNode) -> Iterable[TSNode]:
    for item in walk(node):
        if item.type == "identifier":
            yield item


def _text(node: TSNode | None) -> str:
    return node.text.decode("utf-8") if node is not None else ""


def _squash(text: str, limit: int | None = None) -> str:
    flat = re.sub(r"\s+", " ", text).strip()
    if limit is not None and len(flat) > limit:
        return flat[: limit - 3].rstrip() + "..."
    return flat


def _strip_parens(node: TSNode) -> TSNode:
    current = node
    while current.type == "parenthesized_expression" and len(current.named_children) == 1:
        current = current.named_children[0]
    return current


def _function_declarator(func_node: TSNode) -> TSNode | None:
    """The ``function_declarator`` inside a definition's declarator chain.

    ``int *f(void)`` nests one level deeper than ``int f(void)``; a bound on
    the walk keeps a malformed tree from looping.
    """
    node = func_node.child_by_field_name("declarator")
    for _ in range(8):
        if node is None or node.type == "function_declarator":
            return node
        node = node.child_by_field_name("declarator")
    return None


def _type_without_name(decl_text: str, name: str) -> str:
    """``"const char *name"`` -> ``"const char *"``.

    Removing the identifier from the full parameter text keeps qualifiers that
    tree-sitter's ``type`` field drops (``const``) and keeps pointer / array /
    function-pointer decoration in the form the author wrote it.
    """
    stripped = re.sub(rf"(?<![A-Za-z0-9_]){re.escape(name)}(?![A-Za-z0-9_])", "", decl_text, count=1)
    stripped = _squash(stripped)
    # `int arr[4]` reads better without the space; `void (*)(int)` needs it.
    stripped = re.sub(r" +\[", "[", stripped)
    return stripped or "void"


@dataclass
class Param:
    """One parameter of the analysed function."""

    name: str
    type: str
    decl: str
    direction: str = "in"        # in | out | inout | unused
    reads: int = 0
    write_lines: list[int] = field(default_factory=list)
    first_read_line: int | None = None
    local_write: bool = False
    line: int = 0

    @property
    def is_output(self) -> bool:
        return self.direction in ("out", "inout")

    @property
    def label(self) -> str:
        return _DIR_LABEL.get(self.direction, self.direction)

    def note(self) -> str:
        parts: list[str] = []
        if self.direction in ("out", "inout") and self.write_lines:
            places = ", ".join(f"L{line}" for line in self.write_lines[:4])
            more = " 等" if len(self.write_lines) > 4 else ""
            parts.append(f"写入 {places}{more}")
        if self.direction == "inout":
            parts.append(f"读取 {self.reads} 次")
        elif self.direction == "unused":
            parts.append("只在函数内赋值，未读取" if self.local_write else "函数内没有引用")
        elif not parts:
            parts.append(f"读取 {self.reads} 次")
        if self.local_write:
            parts.append("参数本身被赋值或自增，不影响调用方")
        return " · ".join(parts)

    def to_row(self) -> dict[str, Any]:
        # Clicking a row jumps to where the variable is *used*: the first write
        # for an output, the first read otherwise.  The declaration line is the
        # fallback, and the only option for an unused parameter.
        line = self.write_lines[0] if self.write_lines else (self.first_read_line or self.line)
        return {
            "name": self.name,
            "type": self.type,
            "dir": self.direction,
            "label": self.label,
            "note": self.note(),
            "line": line,
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "type": self.type,
            "decl": self.decl,
            "dir": self.direction,
            "label": self.label,
            "note": self.note(),
            "line": self.line,
            "reads": self.reads,
            "write_lines": list(self.write_lines),
        }


@dataclass
class Interface:
    """The boundary of one function: parameters plus the return value."""

    function: str
    start_line: int = 0
    end_line: int = 0
    return_type: str = "void"
    params: list[Param] = field(default_factory=list)
    return_values: list[str] = field(default_factory=list)
    return_lines: list[int] = field(default_factory=list)

    @property
    def returns_value(self) -> bool:
        return bool(self.return_values) or self.return_type != "void"

    def return_row(self) -> dict[str, Any]:
        if not self.returns_value:
            note = "void，无返回值"
        elif self.return_values:
            seen: list[str] = []
            for value in self.return_values:
                if value not in seen:
                    seen.append(value)
            places = ", ".join(f"L{line}" for line in self.return_lines[:4])
            more = " 等" if len(self.return_lines) > 4 else ""
            note = f"返回 {places}{more}：{' / '.join(seen[:3])}"
            if len(seen) > 3:
                note += " 等"
        else:
            note = "只有 return; 没有返回值"
        return {
            "name": "return",
            "type": self.return_type,
            "dir": "out" if self.returns_value else "none",
            "label": "输出" if self.returns_value else "—",
            "note": note,
            "line": self.return_lines[0] if self.return_lines else 0,
        }

    def to_row_set(self) -> list[dict[str, Any]]:
        """Table rows: parameters first, then the return value if there is one.

        A ``void`` function returns nothing, and a row saying "return — void"
        is noise in the one place where the reader is scanning for outputs.
        """
        rows = [p.to_row() for p in self.params]
        if self.returns_value:
            rows.append(self.return_row())
        return rows

    def to_dict(self) -> dict[str, Any]:
        counts = {"in": 0, "out": 0, "inout": 0, "unused": 0}
        for param in self.params:
            counts[param.direction] = counts.get(param.direction, 0) + 1
        return {
            "function": self.function,
            "start_line": self.start_line,
            "end_line": self.end_line,
            "return_type": self.return_type,
            "returns_value": self.returns_value,
            "params": [p.to_dict() for p in self.params],
            "rows": self.to_row_set(),
            "counts": counts,
        }


def _parameters(func_node: TSNode, offset: int) -> list[Param]:
    declarator = _function_declarator(func_node)
    if declarator is None:
        return []
    param_list = declarator.child_by_field_name("parameters")
    if param_list is None:
        return []

    params: list[Param] = []
    for declaration in param_list.named_children:
        if declaration.type not in ("parameter_declaration", "variadic_parameter"):
            continue
        raw = _squash(_text(declaration))
        if raw in ("void", ""):
            # `f(void)` is C's empty list, not a parameter called nothing.
            continue

        decl_node = declaration.child_by_field_name("declarator")
        name = None
        for ident in (_idents(decl_node) if decl_node is not None else []):
            name = _text(ident)
            break
        if not name:
            if declaration.type == "variadic_parameter":
                params.append(Param(name="...", type="...", decl=raw,
                                    direction="in", line=declaration.start_point[0] + 1 - offset))
            continue

        params.append(
            Param(
                name=name,
                type=_type_without_name(raw, name),
                decl=raw,
                line=declaration.start_point[0] + 1 - offset,
            )
        )
    return params


def _empty_scan(names: set[str]) -> dict[str, Any]:
    return {
        "written": {name: [] for name in names},
        "local": set(),
        "reads": {name: 0 for name in names},
        "first": {name: None for name in names},
    }


def _writes_through(target: TSNode) -> bool:
    """True when assigning to ``target`` changes memory the caller owns.

    The syntax answers this without types:

    * ``*p = …`` only compiles when ``p`` is a pointer.
    * ``p->f = …`` likewise -- ``->`` requires a pointer.
    * ``p[i] = …`` requires an array or pointer, and C has no by-value arrays.
    * a bare ``p = …`` or ``c.f = …`` writes a local: the parameter itself, or
      the copy of a struct passed by value.
    """
    if target.type in ("pointer_expression", "subscript_expression"):
        return True
    if target.type == "field_expression":
        operator = target.child_by_field_name("operator")
        return operator is not None and _text(operator) == "->"
    return False


def _scan_body(body: TSNode | None, names: set[str], offset: int) -> dict[str, Any]:
    """Reads / writes per parameter, gathered from one pass over the body."""
    if body is None:
        return _empty_scan(names)

    written: dict[str, list[int]] = {name: [] for name in names}
    local: set[str] = set()
    consumed: dict[str, set[tuple[int, int]]] = {name: set() for name in names}
    implicit_reads: dict[str, int] = {name: 0 for name in names}

    def handle(target_node: TSNode, target: TSNode, operator: str, line: int) -> None:
        through = _writes_through(target)
        for ident in _idents(target_node):
            name = _text(ident)
            if name not in names:
                continue
            consumed[name].add((ident.start_byte, ident.end_byte))
            if through:
                written[name].append(line)
                # `*p += 1` and `(*p)++` read the pointee before writing it, so
                # the parameter is read-write even though it never appears on
                # its own.
                if operator != "=":
                    implicit_reads[name] += 1
            else:
                local.add(name)

    for node in walk(body):
        if node.type == _ASSIGN:
            left = node.child_by_field_name("left")
            if left is None:
                continue
            operator = node.child_by_field_name("operator")
            handle(left, _strip_parens(left), _text(operator) or "=",
                   node.start_point[0] + 1 - offset)
        elif node.type == _UPDATE:
            argument = node.child_by_field_name("argument")
            if argument is None:
                continue
            operator = node.child_by_field_name("operator")
            handle(argument, _strip_parens(argument), _text(operator) or "++",
                   node.start_point[0] + 1 - offset)

    counts: dict[str, int] = dict(implicit_reads)
    first_read: dict[str, int | None] = {name: None for name in names}
    for node in walk(body):
        if node.type != "identifier":
            continue
        name = _text(node)
        if name not in names:
            continue
        if (node.start_byte, node.end_byte) in consumed[name]:
            continue
        counts[name] += 1
        line = node.start_point[0] + 1 - offset
        if first_read[name] is None or line < first_read[name]:
            first_read[name] = line

    return {"written": written, "local": local,
            "reads": counts, "first": first_read}


def _apply_scan(param: Param, scan: dict[str, Any]) -> None:
    param.write_lines = sorted(set(scan["written"].get(param.name, [])))
    param.reads = scan["reads"].get(param.name, 0)
    param.first_read_line = scan["first"].get(param.name)
    param.local_write = param.name in scan["local"]

    if param.write_lines and param.reads:
        param.direction = "inout"
    elif param.write_lines:
        param.direction = "out"
    elif param.reads:
        param.direction = "in"
    else:
        param.direction = "unused"


def _return_info(func_node: TSNode, offset: int) -> tuple[list[str], list[int]]:
    body = func_node.child_by_field_name("body")
    values: list[str] = []
    lines: list[int] = []
    if body is None:
        return values, lines
    for node in walk(body):
        if node.type != "return_statement":
            continue
        line = node.start_point[0] + 1 - offset
        lines.append(line)
        named = [child for child in node.named_children if child.type != "comment"]
        if named:
            values.append(_squash(_text(named[0]), limit=60))
    return values, lines


def extract_interface(info: FunctionInfo, line_offset: int = 0) -> Interface:
    """Build the interface description for one parsed function."""
    return_type = _text(info.node.child_by_field_name("type")) or "void"
    return_type = _squash(return_type)

    params = _parameters(info.node, line_offset)
    if params:
        scan = _scan_body(
            info.node.child_by_field_name("body"),
            {param.name for param in params},
            line_offset,
        )
        for param in params:
            _apply_scan(param, scan)

    values, lines = _return_info(info.node, line_offset)
    return Interface(
        function=info.name,
        start_line=max(info.start_line - line_offset, 1),
        end_line=max(info.end_line - line_offset, 1),
        return_type=return_type,
        params=params,
        return_values=values,
        return_lines=sorted(set(lines)),
    )


def mentions(text: str, name: str) -> bool:
    """Whole-identifier match, so ``out`` does not hit ``outer``."""
    pattern = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(name)}(?![A-Za-z0-9_])")
    return pattern.search(text) is not None


def node_tints(interface: Interface, cfg: CFG) -> dict[int, str]:
    """Map node id -> ``in`` / ``out`` / ``both`` for the renderer.

    A node gets a tint when its label references an interface variable, which
    is the same rule the code editor applies.  Output wins over input when a
    statement touches both, because "this is where data leaves" is the more
    important fact to see at a glance.
    """
    directions: dict[str, str] = {}
    for param in interface.params:
        if param.direction == "unused":
            continue
        directions[param.name] = param.direction

    tints: dict[int, str] = {}
    if not directions:
        return tints

    # Terminators and junctions carry the signature or nothing at all; colouring
    # them would repaint the frame of the chart for no information.
    skip = {NodeKind.ENTRY, NodeKind.EXIT, NodeKind.MERGE}
    for node in cfg.nodes:
        if not node.label or node.kind in skip:
            continue
        hit_in = hit_out = hit_both = False
        for name, direction in directions.items():
            if not mentions(node.label, name):
                continue
            if direction == "inout":
                hit_both = True
            elif direction == "out":
                hit_out = True
            else:
                hit_in = True
        if hit_both:
            tints[node.id] = "both"
        elif hit_out:
            tints[node.id] = "out"
        elif hit_in:
            tints[node.id] = "in"
    return tints
