# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
emproc.vem.noise -- per-slice noise estimate for 2D electron micrographs.

Purpose
    noise_sigma() returns a relative noise figure (grey levels) for one 2D slice from the mean
    absolute second difference along x.

Method
    For independent Gaussian noise of standard deviation sigma the second difference
        d = a[x-1] - 2 a[x] + a[x+1]
    has standard deviation sqrt(6) * sigma and E|d| = sd * sqrt(2 / pi), so
        sigma = mean|d| * sqrt(pi / 2) / sqrt(6).
    The estimate is NOT quantised on 8-bit data (unlike a median-based estimator), but it
    includes a small contribution from real image structure. Use it to compare slices of the
    same region, not as an absolute noise figure. The caller must pass a crop that contains no
    zero padding.

Not a command-line script; import it:  from emproc.vem.noise import noise_sigma
Requires: numpy.
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
from __future__ import annotations

import numpy as np


def noise_sigma(img: np.ndarray) -> float:
    """Relative noise estimate (grey levels) for one 2D slice; see the module header."""
    a = img.astype(np.float32)
    d = a[:, 2:] - 2.0 * a[:, 1:-1] + a[:, :-2]
    return float(np.mean(np.abs(d)) * np.sqrt(np.pi / 2.0) / np.sqrt(6.0))
