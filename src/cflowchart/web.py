"""Local web UI: type C on the left, watch the flowchart redraw on the right.

The browser never parses C.  Every keystroke is debounced, posted to
``/api/render``, and answered with Mermaid text plus the node table; the page
then hands that text to Mermaid in the browser.  Keeping the analysis on the
server means one implementation of the CFG builder -- the UI cannot drift from
the CLI.

The same endpoint also answers "what changed since the version I was looking
at?".  The page keeps the source of its last render, posts it back as
``baseline``, and gets a graph of the *current* version with the diff painted
onto it, plus a change table for the side panel.  Reviewing an edit and
noticing that a protection branch quietly disappeared is the whole point;
a second side-by-side diagram would only make the reader compare by eye.

Nothing is written to disk and the server binds to loopback by default, so
running it on a work machine does not expose anything to the network.
"""

from __future__ import annotations

import json
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from . import __version__
from .cfg import build_cfg
from .diff import SAME, DiffResult, diff_cfgs, render_diff_text
from .interface import apply_overrides, extract_interface, node_tints, rules_table
from .ir import CFG
from .parser import list_functions, parse_function_source, parse_source
from .render.mermaid import render_mermaid

def _assets_dir() -> Path:
    """Where ``web_assets`` lives, whether running from source or a frozen exe.

    PyInstaller unpacks a one-file build into ``sys._MEIPASS`` and rewrites
    ``__file__`` for modules it extracted, but modules bundled into the PYZ
    keep the original path.  Checking ``_MEIPASS`` explicitly means the UI
    works in both cases without a second code path for the bundled layout.
    """
    base = getattr(sys, "_MEIPASS", None)
    if base:
        candidate = Path(base) / "cflowchart" / "web_assets"
        if candidate.is_dir():
            return candidate
    return Path(__file__).resolve().parent / "web_assets"


ASSETS = _assets_dir()
# A 4 MB C file is already absurd; the baseline doubles what one request
# carries, so the ceiling moves with it.
MAX_BODY = 8 * 1024 * 1024

_CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".c": "text/plain; charset=utf-8",
}

# Only these paths are reachable.  A whitelist is the safest possible answer to
# path traversal: no request string ever touches the filesystem directly.
_ROUTES = {
    "/": "app.html",
    "/index.html": "app.html",
    "/static/app.css": "app.css",
    "/static/app.js": "app.js",
    "/vendor/mermaid.min.js": "mermaid.min.js",
}


def demo_source() -> str:
    """C sample shown in the editor on first load."""
    path = ASSETS / "demo.c"
    if path.is_file():
        return path.read_text(encoding="utf-8")
    return "void control(void) {\n    if (ready) {\n        run();\n    }\n}\n"


def _diff_against(
    baseline: str, new_cfg: CFG, function: str | None
) -> tuple[dict[str, Any], DiffResult | None]:
    """Compare the current graph against an earlier snapshot of the same function.

    Returns ``(payload, result)``.  ``payload`` always carries ``comparable``;
    when that is False the graph is rendered plain and the page explains why
    instead of painting colours that would mean nothing.

    A baseline that no longer parses is not an error the user caused on
    purpose -- it is what the buffer looked like mid-keystroke when they
    pressed refresh.  Say so and keep the diagram.
    """
    try:
        info, offset, _ = parse_function_source(baseline, name=function or new_cfg.name)
    except KeyError:
        wanted = function or new_cfg.name
        return {
            "comparable": False,
            "reason": f"基线版本里没有 {wanted} 这个函数，换一个基线再比",
        }, None
    except (IndexError, ValueError) as exc:
        return {"comparable": False, "reason": f"基线版本已无法解析，未做对比（{exc}）"}, None
    except Exception as exc:  # pragma: no cover - defensive
        return {"comparable": False, "reason": f"基线版本解析失败（{exc}）"}, None

    old_cfg = None
    try:
        old_cfg = build_cfg(info, line_offset=offset)
    except (IndexError, ValueError) as exc:
        return {"comparable": False, "reason": f"基线版本无法构建流程图（{exc}）"}, None
    old_cfg.source_file = "<baseline>"
    if old_cfg.name != new_cfg.name:
        return {
            "comparable": False,
            "reason": f"基线里是 {old_cfg.name}，当前是 {new_cfg.name}，不是同一个函数",
        }, None

    result = diff_cfgs(old_cfg, new_cfg)
    tally = result.counts()
    changes: list[dict[str, Any]] = []
    for change in result.changes:
        if change.status == SAME:
            continue
        changes.append(
            {
                "status": change.status,
                "kind": change.kind.value,
                "reasons": list(change.reasons),
                # `node_id` is the id in the *new* graph, so a row in the
                # side panel can zoom to the box it describes.
                "node_id": change.new.id if change.new is not None else None,
                "old_line": change.old.start_line if change.old else None,
                "new_line": change.new.start_line if change.new else None,
                "old_label": change.old.label if change.old else None,
                "new_label": change.new.label if change.new else None,
            }
        )

    payload = {
        "comparable": True,
        "reason": None,
        "summary": tally,
        "structure_changed": result.structure_changed,
        "changes": changes,
        "old_stats": old_cfg.statistics(),
        "new_stats": new_cfg.statistics(),
        # The same report the CLI prints, so a reviewer can paste it into a
        # commit message or a PR comment without retyping the summary.
        "text": render_diff_text(result),
    }
    return payload, result


