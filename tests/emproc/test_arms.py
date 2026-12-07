# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
tests/emproc/test_arms.py -- `python -m emproc`: the deprecated alias of `python -m emproc.vem` and
the --arms listing.

Covered
    * the alias gives the same stdout and exit code as `python -m emproc.vem`, with exactly one
      deprecation line on stderr (for --list-steps, for a missing --config and for a missing file);
    * `python -m emproc.vem` itself prints no deprecation line;
    * --arms lists vem and sem; vem is installed; sem is reported "not installed" when the folder
      emproc/sem/ is absent and "installed" when it is present; --arms with another argument is
      refused with exit code 2; arms_report() follows arm_installed();
    * importing emproc loads no arm (neither emproc.vem nor emproc.sem) and exposes __version__,
      and emproc/__init__.py contains no import statement at all.
Subprocesses run from the repository root with PYTHONPATH set to it, as a user would run them.

How to run (repository root)
    python -m unittest discover -s tests/emproc -t . -v
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
import ast
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import emproc  # noqa: E402
from emproc import __main__ as top  # noqa: E402

SEM_PRESENT = (ROOT / "emproc" / "sem" / "__init__.py").is_file()


def run_module(*args):
    """Run `python <args>` from the repository root; return (exit code, stdout, stderr)."""
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    done = subprocess.run([sys.executable, *args], capture_output=True, text=True, cwd=str(ROOT), env=env)
    return done.returncode, done.stdout, done.stderr


class AliasTests(unittest.TestCase):
    """`python -m emproc ...` behaves as `python -m emproc.vem ...` plus one line on stderr."""

    def compare(self, *args):
        old = run_module("-m", "emproc", *args)
        new = run_module("-m", "emproc.vem", *args)
        self.assertEqual(old[0], new[0], (old, new))                 # exit code
        self.assertEqual(old[1], new[1])                             # stdout
        lines = old[2].splitlines()
        self.assertEqual(lines[0], top.DEPRECATION)                  # one deprecation line first ...
        self.assertEqual("\n".join(lines[1:]), "\n".join(new[2].splitlines()))   # ... then the same stderr
        self.assertNotIn("deprecated", new[2])
        return old

    def test_list_steps(self):
        code, out, _err = self.compare("--list-steps")
        self.assertEqual(code, 0)
        self.assertIn("session-read", out)

    def test_missing_config(self):
        code, _out, err = self.compare()
        self.assertEqual(code, 2)
        self.assertIn("--config is required", err)

    def test_config_file_absent(self):
        code, _out, _err = self.compare("--config", str(ROOT / "no-such-config.yaml"), "--steps", "inventory")
        self.assertEqual(code, 2)

    def test_deprecation_line_once(self):
        _code, _out, err = run_module("-m", "emproc", "--list-steps")
        self.assertEqual(err.count("deprecated alias"), 1)


class ArmsTests(unittest.TestCase):
    """`python -m emproc --arms` and the functions behind it."""

    def test_arms_command(self):
        code, out, err = run_module("-m", "emproc", "--arms")
        self.assertEqual((code, err), (0, ""))
        rows = {line.split()[0]: line for line in out.splitlines()}
        self.assertEqual(sorted(rows), ["sem", "vem"])
        self.assertIn("vEmProc", rows["vem"])
        self.assertIn(" installed ", rows["vem"])
        self.assertIn("python -m emproc.vem", rows["vem"])
        self.assertIn("SEmProc", rows["sem"])
        self.assertEqual("not installed" in rows["sem"], not SEM_PRESENT)

    def test_arms_with_other_arguments_refused(self):
        code, out, err = run_module("-m", "emproc", "--arms", "--list-steps")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("--arms takes no other argument", err)

    def test_report_follows_detection(self):
        with mock.patch.object(top, "arm_installed", return_value=False):
            self.assertTrue(all("not installed" in line for line in top.arms_report()))
        with mock.patch.object(top, "arm_installed", return_value=True):
            self.assertFalse(any("not installed" in line for line in top.arms_report()))

    def test_detection(self):
        self.assertTrue(top.arm_installed("vem"))
        self.assertEqual(top.arm_installed("sem"), SEM_PRESENT)
        self.assertFalse(top.arm_installed("no_such_arm"))


class PackageTests(unittest.TestCase):
    """emproc/__init__.py defines the version and imports no arm."""

    def test_import_loads_no_arm(self):
        code, out, err = run_module("-c", "import sys, emproc; "
                                          "print(emproc.__version__); "
                                          "print(sorted(m for m in sys.modules if m.startswith('emproc')))")
        self.assertEqual(code, 0, err)
        self.assertEqual(out.splitlines(), [emproc.__version__, "['emproc']"])

    def test_init_has_no_import(self):
        tree = ast.parse((ROOT / "emproc" / "__init__.py").read_text(encoding="utf-8"))
        self.assertFalse([n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))])
        # The version is read from the package, not pinned to a literal here: the point of the check is
        # that __init__.py declares a release version without importing anything.
        self.assertRegex(emproc.__version__, r"^\d+\.\d+\.\d+")


if __name__ == "__main__":
    unittest.main()
