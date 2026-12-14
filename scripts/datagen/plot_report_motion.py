"""Two report figures from recorded trajectories (no simulation).

Usage: .venv-sim/bin/python scripts/datagen/plot_report_motion.py
Writes docs/report_screenshots/{lift_before_after,drop_points_3rounds}.png
"""
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/report_screenshots"
BLOCKS = ("blue", "red", "green")  # pick order; event = 7 * k + phase
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "text.color": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED})


def load(folder):
    """Runs of one test folder, plus per-run start layout and success flag from test.log."""
    d = ROOT / "outputs" / folder
    log = re.sub(r"\x1b\[[0-9;]*m", "", (d / "test.log").read_text(errors="ignore"))
    ok = [m == "success" for m in re.findall(r"^Episode (success|failed)!", log, re.M)]
    starts = re.findall(r"^START (\w+)_block x=([\d.]+) y=([\d.]+)", log, re.M)
    layouts = [{c: (float(x), float(y)) for c, x, y in starts[i:i + 3]} for i in range(0, 3 * len(ok), 3)]
    runs = [dict(np.load(d / f"run{i + 1}.npz")) for i in range(len(ok))]
    for r, lay in zip(runs, layouts):  # log order must match the npz numbering
        for c in BLOCKS:
            assert np.allclose(r[f"{c}_block"][0, :2], lay[c], atol=2e-3), (folder, c)
    return runs, layouts, ok


def phase_lengths(run):
    return tuple(int((run["event"] == p).sum()) for p in range(7))


def figure_lift():
    old, old_lay, _ = load("手掌測試")
    new, new_lay, _ = load("擋路測試v2")
    assert all(phase_lengths(r)[3:5] == (100, 250) for r in old), "OLD folder is not old-motion data"
    assert all(phase_lengths(r)[3:5] == (100, 350) for r in new), "NEW folder is not new-motion data"
    same = old_lay == new_lay
    print(f"layouts identical (old vs new): {same}")

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.8), sharex=True, sharey=True)
    panels = [(old, "Old motion: lift and sideways move overlap", "#eb6834"),
              (new, "New motion: 13 cm lift first, then sideways", "#4a3aa7")]
    for ax, (runs, title, color) in zip(axes, panels):
        print(f"\n{title}")
        for i, r in enumerate(runs, 1):
            for k, c in enumerate(BLOCKS):
                ev, b = r["event"], r[f"{c}_block"][:, :3]
                grasp, carry = ev == 7 * k + 2, (ev == 7 * k + 3) | (ev == 7 * k + 4)
                rise = 100 * (b[carry, 2] - b[grasp][0, 2])
                travel = 100 * np.linalg.norm(b[carry, :2] - b[carry][0, :2], axis=1)
                at = [rise[np.argmax(travel > t)] for t in (1, 2, 3)]
                print(f"  run{i} {c:5s} rise when travel first > 1 / 2 / 3 cm: " + " / ".join(f"{v:4.1f}" for v in at) + " cm")
                ax.plot(travel, rise, color=color, lw=1.4, alpha=.75)
        ax.axhline(6.4, color=INK, lw=1, ls="--")
        ax.set_title(title, fontsize=10.5)
        ax.set_xlabel("Horizontal distance from pickup point (cm)")
        ax.grid(color=GRID, lw=.6)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_xlim(0, 12)
    axes[0].set_ylim(0, 30)
    axes[0].set_ylabel("Block height rise above resting height (cm)")
    axes[1].text(11.8, 5.9, "6.4 cm: height of the green block\n(tallest obstacle)", ha="right", va="top", fontsize=9)
    fig.suptitle("Carried-block height vs. horizontal travel, lift and move-to-box phases", fontsize=12.5)
    fig.text(.5, .905, f"4 runs × 3 blocks per panel, one line per carried block. First 12 cm of travel shown. "
                       f"Start layouts {'are identical' if same else 'differ'} between the two sets.",
             ha="center", fontsize=9, color=MUTED)
    fig.tight_layout(rect=(0, 0, 1, .955))
    fig.savefig(OUT / "lift_before_after.png", dpi=200)