def analyse(
    source: str,
    function: str | None = None,
    wrap: int = 46,
    baseline: str | None = None,
    overrides: Any = None,
) -> dict[str, Any]:
    """Build the JSON payload the UI needs for one render.

    Never raises for bad input: a half-typed function is the normal state of an
    editor, so parse failures come back as ``{"ok": false, ...}`` and the page
    keeps showing the last good diagram.

    ``overrides`` carries the user's hand edits from the interface table
    (``{"name": {"dir": "out", "type": "uint16_t"}}``).  They are applied
    before the diagram is rendered, so a row flipped to "输出" turns green in
    the chart as well -- the table and the picture cannot disagree.
    """
    started = time.perf_counter()
    try:
        wrap = max(16, min(int(wrap), 120))
    except (TypeError, ValueError):
        wrap = 46

    if not source.strip():
        return {"ok": False, "error": "编辑器里还没有代码。", "functions": []}

    note: str | None = None
    try:
        info, offset, effective = parse_function_source(source, name=function or None)
        functions = list_functions(parse_source(effective))
    except KeyError:
        # The function the page remembered is gone: the buffer now holds a
        # different function (or a whole new file).  Falling back keeps the
        # diagram live while the user types, instead of freezing on an error
        # that they never caused on purpose.
        try:
            info, offset, effective = parse_function_source(source)
            functions = list_functions(parse_source(effective))
        except (KeyError, IndexError, ValueError) as exc:
            return {"ok": False, "error": str(exc), "functions": _function_summary(source)}
        note = f"上一个函数已不在代码中，已切换到 {info.name}"
    except (IndexError, ValueError) as exc:
        return {"ok": False, "error": str(exc), "functions": _function_summary(source)}
    except Exception as exc:  # pragma: no cover - defensive
        return {"ok": False, "error": f"解析失败: {exc}", "functions": []}

    # Building the graph is the step that actually rejects half-typed code
    # (`break` outside a loop, a `case` with no switch).  It has to be inside
    # the guard: in a live editor those are ordinary intermediate states, not
    # internal errors.
    try:
        cfg = build_cfg(info, line_offset=offset)
    except (IndexError, ValueError) as exc:
        return {"ok": False, "error": str(exc), "functions": _function_summary(source)}
    cfg.source_file = "<editor>"

    # A malformed declaration must never cost the diagram: an interface table
    # is a reading aid, the graph is the deliverable.
    try:
        interface = extract_interface(info, line_offset=offset)
    except Exception:  # pragma: no cover - defensive
        interface = None
    edited = 0
    if interface is not None:
        try:
            edited = apply_overrides(interface, overrides)
        except Exception:  # pragma: no cover - defensive
            # A bad override blob must not cost the table either.
            edited = 0
    tints = node_tints(interface, cfg) if interface is not None else None

    diff: dict[str, Any] | None = None
    highlight: dict[str, list[int]] | None = None
    ghosts = None
    if baseline and baseline.strip():
        try:
            diff, result = _diff_against(baseline, cfg, function)
        except Exception as exc:  # pragma: no cover - defensive
            # A failed comparison must never cost the user the diagram.
            diff, result = {"comparable": False, "reason": f"对比失败（{exc}）"}, None
        if result is not None:
            highlight = result.highlight()
            ghosts = [n for n in result.removed_nodes() if n.label]

    diagram = render_mermaid(
        cfg, wrap=wrap, style=True, highlight=highlight, removed=ghosts, tint=tints
    )

    signature = next((f.signature for f in functions if f.name == info.name), info.signature)
    return {
        "ok": True,
        "function": info.name,
        "signature": signature,
        "start_line": info.start_line - offset,
        "end_line": info.end_line - offset,
        "mermaid": diagram,
        "stats": cfg.statistics(),
        "warnings": cfg.validate(),
        "diff": diff,
        "interface": interface.to_dict() if interface is not None else None,
        # Echoed back so the page knows its edits landed, and how many did.
        "overrides_applied": edited,
        "nodes": [
            {"id": n.id, "kind": n.kind.value, "start_line": n.start_line, "end_line": n.end_line}
            for n in cfg.nodes
        ],
        "functions": [
            {
                "name": f.name,
                "signature": f.signature,
                "start_line": f.start_line - offset,
                "end_line": f.end_line - offset,
            }
            for f in functions
        ],
        "elapsed_ms": round((time.perf_counter() - started) * 1000, 1),
        "note": note,
    }


