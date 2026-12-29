"""How a nightly step leaves: at once, without Python's own shutdown.

On sadalsuud a step that had finished its work sometimes hung while Python shut
down, its library threads waiting on each other (2026-12-29: 2 of 72 reruns of
`update_c3`; 14 of 150 of `update_c2` passed 12 s; cause not found). In the nightly job that
is a false failure, or a commit that never comes. A step's files are closed by
the time its `main` returns, so nothing is lost by skipping the shutdown.
"""

from __future__ import annotations

import logging
import os
import sys
import traceback
from typing import Callable


def exit_now(run: Callable[[], int | None]) -> None:
    """Run a step's `main` and leave with the exit code Python would have given."""
    try:
        rc = run() or 0
    except SystemExit as exc:
        rc = exc.code if isinstance(exc.code, int) else int(exc.code is not None)
        if isinstance(exc.code, str):
            print(exc.code, file=sys.stderr)
    except Exception:  # noqa: BLE001 - reported as Python does, with its exit code
        traceback.print_exc()
        rc = 1
    logging.shutdown()
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(rc)
