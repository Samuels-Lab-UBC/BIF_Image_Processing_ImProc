# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
test_check_private_refs.py -- unit tests of tools/check_private_refs.py on synthetic files.

Purpose
    Each test writes a small folder of text files into a temporary directory and runs the check on it:
    a clean folder passes; a deny-list term, an absolute path and an e-mail address are each found;
    the author-credit line is exempt from the term check; a reviewed hit does not fail the check, and
    fails again once its line changes.
How to run (from the repository root)
    python -m unittest discover -s tests/tools
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[2] / "tools" / "check_private_refs.py"
spec = importlib.util.spec_from_file_location("check_private_refs", TOOL)
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

DRIVE_PATH = "Q:" + chr(92) + "some_folder" + chr(92) + "file.bin"      # built at run time so this file holds no path
ADDRESS = "someone" + chr(64) + "example.org"                            # likewise for the address


class CheckPrivateRefs(unittest.TestCase):
    """The check on a temporary folder: clean, each kind of hit, the credit exemption, reviewed hits."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "repo"
        (self.root / "tools").mkdir(parents=True)
        (self.root / "notes.md").write_text("A generic sentence.\n", encoding="utf-8")
        self.deny = Path(self.tmp.name) / "deny.txt"
        self.deny.write_text("# comment\nsecretname\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run_tool(self, *extra):
        """Run the check on the temporary folder; return (exit code, printed text)."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = tool.main(["--root", str(self.root), "--denylist", str(self.deny), *extra])
        return code, out.getvalue()

    def test_clean_folder_passes(self):
        code, out = self.run_tool()
        self.assertEqual(code, 0)
        self.assertIn("1 files scanned, 1 deny-list terms, 0 hit(s), 0 reviewed", out)

    def test_term_is_found_without_being_printed(self):
        (self.root / "a.py").write_text("x = 1  # SecretName here\n", encoding="utf-8")
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("a.py:1: deny-list term", out)
        self.assertNotIn("secretname", out.lower())

    def test_absolute_path_and_address_are_found(self):
        (self.root / "b.md").write_text(f"see {DRIVE_PATH}\nwrite to {ADDRESS}\nhttps://example.org/page\n", encoding="utf-8")
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("b.md:1: absolute path", out)
        self.assertIn("b.md:2: e-mail address", out)
        self.assertNotIn("b.md:3", out)                      # a URL is neither a path nor an address

    def test_credit_line_is_exempt_from_terms(self):
        (self.root / "c.md").write_text("Credit: SecretName, https://orcid.org/0000-0000-0000-0000\n", encoding="utf-8")
        self.assertEqual(self.run_tool()[0], 0)

    def test_reviewed_hit_passes_until_its_line_changes(self):
        line = f"example root {DRIVE_PATH}"
        (self.root / "d.md").write_text(line + "\n", encoding="utf-8")
        self.assertEqual(self.run_tool()[0], 1)
        key = tool.line_key("d.md", "absolute path", line)
        self.assertIn(key, self.run_tool("--show-keys")[1])
        (self.root / "tools" / "private_refs_reviewed.txt").write_text("# reviewed\n" + key + "\n", encoding="utf-8")
        code, out = self.run_tool()
        self.assertEqual(code, 0)
        self.assertIn("d.md:1: absolute path (reviewed)", out)
        (self.root / "d.md").write_text(line + " changed\n", encoding="utf-8")
        self.assertEqual(self.run_tool()[0], 1)


if __name__ == "__main__":
    unittest.main()
