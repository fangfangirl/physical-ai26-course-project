"""Pure-python check of the settle gate release rule (no Isaac Sim needed)."""

import ast
import os
from pathlib import Path

SRC = Path(__file__).parents[1] / "packages/simulator/src/simulator/datagen/state_machine/toy_blocks_collection.py"


def _load():
    keep = []
    for n in ast.parse(SRC.read_text()).body:
        names = {t.id for t in getattr(n, "targets", []) if isinstance(t, ast.Name)}
        if any(x.startswith("_SETTLE") and x != "_SETTLE_EXTRA_STEPS" for x in names) or getattr(n, "name", "") == "_settle_release":
            keep.append(n)
    ns = {"os": os}
    exec(compile(ast.Module(keep, []), str(SRC), "exec"), ns)
    return ns


def test_settle_release_rule():
    ns = _load()
    f, d, v, w = ns["_settle_release"], ns["_SETTLE_POS_TOL"], ns["_SETTLE_SPEED_TOL"], ns["_SETTLE_MAX_WAIT"]
    # on target and still -> release at once
    assert f(d / 2, v / 2, 0)
    assert not f(d * 2, v / 2, 0)  # too far -> wait
    assert not f(d / 2, v * 2, 0)  # still moving -> wait
    # budget spent -> released no matter how far or fast
    assert not f(d * 2, v * 2, w - 1)
    assert f(d * 2, v * 2, w)
    assert f(float("inf"), float("inf"), w)


def test_settle_wait_budget():
    ns = _load()
    assert ns["_SETTLE_MAX_WAIT"] == 60
    src = next(n for n in ast.parse(SRC.read_text()).body
               if "_SETTLE_EXTRA_STEPS" in {getattr(t, "id", "") for t in getattr(n, "targets", [])})
    ns.update(_SETTLE_ENABLED=True, _OBJECT_NAMES=("a", "b", "c"))
    exec(compile(ast.Module([src], []), str(SRC), "exec"), ns)
    assert ns["_SETTLE_EXTRA_STEPS"] == 60 * 2 * 3
