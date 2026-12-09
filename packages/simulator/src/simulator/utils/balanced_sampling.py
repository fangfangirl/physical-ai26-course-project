"""Coverage-balanced start positions: cells with fewer saved demonstrations are drawn more often.

Each object's area is split into an nx x ny grid. A cell's weight is the number of
demonstrations it still needs to reach ``target``; a full cell is not drawn any more.
Only successful episodes count, because only those are saved. Once every cell of an
object is full, that object is drawn uniformly again.
"""

from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path

import numpy as np

# A cell whose attempts keep failing never fills up; after this many failures in a row
# its weight shrinks (never below MIN_PENALTY), so it does not eat the whole collection.
FAILS_BEFORE_PENALTY = 5
MIN_PENALTY = 0.2


class CoverageSampler:
    def __init__(
        self, nx: int = 10, ny: int = 10, target: int = 3, seed: int | None = None
    ):
        self.nx, self.ny, self.target = nx, ny, target
        self.rng = np.random.default_rng(seed)
        self.areas: dict[str, tuple[float, float, float, float]] | None = None
        self._history: list[dict[str, tuple[float, float]]] = []
        self._last: dict[int, dict[str, tuple[float, float]]] = {}

    def set_areas(self, areas: dict[str, tuple[float, float, float, float]]) -> None:
        """areas: object name -> (x_min, x_max, y_min, y_max), env-local metres."""
        self.areas = areas
        self.counts = {name: np.zeros((self.ny, self.nx), dtype=int) for name in areas}
        self.fails = {name: np.zeros((self.ny, self.nx), dtype=int) for name in areas}
        for positions in self._history:
            self._count(positions)

    def add_existing(self, positions: dict[str, tuple[float, float]]) -> None:
        """Count one demonstration that is already in the dataset."""
        self._history.append(positions)
        if self.areas is not None:
            self._count(positions)

    def _cell(self, name: str, x: float, y: float) -> tuple[int, int] | None:
        x0, x1, y0, y1 = self.areas[name]
        tol = 0.003  # recorded positions are read after the block settled
        if not (x0 - tol <= x <= x1 + tol and y0 - tol <= y <= y1 + tol):
            return None
        i = min(max(int((x - x0) / (x1 - x0) * self.nx), 0), self.nx - 1)
        j = min(max(int((y - y0) / (y1 - y0) * self.ny), 0), self.ny - 1)
        return j, i

    def _count(self, positions: dict[str, tuple[float, float]]) -> None:
        for name, (x, y) in positions.items():
            cell = self._cell(name, x, y) if name in self.areas else None
            if cell is not None:
                self.counts[name][cell] += 1

    def _draw_one(self, name: str) -> tuple[float, float]:
        reserved = getattr(self, "reserved", {}).get(name, 0)
        need = np.maximum(self.target - self.counts[name] - reserved, 0).astype(float)
        extra = np.maximum(self.fails[name] - FAILS_BEFORE_PENALTY, 0)
        weight = (need * np.maximum(0.8**extra, MIN_PENALTY)).ravel()
        if weight.sum() == 0:
            weight = np.ones_like(weight)
        k = self.rng.choice(weight.size, p=weight / weight.sum())
        j, i = divmod(int(k), self.nx)
        x0, x1, y0, y1 = self.areas[name]
        return (
            float(x0 + (i + self.rng.random()) * (x1 - x0) / self.nx),
            float(y0 + (j + self.rng.random()) * (y1 - y0) / self.ny),
        )

    def sample(
        self, env_id: int, min_distance: float, tries: int = 100
    ) -> dict[str, tuple[float, float]]:
        """Try to separate object roots; accept the last sample after exhausting retries."""
        for _ in range(tries):
            positions = {name: self._draw_one(name) for name in self.areas}
            points = np.array(list(positions.values()))
            gaps = np.linalg.norm(points[:, None] - points[None], axis=-1)
            if np.all(gaps[np.triu_indices(len(points), 1)] >= min_distance):
                break
        # Best effort: accept the final sample when spacing retries are exhausted.
        self._last[env_id] = positions
        return positions

    def record(self, env_id: int, success: bool) -> None:
        """Report how the episode drawn last for ``env_id`` ended."""
        positions = self._last.get(env_id)
        if positions is None:
            return
        if success:
            self._count(positions)
        for name, (x, y) in positions.items():
            cell = self._cell(name, x, y)
            if cell is not None:
                self.fails[name][cell] = 0 if success else self.fails[name][cell] + 1

    def summary(self) -> str:
        total = self.nx * self.ny
        parts = [
            f"{name} {int((c >= self.target).sum())}/{total} cells full (min {int(c.min())})"
            for name, c in self.counts.items()
        ]
        return "; ".join(parts)

    def stuck(self) -> list[str]:
        """Cells that are not full and failed more than FAILS_BEFORE_PENALTY times in a row, worst first."""
        found = []
        for name, fails in self.fails.items():
            x0, x1, y0, y1 = self.areas[name]
            w, h = (x1 - x0) / self.nx, (y1 - y0) / self.ny
            for j, i in zip(
                *np.nonzero(
                    (fails > FAILS_BEFORE_PENALTY) & (self.counts[name] < self.target)
                )
            ):
                where = f"x {x0 + i * w:.3f}-{x0 + (i + 1) * w:.3f} y {y0 + j * h:.3f}-{y0 + (j + 1) * h:.3f}"
                found.append(
                    (
                        int(fails[j, i]),
                        f"{name} {where}: {int(fails[j, i])} failures in a row",
                    )
                )
        return [text for _, text in sorted(found, reverse=True)]

    def complete(self) -> bool:
        return all((c >= self.target).all() for c in self.counts.values())


