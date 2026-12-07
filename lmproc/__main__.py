# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""Entry point: python -m lmproc --config <pipeline.yaml> (see lmproc/cli.py). Exit code: see lmproc/cli.py."""
import sys

from .cli import main

sys.exit(main())
