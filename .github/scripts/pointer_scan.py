# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""pointer_scan.py - fail if the checked-out tree points to a specific research project (CI use).

Purpose
    ImProc must stay generic (agents/README.md). This scan applies a private term list, supplied by the
    repository secret IMPROC_POINTER_PATTERNS, to the name and every line of each tracked text file.
    The list is never stored in this repository, and this script never prints a term or a matched
    line, only the file, the line number and the index of the pattern (1 = first pattern line).

Inputs
    Environment variable IMPROC_POINTER_PATTERNS: one regular expression per line; text after '#' is
    a comment; blank lines are ignored; matching is case-insensitive.
    Fingerprint: the first 12 hex digits of SHA-256 over the pattern lines (comment text and surrounding
    blanks removed, empty lines dropped, joined with '\n', UTF-8). It is printed as a GitHub annotation so
    that the maintainer can tell which version of the list a run used; it reveals no term.
    The current folder must be a git checkout; the tracked files come from `git ls-files`.

Outputs (stdout)
    One line per hit: <path>:<line>: pattern #<k>   (line 0 = the file name itself)
    A summary line. Exit code 0 = no hit; 1 = at least one hit; 2 = the secret is empty or missing,
    or git failed (the result is then not reported as clean).

Fixed here
    Files over 1 MB and binary files (a NUL byte in the first 8 kB) are listed as skipped; their
    names are still checked.

Run
    In CI: see .github/workflows/tests.yml, job "pointer-scan".
    By hand: IMPROC_POINTER_PATTERNS="$(cat <list kept outside this repository>)" python .github/scripts/pointer_scan.py
Requires   Python 3.8+, standard library only.
Credit     Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
import hashlib
import os
import re
import subprocess
import sys

MAX_BYTES = 1_000_000


def load_patterns(text):
    """[(index, compiled)] from the list text; the index counts non-empty pattern lines from 1."""
    pats = []
    for line in text.splitlines():
        s = line.split("#", 1)[0].strip()
        if s:
            pats.append((len(pats) + 1, re.compile(s, re.I)))
    return pats


def fingerprint(text):
    """First 12 hex digits of SHA-256 over the normalised pattern lines (see the module docstring)."""
    lines = [line.split("#", 1)[0].strip() for line in text.splitlines()]
    return hashlib.sha256("\n".join(l for l in lines if l).encode("utf-8")).hexdigest()[:12]


def main():
    raw = os.environ.get("IMPROC_POINTER_PATTERNS", "")
    pats = load_patterns(raw)
    if not pats:
        print("ERROR: secret IMPROC_POINTER_PATTERNS is empty or not available; scan not run")
        return 2
    try:
        files = subprocess.run(["git", "ls-files", "-z"], check=True, capture_output=True).stdout
    except (OSError, subprocess.CalledProcessError) as e:
        print(f"ERROR: git ls-files failed ({e.__class__.__name__}); scan not run")
        return 2
    paths = [p for p in files.decode("utf-8").split("\0") if p]
    hits, skipped = 0, 0
    for path in paths:
        for k, rx in pats:                        # the file name itself
            if rx.search(path):
                print(f"{path}:0: pattern #{k}"); hits += 1
        try:
            data = open(path, "rb").read(MAX_BYTES + 1)
        except OSError:
            print(f"skipped: {path} (unreadable)"); skipped += 1
            continue
        if len(data) > MAX_BYTES or b"\x00" in data[:8192]:
            skipped += 1
            continue
        for n, line in enumerate(data.decode("utf-8", "replace").splitlines(), 1):
            for k, rx in pats:
                if rx.search(line):
                    print(f"{path}:{n}: pattern #{k}"); hits += 1
    print(f"::notice title=pointer-scan list::fingerprint {fingerprint(raw)} ({len(pats)} patterns)")
    print(f"pointer scan: {len(paths)} tracked files, {len(pats)} patterns, {hits} hits, "
          f"{skipped} skipped (binary or > 1 MB)")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
