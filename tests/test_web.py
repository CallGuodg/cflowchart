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
        self.assertEqual(names, ["obc_step", "wait_for_pfc_ready", "obc_status", "obc_fault_task"])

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

    def test_removed_nodes_are_drawn_as_a_separate_cluster(self):
        cfg = flowchart(SOURCE)
        text = render_mermaid(cfg, removed=cfg.nodes[2:4])
        # Ghost ids are prefixed so they can never collide with the live ids.
        self.assertIn('subgraph gone["', text)
        self.assertIn('g0["✕ ', text)
        self.assertIn("classDef dghost", text)
        self.assertIn("class g0,g1 dghost", text)


# Two revisions of one function: the newer one drops the second guard, adds a
# statement and raises a threshold -- one of each change class.
BASELINE = """void guard(int v)
{
    if (v > 48000) {
        trip();
    }
    if (v < 100) {
        fault();
    }
    hold();
}
"""

CURRENT = """void guard(int v)
{
    if (v > 46000) {
        trip();
    }
    count += 1;
    hold();
}
"""


class DiffPayloadTests(unittest.TestCase):
    def test_no_baseline_means_no_comparison(self):
        result = analyse(CURRENT)
        self.assertTrue(result["ok"])
        self.assertIsNone(result["diff"])
        self.assertNotIn("classDef dadded", result["mermaid"])

    def test_summary_counts_each_change_class(self):
        diff = analyse(CURRENT, baseline=BASELINE)["diff"]
        self.assertTrue(diff["comparable"])
        self.assertEqual(diff["summary"]["removed"], 2)
        self.assertEqual(diff["summary"]["added"], 1)
        self.assertEqual(diff["summary"]["changed"], 1)
        self.assertTrue(diff["structure_changed"])
        # The copy-paste report is the CLI one, header included.
        self.assertTrue(diff["text"].startswith("--- <baseline>"))

    def test_changes_point_at_the_new_graph(self):
        diff = analyse(CURRENT, baseline=BASELINE)["diff"]
        added = [c for c in diff["changes"] if c["status"] == "added"][0]
        self.assertIsInstance(added["node_id"], int)
        self.assertEqual(added["new_line"], 6)   # count += 1;
        self.assertIsNone(added["old_line"])

    def test_removed_statements_become_ghosts(self):
        mermaid = analyse(CURRENT, baseline=BASELINE)["mermaid"]
        self.assertIn("subgraph gone", mermaid)
        self.assertIn("✕ fault()", mermaid)
        self.assertIn("classDef dghost", mermaid)

    def test_added_and_changed_nodes_are_highlighted(self):
        mermaid = analyse(CURRENT, baseline=BASELINE)["mermaid"]
        self.assertIn("classDef dadded", mermaid)
        self.assertIn("classDef dchanged", mermaid)
        # The diff colours must out-shout the pale kind palette, otherwise an
        # "added" box looks exactly like a switch/case box.
        self.assertIn("fill:#86efac", mermaid)
        self.assertIn("fill:#fcd34d", mermaid)

    def test_identical_baseline_reports_nothing(self):
        result = analyse(CURRENT, baseline=CURRENT)
        diff = result["diff"]
        self.assertTrue(diff["comparable"])
        self.assertEqual(sum(diff["summary"].values()), diff["summary"]["same"])
        self.assertFalse(diff["structure_changed"])
        self.assertNotIn("classDef dadded", result["mermaid"])

    def test_broken_baseline_keeps_the_diagram(self):
        result = analyse(CURRENT, baseline="int broken( { while")
        self.assertTrue(result["ok"])
        self.assertFalse(result["diff"]["comparable"])
        self.assertIn("基线", result["diff"]["reason"])
        self.assertTrue(result["mermaid"].startswith("flowchart TD"))
        self.assertNotIn("subgraph gone", result["mermaid"])

    def test_baseline_without_the_function_is_reported(self):
        result = analyse(CURRENT, baseline="void other(void) { if (1) { trip(); } }")
        self.assertFalse(result["diff"]["comparable"])
        self.assertIn("guard", result["diff"]["reason"])

    def test_half_typed_code_is_an_error_not_a_crash(self):
        # `break` outside a loop is what a live editor sees constantly; it must
        # come back as ok:false, not as an internal error.
        result = analyse("void f(void) { break; }")
        self.assertFalse(result["ok"])
        self.assertIn("break", result["error"])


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

    def test_render_endpoint_accepts_a_baseline(self):
        body = json.dumps({"source": CURRENT, "baseline": BASELINE}).encode()
        status, _, payload = self.request(
            "POST", "/api/render", body, {"Content-Type": "application/json", "Content-Length": str(len(body))}
        )
        self.assertEqual(status, 200)
        data = json.loads(payload)
        self.assertTrue(data["diff"]["comparable"])
        self.assertIn("subgraph gone", data["mermaid"])

    def test_render_endpoint_ignores_a_non_string_baseline(self):
        body = json.dumps({"source": CURRENT, "baseline": {"nope": 1}}).encode()
        status, _, payload = self.request(
            "POST", "/api/render", body, {"Content-Type": "application/json", "Content-Length": str(len(body))}
        )
        self.assertEqual(status, 200)
        self.assertIsNone(json.loads(payload)["diff"])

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

    def test_rules_endpoint_serves_the_table(self):
        status, headers, payload = self.request("GET", "/api/rules")
        self.assertEqual(status, 200)
        self.assertIn("application/json", headers["Content-Type"])
        data = json.loads(payload)
        keys = {group["key"] for group in data["groups"]}
        self.assertEqual(keys, {"direction", "candidate", "evidence"})
        # The panel explains the rules, so every row has to be printable.
        for group in data["groups"]:
            self.assertTrue(group["title"])
            self.assertTrue(all(isinstance(cell, str) for row in group["rows"] for cell in row))

    def test_render_endpoint_applies_overrides(self):
        body = json.dumps({
            "source": "void f(int a, float *b) { *b = a; }",
            "overrides": {"b": {"dir": "in", "type": "uint16_t"}},
        }).encode()
        status, _, payload = self.request(
            "POST", "/api/render", body, {"Content-Type": "application/json", "Content-Length": str(len(body))}
        )
        self.assertEqual(status, 200)
        data = json.loads(payload)
        self.assertEqual(data["overrides_applied"], 1)
        row = next(item for item in data["interface"]["rows"] if item["name"] == "b")
        self.assertEqual(row["dir"], "in")
        self.assertEqual(row["type"], "uint16_t")
        self.assertNotIn("iovar_out", data["mermaid"])


if __name__ == "__main__":
    unittest.main()
