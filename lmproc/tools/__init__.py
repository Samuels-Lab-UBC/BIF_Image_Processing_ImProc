# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
lmproc.tools -- run-level checks that sit outside the pipeline steps.

    python -m lmproc.tools.qa_full_run   --config <pipeline.yaml>       post-run QA tables
    python -m lmproc.tools.crosscheck_lif --catalog <csv> --out <csv>   Bio-Formats vs liffile, per plane

Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
