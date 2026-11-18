"""Tests for CFG construction.

Each test pins down a control-flow shape that a naive parser gets wrong.
Run with:  python -m unittest discover -s tests -v
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cflowchart import EdgeKind, NodeKind, flowchart, render_dot, render_mermaid  # noqa: E402


def labels(cfg) -> list[str]:
    return [n.label for n in cfg.nodes]


def find(cfg, kind: NodeKind, contains: str | None = None):
    for node in cfg.nodes:
        if node.kind is not kind:
            continue
        if contains is None or contains in node.label:
            return node
    raise AssertionError(f"no {kind.value} node matching {contains!r} in {labels(cfg)}")


def has_edge(cfg, src: int, dst: int, kind: EdgeKind | None = None) -> bool:
    for edge in cfg.edges:
        if edge.src == src and edge.dst == dst:
            if kind is None or edge.kind is kind:
                return True
    return False


def edges_of(cfg, node_id: int, kind: EdgeKind | None = None):
    return [e for e in cfg.edges if e.src == node_id and (kind is None or e.kind is kind)]


class BasicStructureTests(unittest.TestCase):
    def test_if_else_creates_two_branches(self):
        cfg = flowchart("void f(int a){ if (a > 0) { x = 1; } else { x = 2; } }")
        decision = find(cfg, NodeKind.DECISION, "a > 0")
        true_edge = edges_of(cfg, decision.id, EdgeKind.TRUE)
        false_edge = edges_of(cfg, decision.id, EdgeKind.FALSE)
        self.assertEqual(len(true_edge), 1)
        self.assertEqual(len(false_edge), 1)
        self.assertIn("x = 1", cfg.node(true_edge[0].dst).label)
        self.assertIn("x = 2", cfg.node(false_edge[0].dst).label)

    def test_if_without_else_merges(self):
        cfg = flowchart("void f(int a){ if (a) { x = 1; } y = 2; }")
        # The false edge must land on a merge node that continues to `y = 2`.
        decision = find(cfg, NodeKind.DECISION)
        false_edge = edges_of(cfg, decision.id, EdgeKind.FALSE)[0]
        merge = cfg.node(false_edge.dst)
        self.assertIs(merge.kind, NodeKind.MERGE)
        afterwards = edges_of(cfg, merge.id)
        self.assertTrue(any("y = 2" in cfg.node(e.dst).label for e in afterwards))

    def test_entry_and_exit_exist(self):
        cfg = flowchart("void f(void){ work(); }")
        self.assertIs(cfg.nodes[0].kind, NodeKind.ENTRY)
        self.assertTrue(any(n.kind is NodeKind.EXIT for n in cfg.nodes))


class LoopTests(unittest.TestCase):
    def test_for_loop_has_back_edge(self):
        cfg = flowchart("void f(void){ for (int i = 0; i < 10; i++) { work(); } }")
        loop = find(cfg, NodeKind.LOOP, "i < 10")
        back = [e for e in cfg.edges if e.kind is EdgeKind.BACK and e.dst == loop.id]
        self.assertEqual(len(back), 1, "loop must have exactly one back edge")

    def test_while_loop_continue_targets_condition(self):
        cfg = flowchart("void f(void){ while (a) { if (b) { continue; } work(); } }")
        loop = find(cfg, NodeKind.LOOP, "a")
        # `continue` is resolved into a back edge to the loop head.
        back = [e for e in cfg.edges if e.kind is EdgeKind.BACK]
        self.assertEqual(len(back), 1)
        self.assertEqual(back[0].dst, loop.id)

    def test_do_while_checks_condition_after_body(self):
        cfg = flowchart("void f(void){ do { x++; } while (x < 10); }")
        loop = find(cfg, NodeKind.LOOP, "x < 10")
        back = [e for e in cfg.edges if e.kind is EdgeKind.BACK]
        self.assertEqual(len(back), 1)
        self.assertEqual(back[0].src, loop.id, "do-while back edge starts at the condition")

    def test_break_binds_to_innermost_loop(self):
        cfg = flowchart(
            "void f(void){ for (;;) { while (a) { break; } work(); } }"
        )
        inner = find(cfg, NodeKind.LOOP, "a")
        outer = [n for n in cfg.nodes if n.kind is NodeKind.LOOP and n.id != inner.id][0]
        breaks = [e for e in cfg.edges if e.kind is EdgeKind.BREAK]
        self.assertEqual(len(breaks), 1)
        # The break must leave the inner while loop, not the outer for.
        self.assertNotEqual(breaks[0].dst, outer.id)

    def test_nested_loop_back_edges_count(self):
        cfg = flowchart("void f(void){ for (;;) { while (a) { work(); } } }")
        backs = [e for e in cfg.edges if e.kind is EdgeKind.BACK]
        self.assertEqual(len(backs), 2)


class SwitchTests(unittest.TestCase):
    def test_empty_case_falls_through(self):
        cfg = flowchart(
            "void f(int m){ switch (m) { case 0: case 1: a(); break; default: b(); } }"
        )
        cases = [n for n in cfg.nodes if n.kind is NodeKind.CASE]
        self.assertEqual(len(cases), 3, "expected case 0, case 1 and default")
        fallthrough = [e for e in cfg.edges if e.kind is EdgeKind.FALLTHROUGH]
        self.assertEqual(len(fallthrough), 1)
        self.assertEqual(cfg.node(fallthrough[0].src).label, "0")
        self.assertEqual(cfg.node(fallthrough[0].dst).label, "1")

    def test_break_leaves_switch_not_loop(self):
        cfg = flowchart(
            "void f(int m){ while (a) { switch (m) { case 0: break; } work(); } }"
        )
        loop = find(cfg, NodeKind.LOOP, "a")
        breaks = [e for e in cfg.edges if e.kind is EdgeKind.BREAK]
        self.assertEqual(len(breaks), 1)
        self.assertNotEqual(breaks[0].dst, loop.id)

    def test_switch_without_default_gets_fallthrough_out(self):
        cfg = flowchart("void f(int m){ switch (m) { case 0: a(); break; } }")
        switch = find(cfg, NodeKind.SWITCH)
        self.assertTrue(any(e.src == switch.id for e in cfg.edges))

    def test_case_body_is_not_duplicated(self):
        """Regression: the case value used to be re-emitted as a process node."""
        cfg = flowchart("void f(int m){ switch (m) { case 7: a(); break; } }")
        processes = [n for n in cfg.nodes if n.kind is NodeKind.PROCESS]
        self.assertFalse(
            any(n.label.strip() == "7" for n in processes),
            "case selector leaked into the body as a statement",
        )


class JumpTests(unittest.TestCase):
    def test_forward_goto_resolves(self):
        cfg = flowchart("void f(void){ goto done; x = 1; done: y = 2; }")
        gotos = [n for n in cfg.nodes if n.label.startswith("goto")]
        self.assertEqual(len(gotos), 1)
        goto_edges = [e for e in cfg.edges if e.kind is EdgeKind.GOTO]
        self.assertEqual(len(goto_edges), 1)
        self.assertIs(cfg.node(goto_edges[0].dst).kind, NodeKind.LABEL)

    def test_code_after_label_is_kept(self):
        """Regression: statements after a return-then-label were dropped."""
        cfg = flowchart(
            "int f(void){ return 0; cleanup: x = 1; y = 2; return -1; }"
        )
        self.assertTrue(any("x = 1" in n.label for n in cfg.nodes), labels(cfg))
        self.assertTrue(any("y = 2" in n.label for n in cfg.nodes), labels(cfg))

    def test_backward_goto_resolves(self):
        cfg = flowchart("void f(void){ again: work(); goto again; }")
        goto_edges = [e for e in cfg.edges if e.kind is EdgeKind.GOTO]
        self.assertEqual(len(goto_edges), 1)

    def test_multiple_returns_share_exit(self):
        cfg = flowchart("int f(int a){ if (a) { return 1; } return 2; }")
        exit_node = [n for n in cfg.nodes if n.kind is NodeKind.EXIT][0]
        incoming = [e for e in cfg.edges if e.dst == exit_node.id]
        self.assertEqual(len(incoming), 2)


class RobustnessTests(unittest.TestCase):
    def test_comments_do_not_become_nodes(self):
        """Regression: comments were emitted as process boxes."""
        cfg = flowchart("void f(void){ /* note */ work(); // trailing\n }")
        self.assertFalse(
            any("/*" in n.label or "//" in n.label for n in cfg.nodes),
            f"comment leaked into graph: {labels(cfg)}",
        )

    def test_vendor_extensions_do_not_break_parse(self):
        code = """
        __interrupt void isr_adc(void)
        {
            #pragma CODE_SECTION(isr_adc, ".isr")
            if (flag) { flag = 0; }
        }
        """
        cfg = flowchart(code)
        self.assertTrue(any(n.kind is NodeKind.DECISION for n in cfg.nodes))

    def test_bare_statement_block_is_wrapped(self):
        cfg = flowchart("if (a) { b(); }\nwhile (c) { d(); }")
        self.assertTrue(any(n.kind is NodeKind.DECISION for n in cfg.nodes))
        self.assertTrue(any(n.kind is NodeKind.LOOP for n in cfg.nodes))

    def test_empty_function(self):
        cfg = flowchart("void f(void) { }")
        self.assertEqual(cfg.validate(), [])

    def test_unknown_function_name_raises(self):
        with self.assertRaises(KeyError):
            flowchart("void f(void) { }", function="nope")


class RendererTests(unittest.TestCase):
    def setUp(self):
        self.cfg = flowchart("int f(int a){ if (a > 1) { return 1; } return 0; }")

    def test_dot_is_wellformed(self):
        dot = render_dot(self.cfg)
        self.assertTrue(dot.startswith("digraph"))
        self.assertEqual(dot.count("{"), dot.count("}"))
        self.assertIn("shape=diamond", dot)

    def test_dot_escapes_quotes(self):
        cfg = flowchart('void f(void){ puts("hi"); }')
        dot = render_dot(cfg)
        self.assertNotIn('label="puts("hi")"', dot)

    def test_dot_newlines_are_single_escaped(self):
        """Regression: line breaks were double escaped into a literal backslash-n."""
        cfg = flowchart("void f(void){ a_very_long_function_name_that_wraps(); }", )
        dot = render_dot(cfg, wrap=10)
        self.assertNotIn("\\\\n", dot)

    def test_mermaid_starts_with_flowchart(self):
        text = render_mermaid(self.cfg)
        self.assertTrue(text.startswith("flowchart TD"))
        self.assertIn("-->", text)

    def test_mermaid_escapes_angle_brackets_in_short_labels(self):
        """Regression: short labels skipped escaping, so `<` broke the diagram.

        Mermaid treats label content as HTML-ish, so a raw `<` from
        `if (a < 3)` aborts rendering with "Syntax error in text".
        """
        cfg = flowchart("void f(int a){ if (a < 3) { x = 1; } }")
        text = render_mermaid(cfg)
        self.assertIn("#lt;", text)
        self.assertNotIn('{"a < 3"}', text)

    def test_mermaid_merge_node_is_not_an_empty_circle(self):
        """Regression: `n1(())` is rejected by Mermaid's parser."""
        cfg = flowchart("void f(int a){ if (a) { x = 1; } }")
        text = render_mermaid(cfg)
        self.assertNotIn("(())", text)
        self.assertIn(("(" * 2), text)

    def test_mermaid_escapes_quotes(self):
        cfg = flowchart('void f(void){ puts("hi <there>"); }')
        text = render_mermaid(cfg)
        self.assertNotIn('["puts("', text)

    def test_validate_reports_nothing_for_clean_graph(self):
        self.assertEqual(self.cfg.validate(), [])


class ExampleFileTests(unittest.TestCase):
    """The bundled example must stay structurally sound."""

    def test_all_example_functions_validate(self):
        from cflowchart import build_cfg, list_functions, parse_source

        sample = Path(__file__).resolve().parents[1] / "examples" / "obc_control.c"
        if not sample.is_file():
            self.skipTest("example file missing")
        source = sample.read_text(encoding="utf-8")
        functions = list_functions(parse_source(source))
        self.assertGreaterEqual(len(functions), 4)
        for func in functions:
            cfg = build_cfg(func)
            self.assertEqual(cfg.validate(), [], f"{func.name} is malformed")


if __name__ == "__main__":
    unittest.main(verbosity=2)
