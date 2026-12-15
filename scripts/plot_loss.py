"""報告用：訓練 loss 曲線（讀 lerobot 的文字 log，每 200 步一行）。用法: python scripts/plot_loss.py"""
import re
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import figlang
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def losses(path):
    return [float(x) for x in re.findall(r'step:[0-9.]+[KM]? .*?loss:([0-9.]+)', open(path, errors='ignore').read())]

def curve(path, start=0):  # log 裡的步數超過 1 萬會四捨五入成 K，所以用行號算
    y = np.array(losses(path))
    return start + 200 * np.arange(1, len(y) + 1), y

a, b = curve('outputs/train/act_wide_v2_base_part1.log'), curve('outputs/train/act_wide_v2_base_part3.log', 10000)
keep = a[0] <= 10000
base = (np.r_[a[0][keep], b[0]], np.r_[a[1][keep], b[1]])
ft = curve('outputs/train/act_nodwell_ft75k.log')
fig, axes = plt.subplots(1, 2, figsize=(10, 3.4), sharey=True, gridspec_kw={'width_ratios': [2, 1]})
for ax, (x, y), title in zip(axes, (base, ft), ('Stage 1: training on wide_v2', 'Stage 2: fine-tuning on nodwell_v3 (from 75k)')):
    ax.plot(x / 1000, y, color='#2a78d6', lw=.8)
    ax.set_title(title, fontsize=10); ax.set_xlabel('training step (thousands)'); ax.set_yscale('log')
    ax.grid(alpha=.25, which='both'); ax.spines[['top', 'right']].set_visible(False)
axes[0].axvline(75, color='#888888', ls='--', lw=1); axes[0].text(78, axes[0].get_ylim()[1] * .6, '75k checkpoint (used)', fontsize=8)
axes[0].set_ylabel('training loss (log scale)')
fig.tight_layout(); fig.savefig('outputs/report_figs/F4_loss.png', dpi=200)
for n, (x, y) in (('base', base), ('finetune', ft)): print(n, len(y), int(x[-1]), 'last', y[-1], 'at75k', y[np.searchsorted(x, 75000)] if x[-1] >= 75000 else '-')
