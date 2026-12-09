"""Stop only between episodes; never silently accept a naive deadline."""

import importlib.util
from pathlib import Path

import pytest

PATH = (
    Path(__file__).resolve().parents[1]
    / "packages/simulator/src/simulator/utils/collection_control.py"
)


def load_control():
    assert PATH.exists(), "collection stop policy missing"
    spec = importlib.util.spec_from_file_location("collection_control", PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_deadline_and_disk_limits(tmp_path):
    m = load_control()
    stop = m.CollectionStop("2026-12-09T10:00:00+08:00", tmp_path, 40)
    end = m.parse_deadline("2026-12-09T10:00:00+08:00")
    assert stop.reason(now=end - 1, free_bytes=50 * 2**30) is None
    assert "deadline" in stop.reason(now=end, free_bytes=50 * 2**30)
    assert "disk" in stop.reason(now=end - 1, free_bytes=39 * 2**30)
    with pytest.raises(ValueError):
        m.parse_deadline("2026-12-09T10:00:00")


def test_stop_file(tmp_path):
    m = load_control()
    flag = tmp_path / "STOP"
    stop = m.CollectionStop(None, tmp_path, 0, flag)
    assert stop.reason() is None
    flag.touch()
    assert "requested" in stop.reason()


def test_remaining_attempts_counts_failures_but_not_unused_reservations(tmp_path):
    import sqlite3

    m = load_control()
    assert hasattr(m, "remaining_attempts")
    db = tmp_path / "coverage.db"
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE episodes(worker TEXT, status TEXT)")
        conn.executemany(
            "INSERT INTO episodes VALUES (?,?)",
            [
                ("gpu1", "saved"),
                ("gpu1", "failed"),
                ("gpu1", "abandoned"),
                ("gpu2", "saved"),
            ],
        )
    assert m.remaining_attempts(db, "gpu1", 500) == 498
    assert m.remaining_attempts(db, "gpu2", 500) == 499
    with sqlite3.connect(db) as conn:
        conn.execute("INSERT INTO episodes VALUES ('gpu1','awaiting_export')")
    with pytest.raises(ValueError, match="unfinished"):
        m.remaining_attempts(db, "gpu1", 500)
