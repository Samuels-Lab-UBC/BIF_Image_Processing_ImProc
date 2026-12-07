# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
Test packages of ImProc. Run each suite separately, from the repository root:
    python -m unittest discover -s tests/lmproc              (lmproc environment)
    python -m unittest discover -s tests/emproc -t .         (emproc environment)
    python -m unittest discover -s tests/improc -t .         (either environment)
    python -m unittest discover -s tests/tools  -t .         (either environment)
tests/lmproc has no __init__.py and is discovered on its own (no -t), so
`python -m unittest discover -s tests -t .` does NOT run the lmproc tests: it reports only the other three.
The other folders hold an __init__.py so that each test module gets a unique dotted name (two arms may
both hold a test_cli.py).
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
