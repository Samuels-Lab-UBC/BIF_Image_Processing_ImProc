# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
lmproc.naming -- output folder names  YYYY_MM_DD_<Org>_<description>.

Purpose
    Propose, for every (session folder, acquisition date), the organism code and the short
    description used in the output folder name. The proposals are written to sessions.csv by
    `lmproc catalog`; a person confirms or edits them there (columns organism_confirmed,
    description_confirmed) and the edits are kept on every re-run.

DATE  (the acquisition day, in the lab's local time zone)
    1. Acquisition timestamp from the file's metadata
         cellSens .vsi : 'Creation time (UTC)' of the image series
                         (falls back to the OME AcquisitionDate)
         Leica .lif    : OME AcquisitionDate of the image (UTC)
       converted from UTC to the configured zone (config `timezone`). The
       conversion matters: an image taken at 20:52 PST is stamped 04:52 UTC on
       the next day and would otherwise be filed under the wrong day.
    2. Deconvolved derivatives (e.g. *_5ADVMLE.vsi) carry the time the
       deconvolution was RUN, not when the sample was imaged. They inherit
       the date of their raw parent (same stem without the suffix) when that
       parent is in the catalogue; otherwise their own timestamp is used and
       the row is flagged.
    3. Dates written in file/folder names are parsed only to CROSS-CHECK;
       a disagreement is reported (e.g. a folder named for one day whose
       images were acquired on another), never silently 'corrected'.

ORGANISM  short code (two letters by convention), proposed from path tokens
    using the vocabulary of config section `naming` (below), then confirmed by
    a person in sessions.csv. 'Mx' = tokens of more than one code were found,
    'Xx' = no token of any code was found. The vocabulary is empty by default,
    so every proposal is 'Xx' until a vocabulary is configured.

DESCRIPTION  the session-folder name with its date tokens and the organism
    tokens removed (the user's own words, not invented ones).

CONFIGURATION (config section `naming`; every key optional)
    organisms:                {code: [token, ...]}  tokens (case-insensitive, whole
                              path tokens split at non-alphanumeric characters) that
                              identify the organism of that code. A token that ENDS
                              with the code after a lower-case prefix ('dipAb') also
                              counts for the code.
    description_keep_tokens:  [token, ...]  tokens that count as organism evidence
                              but are kept in the description (for example a tissue
                              word that is specific to one organism in a data set).
    organism_names:           {code: display text}  used on the cover page of the
                              combined PDF (lmproc.combine); absent -> the code.
    Example with invented names:
        naming:
          organisms:
            Ab: [ab, alphaplant, leaf]
            Cd: [cd, betaplant]
          description_keep_tokens: [leaf]
          organism_names: {Ab: 'Ab (Alphaplant example)', Cd: 'Cd (Betaplant example)'}
    gives
        propose_organism('2030_01_05_SD_Leaf_Assay/x.vsi')   -> ('Ab', 'tokens:leaf')
        propose_organism('5_01_2030_dipAb/x.vsi')             -> ('Ab', 'tokens:suffix')
        propose_organism('300105_screen_Ab_Cd')               -> ('Mx', 'conflict:Ab,Cd')
        propose_description('2030_01_05_SD_Leaf_Assay', 'Ab') -> 'SD_Leaf_Assay'
        propose_description('2030_02_17_SD_Ab_5X', 'Ab')      -> 'SD_5X'

Not a command-line script; imported by lmproc.catalog, lmproc.combine and the tests.
Requires: Python standard library only (zoneinfo needs the tzdata package on Windows).
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
from __future__ import annotations

import datetime as dt
import re
from zoneinfo import ZoneInfo

# Neutral default: no organism vocabulary (every proposal is 'Xx').
DEFAULT_VOCABULARY = {"organisms": {}, "description_keep_tokens": [], "organism_names": {}}


def vocabulary(cfg: dict | None) -> dict:
    """Normalised vocabulary of config section `naming`:
    {'organisms': {code: set of lower-case tokens}, 'keep': set of lower-case tokens,
     'names': {code: display text}}. Missing keys take DEFAULT_VOCABULARY."""
    nc = dict(DEFAULT_VOCABULARY, **((cfg or {}).get("naming") or {}))
    orgs = {str(code): {str(t).lower() for t in (toks or [])} for code, toks in (nc.get("organisms") or {}).items()}
    return {"organisms": orgs,
            "keep": {str(t).lower() for t in (nc.get("description_keep_tokens") or [])},
            "names": {str(k): str(v) for k, v in (nc.get("organism_names") or {}).items()}}


DATE_PATTERNS = [
    # (regex, order) ; order tells how to read the groups
    (re.compile(r"(?<!\d)(20\d{2})(\d{2})(\d{2})(?!\d)"), "YMD"),          # 20300105
    (re.compile(r"(?<!\d)(\d{1,2})[_.-](\d{1,2})[_.-](20\d{2})(?!\d)"), "DMY"),  # 05_01_2030
    (re.compile(r"(?<!\d)(20\d{2})[_.-](\d{1,2})[_.-](\d{1,2})(?!\d)"), "YMD"),  # 2030_01_05
]


def parse_utc(ts: str | None) -> dt.datetime | None:
    """ISO-8601 string (assumed UTC when naive) -> aware UTC datetime."""
    if not isinstance(ts, str) or not ts.strip() or ts.strip().lower() in ("nan", "none"):
        return None
    s = ts.strip().replace("Z", "+00:00")
    try:
        d = dt.datetime.fromisoformat(s)
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(dt.timezone.utc)


def parse_local_date(ts: str | None) -> dt.date | None:
    """Date of a vendor LOCAL wall-clock stamp ('2030-01-05 13:40:59',
    Olympus FluoView ImageCaputreDate). No zone conversion: the stamp is
    already local. None when unparseable; a stamp carrying an explicit
    offset is rejected (it is not a local stamp)."""
    if not isinstance(ts, str) or not ts.strip():
        return None
    s = ts.strip().strip("'\"")
    try:
        d = dt.datetime.fromisoformat(s.replace("T", " "))
    except ValueError:
        return None
    if d.tzinfo is not None:
        return None
    return d.date()


def local_date(ts_utc: dt.datetime | None, tz: str) -> dt.date | None:
    return None if ts_utc is None else ts_utc.astimezone(ZoneInfo(tz)).date()


def dates_in_text(text: str) -> list[dt.date]:
    """All unambiguous calendar dates written in a path string."""
    found = []
    for rx, order in DATE_PATTERNS:
        for m in rx.finditer(text):
            g = [int(x) for x in m.groups()]
            y, mo, d = (g[0], g[1], g[2]) if order == "YMD" else (g[2], g[1], g[0])
            try:
                found.append(dt.date(y, mo, d))
            except ValueError:
                pass
    return sorted(set(found))


def tokens(text: str) -> list[str]:
    return [t for t in re.split(r"[^A-Za-z0-9]+", text) if t]


def propose_organism(path_text: str, vocab: dict | None = None) -> tuple[str, str]:
    """(code, evidence) from path tokens and the vocabulary (see vocabulary());
    'Mx' if tokens of several codes are present, 'Xx' if none."""
    org_tokens = (vocab or vocabulary(None))["organisms"]
    toks = {t.lower() for t in tokens(path_text)}
    hits = {code for code, words in org_tokens.items() if toks & words}
    # tokens such as 'dipAb' carry the code as a suffix
    for t in tokens(path_text):
        for code in org_tokens:
            if t.endswith(code) and len(t) > len(code) and t[:-len(code)].islower():
                hits.add(code)
    if len(hits) == 1:
        code = hits.pop()
        ev = sorted(toks & org_tokens[code]) or ["suffix"]
        return code, "tokens:" + ",".join(ev)
    if len(hits) > 1:
        return "Mx", "conflict:" + ",".join(sorted(hits))
    return "Xx", "no-organism-token"


def propose_description(session_name: str, organism: str, vocab: dict | None = None) -> str:
    """Strip date tokens and the organism tokens from a session folder name.
    Tokens in the vocabulary's `description_keep_tokens` are kept."""
    v = vocab or vocabulary(None)
    org_tokens = v["organisms"]
    s = session_name
    for rx, _ in DATE_PATTERNS:
        s = rx.sub("", s)
    s = re.sub(r"(?<![A-Za-z0-9])\d{6}(?![A-Za-z0-9])", "", s)  # bare YYMMDD/DDMMYY
    toks = tokens(s)
    org_words = org_tokens.get(organism, set()) - v["keep"]
    n = len(organism)
    keep = []
    for t in toks:
        if t.lower() in org_words:
            continue
        if organism in org_tokens and t.endswith(organism) and len(t) > n and t[:-n].islower():
            t = t[:-n]                      # 'dipAb' -> 'dip'
        keep.append(t)
    return safe("_".join(keep)) or "images"


def safe(text: str, maxlen: int = 80) -> str:
    """Filesystem- and Drive-safe component (Windows reserved chars removed)."""
    s = re.sub(r"[^A-Za-z0-9._+-]+", "_", text).strip("._-")
    s = re.sub(r"_+", "_", s)
    return s[:maxlen]


def folder_name(date: dt.date | None, organism: str, description: str) -> str:
    """YYYY_MM_DD_<Org>_<description>; an undated image gets the explicit
    prefix NODATE (lmproc never invents a date; by default such series are
    held, not converted - config `undated.action`)."""
    if date is None or (isinstance(date, float) and date != date):
        return f"NODATE_{organism}_{safe(description)}"
    return f"{date:%Y_%m_%d}_{organism}_{safe(description)}"


def lp(path: str) -> str:
    """Windows long-path form (\\\\?\\) for Python file I/O beyond MAX_PATH."""
    import os
    if os.name == "nt" and len(path) >= 240 and not path.startswith("\\\\?\\"):
        return "\\\\?\\" + os.path.abspath(path)
    return path
