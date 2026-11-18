"""Command line interface."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .cfg import build_cfg
from .parser import FunctionInfo, list_functions, parse_function_source, parse_source

FORMATS = ("dot", "svg", "mermaid", "html", "json")
DIFF_FORMATS = ("text", "json", "mermaid", "dot", "svg", "html")


def _read_input(path: str) -> tuple[str, str]:
    if path == "-":
        return sys.stdin.read(), "<stdin>"
    file_path = Path(path)
    if not file_path.is_file():
        raise SystemExit(f"error: no such file: {path}")
    return file_path.read_text(encoding="utf-8", errors="replace"), str(file_path)


def _emit(text: str, output: str | None, default_name: str) -> str:
    if output is None:
        return text
    target = Path(output)
    if target.is_dir():
        target = target / default_name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return str(target)


def _render(cfg, fmt: str, args) -> str:
    from .render import render_dot, render_html, render_mermaid, render_svg

    if fmt == "dot":
        return render_dot(cfg, title=args.title, wrap=args.wrap, splines=args.splines)
    if fmt == "svg":
        return render_svg(cfg, title=args.title, wrap=args.wrap, splines=args.splines)
    if fmt == "mermaid":
        return render_mermaid(cfg, title=args.title, wrap=args.wrap)
    if fmt == "html":
        return render_html(
            cfg,
            title=args.title,
            wrap=args.wrap,
            inline_mermaid=getattr(args, "inline_mermaid", False),
        )
    if fmt == "json":
        return json.dumps(cfg.to_dict(), indent=2, ensure_ascii=False)
    raise SystemExit(f"error: unknown format {fmt!r}")


_EXT = {"dot": ".dot", "svg": ".svg", "mermaid": ".mmd", "html": ".html",
        "json": ".json", "text": ".diff"}


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cflowchart",
        description="Generate a standard flowchart from a C function.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "examples:\n"
            "  cflowchart motor.c                     # first function, DOT to stdout\n"
            "  cflowchart motor.c -f ctrl_loop -F svg -o out/ctrl.svg\n"
            "  cflowchart motor.c -l                  # list functions\n"
            "  cflowchart motor.c -f isr -F html -o isr.html\n"
            "  cflowchart motor.c -f isr -F html --inline-mermaid -o isr.html\n"
            "  cflowchart - -F mermaid < snippet.c    # read from stdin\n"
            "  cflowchart serve                       # live editor in the browser\n"
            "  cflowchart diff old.c new.c            # did the branches change?\n"
        ),
    )
    parser.add_argument("source", help="C file to read, or '-' for stdin")
    parser.add_argument("-f", "--function", help="function name to analyse")
    parser.add_argument("-i", "--index", type=int, default=0,
                        help="positional index of the function (default: 0)")
    parser.add_argument("-l", "--list", action="store_true",
                        help="list function definitions and exit")
    parser.add_argument("-a", "--all", action="store_true",
                        help="render every function in the file (requires -o)")
    parser.add_argument("-F", "--format", default="dot", choices=FORMATS,
                        help="output format (default: dot)")
    parser.add_argument("-o", "--output", help="output file or directory")
    parser.add_argument("--title", help="diagram title")
    parser.add_argument("--wrap", type=int, default=46,
                        help="label wrap width in characters (default: 46)")
    parser.add_argument("--splines", default="polyline",
                        choices=("polyline", "ortho", "spline", "line"),
                        help="DOT edge routing (default: polyline)")
    parser.add_argument("--inline-mermaid", action="store_true",
                        help="embed the Mermaid bundle in -F html output so the "
                             "page renders with no network access (~3.3 MB)")
    parser.add_argument("--check", action="store_true",
                        help="report structural problems in the generated graph")
    parser.add_argument("--stats", action="store_true",
                        help="print node and branch statistics")
    parser.add_argument("--version", action="version", version=f"cflowchart {__version__}")
    return parser


def _load_cfg(source: str, label: str, function: str | None):
    info, offset, _ = parse_function_source(source, name=function)
    cfg = build_cfg(info, line_offset=offset)
    cfg.source_file = label
    return cfg


def _diff(argv: list[str]) -> int:
    """Entry point for ``cflowchart diff`` -- compare two revisions of a function."""
    from .diff import diff_cfgs, render_diff_text
    from .render import (
        render_diff_dot,
        render_diff_html,
        render_diff_mermaid,
        render_diff_svg,
    )

    parser = argparse.ArgumentParser(
        prog="cflowchart diff",
        description="Compare two versions of a C function as control-flow graphs.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "examples:\n"
            "  cflowchart diff old.c new.c                    # text report\n"
            "  cflowchart diff v1/ctrl.c v2/ctrl.c -f loop    # pick the function\n"
            "  cflowchart diff old.c new.c -F html -o d.html  # side-by-side view\n"
            "  git show HEAD~1:motor.c > /tmp/old.c && "
            "cflowchart diff /tmp/old.c motor.c --fail-on flow\n"
        ),
    )
    parser.add_argument("old", help="previous version of the C file, or '-' for stdin")
    parser.add_argument("new", help="current version of the C file, or '-' for stdin")
    parser.add_argument("-f", "--function", help="function to compare (default: first of the new file)")
    parser.add_argument("-F", "--format", default="text", choices=DIFF_FORMATS,
                        help="output format (default: text)")
    parser.add_argument("-o", "--output", help="output file")
    parser.add_argument("--wrap", type=int, default=46,
                        help="label wrap width in characters (default: 46)")
    parser.add_argument("--splines", default="polyline",
                        choices=("polyline", "ortho", "spline", "line"),
                        help="DOT edge routing (default: polyline)")
    parser.add_argument("--inline-mermaid", action="store_true",
                        help="embed the Mermaid bundle in -F html output (~3.3 MB)")
    parser.add_argument("--fail-on", choices=("none", "change", "flow"), default="none",
                        help="exit 1 when the diff is non-empty: 'change' for any "
                             "difference, 'flow' only when the branch structure moved")
    args = parser.parse_args(argv)

    if args.old == "-" and args.new == "-":
        print("error: only one side can be read from stdin", file=sys.stderr)
        return 2

    old_source, old_label = _read_input(args.old)
    new_source, new_label = _read_input(args.new)

    try:
        new_cfg = _load_cfg(new_source, new_label, args.function)
        old_cfg = _load_cfg(old_source, old_label, args.function or new_cfg.name)
    except (KeyError, IndexError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        if args.function is None:
            print("hint: name the function explicitly with -f", file=sys.stderr)
        return 2

    result = diff_cfgs(old_cfg, new_cfg)

    try:
        if args.format == "text":
            text = render_diff_text(result)
        elif args.format == "json":
            text = json.dumps(result.to_dict(), indent=2, ensure_ascii=False)
        elif args.format == "mermaid":
            text = render_diff_mermaid(result, wrap=args.wrap)
        elif args.format == "dot":
            text = render_diff_dot(result, wrap=args.wrap, splines=args.splines)
        elif args.format == "svg":
            text = render_diff_svg(result, wrap=args.wrap, splines=args.splines)
        else:
            text = render_diff_html(result, wrap=args.wrap,
                                    inline_mermaid=args.inline_mermaid)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.output is None:
        sys.stdout.write(text)
    else:
        print(_emit(text, args.output, f"{new_cfg.name}{_EXT[args.format]}"))

    if args.fail_on == "change" and result.changed:
        return 1
    if args.fail_on == "flow" and result.structure_changed:
        return 1
    return 0


def _doctor() -> int:
    """Report whether this installation can actually do its job.

    Written for the moment after someone unzips the release: the three things
    that can be wrong are the bundled web assets, the tree-sitter extension,
    and Graphviz.  Each is checked by using it, not by looking for a file.
    """
    from .web import ASSETS

    healthy = True
    if getattr(sys, "frozen", False):
        installed_as = "frozen bundle"
    elif any("site-packages" in entry for entry in sys.path):
        installed_as = "installed package"
    else:
        installed_as = "source checkout"
    print(f"cflowchart   {__version__}")
    print(f"python       {sys.version.split()[0]}  ({installed_as})")
    print(f"platform     {sys.platform}")

    mermaid = ASSETS / "mermaid.min.js"
    if (ASSETS / "app.html").is_file() and mermaid.is_file():
        print(f"web assets   ok  ({ASSETS}, mermaid {mermaid.stat().st_size / 1024 / 1024:.1f} MB)")
    else:
        healthy = False
        print(f"web assets   MISSING at {ASSETS}  -- the editor will not render")

    try:
        from importlib.metadata import version as pkg_version

        ts = pkg_version("tree-sitter")
        tsc = pkg_version("tree-sitter-c")
    except Exception:  # metadata is not always bundled; the parse below is the real test
        ts = tsc = "?"

    try:
        info, offset, _ = parse_function_source("int f(int x){ if (x) return 1; return 0; }")
        cfg = build_cfg(info, line_offset=offset)
        print(f"parser       ok  (tree-sitter {ts}, tree-sitter-c {tsc}; "
              f"{len(cfg.nodes)} nodes from a one-line function)")
    except Exception as exc:
        healthy = False
        print(f"parser       FAILED  tree-sitter {ts}/{tsc}: {exc}")

    from .render.dot import _find_dot

    dot_binary = _find_dot()
    if dot_binary:
        print(f"graphviz     ok  ({dot_binary})")
    else:
        print("graphviz     not found  -- only -F svg needs it; "
              "-F mermaid, -F html and `serve` work without it")

    print()
    print("ready" if healthy else "problems found -- see the lines marked FAILED/MISSING")
    return 0 if healthy else 1


def _serve(argv: list[str]) -> int:
    """Entry point for ``cflowchart serve``."""
    from .web import serve

    parser = argparse.ArgumentParser(
        prog="cflowchart serve",
        description="Open the live editor: type C on the left, watch the flowchart.",
    )
    parser.add_argument("-p", "--port", type=int, default=8765,
                        help="port to listen on (default: 8765; the next free port is used if taken)")
    parser.add_argument("--host", default="127.0.0.1",
                        help="interface to bind (default: 127.0.0.1, loopback only)")
    parser.add_argument("--no-browser", action="store_true",
                        help="do not open a browser window")
    parser.add_argument("-q", "--quiet", action="store_true",
                        help="suppress per-request logging")
    args = parser.parse_args(argv)
    return serve(
        host=args.host,
        port=args.port,
        open_browser=not args.no_browser,
        quiet=args.quiet,
    )


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass

    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv and getattr(sys, "frozen", False):
        # Double-clicked from Explorer.  A usage message would flash past in a
        # console that closes with the process; the editor is what a person
        # who double-clicks wants, and it keeps the window open while serving.
        return _serve([])
    if argv and argv[0] == "serve":
        return _serve(argv[1:])
    if argv and argv[0] == "diff":
        return _diff(argv[1:])
    if argv and argv[0] == "doctor":
        return _doctor()

    args = build_arg_parser().parse_args(argv)
    source, label = _read_input(args.source)

    if args.list:
        functions = list_functions(parse_source(source))
        if not functions:
            print("no function definitions found", file=sys.stderr)
            return 1
        print(f"{'#':>3}  {'lines':>11}  signature")
        for position, func in enumerate(functions):
            span = f"{func.start_line}-{func.end_line}"
            print(f"{position:>3}  {span:>11}  {func.signature}")
        return 0

    if args.all:
        if args.output is None:
            print("error: --all requires -o <directory>", file=sys.stderr)
            return 2
        out_dir = Path(args.output)
        out_dir.mkdir(parents=True, exist_ok=True)
        functions = list_functions(parse_source(source))
        if not functions:
            print("no function definitions found", file=sys.stderr)
            return 1
        written = 0
        for func in functions:
            cfg = build_cfg(func)
            cfg.source_file = label
            try:
                text = _render(cfg, args.format, args)
            except RuntimeError as exc:
                print(f"error: {exc}", file=sys.stderr)
                return 1
            path = out_dir / f"{func.name}{_EXT[args.format]}"
            path.write_text(text, encoding="utf-8")
            print(path)
            written += 1
        print(f"\n{written} diagram(s) written to {out_dir}", file=sys.stderr)
        return 0

    try:
        info, offset, _ = parse_function_source(source, name=args.function, index=args.index)
    except (KeyError, IndexError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    cfg = build_cfg(info, line_offset=offset)
    cfg.source_file = label

    if args.stats:
        stats = cfg.statistics()
        print(
            f"{cfg.name}: {stats['nodes']} nodes, {stats['edges']} edges, "
            f"{stats['decisions']} branches, "
            f"{stats.get('loop', 0)} loops, {stats.get('switch', 0)} switches",
            file=sys.stderr,
        )

    if args.check:
        problems = cfg.validate()
        if problems:
            for problem in problems:
                print(f"warning: {problem}", file=sys.stderr)
        else:
            print(f"ok: {cfg.name} looks structurally sound", file=sys.stderr)

    try:
        text = _render(cfg, args.format, args)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.output is None:
        sys.stdout.write(text)
        return 0

    result = _emit(text, args.output, f"{cfg.name}{_EXT[args.format]}")
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
