"""Pure-python check of the per-episode phase duration jitter (no Isaac Sim needed)."""

import ast
import math
from pathlib import Path

import numpy as np

SRC = Path(__file__).parents[1] / "packages/simulator/src/simulator/datagen/state_machine/toy_blocks_collection.py"
_WANTED = {"_OBJECT_NAMES", "_HOVER_SPEED", "_HOVER_MIN_STEPS", "_HOVER_MAX_DIST", "_PHASE_DURATIONS_PER_OBJECT",
           "_PHASES_PER_OBJECT", "_BASE_EVENTS_DT", "_MAX_DURATION_SCALE"}


def _load():
    # Exec only the duration constants/helper: the module itself imports isaaclab.
    keep = []
    for n in ast.parse(SRC.read_text()).body:
        targets = {t.id for t in getattr(n, "targets", []) if isinstance(t, ast.Name)}
        if (targets & _WANTED) or getattr(n, "name", "") in ("_hover_steps", "_sample_events_dt"):
            keep.append(n)
    ns = {"np": np, "math": math}
    exec(compile(ast.Module(keep, []), str(SRC), "exec"), ns)
    return ns


def test_jittered_durations_stay_within_bounds():
    ns = _load()
    base, rng, n = ns["_BASE_EVENTS_DT"], np.random.default_rng(0), ns["_PHASES_PER_OBJECT"]
    assert ns["_MAX_DURATION_SCALE"] == 1.1
    max_steps = sum(round(d * ns["_MAX_DURATION_SCALE"]) for d in base) + 100
    for _ in range(1000):
        dt = ns["_sample_events_dt"](rng)
        assert all(isinstance(d, int) for d in dt)
        for i, (d, b) in enumerate(zip(dt, base)):
            if i % n in (2, 5, 6):  # grasp/lower/retreat never shorter than base
                assert b <= d <= round(b * 1.1)
            else:
                assert round(b * 0.9) <= d <= round(b * 1.1)
        assert all(dt[k * n + 4] > 0 for k in range(len(base) // n))  # move_above_box denominator
        assert sum(dt) <= max_steps


def test_hover_steps_follow_distance_without_speeding():
    ns = _load()
    f, low = ns["_hover_steps"], ns["_HOVER_MIN_STEPS"]
    assert f(0.0) == f(0.05) == low == 60  # floor
    assert f(0.54) == 300 and f(0.5401) == 301  # ceil(dist / speed)
    assert f(0.54, 0.9) == 270 and f(0.54, 1.1) == 330
    for dist in np.linspace(0.0, ns["_HOVER_MAX_DIST"], 1001):
        for scale in (0.9, 1.0, 1.1):
            # the hand target covers dist in steps - 1 intervals
            assert dist / (f(dist, scale) - 1) <= 0.0021
        assert f(dist, 1.1) <= round(ns["_BASE_EVENTS_DT"][0] * 1.1)  # MAX_STEPS covers it
