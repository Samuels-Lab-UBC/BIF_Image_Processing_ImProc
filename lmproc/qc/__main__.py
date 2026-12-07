# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
lmproc.qc.__main__ -- lets the subpackage be run as `python -m lmproc.qc`.

Purpose
    Hands over to lmproc.qc.cli.main() and uses its return value as the process exit code.
How to run
    python -m lmproc.qc --list-steps
    python -m lmproc.qc <step> --help
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
import sys

from lmproc.qc.cli import main

if __name__ == "__main__":
    sys.exit(main())
