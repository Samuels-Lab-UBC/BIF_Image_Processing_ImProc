# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
lmproc.qc.guards -- checks that the QC steps run before they write or build on anything.

Purpose
    refuse_inside_repository()
        Every output folder of a QC step must lie outside the code repository (the folder that holds the lmproc
        package), as the main command line (python -m lmproc) already requires for its own outputs. A folder inside
        the repository is refused with ConfigError, which python -m lmproc.qc reports as exit code 2 before anything
        is written.
    intensity_hard_checks()
        intensity-report writes <intensity folder>/qa_checks.json with the hard checks that failed. The steps that
        build on the intensity tables (consolidate, review-select, avg-thumbnails, avg-build) call this function and
        refuse to run (exit code 1, one line) when that record lists a failed hard check. When the record does not
        exist the steps run as before and print that the tables were used without that check.
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
from __future__ import annotations

import json
import os

from lmproc.qc.config import ConfigError


def repository_root() -> str:
    """The folder that contains the lmproc package (the root of the code repository in a clone)."""
    import lmproc
    return os.path.dirname(os.path.dirname(os.path.abspath(lmproc.__file__)))


def refuse_inside_repository(folders: dict) -> None:
    """folders: {argument label: output folder}. Raises ConfigError naming every folder that lies inside the
    code repository; empty or missing values are ignored (the step's own argument checks deal with them)."""
    from lmproc.cli import _inside      # the same test the main command line applies to its output folders
    repo = repository_root()
    bad = [f"{label} ({path})" for label, path in folders.items()
           if isinstance(path, str) and path.strip() and _inside(path, repo)]
    if bad:
        raise ConfigError(f"output folder inside the code repository ({repo}): {'; '.join(bad)}; "
                          "choose a folder outside it")


def intensity_hard_checks(intensity_dir: str):
    """Result of the hard checks of intensity-report for the tables in intensity_dir.

    Returns (refusal, note). refusal is a one-line text when <intensity_dir>/qa_checks.json lists a failed hard
    check, cannot be read, or does not state the result; the calling step prints it and exits with 1. Otherwise
    refusal is None and note says whether the checks passed or the record does not exist."""
    p = os.path.join(intensity_dir, "qa_checks.json")
    if not os.path.exists(p):
        return None, (f"note: intensity-report check record not found ({p}); the intensity tables are used "
                      "without the intensity-report hard checks")
    try:
        with open(p, encoding="utf8") as fh:
            failed = json.load(fh).get("hard_checks_failed")
    except (OSError, ValueError, AttributeError) as e:
        return f"refused: intensity-report check record {p} cannot be read ({type(e).__name__}: {e})", None
    if failed is None:
        return f"refused: intensity-report check record {p} does not state the result of the hard checks", None
    if failed:
        return (f"refused: intensity-report hard checks failed ({', '.join(sorted(failed))}; {p}); "
                "correct the cause and re-run intensity-report before building on these intensity tables"), None
    return None, f"intensity-report hard checks passed ({p})"