def _function_summary(source: str) -> list[dict[str, Any]]:
    """Best-effort function list for the error path (keeps the selector usable)."""
    try:
        return [
            {"name": f.name, "signature": f.signature,
             "start_line": f.start_line, "end_line": f.end_line}
            for f in list_functions(parse_source(source))
        ]
    except Exception:
        return []


class _Handler(BaseHTTPRequestHandler):
    server_version = f"cflowchart/{__version__}"
    quiet = False

    # -- plumbing ---------------------------------------------------------
    def log_message(self, fmt: str, *args: Any) -> None:
        if not self.quiet:
            super().log_message(fmt, *args)

    def _send(self, body: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send(body, "application/json; charset=utf-8", status)

    def _send_asset(self, filename: str) -> None:
        path = ASSETS / filename
        if not path.is_file():
            self._send(b"asset not found", "text/plain; charset=utf-8", 404)
            return
        content_type = _CONTENT_TYPES.get(path.suffix, "application/octet-stream")
        self._send(path.read_bytes(), content_type)

    # -- routing ----------------------------------------------------------
    def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        route = self.path.split("?", 1)[0]
        if route in _ROUTES:
            self._send_asset(_ROUTES[route])
            return
        if route == "/api/demo":
            self._send_json({"ok": True, "source": demo_source()})
            return
        if route == "/api/health":
            self._send_json({"ok": True, "version": __version__})
            return
        if route == "/api/rules":
            # The interface rules are data, not prose: the page renders the
            # same table the scanner walks, so documentation cannot drift.
            self._send_json({"ok": True, "groups": rules_table()})
            return
        self._send(b"not found", "text/plain; charset=utf-8", 404)

    def do_POST(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        route = self.path.split("?", 1)[0]
        if route != "/api/render":
            self._send(b"not found", "text/plain; charset=utf-8", 404)
            return

        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0:
            self._send_json({"ok": False, "error": "空请求"}, 400)
            return
        if length > MAX_BODY:
            self._send_json({"ok": False, "error": "源码过大"}, 413)
            return

        raw = self.rfile.read(length)
        try:
            request = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json({"ok": False, "error": "请求不是合法的 JSON"}, 400)
            return

        try:
            baseline = request.get("baseline")
            payload = analyse(
                str(request.get("source", "")),
                function=request.get("function") or None,
                wrap=request.get("wrap", 46),
                baseline=baseline if isinstance(baseline, str) else None,
                overrides=request.get("overrides"),
            )
        except Exception as exc:  # pragma: no cover - last-resort guard
            # analyse() is defensive, so this means a bug in our own code.  Say
            # so in the UI instead of dropping the connection mid-render.
            self._send_json({"ok": False, "error": f"内部错误: {exc}", "functions": []}, 500)
            return
        self._send_json(payload)


def make_server(
    host: str = "127.0.0.1", port: int = 8765, quiet: bool = False
) -> ThreadingHTTPServer:
    """Create (but do not start) the UI server.

    Passing port 0 asks the OS for a free port, which is what the tests use.
    """
    _Handler.quiet = quiet
    httpd = ThreadingHTTPServer((host, port), _Handler)
    httpd.daemon_threads = True
    return httpd


def serve(
    host: str = "127.0.0.1",
    port: int = 8765,
    open_browser: bool = True,
    quiet: bool = False,
    attempts: int = 10,
) -> int:
    """Run the UI until interrupted.  Returns a process exit code."""
    _Handler.quiet = quiet

    httpd = None
    last_error: OSError | None = None
    for offset in range(attempts):
        try:
            httpd = make_server(host, port + offset)
            break
        except OSError as exc:
            last_error = exc
    if httpd is None:
        print(f"error: could not bind {host}:{port} .. {host}:{port + attempts - 1}: {last_error}")
        return 1

    actual_port = httpd.server_address[1]
    # Binding 0.0.0.0 is the deployment case: the useful address to open is
    # loopback, not "0.0.0.0", which looks clickable and is not.
    display = "127.0.0.1" if host in ("0.0.0.0", "::", "") else host
    url = f"http://{display}:{actual_port}/"
    print(f"cflowchart web ui  ->  {url}")
    if display != host:
        print(f"listening on {host}:{actual_port} (reachable from other machines)")
    if not (ASSETS / "mermaid.min.js").is_file():
        print("warning: Mermaid bundle missing; the page will fall back to the CDN")
    print("press Ctrl+C to stop")

    if open_browser:
        threading.Thread(
            target=lambda: (time.sleep(0.4), webbrowser.open(url)), daemon=True
        ).start()

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        httpd.server_close()
    return 0
