"""Tests for the distribution build: frozen paths, Graphviz lookup, defaults.

These cover the parts of `cflowchart.exe` that only exist after packaging --
a bug here builds and ships fine, then fails on the user's machine.
"""

from __future__ import annotations

import contextlib
import hashlib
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


class LauncherTests(unittest.TestCase):
    """``start-web.bat`` is the fallback when Smart App Control blocks the exe.

    It is never exercised by the test suite at runtime, so the failure mode is
    silent: a stray non-ASCII byte or a stale version string ships unnoticed.
    """

    packaging = Path(__file__).resolve().parent.parent / "packaging"

    def test_is_pure_ascii(self):
        # cmd.exe decodes .bat with the console codepage; non-ASCII content
        # turns into mojibake and, worse, can swallow the line break.
        raw = (self.packaging / "start-web.bat").read_bytes()
        self.assertTrue(all(b < 0x80 for b in raw))
        self.assertNotIn(b"\xef\xbb\xbf", raw)  # no UTF-8 BOM either

    def test_carries_the_version_placeholder(self):
        text = (self.packaging / "start-web.bat").read_text(encoding="ascii")
        self.assertIn("__WANT_VERSION__", text)

    def test_version_comparison_guards_against_a_stale_install(self):
        # Without the version check, an old cflowchart in site-packages wins
        # over the wheel shipped in the same folder.
        text = (self.packaging / "start-web.bat").read_text(encoding="ascii")
        self.assertIn("__version__", text)
        self.assertIn("sys.exit(0 if getattr(", text)

    def test_uses_the_module_entry_point(self):
        text = (self.packaging / "start-web.bat").read_text(encoding="ascii")
        self.assertIn("-m cflowchart.cli serve", text)

    def test_wheel_glob_is_guarded_by_if_exist(self):
        # `for %%f in (nomatch*.whl)` hands back the literal pattern, so a
        # bare loop would "find" a wheel that isn't there and then fail the
        # install. `if exist` honours wildcards; the loop must sit behind it.
        text = (self.packaging / "start-web.bat").read_text(encoding="ascii")
        self.assertIn('if exist "%~dp0cflowchart-*.whl" for %%f in', text)

    def test_build_bakes_the_version_in(self):
        sys.path.insert(0, str(self.packaging))
        try:
            import build
        finally:
            sys.path.pop(0)

        from cflowchart import __version__

        with tempfile.TemporaryDirectory() as tmp:
            build.stage_launcher(Path(tmp), __version__)
            staged = Path(tmp) / "start-web.bat"
            text = staged.read_text(encoding="ascii")
            self.assertNotIn("__WANT_VERSION__", text)
            self.assertIn(f"WANT={__version__}", text)
            # CRLF, or cmd.exe mis-parses labels on some builds.
            self.assertIn(b"\r\n", staged.read_bytes())


class ChecksumFileTests(unittest.TestCase):
    """``SHA256SUMS.txt`` is the one artifact a sceptical user runs first."""

    def _build_module(self):
        packaging = Path(__file__).resolve().parent.parent / "packaging"
        sys.path.insert(0, str(packaging))
        try:
            import build
        finally:
            sys.path.pop(0)
        return build

    def test_uses_lf_so_sha256sum_can_parse_it(self):
        # On Windows write_text defaults to CRLF; `sha256sum -c` then reads the
        # trailing \r as part of the filename and fails every single line.
        build = self._build_module()
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "a.bin"
            second = Path(tmp) / "b.bin"
            first.write_bytes(b"x")
            second.write_bytes(b"y")

            out = build.write_checksums([first, second], Path(tmp) / "SUMS.txt")
            raw = out.read_bytes()

            self.assertNotIn(b"\r", raw)
            self.assertTrue(raw.endswith(b"\n"))
            self.assertEqual(len(raw.decode("ascii").strip().splitlines()), 2)

    def test_line_format_matches_sha256sum(self):
        build = self._build_module()
        with tempfile.TemporaryDirectory() as tmp:
            payload = Path(tmp) / "cflowchart-x.zip"
            payload.write_bytes(b"hello")
            out = build.write_checksums([payload], Path(tmp) / "SUMS.txt")
            digest, name = out.read_text(encoding="ascii").split()
            self.assertEqual(name, "cflowchart-x.zip")
            self.assertEqual(digest, hashlib.sha256(b"hello").hexdigest())


if __name__ == "__main__":
    unittest.main()
