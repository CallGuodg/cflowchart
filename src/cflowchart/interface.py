"""Which variables cross the function boundary, in which direction.

A control loop is read the same way every time: what comes in, what goes out,
and where the return value is produced.  The signature answers half of that;
the body answers the half that actually bites during review -- a pointer
parameter is only an *output* if some statement writes through it, and a
parameter that is never read is a leftover from a refactor nobody finished.

The rule is not "list the parameters".  In control firmware most of the real
interface is *file-scope state* -- ``g_duty``, ``g_fault``, a CAN buffer -- and
a function may take no arguments at all yet write half the module.  So the table
is built from two sources:

1. every parameter, classified by what the body does with it;
2. every identifier the body uses that the function does not define -- those
   can only come from file scope or another translation unit, which is exactly
   what crosses the boundary.  When the pasted code also contains the file-scope
   declaration, its type is filled in; otherwise the type stays unknown and the
   row says so.

Both groups follow the same direction rules, with one deliberate difference.
For a parameter, ``c.field = 1`` writes the local copy of a by-value struct and
the caller sees nothing, so it is *not* an output.  For an external, the same
statement mutates shared state that every other function in the module reads, so
it *is* one.  Collapsing the two cases would either hide writes to globals or
invent outputs on value parameters.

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
  graph -- so a pointer whose address is handed to a callee is flagged instead
  of being guessed at.
* All-caps names and anything the snippet ``#define``\\ s are treated as
  constants, not interface variables.  ``OCP_LIMIT`` is a limit, not a signal;
  listing it would bury the three rows that matter.

Every one of those judgements lives in a table, not in an ``if``:

``CANDIDATE_RULES``
    which identifiers are allowed into the table at all (parameters, locals,
    macros, all-caps constants, callees are dropped, in that order);
``WRITE_FORMS`` / ``LOCAL_FORMS``
    which syntax counts as a write that reaches the caller, and which only
    touches a local copy;
``DIRECTION_RULES``
    evidence -> direction, evaluated top to bottom, first match wins.

Changing how the tool classifies something means editing one row of one of
those tables -- the scanner, the table in the UI and the rules panel all read
the same objects.  :func:`rules_table` renders them for the page.

Line numbers are relative to the source the user pasted, exactly like the CFG,
so a row in the UI can jump to the line it came from.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable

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

#: Where a row comes from.  ``file`` means the snippet also contains the
#: file-scope declaration (so the type is known); ``extern`` means the name is
#: defined somewhere we cannot see.
_ORIGIN_LABEL = {
    "param": "参数",
    "file": "文件级",
    "extern": "外部",
    "return": "返回",
}

#: Macro constants and enumerators are all-caps by convention; they are read a
#: thousand times and written never, which makes them noise in an interface
#: table.  A handful of lowercase exceptions come from the standard library.
_CAPS = re.compile(r"^[A-Z_][A-Z0-9_]*$")
_NAMED_CONSTANTS = {"NULL", "true", "false", "nullptr", "errno"}

_IDENT_CHAR = re.compile(r"[A-Za-z0-9_]")


# =====================================================================
# Rule tables
#
# These are the single place where "what counts as an input" is decided.
# Everything below (the scanner, the JSON payload, the rules panel in the
# page) reads them; nothing else hard-codes a direction.  Adding a rule means
# appending a row -- keep DIRECTION_RULES ordered, the first match wins and
# the last row must be the catch-all.
# =====================================================================

#: Directions the tool can emit and the UI can offer, in menu order.
DIRECTIONS: tuple[str, ...] = ("in", "out", "inout", "unused")

#: Longest accepted type override.  A type is a label in a table, not a
#: paragraph, and an unbounded string would wreck the column layout.
MAX_TYPE_LEN = 64


@dataclass(frozen=True)
class Facts:
    """What the function body does with one candidate name.

    ``writes`` counts only assignments the *caller* can observe; a write to a
    local copy lands in ``local_writes`` and never makes a row an output.
    ``address_lines`` records where the address escapes to a callee: it cannot
    change the direction without a call graph, but the note reports it.
    """

    reads: int = 0
    writes: int = 0
    local_writes: int = 0
    address_lines: tuple[int, ...] = ()


@dataclass(frozen=True)
class Rule:
    """One row of the direction table: evidence in, direction out."""

    key: str
    direction: str
    label: str
    explain: str
    test: Callable[[Facts], bool]


#: Ordered: read-write before write-only before read-only, catch-all last.
DIRECTION_RULES: tuple[Rule, ...] = (
    Rule(
        key="write_and_read",
        direction="inout",
        label="既读又写",
        explain="函数读了它，也写了它；调用方看到的是改过之后的值，所以是读写接口。",
        test=lambda f: f.writes > 0 and f.reads > 0,
    ),
    Rule(
        key="write_only",
        direction="out",
        label="只写不读",
        explain="函数只往里写，从不读回来——典型的结果缓冲区、状态标志。",
        test=lambda f: f.writes > 0,
    ),
    Rule(
        key="read_only",
        direction="in",
        label="只读",
        explain="只读取、不写入，数据由调用方或模块外部提供。",
        test=lambda f: f.reads > 0,
    ),
    Rule(
        key="never_referenced",
        direction="unused",
        label="没有任何引用",
        explain="函数体里既没读也没写；多半是重构后留下的形参，值得删掉。",
        test=lambda f: True,
    ),
)


def classify(facts: Facts) -> str:
    """Direction for one candidate, decided by :data:`DIRECTION_RULES`."""
    for rule in DIRECTION_RULES:
        if rule.test(facts):
            return rule.direction
    return "unused"  # unreachable: the table ends with a catch-all


@dataclass(frozen=True)
class Candidate:
    """Facts about a bare identifier, used to decide if it belongs in a row."""

    name: str
    is_param: bool = False
    is_local: bool = False
    is_macro: bool = False
    is_callee: bool = False
    is_constant: bool = False


@dataclass(frozen=True)
class CandidateRule:
    """One row of the candidate table: why an identifier is *not* an interface."""

    key: str
    label: str
    explain: str
    test: Callable[[Candidate], bool]


#: Ordered: cheapest and most certain exclusions first.  A row only has to
#: explain itself in the rules panel; the scanner asks "any match?".
CANDIDATE_RULES: tuple[CandidateRule, ...] = (
    CandidateRule(
        key="parameter",
        label="函数形参",
        explain="形参单独成行，不在“函数外变量”里重复出现。",
        test=lambda c: c.is_param,
    ),
    CandidateRule(
        key="local",
        label="函数内定义",
        explain="在函数体内声明过，是局部变量，不跨越函数边界。",
        test=lambda c: c.is_local,
    ),
    CandidateRule(
        key="macro",
        label="宏 / #define",
        explain="片段里 #define 过的名字是常量，不是信号或状态。",
        test=lambda c: c.is_macro,
    ),
    CandidateRule(
        key="constant",
        label="全大写常量",
        explain="全大写按约定是宏常量；NULL / true / false 也算常量。它们只读不写，进表只会淹没真正的接口。",
        test=lambda c: c.is_constant,
    ),
    CandidateRule(
        key="callee",
        label="被调用的函数",
        explain="出现在调用位置的名字是函数，不是变量。",
        test=lambda c: c.is_callee,
    ),
)


def candidate_rule(name: str, **flags: bool) -> CandidateRule | None:
    """The first candidate rule that excludes ``name``, if any."""
    cand = Candidate(
        name=name,
        is_param=flags.get("is_param", False),
        is_local=flags.get("is_local", False),
        is_macro=flags.get("is_macro", False),
        is_callee=flags.get("is_callee", False),
        is_constant=bool(_CAPS.match(name)) or name in _NAMED_CONSTANTS,
    )
    for rule in CANDIDATE_RULES:
        if rule.test(cand):
            return rule
    return None


@dataclass(frozen=True)
class WriteForm:
    """One syntax form on the left of an ``=``, and what it reaches."""

    key: str
    pattern: str
    reaches_caller: bool
    explain: str
    test: Callable[[TSNode], bool]


def _is_pointer_or_subscript(node: TSNode) -> bool:
    return node.type in ("pointer_expression", "subscript_expression")


def _is_arrow_member(node: TSNode) -> bool:
    if node.type != "field_expression":
        return False
    operator = node.child_by_field_name("operator")
    return operator is not None and _text(operator) == "->"


#: Syntax that writes memory the caller owns.  ``->`` only compiles on a
#: pointer, and C has no by-value arrays, so the node type is enough evidence.
WRITE_FORMS: tuple[WriteForm, ...] = (
    WriteForm(
        key="deref",
        pattern="*p = x",
        reaches_caller=True,
        explain="解引用赋值，改的是调用方那块内存。",
        test=_is_pointer_or_subscript,
    ),
    WriteForm(
        key="subscript",
        pattern="p[i] = x",
        reaches_caller=True,
        explain="下标赋值，数组或缓冲区的内容被改写。",
        test=lambda node: node.type == "subscript_expression",
    ),
    WriteForm(
        key="member_arrow",
        pattern="p->f = x",
        reaches_caller=True,
        explain="箭头访问要求左边是指针，写的是调用方的结构体。",
        test=_is_arrow_member,
    ),
)

#: Syntax that only touches a local copy: the parameter itself, or the copy of
#: a struct passed by value.  Kept as a table so the panel can explain why a
#: suspicious-looking assignment is not an output.
LOCAL_FORMS: tuple[WriteForm, ...] = (
    WriteForm(
        key="rebind",
        pattern="p = x",
        reaches_caller=False,
        explain="只把本地指针指向别处，调用方的内存没变。",
        test=lambda node: node.type == "identifier",
    ),
    WriteForm(
        key="member_dot",
        pattern="c.f = x",
        reaches_caller=False,
        explain="点号访问按值取到的是副本，改副本调用方看不见。",
        test=lambda node: node.type == "field_expression" and not _is_arrow_member(node),
    ),
)


def write_form(node: TSNode) -> WriteForm | None:
    """Which write form ``node`` is, if any."""
    for form in (*WRITE_FORMS, *LOCAL_FORMS):
        if form.test(node):
            return form
    return None


@dataclass(frozen=True)
class Override:
    """A hand edit from the table: what the user wants instead of the guess."""

    direction: str | None = None
    type: str | None = None


def normalise_overrides(raw: Any) -> dict[str, Override]:
    """Validate the page's ``overrides`` blob into something worth applying.

    Bad values are dropped rather than raising: a direction outside
    :data:`DIRECTIONS` would render a colour class that does not exist, and an
    over-long type would wreck the column layout.  Names that no longer exist
    are kept -- they may come back after the next edit -- and simply go
    unmatched.
    """
    if not isinstance(raw, dict):
        return {}
    out: dict[str, Override] = {}
    for name, change in raw.items():
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            continue
        if not isinstance(change, dict):
            continue
        direction = change.get("dir")
        if not isinstance(direction, str) or direction not in DIRECTIONS:
            direction = None
        typ = change.get("type")
        if isinstance(typ, str):
            typ = _squash(typ)[:MAX_TYPE_LEN] or None
        else:
            typ = None
        if direction or typ:
            out[name] = Override(direction=direction, type=typ)
    return out


def apply_overrides(interface: Interface, raw: Any) -> int:
    """Apply a raw ``overrides`` blob to ``interface``; returns rows changed."""
    return interface.apply_overrides(normalise_overrides(raw))


def rules_table() -> list[dict[str, Any]]:
    """The rule tables as JSON, for the rules panel in the page."""
    return [
        {
            "key": "direction",
            "title": "方向判定",
            "hint": "从上往下取第一条命中的规则，所以顺序就是优先级。",
            "columns": ["条件", "方向", "说明"],
            "rows": [
                [rule.label, _DIR_LABEL.get(rule.direction, rule.direction), rule.explain]
                for rule in DIRECTION_RULES
            ],
        },
        {
            "key": "candidate",
            "title": "哪些名字不算接口",
            "hint": "出现在这张表里的标识符不会生成行。",
            "columns": ["排除项", "依据"],
            "rows": [[rule.label, rule.explain] for rule in CANDIDATE_RULES],
        },
        {
            "key": "evidence",
            "title": "哪些写法算“写”",
            "hint": "赋值左边长什么样，决定这次赋值算不算动到调用方的数据。",
            "columns": ["写法", "算不算写", "说明"],
            "rows": [
                [form.pattern, "算（输出证据）" if form.reaches_caller else "不算（本地）",
                 form.explain]
                for form in (*WRITE_FORMS, *LOCAL_FORMS)
            ],
        },
    ]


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
    """One row of the interface: a parameter, an external, or the return value."""

    name: str
    type: str
    decl: str
    direction: str = "in"        # in | out | inout | unused
    origin: str = "param"        # param | file | extern
    reads: int = 0
    write_lines: list[int] = field(default_factory=list)
    first_read_line: int | None = None
    local_write: bool = False
    address_lines: list[int] = field(default_factory=list)
    address_callee: str = ""
    line: int = 0
    #: What the rule table decided.  Kept apart from ``direction`` so the page
    #: can offer "restore the inferred value" and mark a row as edited.
    inferred: str = ""
    inferred_type: str = ""
    #: Fields the user changed by hand: ``{"dir"}``, ``{"type"}`` or both.
    edited: set[str] = field(default_factory=set)

    @property
    def is_output(self) -> bool:
        return self.direction in ("out", "inout")

    @property
    def label(self) -> str:
        return _DIR_LABEL.get(self.direction, self.direction)

    @property
    def inferred_label(self) -> str:
        return _DIR_LABEL.get(self.inferred or self.direction, self.direction)

    @property
    def origin_label(self) -> str:
        return _ORIGIN_LABEL.get(self.origin, self.origin)

    def note(self) -> str:
        parts: list[str] = []
        if self.write_lines:
            places = ", ".join(f"L{line}" for line in self.write_lines[:4])
            more = " 等" if len(self.write_lines) > 4 else ""
            parts.append(f"写入 {places}{more}")
        if self.direction == "unused":
            parts.append("只在函数内赋值，未读取" if self.local_write else "函数内没有引用")
        elif self.reads:
            parts.append(f"读取 {self.reads} 次")
        if self.local_write:
            parts.append("参数本身被赋值或自增，不影响调用方")
        if self.address_lines:
            where = f"传给 {self.address_callee}()" if self.address_callee else "被取用"
            parts.append(f"地址{where}，可能被写")
        # A hand-edited row still shows the evidence underneath: the note says
        # why the tool thought what it thought, and that a human disagreed.
        if "dir" in self.edited and self.inferred and self.inferred != self.direction:
            parts.append(f"方向人工指定（推断为{self.inferred_label}）")
        if "type" in self.edited:
            parts.append("类型人工指定")
        return " · ".join(parts) or "—"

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
            "origin": self.origin,
            "origin_label": self.origin_label,
            "note": self.note(),
            "line": line,
            "locked": False,
            "inferred": self.inferred or self.direction,
            "inferred_label": self.inferred_label,
            "inferred_type": self.inferred_type or self.type,
            "edited": sorted(self.edited),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "type": self.type,
            "decl": self.decl,
            "dir": self.direction,
            "label": self.label,
            "origin": self.origin,
            "origin_label": self.origin_label,
            "note": self.note(),
            "line": self.line,
            "reads": self.reads,
            "write_lines": list(self.write_lines),
            "inferred": self.inferred or self.direction,
            "edited": sorted(self.edited),
        }


@dataclass
class Interface:
    """The boundary of one function: parameters, file-scope state, return value."""

    function: str
    start_line: int = 0
    end_line: int = 0
    return_type: str = "void"
    params: list[Param] = field(default_factory=list)
    externs: list[Param] = field(default_factory=list)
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
            "origin": "return",
            "origin_label": _ORIGIN_LABEL["return"],
            "note": note,
            "line": self.return_lines[0] if self.return_lines else 0,
            # The return row is the signature's own business: retyping it here
            # would only relabel a line the compiler owns.
            "locked": True,
            "inferred": "out" if self.returns_value else "none",
            "inferred_label": "输出" if self.returns_value else "—",
            "inferred_type": self.return_type,
            "edited": [],
        }

    def to_row_set(self) -> list[dict[str, Any]]:
        """Table rows: parameters, then external state, then the return value.

        A ``void`` function returns nothing, and a row saying "return — void"
        is noise in the one place where the reader is scanning for outputs.
        """
        rows = [p.to_row() for p in self.params]
        rows += [p.to_row() for p in self.externs]
        if self.returns_value:
            rows.append(self.return_row())
        return rows

    def to_dict(self) -> dict[str, Any]:
        counts = {"in": 0, "out": 0, "inout": 0, "unused": 0}
        for item in [*self.params, *self.externs]:
            counts[item.direction] = counts.get(item.direction, 0) + 1
        return {
            "function": self.function,
            "start_line": self.start_line,
            "end_line": self.end_line,
            "return_type": self.return_type,
            "returns_value": self.returns_value,
            "params": [p.to_dict() for p in self.params],
            "externs": [p.to_dict() for p in self.externs],
            "extern_count": len(self.externs),
            "rows": self.to_row_set(),
            "counts": counts,
            "edited_count": sum(1 for item in [*self.params, *self.externs] if item.edited),
        }

    def rows_by_name(self) -> dict[str, Param]:
        """Editable rows keyed by name; the return row is not editable."""
        return {item.name: item for item in [*self.params, *self.externs]}

    def apply_overrides(self, overrides: dict[str, Override]) -> int:
        """Apply the user's hand edits; returns how many rows changed.

        The inferred values stay on the row, so the page can show
        "人工指定（推断为输出）" and offer a reset.  Direction edits also flow
        into :func:`node_tints`, which is why they are applied *before* the
        diagram is rendered rather than patched in the browser.
        """
        editable = self.rows_by_name()
        applied = 0
        for name, change in overrides.items():
            row = editable.get(name)
            if row is None:
                continue
            touched = False
            if change.direction and change.direction in DIRECTIONS:
                if not row.inferred:
                    row.inferred = row.direction
                row.direction = change.direction
                row.edited.add("dir")
                touched = True
            if change.type and change.type != row.type:
                if not row.inferred_type:
                    row.inferred_type = row.type
                row.type = change.type
                row.edited.add("type")
                touched = True
            if touched:
                applied += 1
        return applied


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

    The decision is the ``reaches_caller`` column of :data:`WRITE_FORMS` /
    :data:`LOCAL_FORMS`; this function is only the lookup.  The syntax answers
    it without types: ``*p = …`` only compiles when ``p`` is a pointer,
    ``p->f = …`` likewise, and ``p[i] = …`` requires an array or pointer (C has
    no by-value arrays), whereas a bare ``p = …`` or ``c.f = …`` writes a local
    copy.
    """
    form = write_form(target)
    return bool(form and form.reaches_caller)


