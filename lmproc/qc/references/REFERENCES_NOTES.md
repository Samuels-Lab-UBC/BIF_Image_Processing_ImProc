# Reference fluorescence lifetimes and spectra - notes

Credit: Reilly Perovich, ORCID 0009-0002-2767-9060 (https://orcid.org/0009-0002-2767-9060)

Generated 2026-11-29T23:49:07+00:00 by `python -m lmproc.qc references` (conda environment `lmproc`, Python 3.11.18).
Purpose: published lifetimes and spectra for the lifetime flags of lmproc.qc (flim-flags, sub-step reference).
The values were read in one literature-retrieval session (routes and cached-text checksums in retrieval_log.csv). Queries held fluorophore and method names, DOIs and PMC ids only.

## 1. Files in this folder

| file | content |
|---|---|
| reference_lifetimes.csv | 26 rows: fluorescent proteins and stains, one row per published value or decay-shape statement |
| autofluorescence_lifetimes.csv | 17 rows: chlorophyll, lignin, other cell-wall phenolics, flavonoids |
| reference_spectra.csv | 26 rows: one-photon excitation / emission maxima and two-photon maxima |
| *.csv.meta.json | credit, column dictionary and generation stamp for each CSV (written by the step into `--out`; not shipped in the package) |
| references.bib | BibTeX from the Crossref REST API only, one entry per cited DOI |
| register_additions.json | citations with DOI and purpose, and the package versions of the `lmproc` environment, prepared for the analysis citations and software register |
| doi_verification.csv | Crossref check of every DOI (resolves, first author, title) (written by the step into `--out`; not shipped in the package) |
| anchor_verification.csv | proof that every value is present in the cached text of its source (written by the step into `--out`; not shipped in the package) |
| retrieval_log.csv | how each document was obtained, which version was read, SHA-256 of the cached text |
| lifetime_summary.json | verified lifetime range per fluorophore (written by the step into `--out`; not shipped in the package) |
| _source_cache/ | text of the retrieved documents, kept locally for the anchor check; not for redistribution (not in the repository) |
| lmproc/qc/references.py | the module that produced everything above |

## 2. How to re-run

```
python -m lmproc.qc references --out <folder with _source_cache> [--online]
```
The step re-checks every evidence anchor against `_source_cache` and rewrites all tables. Offline (the default) it keeps the BibTeX entries and Crossref results of the last online run; `--online` re-verifies every DOI through Crossref and re-downloads the BibTeX. `--refresh-open-sources` (with `--online`) re-downloads the Europe PMC open-access texts and the Crossref abstracts if their cache files are missing. Publisher PDFs that were obtained as full text by DOI (Unpaywall, PubMed Central) or by direct download cannot be re-downloaded by the step; their route is in retrieval_log.csv.

## 3. Verification status of this run

- Evidence anchors found in the cached source text: 109; not found: 0.
- DOIs checked through Crossref: 30; resolving with matching first author and title: 30.

## 4. Verified lifetime ranges

| fluorophore | verified range (ns) | numeric values | DOIs |
|---|---|---|---|
| eGFP | 2.44 - 2.7 | 3 | 10.1002/2211-5463.13782, 10.1002/pld3.189, 10.1021/acs.jpcb.2c04627 |
| mStayGold | 2.79 - 2.79 | 1 | 10.1038/s41592-023-02085-6 |
| mStayGold2 (distinct variant: QC2-6(PT); mStayGold is QC2-6 FIQ) | 2.83 - 2.83 | 1 | 10.1038/s41592-023-02085-6 |
| mScarlet3-S2 | not found | 0 | - |
| mScarlet3 (parent of mScarlet3-S2; NOT a proxy for the S2 lifetime) | 3.96 - 4 | 1 | 10.1038/s41592-023-01809-y |
| mNeonGreen | 2.88 - 3.05 | 2 | 10.1002/pld3.189, 10.1371/journal.pone.0219886 |
| ECFP (CFP) | 2.3 - 3 | 3 | 10.1038/ncomms1738, 10.1371/journal.pone.0049149 |
| EYFP (YFP) | 2.9 - 3.23 | 2 | 10.1091/mbc.e23-11-0442, 10.1371/journal.pone.0042634 |
| Venus (YFP variant, not EYFP) | 2.86 - 2.86 | 1 | 10.1002/pld3.189 |
| SYFP2 (YFP variant, not EYFP) | 3.3 - 3.3 | 1 | 10.1021/acs.jpcb.2c04627 |
| mCherry | 1.49 - 1.49 | 1 | 10.1021/acs.jpclett.5c00262 |
| rhodamine B hexyl ester | not found | 0 | - |
| rhodamine B (parent dye; substitute for rhodamine B hexyl ester, which is not characterised) | 1.49 - 2.72 | 4 | 10.1007/s10895-014-1368-1 |
| FM4-64 (membrane-bound) | not found | 0 | - |
| chlorophyll a in vivo, open photosystem II (low light, F0-like) | 0.212 - 0.29 | 3 | 10.1007/s11120-009-9431-5 |
| chlorophyll a in vivo, closed photosystem II (DCMU or Fm) | 1.3 - 1.5 | 2 | 10.1007/s11120-009-9431-5 |
| chloroplast autofluorescence in the green-yellow detection window (495-561 nm), in planta | not found | 0 | - |
| lignin (lignified tissue) | 0.3 - 4 | 5 | 10.1111/jmi.12059, 10.1186/1754-6834-6-43 |
| secretory-cavity metabolites, Eucalyptus polybractea (oleuropeic acid glucose esters) | 1.45 - 1.45 | 1 | 10.3390/molecules25102393 |
| cell-wall phenolics other than lignin (ferulate / hydroxycinnamates) | not found | 0 | - |
| flavonoids (incl. anthocyanins) | not found | 0 | - |

The range is the span of the published values that were verified, across different conditions; it is not a confidence interval. Conditions for every value are in the CSV rows.

## 5. What was searched

1. OpenAlex (keyword and semantic search; open-access locations): 62 queries in three batches covering each fluorophore name with 'fluorescence lifetime', 'FLIM', 'two-photon', the stains, chlorophyll, lignin and flavonoid terms.
2. Europe PMC REST API, full-text search restricted to open access (14 distinct queries), followed by pattern search inside the returned full texts for a number with the unit ns next to the fluorophore name.
3. Web search (mScarlet3-S2 lifetime; FM4-64 lifetime; rhodamine B hexyl ester lifetime and maxima). Web pages served only as pointers; no value in the tables comes from a web page, a vendor sheet or FPbase. FPbase lists no lifetime for mScarlet3-S2, consistent with the result below.
4. Full text by DOI for every candidate primary paper (open-access sources first, then publisher access); direct download where OpenAlex listed an open-access location. europepmc.org and onlinelibrary.wiley.com answered HTTP 403 to automated requests; no mirror, cache or changed user agent was used.
5. Crossref REST API for DOI verification, abstracts of four paywalled papers, and BibTeX.

## 6. Not found

- **mScarlet3-S2 fluorescence lifetime**: not reported in the describing paper (published version of record including the Extended Data legends; the word 'lifetime' does not occur in its text; the separate Supplementary Information file was not retrieved) and not found elsewhere. The parent mScarlet3 (4.0 ns, mono-exponential, purified protein) is listed separately and must not be used as a proxy: the same table of the mScarlet3-S2 paper gives quantum yields of 0.18 (S2) and 0.64 (mScarlet3), so a much shorter lifetime than 4.0 ns is to be expected for S2. That expectation is an inference, not a published value, and is not entered in any table.
- **mScarlet3-S2 two-photon excitation maximum**: a two-photon excitation spectrum is published (Extended Data Fig. 7) but no maximum is stated in the text; the figure was not digitised.
- **mStayGold / mStayGold2 two-photon excitation maximum**: not found.
- **StayGold (parent dimer) lifetime**: the mStayGold paper states that StayGold was measured as well, but the main text gives values for mStayGold and mStayGold2 only.
- **Rhodamine B hexyl ester lifetime and one-photon maxima**: not found. Only a review statement of the emission maximum under two-photon excitation (578 nm) and in-planta imaging settings were retrieved. Rhodamine B (parent dye) is given as the stated substitute; its lifetime depends on solvent and concentration (1.49 - 2.72 ns), so it does not predict the lifetime of the membrane-bound ester.
- **FM4-64 lifetime (membrane-bound)**: not found. In the FLIM papers retrieved FM4-64 is a FRET acceptor or a counterstain. **FM4-64 maxima**: no primary measurement retrieved; only the fluorimeter wavelengths of Vida and Emr 1995 (515 / 640 nm).
- **EYFP two-photon maximum**: not found for EYFP itself (Citrine 968 nm is listed as the nearest YFP).
- **Flavonoid lifetimes**: no numeric value retrievable (anthocyanin FLIM paper available as abstract only).
- **Cell-wall phenolics other than lignin (ferulate)**: no numeric lifetime.

## 7. Disagreements between sources

- **eGFP lifetime**: 2.61 ns in planta (leaf cells), 2.7 ns purified, 2.44 ns in U2OS cells. Spread 0.26 ns.
- **eGFP two-photon maximum**: 927 nm (Drobizhev 2011) versus 911 nm (Molina 2017).
- **mNeonGreen lifetime and decay shape**: 2.88 ns in planta (one-photon) versus 3.05 ns in HEK293A cells (two-photon 950 nm); both studies fit one exponential, whereas the original description reports a two-component decay.
- **mNeonGreen maxima**: 506 / 517 nm (Shaner 2013; Molina 2017) versus 505 / 518 nm (Ando 2023).
- **ECFP**: average lifetime 2.52 ns (TCSPC, purified) versus phase 2.3 ns and modulation 3.0 ns (frequency domain); all sources agree the decay is not mono-exponential.
- **EYFP**: 3.23 ns (EYFP-LAPTM5, M10 cells) versus about 2.9 ns (TDP-43-eYFP), with about 2.8 ns in the nucleus and about 2.5 ns in nucleoli in the same study: fusion partner and compartment matter.
- **mScarlet3 quantum yield**: 0.75 in the original report versus 0.64 when re-measured in the mScarlet3-S2 paper.
- **Lignin**: mean lifetime 0.42 - 0.47 ns in pine wood (three exponentials) versus components of 1.3 and 4 ns in untreated sugarcane bagasse (two exponentials); the bagasse study shows the decay time rising from about 0.3 ns (dense film) to 4.9 ns (isolated molecule, extrapolated). Lignin autofluorescence therefore has no single reference lifetime.
- **Chlorophyll**: 0.21 - 0.29 ns with open reaction centres versus 1.3 - 1.5 ns with closed centres (DCMU or Fm); the value depends on excitation intensity and physiological state, and the decay is multi-exponential.
- **mCherry**: one retrieved abstract on ultrafast transient absorption (doi 10.1021/acs.jpcb.6c02790) mentions a lifetime of mCherry of about 0.5 ns without conditions. It is not a fluorescence-lifetime measurement by TCSPC or FLIM and is not entered; the only FLIM value retrieved is 1.49 ns in HEK293T cells.

## 8. Limits that matter for a FLIM lifetime flag

- Only eGFP, mNeonGreen and Venus have an IN PLANTA value (leaf cells, one-photon excitation). mStayGold is known from HeLa cells only; no source gives it in planta or under multiphoton excitation.
- The green proteins overlap (eGFP 2.44 - 2.7, mStayGold 2.79, mNeonGreen 2.88 - 3.05 ns): lifetime separates them from open-centre chlorophyll (0.2 - 0.3 ns) but not from each other.
- For mScarlet3-S2, rhodamine B hexyl ester and FM4-64 no reference lifetime exists; a lifetime match cannot be assessed against the literature for these labels ('not assessed').
- Values quoted from an abstract, an accepted manuscript or a review carry confidence 'medium' or 'low' in the tables.

## 9. Documents identified but not retrievable (not cited, no value taken)

| DOI | work | reason |
|---|---|---|
| 10.1038/nmeth.4074 | Bindels 2016/2017, mScarlet | paywall; only the abstract page was readable (mScarlet 3.9 ns in the abstract; mScarlet-H and mCherry lifetimes of its Table 1 not readable) |
| 10.1038/nmeth.1415 | Goedhart 2010, mTurquoise | paywall; original source of the ECFP phase / modulation lifetimes |
| 10.1038/nbt1037 | Shaner 2004, mFruits | paywall; original mCherry maxima |
| 10.1038/nbt945 | Rizzo 2004, Cerulean | paywall; ECFP decay components |
| 10.1021/bi0516273 | Kremers 2006, SCFP / SYFP | paywall; ECFP and EYFP lifetimes |
| 10.1016/s0960-9822(99)80117-1 | Pepperkok 1999, GFP-variant FLIM | not retrieved (publisher full text not openly available); EGFP / ECFP / EYFP lifetimes in cells |
| 10.1016/s0006-3495(02)75359-9 | Suhling 2002, GFP and refractive index | PubMed Central holds a scanned PDF; only the abstract was retrievable |
| 10.1016/j.bpj.2009.07.044 | Padilla-Parra 2009, FRET-FLIM couples | abstract only |
| 10.1007/s10895-005-2523-5 | Borst 2005, ECFP / EYFP decays | paywall |
| 10.1117/1.2937212 | Tregidgo 2008, GFP lifetime and refractive index | abstract only |
| 10.1111/j.0022-2720.2004.01348.x | Bolte 2004, FM dyes in plant cells | paywall; likely source of the FM4-64 maxima used by plant labs |
| 10.1111/j.1365-313x.2009.04102.x | Jelínková 2010, FM dyes in plant membranes | abstract only |
| 10.1016/j.bbabio.2016.05.005 | Iermak 2016, two-photon FLIM of leaves | not retrievable |
| 10.1016/j.micron.2019.102733 | Wightman 2019, FLIM-Raman of lignin | abstract only |
| 10.3791/59925 | Terryn 2020, sFLIM of lignin | abstract only |
| 10.1007/s00709-013-0595-7 | Buecherl 2014, FRET-FLIM in plants | not retrievable |

Supplementary tables that hold further values but were not retrieved: Shaner 2013 Supplementary Table 3 (mNeonGreen lifetime), Gadella 2023 Extended Data Table 1 (lifetimes and maxima of red proteins; an image in the accepted manuscript), Ando 2023 Supplementary Figures 10-11.

## 10. Consulted sources without a usable value

- none listed (only sources that gave a value are kept in this version)

