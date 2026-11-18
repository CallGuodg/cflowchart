"""Local web UI: type C on the left, watch the flowchart redraw on the right.

The browser never parses C.  Every keystroke is debounced, posted to
``/api/render``, and answered with Mermaid text plus the node table; the page
then hands that text to Mermaid in the browser.  Keeping the analysis on the
server means one implementation of the CFG builder -- the UI cannot drift from
the CLI.

Nothing is written to disk and the server binds to loopback by default, so
running it on a work machine does not expose anything to the network.
"""

from __future__ import annotations

import json
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from . import __version__
from .cfg import build_cfg
from .parser import list_functions, parse_function_source, parse_source
from .render.mermaid import render_mermaid

ASSETS = Path(__file__).resolve().parent / "web_assets"
MAX_BODY = 4 * 1024 * 1024  # a 4 MB C file is already absurd; refuse anything bigger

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


def analyse(source: str, function: str | None = None, wrap: int = 46) -> dict[str, Any]:
    """Build the JSON payload the UI needs for one render.

    Never raises for bad input: a half-typed function is the normal state of an
    editor, so parse failures come back as ``{"ok": false, ...}`` and the page
    keeps showing the last good diagram.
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

    cfg = build_cfg(info, line_offset=offset)
    cfg.source_file = "<editor>"
    diagram = render_mermaid(cfg, wrap=wrap, style=True)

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
            payload = analyse(
                str(request.get("source", "")),
                function=request.get("function") or None,
                wrap=request.get("wrap", 46),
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
    url = f"http://{host}:{actual_port}/"
    print(f"cflowchart web ui  ->  {url}")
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
