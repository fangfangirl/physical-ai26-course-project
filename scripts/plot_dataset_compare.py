"""報告用：兩個資料集各一集（停頓長度取中位數）的相機畫面、關節曲線、手臂速度。用法: python scripts/plot_dataset_compare.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import figlang
import glob, io, json, subprocess
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image

SETS = [('toyblocks_wide_v2', 'wide_v2 (with pauses)'), ('toyblocks_nodwell_v3', 'nodwell_v3 (pauses removed)')]
COLORS = ['#2a78d6', '#1baf7a', '#eda100', '#008300', '#4a3aa7', '#e34948', '#e87ba4']

def runs(mask):  # True 區段 -> (起, 訖)
    d = np.diff(np.r_[0, mask.astype(int), 0])
    return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))

def median_episode(root):
    f = sorted(glob.glob(f'{root}/data/*/*.parquet'))[0]
    df = pd.read_parquet(f, columns=['episode_index', 'action', 'observation.state'])
    eps = []
    for e, g in df.groupby('episode_index'):
        a, s = np.stack(g.action.values), np.stack(g['observation.state'].values)
        still = (np.abs(np.diff(a[:, :7], axis=0)).max(1) < 1e-4) & (np.abs(np.diff(s[:, :7], axis=0)).max(1) < 1e-3)
        eps.append((max([b - x for x, b in runs(still)] or [0]), int(e), s, still))
    eps.sort(key=lambda t: (t[0], t[1]))
    return eps[len(eps) // 2]

def frame(root, ep, t):
    m = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob(f'{root}/meta/episodes/*/*.parquet')))
    r = m[m.episode_index == ep].iloc[0]
    k = 'videos/observation.images.front'
    info = json.load(open(f'{root}/meta/info.json'))
    path = info['video_path'].format(video_key='observation.images.front', chunk_index=r[f'{k}/chunk_index'], file_index=r[f'{k}/file_index'])
    png = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(r[f'{k}/from_timestamp'] + t), '-i', f'{root}/{path}',
                          '-frames:v', '1', '-f', 'image2pipe', '-c:v', 'png', '-'], capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(png))

picked = [median_episode(f'datasets/fangfang777/{n}') for n, _ in SETS]
tmax = max(len(p[2]) for p in picked) / 60
fig = plt.figure(figsize=(16, 9))
outer = fig.add_gridspec(3, 2, height_ratios=[1, 2, 1], hspace=.28, wspace=.08)
ax_q = ax_v = None
for col, ((name, title), (longest, ep, s, still)) in enumerate(zip(SETS, picked)):
    root, t = f'datasets/fangfang777/{name}', np.arange(len(s)) / 60
    shots = outer[0, col].subgridspec(1, 4, wspace=.03)
    for i, x in enumerate(np.linspace(0, t[-1], 4)):
        a = fig.add_subplot(shots[i]); a.imshow(frame(root, ep, float(x))); a.axis('off'); a.set_title(f'{x:.0f} s', fontsize=9)
        if i == 0: a.text(0, 1.3, f'{title}: episode {ep}, {t[-1]:.1f} s, longest pause {longest / 60:.1f} s', transform=a.transAxes, fontsize=12)
    ax_q = fig.add_subplot(outer[1, col], sharey=ax_q); ax_v = fig.add_subplot(outer[2, col], sharey=ax_v)
    for j in range(7): ax_q.plot(t, s[:, j], color=COLORS[j], lw=1.6, label=f'joint {j + 1}')
    speed = np.abs(np.diff(s[:, :7], axis=0)).max(1) * 60
    ax_v.plot(t[1:], speed, color='#2a78d6', lw=1)
    for a0, b0 in runs(still):
        if b0 - a0 >= 30:  # 停超過 0.5 秒才標
            for a in (ax_q, ax_v): a.axvspan(a0 / 60, b0 / 60, color='#888888', alpha=.18, lw=0)
    for a in (ax_q, ax_v):
        a.set_xlim(0, tmax); a.grid(alpha=.25); a.spines[['top', 'right']].set_visible(False)
        if col: a.tick_params(labelleft=False)
    ax_v.set_xlabel('time (s)')
    if not col:
        ax_q.set_ylabel('observation.state: joint position (rad)'); ax_v.set_ylabel('max joint speed (rad/s)')
h, l = ax_q.get_legend_handles_labels()
fig.legend(h, l, loc='lower center', ncol=7, frameon=False)
fig.text(.99, .005, 'grey: arm still for more than 0.5 s', ha='right', fontsize=9, color='#555555')
fig.savefig('outputs/report_figs/dataset_compare.png', dpi=130, bbox_inches='tight')
for (n, _), p in zip(SETS, picked): print(n, 'episode', p[1], 'longest still frames', p[0], 'len', len(p[2]))
