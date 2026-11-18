"""Tests for the control-flow diff.

The hard part of a diff is not finding differences, it is *not* reporting
noise: every statement whose successor moved because a line was inserted would
otherwise show up as "the branch changed".  Most cases below exist to pin that
distinction down.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cflowchart import diff_cfgs, flowchart, render_diff_text  # noqa: E402
from cflowchart.diff import ADDED, CHANGED, FLOW, REMOVED  # noqa: E402
from cflowchart.render import (  # noqa: E402
    render_diff_dot,
    render_diff_html,
    render_diff_mermaid,
)

BASE = """
int f(int x)
{
    int r = 0;
    if (x > 5) {
        r = 1;
    }
    return r;
}
"""


def compare(old_src: str, new_src: str):
    return diff_cfgs(flowchart(old_src), flowchart(new_src))


def statuses(result) -> dict[str, list]:
    buckets: dict[str, list] = {}
    for change in result.changes:
        if change.status != "same":
            buckets.setdefault(change.status, []).append(change.node)
    return buckets


class TestAlignment(unittest.TestCase):
    def test_identical_source_reports_nothing(self):
        result = compare(BASE, BASE)
        self.assertFalse(result.changed)
        self.assertFalse(result.structure_changed)
        self.assertEqual(statuses(result), {})
        self.assertIn("identical control flow", render_diff_text(result))

    def test_line_shift_and_comments_are_not_changes(self):
        shifted = """
/* a new header comment */
int f(int x)
{
    int r = 0;

    // explain the threshold
    if (x > 5) {
        r = 1;
    }

    return r;
}
"""
        result = compare(BASE, shifted)
        self.assertFalse(result.changed)

    def test_statement_added_in_the_middle_keeps_later_nodes_matched(self):
        new = BASE.replace("    return r;", "    log_it(r);\n    return r;")
        result = compare(BASE, new)
        self.assertEqual([n.label for n in statuses(result)[ADDED]], ["log_it(r)"])
        self.assertNotIn(REMOVED, statuses(result))
        # The statement above it keeps its identity -- only line numbers move.
        self.assertNotIn(FLOW, statuses(result))


class TestClassification(unittest.TestCase):
    def test_threshold_edit_is_text_only(self):
        result = compare(BASE, BASE.replace("x > 5", "x > 9"))
        self.assertTrue(result.changed)
        self.assertFalse(result.structure_changed)

        changed = statuses(result)[CHANGED]
        self.assertEqual(len(changed), 1)
        self.assertIn("x > 9", changed[0].label)
        self.assertIn("unchanged", render_diff_text(result))

    def test_removed_protection_branch_is_structural(self):
        bare = """
