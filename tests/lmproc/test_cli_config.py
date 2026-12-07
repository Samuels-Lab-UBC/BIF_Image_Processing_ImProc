# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
Tests of the configuration handling added for the generic package: the command line refuses a
configuration that still holds template placeholders or that points work_dir, output_root,
config_dir or analysis.output_root into the repository; a relative config_dir is relative to the
configuration file; the analysis block file is found in config/lmproc/blocks (also when an older
configuration names the earlier relative path); the template parses and holds the defaults of the
code; organism display names of the combined-PDF cover come from configuration.
Synthetic values only; no Java.

    python -m unittest discover -s tests/lmproc -p test_cli_config.py -v      (repository root)
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
import os
import sys
import tempfile
import unittest

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)

from lmproc import analysis as an  # noqa: E402
from lmproc import cli  # noqa: E402
from lmproc import combine as cb  # noqa: E402

TEMPLATE = os.path.join(REPO, "config", "lmproc", "pipeline.example.yaml")


def template():
    with open(TEMPLATE, encoding="utf8") as fh:
        return yaml.safe_load(fh)


def filled(tmp):
    """The template with every placeholder replaced by a folder under tmp (outside the repository)."""
    c = template()
    c.update(sources=[os.path.join(tmp, "src")], output_root=os.path.join(tmp, "out"),
             work_dir=os.path.join(tmp, "out", "_pipeline"), config_dir=os.path.join(tmp, "sessions"),
             timezone="Etc/GMT+8")
    return c


class TestConfigChecks(unittest.TestCase):
    def test_template_placeholders_refused(self):
        with self.assertRaises(cli.ConfigError) as e:
            cli.check_config(template(), REPO)
        msg = str(e.exception)
        for key in ("sources[0]", "output_root", "work_dir", "config_dir"):   # work_dir: '<output-root>/...' 
            self.assertIn(f"'{key}' still holds a template placeholder", msg)
        self.assertIn("'timezone' still holds a template placeholder", msg)   # no site default: must be filled in

    def test_filled_config_outside_repo_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            c = filled(tmp)
            self.assertIs(cli.check_config(c, REPO), c)

    def test_folders_inside_repo_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            for key in ("work_dir", "output_root", "config_dir"):
                c = filled(tmp)
                c[key] = os.path.join(REPO, "results")
                with self.assertRaises(cli.ConfigError) as e:
                    cli.check_config(c, REPO)
                self.assertIn(f"'{key}'", str(e.exception))
                self.assertIn("inside the code repository", str(e.exception))
            c = filled(tmp)
            c["analysis"] = {"output_root": REPO}
            with self.assertRaises(cli.ConfigError):
                cli.check_config(c, REPO)

    def test_missing_required_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            c = filled(tmp)
            del c["work_dir"]
            with self.assertRaises(cli.ConfigError) as e:
                cli.check_config(c, REPO)
            self.assertIn("'work_dir' is missing", str(e.exception))

    def test_load_config_resolves_config_dir_next_to_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "run", "pipeline.yaml")
            os.makedirs(os.path.dirname(p))
            with open(p, "w", encoding="utf8") as fh:
                yaml.safe_dump(dict(filled(tmp), config_dir="sessions"), fh)
            c = cli.load_config(p, REPO)
            self.assertEqual(c["config_dir"], os.path.join(tmp, "run", "sessions"))

    def test_main_refuses_before_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            c = filled(tmp)
            c["work_dir"] = os.path.join(REPO, "_should_not_exist")
            p = os.path.join(tmp, "pipeline.yaml")
            with open(p, "w", encoding="utf8") as fh:
                yaml.safe_dump(c, fh)
            import contextlib, io
            with contextlib.redirect_stderr(io.StringIO()) as err:
                code = cli.main(["--config", p, "--steps", "report"])       # refused: exit code 2, nothing started
            self.assertEqual(code, 2)
            self.assertIn("inside the code repository", err.getvalue())
            self.assertFalse(os.path.exists(c["work_dir"]))


class TestBlocksAndTemplate(unittest.TestCase):
    def test_block_file_default_and_legacy_path(self):
        for cfg in ({}, {"analysis_config": "config/blocks/analysis.yaml"}, {"analysis_config": None}):
            a = an.settings(cfg, REPO)
            self.assertEqual(os.path.normpath(a["_block_file"]),
                             os.path.normpath(os.path.join(REPO, "config", "lmproc", "blocks", "analysis.yaml")))
        with open(os.path.join(REPO, "config", "lmproc", "blocks", "analysis.yaml"), encoding="utf8") as fh:
            block = yaml.safe_load(fh)["analysis"]
        a = an.settings({}, REPO)
        for k, v in block.items():
            self.assertEqual(a[k], v, k)
        # run-config keys override the block (deep merge)
        a = an.settings({"analysis": {"intensity": {"float_bins": 64}}}, REPO)
        self.assertEqual(a["intensity"]["float_bins"], 64)
        self.assertEqual(a["intensity"]["histogram_max_bins"], block["intensity"]["histogram_max_bins"])

    def test_template_holds_code_defaults(self):
        c = template()
        self.assertEqual(c["exclude_match"], "components")
        self.assertEqual(c["jvm_heap"], "1g")
        self.assertEqual(c["tiff"]["zlib_level"], 6)
        self.assertEqual(c["tiff"]["threads"], 8)
        self.assertEqual(c["undated"], {"inherit_container_date": True, "action": "hold"})
        self.assertEqual(c["cs_projection"]["suffix_regex"], "(?i)_Maximum_Z$")
        self.assertEqual(c["cs_projection"]["inherit_min_equal_fraction"], 0.999)
        self.assertEqual(c["lasx_derived"]["name_patterns"], [r"(?i)\s+separated(\s+\d+)?$"])
        self.assertEqual(c["duplicates"]["same_rel_path"], "flag")
        self.assertEqual(c["duplicates"]["decode_threads"], 8)
        self.assertEqual(c["missing_pixel_note"], "")
        # neutral defaults of the project-specific vocabularies
        self.assertEqual(c["naming"], {"organisms": {}, "description_keep_tokens": [], "organism_names": {}})
        self.assertEqual(c["constructs"]["windows"], [])
        self.assertEqual(c["constructs"]["primary_label_prefixes"], [])

    def test_scale_bar_template_equals_code_defaults(self):
        from lmproc import scalebar as sbar
        c = template()
        self.assertEqual(sbar.settings(c["render"]), sbar.settings({"scale_bar": c["render"]["scale_bar"]}))
        d = sbar.settings({})
        for k, v in c["render"]["scale_bar"].items():
            self.assertEqual(d[k], v, k)


class TestCoverOrganism(unittest.TestCase):
    def test_organism_names_from_config(self):
        row = {"out_folder": "2030_01_01_Ab_assay", "out_base": "x", "path": "src/x.vsi", "series": 0}
        self.assertEqual(cb.item_meta(row)["organism"], "Ab")
        self.assertEqual(cb.item_meta(row, organism_names={"Ab": "Ab (Alphaplant example)"})["organism"],
                         "Ab (Alphaplant example)")
        self.assertIsNone(cb.item_meta(dict(row, out_folder="NODATE_Ab_x"))["organism"])


if __name__ == "__main__":
    unittest.main()
