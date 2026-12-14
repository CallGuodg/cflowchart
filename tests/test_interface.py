"""Tests for the interface-variable extraction.

The rules worth locking down are the ones that decide *direction*, because
that is the only part with a judgement call in it: writing through a pointer
is an output, rebinding the pointer is not, and a name that never appears is
not an input just because it is in the signature.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cflowchart.cfg import build_cfg  # noqa: E402
from cflowchart.interface import (  # noqa: E402
    CANDIDATE_RULES,
    DIRECTION_RULES,
    DIRECTIONS,
    LOCAL_FORMS,
    MAX_TYPE_LEN,
    WRITE_FORMS,
    Facts,
    classify,
    extract_interface,
    mentions,
    node_tints,
    rules_table,
)
from cflowchart.parser import parse_function_source  # noqa: E402
from cflowchart.render.mermaid import render_mermaid  # noqa: E402
from cflowchart.web import analyse  # noqa: E402


def interface_of(source: str, name: str | None = None):
    info, offset, _ = parse_function_source(source, name=name)
    return extract_interface(info, offset)


def dirs(source: str) -> dict[str, str]:
    iface = interface_of(source)
    return {param.name: param.direction for param in iface.params}


class DirectionTests(unittest.TestCase):
    def test_a_plain_parameter_is_an_input(self):
        self.assertEqual(
            dirs("void f(int a, float b) { int c = a + (int) b; (void) c; }"),
            {"a": "in", "b": "in"},
        )

    def test_writing_through_a_pointer_makes_it_an_output(self):
        self.assertEqual(
            dirs("void f(float *err) { *err = 1.0f; }"),
            {"err": "out"},
        )

    def test_read_then_written_is_read_write(self):
        self.assertEqual(
            dirs("void f(int *acc) { if (*acc < 10) { *acc += 1; } }"),
            {"acc": "inout"},
        )

    def test_member_and_index_writes_count_as_outputs(self):
        self.assertEqual(
            dirs("void f(struct cfg *c, int *buf) { c->limit = 3; buf[0] = 1; }"),
            {"c": "out", "buf": "out"},
        )

    def test_increment_through_a_pointer_reads_and_writes(self):
        self.assertEqual(dirs("void f(int *count) { (*count)++; }"), {"count": "inout"})

    def test_compound_assignment_reads_the_pointee(self):
        # `*acc += 1` is a read-modify-write of the caller's value, even though
        # the parameter name never appears on its own.
        self.assertEqual(dirs("void f(int *acc) { *acc += 1; }"), {"acc": "inout"})

    def test_incrementing_a_value_parameter_is_not_an_output(self):
        # `n++` touches the local copy; the caller sees nothing.
        params = interface_of("void f(int n) { n++; (void) n; }").params
        self.assertEqual(params[0].direction, "in")
        self.assertTrue(params[0].local_write)

    def test_rebinding_the_pointer_is_not_an_output(self):
        # `p = q` moves the local copy; the caller's memory never changes.
        params = interface_of("int f(int *p, int *q) { p = q; return *p; }").params
        by_name = {param.name: param for param in params}
        self.assertEqual(by_name["p"].direction, "in")
        self.assertTrue(by_name["p"].local_write)
        self.assertIn("不影响调用方", by_name["p"].note())

    def test_a_write_to_a_by_value_struct_is_local(self):
        params = interface_of("void f(struct cfg c) { c.limit = 3; }").params
        self.assertEqual(params[0].direction, "unused")
        self.assertTrue(params[0].local_write)

    def test_a_parameter_never_used_is_marked_unused(self):
        params = interface_of("void f(int used, int stale) { (void) used; }").params
        by_name = {param.name: param for param in params}
        self.assertEqual(by_name["stale"].direction, "unused")
        self.assertEqual(by_name["stale"].label, "未使用")

    def test_output_wins_over_input_when_both_apply(self):
        # A node that both reads and writes a parameter is still "where data
        # leaves the function", which is what the colour has to say.
        info, offset, _ = parse_function_source("void f(int *p) { *p = *p + 1; }")
        iface = extract_interface(info, offset)
        cfg = build_cfg(info, line_offset=offset)
        tints = node_tints(iface, cfg)
        write_node = next(n for n in cfg.nodes if n.label.startswith("*p ="))
        self.assertEqual(tints.get(write_node.id), "both")


class TypeTests(unittest.TestCase):
    def test_qualifiers_and_pointers_survive(self):
        params = interface_of("void f(const char *name, char **argv) { (void) name; (void) argv; }").params
        self.assertEqual([param.type for param in params], ["const char *", "char **"])

    def test_struct_pointer_keeps_its_tag(self):
        params = interface_of("void f(struct cfg *c) { c->x = 1; }").params
        self.assertEqual(params[0].type, "struct cfg *")

    def test_array_and_function_pointer_declarations(self):
        params = interface_of(
            "void f(int arr[4], void (*cb)(int)) { arr[0] = 1; cb(0); }"
        ).params
        self.assertEqual([param.type for param in params], ["int[4]", "void (*)(int)"])

    def test_void_parameter_list_is_empty(self):
        self.assertEqual(interface_of("void f(void) { }").params, [])


class ReturnTests(unittest.TestCase):
    def test_return_value_is_the_output_row(self):
        iface = interface_of("int f(int a) { if (a) { return 1; } return a; }")
        rows = iface.to_row_set()
        self.assertEqual(rows[-1]["name"], "return")
        self.assertEqual(rows[-1]["dir"], "out")
        self.assertEqual(rows[-1]["type"], "int")
        self.assertIn("1", rows[-1]["note"])

    def test_void_function_has_no_return_row(self):
        iface = interface_of("void f(int a) { (void) a; return; }")
        self.assertFalse(iface.returns_value)
        self.assertEqual([row["name"] for row in iface.to_row_set()], ["a"])

    def test_a_function_without_parameters_or_value_produces_no_rows(self):
        self.assertEqual(interface_of("void f(void) { }").to_row_set(), [])


class RowTests(unittest.TestCase):
    def test_rows_carry_labels_the_table_can_print(self):
        rows = interface_of(
            "int f(int in, float *out, int *rw) { *out = 1; *rw += in; return 0; }"
        ).to_row_set()
        labels = {row["name"]: row["label"] for row in rows}
        self.assertEqual(labels["in"], "输入")
        self.assertEqual(labels["out"], "输出")
        self.assertEqual(labels["rw"], "读写")

    def test_line_numbers_follow_a_wrapped_snippet(self):
        # A bare statement block is wrapped in a synthetic function; the table
        # must still point at the line the user pasted.
        snippet = analyse("if (x) {\n    *p = 1;\n}\n")
        self.assertTrue(snippet["ok"])
        self.assertEqual(snippet["interface"]["params"], [])

        wrapped = analyse("int f(int a)\n{\n    return a;\n}\n")
        # Row points at the first use, which is line 3 for the pasted text --
        # not line 4, which is where it would be inside the wrapper.
        self.assertEqual(wrapped["interface"]["rows"][0]["line"], 3)


class ExternalTests(unittest.TestCase):
    """The boundary is not the parameter list.

    Control code keeps its state at file scope: a twenty-line task with no
    arguments still reads three globals and writes two.  Everything the
    function does not define itself is therefore an interface candidate.
    """

    def test_a_function_with_no_arguments_still_has_rows(self):
        rows = {row["name"]: row for row in
                interface_of("void task(void) { if (g_raw > 100) { g_out = g_raw; } }").to_row_set()}
        self.assertEqual(rows["g_raw"]["dir"], "in")
        self.assertEqual(rows["g_out"]["dir"], "out")
        self.assertEqual(rows["g_raw"]["origin"], "extern")

    def test_file_scope_declaration_supplies_the_type(self):
        source = "static float g_temp;\nvoid task(void) { g_temp = 1.0f; }"
        row = interface_of(source).to_row_set()[0]
        self.assertEqual(row["name"], "g_temp")
        self.assertEqual(row["type"], "static float")
        self.assertEqual(row["origin"], "file")
        self.assertEqual(row["origin_label"], "文件级")

    def test_the_type_stays_unknown_when_the_declaration_is_elsewhere(self):
        row = interface_of("void task(void) { g_ready = 1; }").to_row_set()[0]
        self.assertEqual(row["type"], "—")
        self.assertEqual(row["origin_label"], "外部")

    def test_member_write_on_an_external_is_an_output(self):
        # Shared state really changes here, unlike the parameter case below.
        row = interface_of("void task(void) { cfg_global.limit = 5; }").to_row_set()[0]
        self.assertEqual(row["name"], "cfg_global")
        self.assertEqual(row["dir"], "out")

    def test_member_write_on_a_by_value_parameter_stays_local(self):
        params = interface_of("void task(struct cfg c) { c.limit = 5; }").params
        self.assertEqual(params[0].direction, "unused")

    def test_called_functions_are_not_variables(self):
        names = [row["name"] for row in interface_of(
            "void task(void) { pfc_status(); g_x = helper(); }").to_row_set()]
        self.assertEqual(names, ["g_x"])

    def test_constants_and_macros_are_skipped(self):
        source = ("#define OCP_LIMIT 18.5f\n"
                  "void task(void) { if (g_v > OCP_LIMIT) { g_flag = FAULT_OCP; } }")
        names = [row["name"] for row in interface_of(source).to_row_set()]
        self.assertEqual(names, ["g_v", "g_flag"])

    def test_locals_are_not_the_interface(self):
        source = ("void task(void) { int i; float sum = 0;\n"
                  "  for (i = 0; i < 4; i++) { sum += i; }\n"
                  "  g_avg = sum; }")
        names = [row["name"] for row in interface_of(source).to_row_set()]
        self.assertEqual(names, ["g_avg"])

    def test_an_index_is_read_not_written(self):
        rows = {row["name"]: row["dir"] for row in
                interface_of("void task(void) { buf[idx] = 1; }").to_row_set()}
        self.assertEqual(rows["buf"], "out")
        self.assertEqual(rows["idx"], "in")

    def test_address_handed_to_a_callee_is_flagged(self):
        rows = interface_of("void task(void) { Adc_Read(&g_sample, 1); }").to_row_set()
        row = next(item for item in rows if item["name"] == "g_sample")
        self.assertEqual(row["dir"], "in")
        self.assertIn("Adc_Read()", row["note"])
        self.assertIn("可能被写", row["note"])

    def test_parameters_come_before_externals(self):
        rows = interface_of("void task(int a) { g_x = a; }").to_row_set()
        self.assertEqual([row["name"] for row in rows], ["a", "g_x"])

    def test_diagram_tints_follow_externals(self):
        info, offset, _ = parse_function_source(
            "void task(void) { if (g_raw > 1) { g_out = g_raw; } }")
        iface = extract_interface(info, offset)
        cfg = build_cfg(info, line_offset=offset)
        tints = node_tints(iface, cfg)
        # The assignment touches an output and an input; the write wins, the
        # same precedence the parameter tinting uses.
        write_node = next(node for node in cfg.nodes if "g_out = g_raw" in (node.label or ""))
        self.assertEqual(tints.get(write_node.id), "out")
        self.assertIn("in", tints.values())

    def test_the_payload_exposes_both_groups(self):
        result = analyse("void task(void) { g_raw = 1; }")
        payload = result["interface"]
        self.assertEqual(payload["params"], [])
        self.assertEqual(payload["extern_count"], 1)
        self.assertEqual(payload["rows"][0]["name"], "g_raw")


class TintTests(unittest.TestCase):
    SOURCE = """
