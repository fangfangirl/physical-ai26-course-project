"""下降路線圖（沿 x 方向看）+ 停頓判斷點。用法: python scripts/plot_descent.py <資料集名稱> <集1> <集2>
指墊位置由關節角做正向運動學算出；積木外形是示意(未含 ±0.15 rad 的偏航)。"""
import sys, glob, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['Noto Sans CJK TC', 'Noto Sans CJK JP', 'DejaVu Sans']; plt.rcParams['axes.unicode_minus'] = False
repo, e1, e2 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
df = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob(f'datasets/fangfang777/{repo}/data/*/*.parquet')))

def tf(a, alpha, d, th):  # Franka 修正 DH
    ca, sa, ct, st = np.cos(alpha), np.sin(alpha), np.cos(th), np.sin(th)
    return np.array([[ct, -st, 0, a], [st*ca, ct*ca, -sa, -sa*d], [st*sa, ct*sa, ca, ca*d], [0, 0, 0, 1.]])
DH = [(0, 0, .333), (0, -np.pi/2, 0), (0, np.pi/2, .316), (.0825, np.pi/2, 0), (-.0825, -np.pi/2, .384), (0, np.pi/2, 0), (.088, np.pi/2, 0)]
TABLE = .3655  # 桌面高度(世界座標)
BASE = np.array([[0, -1, 0, 3.3], [1, 0, 0, .35], [0, 0, 1, .28], [0, 0, 0, 1.]])  # 機器人底座，yaw 90°
def tcp(q):
    T = BASE.copy()
    for (a, al, d), th in zip(DH, q): T = T @ tf(a, al, d, th)
    T = T @ tf(0, 0, .107, 0) @ tf(0, 0, 0, -np.pi/4) @ tf(0, 0, .1034, 0)
    return T  # 指墊中心的座標系(y = 手指開合方向, z = 朝下)

BLOCKS = [('blue_block', '藍色（圓柱）', '#3b5bc4', [(-7.2, 0), (0, 0), (0, 3.6), (-7.2, 3.6)]),
          ('red_block', '紅色（三角）', '#d0453a', [(-2.4, 0), (4.6, 0), (1.1, 3.5)]),
          ('green_block', '綠色（橋形，畫外框）', '#2e9e48', [(-3.0, 0), (1.8, 0), (1.8, 6.4), (-3.0, 6.4)])]
fig, axes = plt.subplots(1, 3, figsize=(17, 12), sharey=True)
for ep, col, ls, label in ((e1, '#e8730c', '-', '第1集'), (e2, '#7b2d8e', '--', '第2集')):
    g = df[df.episode_index == ep]; a = np.stack(g.action.values); s = np.stack(g['observation.state'].values)
    closes = np.where(np.diff((a[:, 7] > 0).astype(int)) == -1)[0] + 1
    T = np.stack([tcp(q[:7]) for q in s])
    for k, ((key, name, c, poly), t) in enumerate(zip(BLOCKS, closes)):
        ax = axes[k]; o = np.array(g[f'object_position.{key}'].iloc[0])
        x = (T[:, 0, 3] - o[0]) * 100; z = (T[:, 2, 3] - TABLE) * 100
        still = np.r_[False, np.abs(np.diff(s[:, :7], axis=0)).max(1) < 5e-4]  # 和收集程式同一個靜止條件
        hov = [i for i in range(max(0, t-450), t) if still[i] and z[i] > 10]  # 懸停高度最後一次靜止
        settled = bool(hov)
        start = hov[-1] if hov else max(i for i in range(t-300, t) if z[i] > z[t-300:t].max() - 0.3)
        print(f"ep{ep} {key:11s} ★第{start}格 z={z[start]:.1f} {'穩住' if settled else '時間到'} | ◆第{t}格 z={z[t]:.2f} cm | 下降 {(t-start)/60:.1f}s")
        ax.plot(x[start:t+1], z[start:t+1], ls, color=col, lw=2.2, marker='o', ms=3, markevery=6, label=f'{label}：指墊中心路線')
        ax.plot(x[start], z[start], '*', color=col, ms=19, mec='k', zorder=5, label=f'{label}：★懸停判斷點（開始下降）')
        ax.plot(x[t], z[t], 'D', color=col, ms=9, mec='k', zorder=5, label=f'{label}：◆下降判斷點（合爪）')
        tc = min(t + 30, len(s) - 1); M = T[tc]
        for side, q in ((1, s[tc, 7]), (-1, s[tc, 8])):  # 兩片指墊 1.75 x 1.9 cm
            pts = np.array([(M @ np.array([dx, side*q, dz, 1]))[:3] for dx in (-.00875, .00875) for dz in (-.0095, .0095)])
            px = (pts[:, 0] - o[0]) * 100; pz = (pts[:, 2] - TABLE) * 100
            ax.add_patch(plt.Rectangle((px.min(), pz.min()), np.ptp(px), np.ptp(pz), fill=False, ec=col, ls=ls, lw=2))
for ax, (key, name, c, poly) in zip(axes, BLOCKS):
    ax.add_patch(plt.Polygon(poly, color=c, alpha=.35)); ax.axhline(0, color='gray', lw=5); ax.plot(0, 0, 'ko', ms=9)
    ax.set_title(name, fontsize=14); ax.set_xlabel('x (cm)，0＝積木原點'); ax.set_xlim(-8, 6); ax.set_ylim(-.5, 25)
axes[0].set_ylabel('離桌面高度 (cm)')
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc='lower center', ncol=3, frameon=False, fontsize=11)
fig.suptitle(f'下降路線與停頓判斷點（{repo}，第 {e1}、{e2} 集）', fontsize=15)
plt.tight_layout(rect=(0, .07, 1, .96)); out = f'outputs/descent_plot/{repo}.png'; plt.savefig(out, dpi=110); print(out)
