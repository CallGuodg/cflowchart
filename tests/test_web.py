"""Tests for the web UI backend and the offline HTML page.

The UI is a thin shell around :func:`cflowchart.web.analyse`; if that function
is right, the page is right.  The HTTP tests exist because the routes are the
one place where a typo turns into a blank screen with no error anywhere.
"""

from __future__ import annotations

import http.client
import json
import sys
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cflowchart import flowchart, render_html, render_mermaid  # noqa: E402
from cflowchart.web import analyse, demo_source, make_server  # noqa: E402

SOURCE = """
void ctrl(int mode, float v)
{
    switch (mode) {
    case 1:
    case 2:
        v = 1.0f;
        break;
    default:
        v = 0.0f;
    }
    if (v > 0.5f) {
        v = 0.5f;
    }
}
"""


class AnalyseTests(unittest.TestCase):
    def test_demo_source_renders(self):
        result = analyse(demo_source())
        self.assertTrue(result["ok"], result.get("error"))
        self.assertEqual(result["function"], "obc_step")
        self.assertGreaterEqual(result["stats"]["nodes"], 10)
        self.assertTrue(result["mermaid"].startswith("flowchart TD"))
        self.assertGreaterEqual(result["elapsed_ms"], 0)

    def test_function_list_is_complete(self):
        result = analyse(demo_source())
        names = [f["name"] for f in result["functions"]]
        self.assertEqual(names, ["obc_step", "wait_for_pfc_ready"])

    def test_explicit_function_selection(self):
        result = analyse(demo_source(), function="wait_for_pfc_ready")
        self.assertTrue(result["ok"])
        self.assertEqual(result["function"], "wait_for_pfc_ready")
        self.assertIsNone(result["note"])

    def test_missing_function_falls_back_instead_of_failing(self):
        # This is what happens when the user edits the buffer into a different
        # function: the remembered name no longer exists.
        result = analyse(SOURCE, function="obc_step")
        self.assertTrue(result["ok"], result.get("error"))
        self.assertEqual(result["function"], "ctrl")
        self.assertIn("ctrl", result["note"])

    def test_broken_source_reports_error(self):
        result = analyse("int broken( { while")
        self.assertFalse(result["ok"])
        self.assertIn("error", result)
        self.assertNotIn("mermaid", result)

    def test_empty_source_reports_error(self):
        self.assertFalse(analyse("   \n\n ")["ok"])

    def test_bare_statements_are_wrapped(self):
        result = analyse("int x = 1; while (x < 3) { x++; }")
        self.assertTrue(result["ok"])
        self.assertGreaterEqual(result["stats"]["decisions"], 1)

    def test_node_spans_are_present(self):
        result = analyse(SOURCE)
        self.assertTrue(all("start_line" in n for n in result["nodes"]))
        self.assertTrue(any(n["start_line"] > 0 for n in result["nodes"]))

    def test_wrap_is_clamped_to_a_sane_range(self):
        for wrap in (1, 5000, "x"):
            with self.subTest(wrap=wrap):
                result = analyse(SOURCE, wrap=wrap)  # type: ignore[arg-type]
                self.assertTrue(result["ok"])

    def test_label_entities_survive_the_payload(self):
        result = analyse("void f(int a){ if (a < 3 && a > 1) { a = 0; } }")
        self.assertIn("#lt;", result["mermaid"])
        self.assertNotIn("< 3", result["mermaid"])


