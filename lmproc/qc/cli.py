# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
lmproc.qc.cli -- command line of the QC steps.

Purpose
    One entry point for every step, each with its own options:

        python -m lmproc.qc <step> [options]       (python -m lmproc.qc <step> --help lists the options)
        python -m lmproc.qc --list-steps

    Typical order: validate; intensity-metrics; dup-hash; (the study writes duplicates/duplicate_sets.csv);
    dup-apply; intensity-flags; intensity-report; flim-flags all (and reference, sensitivity); review-select and
    review-sheets (round 1; blinded scoring; round 2); consolidate; avg-thumbnails; avg-build; avg-summary.
    references is independent of the image data.
Options common to most steps
    --qc DIR        QC folder with the input tables (lmproc.qc.schema) and the outputs of earlier steps
    --config YAML   decision rules, seeds and report wording (lmproc.qc.config); required where a step needs a value
                    that has no generic default (review seeds, flim.rng_seed, averages.seed)
Exit code
    0 success; 1 the step reported a failure; 2 wrong command line or configuration (including an output folder
    inside the code repository). Every step function returns an explicit exit code; a step that returns None is
    treated as a failure (1), so a forgotten return value can never be reported as success.
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
from __future__ import annotations

import importlib
import sys

from lmproc.qc import __version__
from lmproc.qc.config import ConfigError

# step name -> (module, function, one-line description); functions take argv and return an exit code
STEPS = {
    "validate": ("lmproc.qc.schema", "main", "check the input tables of a QC folder (files, columns, ids, vocabulary)"),
    "intensity-metrics": ("lmproc.qc.intensity_metrics", "main", "per-image, per-channel metrics, tissue mask, exact histograms"),
    "dup-hash": ("lmproc.qc.duplicates", "main_hash", "SHA-1 of the pixel array of every OME-TIFF; sets of identical images"),
    "dup-apply": ("lmproc.qc.duplicates", "main_apply", "apply the duplicate decisions to table 04 (repeatable)"),
    "intensity-flags": ("lmproc.qc.intensity_flags", "main", "thresholds from assigned references, flags, leave-one-out, alternatives"),
    "intensity-report": ("lmproc.qc.intensity_report", "main", "consistency checks and INTENSITY_METHODS.md"),
    "flim-flags": ("lmproc.qc.lifetime", "main", "FLIM evidence, baseline, shift, reference consistency, flags (sub-step first)"),
    "review-select": ("lmproc.qc.review_select", "main", "draw the coded sets of the blinded visual review (round 1 or 2)"),
    "review-sheets": ("lmproc.qc.review_sheets", "main", "render the blinded contact sheets (round 1 or 2)"),
    "consolidate": ("lmproc.qc.consolidate", "main", "one row per item with every flag and the visual score"),
    "avg-thumbnails": ("lmproc.qc.averages_thumbnails", "main", "cache small per-channel projections"),
    "avg-build": ("lmproc.qc.averages_build", "main", "averaged-analysis PDF and CSV per date x family x treatment"),
    "avg-summary": ("lmproc.qc.averages_summary", "main", "cross-date summary report and workflow model"),
    "references": ("lmproc.qc.references", "main", "tables of published lifetimes and spectra (offline by default)"),
}

USAGE = "usage: python -m lmproc.qc <step> [options]   |   python -m lmproc.qc --list-steps   |   python -m lmproc.qc <step> --help"


def list_steps() -> str:
    w = max(len(k) for k in STEPS)
    return "\n".join(f"  {k:{w}}  {v[2]}" for k, v in STEPS.items())


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print(USAGE); print(f"lmproc.qc {__version__}; steps:"); print(list_steps())
        return 0 if argv else 2
    if argv[0] == "--list-steps":
        print(list_steps()); return 0
    if argv[0] == "--version":
        print(__version__); return 0
    step = argv[0].replace("_", "-")
    if step not in STEPS:
        print(f"unknown step '{argv[0]}'. Steps:", file=sys.stderr); print(list_steps(), file=sys.stderr)
        return 2
    mod, fn, _ = STEPS[step]
    func = getattr(importlib.import_module(mod), fn)
    try:
        rc = func(argv[1:])
    except ConfigError as e:
        print(f"configuration error: {e}", file=sys.stderr)
        return 2
    if rc is None:                      # never turn a missing exit code into success
        print(f"step '{step}' returned no exit code; treated as a failure (exit code 1)", file=sys.stderr)
        return 1
    return int(rc)


if __name__ == "__main__":
    sys.exit(main())
