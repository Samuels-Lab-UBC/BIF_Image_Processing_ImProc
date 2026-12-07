# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
lmproc.render - STEP 3. Projections -> 8-bit RGB PNGs for viewing.

INPUT   meta/<base>.proj.npz written by STEP 2 from the SAME decoded pixels
        that were verified into the OME-TIFF:
          t0    per-channel maximum-intensity projection (MIP) over Z at the
                first time point
          tmax  (time series only) per-channel MIP over Z and T
          bin   integer block-average factor applied for very large planes

DISPLAY (identical for every variant of one image, so a channel looks the
        same in a merge and on its own)
        For each channel: lo, hi = percentiles of its projection
        (render.fl_percentiles for FL/UNKNOWN, render.tl_percentiles for TL);
        v = clip((x - lo) / (hi - lo), 0, 1); linear, no gamma.
        Merge = additive RGB of v * colour (green (0,1,0), red (1,0,0),
        magenta (1,0,1), blue (0,0,1), cyan (0,1,1), yellow (1,1,0), grey
        (1,1,1)), clipped to [0, 1], x255. lo/hi and the fraction of pixels
        at or above hi (saturated in the PNG) are written to
        display_ranges.csv and into each PNG's text chunks.
        PNGs are for viewing and figures. They are NOT for quantification:
        auto-scaled per image, so brightness is not comparable between
        images. Quantify on the OME-TIFF.

VARIANTS (config render.merges; skipped with a recorded reason when the
        required channels are absent)
        merge_all          all FL channels + transmitted light
        merge_noTL         all FL channels
        green_red, green_magenta, green_magenta_red, red_magenta
        chNN_<name>_<colour> and chNN_<name>_grey   every FL channel alone
        chNN_<name>_grey   transmitted light / unrecognised channels alone
        rgb                colour-camera images, native 8-bit values
        FLIM_AUX channels (Leica TauContrast-gated intensity, mean arrival
        time) are kept in the OME-TIFF only.
        cs_projection (cellSens *_Maximum_Z.vsi): channel names are absent
        in these files, so every channel is UNKNOWN and only grey single-
        channel PNGs are written (no colours, no merges are guessed). Names
        proven to match the parent (lmproc/csmip.py) are used in file names;
        role stays UNKNOWN, so the PNGs stay grey.

SCALE BAR (every PNG; lmproc.scalebar, config render.scale_bar)
        Burned into the display copy from the OME physical pixel size X x the
        block-averaging factor; length, pixels and um/px are stored in the PNG
        text chunks and in scale_bars.csv. Uncalibrated images get no bar and
        are listed in scale_bar_missing.csv with the reason.
