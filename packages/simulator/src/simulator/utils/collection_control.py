"""Resource/deadline checks for starting the next demonstration (no simulator imports)."""

from datetime import datetime
from pathlib import Path
import shutil
import time


def parse_deadline(value):
    if not value:
        return None
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError(
            "Deadline must include timezone, e.g. 2026-12-09T10:00:00+08:00"
        )
    return parsed.timestamp()


class CollectionStop:
    def __init__(self, deadline, disk_path, min_free_gb=40, stop_file=None):
        self.deadline = parse_deadline(deadline)
        self.disk_path = Path(disk_path)
        self.min_free_bytes = min_free_gb * 2**30
        self.stop_file = Path(stop_file) if stop_file else None

    def reason(self, now=None, free_bytes=None):
        if self.stop_file and self.stop_file.exists():
            return "stop requested by file"
        if (
            self.deadline is not None
            and (time.time() if now is None else now) >= self.deadline
        ):
            return "deadline reached"
        free = (
            shutil.disk_usage(self.disk_path).free if free_bytes is None else free_bytes
        )
        if free < self.min_free_bytes:
            return f"low disk space: {free / 2**30:.1f} GiB free"
        return None


def remaining_attempts(db_path, worker, total):
    """Count completed successes AND failures, never reset-only reservations."""
    import sqlite3

    if total < 0:
        raise ValueError("Attempt budget must be nonnegative")
    if not Path(db_path).exists():
        return total
    with sqlite3.connect(f"file:{Path(db_path).resolve()}?mode=ro", uri=True) as db:
        states = dict(
            db.execute(
                "SELECT status,count(*) FROM episodes WHERE worker=? GROUP BY status",
                (worker,),
            )
        )
    if states.get("reserved", 0) or states.get("awaiting_export", 0):
        raise ValueError(
            f"{worker} has unfinished episodes; finish and export before continuing"
        )
    completed = states.get("saved", 0) + states.get("failed", 0)
    return max(0, total - completed)
