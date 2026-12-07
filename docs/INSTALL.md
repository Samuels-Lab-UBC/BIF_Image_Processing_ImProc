# Installing ImProc 1.0.0

ImProc is distributed as one Python distribution, **`improc-microscopy`**, which provides the import packages
`lmproc` (with `lmproc.qc` and `lmproc.tools`) and `emproc` (with `emproc.vem` and `emproc.sem`) and three
commands:

| Command | Same as | Arm |
|---|---|---|
| `lmproc` | `python -m lmproc` | LmProc, light microscopy |
| `vemproc` | `python -m emproc.vem` | vEmProc, volume electron microscopy |
| `semproc` | `python -m emproc.sem` | SEmProc, two-dimensional scanning electron microscopy |

`python -m lmproc.qc` (quality control) and `python -m emproc --arms` have no separate console command.

ImProc 1.0.0 is **not on PyPI**. Install it from the GitHub tag `v1.0.0` as shown below. The PyPI name `improc`
belongs to an unrelated project: `pip install improc` does **not** install this software.

There are two routes:

1. **conda (supported, full functionality).** The pinned environments bring Java, the Bio-Formats jar and the
   bftools command-line tools, which pip cannot install. Use this route for vendor-file conversion with LmProc.
2. **pip (reduced).** Python packages only. Enough for SEmProc, vEmProc and `lmproc.qc`. The LmProc pipeline
   additionally needs a Java runtime and the Bio-Formats jar from somewhere else, and a clone of the repository
   (see [Known limits of a plain pip install](#known-limits-of-a-plain-pip-install)).

## Which do I need?

| I want to | Route | What to install |
|---|---|---|
| Convert, render and analyse light-microscopy vendor files (`lmproc`: catalog, convert, render, analyse, report), including FLIM | conda | clone at `v1.0.0`, `environment-lmproc.yml` |
| Run LmProc quality control only (`python -m lmproc.qc`) on an existing archive | pip or conda | `improc-microscopy[qc]` |
| Process FIB-SEM volumes and Dragonfly sessions (`vemproc`) | pip or conda | `improc-microscopy[em]`, or `environment-emproc.yml` |
| Process single SEM micrographs (`semproc`) | pip or conda | `improc-microscopy` (no extra), or `environment-emproc.yml` |
| Reproduce a published run exactly | conda | the environment file **and** its lock file (`environment-*.lock.txt`) |
| Everything | conda | both environment files |

## Route 1: conda (full functionality)

Requires git and conda (Miniforge, Mambaforge or Anaconda). The environments were solved and tested on 64-bit Windows.
On Windows with long paths disabled (the default), keep both the conda installation and the clone on a short
path such as `C:\ImProc`: package extraction under deep folders exceeds the 260-character path limit and
`conda env create` fails.

```bat
git clone --branch v1.0.0 --depth 1 https://github.com/reillyperovich/ImProc.git
cd ImProc
conda env create -f environment-lmproc.yml
conda env create -f environment-emproc.yml
```

`environment-lmproc.yml` contains Python 3.11, `openjdk` (the JVM that JPype starts), `bftools` 8.0.0 (which
supplies `bioformats_package.jar`) and every Python package of `lmproc`, `lmproc.qc` and `lmproc.tools`.
`environment-emproc.yml` contains the packages of both EM arms.

Then either run the arms from the repository root:

```bat
conda activate lmproc
python -m lmproc --config <your pipeline.yaml> --steps catalog,convert,render,analyse,report
```

or, inside the activated environment, also register the package and its commands without letting pip change
any conda package:

```bat
conda activate lmproc
python -m pip install --no-deps -e .
lmproc --help
```

`--no-deps` keeps the versions pinned by conda; `-e` (editable) keeps the code in the clone, which LmProc and
vEmProc need (see below). If the environment variable `PYTHONSAFEPATH` is set, `python -m ...` run from the
repository root does not find the packages; either set `PYTHONPATH` to the repository root or use the editable
install above.

## Route 2: pip (reduced)

Requires Python 3.11 or newer (only 3.11 is tested) and, for the `git+` form, git on the PATH. Use a fresh virtual
environment or conda environment.

The exact line for this release, with every extra:

```bat
python -m pip install "improc-microscopy[all] @ git+https://github.com/reillyperovich/ImProc.git@v1.0.0"
```

Without git, the same tag as an archive:

```bat
python -m pip install "improc-microscopy[all] @ https://github.com/reillyperovich/ImProc/archive/refs/tags/v1.0.0.zip"
```

Replace `[all]` with the extras you need, for example `[em]` or `[qc,flim]`, or leave it out for the core only.

For LmProc with pip, install from a clone in editable mode instead, so that the configuration templates and the
repository-relative checks are found:

```bat
git clone --branch v1.0.0 --depth 1 https://github.com/reillyperovich/ImProc.git
cd ImProc
python -m pip install -e ".[all]"
```

### Extras

The core (`pip install improc-microscopy`) installs numpy, pandas, PyYAML, tifffile, Pillow, matplotlib, liffile
and pypdf. That is enough to import every package, print the help of every command and run SEmProc completely.

| Extra | Adds | Needed for |
|---|---|---|
| `bioformats` | JPype1, imagecodecs, zarr | LmProc `catalog`/`convert` and every `lmproc` run (the command starts the JVM with Bio-Formats for each run). **Also needs a JVM and `bioformats_package.jar`, which pip cannot install.** |
| `flim` | phasorpy (which brings xarray and scikit-learn), scipy | LmProc FLIM analysis (fits, phasors). PTU raw exports also need `ptufile` (optional, untested, not included). |
| `qc` | scipy, requests | `python -m lmproc.qc` steps intensity-metrics and flim-flags (scipy); `references --online` (requests) |
| `em` | scipy, scikit-image, zstandard | vEmProc truez, morpho and traced (scipy), morpho (scikit-image), decoding of Dragonfly sessions in session-read, export-compare, morpho, traced and mesh (zstandard). vEmProc inventory, mrc, session-index and versions need only the core. |
| `all` | all of the above | everything that pip can supply; also what the test suites import |

### Java and Bio-Formats for a pip installation

LmProc looks for the jar and the JVM in this order (see `lmproc/bf.py`): the environment variables
`LMPROC_BF_JAR` (path to `bioformats_package.jar`) and `LMPROC_JVM` (path to the JVM library, `jvm.dll`,
`libjvm.so` or `libjvm.dylib`); then the active conda prefix and the Python installation prefix; then JPype's
default JVM. The simplest way to provide both is to install them into the same conda environment:

```bat
conda install -c conda-forge -c bioconda openjdk=17 bftools=8.0.0
```

The versions recorded in a run report (Bio-Formats, Java, every Python package) decide how a vendor file was
decoded. For results that must be reproduced, use Route 1 with the lock file.

The environment files pin the packages that ImProc imports, not their dependencies. A fresh build therefore gets the
newest compatible dependencies: in a fresh build of `environment-lmproc.yml` on 2026-12-06, six of them were newer
than in `environment-lmproc.lock.txt` (fonttools, idna, pip, pyside6, shiboken6, tornado; patch or minor versions).
The lock file records the environment in which the tests were run; compare it with `conda list` when a result must
match a published run exactly.

## Known limits of a plain pip install

These apply to a **non-editable** installation (a wheel, or `pip install` from a `git+` or archive URL), in
which the packages live in `site-packages` with no repository next to them. Route 1 and the editable install
of Route 2 do not have them.

1. **`lmproc --config ...` stops before anything starts** (exit code 2) with
   `the configuration template config\lmproc\pipeline.example.yaml was not found under ...site-packages`, followed
   by the command that clones the matching release: LmProc reads its template and the analysis/FLIM parameter
   blocks from `config/lmproc/` of the repository. `lmproc --help` and `python -m lmproc.qc` are not affected.
2. **vEmProc `session-read` export** looks for the Dragonfly export macro at `macros/emproc/` of the repository.
   Set `session_read.macro_file` in the configuration to the path of `dragonfly_export_session.py` (it is in
   the clone and in the source archive).
3. **The refusal of output folders "inside the code repository"** then refers to the installation folder
   (`site-packages`), not to any clone you may also have.

## Check the installation

After a pip installation (Route 2, plain or editable), from any folder outside the repository:

```bat
python -c "import lmproc, emproc, improc; print(lmproc.__version__, emproc.__version__, improc.__version__)"
lmproc --help
vemproc --help
semproc --help
vemproc --version
semproc --version
python -m lmproc --help
python -m emproc.vem --help
python -m emproc.sem --help
python -m emproc --arms
python -m lmproc.qc --list-steps
python -m improc provenance --show
```

Each command exits with code 0. The version printed is `1.0.0`.

## Running the tests

The tests are in the repository, not in the installed package. From the root of a clone, in the environment of
the arm:

```bat
python -m unittest discover -s tests/emproc -t . -v
python -m unittest discover -s tests/lmproc -v
python -m unittest discover -s tests/improc -t . -v
python -m unittest discover -s tests/tools -t . -v
```

The test modules put the repository root first on `sys.path` and start their subprocesses with `PYTHONPATH` set
to it, so inside a clone they always test the clone's source, even when a copy is installed. To test an
installed copy instead, copy `tests/`, `config/`, `macros/`, `docs/` and `tools/` (but not `lmproc/` or
`emproc/`) to an empty folder and run the same commands there. In that layout some tests fail for the reasons
listed under [Known limits of a plain pip install](#known-limits-of-a-plain-pip-install), and because a few
tests read the package source files from the repository folder.

## Building the wheel and source archive yourself

```bat
python -m pip install build
python -m build
```

This writes `dist/improc_microscopy-1.0.0-py3-none-any.whl` and `dist/improc_microscopy-1.0.0.tar.gz`. The wheel
holds only `improc/`, `lmproc/` and `emproc/` (with the README files and the reference tables of `lmproc.qc`). The source
archive also holds the licence and citation files, the documentation text, the conda environment files and the
configuration templates; it holds no tests and no figures. If the isolated build environment cannot be created
(for example, no network access), install `setuptools>=77` and `wheel` and run `python -m build --no-isolation`.

## Uninstalling

```bat
python -m pip uninstall improc-microscopy
```

Credit: Reilly J. Perovich, https://orcid.org/0009-0002-2767-9060
