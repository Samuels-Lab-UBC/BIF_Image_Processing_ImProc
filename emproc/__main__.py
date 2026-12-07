# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
emproc.__main__ -- `python -m emproc`: list the arms, or run vEmProc under its former name.

Purpose
    emproc holds two arms, each a subpackage with its own command line:
        vem   vEmProc   volume EM (FIB-SEM slice and view)    python -m emproc.vem
        sem   SEmProc   two-dimensional scanning EM            python -m emproc.sem
    Up to 0.1.0 the package had only the volume arm and ran it as `python -m emproc`. That command
    keeps working as an alias of `python -m emproc.vem`: same options, same output, same exit
    code, preceded by exactly one deprecation line on stderr.
How to run (repository root)
    python -m emproc --arms                 list the arms and whether each is installed
    python -m emproc.vem --list-steps       vEmProc, under its own name
    python -m emproc <vEmProc options>      deprecated alias of python -m emproc.vem
Inputs / outputs
    Command-line arguments only; --arms prints one line per arm on stdout. Whether an arm is
    installed is decided with importlib.util.find_spec, which locates emproc.<arm> without
    importing it (so --arms never needs an arm's dependencies).
Exit code
    --arms: 0; 2 if combined with any other argument. Alias: the exit code of emproc.vem.cli.main()
    (0 = every requested step succeeded or was skipped; 1 = a step failed; 2 = wrong command line or
    configuration).
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
import importlib.util
import sys

# (subpackage, name of the arm, what it covers)
ARMS = [("vem", "vEmProc", "volume electron microscopy (FIB-SEM slice and view)"),
        ("sem", "SEmProc", "two-dimensional scanning electron microscopy")]

DEPRECATION = ("emproc: `python -m emproc` is a deprecated alias of `python -m emproc.vem` (vEmProc); "
               "run `python -m emproc.vem` instead (`python -m emproc --arms` lists the arms)")


def arm_installed(name: str) -> bool:
    """True if the subpackage emproc.<name> is present. Locates it without importing it."""
    try:
        return importlib.util.find_spec(f"emproc.{name}") is not None
    except (ImportError, ValueError):
        return False


def arms_report() -> list[str]:
    """One line per arm: subpackage, arm name, installed / not installed, command, scope."""
    lines = []
    for name, label, scope in ARMS:
        status = "installed" if arm_installed(name) else "not installed"
        lines.append(f"{name:<4s} {label:<8s} {status:<14s} {'python -m emproc.' + name:<21s} {scope}")
    return lines


def main(argv: list[str] | None = None) -> int:
    """Entry point of `python -m emproc`; returns the process exit code (see the module header)."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--arms" in argv:
        if len(argv) != 1:
            print("error: --arms takes no other argument", file=sys.stderr)
            return 2
        for line in arms_report():
            print(line)
        return 0
    print(DEPRECATION, file=sys.stderr)
    from emproc.vem.cli import main as vem_main      # imported here so that --arms never loads an arm
    return vem_main(argv)


if __name__ == "__main__":
    sys.exit(main())