def figure_drops():
    colors = {"green": "#008300", "blue": "#2a78d6", "red": "#e34948"}
    shapes = {"green": "s", "blue": "o", "red": "^"}  # identity without color
    centre = np.array([3.0, 0.80])
    old = {"green": (-.05, .04), "blue": (.02, 0), "red": (.03, .04)}
    new = {"green": (-.05, 0), "blue": (.02, -.04), "red": (.03, .08)}
    rounds = [("極端十次測試", "A: old drop points\nlower / retreat 30 / 15 steps", old, (30, 15), [7, 10]),
              ("極端十次測試v2", "B: new drop points\nlower / retreat 30 / 15 steps", new, (30, 15), [7, 8]),
              ("極端十次測試v3", "C: new drop points\nlower / retreat 50 / 30 steps", new, (50, 30), [])]

    fig, axes = plt.subplots(1, 3, figsize=(10, 6), sharex=True, sharey=True)
    sets = []
    for ax, (folder, title, targets, steps, failed_expected) in zip(axes, rounds):
        runs, layouts, ok = load(folder)
        failed = [i for i, o in enumerate(ok, 1) if not o]
        assert len(runs) == 10 and failed == failed_expected, (folder, failed)
        assert all(phase_lengths(r)[5:] == steps for r in runs), folder
        sets.append(sorted(tuple(sorted(l.items())) for l in layouts))
        print(f"{folder}: {sum(ok)}/10 success, failed runs {failed}")
        ax.add_patch(plt.Rectangle((2.897, .648), 3.106 - 2.897, .943 - .648, fill=False, ec=MUTED, lw=1.5))
        ax.plot(*centre, "+", color=MUTED, ms=9)
        for c in colors:
            ax.scatter(*(centre + targets[c]), s=420, marker=shapes[c], fc="none", ec=colors[c], lw=1.5)
            xy = np.array([r[f"{c}_block"][-1, :2] for r in runs])
            ax.scatter(*xy.T, s=38, marker=shapes[c], c=colors[c], ec="white", lw=.5, zorder=3)
            bad = xy[[i - 1 for i in failed]]
            ax.scatter(*bad.T, s=90, marker="x", c=INK, lw=1.6, zorder=4)
        ax.set_title(f"{title}\n{sum(ok)}/10 success" + (f" (runs {', '.join(map(str, failed))} failed)" if failed else ""),
                     fontsize=10)
        ax.set_aspect("equal")
        ax.set_xlabel("x (m)")
        ax.spines[["top", "right"]].set_visible(False)
    print(f"same set of 10 start layouts in A, B, C: {sets[0] == sets[1] == sets[2]}")
    axes[0].set_xlim(2.88, 3.125)
    axes[0].set_ylim(.635, .955)
    axes[0].set_xticks([2.90, 2.95, 3.00, 3.05, 3.10])
    axes[0].set_ylabel("y (m)")

    handles = [Line2D([], [], ls="", marker=shapes[c], color=colors[c], ms=7, label=f"{c} block, final") for c in colors]
    handles += [Line2D([], [], ls="", marker="s", mfc="none", color=MUTED, ms=12, label="drop target of the hand (same shape)"),
                Line2D([], [], ls="", marker="x", color=INK, ms=8, mew=1.6, label="block from a failed run"),
                Line2D([], [], color=MUTED, lw=1.5, label="storage box"),
                Line2D([], [], ls="", marker="+", color=MUTED, ms=9, label="box centre")]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(.5, .045), ncol=4, frameon=False, fontsize=9)
    fig.suptitle("Final block positions in the storage box, top-down view (10 runs per round)", fontsize=12.5)
    fig.text(.5, .008, "A position is the block's origin point (not its outline) in the last recorded frame. Targets are where the "
                       "hand is sent,\nso the origin can sit a few cm off (off-centre grasp). Failed runs ended with a block below "
                       "the success height, not visible from above.", ha="center", fontsize=9, color=MUTED)
    fig.tight_layout(rect=(0, .13, 1, .97))
    fig.savefig(OUT / "drop_points_3rounds.png", dpi=200)


if __name__ == "__main__":
    figure_lift()
    figure_drops()
