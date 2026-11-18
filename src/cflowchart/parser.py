"""C source parsing built on tree-sitter.

Design notes
------------
* Only the tree-sitter **syntax** tree is used.  No semantic analysis, no type
  information, no preprocessor expansion.  This is a deliberate trade-off:

  - Flowcharts care about *statement structure*, not types.
  - Function-like macros such as ``MAX(a, b)`` stay visible as a single call
    node, which is exactly the granularity an engineer wants when reviewing a
    control loop.
  - Vendor extensions (``__interrupt``, ``#pragma CODE_SECTION``,
    ``__attribute__``, inline ``__asm``) do not break the parse, because
    tree-sitter recovers from errors instead of failing outright.

* ``tree-sitter`` is pinned to ``0.23.x``.  See ``docs/limitations.md`` for the
  reason: the 0.25+ wheels ship a native extension that is blocked by Windows
  code-integrity policy on some machines.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import tree_sitter_c
from tree_sitter import Language, Node as TSNode, Parser, Tree

_LANGUAGE = Language(tree_sitter_c.language())
_PARSER = Parser(_LANGUAGE)


@dataclass
class FunctionInfo:
    """Location and signature of a function definition found in a source file."""

    name: str
    start_line: int
    end_line: int
    signature: str
    node: TSNode


def parse_source(code: str) -> Tree:
    """Parse C source text into a tree-sitter tree."""
    return _PARSER.parse(code.encode("utf-8"))


def _first_identifier(node: TSNode) -> str | None:
    """Return the first ``identifier`` inside the declarator subtree."""
    stack = [node]
    while stack:
        current = stack.pop(0)
        if current.type == "identifier":
            return current.text.decode("utf-8")
        stack.extend(current.named_children)
    return None


def _function_name(func_node: TSNode) -> str:
    declarator = func_node.child_by_field_name("declarator")
    if declarator is None:
        return "<anonymous>"
    name = _first_identifier(declarator)
    return name or "<anonymous>"


def _signature(func_node: TSNode) -> str:
    """Build 'return_type name(params)' from the definition header."""
    type_node = func_node.child_by_field_name("type")
    declarator = func_node.child_by_field_name("declarator")
    return_type = _squash(type_node.text.decode("utf-8")) if type_node else "void"
    params = ""
    if declarator is not None:
        probe = declarator
        if probe.type == "function_declarator":
            param_list = probe.child_by_field_name("parameters")
            if param_list is not None:
                params = _squash(param_list.text.decode("utf-8"))
        elif probe.type == "pointer_declarator":
            params = "(...)"
    return f"{return_type} {_function_name(func_node)}{params}"


def _squash(text: str, limit: int | None = None) -> str:
    """Collapse all whitespace runs into single spaces."""
    flat = re.sub(r"\s+", " ", text).strip()
    if limit is not None and len(flat) > limit:
        return flat[: limit - 3].rstrip() + "..."
    return flat


def walk(node: TSNode):
    """Depth-first traversal yielding every node."""
    yield node
    for child in node.children:
        yield from walk(child)


def list_functions(tree: Tree) -> list[FunctionInfo]:
    """Collect every function definition in the translation unit."""
    found: list[FunctionInfo] = []
    for node in walk(tree.root_node):
        if node.type == "function_definition":
            found.append(
                FunctionInfo(
                    name=_function_name(node),
                    start_line=node.start_point[0] + 1,
                    end_line=node.end_point[0] + 1,
                    signature=_signature(node),
                    node=node,
                )
            )
    found.sort(key=lambda f: f.start_line)
    return found


def _wrap_snippet(code: str) -> tuple[str, int]:
    """Wrap a bare statement block so it parses.

    Returns ``(wrapped_source, line_offset)``.  The offset is subtracted later
    so reported line numbers still refer to what the user pasted.
    """
    wrapped = "void __snippet(void) {\n" + code + "\n}\n"
    return wrapped, 1


def select_function(
    tree: Tree,
    name: str | None = None,
    index: int = 0,
) -> FunctionInfo | None:
    """Pick the function to analyse.

    Resolution order: exact name match, then positional ``index``.
    """
    functions = list_functions(tree)
    if not functions:
        return None
    if name is not None:
        for func in functions:
            if func.name == name:
                return func
        raise KeyError(
            f"function {name!r} not found; available: "
            + ", ".join(f.name for f in functions)
        )
    if index < 0 or index >= len(functions):
        raise IndexError(f"function index {index} out of range (0..{len(functions) - 1})")
    return functions[index]


def parse_function_source(
    code: str,
    name: str | None = None,
    index: int = 0,
) -> tuple[FunctionInfo, int, str]:
    """Parse ``code`` and return the selected function.

    If the input is a bare block of statements rather than a full function, it
    is automatically wrapped in a synthetic function so quick paste-and-plot
    still works.

    Returns ``(function_info, line_offset, effective_source)``.
    """
    tree = parse_source(code)
    functions = list_functions(tree)
    offset = 0
    effective = code

    if not functions:
        wrapped, offset = _wrap_snippet(code)
        effective = wrapped
        tree = parse_source(wrapped)
        functions = list_functions(tree)
        if not functions:
            raise ValueError(
                "could not find a function definition and the input could not be "
                "wrapped as a statement block"
            )

    selected = select_function(tree, name=name, index=index)
    assert selected is not None
    return selected, offset, effective
