# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""Test of lmproc.tools.qa_full_run on a run WITHOUT any FLIM acquisition.

Why: a run that holds only TauContrast Stellaris files gets no FLIM analysis from lmproc. An
earlier version of the QA script then stopped with
"AttributeError: 'DataFrame' object has no attribute 'fit_type'" (empty FLIM table).
The test builds a minimal synthetic work folder (one converted and analysed series, one PNG
with a scale bar, one analysis figure, no FLIM rows), runs the script and checks that every
QA table is written and that every FLIM count is 0. Synthetic data only; no Java needed.

Run:  python -m unittest discover -s tests/lmproc -p test_qa_no_flim.py -v      (repository root, env lmproc)
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

import pandas as pd
import yaml

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestQaWithoutFlim(unittest.TestCase):
    def test_runs_and_reports_zero_flim(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "out")
            sess = os.path.join(out, "2030_01_01_Ab_test")
            wd = os.path.join(out, "_pipeline")
            for d in ("tif", "png", "meta", "analysis"):
                os.makedirs(os.path.join(sess, d))
            os.makedirs(os.path.join(wd, "reports"))
            base = "img_01"
            tif = os.path.join(sess, "tif", base + ".ome.tif")
            png = os.path.join(sess, "png", base + "__merge_all.png")
            fig = os.path.join(sess, "analysis", base + "__ch00_intensity.png")
            for f in (tif, png, fig):
                open(f, "wb").close()
            for name in (os.path.join(sess, "meta", base + ".conversion.json"),
                         os.path.join(sess, "analysis", base + "__analysis.json")):
                with open(name, "w", encoding="utf8") as fh:
                    json.dump({"status": "ok"}, fh)
            pd.DataFrame([dict(action="convert", out_folder="2030_01_01_Ab_test", out_base=base, out_tif=tif,
                               out_png_dir=os.path.join(sess, "png"), file_class="raw")]
                         ).to_csv(os.path.join(wd, "catalog_series.csv"), index=False)
            pd.DataFrame([dict(series=base, kind="intensity", file=fig, scale_bar_um=10.0, notes="")]
                         ).to_csv(os.path.join(wd, "reports", "analysis_index.csv"), index=False)
            pd.DataFrame([dict(png=png, bar_um=10.0)]).to_csv(os.path.join(wd, "scale_bars.csv"), index=False)
            cfg = os.path.join(tmp, "pipeline.yaml")
            with open(cfg, "w", encoding="utf8") as fh:
                yaml.safe_dump({"work_dir": wd, "output_root": out}, fh)

            r = subprocess.run([sys.executable, "-m", "lmproc.tools.qa_full_run", "--config", cfg], cwd=REPO,
                               capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=REPO))
            self.assertEqual(r.returncode, 0, r.stderr[-800:])

            rep = os.path.join(wd, "reports")
            with open(os.path.join(rep, "qa_summary.json"), encoding="utf8") as fh:
                s = json.load(fh)
            self.assertEqual(s["series_to_convert"], 1)
            self.assertEqual(s["conversion_ok"], 1)
            self.assertEqual(s["analysis_ok"], 1)
            self.assertEqual(s["png_files"], 1)
            self.assertEqual(s["png_with_bar"], 1)
            for key in ("flim_acquisitions_analysed", "flim_acquisitions_fitted", "flim_fit_rows", "flim_poor",
                        "flim_selected_sub_bin"):
                self.assertEqual(s[key], 0, key)
            self.assertEqual(s["flim_acquisitions_not_fitted"], [])
            for key in ("flim_chi2_red_range", "flim_chi2_red_median_selected_reconvolution",
                        "flim_chi2_red_median_selected_tail"):
                self.assertIsNone(s[key], key)
            # the FLIM table exists, with its header and no rows
            fs = pd.read_csv(os.path.join(rep, "flim_fit_summary.csv"))
            self.assertEqual(len(fs), 0)
            self.assertIn("fit_type", fs.columns)
            self.assertTrue(os.path.exists(os.path.join(rep, "qa_scale_bars.csv")))
            self.assertTrue(os.path.exists(os.path.join(rep, "qa_series_status.csv")))


if __name__ == "__main__":
    unittest.main()