def _lvalue_bases(node: TSNode) -> set[str]:
    """Names whose *storage* an assignment target reaches.

    ``g.field = 1`` writes ``g``; ``buf[i] = 1`` writes ``buf`` and only reads
    ``i``.  Telling the two apart keeps an index variable from being reported
    as an output just because it sits on the left of an ``=``.
    """
    node = _strip_parens(node)
    if node.type == "identifier":
        return {_text(node)}
    if node.type in ("field_expression", "subscript_expression", "pointer_expression"):
        inner = node.child_by_field_name("argument")
        return _lvalue_bases(inner) if inner is not None else set()
    return set()


def _enclosing_call(node: TSNode) -> str:
    """Name of the function this node is an argument of, if any."""
    current = node.parent
    for _ in range(16):
        if current is None or current.type == "function_definition":
            return ""
        if current.type == "call_expression":
            fn = current.child_by_field_name("function")
            return _squash(_text(fn)) if fn is not None else ""
        current = current.parent
    return ""


def _declared_names(decl: TSNode) -> list[tuple[str, TSNode]]:
    """``(name, declarator)`` for each declarator of a ``declaration``.

    ``int a, *b;`` has two; ``int x = g_base;`` wraps its declarator in an
    ``init_declarator`` whose initialiser must not be mistaken for the name.
    """
    found: list[tuple[str, TSNode]] = []
    for index, child in enumerate(decl.children):
        if decl.field_name_for_child(index) != "declarator":
            continue
        declr = child
        if declr.type == "init_declarator":
            inner = declr.child_by_field_name("declarator")
            if inner is not None:
                declr = inner
        idents = list(_idents(declr))
        if idents:
            found.append((_text(idents[-1]), declr))
    return found


