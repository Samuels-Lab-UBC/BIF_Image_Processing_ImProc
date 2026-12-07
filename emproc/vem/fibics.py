# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
emproc.vem.fibics -- parser for the true-Z interpolation sidecar of the Fibics Atlas software.

Purpose
    A "true Z" volume is not the raw acquisition: every virtual slice is a linear blend of two
    physical slices that were milled at irregular Z spacing. The acquisition software records
    the blend in an XML sidecar next to the volume ("<volume>.mrc_interpolation.xml").
    parse_interpolation_xml() returns, per virtual slice, its Z position, the blend weight and
    the two source files, plus the Z positions of all physical slices referenced.

Format notes
    Each <VirtualSlice> block holds <Z> (micrometres), <File1Fraction> (the weight w of the
    first source) and <SourceFile1> / <SourceFile2>:
        virtual = w * SourceFile1 + (1 - w) * SourceFile2
    The Z position of a physical slice (micrometres) is encoded in its file name as
    "..._z=<number>um.tif", for example "slice_00001_z=0.0100um.tif".
    The sidecar is read with regular expressions, not an XML parser, because only these four
    fields are needed and the file can be large.

Not a command-line script; import it:  from emproc.vem.fibics import parse_interpolation_xml
Requires: numpy.
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
from __future__ import annotations

import os
import re
from pathlib import Path

import numpy as np


def parse_interpolation_xml(path: str | os.PathLike) -> dict:
    """Parse a true-Z interpolation sidecar.

    Returns a dict with
        virtual_z_um      Z of every virtual slice (float array)
        w                 File1Fraction of every virtual slice (float array)
        src1, src2        base names of the two source files ("" if absent)
        physical_z_um     sorted unique Z of every physical slice referenced
        n_physical_files  number of distinct source files referenced
        source_dir        folder of the first source file as written in the sidecar
    """
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    blocks = re.findall(r"<VirtualSlice>(.*?)</VirtualSlice>", text, flags=re.S)
    vz, w, s1, s2 = [], [], [], []
    for b in blocks:
        vz.append(float(re.search(r"<Z>([^<]+)</Z>", b).group(1)))
        w.append(float(re.search(r"<File1Fraction>([^<]+)</File1Fraction>", b).group(1)))
        m1 = re.search(r"<SourceFile1>([^<]*)</SourceFile1>", b)
        m2 = re.search(r"<SourceFile2>([^<]*)</SourceFile2>", b)
        s1.append(m1.group(1) if m1 else "")
        s2.append(m2.group(1) if m2 else "")
    phys = sorted({float(m.group(1)) for s in s1 + s2 if s
                   for m in [re.search(r"z=([-\d.]+)um", s)] if m})
    src_dir = os.path.dirname(next(s for s in s1 if s)) if any(s1) else ""
    return dict(virtual_z_um=np.array(vz), w=np.array(w),
                src1=[os.path.basename(s) for s in s1], src2=[os.path.basename(s) for s in s2],
                physical_z_um=np.array(phys), n_physical_files=len({s for s in s1 + s2 if s}),
                source_dir=src_dir)
