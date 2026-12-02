"""Test bootstrap: make the src layout importable before any test module loads.

`pyproject.toml` does not exist yet, so `c9_scout` is not installed while the
acceptance suite is red. Adding `src/` here keeps a missing package attributable to
the pipeline (imported through `tests.helpers.require`) instead of a path problem.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

for entry in (REPO_ROOT, REPO_ROOT / "src"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))
