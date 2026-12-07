# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
tests/emproc/sem/_helpers.py -- shared setup of the SEmProc tests (not a test module).

Purpose
    Put the repository root on sys.path, import the synthetic generator under a name that cannot
    clash with tests/emproc/synth.py, build the standard synthetic source tree, run the command line
    in this process or in a subprocess, and take a census of a folder (size, mtime, SHA-256).
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import os
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_spec = importlib.util.spec_from_file_location("emproc_sem_test_synth", HERE / "synth.py")
synth = importlib.util.module_from_spec(_spec)
sys.modules["emproc_sem_test_synth"] = synth
_spec.loader.exec_module(synth)


def build_tree(src: Path) -> dict:
    """Standard synthetic source tree; returns the paths written."""
    src = Path(src)
    p = {}
    p["zeiss_plain"] = synth.write_zeiss(src / "zeiss" / "plain.tif")
    p["zeiss_zone"] = synth.write_zeiss(src / "zeiss" / "zone.tif",
                                        frame=synth.add_smartsem_zone(synth.content(seed=4), 200, 40))
    p["zeiss_copy"] = src / "zeiss" / "sub" / "copy_of_plain.tif"
    p["zeiss_copy"].parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(p["zeiss_plain"], p["zeiss_copy"])
    p["zeiss_stack"] = synth.write_zeiss(src / "zeiss" / "stack.tif", pages=3)
    p["vp"] = synth.write_hitachi(src / "hitachi", "vp_0001", raw_twin=True, band=30)
    p["hv"] = synth.write_hitachi(src / "hitachi", "hv_0002", vacuum="", raw_twin=True, seed=7)
    (src / "hitachi" / "orphan.txt").write_bytes(
        b"\xff\xfe" + synth.sidecar_text("missing.tif").encode("utf-16-le"))
    (src / "notes.txt").write_text("not a sidecar\n", encoding="utf-8")
    import numpy as np
    import tifffile
    tifffile.imwrite(src / "other.tif", np.zeros((8, 8), np.uint8))
    return p


def write_config(path: Path, sources, work_dir, **sections) -> Path:
    """YAML configuration with the given sources, work_dir and optional sections."""
    data = {"sources": [str(s) for s in sources], "work_dir": str(work_dir), **sections}
    Path(path).write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    return Path(path)


def run_cli(args: list[str]) -> tuple[int, str, str]:
    """emproc.sem.cli.main in this process; returns (exit code, stdout, stderr)."""
    from emproc.sem import cli

    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(args)
    return code, out.getvalue(), err.getvalue()


def run_subprocess(args: list[str]) -> subprocess.CompletedProcess:
    """`python -m emproc.sem <args>` from the repository root in a fresh interpreter."""
    env = dict(os.environ)
    env.pop("PYTHONSAFEPATH", None)
    env["PYTHONPATH"] = str(ROOT) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    return subprocess.run([sys.executable, "-m", "emproc.sem", *args], cwd=str(ROOT), env=env,
                          capture_output=True, text=True, timeout=600)


def census(folder: Path) -> dict:
    """relative path -> (size, mtime_ns, SHA-256) of every file below folder."""
    out = {}
    for p in sorted(Path(folder).rglob("*")):
        if p.is_file():
            st = p.stat()
            out[p.relative_to(folder).as_posix()] = (st.st_size, st.st_mtime_ns,
                                                     hashlib.sha256(p.read_bytes()).hexdigest())
    return out


def all_bytes(folder: Path, skip=("run_info.json", "improc_manifest.json")) -> dict:
    """relative path -> bytes of every output file (for the determinism test)."""
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(Path(folder).rglob("*"))
            if p.is_file() and p.name not in skip}
