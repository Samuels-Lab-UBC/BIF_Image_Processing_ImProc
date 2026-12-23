# ImProc 1.3.1 at the UBC Bioimaging Facility: quick start

For staff and users of the UBC Bioimaging Facility (BIF). This repository is the facility copy of
[ImProc](https://github.com/reillyperovich/ImProc), frozen at ImProc v1.3.1 (tag `bif-v1.3.1`): the code, tests,
configuration templates and environments are those of ImProc v1.3.1, unchanged. The earlier copies are the tags
`bif-v1.3.0`, `bif-v1.2.0` and `bif-v1.0.0`. The facility copy adds this page,
the instrument and compute notes in [../UBC_RESOURCES.md](../UBC_RESOURCES.md), and a section in the README.

ImProc is licensed under the Apache License, Version 2.0 ([LICENSE](../../LICENSE), [NOTICE](../../NOTICE)): you may
use, modify and share it under that licence. The author asks that work which uses ImProc cite it
([CITATION.cff](../../CITATION.cff)); the request is not a licence condition. Full commands for every arm:
[RUNNING.md](../../RUNNING.md). Installation in full: [docs/INSTALL.md](../INSTALL.md). Known issues of this
release: [KNOWN_ISSUES.md](../../KNOWN_ISSUES.md).

## Which workstation for which arm

| Workstation | Hardware | Use it for |
|---|---|---|
| Image-processing PC | NVIDIA RTX 4000 Ada (20 GiB), 255 GiB RAM, 32 logical CPUs, Windows 11 Pro for Workstations | **LmProc** (IXplore SpinSR `.vsi`/`.ets`, Stellaris 8 DIVE `.lif`, FLIM); **SEmProc** |
| Dragonfly PC | NVIDIA RTX A5500 (24 GiB), 128 GiB RAM, 80 logical CPUs, Windows 11 Pro for Workstations, Dragonfly installed | **vEmProc** (Crossbeam 350 FIB-SEM volumes, Dragonfly `.ORSSession`, the Dragonfly export macro); **SEmProc** |

ImProc runs on the CPU; it does not need the GPU. Any Windows, macOS or Linux computer with the environment works too.

## Ground rules on shared machines

1. Work only inside your own folders. Everything else on the machine, including other users' data, is read-only to you.
2. Keep the code, your configuration files and your outputs in **three separate folders you own**. The pipeline
   commands refuse to write inside the code folder, and they only read your source data.
3. Keep the environment manager and the clone on short paths. With Windows long paths disabled (the default),
   package extraction under deep folders exceeds the 260-character limit; micromamba with a short root (`C:\mm`)
   avoids it. Name your environments after yourself (`-n lmproc-<you>`) so they do not collide with another user's.

## 1. Get the code (once per release)

```bat
git clone --branch bif-v1.3.1 --depth 1 https://github.com/Samuels-Lab-UBC/BIF_Image_Processing_ImProc.git <your folder>\ImProc
```

Run every command below from that folder (the one that holds `README.md`).

## 2. Create the environments and run the tests (once per machine and user)

PowerShell, from the repository folder. With conda instead of micromamba, use
`conda env create -f <file> -n <name>` with the same names.

```powershell
$env:MAMBA_ROOT_PREFIX = "C:\mm"
# Image-processing PC (LmProc)
micromamba create -y -f environment-lmproc.yml -n lmproc-<you>
micromamba run -n lmproc-<you> python -m unittest discover -s tests/lmproc
# Either PC (vEmProc and SEmProc share one environment)
micromamba create -y -f environment-emproc.yml -n emproc-<you>
micromamba run -n emproc-<you> python -m emproc --arms
micromamba run -n emproc-<you> python -m unittest discover -s tests/emproc -t .
# In either environment
micromamba run -n emproc-<you> python -m unittest discover -s tests/improc -t .
micromamba run -n emproc-<you> python -m unittest discover -s tests/tools -t .
```

An environment made for 1.2.0 or 1.3.0 can be used as it is: the environment files have not changed. LmProc takes Java and
Bio-Formats only from the environment that runs it, so use the one made from `environment-lmproc.yml` for LmProc.

Each command must end in `OK`; a few tests that need another operating system or an optional package may be
reported as skipped. The number of tests in each suite is given in the table "The three arms" of the
[README](../../README.md). The tests use synthetic data only and need no network. If a test fails, stop and report
it (section 5).

Then a first run on synthetic data, offline, in a new folder of your own (about a minute):

```powershell
micromamba run -n lmproc-<you> python -m improc quickstart <your folder>\improc_quickstart_lm
micromamba run -n emproc-<you> python -m improc quickstart <your folder>\improc_quickstart_em
```

The last line must read `quickstart: ... OK` ([RUNNING.md](../../RUNNING.md)).

## 3. First run of each arm

Copy the arm's template to your configuration folder, replace every `<placeholder>`, then:

| Arm | Template | First command |
|---|---|---|
| LmProc | `config/lmproc/pipeline.example.yaml` | `python -m lmproc --config <your yaml> --steps catalog` |
| vEmProc | `config/emproc/vem/pipeline.example.yaml` | `python -m emproc.vem --config <your yaml> --steps inventory,mrc,session-index` |
| SEmProc | `config/emproc/sem/pipeline.example.yaml` | `python -m emproc.sem --config <your yaml> --steps catalog,convert` |

Run them with `micromamba run -n <env> ...` or after `micromamba activate <env>`. In the LmProc template, set
`timezone` to `America/Vancouver`: acquisition dates are converted from UTC to that zone. LmProc then asks you to
confirm the proposed names in `<config_dir>/sessions.csv` before `convert,render,analyse,report`. Exit code `0` =
everything requested succeeded, `1` = at least one item failed or could not be verified, or a run manifest could not
be written (listed in the run log and the step's tables; the rest ran), `2` = command line or configuration refused,
nothing started.

Instrument specifics that matter: record SoRa versus 50 µm disk for every SpinSR image; Crossbeam voxel size is read
from each run (never assumed); Hitachi SU8700 images need their `[SemImageFile]` sidecar next to them; Dragonfly macros
run inside Dragonfly only ([macros/emproc/README.md](../../macros/emproc/README.md)). For a `.vsi` whose `.ets`
files lie in several `stack*` folders, the conversion identifier leaves out repeated file names; check such a source
against the digests in `meta/<base>.conversion.json` ([KNOWN_ISSUES.md](../../KNOWN_ISSUES.md), entry 29).

New in 1.3.1, for LmProc:

- **Check your source files once.** 1.3.0 and earlier could convert a file that was cut short, for example by a copy that
  stopped early, with status `ok` and with black, scrambled or missing planes. Run
  `python -m lmproc.tools.check_sources <folder>` on your source folders. It changes no file. Copy each file that it calls
  `INCOMPLETE` again from the microscope computer, and convert it once more (entry 54).
- **A file that was cut short is refused**, with the status `REFUSED_INCOMPLETE_SOURCE` and exit code 1. A `.vsi` with an
  `.ets` file that was cut short is called `unreadable` by `catalog` instead; `check_sources` tells you whether that is the
  reason. A file that is marked `ends in zeros` was converted: look at its last planes, or compare the file with the original.
- **A replaced source file is noticed**, and its series are converted again. Outputs that are no longer accepted are moved to
  `tif/_superseded/`; an image that fails a check is in `tif/_failed/` ([docs/UPGRADING.md](../UPGRADING.md), entries 27 to 34).
- **After exit code 1**, look in `run.log` for `FAIL`, `ERROR` and `NOT ACCEPTED AS DONE`. The tables now give
  such a series as failed too, with rare exceptions (entry 57). One of them is a run with `--force`: if it has an `ERROR` line
  for a series, run again without `--force`.

Since 1.3.0, for LmProc:

- **Continuing a folder that 1.2.0 made.** Keep its `improc_manifest.json` files and `_superseded` folders until your
  first run with 1.3.1: they are the evidence that the finished files are unchanged. That run reads every output once.
  Without them, and for files of 1.0.0, the series are converted again ([docs/UPGRADING.md](../UPGRADING.md)).
- **Several files at a time.** `--jobs N` converts N source files at once. Each job needs the memory of a whole run, and
  one file alone gains nothing. The machine is shared: start with `--jobs 2`
  ([docs/lmproc/WORKFLOW.md](../lmproc/WORKFLOW.md), "Worker processes").
- **Large `.lif` files.** If `run.log` has a `WARNING` about the Java heap, stop the run, set `jvm_heap` in your
  configuration to the value it names, and start again (entry 45).
- **The methods paragraph** no longer names a microscope. Up to 1.2.0 it named the SpinSR, the BX53 and the Stellaris 8
  for every input: check text that you took from it, and fill in the microscope yourself (entry 47).

## 4. Keep and cite

Outputs are yours: keep the run folder's `run.log`, the reports, `improc_manifest.json`, the `_superseded` folders
and the draft of the methods paragraph with your data. `python -m improc verify <output folder>` later checks every
file against the manifest of the run that wrote it (exit code `0` all data files as written). Please cite ImProc as
given in [CITATION.cff](../../CITATION.cff) in publications, presentations and reports that use its outputs. A
manuscript describing ImProc is in preparation; once it is published, please cite it as well (see "How to cite" in the [README](../../README.md)). If ImProc is the only
quantitative analysis of your microscopy research, consider inviting Reilly Perovich as a co-author on your paper or
other output, in addition to citing ImProc.

## 5. Problems

Open an issue in this repository with: workstation, arm, the command, the exit code and the last lines of `run.log`.
Issues are public: attach no images and no sample descriptions, and remove paths that name a project. A defect in the
code itself belongs upstream, at https://github.com/reillyperovich/ImProc/issues.
