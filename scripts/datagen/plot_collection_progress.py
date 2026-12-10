"""PNG of a running multi-worker collection: saved demonstrations per cell (against the target)
and failed attempts per cell, read from the worker logs.

    python scripts/datagen/plot_collection_progress.py fangfang777/toyblocks_wide_v2 --since 20261210-0038

The logs only say that an episode failed, not which block missed the box, so a failed episode
marks the start cell of all three blocks. The success counts are checked against the shared counts file.
"""
import argparse
import glob
import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.colors import Normalize

AREA = (3.21, 3.60, 0.64, 1.05)  # same for all three blocks (toy_blocks_collection_env_cfg.py)
NAMES = [("green_block", "綠色積木", "#16834a"), ("blue_block", "藍色積木", "#2376c8"), ("red_block", "紅色積木", "#ce4942")]
START = re.compile(r"^START (\w+) x=([-\d.]+) y=([-\d.]+)")


def read_attempts(logs):
    """[(positions, success)] for every finished attempt; an attempt still running is skipped."""
    out = []
    for path in logs:
        pos = {}
        for line in open(path, errors="replace"):
            m = START.match(line)
            if m:
                pos[m[1]] = (float(m[2]), float(m[3]))
            elif line.startswith(("Episode success!", "Episode failed!")) and len(pos) == 3:
                out.append((pos, line.startswith("Episode success!")))
                pos = {}
    return out


