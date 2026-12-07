# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
emproc.vem.mrc -- MRC header parser and 8-bit volume reader.

Purpose
    * read_mrc_header()   parse the fixed 1024-byte MRC header and test whether the file on
                          disk has the size the header promises
    * open_mrc_uint8()    memory-map an 8-bit MRC volume as (z, y, x) without loading it

Format notes (MRC as written by the Fibics Atlas acquisition software)
    * Mode 0 is "signed 8-bit" in the MRC2014 standard, but the acquisition software writes
      UNSIGNED 8-bit data under mode 0. The volume is therefore read as uint8.
    * The MAP stamp at bytes 208-211 may be blank; it is reported, not required.
    * The voxel size is stored as cell size in Angstrom divided by the grid sampling.
    * dmin / dmax / dmean in such files can be placeholders, so they are not returned;
      compute statistics from the voxels instead.

Not a command-line script; import it:  from emproc.vem.mrc import read_mrc_header
Requires: numpy.
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
from __future__ import annotations

import os
import struct

import numpy as np

# Bytes per voxel for the MRC modes that may be met (0: 8-bit, 1: 16-bit signed,
# 2: 32-bit float, 6: 16-bit unsigned).
_MRC_BYTES_PER_VOXEL = {0: 1, 1: 2, 2: 4, 6: 2}


def read_mrc_header(path: str | os.PathLike) -> dict:
    """Parse the fixed 1024-byte MRC header.

    Returns nx, ny, nz, mode, voxel size in nm (the header stores Angstrom),
    the size the file should have, and whether the file on disk is complete.
    `complete == False` identifies truncated / still-transferring copies.
    """
    with open(path, "rb") as fh:
        h = fh.read(1024)
    if len(h) < 1024:
        raise ValueError(f"file is shorter than the 1024-byte MRC header: {len(h)} bytes")
    nx, ny, nz, mode = struct.unpack("<4i", h[0:16])
    mx, my, mz = struct.unpack("<3i", h[28:40])          # grid sampling
    cx, cy, cz = struct.unpack("<3f", h[40:52])          # cell size in Angstrom
    nsymbt = struct.unpack("<i", h[92:96])[0]            # extended-header bytes
    bpv = _MRC_BYTES_PER_VOXEL.get(mode)
    expected = 1024 + nsymbt + (nx * ny * nz * bpv if bpv else 0)
    vox_nm = tuple(round(c / m / 10.0, 5) if m else float("nan")
                   for c, m in zip((cx, cy, cz), (mx, my, mz)))
    actual = os.path.getsize(path)
    return dict(nx=nx, ny=ny, nz=nz, mode=mode,
                voxel_x_nm=vox_nm[0], voxel_y_nm=vox_nm[1], voxel_z_nm=vox_nm[2],
                ext_header_bytes=nsymbt, has_map_stamp=(h[208:212] == b"MAP "),
                expected_bytes=expected, actual_bytes=actual,
                complete=(actual == expected))


def open_mrc_uint8(path: str | os.PathLike) -> np.memmap:
    """Memory-map an 8-bit MRC as a read-only (z, y, x) uint8 array."""
    hd = read_mrc_header(path)
    if hd["mode"] != 0:
        raise ValueError(f"expected 8-bit MRC (mode 0), got mode {hd['mode']}")
    if not hd["complete"]:
        raise ValueError(f"MRC is truncated: {hd['actual_bytes']} of {hd['expected_bytes']} bytes")
    return np.memmap(path, dtype=np.uint8, mode="r", offset=1024 + hd["ext_header_bytes"],
                     shape=(hd["nz"], hd["ny"], hd["nx"]))