def _declared_type(decl: TSNode, declr: TSNode, name: str) -> str:
    """``static float *g_ptr;`` -> ``"static float *"`` for ``g_ptr``.

    The type specifiers sit beside the declarator, the ``*`` and the ``[8]``
    inside it, so both halves are glued back together -- the same shape the
    parameter table prints.
    """
    parts: list[str] = []
    for index, child in enumerate(decl.children):
        if not child.is_named:            # the trailing `;` is not part of the type
            continue
        if decl.field_name_for_child(index) == "declarator":
            continue
        if child.type == "comment":
            continue
        parts.append(_text(child))
    base = _squash(" ".join(parts))

    text = _squash(_text(declr))
    cut = text.rfind(name)
    if cut < 0:
        return base or "—"
    before = text[:cut].strip()
    after = text[cut + len(name):].strip()
    out = " ".join(piece for piece in (base, before) if piece)
    if after:
        out += after
    return _squash(out) or "—"


def _locals(body: TSNode) -> dict[str, str]:
    """Variables the function defines itself -- they never cross the boundary."""
    found: dict[str, str] = {}
    for node in walk(body):
        if node.type != "declaration":
            continue
        for name, declr in _declared_names(node):
            found.setdefault(name, _declared_type(node, declr, name))
    return found


#: Nodes that can hold a file-scope declaration.  ``preproc_if`` matters: a
#: module's globals are often inside ``#ifdef`` blocks.
_FILE_SCOPE_HOLDERS = {
    "translation_unit", "linkage_specification",
    "preproc_if", "preproc_ifdef", "preproc_else", "preproc_elif",
}


