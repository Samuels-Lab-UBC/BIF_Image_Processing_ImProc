# UBC instruments and compute

What this code assumes about the instruments of the UBC Bioimaging Facility (BIF) and
the compute available at UBC. Entries marked *(facility page)* were taken from the BIF
equipment pages in October 2026. Those pages block automated clients, so they were read
through a search index. **Treat them as provisional and confirm them against the facility
page or the instrument before relying on them.** Unconfirmed items are `TODO`.
Per-acquisition settings (objective, laser power, dwell time, voxel size) always come from
the file's own metadata, never from this page.

## 1. Electron microscopy

### Zeiss Crossbeam 350 FIB-SEM
<https://www.bioimaging.ubc.ca/equipment/electron-microscopes/zeiss-crossbeam350-fib-sem/>

| Item | Value |
|---|---|
| Platform | Gemini field-emission SEM with Ion-sculptor Ga FIB (Schottky source) |
| SEM | 0.05–30 kV; 1 pA – 100 nA; quoted resolution 0.6 nm at 15 kV, 1 nm at 1 kV, 1.6 nm at 0.2 kV *(facility page)* |
| FIB | Ga; 0.5–30 kV; 1 pA – 100 nA; 50 nm at 5 kV, 120 nm at 1 kV *(facility page)* |
| Detectors | In-lens SE and BSE; in-column SE and BSE *(facility page)* |
| Other | Oxford XMAX 170 mm² EDX; Pt gas injection; Kleindiek MM3A-EM micromanipulator; in-column beam deceleration *(facility page)* |
| Software | SmartSEM, SmartFIB, Atlas 5 and Atlas Engine (3D tomography) |

**Voxel size is a per-run property.** FIB-SEM volumes are commonly acquired at 4–5 nm
isotropic but can be coarser (up to about 8 nm). Code reads it from the data or requires it
as an explicit parameter. It never defaults.

**Formats:** Atlas 5 writes one image per slice (TIFF) plus run metadata; aligned volumes
are often exchanged as MRC (`.mrc`). Segmentation done in Dragonfly is stored in
`.ORSSession` session files (vEmProc, `emproc/vem/`, reads them).

**Single SEM micrographs (SmartSEM TIFF; read by SEmProc, `emproc/sem/`).** SmartSEM stores its metadata in the
private TIFF tag 34118 (`CZ_SEM`): a numeric header, then about 800 `label = value unit` parameters (latin-1 text).
Use `AP_IMAGE_PIXEL_SIZE` for the pixel size of the stored image; `AP_PIXEL_SIZE` refers to a 1024-pixel raster
(it is 2x or 6x the image pixel size on 2048- or 6144-pixel frames). `Width`/`Height` give the field of view. Values
are printed to 4 significant figures (relative rounding up to 5 x 10^-4). When the data zone is switched on it is drawn
over the bottom rows of the stored frame (the image is not extended): a light panel between dark frame lines that are
one row thick per 1024 columns. Cryo-SEM at the facility is done on this instrument; the cryo-stage parameters
(fitted, set and actual temperature) are part of the same tag. Bio-Formats 8.0.0 (LEOReader) was seen to report twice
the pixel size for some 2048-pixel SmartSEM frames; SEmProc does not use Bio-Formats to read these files.

### Hitachi SU8700 FE-SEM with variable-pressure mode
<https://www.bioimaging.ubc.ca/hitachi-su8700-sem-variable-pressure-sem/>

| Item | Value |
|---|---|
| Platform | Schottky field-emission SEM with variable-pressure (VP) mode *(facility page)* |
| SEM | 0.1-30 kV; magnification 20-2,000,000x; quoted resolution 0.6 nm at 15 kV (3.0 mm WD), 0.8 nm at 1 kV (1.5 mm WD) *(facility page)* |
| VP mode | 5-300 Pa; uncoated samples can be imaged *(facility page)* |
| Detectors | in-lens UD (SE) and MD (BSE); in-chamber LD (SE+BSE) and PD-BSE; UVD-SE for VP mode; STEM detector *(facility page)* |
| Other | EDX *(facility page)*; detector model TODO |
| Software | Hitachi SEM software; version TODO |

