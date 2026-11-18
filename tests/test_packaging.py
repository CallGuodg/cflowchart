"""Tests for the distribution build: frozen paths, Graphviz lookup, defaults.

These cover the parts of `cflowchart.exe` that only exist after packaging --
a bug here builds and ships fine, then fails on the user's machine.
"""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from cflowchart import web
from cflowchart.render import dot


class FrozenAssetTests(unittest.TestCase):
    def test_meipass_layout_wins(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "cflowchart" / "web_assets"
            target.mkdir(parents=True)
            with mock.patch.object(sys, "_MEIPASS", tmp, create=True):
                self.assertEqual(web._assets_dir(), target)

    def test_falls_back_when_meipass_lacks_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(sys, "_MEIPASS", tmp, create=True):
                self.assertEqual(
                    web._assets_dir(),
                    Path(web.__file__).resolve().parent / "web_assets",
                )

    def test_every_route_exists_on_disk(self):
        # A missing file still builds; it only 404s once a user clicks it.
        for name in web._ROUTES.values():
            self.assertTrue((web.ASSETS / name).is_file(), f"missing asset: {name}")


class FindDotTests(unittest.TestCase):
    def test_prefers_path(self):
        with mock.patch("shutil.which", return_value="/custom/dot"):
            self.assertEqual(dot._find_dot(), "/custom/dot")

    def test_falls_back_to_install_location(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp) / "dot"
            fake.write_text("", encoding="utf-8")
            with mock.patch("shutil.which", return_value=None), \
                    mock.patch.object(dot, "_DOT_CANDIDATES", (str(fake),)):
                self.assertEqual(dot._find_dot(), str(fake))

    def test_returns_none_when_absent(self):
        with mock.patch("shutil.which", return_value=None), \
                mock.patch.object(dot, "_DOT_CANDIDATES",
                                  (r"%CF_NOT_SET%\dot.exe", "/nope/definitely/missing/dot")):
            self.assertIsNone(dot._find_dot())

    def test_missing_graphviz_points_at_the_offline_option(self):
        from cflowchart import flowchart

        with mock.patch("shutil.which", return_value=None), \
                mock.patch.object(dot, "_DOT_CANDIDATES", ()):
            with self.assertRaises(RuntimeError) as ctx:
                dot.dot_to_svg("digraph { }")
        message = str(ctx.exception)
        self.assertIn("--inline-mermaid", message)
        self.assertIn("-F mermaid", message)


class FrozenDefaultTests(unittest.TestCase):
    def test_double_click_starts_the_editor(self):
        from cflowchart import cli

        with mock.patch.object(sys, "frozen", True, create=True), \
                mock.patch.object(sys, "argv", ["cflowchart"]), \
                mock.patch.object(cli, "_serve", return_value=0) as serve:
            self.assertEqual(cli.main(), 0)
        serve.assert_called_once_with([])

    def test_running_from_source_still_prints_usage(self):
        from cflowchart import cli

        with mock.patch.object(sys, "argv", ["cflowchart"]), \
                mock.patch.object(cli, "_serve") as serve:
            with contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as ctx:
                    cli.main()
        self.assertEqual(ctx.exception.code, 2)
        serve.assert_not_called()


if __name__ == "__main__":
    unittest.main()
