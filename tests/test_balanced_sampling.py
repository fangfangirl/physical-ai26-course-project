"""Coverage-balanced start-position sampling (no simulator needed)."""

import importlib.util
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "balanced_sampling",
    ROOT / "packages/simulator/src/simulator/utils/balanced_sampling.py",
)
balanced_sampling = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(balanced_sampling)
CoverageSampler = balanced_sampling.CoverageSampler

AREAS = {
    "green_block": (3.18, 3.58, 0.61, 1.00),
    "blue_block": (3.23, 3.60, 0.62, 1.00),
    "red_block": (3.19, 3.56, 0.62, 1.00),
}


def _sampler(**kwargs):
    sampler = CoverageSampler(seed=0, **kwargs)
    sampler.set_areas(AREAS)
    return sampler


def test_samples_stay_in_area_and_apart():
    sampler = _sampler()
    for _ in range(200):
        positions = sampler.sample(0, min_distance=0.10)
        for name, (x, y) in positions.items():
            x0, x1, y0, y1 = AREAS[name]
            assert x0 <= x <= x1 and y0 <= y <= y1
        points = list(positions.values())
        for a in range(3):
            for b in range(a + 1, 3):
                assert np.hypot(*np.subtract(points[a], points[b])) >= 0.10


def test_only_successes_count():
    sampler = _sampler()
    sampler.sample(0, 0.10)
    sampler.record(0, success=False)
    assert sum(c.sum() for c in sampler.counts.values()) == 0
    sampler.sample(0, 0.10)
    sampler.record(0, success=True)
    assert all(c.sum() == 1 for c in sampler.counts.values())


def test_full_cells_are_skipped():
    sampler = _sampler(nx=2, ny=1, target=3)
    x0, x1, y0, y1 = AREAS["green_block"]
    for _ in range(3):
        sampler.add_existing({"green_block": (x0 + 0.01, y0 + 0.01)})
    middle = (x0 + x1) / 2
    assert all(sampler.sample(0, 0.0)["green_block"][0] >= middle for _ in range(100))


def test_existing_data_loaded_before_areas_is_counted():
    sampler = CoverageSampler(seed=0)
    sampler.add_existing({"green_block": (3.30, 0.80)})
    sampler.set_areas(AREAS)
    assert sampler.counts["green_block"].sum() == 1


def test_fills_every_cell_close_to_the_minimum():
    sampler = _sampler()
    saved = 0
    while not sampler.complete() and saved < 1000:
        sampler.sample(0, 0.10)
        sampler.record(0, success=True)
        saved += 1
    print("demonstrations needed:", saved)
    assert sampler.complete() and saved < 450


def test_stuck_cells_are_reported_until_they_succeed():
    sampler = _sampler(nx=1, ny=1)
    for _ in range(6):
        sampler.sample(0, 0.10)
        sampler.record(0, success=False)
    assert len(sampler.stuck()) == 3 and "6 failures" in sampler.stuck()[0]
    sampler.sample(0, 0.10)
    sampler.record(0, success=True)
    assert sampler.stuck() == []


def test_shared_reservations_and_successes_are_visible(tmp_path):
    import pytest

    assert hasattr(balanced_sampling, "SharedCoverageSampler"), (
        "shared coordination missing"
    )
    cls = balanced_sampling.SharedCoverageSampler
    a = cls(tmp_path / "coverage.db", "a", nx=2, ny=1, target=1, seed=0)
    b = cls(tmp_path / "coverage.db", "b", nx=2, ny=1, target=1, seed=0)
    areas = {"block": (0.0, 2.0, 0.0, 1.0)}
    a.set_areas(areas)
    b.set_areas(areas)
    pa = a.sample(0, 0.0)
    pb = b.sample(0, 0.0)
    assert int(pa["block"][0]) != int(pb["block"][0])
    # Successful but not exported yet must not count as saved coverage.
    a.record(0, True, reason="success")
    b.refresh()
    assert b.counts["block"].sum() == 0
    a.confirm_saved()
    b.refresh()
    assert b.counts["block"].sum() == 1
    b.record(0, False, reason="outside_box")
    assert b.attempts["block"].sum() == 2
    assert b.counts["block"].sum() == 1
    # Duplicate completion must not count an episode twice.
    with pytest.raises(RuntimeError):
        b.record(0, False)


def test_shared_config_mismatch_and_abandoned_reservation(tmp_path):
    import pytest

    assert hasattr(balanced_sampling, "SharedCoverageSampler"), (
        "shared coordination missing"
    )
    cls = balanced_sampling.SharedCoverageSampler
    a = cls(tmp_path / "coverage.db", "a", nx=2, ny=1, target=1)
    a.set_areas({"block": (0.0, 2.0, 0.0, 1.0)})
    a.sample(0, 0.0)
    a.release()
    assert a.pending_count() == 0
    b = cls(tmp_path / "coverage.db", "b", nx=2, ny=1, target=2)
    with pytest.raises(ValueError, match="configuration"):
        b.set_areas({"block": (0.0, 2.0, 0.0, 1.0)})


def test_impossible_spacing_accepts_last_sample_after_retries():
    sampler = CoverageSampler(nx=1, ny=1)
    sampler.set_areas({"a": (0.0, 0.01, 0.0, 0.01), "b": (0.0, 0.01, 0.0, 0.01)})
    positions = sampler.sample(0, 1.0, tries=3)
    assert set(positions) == {"a", "b"}
    assert np.linalg.norm(np.subtract(positions["a"], positions["b"])) < 1.0


def _shared_writer(path, worker):
    s = balanced_sampling.SharedCoverageSampler(
        path, worker, nx=10, ny=1, target=3, seed=int(worker)
    )
    s.set_areas({"block": (0.0, 10.0, 0.0, 1.0)})
    for _ in range(10):
        s.sample(0, 0.0)
        s.record(0, True)
        s.confirm_saved()
    s.release()


def test_three_processes_do_not_lose_successful_updates(tmp_path):
    import multiprocessing

    cls = balanced_sampling.SharedCoverageSampler
    db = tmp_path / "coverage.db"
    observer = cls(db, "observer", nx=10, ny=1, target=3)
    observer.set_areas({"block": (0.0, 10.0, 0.0, 1.0)})
    ctx = multiprocessing.get_context("fork")
    workers = [ctx.Process(target=_shared_writer, args=(db, str(i))) for i in range(3)]
    for p in workers:
        p.start()
    for p in workers:
        p.join(15)
        assert p.exitcode == 0
    observer.refresh()
    assert observer.counts["block"].sum() == 30
    assert observer.complete()
    assert observer.pending_count() == 0
