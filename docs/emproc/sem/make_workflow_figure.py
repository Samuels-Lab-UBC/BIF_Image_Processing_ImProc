# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
make_workflow_figure.py -- draw the SEmProc workflow schematic (docs/emproc/sem/figures/workflow.png).

Purpose
    One row per step: what the step reads, what it does, what it writes. The rows are grouped: the
    three steps that work on each converted micrograph share a bracket; catalog and report act on the whole run.
    A footer names the checks that every run makes.
How to run (from the repository root)
    python docs/emproc/sem/make_workflow_figure.py
Requires: matplotlib. Output: docs/emproc/sem/figures/workflow.png (300 dpi) and workflow.svg
    (text kept as text: svg.fonttype "none"; no date stamp and a fixed id salt, so a rerun on the
    same matplotlib version gives the same file).
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["svg.fonttype"] = "none"      # editable text in the SVG, not glyph outlines
matplotlib.rcParams["svg.hashsalt"] = "semproc-workflow"   # stable element ids between reruns
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

# (group, input, step name, what the step does, output)
ROWS = [
    (None, "Zeiss TIFF; Hitachi image + sidecar", "catalog", "recognise by signature; SHA-256 duplicates; twins; all vendor keys; data bar", "micrograph and metadata tables"),
    ("Per micrograph", "Catalogued micrograph", "convert", "lossless OME-TIFF with pixel size, vendor keys, data-bar ROI", "OME-TIFF, conversion table"),
    ("Per micrograph", "OME-TIFF", "render", "valid region with scale bar from metadata; untouched frame", "PNGs, scale-bar table"),
    ("Per micrograph", "OME-TIFF", "analyse", "histogram, saturation, noise, sharpness, stripe index, drift", "image-quality table"),
    (None, "All tables", "report", "summary, acquisition table, generated methods paragraph", "report, methods text"),
]
GREY, BLUE = "#e6e6e6", "#2b6ca3"
BASE, SMALL = 8, 7


def box(ax, x, y, w, h, text, face, color="black", weight="normal", size=BASE):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.0,rounding_size=0.03", linewidth=0, facecolor=face))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=color, fontweight=weight)


def main():
    plt.rcParams.update({"font.family": ["DejaVu Sans", "sans-serif"], "font.size": BASE, "savefig.dpi": 300})
    n = len(ROWS)
    row_h, gap = 0.26, 0.085                       # inches
    # Column widths are measured from the text they must hold, so that no label can spill out of its box.
    probe = plt.figure(figsize=(4, 1))
    rend = probe.canvas.get_renderer()

    def width_in(text, size, weight="normal"):
        t = probe.text(0, 0, text, fontsize=size, fontweight=weight)
        w = t.get_window_extent(rend).width / probe.dpi
        t.remove()
        return w

    pad = 0.10                                     # inches of padding on each side of a boxed label
    heads = ("Reads (never modified)", "Step", "What it does", "Writes under work_dir")
    w_in = max([width_in(r[1], BASE) for r in ROWS] + [width_in(heads[0], BASE, "bold")]) + 2 * pad
    w_st = max([width_in(r[2], BASE, "bold") for r in ROWS] + [width_in(heads[1], BASE, "bold")]) + 2 * pad
    w_de = max([width_in(r[3], SMALL) for r in ROWS] + [width_in(heads[2], BASE, "bold")]) + pad
    w_out = max([width_in(r[4], BASE) for r in ROWS] + [width_in(heads[3], BASE, "bold")]) + 2 * pad
    plt.close(probe)
    arrow, left = 0.26, 0.34                       # inches: arrow gap, room for the group labels
    x_in = left
    x_st = x_in + w_in + arrow
    x_de = x_st + w_st + 0.06
    x_out = x_de + w_de + arrow
    fig_w = x_out + w_out + 0.05
    top = n * (row_h + gap)
    fig_h = top + 0.75
    fig = plt.figure(figsize=(fig_w, fig_h))
    ax = fig.add_axes([0, 0, 1, 1])                # one data unit = one inch
    ax.set_xlim(0, fig_w)
    ax.set_ylim(-0.50, top + 0.25)
    ax.axis("off")
    for label, x, w in zip(heads, (x_in, x_st, x_de, x_out), (w_in, w_st, w_de, w_out)):
        ax.text(x + w / 2, top + 0.06, label, ha="center", va="bottom", fontsize=BASE, fontweight="bold")
    spans = {}
    for i, (group, inp, step, what, out) in enumerate(ROWS):
        y = top - (i + 1) * (row_h + gap) + gap
        if group:                                  # rows without a group get no bracket
            spans.setdefault(group, []).append(y)
        box(ax, x_in, y, w_in, row_h, inp, GREY)
        box(ax, x_st, y, w_st, row_h, step, BLUE, color="white", weight="bold")
        ax.text(x_de + 0.04, y + row_h / 2, what, ha="left", va="center", fontsize=SMALL)
        box(ax, x_out, y, w_out, row_h, out, GREY)
        for x0, x1 in ((x_in + w_in, x_st), (x_de + w_de, x_out)):
            ax.annotate("", xy=(x1 - 0.03, y + row_h / 2), xytext=(x0 + 0.03, y + row_h / 2),
                        arrowprops=dict(arrowstyle="-|>", color="#555555", lw=0.8, shrinkA=0, shrinkB=0))
    for group, ys in spans.items():                # group brackets on the left
        y0, y1 = min(ys), max(ys) + row_h
        ax.plot([left - 0.08, left - 0.08], [y0, y1], color="#555555", lw=1.0)
        ax.text(left - 0.20, (y0 + y1) / 2, group, rotation=90, ha="center", va="center", fontsize=BASE)
    ax.text(fig_w / 2, -0.12, "Checks in every run: pixel SHA-256 after read-back; pixel size against field width; "
            "data bar detected, never cropped; exit 1 if any item fails", ha="center", va="center", fontsize=SMALL, color="#333333")
    ax.text(fig_w / 2, -0.36, "python -m emproc.sem --config <pipeline.yaml> --steps <names>", ha="center", va="center",
            fontsize=SMALL, family=["DejaVu Sans Mono", "monospace"])
    out = Path(__file__).resolve().parent / "figures"
    out.mkdir(exist_ok=True)
    fig.savefig(out / "workflow.png")
    fig.savefig(out / "workflow.svg", metadata={"Date": None})
    return fig


if __name__ == "__main__":
    main()