class SharedCoverageSampler(CoverageSampler):
    """Local SQLite coordinator; each worker still owns its own LeRobot dataset.

    BEGIN IMMEDIATE makes reading deficits and reserving a sample atomic.
    Successful outcomes only count after the recorder's reset/export completes.
    This database is for a fresh collection; reconstruct coverage from datasets
    before reusing interrupted datasets (shared --resume is deliberately rejected).
    """

    def __init__(self, path, worker, **kwargs):
        super().__init__(**kwargs)
        self.path, self.worker = str(path), worker
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path, timeout=60, isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT)"
        )
        self.db.execute("""CREATE TABLE IF NOT EXISTS episodes (
            id INTEGER PRIMARY KEY, worker TEXT, env_id INTEGER, positions TEXT,
            status TEXT, reason TEXT, updated REAL)""")
        self._reservation_ids = {}
        self._awaiting_export = []

    def set_areas(self, areas):
        super().set_areas(areas)
        config = json.dumps(
            dict(nx=self.nx, ny=self.ny, target=self.target, areas=areas),
            sort_keys=True,
        )
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.db.execute(
                "SELECT value FROM metadata WHERE key='config'"
            ).fetchone()
            if row is not None and json.loads(row[0]) != json.loads(config):
                raise ValueError("Shared sampler configuration differs between workers")
            self.db.execute(
                "INSERT OR IGNORE INTO metadata VALUES ('config', ?)", (config,)
            )
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        self.refresh()

    def refresh(self):
        self.counts = {n: np.zeros((self.ny, self.nx), dtype=int) for n in self.areas}
        self.fails = {n: np.zeros_like(c) for n, c in self.counts.items()}
        self.attempts = {n: np.zeros_like(c) for n, c in self.counts.items()}
        self.reserved = {n: np.zeros_like(c) for n, c in self.counts.items()}
        for positions, status in self.db.execute(
            "SELECT positions,status FROM episodes ORDER BY id"
        ):
            for name, (x, y) in json.loads(positions).items():
                cell = self._cell(name, x, y)
                if cell is None:
                    continue
                if status in ("reserved", "awaiting_export"):
                    self.reserved[name][cell] += 1
                if status in ("saved", "failed", "awaiting_export"):
                    self.attempts[name][cell] += 1
                if status == "saved":
                    self.counts[name][cell] += 1
                    self.fails[name][cell] = 0
                elif status == "failed":
                    self.fails[name][cell] += 1

    def sample(self, env_id, min_distance, tries=100):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            self.db.execute(
                """UPDATE episodes SET status='abandoned',reason='reservation_expired'
                WHERE status='reserved' AND updated < ?""",
                (time.time() - 1800,),
            )
            # A second reset without running the previous sample must not leak reservations.
            self.db.execute(
                """UPDATE episodes SET status='abandoned',reason='reset_without_attempt'
                WHERE worker=? AND env_id=? AND status='reserved'""",
                (self.worker, env_id),
            )
            self.refresh()
            positions = super().sample(env_id, min_distance, tries)
            cur = self.db.execute(
                "INSERT INTO episodes VALUES (NULL,?,?,?,?,?,?)",
                (
                    self.worker,
                    env_id,
                    json.dumps(positions),
                    "reserved",
                    "",
                    time.time(),
                ),
            )
            self._reservation_ids[env_id] = cur.lastrowid
            self.db.commit()
            return positions
        except BaseException:
            self.db.rollback()
            raise

    def record(self, env_id, success, reason=""):
        episode_id = self._reservation_ids.pop(env_id, None)
        if episode_id is None:
            raise RuntimeError("No active reservation for this episode")
        status = "awaiting_export" if success else "failed"
        self.db.execute(
            "UPDATE episodes SET status=?,reason=?,updated=? WHERE id=?",
            (status, reason, time.time(), episode_id),
        )
        if success:
            self._awaiting_export.append(episode_id)
        self.refresh()

    def confirm_saved(self):
        with self.db:
            for episode_id in self._awaiting_export:
                self.db.execute(
                    "UPDATE episodes SET status='saved',updated=? WHERE id=?",
                    (time.time(), episode_id),
                )
        self._awaiting_export.clear()
        self.refresh()

    def release(self):
        self.db.execute(
            """UPDATE episodes SET status='abandoned',reason='worker_stopped',updated=?
            WHERE worker=? AND status='reserved'""",
            (time.time(), self.worker),
        )
        self._reservation_ids.clear()

    def pending_count(self):
        return self.db.execute(
            "SELECT count(*) FROM episodes WHERE status='reserved'"
        ).fetchone()[0]