"""
from __future__ import annotations

import json
import os

import numpy as np
from PIL import Image
from PIL.PngImagePlugin import PngInfo

from . import naming as nm
from . import scalebar as sbar
from improc import provenance as _prov   # disclosed provenance record in metadata (docs/PROVENANCE.md)

RGB = {"green": (0, 1, 0), "red": (1, 0, 0), "magenta": (1, 0, 1), "blue": (0, 0, 1),
       "cyan": (0, 1, 1), "yellow": (1, 1, 0), "grey": (1, 1, 1)}


def display_range(img: np.ndarray, pct):
    lo, hi = np.percentile(img, pct)
    if not hi > lo:
        hi = lo + 1.0
    return float(lo), float(hi)


def scale(img, lo, hi):
    return np.clip((img.astype(np.float32) - lo) / (hi - lo), 0.0, 1.0)


def compose(layers):
    """layers: list of (v in [0,1] HxW, colour name) -> uint8 HxWx3."""
    h, w = layers[0][0].shape
    out = np.zeros((h, w, 3), np.float32)
    for v, col in layers:
        r, g, b = RGB[col]
        if r:
            out[..., 0] += v * r
        if g:
            out[..., 1] += v * g
        if b:
            out[..., 2] += v * b
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)


def save_png(path, arr, text: dict):
    from .convert import move_aside
    move_aside(nm.lp(path))                 # rule: never overwrite/delete
    info = PngInfo()
    for k, v in text.items():
        info.add_itxt(k, v if isinstance(v, str) else json.dumps(v, default=str))
    Image.fromarray(arr).save(nm.lp(path), pnginfo=info, compress_level=6)
    _prov.embed_png(nm.lp(path), "lmproc", "render")      # iTXt chunk only; IDAT unchanged


def _num_or_none(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if v == v else None          # NaN (empty CSV cell) -> None


def _text_or_empty(v) -> str:
    """CSV cells come back as NaN when empty; never write 'nan' into a PNG."""
    return "" if v is None or (isinstance(v, float) and v != v) else str(v)


NOT_VERIFIED_VARIANT = "all (conversion not verified)"   # `variant` of the png_skipped.csv row of such a series


def conversion_status(row: dict):
    """Status recorded by STEP 2 in meta/<base>.conversion.json ("ok", "FAILED_VERIFICATION", ...);
    None when the series has no conversion record, "UNREADABLE" when the record cannot be parsed."""
    meta_dir = os.path.join(os.path.dirname(os.path.dirname(row["out_tif"])), "meta")
    p = os.path.join(meta_dir, row["out_base"] + ".conversion.json")
    if not os.path.exists(p):
        return None
    try:
        with open(p, encoding="utf8") as fh:
            return json.load(fh).get("status")
    except (ValueError, OSError):
        return "UNREADABLE"


def render_series(row: dict, cfg: dict, versions: dict, bars: list | None = None,
                  bars_missing: list | None = None) -> tuple[list, list]:
    """Write all PNG variants for one converted series.
    Returns (png_rows, skipped_rows) for the manifest. When `bars` /
    `bars_missing` lists are given, one row per PNG is appended to them
    (scale_bars.csv / scale_bar_missing.csv)."""
    rc = cfg["render"]
    base = row["out_base"]
    # A conversion that failed verification is never rendered: its PNG would look like a good one. STEP 2
    # writes the projection sidecar for it too, so the check is on the conversion record, not on that file.
    cst = conversion_status(row)
    if cst is not None and cst != "ok":
        return [], [dict(base=base, variant=NOT_VERIFIED_VARIANT,
                         reason=f"conversion not verified (status {cst}): no PNG rendered")]
    meta_dir = os.path.join(os.path.dirname(os.path.dirname(row["out_tif"])), "meta")
    d = np.load(os.path.join(meta_dir, base + ".proj.npz"))
    pmeta = json.loads(bytes(d["meta"]).decode())
    chans = pmeta["channels"]
    binf = int(d["bin"])
    # Pixel size used for the scale bar: the value written into the OME-TIFF
    # (stored by convert in proj.npz; older npz files lack Y -> catalogue row).
    _e = row.get("enrich")
    enr = json.loads(_e) if isinstance(_e, str) and _e.strip() else (_e if isinstance(_e, dict) else {})
    px = _num_or_none(pmeta.get("physical_size_x_um"))
    py = _num_or_none(pmeta.get("physical_size_y_um", enr.get("physical_size_y_um") or row.get("physical_size_y_um")))
    bars = [] if bars is None else bars
    bars_missing = [] if bars_missing is None else bars_missing
    out_dir = row["out_png_dir"]
    os.makedirs(nm.lp(out_dir), exist_ok=True)
    stacks = [("t0", d["t0"])] + ([("tmax", d["tmax"])] if "tmax" in d.files else [])
    pngs, skipped = [], []
    common = {"Source": row["path"], "Series": str(row["series"]), "OME-TIFF": row["out_tif"],
              "Software": f"lmproc {versions.get('lmproc')} (git {versions.get('git_commit')})",
              "PixelSize_um": f"{px * binf:.6g}" if px else "unknown",
              "Construct": _text_or_empty(row.get("construct")),
              "Note": "Display image (auto-scaled, 8-bit). Quantify on the OME-TIFF."}

    for tag, P in stacks:
        sfx = "" if len(stacks) == 1 else ("__t0" if tag == "t0" else "__Tmax")
        proj_txt = ("MIP over Z" if pmeta["size_z"] > 1 else "single plane") + \
            ("" if tag == "t0" else " and T") + (", first time point" if tag == "t0" and len(stacks) > 1 else "")
        if binf > 1:
            proj_txt += f"; {binf}x{binf} block-averaged for display"

        def emit(variant, arr, used):
            fn = os.path.join(out_dir, f"{base}__{variant}{sfx}.png")
            # calibrated scale bar on EVERY PNG (or a recorded reason for none)
            arr, rec, why = sbar.bar_for(arr, px, py, binf, rc)
            if why:
                sb_txt = {"ScaleBar": "none", "ScaleBar_missing_reason": why}
                bars_missing.append(dict(out_folder=row["out_folder"], base=base, variant=variant + sfx,
                                         png=fn, reason=why, **rec))
            else:
                sb_txt = {"ScaleBar": "burned in (display copy only)",
                          "ScaleBar_um": f"{rec['scale_bar_um']:g}",
                          "ScaleBar_px": f"{rec['scale_bar_px']:.3f}",
                          "ScaleBar_um_per_px": f"{rec['um_per_px_png']:.6g}",
                          "ScaleBar_calibration": (f"OME PhysicalSizeX {rec['physical_size_x_um']:.6g} um"
                                                   f" x bin {binf}" + ("; X/Y anisotropic, X used"
                                                                        if rec.get("anisotropic") else ""))}
                bars.append(dict(out_folder=row["out_folder"], base=base, variant=variant + sfx, png=fn, **rec))
            save_png(fn, arr, {**common, "Variant": variant, "Projection": proj_txt,
                               "Channels": used, **sb_txt})
            sb_cols = dict(scale_bar_um=rec.get("scale_bar_um"), scale_bar_px=rec.get("scale_bar_px"),
                           um_per_px_png=rec.get("um_per_px_png"))
            for u in used:
                pngs.append(dict(out_folder=row["out_folder"], base=base, variant=variant + sfx,
                                 png=fn, projection=proj_txt, bin=binf, **sb_cols, **u))
            if not used:
                pngs.append(dict(out_folder=row["out_folder"], base=base, variant=variant + sfx,
                                 png=fn, projection=proj_txt, bin=binf, **sb_cols))

        if chans and chans[0].get("role") == "RGB":
            a = P[0]
            a = np.clip(a + 0.5, 0, 255).astype(np.uint8) if a.dtype != np.uint8 else a
            emit("rgb", a, [dict(channel=0, name="RGB", colour="native", lo=0, hi=255,
                                 saturated_fraction=float((a >= 255).mean()))])
            continue

        # per-channel display ranges (shared by all variants of this projection)
        v, rng = {}, {}
        for chn in chans:
            c = chn["index"]
            if chn["role"] in ("FL", "TL", "UNKNOWN") and c < P.shape[0]:
                pct = rc["tl_percentiles"] if chn["role"] == "TL" else rc["fl_percentiles"]
                lo, hi = display_range(P[c], pct)
                v[c] = scale(P[c], lo, hi)
                rng[c] = dict(channel=c, name=chn["name"], role=chn["role"], lo=lo, hi=hi,
                              percentiles=list(pct), saturated_fraction=float((P[c] >= hi).mean()))
        fl = [ch for ch in chans if ch["role"] == "FL" and ch["index"] in v]
        tl = [ch for ch in chans if ch["role"] == "TL" and ch["index"] in v][:1]

        def layer(ch, colour=None):
            col = colour or ch["colour"]
            return (v[ch["index"]], col), {**rng[ch["index"]], "colour": col}

        for mname, spec in rc["merges"].items():
            cols = spec["colours"]
            pick = []
            if "*" in cols:
                pick = list(fl)
                if "TL" in cols:
                    if not tl:
                        skipped.append(dict(base=base, variant=mname + sfx, reason="no transmitted-light channel (would equal merge_noTL)"))
                        continue
                    pick = tl + pick
                if len(fl) < 2 and "TL" not in cols:
                    skipped.append(dict(base=base, variant=mname + sfx, reason=f"{len(fl)} fluorescence channel(s); see single-channel PNG"))
                    continue
                if not fl:
                    skipped.append(dict(base=base, variant=mname + sfx, reason="no fluorescence channel"))
                    continue
            else:
                missing = [col for col in cols if not any(ch["colour"] == col for ch in fl)]
                if missing:
                    skipped.append(dict(base=base, variant=mname + sfx, reason="no channel for " + "+".join(missing)))
                    continue
                pick = [ch for ch in fl if ch["colour"] in cols]
            layers, used = zip(*[layer(ch, "grey" if ch["role"] == "TL" else None) for ch in pick])
            emit(mname, compose(list(layers)), list(used))

        if rc.get("single_channels", True):
            for ch in chans:
                c = ch["index"]
                if c not in v:
                    continue
                stem = f"ch{c:02d}_{nm.safe(ch['name'] or 'unnamed', 30)}"
                if ch["role"] == "FL":
                    (lv, col), u = layer(ch)
                    emit(f"{stem}_{col}", compose([(lv, col)]), [u])
                (lv, _), u = layer(ch, "grey")
                emit(f"{stem}_grey", compose([(lv, "grey")]), [u])
    return pngs, skipped
