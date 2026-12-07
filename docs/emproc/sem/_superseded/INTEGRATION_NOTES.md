> **Superseded (moved here 2026-12-06).** A working note from when SEmProc was merged on 2026-11-30. Everything it
> proposed was applied to `CHANGELOG.md`, `README.md` and `agents/README.md`, with later wording. Kept as the record
> of that hand-over; not current documentation.

# Integration notes (SEmProc 0.1.0 branch)

**Applied 2026-11-30** when the branch was stacked on the vEmProc layout: the CHANGELOG entry, the README rows and the
house-rule lines below are now in those files (with later wording; the house rules are in `agents/README.md`). Kept as
the record of the hand-over.

Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060.

This branch touches only `emproc/sem/**`, `tests/emproc/sem/**`, `config/emproc/sem/**` and
`docs/emproc/sem/**`. The texts below are proposed for files outside those paths; add them when
rebasing onto the vEM move.

## Proposed CHANGELOG.md entry

```
### Added
- emproc.sem (SEmProc) 0.1.0: 2-D SEM micrographs. Readers for Zeiss SmartSEM (TIFF tag 34118,
  CZ_SEM; tifffile parser plus an independent raw parser) and Hitachi [SemImageFile] sidecars
  (line by line, split at the first '='). Steps catalog (signature-based recognition, SHA-256
  duplicates, Hitachi annotated/_raw twins, all vendor keys, normalised core fields, data-bar
  detection), convert (lossless OME-TIFF with PhysicalSizeX/Y, vendor keys as MapAnnotation,
  data-bar ROI, read-back SHA-256 check), render (PNG with 1-2-5 scale bar from metadata),
  analyse (histogram, saturation, noise, sharpness, row-stripe index, drift) and report
  (summary, acquisition table, generated methods paragraph). Command line `python -m emproc.sem`
  refuses unknown keys, unknown --steps names, placeholders and a work_dir inside the
  repository (exit 2) and exits 1 on any failed item. Offline tests on synthetic data in
  tests/emproc/sem; documentation in docs/emproc/sem.
```

## Proposed CHANGELOG.md entry for fix 1 (after the 0.1.0 real-data validation)

```
### Fixed (emproc.sem)
- Data-bar detection (method row_stats_v2): new framed_panel rule for the Zeiss SmartSEM data
  zone, anchored on its full-width dark frame lines (content clipped to the panel or line value
  directly above the zone no longer hides it), and new translucent_overlay rule for the Hitachi
  SU information bar (a semi-transparent darkening with white text and a tick scale bar, on both
  annotated and _raw images); the 0.1.0 opaque-band rule is kept as the third rule;
  catalog/databar.csv gains a 'kind' column.
- OME-TIFF: the OME-XML is written as UTF-8 with a literal micro sign; the numeric character
  reference (&#181;m) of 0.1.0 made Bio-Formats 8.0.0 open the files as plain TIFF with a
  1 um pixel. convert adds an offline structure check (column ome_structure); an optional
  Bio-Formats test runs when EMPROC_SEM_SHOWINF is set.
- Zeiss 'Serial No.': verbatim value in the new column serial_raw; instrument = text before the
  last '-', serial = text after it (unconfirmed convention, TODO).
```

## Proposed README.md paragraph (emproc section)

```
SEmProc (`emproc.sem`, `python -m emproc.sem`) handles single 2-D SEM micrographs from Zeiss
SmartSEM (CZ_SEM TIFF tag) and Hitachi SU-series software ([SemImageFile] sidecars): it
catalogues them, converts them losslessly to OME-TIFF with the physical pixel size and every
vendor key, renders PNGs with a scale bar computed from the metadata, measures generic
image-quality descriptors and writes a report with a generated methods paragraph. See
docs/emproc/sem/README.md.
```

## Proposed house-rule lines (emproc arm; now in agents/README.md)

```
- SEmProc: `python -m unittest discover -s tests/emproc/sem -t tests/emproc` and
  `python -m emproc.sem --list-steps`; template config/emproc/sem/pipeline.example.yaml;
  docs/emproc/sem/WORKFLOW.md and HANDOVER.md.
```

## Notes

- `emproc/sem` does not import `emproc.config`, `emproc.cli` or `emproc.steps`; it only needs
  the package `emproc/__init__.py` to exist. Moving the vEM modules to `emproc/vem/` does not
  affect it.
- `tests/emproc/sem/__init__.py` makes the folder a package so that
  `python -m unittest discover -s tests/emproc` also collects these tests. The tests import their
  generator under the module name `emproc_sem_test_synth`, so they do not clash with
  `tests/emproc/synth.py` (imported as `synth` by the vEM tests).
- No new dependency: numpy, pyyaml and tifffile are already pinned in `environment-emproc.yml`.
  The lock file needs no change.
- `PYTHONSAFEPATH=1` (set in some sandboxes) stops `python -m emproc.sem` from finding the package
  in the current folder; use `PYTHONPATH=<repo root>` there.
