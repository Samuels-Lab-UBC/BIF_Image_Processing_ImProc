# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
lmproc.tools.crosscheck_lif -- independent-decoder check for Leica .lif: Bio-Formats vs liffile.

Purpose
    For every image in every .lif to convert in catalog_series.csv, decode every plane with
    Bio-Formats (the reader the pipeline uses) and with liffile (C. Gohlke, an independent
    implementation) and compare SHA-256 per plane. A mismatch would mean the pipeline's source
    decode is itself questionable.

How to run (repository root, conda env lmproc; needs Java and the Bio-Formats jar, see lmproc/bf.py)
    python -m lmproc.tools.crosscheck_lif --catalog <work_dir>/catalog_series.csv --out <work_dir>/reports/lif_crosscheck.csv

Inputs   the catalogue (columns path, ext, action, series, lif_uuid optional) and the .lif files it
         names (opened read-only).
Output   --out CSV: file, path, series, name, match ('uuid' | 'name+occurrence' | 'none'), liffile_path,
         liffile_dims, planes, mismatched, status ('identical' | 'MISMATCH' | 'no liffile match' | 'ERROR'),
         error (the exception text of an ERROR row: a .lif that could not be opened gives one ERROR row per
         series; the other files are still checked).
Exit code 0 = every series identical; 1 = any other status, or no .lif series to check (prints NOT VERIFIED);
         2 = wrong command line, or --out inside the code repository.
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
import argparse
import hashlib
import os
import sys

import numpy as np
import pandas as pd

from lmproc.bf import Source, start_jvm


COLUMNS = ["file", "path", "series", "name", "match", "liffile_path", "liffile_dims", "planes", "mismatched",
           "status", "error"]


def check_file(path, g, liffile, rows: list, checked: set) -> None:
    """Compare every catalogue series of one .lif (rows of `g`); one row per series is appended to `rows` and its
    series number to `checked`. A series whose decoding raises gets status 'ERROR' and the others go on."""
    with liffile.LifFile(path) as lf, Source(path) as src:
        images = list(lf.images)
        seen = {}
        for r in g.itertuples():
            checked.add(r.series)
            try:
                info = src.series_info(int(r.series))
                k = seen.get(info["name"], 0)
                seen[info["name"]] = k + 1
                # exact match by the LAS X UniqueID recorded in the catalogue
                # (liffile LifImage.uuid); name + occurrence only as fallback
                uid = getattr(r, "lif_uuid", None)
                by_uid = [im for im in images if isinstance(uid, str) and getattr(im, "uuid", None) == uid]
                if len(by_uid) == 1:
                    im, how = by_uid[0], "uuid"
                else:
                    cands = [im for im in images if im.name == info["name"]
                             and type(im).__name__ != "LifFlimImage"]
                    if k >= len(cands):
                        rows.append(dict(file=os.path.basename(path), series=r.series, name=info["name"],
                                         match="none", status="no liffile match"))
                        continue
                    im, how = cands[k], "name+occurrence"
                arr = im.asarray()                       # dims e.g. ('Z','C','Y','X') or ('C','Y','X')
                dims = list(im.dims)
                n_bad = n = 0
                for i in range(info["image_count"]):
                    z, c, t = src.zct(int(r.series), i)
                    sel = []
                    for d in dims:
                        sel.append({"Z": z, "C": c, "T": t}.get(d, slice(None)))
                    lp = np.ascontiguousarray(arr[tuple(sel)])
                    bp = np.ascontiguousarray(src.read_plane(int(r.series), i))
                    n += 1
                    if hashlib.sha256(lp.astype(lp.dtype.newbyteorder("=")).tobytes()).digest() != \
                            hashlib.sha256(bp.tobytes()).digest():
                        n_bad += 1
                rows.append(dict(file=os.path.basename(path), path=path, series=r.series, name=info["name"],
                                 match=how, liffile_path=im.path,
                                 liffile_dims="".join(dims), planes=n, mismatched=n_bad,
                                 status="identical" if n_bad == 0 else "MISMATCH"))
                del arr
            except Exception as e:                       # this series is not verified; the next one is checked
                rows.append(dict(file=os.path.basename(path), path=path, series=r.series,
                                 status="ERROR", error=f"{type(e).__name__}: {e}"[:300]))


def main(argv=None):
    """Exit code: 0 = every series 'identical'; 1 = at least one series MISMATCH, 'no liffile match' or ERROR, or
    no .lif series to check (NOT VERIFIED); 2 = wrong command line (argparse)."""
    ap = argparse.ArgumentParser(prog="python -m lmproc.tools.crosscheck_lif",
                                 description="Bio-Formats vs liffile plane digests for every .lif series to convert.")
    ap.add_argument("--catalog", required=True, help="<work_dir>/catalog_series.csv")
    ap.add_argument("--out", required=True, help="output CSV")
    a = ap.parse_args(argv)
    from lmproc.cli import _inside                       # the test the main command applies to its output folders
    repo = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if _inside(a.out, repo):
        print(f"crosscheck_lif: --out ({a.out}) is inside the code repository; choose a file outside it",
              file=sys.stderr)
        return 2
    cat = pd.read_csv(a.catalog, low_memory=False)
    lifs = cat[(cat.ext == ".lif") & (cat.action == "convert")] if {"ext", "action"} <= set(cat.columns) \
        else cat.iloc[0:0]
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    if lifs.empty:                                       # nothing checked is not 'all identical'
        pd.DataFrame(columns=COLUMNS).to_csv(a.out, index=False)
        print(f"NOT VERIFIED: no .lif series to convert in {a.catalog}; nothing was checked")
        return 1
    import liffile
    start_jvm("1g")
    rows = []
    for path, g in lifs.groupby("path"):
        checked = set()
        try:
            check_file(path, g, liffile, rows, checked)
        except Exception as e:                           # file not readable: its series are ERROR rows, go on
            for r in g.itertuples():
                if r.series not in checked:
                    rows.append(dict(file=os.path.basename(path), path=path, series=r.series,
                                     status="ERROR", error=f"{type(e).__name__}: {e}"[:300]))
    df = pd.DataFrame(rows)
    df.to_csv(a.out, index=False)
    print(df.to_string())
    n_bad = int((df.status != "identical").sum())
    if n_bad:
        print(f"SEE MISMATCHES: {n_bad} of {len(df)} series not identical (MISMATCH, no liffile match or ERROR); "
              f"see {a.out}")
        return 1
    print("ALL IDENTICAL")
    return 0


if __name__ == "__main__":
    sys.exit(main())