**Formats (read by SEmProc).** Each image (TIFF; BMP/JPEG exports are possible but not yet read) has a sidecar text
file of the same stem, UTF-16 with a byte-order mark, starting `[SemImageFile]`, about 85 `Key=Value` lines. Parse it
line by line and split at the first `=`. `PixelSize` is in nm, `MicronMarker` is the scale-bar length in nm, `FOV`
is the field width with its unit, `Vacuum` is the chamber pressure without a unit (Pa assumed; empty in high vacuum).
The software can save an annotated image and an unenhanced `_raw` twin; both carry the information bar, a
semi-transparent darkening of the bottom rows with white text and a tick scale bar.

### Dragonfly (Comet Technologies)
Segmentation, deep-learning model training and 3D quantification on the BIF workstations.
Its Python macro interface runs inside Dragonfly only. Version: `TODO` (read it from the
workstation).

## 2. Light microscopy

### Evident IXplore SpinSR (spinning-disk confocal, super-resolution)
<https://www.bioimaging.ubc.ca/equipment/light-microscopes/evident-ixplore-spinsr-spinning-disk-confocal-system/>

| Item | Value |
|---|---|
| Stand | Evident/Olympus IX83 inverted *(facility page)* |
| Scan head | Yokogawa CSU-W1 with two disks: 50 µm pinhole (confocal) and SoRa (super-resolution) *(facility page)* |
| Cameras | 2 × Hamamatsu ORCA-Fusion BT sCMOS, simultaneous two-channel acquisition *(facility page)* |
| Lasers | 405 (50 mW), 488 (100 mW), 514 (40 mW), 561 (100 mW), 640 nm (100 mW) *(facility page)* |
| Other | 405 nm photomanipulation (FRAP); X-Cite mini+ widefield LED; TruFocus z-drift compensation; Märzhäuser piezo stage; stage-top incubation *(facility page)* |
| Software | Evident cellSens (acquisition; optional OSR deconvolution) |

The SoRa and 50 µm disks are different optical configurations. Record which one was used
for every image, and compare images only within one configuration. **Formats:** cellSens
files (`.vsi` with `.ets` data, or `.oir`). Check each acquisition's export.

### Leica Stellaris 8 DIVE (upright confocal and multiphoton, FLIM)
Installed 2025 (BIF announcement 2025-05-05).

| Item | Value |
|---|---|
| Lasers | 405, 488, 561, 638 nm solid state; Spectra-Physics InSight X3 dual-line pulsed laser for multiphoton *(facility announcement)* |
| Detectors | 4 tunable HyD; 4Tune non-descanned detection (number and type at BIF: `TODO`) |
| Modalities | multiphoton, FLIM, FLIM-FRET, SHG, THG *(facility announcement)* |
| FLIM | FALCON / TauSense (which modules are licensed at BIF: `TODO`) |
| Software | Leica LAS X |

A lifetime result reports photons per pixel, the decay model and number of components,
the instrument response and the goodness of fit. **Formats:** LAS X project files (`.lif`).

## 3. Compute at UBC

### UBC ARC Sockeye (HPC)
- Slurm scheduler. Jobs need an allocation account (`--account=<your-allocation>`; GPU
  jobs use the GPU allocation). Slurm also asks for `--nodes`.
- Submit from `/scratch/<your-allocation>/...`; jobs cannot be submitted from `/arc/home`.
- **Compute nodes have no outbound internet.** Install environments on a login node and stage
  inputs before the job.
- SSH requires Duo multi-factor authentication on every new connection. Windows OpenSSH
  cannot share connections (`ControlMaster`), so use WSL or a Linux or macOS client
  for many transfers. Off the campus network, connect to UBC myVPN first.
- UBC ARC Chinook (storage) is being decommissioned: no new allocations, read-only from
  July 2027, removed in December 2027. Do not plan new storage on it.

### BIF analysis workstations (shared facility machines)

| Workstation | GPU | RAM | Notes |
|---|---|---|---|
| Image-processing PC | NVIDIA RTX 4000 Ada (20 GiB) | 255 GiB | Windows 11 Pro for Workstations; 32 logical CPUs; large local data drive |
| Dragonfly PC | NVIDIA RTX A5500 (24 GiB) | 128 GiB | Windows 11 Pro for Workstations; 80 logical CPUs; Dragonfly installed |

Both are shared. Write only inside your own folders, and treat everything else as read-only.
Use a per-user environment manager (micromamba with a short root path such as `C:\mm`
avoids the Windows 260-character path limit).
