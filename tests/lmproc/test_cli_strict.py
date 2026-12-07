# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
Tests of the strict command line of lmproc (same rules as emproc): an unknown (misspelt) configuration key or an
unknown --steps name stops the run before anything starts (exit code 2), and a run in which a series failed ends
with exit code 1 (0 only when no series failed). Synthetic values only; no Java (the JVM start is replaced).

    python -m unittest discover -s tests/lmproc -p test_cli_strict.py -v      (repository root)
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)

from lmproc import cli  # noqa: E402

TEMPLATE = os.path.join(REPO, "config", "lmproc", "pipeline.example.yaml")


def filled(tmp):
    """The template with every placeholder replaced by a folder under tmp (outside the repository)."""
    with open(TEMPLATE, encoding="utf8") as fh:
        c = yaml.safe_load(fh)
    c.update(sources=[os.path.join(tmp, "src")], output_root=os.path.join(tmp, "out"),
             work_dir=os.path.join(tmp, "out", "_pipeline"), config_dir=os.path.join(tmp, "sessions"),
             timezone="Etc/GMT+8")
    return c


def write(tmp, cfg):
    p = os.path.join(tmp, "pipeline.yaml")
    with open(p, "w", encoding="utf8") as fh:
        yaml.safe_dump(cfg, fh)
    return p


class TestUnknownKeys(unittest.TestCase):
    def setUp(self):
        self.allowed = cli.allowed_keys(REPO)

    def test_template_and_blocks_are_known(self):
        with open(TEMPLATE, encoding="utf8") as fh:
            self.assertEqual(cli.unknown_keys(yaml.safe_load(fh), self.allowed), [])
        for blk in ("analysis.yaml", "flim.yaml"):
            with open(os.path.join(REPO, "config", "lmproc", "blocks", blk), encoding="utf8") as fh:
                self.assertEqual(cli.unknown_keys(yaml.safe_load(fh), self.allowed), [], blk)

    def test_misspelt_keys_at_every_level(self):
        cfg = {"rendr": {}, "render": {"fl_percentile": [1, 99]},
               "analysis": {"intensty": {}, "flim": {"fit": {"satelite": "auto"}}}}
        self.assertEqual(cli.unknown_keys(cfg, self.allowed),
                         ["rendr", "render.fl_percentile", "analysis.intensty", "analysis.flim.fit.satelite"])

    def test_data_mappings_are_not_checked(self):
        cfg = {"exclude_reasons": {"<any path>": "reason"}, "code_commits": {"0123abcd": "tree"},
               "naming": {"organisms": {"Xa": ["xa", "examplea"]}, "organism_names": {"Xa": "Xa (Example a)"}}}
        self.assertEqual(cli.unknown_keys(cfg, self.allowed), [])

    def test_check_config_refuses_and_names_the_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            c = filled(tmp)
            c["rendr"] = {}
            with self.assertRaises(cli.ConfigError) as e:
                cli.check_config(c, REPO)
            self.assertIn("'rendr' is not a known configuration key", str(e.exception))


class TestSteps(unittest.TestCase):
    def test_valid_and_alias(self):
        self.assertEqual(cli.parse_steps("catalog, convert,analyze"), ["catalog", "convert", "analyse"])

    def test_unknown_step_refused(self):
        with self.assertRaises(cli.ConfigError) as e:
            cli.parse_steps("catalog,convrt")
        self.assertIn("convrt", str(e.exception))
        self.assertIn("valid steps", str(e.exception))


class TestExitCodes(unittest.TestCase):
    def run_main(self, cfg, steps="convert", failed=None):
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = write(tmp, cfg(tmp) if callable(cfg) else cfg)
            err = io.StringIO()
            with mock.patch("lmproc.bf.start_jvm"), \
                    mock.patch.object(cli, "collect_versions", return_value={"lmproc": "test"}), \
                    mock.patch.object(cli, "run_steps", return_value=failed or {}) as rs, \
                    contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
                code = cli.main(["--config", cfg_path, "--steps", steps])
            return code, rs.called, err.getvalue()

    def test_success_is_0(self):
        code, called, _ = self.run_main(filled, failed={"convert": 0, "render": 0})
        self.assertEqual((code, called), (0, True))

    def test_failed_series_is_1(self):
        code, called, _ = self.run_main(filled, failed={"convert": 2, "analyse": 0})
        self.assertEqual((code, called), (1, True))

    def test_unknown_step_is_2_and_nothing_runs(self):
        code, called, err = self.run_main(filled, steps="convert,rendr")
        self.assertEqual((code, called), (2, False))
        self.assertIn("rendr", err)

    def test_misspelt_key_is_2_and_nothing_runs(self):
        def cfg(tmp):
            c = filled(tmp)
            c["render"]["fl_percentile"] = [1, 99]
            return c
        code, called, err = self.run_main(cfg)
        self.assertEqual((code, called), (2, False))
        self.assertIn("render.fl_percentile", err)


if __name__ == "__main__":
    unittest.main()
