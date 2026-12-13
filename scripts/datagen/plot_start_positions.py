"""Two figures from collection logs: start-position scatter, and 12x12 success/failure heatmaps.

Usage (any env that has matplotlib, e.g. the .venv-sim one):
  python scripts/datagen/plot_start_positions.py "outputs/collect_extremelight/2*.log" \
      --title toyblocks_extremelight_v1 --out plots/xl   # -> plots/xl_scatter.png, plots/xl_heatmap.png

Reads "START <block> x= y=", "Start Recording", "Episode success!/failed!" lines.
The episode still running is not counted. A failed episode marks all three blocks.
"""
import argparse, datetime, glob, os, re
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

ap = argparse.ArgumentParser()
ap.add_argument("logs", help='glob of log files, quote it, e.g. "outputs/collect/w*/*.log"')
ap.add_argument("--title", default="dataset")
ap.add_argument("--out", default="plots/start", help="output prefix; writes <prefix>_scatter.png and <prefix>_heatmap.png")
ap.add_argument("--grid", type=int, default=12)
ap.add_argument("--area", type=float, nargs=4, default=[3.21, 3.60, 0.64, 1.05], metavar=("X0", "X1", "Y0", "Y1"))
ap.add_argument("--skip", type=int, default=0, help="skip the first N log files (sorted by name)")
a = ap.parse_args()

for f in fm.findSystemFonts():  # use a CJK font if one exists
    if "CJK" in f and "Sans" in f:
        fm.fontManager.addfont(f)
        plt.rcParams["font.family"] = fm.FontProperties(fname=f).get_name()
        break

C = ["green_block", "blue_block", "red_block"]
NAME = {"green_block": ("綠色積木", "#1a7f4b"), "blue_block": ("藍色積木", "#2a6fc9"), "red_block": ("紅色積木", "#c9453f")}
att, ok, cur, start = [], [], {}, {}
for lg in sorted(glob.glob(a.logs))[a.skip:]:
    for ln in open(lg, errors="ignore"):
        ln = re.sub(r"\x1b\[[0-9;]*m", "", ln)
        m = re.match(r"START (\w+) x=([\d.]+) y=([\d.]+)", ln)
        if m:
            cur[m[1]] = (float(m[2]), float(m[3])); continue
        if ln.startswith("Start Recording"):
            start, cur = dict(cur), {}
        if ln.startswith("Episode failed"):
            att.append(start); ok.append(False)
        if ln.startswith("Episode success"):
            att.append(start); ok.append(True)
ns, nf = sum(ok), len(ok) - sum(ok)
X0, X1, Y0, Y1 = a.area; N = a.grid; dx, dy = (X1 - X0) / N, (Y1 - Y0) / N
fig, ax = plt.subplots(1, 3, figsize=(15, 6.5))
for axx, c in zip(ax, C):
    for i in range(N + 1):
        axx.axvline(X0 + i * dx, c="#ddd", lw=.6, zorder=0); axx.axhline(Y0 + i * dy, c="#ddd", lw=.6, zorder=0)
    axx.plot([X0 + dx, X1 - dx, X1 - dx, X0 + dx, X0 + dx], [Y0 + dy, Y0 + dy, Y1 - dy, Y1 - dy, Y0 + dy], "--", c="#778", lw=1)
    s = [p[c] for p, o in zip(att, ok) if o]; f = [p[c] for p, o in zip(att, ok) if not o]
    axx.scatter([p[0] for p in s], [p[1] for p in s], s=10, c=NAME[c][1], alpha=.55, lw=0, label="成功")
    axx.scatter([p[0] for p in f], [p[1] for p in f], s=140, marker="x", c="#d11", lw=2.5, label="失敗那集")
    axx.set_xlim(X0 - .01, X1 + .01); axx.set_ylim(Y0 - .01, Y1 + .01); axx.set_aspect("equal")
    axx.set_title(f"{NAME[c][0]}｜{ns} 成功、{nf} 失敗", color=NAME[c][1], fontsize=13, fontweight="bold")
    axx.set_xlabel("X 起始位置（公尺）"); axx.set_ylabel("Y 起始位置（公尺）")
    axx.legend(loc="upper center", bbox_to_anchor=(.5, -.12), ncol=2, frameon=False)
fig.suptitle(f"{a.title} 起始位置散點圖", fontsize=17, fontweight="bold")
fig.text(.5, .915, f"{datetime.datetime.now():%Y/%m/%d %H:%M}｜每點＝一次嘗試的起點；灰線＝{N}×{N} 格，虛線框外＝最外圈；× ＝失敗那集（三顆積木都標）", ha="center", fontsize=9)
plt.tight_layout(rect=[0, 0, 1, .91]); os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
plt.savefig(a.out + "_scatter.png", dpi=140, bbox_inches="tight")

# ---- heatmap: success count per cell (left), failed/attempts per cell (right)
def cell(p):
    return min(max(int((p[0] - X0) / (X1 - X0) * N), 0), N - 1), min(max(int((p[1] - Y0) / (Y1 - Y0) * N), 0), N - 1)
fig, ax = plt.subplots(3, 2, figsize=(9, 12.5))
for r, c in enumerate(C):
    S, F, T = np.zeros((N, N)), np.zeros((N, N)), np.zeros((N, N))
    for p, o in zip(att, ok):
        i, j = cell(p[c]); T[j, i] += 1
        if o: S[j, i] += 1
        else: F[j, i] += 1
    for k, (M, cm, tt) in enumerate([(S, "YlGnBu", "成功示範起點"), (F, "YlOrRd", "失敗那集的起點")]):
        ab = ax[r, k]
        ab.imshow(np.where(M > 0, M, np.nan) if k == 0 else M, origin="lower", extent=[X0, X1, Y0, Y1], cmap=cm, aspect="equal")
        for j in range(N):
            for i in range(N):
                v = M[j, i]
                if k == 0 or v > 0:
                    ab.text(X0 + (i + .5) * dx, Y0 + (j + .5) * dy, f"{int(v)}" if k == 0 else f"{int(v)}/{int(T[j, i])}", ha="center", va="center", fontsize=6)
        ab.set_title(f"{NAME[c][0]}｜{tt}\n" + (f"共 {int(S.sum())} 段" if k == 0 else f"共 {int(F.sum())} 次；格內=失敗／總嘗試"), color=NAME[c][1], fontsize=10)
        ab.set_xlabel("X 起始位置（公尺）"); ab.set_ylabel("Y 起始位置（公尺）")
fig.suptitle(f"{a.title} 蒐集進度與失敗位置\n{datetime.datetime.now():%Y/%m/%d %H:%M}｜成功 {ns} 集、失敗 {nf} 次", fontsize=12)
plt.tight_layout(rect=[0, 0, 1, .95]); plt.savefig(a.out + "_heatmap.png", dpi=150, bbox_inches="tight")
print(f"{ns} success, {nf} failed -> {a.out}_scatter.png, {a.out}_heatmap.png")