def _file_scope(root: TSNode) -> dict[str, str]:
    """Every name declared at file scope in the parsed text, with its type."""
    found: dict[str, str] = {}
    for node in walk(root):
        if node.type != "declaration":
            continue
        parent = node.parent
        if parent is None or parent.type not in _FILE_SCOPE_HOLDERS:
            continue
        for name, declr in _declared_names(node):
            found.setdefault(name, _declared_type(node, declr, name))
    return found


def _macro_names(root: TSNode) -> set[str]:
    names: set[str] = set()
    for node in walk(root):
        if node.type not in ("preproc_def", "preproc_function_def"):
            continue
        name_node = node.child_by_field_name("name")
        if name_node is not None:
            names.add(_text(name_node))
    return names


def _externs(body: TSNode | None, params: list[Param], offset: int,
             root: TSNode) -> list[Param]:
    """Identifiers used by the body but not defined by it.

    That set is the real interface of a control function: a 20-line ISR with no
    arguments still reads two globals and writes three.  Direction follows the
    same evidence as a parameter, except that a member write counts -- ``g.f =
    1`` changes state every other function in the module shares, whereas the
    same line on a by-value struct parameter changes nothing the caller sees.
    """
    if body is None:
        return []

    local_names = _locals(body)
    file_scope = _file_scope(root)
    macros = _macro_names(root)
    param_names = {param.name for param in params}
    skip = param_names | set(local_names) | macros

    callees: set[int] = set()
    for node in walk(body):
        if node.type == "call_expression":
            fn = node.child_by_field_name("function")
            if fn is not None and fn.type == "identifier":
                callees.add(fn.start_byte)

    order: list[str] = []
    for node in walk(body):
        if node.type != "identifier":
            continue
        name = _text(node)
        if name in skip:
            continue
        excluded = candidate_rule(
            name,
            is_param=name in param_names,
            is_local=name in local_names,
            is_macro=name in macros,
            is_callee=node.start_byte in callees,
        )
        if excluded is not None:
            continue
        if name not in order:
            order.append(name)
    if not order:
        return []

    wanted = set(order)
    written: dict[str, list[int]] = {name: [] for name in wanted}
    consumed: dict[str, set[int]] = {name: set() for name in wanted}
    implicit: dict[str, int] = {name: 0 for name in wanted}
    address: dict[str, list[int]] = {name: [] for name in wanted}
    callee_of: dict[str, str] = {}

    for node in walk(body):
        if node.type == _ASSIGN:
            target = node.child_by_field_name("left")
            if target is None:
                continue
            operator = _text(node.child_by_field_name("operator")) or "="
            line = node.start_point[0] + 1 - offset
            bases = _lvalue_bases(target)
            for ident in _idents(target):
                name = _text(ident)
                if name not in wanted or name not in bases:
                    continue
                consumed[name].add(ident.start_byte)
                written[name].append(line)
                if operator != "=":
                    implicit[name] += 1
        elif node.type == _UPDATE:
            argument = node.child_by_field_name("argument")
            if argument is None:
                continue
            line = node.start_point[0] + 1 - offset
            for ident in _idents(argument):
                name = _text(ident)
                if name not in wanted:
                    continue
                consumed[name].add(ident.start_byte)
                written[name].append(line)
                implicit[name] += 1
        elif node.type == "pointer_expression":
            if _text(node.child_by_field_name("operator")) != "&":
                continue
            argument = node.child_by_field_name("argument")
            if argument is None:
                continue
            line = node.start_point[0] + 1 - offset
            for ident in _idents(argument):
                name = _text(ident)
                if name not in wanted:
                    continue
                address[name].append(line)
                callee_of.setdefault(name, _enclosing_call(node))

    reads: dict[str, int] = dict(implicit)
    first: dict[str, int | None] = {name: None for name in wanted}
    for node in walk(body):
        if node.type != "identifier":
            continue
        name = _text(node)
        if name not in wanted or node.start_byte in consumed[name]:
            continue
        reads[name] += 1
        line = node.start_point[0] + 1 - offset
        if first[name] is None or line < first[name]:
            first[name] = line

    rows: list[Param] = []
    for name in order:
        writes = sorted(set(written[name]))
        count = reads[name]
        if not writes and not count:
            # Never referenced after the first pass: not a boundary at all.
            continue
        direction = classify(
            Facts(
                reads=count,
                writes=len(writes),
                address_lines=tuple(sorted(set(address[name]))),
            )
        )
        known = name in file_scope
        rows.append(
            Param(
                name=name,
                type=file_scope.get(name, "—"),
                decl="",
                direction=direction,
                inferred=direction,
                origin="file" if known else "extern",
                reads=count,
                write_lines=writes,
                first_read_line=first[name],
                address_lines=sorted(set(address[name])),
                address_callee=callee_of.get(name, ""),
                line=first[name] or 0,
            )
        )
    return rows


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

    param.direction = classify(
        Facts(
            reads=param.reads,
            # A pointer dereference reached through `*p = …` is a write; a
            # rebind of `p` itself was parked in `local` by the scanner.
            writes=len(param.write_lines),
            local_writes=1 if param.local_write else 0,
        )
    )
    param.inferred = param.direction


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

    root = info.node
    for _ in range(16):
        if root.parent is None:
            break
        root = root.parent
    externs = _externs(info.node.child_by_field_name("body"), params, line_offset, root)

    values, lines = _return_info(info.node, line_offset)
    return Interface(
        function=info.name,
        start_line=max(info.start_line - line_offset, 1),
        end_line=max(info.end_line - line_offset, 1),
        return_type=return_type,
        params=params,
        externs=externs,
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
    for item in [*interface.params, *interface.externs]:
        if item.direction == "unused":
            continue
        directions[item.name] = item.direction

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