class HtmlOutputTests(unittest.TestCase):
    def cfg(self):
        return flowchart(SOURCE)

    def test_default_page_uses_the_cdn(self):
        page = render_html(self.cfg(), title="ctrl")
        self.assertIn("cdn.jsdelivr.net", page)
        self.assertLess(len(page), 20_000)

    def test_inline_page_embeds_the_bundle_and_drops_the_cdn(self):
        page = render_html(self.cfg(), inline_mermaid=True, mermaid_js="window.mermaid={ready:1};")
        self.assertIn("window.mermaid={ready:1};", page)
        self.assertNotIn("cdn.jsdelivr.net", page)

    def test_inline_page_leaves_no_placeholders(self):
        page = render_html(self.cfg(), inline_mermaid=True, mermaid_js="/*bundle*/")
        for token in ("@@TITLE@@", "@@SUMMARY@@", "@@DIAGRAM@@", "@@BOOTSTRAP@@"):
            self.assertNotIn(token, page)

    def test_title_is_escaped(self):
        page = render_html(self.cfg(), title="<script>x</script>")
        self.assertNotIn("<script>x</script>", page)
        self.assertIn("&lt;script&gt;", page)


class MermaidStylingTests(unittest.TestCase):
    def test_case_edges_are_not_double_labelled(self):
        from cflowchart import EdgeKind

        cfg = flowchart(SOURCE)
        text = render_mermaid(cfg)
        for edge in cfg.edges:
            if edge.kind is EdgeKind.CASE:
                self.assertNotIn(f'|"{edge.label}"|', text)

    def test_class_defs_pin_the_text_colour(self):
        # Without this, a dark Mermaid theme paints #ccc text onto the pale
        # fills and every label disappears.
        text = render_mermaid(flowchart(SOURCE))
        self.assertIn("classDef proc fill:#ffffff", text)
        self.assertIn("color:#1f2937", text)

    def test_no_empty_circle_junction(self):
        self.assertNotIn("(())", render_mermaid(flowchart(SOURCE)))


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = make_server("127.0.0.1", 0, quiet=True)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def request(self, method: str, path: str, body: bytes | None = None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        conn.request(method, path, body=body, headers=headers or {})
        response = conn.getresponse()
        payload = response.read()
        conn.close()
        return response.status, dict(response.getheaders()), payload

    def test_index_is_served(self):
        status, headers, body = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers["Content-Type"])
        self.assertIn(b"cflowchart", body)

    def test_static_assets(self):
        for path, marker in (("/static/app.css", b"--accent"), ("/static/app.js", b"api/render")):
            with self.subTest(path=path):
                status, _, body = self.request("GET", path)
                self.assertEqual(status, 200)
                self.assertIn(marker, body)

    def test_mermaid_bundle_is_served_when_vendored(self):
        status, _, body = self.request("GET", "/vendor/mermaid.min.js")
        if status == 404:
            self.skipTest("vendored Mermaid bundle not present")
        self.assertEqual(status, 200)
        self.assertGreater(len(body), 1_000_000)

    def test_unknown_path_is_404(self):
        self.assertEqual(self.request("GET", "/nope")[0], 404)

    def test_path_traversal_is_404(self):
        for path in ("/static/../web.py", "/static/%2e%2e/web.py", "/vendor/..%2Fapp.js"):
            with self.subTest(path=path):
                self.assertEqual(self.request("GET", path)[0], 404)

    def test_render_endpoint(self):
        body = json.dumps({"source": SOURCE, "wrap": 40}).encode()
        status, headers, payload = self.request(
            "POST", "/api/render", body, {"Content-Type": "application/json", "Content-Length": str(len(body))}
        )
        self.assertEqual(status, 200)
        data = json.loads(payload)
        self.assertTrue(data["ok"])
        self.assertEqual(data["function"], "ctrl")
        self.assertIn("mermaid", data)

    def test_render_endpoint_rejects_garbage(self):
        body = b"not json"
        status, _, _ = self.request(
            "POST", "/api/render", body, {"Content-Type": "application/json", "Content-Length": str(len(body))}
        )
        self.assertEqual(status, 400)

    def test_demo_endpoint(self):
        status, _, payload = self.request("GET", "/api/demo")
        self.assertEqual(status, 200)
        self.assertIn(b"obc_step", payload)


if __name__ == "__main__":
    unittest.main()
