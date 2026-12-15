# ImProc 1.2.0 at the UBC Bioimaging Facility: quick start

For staff and users of the UBC Bioimaging Facility (BIF). This repository is the facility copy of
[ImProc](https://github.com/reillyperovich/ImProc), frozen at ImProc v1.2.0 (tag `bif-v1.2.0`): the code, tests,
configuration templates and environments are those of ImProc v1.2.0, unchanged. The earlier copy of ImProc v1.0.0
is the tag `bif-v1.0.0`. The facility copy adds this page,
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
git clone --branch bif-v1.2.0 --depth 1 https://github.com/Samuels-Lab-UBC/BIF_Image_Processing_ImProc.git <your folder>\ImProc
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

## 4. Keep and cite

Outputs are yours: keep the run folder's `run.log`, the reports, `improc_manifest.json` and the generated methods
paragraph with your data. `python -m improc verify <output folder>` later checks every file against the manifest
(exit code `0` all data files as written). Please cite ImProc as given in [CITATION.cff](../../CITATION.cff) in publications,
presentations and reports that use its outputs. A manuscript describing ImProc is in preparation; once it is
published, please cite it as well (see "How to cite" in the [README](../../README.md)). If ImProc is the only
quantitative analysis of your microscopy research, consider inviting Reilly Perovich as a co-author on your paper or
other output, in addition to citing ImProc.

## 5. Problems

Open an issue in this repository with: workstation, arm, the command, the exit code and the last lines of `run.log`.
Issues are public: attach no images and no sample descriptions, and remove paths that name a project. A defect in the
code itself belongs upstream, at https://github.com/reillyperovich/ImProc/issues.