def draw_scatter(ax, attempts, name, color, xe, ye):
    """One dot per attempt at this block's start; failed episodes as x."""
    for good, style in [(True, dict(s=9, c=color, alpha=0.55, linewidths=0, label="成功")),
                        (False, dict(s=110, c="#d7191c", marker="x", linewidths=2.2, label="失敗那集"))]:
        xy = np.array([pos[name] for pos, s in attempts if s == good]).reshape(-1, 2)
        ax.scatter(xy[:, 0], xy[:, 1], zorder=3, **style)
    for v in xe:
        ax.axvline(v, color="#d5d9de", lw=0.6, zorder=1)
    for v in ye:
        ax.axhline(v, color="#d5d9de", lw=0.6, zorder=1)
    ax.add_patch(plt.Rectangle((xe[1], ye[1]), xe[-2] - xe[1], ye[-2] - ye[1], fill=False, ec="#7a8691", lw=1.2, ls="--", zorder=2))
    ax.set_xlim(xe[0], xe[-1])
    ax.set_ylim(ye[0], ye[-1])
    ax.set_aspect("equal")
    ax.set_xlabel("X 起始位置（公尺）")
    ax.set_ylabel("Y 起始位置（公尺）")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("repo_id")
    p.add_argument("--since", required=True, help="first log name (YYYYMMDD-HHMM) of this collection; older logs belong to other runs")
    p.add_argument("--logs", default="outputs/collect/w*/2*.log")
    p.add_argument("--grid", type=int, default=12)
    p.add_argument("--target", type=int, default=12)
    p.add_argument("--edge_target", type=int, default=20)
    p.add_argument("--out", type=Path, default=Path("outputs/collect/plots"))
    p.add_argument("--scatter", action="store_true", help="one dot per attempt instead of per-cell counts")
    a = p.parse_args()

    logs = sorted(f for f in glob.glob(a.logs) if Path(f).stem >= a.since)
    attempts = read_attempts(logs)
    n, (x0, x1, y0, y1) = a.grid, AREA
    xe, ye = np.linspace(x0, x1, n + 1), np.linspace(y0, y1, n + 1)
    font_manager.fontManager.addfont("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
    plt.rcParams.update({"font.family": "Noto Sans CJK JP", "axes.unicode_minus": False, "font.size": 11})
    now = datetime.now(ZoneInfo("Asia/Taipei"))
    ok = sum(s for _, s in attempts)
    a.out.mkdir(parents=True, exist_ok=True)
    if a.scatter:
        fig, axes = plt.subplots(1, 3, figsize=(21, 8.2))
        fig.subplots_adjust(left=0.05, right=0.98, bottom=0.17, top=0.8, wspace=0.22)
        for ax, (name, label, color) in zip(axes, NAMES):
            draw_scatter(ax, attempts, name, color, xe, ye)
            ax.set_title(f"{label}｜{ok} 成功、{len(attempts) - ok} 失敗", color=color, fontsize=14, fontweight="bold")
            ax.legend(loc="upper left", bbox_to_anchor=(0, -0.1), ncol=2, frameon=False)
        fig.suptitle(f"{a.repo_id} 起始位置散點圖", fontsize=21, fontweight="bold", y=0.97)
        fig.text(0.5, 0.88, f"{now:%Y/%m/%d %H:%M:%S}（台北）｜每點＝一次嘗試中該積木的起點；灰線＝{n}×{n} 格，虛線框外＝最外圈（目標 {a.edge_target} 段）。"
                 "失敗那集三顆積木的起點都標 ×（log 沒記是哪顆沒進盒子）。", ha="center", fontsize=11.5)
        png = a.out / f"scatter_{a.repo_id.split('/')[-1]}_{now:%Y%m%d_%H%M%S}.png"
        fig.savefig(png, dpi=140, facecolor="white")
        print(png)
        return
    target = np.full((n, n), a.edge_target)
    target[1:-1, 1:-1] = a.target

    def cell(x, y):
        return min(max(int((y - y0) / (y1 - y0) * n), 0), n - 1), min(max(int((x - x0) / (x1 - x0) * n), 0), n - 1)

    grids = {}
    for name, *_ in NAMES:
        saved, tried = np.zeros((n, n), int), np.zeros((n, n), int)
        for pos, success in attempts:
            j, i = cell(*pos[name])
            tried[j, i] += 1
            saved[j, i] += success
        grids[name] = saved, tried

    counts_file = Path(f"outputs/collect/shared_counts_{a.repo_id.replace('/', '_')}.json")
    shared = json.loads(counts_file.read_text())["counts"]
    for name, *_ in NAMES:
        diff = int(np.abs(np.array(shared[name]) - grids[name][0]).sum())
        print(f"{name}: logs {grids[name][0].sum()} saved, counts file {np.sum(shared[name])}, cells differing by {diff} in total")

    fig, axes = plt.subplots(3, 3, figsize=(20, 19))
    fig.subplots_adjust(left=0.05, right=0.98, bottom=0.13, top=0.88, hspace=0.32, wspace=0.42)
    fail_max = max(1, max(int((t - s).max()) for s, t in grids.values()))
    for row, (name, label, color) in enumerate(NAMES):
        saved, tried = grids[name]
        failed = tried - saved
        full = int((saved >= target).sum())
        panels = [(saved / target, "YlGnBu", 1, saved == 0), (failed, "YlOrRd", fail_max, tried == 0)]
        for col, (values, cmap, vmax, mask) in enumerate(panels):
            ax = axes[row, col]
            cm = plt.get_cmap(cmap).copy()
            cm.set_bad("#ededed")
            ax.pcolormesh(xe, ye, np.ma.array(values, mask=mask), cmap=cm, norm=Normalize(0, vmax), edgecolors="#c8cdd2", linewidth=0.45)
            ax.set_aspect("equal")
            ax.set_xlabel("X 起始位置（公尺）")
            ax.set_ylabel("Y 起始位置（公尺）")
            for j in range(n):
                for i in range(n):
                    text = (str(saved[j, i]) if saved[j, i] else "—") if col == 0 else (f"{failed[j, i]}/{tried[j, i]}" if failed[j, i] else "")
                    dark = values[j, i] > 0.6 * vmax
                    ax.text((xe[i] + xe[i + 1]) / 2, (ye[j] + ye[j + 1]) / 2, text, ha="center", va="center",
                            fontsize=7, color="white" if dark else "#243044")
            if col == 0:
                title = f"{label}｜成功示範起點\n已達目標 {full}/{n * n} 格；共 {saved.sum()} 段"
            else:
                title = f"{label}｜失敗那集的起點\n共 {failed.sum()} 次；格內數字＝失敗／總嘗試"
            ax.set_title(title, color=color, fontsize=13, pad=10, fontweight="bold")
        ax = axes[row, 2]
        draw_scatter(ax, attempts, name, color, xe, ye)
        ax.set_title(f"{label}｜每次嘗試的起點\n點＝成功、×＝失敗那集", color=color, fontsize=13, pad=10, fontweight="bold")
    def colorbar_x(ax):
        ax.apply_aspect()  # equal aspect shrinks the box; place the bar beside the drawn grid
        return ax.get_position().x1 + 0.01

    for col, (cmap, vmax, label) in enumerate([("YlGnBu", 1, "成功段數 ÷ 該格目標"), ("YlOrRd", fail_max, "失敗次數")]):
        bar = fig.colorbar(plt.cm.ScalarMappable(norm=Normalize(0, vmax), cmap=cmap), cax=fig.add_axes([colorbar_x(axes[1, col]), 0.2, 0.008, 0.6]))
        bar.set_label(label)

    fig.suptitle(f"{a.repo_id} 蒐集進度與失敗位置", fontsize=22, fontweight="bold", y=0.975)
    fig.text(0.5, 0.945, f"{now:%Y/%m/%d %H:%M:%S}（台北）｜已完成 {len(attempts)} 次：成功 {ok}、失敗 {len(attempts) - ok}", ha="center", fontsize=13)
    fig.text(0.5, 0.92, f"每種積木各自 {n} × {n} 格；目標：內部每格 {a.target} 段、最外圈每格 {a.edge_target} 段。X 向右、Y 向上。", ha="center", fontsize=12)
    note = ("左圖：格內數字＝成功段數，顏色＝相對該格目標的進度（深藍＝已達標）；灰格＝尚無成功示範。\n"
            "中圖：log 只記整集成功或失敗，沒記是哪顆積木沒進盒子，所以失敗那集三顆積木的起點都會標出；灰格＝尚無嘗試。\n"
            "數字 1/5 代表該格嘗試 5 次、其中 1 次那集失敗；樣本少時不能視為穩定失敗率。位置來自各 worker 的 log，不含進行中的那集。\n"
            "右圖：每點＝一次嘗試中該積木的起點，灰線同左兩圖的格子，虛線框外＝最外圈。")
    fig.text(0.5, 0.06, note, ha="center", va="center", fontsize=11, linespacing=1.7)
    png = a.out / f"progress_{a.repo_id.split('/')[-1]}_{now:%Y%m%d_%H%M%S}.png"
    fig.savefig(png, dpi=150, facecolor="white")
    print(png)


if __name__ == "__main__":
    main()
