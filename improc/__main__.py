# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
improc.__main__ -- `python -m improc`; see improc.cli.
Credit: Reilly J. Perovich, https://orcid.org/0009-0002-2767-9060
"""
import sys

from improc.cli import main

if __name__ == "__main__":
    sys.exit(main())
