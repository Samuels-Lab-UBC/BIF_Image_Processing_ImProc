# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
check_private_refs.py -- fail if the repository contains private references.

Purpose
    This repository must hold generic code only. This check scans every tracked text file for
      1. terms from a private deny-list (names of datasets, samples, people, machines ...). The list is
         NOT part of this repository: pass its path with --denylist. One term per line; lines starting
         with "#" are comments; matching is case-insensitive and on substrings;
      2. absolute paths (a drive letter followed by a path separator, or a home-directory path);
      3. e-mail addresses.
    Lines that carry the author credit are exempt from the name check when they contain the ORCID link.

Reviewed hits
    A hit that a person has reviewed and accepted (for example a generic example path in a document) is
    recorded in tools/private_refs_reviewed.txt, one per line, tab-separated:
        <file path with forward slashes> <TAB> <reason> <TAB> <SHA-256 of the stripped line text>
    Such a hit is printed as "reviewed" and does not fail the check. The entry stops matching as soon
    as the line changes. --show-keys prints the entry for every hit so that one can be copied in.
    The file in this repository holds entries for the built-in checks 2 and 3 only. An entry for a deny-list
    hit shows which line holds a private term, so a maintainer keeps those entries with the deny-list,
    outside this repository, in one file that also repeats the entries of this one, and passes it with
    --reviewed.

How to run (from the repository root)
    python tools/check_private_refs.py --denylist <file outside this repository>
    python tools/check_private_refs.py                # built-in checks 2 and 3 only
Options: --root <folder> (default: current folder); --reviewed <file> (default:
    <root>/tools/private_refs_reviewed.txt, used if it exists); --show-keys.
Tests: python -m unittest discover -s tests/tools
Exit code: 0 = at least one file scanned and no unreviewed hit, 1 = at least one unreviewed hit
    (each hit is printed as file:line: reason), 2 = usage error, reported in one line: the --denylist
    file does not exist, or --root is not a folder or holds no file with a scanned suffix (a scan of
    0 files checks nothing, so it is not a pass).
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
import argparse
import hashlib
import re
import sys
from pathlib import Path

TEXT_SUFFIXES = {".py", ".md", ".yaml", ".yml", ".toml", ".txt", ".cff", ".json", ".csv", ".cfg", ".ini", ".svg", ""}
SKIP_DIRS = {".git", "__pycache__", ".ipynb_checkpoints"}
ABS_PATH = re.compile(r"(?<![A-Za-z])[A-Za-z]:[\\/]|/home/\w|/Users/\w")   # a URL scheme is not matched: its colon follows a letter run
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
CREDIT_MARK = "orcid.org/"


def load_denylist(path):
    terms = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            terms.append(line.lower())
    return terms


def line_key(rel_path, reason, line):
    """Entry of the reviewed-hits file for one hit: path, reason and SHA-256 of the stripped line."""
    return f"{rel_path}\t{reason}\t{hashlib.sha256(line.strip().encode('utf-8')).hexdigest()}"


def load_reviewed(path):
    """Set of reviewed-hit entries; empty if the file does not exist. Lines starting with "#" are comments."""
    path = Path(path)
    if not path.is_file():
        return set()
    return {ln.rstrip("\n") for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")}


def scan(root, terms):
    """Scan every text file under root. Returns (number of files, hits); a hit is (path, line number, reason, line text)."""
    hits, n_files = [], 0
    for p in sorted(root.rglob("*")):
        if not p.is_file() or any(part in SKIP_DIRS for part in p.parts) or p.suffix.lower() not in TEXT_SUFFIXES:
            continue
        n_files += 1
        try:
            lines = p.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            hits.append((p, 0, "not valid UTF-8 text", ""))
            continue
        for i, line in enumerate(lines, 1):
            low = line.lower()
            if ABS_PATH.search(line):
                hits.append((p, i, "absolute path", line))
            if EMAIL.search(line) and "noreply" not in low:
                hits.append((p, i, "e-mail address", line))
            if CREDIT_MARK in low:
                continue                                    # author credit line
            for t in terms:
                if t in low:
                    hits.append((p, i, "deny-list term", line))   # the term itself is not printed
                    break
    return n_files, hits


def main(argv=None):
    ap = argparse.ArgumentParser(description="Fail if the repository contains private references.")
    ap.add_argument("--denylist", help="private deny-list file kept outside this repository")
    ap.add_argument("--root", default=".", help="repository root (default: current folder)")
    ap.add_argument("--reviewed", help="file of reviewed hits (default: <root>/tools/private_refs_reviewed.txt)")
    ap.add_argument("--show-keys", action="store_true", help="print the reviewed-hits entry of every hit")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    if args.denylist and not Path(args.denylist).is_file():
        print(f"error: --denylist file not found: {args.denylist}", file=sys.stderr)
        return 2
    if not root.is_dir():
        print(f"error: --root is not a folder: {root}", file=sys.stderr)
        return 2
    terms = load_denylist(args.denylist) if args.denylist else []
    reviewed = load_reviewed(args.reviewed or root / "tools" / "private_refs_reviewed.txt")
    n_files, hits = scan(root, terms)
    if n_files == 0:
        print(f"error: no file to scan under --root {root} (0 files scanned is not a pass; wrong folder?)",
              file=sys.stderr)
        return 2
    n_open = 0
    for p, i, why, line in hits:
        rel = p.relative_to(root).as_posix()
        key = line_key(rel, why, line)
        known = key in reviewed
        n_open += not known
        print(f"{rel}:{i}: {why}" + (" (reviewed)" if known else ""))
        if args.show_keys:
            print("    " + key)
    print(f"{n_files} files scanned, {len(terms)} deny-list terms, {n_open} hit(s), {len(hits) - n_open} reviewed")
    return 1 if n_open else 0


if __name__ == "__main__":
    sys.exit(main())
