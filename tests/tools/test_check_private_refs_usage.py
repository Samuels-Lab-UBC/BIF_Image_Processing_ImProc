# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
test_check_private_refs_usage.py -- usage errors of tools/check_private_refs.py give exit code 2 and
one line, never a pass or a traceback.

Purpose
    A scan that reads no file checks nothing, so it must not pass: a --root that does not exist, an
    empty --root and a --root holding only files with suffixes that are not scanned each give exit
    code 2. A --denylist file that does not exist gives exit code 2 with one line instead of a
    FileNotFoundError traceback.
How to run (from the repository root)
    python -m unittest discover -s tests/tools -t .
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[2] / "tools" / "check_private_refs.py"
spec = importlib.util.spec_from_file_location("check_private_refs_usage_under_test", TOOL)
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


class UsageErrors(unittest.TestCase):
    """Wrong --root or --denylist: exit code 2 and exactly one line on stderr."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.deny = self.base / "deny.txt"
        self.deny.write_text("secretname\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run_tool(self, *args):
        """Run the check; return (exit code, stdout text, stderr text)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = tool.main([str(a) for a in args])
        return code, out.getvalue(), err.getvalue()

    def assert_usage_error(self, args, fragment):
        code, out, err = self.run_tool(*args)
        self.assertEqual(code, 2, out + err)
        self.assertEqual(len(err.strip().splitlines()), 1, err)
        self.assertIn(fragment, err)
        self.assertNotIn("files scanned", out)                 # no result line that could be read as a pass

    def test_empty_root_is_a_usage_error(self):
        empty = self.base / "empty"
        empty.mkdir()
        self.assert_usage_error(["--root", empty, "--denylist", self.deny], "no file to scan under --root")

    def test_root_without_scannable_files_is_a_usage_error(self):
        root = self.base / "binaries"
        root.mkdir()
        (root / "data.bin").write_bytes(b"\x00\x01")
        self.assert_usage_error(["--root", root], "no file to scan under --root")

    def test_missing_root_is_a_usage_error(self):
        self.assert_usage_error(["--root", self.base / "absent"], "--root is not a folder")

    def test_missing_denylist_is_a_usage_error(self):
        root = self.base / "repo"
        root.mkdir()
        (root / "notes.md").write_text("A generic sentence.\n", encoding="utf-8")
        self.assert_usage_error(["--root", root, "--denylist", self.base / "absent.txt"], "--denylist file not found")

    def test_one_scannable_file_still_passes(self):
        root = self.base / "repo_ok"
        root.mkdir()
        (root / "notes.md").write_text("A generic sentence.\n", encoding="utf-8")
        code, out, err = self.run_tool("--root", root, "--denylist", self.deny)
        self.assertEqual((code, err), (0, ""))
        self.assertIn("1 files scanned", out)


if __name__ == "__main__":
    unittest.main()
