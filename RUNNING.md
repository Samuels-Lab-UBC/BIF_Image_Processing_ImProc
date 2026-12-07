# Running ImProc

![ImProc overview: instruments and files, named steps of each arm, outputs](docs/figures/improc_overview.png)

*Figure: what each arm reads, the named steps it runs and what it writes. Regenerate with
`python docs/make_overview_figure.py` (needs matplotlib only; exits 1 if any two labels overlap).*

Three arms: **LmProc** (`lmproc`, light microscopy), and the two electron-microscopy sub-arms of `emproc`,
**vEmProc** (`emproc.vem`, volume EM) and **SEmProc** (`emproc.sem`, 2D SEM). LmProc has its own pinned conda
environment; the two EM sub-arms share one. Run every command from the repository root. Full detail:
[lmproc/README.md](lmproc/README.md), [emproc/vem/README.md](emproc/vem/README.md),
[docs/emproc/sem/README.md](docs/emproc/sem/README.md).

## Common to all arms

| Rule | What it means for you |
|---|---|
| Configuration lives outside the repository | Copy the arm's template to your own folder and fill in every `<placeholder>`. An unfilled placeholder, an unknown key or step name, or an output folder inside the repository stops the run before any step starts (exit code `2`). |
| Sources are read-only | Source folders are only read. Everything is written under the output folders you configure. |
| Sizes come from the data | Pixel and voxel sizes are read from each file's metadata, never assumed (SEmProc never infers pixel size from magnification). |
| Exit codes | `0` everything requested succeeded and was verified; `1` at least one item (series, step or micrograph) failed or could not be verified, the rest still ran; `2` command line or configuration refused, nothing started. Exceptions known in this release: [KNOWN_ISSUES.md](KNOWN_ISSUES.md). |
| Tests need no microscope data | The tests generate synthetic inputs and run offline. |
| Short paths on Windows | With Windows long paths disabled (the default), keep the conda installation and the clone on a short path such as `C:\ImProc`; `conda env create` fails when extracted package paths exceed 260 characters. |
| Safe-path Python | If `PYTHONSAFEPATH` is set (or Python runs with `-P`), `python -m lmproc` / `python -m emproc.vem` cannot find the package. Set `PYTHONPATH` to the repository root: `$env:PYTHONPATH = (Get-Location).Path` (PowerShell) or `set PYTHONPATH=%CD%` (cmd). |

## LmProc: light microscopy (`python -m lmproc`)

Reads Evident cellSens `.vsi`/`.ets`, Leica LAS X `.lif` and any other format Bio-Formats reads.

```bat
:: 1. once per machine: environment and tests (the Bio-Formats tests use the Java of the environment)
conda env create -f environment-lmproc.yml
conda activate lmproc
python -m unittest discover -s tests/lmproc

:: 2. configure: copy config/lmproc/pipeline.example.yaml outside the repository; fill in
::    sources, output_root, work_dir, config_dir and timezone (an IANA time-zone name)

:: 3. catalogue, then confirm the proposed names in <config_dir>/sessions.csv and run catalog again
python -m lmproc --config <your pipeline.yaml> --steps catalog

:: 4. convert, render, analyse, report; then check the run
python -m lmproc --config <your pipeline.yaml> --steps convert,render,analyse,report
python -m lmproc.tools.qa_full_run --config <your pipeline.yaml>
```

- Trial and partial runs: `--limit N`, `--match "<regex>"`, `--match-base "<regex>"`. Redo finished series with `--force`.
- Results: `<work_dir>/run.log` and `<work_dir>/reports/`; failed series are listed in `conversion_log.csv` and
  `analysis_skipped.csv`.
- Quality control on a processed archive: `python -m lmproc.qc --list-steps`, then `python -m lmproc.qc <step> --help`
  (template `config/lmproc/qc/qc.example.yaml`; input tables in [docs/lmproc/qc/INPUT_SCHEMA.md](docs/lmproc/qc/INPUT_SCHEMA.md)).

## EM environment (vEmProc and SEmProc)

```bat
conda env create -f environment-emproc.yml
conda activate emproc
python -m emproc --arms
python -m unittest discover -s tests/emproc -t .
```

## vEmProc: volume EM (`python -m emproc.vem`)

Reads MRC volumes with the depth-resampling sidecar, Dragonfly `.ORSSession` files, Dragonfly exports and STL meshes.

```bat
:: configure: copy config/emproc/vem/pipeline.example.yaml outside the repository; fill in your paths and work_dir
python -m emproc.vem --list-steps
python -m emproc.vem --config <your pipeline.yaml> --steps inventory,mrc,session-index
python -m emproc.vem --config <your pipeline.yaml> --steps all
```

- With `--steps all`, a step whose configuration section is absent is skipped with a message; a step named in
  `--steps` without its section is refused (exit code `2`).
- Results: `<work_dir>/<step name with underscores>/`; file names in [docs/emproc/vem/WORKFLOW.md](docs/emproc/vem/WORKFLOW.md), section 4.
- `python -m emproc` is a deprecated alias of `python -m emproc.vem`.
- Dragonfly export macro (runs inside Dragonfly only): [macros/emproc/README.md](macros/emproc/README.md).
- Exit code 1 also when a check compared nothing (`export-compare` without an export, or with objects the macro
  failed to export, prints `NOT VERIFIED`) and when no step ran.
- Memory: a session whose label images have about 0.66 billion voxels needed about 14.3 GiB; 16 GB of RAM is the
  practical minimum.

## SEmProc: 2D SEM micrographs (`python -m emproc.sem`)

Reads Zeiss SmartSEM TIFFs (tag 34118) and Hitachi SU images with their `[SemImageFile]` sidecars.

```bat
:: configure: copy config/emproc/sem/pipeline.example.yaml outside the repository; replace <data-root> and <work-dir>
python -m emproc.sem --list-steps
python -m emproc.sem --config <your pipeline.yaml> --steps all
python -m emproc.sem --config <your pipeline.yaml> --steps catalog,convert
```

- Steps always run in the order catalog -> convert -> render -> analyse -> report.
- Results: `<work_dir>/{catalog,convert,render,analyse,report}/`; per-step `errors.csv`; `report/summary.md` and
  `report/METHODS_sem.md`. Details in [docs/emproc/sem/WORKFLOW.md](docs/emproc/sem/WORKFLOW.md).

## Before every pull request

```bat
python -m unittest discover -s tests/lmproc
python -m unittest discover -s tests/emproc -t .
python -m unittest discover -s tests/improc -t .
python -m unittest discover -s tests/tools -t .
```

The `tests` workflow (`.github/workflows/tests.yml`) runs these in each arm's pinned environment on Windows for every
pull request. It reports the number of tests run as an annotation and fails if none ran, because the pinned Python
3.11 reports success when it finds no test.

Maintainers also run the private-reference check, `python tools/check_private_refs.py --denylist <file kept outside
this repository>`, before merging. Its term list is private, so it is not part of the public workflow and contributors
cannot run it.

Credit: Reilly Perovich (https://orcid.org/0009-0002-2767-9060).
