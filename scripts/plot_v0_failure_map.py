"""報告用：wide_v0 收集時，各顏色積木起點的失敗率（綠色格內標 失敗/嘗試）。用法: python scripts/plot_v0_failure_map.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import figlang
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
matplotlib.rcParams['font.sans-serif'] = ['Noto Sans CJK JP']
d = json.load(open('outputs/collection/toyblocks_wide_20261208_overnight/plots/distribution_failures_20261209_232417.json'))
X0, X1, Y0, Y1, N = 3.21, 3.60, 0.66, 1.00, 10
fig, ax = plt.subplots(1, 3, figsize=(7.2, 1.9), sharey=True)
for a, (c, name, col) in zip(ax, [('green_block', '綠色', '#2a9d3a'), ('blue_block', '藍色', '#2b78c2'), ('red_block', '紅色', '#c8403a')]):
    att = np.zeros((N, N)); fl = np.zeros((N, N))
    for r in d['rows']:
        if r[3] not in ('saved', 'failed'): continue
        x, y = json.loads(r[2])[c]
        i = min(N - 1, int((x - X0) / (X1 - X0) * N)); j = min(N - 1, int((y - Y0) / (Y1 - Y0) * N))
        att[j, i] += 1; fl[j, i] += (r[3] == 'failed' and c in r[4])
    rate = np.where(att > 0, fl / np.maximum(att, 1), np.nan)
    a.imshow(rate, origin='lower', extent=[X0, X1, Y0, Y1], aspect='auto', cmap='YlOrRd', vmin=0, vmax=1)
    if c == 'green_block':
        for j in range(N):
            for i in range(N):
                if fl[j, i] >= 8: a.text(X0 + (i + .5) * (X1 - X0) / N, Y0 + (j + .5) * (Y1 - Y0) / N, f'{int(fl[j,i])}/{int(att[j,i])}', ha='center', va='center', fontsize=5, color='white' if rate[j, i] > .6 else 'k')
    a.set_title(f'{name}積木：失敗 {int(fl.sum())}／{int(att.sum())}', fontsize=9, color=col)
    a.set_xlabel('X（公尺）', fontsize=8); a.tick_params(labelsize=7)
ax[0].set_ylabel('Y（公尺）', fontsize=8)
sm = plt.cm.ScalarMappable(cmap='YlOrRd', norm=plt.Normalize(0, 1))
fig.colorbar(sm, ax=ax, fraction=.02, pad=.02).set_label('失敗率', fontsize=8)
fig.savefig('report_zh/figures/v0_failure_map.png', dpi=200, bbox_inches='tight')