int f(int x)
{
    int r = 0;
    r = 1;
    return r;
}
"""
        result = compare(BASE, bare)
        self.assertTrue(result.structure_changed)

        removed = statuses(result)[REMOVED]
        self.assertEqual(len(removed), 1)
        self.assertEqual(removed[0].label, "x > 5")
        self.assertIn("control flow: CHANGED", render_diff_text(result))

    def test_new_else_body_moves_the_branch(self):
        new = BASE.replace("    }\n    return r;", "    } else {\n        r = 2;\n    }\n    return r;")
        result = compare(BASE, new)
        self.assertTrue(result.structure_changed)

        flow = statuses(result)[FLOW]
        self.assertEqual(len(flow), 1)
        self.assertEqual(flow[0].label, "x > 5")
        self.assertEqual([n.label for n in statuses(result)[ADDED]], ["r = 2"])

    def test_added_statement_inside_a_branch_is_not_structural(self):
        new = BASE.replace("        r = 1;", "        r = 1;\n        log_it(x);")
        result = compare(BASE, new)
        self.assertFalse(result.structure_changed)
        self.assertEqual([n.label for n in statuses(result)[ADDED]], ["log_it(x)"])

    def test_added_switch_case_is_structural(self):
        old = "int g(int m){ switch(m){ case 0: a(); break; default: b(); } return 0; }"
        new = (
            "int g(int m){ switch(m){ case 0: a(); break; case 1: c(); break;"
            " default: b(); } return 0; }"
        )
        result = compare(old, new)
        self.assertTrue(result.structure_changed)
        self.assertIn("1", [n.label for n in statuses(result)[ADDED]])

    def test_rewritten_statement_is_paired_not_replaced(self):
        new = BASE.replace("        r = 1;", "        r = 1 + offset;")
        result = compare(BASE, new)
        buckets = statuses(result)
        self.assertEqual(len(buckets[CHANGED]), 1)
        self.assertNotIn(ADDED, buckets)
        self.assertNotIn(REMOVED, buckets)

    def test_replaced_condition_is_a_swap_not_a_text_edit(self):
        # Two unrelated conditions sharing `> x.0f` score 0.54: pairing them
        # would report "the branch condition changed" and hide that one
        # protection branch was dropped and another invented.
        old = "int f(int x){ if (y > 3) { a(); } return 0; }"
        new = "int f(int x){ if (z > 7) { c(); } return 0; }"
        result = compare(old, new)
        buckets = statuses(result)
        self.assertNotIn("y > 3", [n.label for n in buckets[CHANGED]])
        self.assertEqual([n.label for n in buckets[REMOVED]], ["y > 3"])
        self.assertEqual([n.label for n in buckets[ADDED]], ["z > 7"])
        self.assertTrue(result.structure_changed)

    def test_retuned_threshold_still_pairs(self):
        old = "int f(int x){ if (vout > 48.0f) { trip(); } return 0; }"
        new = "int f(int x){ if (vout > 46.0f) { trip(); } return 0; }"
        result = compare(old, new)
        buckets = statuses(result)
        self.assertEqual(len(buckets[CHANGED]), 1)
        self.assertNotIn(ADDED, buckets)
        self.assertFalse(result.structure_changed)

    def test_renamed_function_does_not_crash(self):
        result = compare(BASE, BASE.replace("int f(", "int g("))
        self.assertTrue(result.changed)
        # Only the entry label differs; the body is untouched.
        self.assertFalse(result.structure_changed)


class TestReports(unittest.TestCase):
    def setUp(self):
        self.result = compare(BASE, BASE.replace("x > 5", "x > 9"))

    def test_text_report_has_both_sides_and_line_numbers(self):
        text = render_diff_text(self.result)
        self.assertTrue(text.splitlines()[0].startswith("--- "))
        self.assertTrue(text.splitlines()[1].startswith("+++ "))
        self.assertIn("L5", text)
        self.assertIn("(was: x > 5)", text)

    def test_json_is_serialisable_and_carries_the_verdict(self):
        payload = json.loads(json.dumps(self.result.to_dict()))
        self.assertEqual(payload["function"], "f")
        self.assertTrue(payload["changed"])
        self.assertFalse(payload["structure_changed"])
        self.assertEqual(payload["summary"]["changed"], 1)
        self.assertEqual(payload["new"]["lines"][0] > 0, True)

    def test_mermaid_highlights_the_changed_node(self):
        text = render_diff_mermaid(self.result)
        self.assertIn("dchanged", text)
        self.assertTrue(text.startswith("flowchart TD"))

    def test_mermaid_lists_removals_as_comments(self):
        bare = "\nint f(int x)\n{\n    int r = 0;\n    r = 1;\n    return r;\n}\n"
        text = render_diff_mermaid(compare(BASE, bare))
        self.assertIn("%%   L5  x > 5", text)

    def test_dot_legend_only_appears_when_something_was_removed(self):
        self.assertNotIn("legend", render_diff_dot(self.result))
        bare = "\nint f(int x)\n{\n    int r = 0;\n    r = 1;\n    return r;\n}\n"
        self.assertIn("legend", render_diff_dot(compare(BASE, bare)))

    def test_html_renders_both_diagrams_and_no_placeholders(self):
        page = render_diff_html(self.result)
        self.assertEqual(page.count('class="mermaid"'), 2)
        self.assertIn("changes", page)
        self.assertNotIn("@@", page)
        self.assertIn("text only", page)


class TestCli(unittest.TestCase):
    def _run(self, *args) -> int:
        import contextlib
        import io

        from cflowchart.cli import main

        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return main(list(args))

    def _write(self, directory: str, name: str, text: str) -> str:
        path = Path(directory) / name
        path.write_text(text, encoding="utf-8")
        return str(path)

    def test_fail_on_flow_ignores_a_text_only_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = self._write(tmp, "old.c", BASE)
            new = self._write(tmp, "new.c", BASE.replace("x > 5", "x > 9"))
            self.assertEqual(self._run("diff", old, new, "--fail-on", "flow"), 0)
            self.assertEqual(self._run("diff", old, new, "--fail-on", "change"), 1)

    def test_fail_on_flow_trips_when_a_branch_disappears(self):
        bare = "\nint f(int x)\n{\n    int r = 0;\n    r = 1;\n    return r;\n}\n"
        with tempfile.TemporaryDirectory() as tmp:
            old = self._write(tmp, "old.c", BASE)
            new = self._write(tmp, "new.c", bare)
            self.assertEqual(self._run("diff", old, new, "--fail-on", "flow"), 1)

    def test_missing_function_exits_with_usage_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = self._write(tmp, "old.c", BASE)
            new = self._write(tmp, "new.c", BASE)
            self.assertEqual(self._run("diff", old, new, "-f", "nope"), 2)


if __name__ == "__main__":
    unittest.main()
