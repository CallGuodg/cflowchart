"""cflowchart -- turn C functions into standard flowcharts.

Quick start::

    from cflowchart import flowchart, render_dot

    cfg = flowchart(open("motor.c").read(), function="ctrl_loop")
    print(render_dot(cfg))
"""

from __future__ import annotations

from .cfg import CFGBuilder, build_cfg
from .diff import DiffResult, diff_cfgs, render_diff_text
from .ir import CFG, Edge, EdgeKind, Node, NodeKind
from .parser import FunctionInfo, list_functions, parse_function_source, parse_source
from .render import render_dot, render_html, render_mermaid, render_svg

__version__ = "0.4.0"

__all__ = [
    "CFG",
    "Node",
    "Edge",
    "NodeKind",
    "EdgeKind",
    "FunctionInfo",
    "CFGBuilder",
    "DiffResult",
    "build_cfg",
    "diff_cfgs",
    "flowchart",
    "list_functions",
    "parse_source",
    "parse_function_source",
    "render_diff_text",
    "render_dot",
    "render_svg",
    "render_mermaid",
    "render_html",
    "__version__",
]


def flowchart(code: str, function: str | None = None, index: int = 0) -> CFG:
    """Build a control-flow graph from C source.

    Args:
        code: Full C source, or just a bare block of statements.
        function: Name of the function to analyse.  Defaults to the first one.
        index: Positional fallback when ``function`` is not given.

    Returns:
        The :class:`CFG` for the selected function.
    """
    info, offset, _ = parse_function_source(code, name=function, index=index)
    return build_cfg(info, line_offset=offset)