int ctrl(int target, float *err, int *gain)
{
    *err = 0.0f;
    if (target > 100) {
        return -1;
    }
    *gain = target * 2;
    return 0;
}
"""

    BOTH = """
int clamp(int *level, int max)
{
    if (*level > max) {
        *level = max;
    }
    return *level;
}
"""

    def tints(self, source):
        info, offset, _ = parse_function_source(source)
        iface = extract_interface(info, offset)
        cfg = build_cfg(info, line_offset=offset)
        return iface, cfg, node_tints(iface, cfg)

    def test_nodes_are_tinted_by_the_variables_they_touch(self):
        _, cfg, tints = self.tints(self.SOURCE)
        kinds = {cfg.node(node_id).kind.value: level for node_id, level in tints.items()}
        self.assertEqual(kinds.get("decision"), "in")
        self.assertIn("out", kinds.values())

    def test_a_read_write_parameter_tints_its_nodes_as_both(self):
        _, cfg, tints = self.tints(self.BOTH)
        labels = {cfg.node(node_id).label: level for node_id, level in tints.items()}
        self.assertEqual(labels.get("*level = max"), "both")
        self.assertEqual(labels.get("*level > max"), "both")

    def test_terminators_are_left_alone(self):
        _, _, tints = self.tints(self.SOURCE)
        self.assertNotIn(0, tints)  # entry carries the signature
        self.assertNotIn(1, tints)  # exit

    def test_whole_identifier_match_only(self):
        self.assertTrue(mentions("if (out > 0)", "out"))
        self.assertFalse(mentions("outer = out2;", "out"))

    def test_mermaid_declares_the_tint_classes(self):
        _, cfg, tints = self.tints(self.BOTH)
        text = render_mermaid(cfg, tint=tints)
        self.assertIn("classDef iovar_both", text)

    def test_mermaid_uses_the_three_directions(self):
        _, cfg, tints = self.tints(self.SOURCE)
        text = render_mermaid(cfg, tint=tints)
        self.assertIn("classDef iovar_in", text)
        self.assertIn("classDef iovar_out", text)

    def test_a_diff_wins_over_a_tint_for_the_same_node(self):
        _, cfg, tints = self.tints(self.SOURCE)
        target = next(iter(tints))
        text = render_mermaid(cfg, highlight={"added": [target]}, tint=tints)
        self.assertIn(f"class n{target} dadded", text)
        self.assertNotIn(f"n{target} iovar_", text)


class RuleTableTests(unittest.TestCase):
    """The rules are data.

    The point of the tables is that changing behaviour is a one-row edit, so
    the tests pin the shape of the tables rather than the outcome of each rule:
    unique keys, a direction the UI knows, and a catch-all at the end so the
    classifier can never fall through.
    """

    def test_direction_rules_are_unique_and_ordered(self):
        keys = [rule.key for rule in DIRECTION_RULES]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertTrue(all(rule.direction in DIRECTIONS for rule in DIRECTION_RULES))
        # The last row has to accept everything, otherwise `classify` would
        # return a direction no rule produced.
        self.assertTrue(DIRECTION_RULES[-1].test(Facts()), "the table needs a catch-all")
        for rule in DIRECTION_RULES[:-1]:
            self.assertFalse(rule.test(Facts()), "a catch-all must come last")

    def test_classify_walks_the_table(self):
        self.assertEqual(classify(Facts(reads=3)), "in")
        self.assertEqual(classify(Facts(writes=1)), "out")
        self.assertEqual(classify(Facts(reads=1, writes=1)), "inout")
        self.assertEqual(classify(Facts(local_writes=2)), "unused")

    def test_candidate_rules_have_a_reason(self):
        self.assertEqual(len({rule.key for rule in CANDIDATE_RULES}), len(CANDIDATE_RULES))
        for rule in CANDIDATE_RULES:
            self.assertTrue(rule.label and rule.explain)

    def test_write_forms_agree_with_their_own_documentation(self):
        # A form marked as reaching the caller must be one the scanner treats
        # as a write; `LOCAL_FORMS` must be the complement.  Reading them from
        # one place is what keeps the rules panel honest.
        reaching = {form.key for form in WRITE_FORMS}
        local = {form.key for form in LOCAL_FORMS}
        self.assertFalse(reaching & local)
        self.assertTrue(all(form.reaches_caller for form in WRITE_FORMS))
        self.assertFalse(any(form.reaches_caller for form in LOCAL_FORMS))

    def test_the_payload_exposes_every_group(self):
        groups = {group["key"]: group for group in rules_table()}
        self.assertEqual(set(groups), {"direction", "candidate", "evidence"})
        for group in groups.values():
            self.assertTrue(group["rows"])
            for row in group["rows"]:
                self.assertEqual(len(row), len(group["columns"]))


class OverrideTests(unittest.TestCase):
    """The table is editable, and the chart follows the edit."""

    SOURCE = "void f(int a, float *b) { *b = a; }"

    def test_a_direction_override_rewrites_the_row(self):
        payload = analyse(self.SOURCE, overrides={"b": {"dir": "in"}})["interface"]
        row = next(item for item in payload["rows"] if item["name"] == "b")
        self.assertEqual(row["dir"], "in")
        self.assertEqual(row["label"], "输入")
        self.assertEqual(row["inferred"], "out")
        self.assertIn("dir", row["edited"])
        self.assertIn("人工指定", row["note"])
        self.assertEqual(payload["counts"]["out"], 0)

    def test_a_type_override_replaces_the_type_only(self):
        payload = analyse(self.SOURCE, overrides={"b": {"type": "uint16_t"}})["interface"]
        row = next(item for item in payload["rows"] if item["name"] == "b")
        self.assertEqual(row["type"], "uint16_t")
        self.assertEqual(row["inferred_type"], "float *")
        self.assertEqual(row["dir"], "out")
        self.assertIn("类型人工指定", row["note"])

    def test_the_chart_is_coloured_from_the_override(self):
        plain = analyse(self.SOURCE)["mermaid"]
        self.assertIn("iovar_out", plain)
        edited = analyse(self.SOURCE, overrides={"b": {"dir": "in"}})["mermaid"]
        self.assertNotIn("iovar_out", edited)
        self.assertIn("iovar_in", edited)

    def test_bad_values_are_dropped_not_raised(self):
        payload = analyse(self.SOURCE, overrides={
            "b": {"dir": "sideways", "type": ""},
            "not_a_real_name": {"dir": "out"},
            "1bad": {"dir": "out"},
            "a": "out",
            "__proto__": {"dir": "out"},
        })
        self.assertTrue(payload["ok"])
        row = next(item for item in payload["interface"]["rows"] if item["name"] == "b")
        self.assertEqual(row["dir"], "out")
        self.assertEqual(payload["overrides_applied"], 0)

    def test_an_over_long_type_is_clamped(self):
        payload = analyse(self.SOURCE, overrides={"b": {"type": "x" * 500}})
        row = next(item for item in payload["interface"]["rows"] if item["name"] == "b")
        self.assertLessEqual(len(row["type"]), MAX_TYPE_LEN)

    def test_the_return_row_is_locked(self):
        payload = analyse("int f(int a) { return a; }")
        row = payload["interface"]["rows"][-1]
        self.assertEqual(row["name"], "return")
        self.assertTrue(row["locked"])
        self.assertEqual(row["edited"], [])

    def test_overrides_do_not_leak_between_calls(self):
        analyse(self.SOURCE, overrides={"b": {"dir": "in"}})
        payload = analyse(self.SOURCE)["interface"]
        row = next(item for item in payload["rows"] if item["name"] == "b")
        self.assertEqual(row["dir"], "out")
        self.assertEqual(payload["edited_count"], 0)


class PayloadTests(unittest.TestCase):
    def test_the_web_payload_carries_the_interface(self):
        result = analyse("int f(int a, float *b) { *b = a; return 1; }")
        self.assertTrue(result["ok"])
        iface = result["interface"]
        self.assertEqual(iface["function"], "f")
        self.assertEqual(iface["counts"]["in"], 1)
        self.assertEqual(iface["counts"]["out"], 1)
        self.assertTrue(iface["returns_value"])

    def test_the_diagram_is_tinted_without_a_baseline(self):
        mermaid = analyse("int f(int a, float *b) { *b = a; return 1; }")["mermaid"]
        self.assertIn("iovar_out", mermaid)

    def test_a_failed_parse_still_returns_a_usable_shape(self):
        result = analyse("int broken( { while")
        self.assertFalse(result["ok"])
        self.assertNotIn("interface", result)


if __name__ == "__main__":
    unittest.main()
