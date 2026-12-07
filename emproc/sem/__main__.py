# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
emproc.sem.__main__ -- lets SEmProc be run as `python -m emproc.sem`.

Purpose
    Hands over to emproc.sem.cli.main() and uses its return value as the process exit code
    (0 = every requested step succeeded or was skipped; 1 = at least one item failed;
    2 = the command line or the configuration is wrong).
How to run (repository root)
    python -m emproc.sem --list-steps
    python -m emproc.sem --config <pipeline.yaml outside the repository> --steps all
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
import sys

from emproc.sem.cli import main

if __name__ == "__main__":
    sys.exit(main())
