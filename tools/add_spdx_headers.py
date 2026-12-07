#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
tools/add_spdx_headers.py -- add an SPDX licence header to every Python file that lacks one.

Purpose
    Puts the two comment lines

        # SPDX-License-Identifier: Apache-2.0
        # Copyright 2026 Reilly J. Perovich

    at the top of every .py file under the given paths that has no SPDX line yet. This makes each file's licence
    machine-readable (https://spdx.dev/learn/handling-license-info/). The licence itself is the LICENSE file at the
    repository root; the header only names it.

Where the header goes
    * After a shebang line (#!...) in line 1, if there is one.
    * After a PEP 263 encoding declaration (# -*- coding: ... -*-) in line 1 or 2, if there is one, so that the
      declaration stays in the first two lines, where Python looks for it.
    * Otherwise at line 1, i.e. before the module docstring. Comments do not count as statements, so the docstring
      stays the module's first statement and its __doc__ is unchanged.
    A UTF-8 byte-order mark is kept at the very start, and the file's own line ending (LF or CRLF) is used for the new
    lines. If the leading comment block already holds a "Copyright" line, only the SPDX line is added, so there is
    no second copyright line.

Safety checks (every file, before anything is written)
    * The file must decode as UTF-8 and parse with the running Python. A file that does not is reported and left
      untouched (exit code 2).
    * The abstract syntax tree of the new text must equal that of the old text, so only comments changed. If it
      differs, the file is left untouched and reported (exit code 2).
    * Writing goes to a temporary file in the same folder that then replaces the original (os.replace), so an
      interrupted run never leaves a half-written file.

Idempotent
    A file counts as having a header when one of its first 15 lines is a comment of the form
    "# SPDX-License-Identifier: ...". Such files are never changed, so a second run changes nothing.

Usage (from the repository root, any environment with Python >= 3.9; standard library only)
    python tools/add_spdx_headers.py --dry-run        list the files that would change, write nothing
    python tools/add_spdx_headers.py                  add the missing headers
    python tools/add_spdx_headers.py --check          exit 1 if any file lacks an SPDX line (for CI); write nothing
    python tools/add_spdx_headers.py lmproc tests     limit to these files or folders (default: the repository root)
    Options: --license (default Apache-2.0), --holder (default "Reilly J. Perovich"), --year (default 2026),
             --exclude NAME (folder name to skip; repeatable; added to the defaults listed in DEFAULT_EXCLUDES).

Exit codes
    0  nothing to do, or headers added (or, with --dry-run, listed) without error
    1  --check only: at least one file lacks an SPDX line
    2  at least one file could not be processed (not UTF-8, does not parse, or the safety check failed)
"""
from __future__ import annotations

import argparse
import ast
import os
import re
import sys
import tempfile

DEFAULT_LICENSE = "Apache-2.0"
DEFAULT_HOLDER = "Reilly J. Perovich"
DEFAULT_YEAR = "2026"
# Folder names never descended into: version control, virtual environments, build output, caches.
DEFAULT_EXCLUDES = {".git", ".hg", ".svn", ".venv", "venv", "env", ".tox", ".nox", ".eggs", "build", "dist",
                    "__pycache__", "node_modules", ".mypy_cache", ".pytest_cache", ".ruff_cache"}
HEADER_SCAN_LINES = 15  # an SPDX comment within these many lines counts as "has a header"

SPDX_RE = re.compile(r"^[ \t]*#[ \t]*SPDX-License-Identifier:", re.IGNORECASE)
COPYRIGHT_RE = re.compile(r"^[ \t]*#[ \t]*Copyright\b", re.IGNORECASE)
# PEP 263: an encoding declaration is a comment in line 1 or 2 matching this expression.
CODING_RE = re.compile(r"^[ \t\f]*#.*?coding[:=][ \t]*([-\w.]+)")
BOM = b"\xef\xbb\xbf"
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def iter_py_files(paths, excludes):
    """Yield every .py file under `paths` (files or folders), sorted, skipping excluded folder names."""
    for p in paths:
        if os.path.isfile(p):
            if p.endswith(".py"):
                yield p
            continue
        for dirpath, dirnames, filenames in os.walk(p):
            dirnames[:] = sorted(d for d in dirnames if d not in excludes and not d.endswith(".egg-info"))
            for f in sorted(filenames):
                if f.endswith(".py"):
                    yield os.path.join(dirpath, f)


def has_spdx(lines) -> bool:
    return any(SPDX_RE.match(line) for line in lines[:HEADER_SCAN_LINES])


def newline_of(text: str) -> str:
    """The file's line ending: that of its first line, LF if it has none."""
    i = text.find("\n")
    return "\r\n" if i > 0 and text[i - 1] == "\r" else "\n"


def insertion_index(lines) -> int:
    """Index of the line before which the header goes (after a shebang and/or a PEP 263 declaration)."""
    keep = 1 if lines and lines[0].startswith("#!") else 0
    for i in range(min(2, len(lines))):
        if CODING_RE.match(lines[i]):
            keep = max(keep, i + 1)
    return keep


def leading_comment_block(lines):
    """The comment and blank lines at the top of the file (where an existing copyright line would be)."""
    out = []
    for line in lines:
        s = line.strip()
        if s and not s.startswith("#"):
            break
        out.append(line)
    return out


def add_header(text: str, license_id: str, holder: str, year: str):
    """Return (new_text, added_lines). `text` is the decoded file content without a BOM."""
    nl = newline_of(text)
    lines = text.splitlines(keepends=True)
    if has_spdx([ln.rstrip("\r\n") for ln in lines]):
        return text, []
    header = [f"# SPDX-License-Identifier: {license_id}"]
    if not any(COPYRIGHT_RE.match(ln) for ln in leading_comment_block([x.rstrip("\r\n") for x in lines])):
        header.append(f"# Copyright {year} {holder}")
    at = insertion_index([ln.rstrip("\r\n") for ln in lines])
    if at > 0 and not lines[at - 1].endswith(("\n", "\r")):
        lines[at - 1] += nl  # a file that is only a shebang/encoding line without a final newline
    new_lines = lines[:at] + [h + nl for h in header] + lines[at:]
    return "".join(new_lines), header


def same_ast(old: str, new: str) -> bool:
    return ast.dump(ast.parse(old)) == ast.dump(ast.parse(new))


def write_atomic(path: str, data: bytes) -> None:
    folder = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(prefix=".spdx-", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        try:
            os.chmod(tmp, os.stat(path).st_mode & 0o7777)  # keep the file's permission bits (e.g. executable)
        except OSError:
            pass
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def process(path, args):
    """Return ('ok'|'added'|'would-add'|'missing'|'error', message)."""
    with open(path, "rb") as fh:
        raw = fh.read()
    bom = raw.startswith(BOM)
    try:
        text = raw[len(BOM):].decode("utf-8") if bom else raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        return "error", f"not UTF-8 ({exc})"
    if has_spdx(text.splitlines()):
        return "ok", "has SPDX line"
    if args.check:
        return "missing", "no SPDX line"
    try:
        ast.parse(text)
    except SyntaxError as exc:
        return "error", f"does not parse, left unchanged ({exc.msg}, line {exc.lineno})"
    new, header = add_header(text, args.license, args.holder, args.year)
    if not same_ast(text, new):
        return "error", "safety check failed (syntax tree would change), left unchanged"
    if args.dry_run:
        return "would-add", " / ".join(header)
    write_atomic(path, (BOM if bom else b"") + new.encode("utf-8"))
    return "added", " / ".join(header)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python tools/add_spdx_headers.py",
                                 description="Add '# SPDX-License-Identifier' and copyright lines to .py files.")
    ap.add_argument("paths", nargs="*", help="files or folders (default: the repository root)")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="exit 1 if any file lacks an SPDX line; write nothing")
    mode.add_argument("--dry-run", action="store_true", help="list the files that would change; write nothing")
    ap.add_argument("--license", default=DEFAULT_LICENSE, help=f"SPDX expression (default {DEFAULT_LICENSE})")
    ap.add_argument("--holder", default=DEFAULT_HOLDER, help=f"copyright holder (default '{DEFAULT_HOLDER}')")
    ap.add_argument("--year", default=DEFAULT_YEAR, help=f"copyright year (default {DEFAULT_YEAR})")
    ap.add_argument("--exclude", action="append", default=[], metavar="NAME", help="folder name to skip (repeatable)")
    args = ap.parse_args(argv)

    paths = args.paths or [REPO_ROOT]
    for p in paths:
        if not os.path.exists(p):
            ap.error(f"no such file or folder: {p}")
    excludes = DEFAULT_EXCLUDES | set(args.exclude)

    counts = {"ok": 0, "added": 0, "would-add": 0, "missing": 0, "error": 0}
    for path in iter_py_files(paths, excludes):
        status, msg = process(path, args)
        counts[status] += 1
        if status != "ok":
            print(f"{status:9s} {os.path.relpath(path)}: {msg}")
    print("summary: " + ", ".join(f"{k} {v}" for k, v in counts.items() if v or k == "ok"))
    if counts["error"]:
        return 2
    if args.check and counts["missing"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
