# ImProc 1.4.1 at the UBC Bioimaging Facility: quick start

For staff and users of the UBC Bioimaging Facility (BIF). This repository is the facility copy of
[ImProc](https://github.com/reillyperovich/ImProc), frozen at ImProc v1.4.1 (tag `bif-v1.4.1`): the code, tests,
configuration templates and environments are those of ImProc v1.4.1, unchanged. The earlier copies are the tags
`bif-v1.4.0`, `bif-v1.3.1`, `bif-v1.3.0`, `bif-v1.2.0` and `bif-v1.0.0`. The facility copy adds this page,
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

ImProc runs on the CPU; it does not need the GPU. Any Windows or Linux computer with the environment works too;
on Macs with Apple silicon only the tests with small files have run.

## Ground rules on shared machines

1. Work only inside your own folders. Everything else on the machine, including other users' data, is read-only to you.
2. Keep the code, your configuration files and your outputs in **three separate folders you own**. The pipeline
   commands refuse to write inside the code folder, and they only read your source data.
3. Keep the environment manager and the clone on short paths. With Windows long paths disabled (the default),
   package extraction under deep folders exceeds the 260-character limit; micromamba with a short root (`C:\mm`)
   avoids it. Name your environments after yourself (`-n lmproc-<you>`) so they do not collide with another user's.

## 1. Get the code (once per release)

```bat
git clone --branch bif-v1.4.1 --depth 1 https://github.com/Samuels-Lab-UBC/BIF_Image_Processing_ImProc.git <your folder>\ImProc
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

**If you have an environment of an earlier copy:** the one for vEmProc and SEmProc can be used as it is. So can the one for
LmProc, when it is of the copy `bif-v1.4.0`. That of an older copy needs one more package, h5py. Make it again with the command above, or
add the package to it:

```powershell
micromamba run -n lmproc-<you> python -m pip install h5py==3.16.0
```

LmProc takes Java and Bio-Formats only from the environment that runs it, so use the one made from `environment-lmproc.yml`
for LmProc.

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
run inside Dragonfly only ([macros/emproc/README.md](../../macros/emproc/README.md)).

New in 1.4.1. Please use no earlier copy any more: this one corrects pixel sizes, scale bars and pictures that earlier copies could write
wrongly with the status `ok`. Most images are right. The [release notes](https://github.com/reillyperovich/ImProc/releases/tag/v1.4.1)
name every kind of file concerned.

- **Run it once over your earlier results.** Put the microscope files in the folders where they were, then run all steps:
  `python -m lmproc --config <your yaml>`, and for scanning electron micrographs `python -m emproc.sem --config <your yaml> --steps all`.
  If the folder also holds `.lsm` files, or if you use `lmproc.qc`, first read "Check your earlier results once" in the release notes: the
  order of the steps matters there.
- **LmProc: read `run.log` after that run.** `NOT ACCEPTED AS DONE` and `analysed again` name the images that were made again, and why. When
  the reason is a pixel size, a scale bar or the pixels, do not use the earlier pictures, and correct the lengths that you measured in them.
  `ERROR`, `SET ASIDE` and `FAIL` name files that are refused now, because they are incomplete or wrong.
- **What this can concern at the facility:**
  - `.vsi` of the SpinSR whose folder with the `.ets` files was not copied, or not whole: another image's size and scale bar, or missing
    images. Always copy the `.vsi` together with its folder;
  - `.lif` of the Stellaris: the scale bar of lifetime maps that LAS X calculated with binning (2 times too long), lifetimes that LAS X
    calculated for a stack, and the time courses of wavelength scans, which `analyse` no longer makes;
  - SU8700 pictures: the scale bar was right, but its box could cover a part of the microscope's own scale;
  - any picture that was cropped, resized or renamed after it was saved, and images less than 128 pixels high or wide.
- **LmProc compares the pixel size with a second reading of the file, where the file gives one.** A `WARNING` in `run.log`, and the words
  `NOT COMPARED` in the tables, name the other images. Compare their scale bar with the software of the microscope. A size that was set wrongly at
  the microscope cannot be found by any program.
- **vEmProc:** run `session-read`, `morpho`, `traced` and `truez` again on finished sessions. Up to 1.4.0, regions in volumes of more than
  4.3 billion voxels could lose voxels.
- **After you replaced a source file, run all steps,** not single ones.

Since 1.4.0, for LmProc. The entries named here are those of [KNOWN_ISSUES.md](../../KNOWN_ISSUES.md), unless another
document is named:

- **If you have not run 1.4.0 over your earlier results,** the run above also makes these again. 1.3.1 and earlier could give wrong
  numbers with status `ok` for `.vsi` files of the SpinSR and `.lif` files of the Stellaris:
  - the saturated fraction of images with 12 or 14 bits, in which saturated voxels were counted as 0 (entry 100);
  - the laser lines of a sequential `.lif` scan, which could be those of the first sequence for every channel (entry 102);
  - the lifetimes that ImProc fitted to FLIM images of a `.lif`. They could be those of the last region drawn in LAS X, or the
    other one of two solutions with the same curve (entries 108 and 109). Every FLIM image is fitted again once, which takes
    one to several minutes each.
- **Dye names and excitation wavelengths inside the OME-TIFF of a confocal `.lif`,** as Fiji, napari and QuPath show them, could
  be those of another channel (entry 101). If you use them, convert these files again:
  `--steps catalog,convert --match "[.]lif$" --force`, then `--steps render,analyse,report`.
- **After a new fit in LAS X,** save the `.lif` and run all steps. All images of that file are analysed again
  ([docs/UPGRADING.md](../UPGRADING.md), entry 75).
- **More runs end with exit code 1,** because the tables no longer say `ok` for an image that is gone or for figures of an earlier
  conversion. The reason is in `run.log` and in the tables of `reports/`.
- **Do not work in a copied output folder without `catalog`.** `convert`, `render` and `analyse` refuse it, because the catalogue
  still names the images of the original. Run all steps, with the source files in their places ([docs/UPGRADING.md](../UPGRADING.md), entry 47).

Since 1.3.1, for LmProc:

- **Check your source files once,** if you have not done so with 1.3.1. 1.3.0 and earlier could convert a file that was cut short,
  for example by a copy that stopped early, with status `ok` and with black, scrambled or missing planes. Run
  `python -m lmproc.tools.check_sources <folder>` on your source folders. It changes no file. Copy each file that it calls
  `INCOMPLETE` again from the microscope computer, and convert it once more (entry 54).
- **A file that was cut short is refused**, with the status `REFUSED_INCOMPLETE_SOURCE` and exit code 1. A `.vsi` with an
  `.ets` file that was cut short is usually called `unreadable` by `catalog`, which now says that this is the reason. A file that
  is marked `ends in zeros` was converted: look at its last planes, or compare the file with the original.
- **A replaced source file is noticed**, and its series are converted again. Outputs that are no longer accepted are moved to
  `tif/_superseded/`; an image that fails a check is in `tif/_failed/` ([docs/UPGRADING.md](../UPGRADING.md), entries 27 to 34).

Since 1.3.0, for LmProc:

- **Continuing a folder that 1.2.0 made.** Keep its `improc_manifest.json` files and `_superseded` folders until your
  first run with this copy: they are the evidence that the finished files are unchanged. That run reads every output once.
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
