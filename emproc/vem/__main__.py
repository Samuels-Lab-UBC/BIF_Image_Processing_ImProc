# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
emproc.vem.__main__ -- lets vEmProc (package emproc.vem) be run as `python -m emproc.vem`.

Purpose
    Hands over to emproc.vem.cli.main() and uses its return value as the process exit code
    (0 = every requested step succeeded or was skipped; 1 = at least one step failed;
    2 = the command line or the configuration is wrong).
How to run
    python -m emproc.vem --config config/emproc/vem/pipeline.example.yaml --steps all
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
import sys

from emproc.vem.cli import main

if __name__ == "__main__":
    sys.exit(main())
