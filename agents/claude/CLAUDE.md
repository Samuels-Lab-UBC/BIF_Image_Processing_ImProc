# Notes for Claude (Anthropic) in this repository

This folder holds the only notes in ImProc that are specific to one agent product, Claude by Anthropic. It is the
only place in the repository where these product and vendor names appear; everywhere else the documentation says
"an automated coding agent".

## Read first

The rules that bind you are the generic house rules in [`../README.md`](../README.md) (`agents/README.md`):
neutrality, required tests, and outputs never written inside the repository. Nothing in this file relaxes them.
Then read `README.md` and `RUNNING.md` at the repository root.

## Loading these notes

There is no `CLAUDE.md` at the repository root, so a tool that loads a root `CLAUDE.md` automatically will not find
these notes on its own. Either open this file and `agents/README.md` at the start of a session, or add a line
importing them to a `CLAUDE.md` that you keep outside the repository (for example `@agents/claude/CLAUDE.md` and
`@agents/README.md` in a local, uncommitted file). Do not commit a root `CLAUDE.md`.

## Product-specific points

- Do not write the product or vendor name into code, comments, docs, test data, file names or commit messages outside
  `agents/claude/`. In commit messages and pull-request text, describe the change, not the tool that made it.
- Do not add agent identifiers, device or machine names, session ids or other tool-specific trailers to commits.
- When your sandbox sets `PYTHONSAFEPATH`, set `PYTHONPATH` to the repository root before running
  `python -m lmproc`, `python -m emproc.vem` or `python -m emproc.sem` (see `agents/README.md`, section 6).
- On Windows, the commands in `RUNNING.md` are written for `cmd`; in PowerShell, set environment variables with
  `$env:NAME = "value"`.
