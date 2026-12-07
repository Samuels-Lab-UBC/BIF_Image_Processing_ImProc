# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
improc -- shared, arm-independent parts of ImProc.

    improc.provenance   the disclosed provenance record: improc_manifest.json per output folder and
                        the record in PNG, OME-TIFF and PDF metadata (docs/PROVENANCE.md)
    python -m improc provenance --show | --reset | --explain

The arms are separate packages: lmproc (light microscopy), emproc.vem (volume EM), emproc.sem (2-D SEM).
improc uses the Python standard library only; tifffile and pypdf are imported when a TIFF or PDF is
handled. Nothing in improc opens a network connection.
Credit: Reilly J. Perovich, https://orcid.org/0009-0002-2767-9060
"""
__version__ = "1.0.0"
