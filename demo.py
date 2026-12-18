"""Give each visitor a temporary SQLite file on the single-worker demo server."""
import secrets
from collections import OrderedDict
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

from flask import g, session

from seed import seed

folder = TemporaryDirectory(prefix="shortlist-")
active = OrderedDict()
MAX_VISITORS = 200
IDLE_SECONDS = 7200


def open_workspace():
    now = monotonic()
    # Only use server-generated file names. Remove old workspaces on later visits.
    while active:
        oldest = next(iter(active))
        if now - active[oldest] < IDLE_SECONDS:
            break
        active.pop(oldest)
        (Path(folder.name) / oldest).unlink(missing_ok=True)

    key = session.get("workspace")
    if key not in active:
        if len(active) >= MAX_VISITORS:
            oldest, _ = active.popitem(last=False)
            (Path(folder.name) / oldest).unlink(missing_ok=True)
        key = secrets.token_hex(24)
        session["workspace"] = key
        g.database = Path(folder.name) / key
        seed()
    else:
        g.database = Path(folder.name) / key

    active[key] = now
    active.move_to_end(key)
