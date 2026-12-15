"""每一次下降的曲線（全部集數疊在一起）+ 中位數。用法: python scripts/plot_descent_all.py <資料集名稱>
上排：高度對時間；下排：側面路線（離合爪點的水平距離對高度）。指墊位置由關節角做正向運動學算出。"""
import sys, glob, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['Noto Sans CJK TC', 'Noto Sans CJK JP', 'DejaVu Sans']; plt.rcParams['axes.unicode_minus'] = False
repo = sys.argv[1]
df = pd.concat(pd.read_parquet(f, columns=['episode_index', 'action', 'observation.state'] + [f'object_position.{c}_block' for c in ('blue', 'red', 'green')])
               for f in sorted(glob.glob(f'datasets/fangfang777/{repo}/data/*/*.parquet')))
TABLE, BASE = .3655, np.array([[0, -1, 0, 3.3], [1, 0, 0, .35], [0, 0, 1, .28], [0, 0, 0, 1.]])

def tf(a, alpha, d, th):  # Franka 修正 DH，th 可以是一整串角度
    th = np.atleast_1d(th); ca, sa, ct, st = np.cos(alpha), np.sin(alpha), np.cos(th), np.sin(th)
    T = np.zeros((len(th), 4, 4)); T[:, 0, 0] = ct; T[:, 0, 1] = -st; T[:, 0, 3] = a
    T[:, 1, 0] = st * ca; T[:, 1, 1] = ct * ca; T[:, 1, 2] = -sa; T[:, 1, 3] = -sa * d
    T[:, 2, 0] = st * sa; T[:, 2, 1] = ct * sa; T[:, 2, 2] = ca; T[:, 2, 3] = ca * d; T[:, 3, 3] = 1
    return T

def tcp(q):  # (N,7) -> 指墊中心 (N,3)
    T = BASE
    for i, (a, al, d) in enumerate([(0, 0, .333), (0, -np.pi/2, 0), (0, np.pi/2, .316), (.0825, np.pi/2, 0),
                                    (-.0825, -np.pi/2, .384), (0, np.pi/2, 0), (.088, np.pi/2, 0)]):
        T = T @ tf(a, al, d, q[:, i])
    return (T @ tf(0, 0, .107, 0) @ tf(0, 0, 0, -np.pi/4) @ tf(0, 0, .1034, 0))[:, :3, 3]

BLOCKS = [('藍色（圓柱）', '#2a78d6'), ('紅色（三角）', '#e34948'), ('綠色（橋形）', '#008300')]  # 夾取順序
HOVER = [21.6, 19.8, 22.8]  # 各積木懸停高度 (cm)，略高於資料中位數
curves = [[], [], []]; skipped = 0; paths = [[], [], []]  # paths: 相對積木原點的 (x, z)
for ep, g in df.groupby('episode_index'):
    a, s = np.stack(g.action.values), np.stack(g['observation.state'].values)
    closes = np.where(np.diff((a[:, 7] > 0).astype(int)) == -1)[0] + 1
    if len(closes) != 3: skipped += 1; continue
    P = tcp(s[:, :7]); z = (P[:, 2] - TABLE) * 100
    for k, t in enumerate(closes):
        i = np.where(z[:t] >= 16)[0][-1]                      # 懸停高度最低約 17 cm，從 16 cm 往回找
        while i >= 6 and z[i] < HOVER[k] and z[i - 6] - z[i] > 0.05: i -= 1  # 到高度不再增加或到懸停高度為止
        o = g[f'object_position.{("blue", "red", "green")[k]}_block'].iloc[0]
        paths[k].append(((P[i:t + 1, 0] - o[0]) * 100, z[i:t + 1]))
        curves[k].append((np.arange(t - i + 1) / 60, z[i:t + 1], np.linalg.norm(P[i:t + 1, :2] - P[t, :2], axis=1) * 100))

fig, axes = plt.subplots(2, 3, figsize=(16, 10), sharey=True, facecolor='#fcfcfb')
for k, ((name, color), cs) in enumerate(zip(BLOCKS, curves)):
    top, side = axes[0, k], axes[1, k]
    alpha = max(0.04, min(1, 25 / len(cs)))
    n = 100; u = np.linspace(0, 1, n)  # 中位數：依下降進度對齊
    R = lambda j: np.stack([np.interp(u, np.linspace(0, 1, len(c[j])), c[j]) for c in cs])
    for t, z, r in cs:
        top.plot(t, z, color=color, lw=.8, alpha=alpha); side.plot(r, z, color=color, lw=.8, alpha=alpha)
    dur = np.array([c[0][-1] for c in cs]); zm = np.median(R(1), axis=0)
    top.plot(u * np.median(dur), zm, color='#0b0b0b', lw=2, label='中位數'); side.plot(np.median(R(2), axis=0), zm, color='#0b0b0b', lw=2)
    z0 = np.median([c[1][0] for c in cs]); z1 = np.median([c[1][-1] for c in cs])
    top.set_title(f'{name}　{len(cs)} 次\n下降 {np.median(dur):.1f} 秒（{dur.min():.1f}–{dur.max():.1f}）｜高度 {z0:.1f} → {z1:.1f} cm', fontsize=11)
    top.set_xlabel('開始下降後的秒數'); side.set_xlabel('離合爪點的水平距離 (cm)')
    print(f'{name}: {len(cs)} 次, 時間 中位 {np.median(dur):.2f}s ({dur.min():.2f}-{dur.max():.2f}), 起始高度 {z0:.1f}, 合爪高度 {z1:.1f}, 起始水平偏移中位 {np.median([c[2][0] for c in cs]):.1f} cm')
for ax in axes.flat:
    ax.set_facecolor('#fcfcfb'); ax.grid(color='#e4e3df', lw=.6); ax.spines[['top', 'right']].set_visible(False)
axes[0, 0].set_ylabel('指墊離桌面高度 (cm)'); axes[1, 0].set_ylabel('指墊離桌面高度 (cm)'); axes[0, 0].legend(frameon=False)
fig.suptitle(f'每一次下降的曲線（{repo}，{len(curves[0])} 集；上：高度對時間，下：側面路線）', fontsize=14)
plt.tight_layout(); out = f'outputs/descent_plot/{repo}_all.png'; plt.savefig(out, dpi=120); print('略過', skipped, '集'); print(out)
for (name, _), cs in zip(BLOCKS, curves):
    print(f'{name}: 下降超過 3.5 秒 {sum(c[0][-1] > 3.5 for c in cs)} 次；起點離合爪點超過 5 cm {sum(c[2][0] > 5 for c in cs)} 次')

# 第二張：和 plot_descent.py 相同的畫法（積木外形、★開始下降、◆合爪），全部集數疊在一起
SHAPE = [[(-7.2, 0), (0, 0), (0, 3.6), (-7.2, 3.6)], [(-2.4, 0), (4.6, 0), (1.1, 3.5)], [(-3.0, 0), (1.8, 0), (1.8, 6.4), (-3.0, 6.4)]]
fig, axes = plt.subplots(1, 3, figsize=(17, 12), sharey=True)
for ax, (name, color), ps, poly in zip(axes, BLOCKS, paths, SHAPE):
    ax.add_patch(plt.Polygon(poly, color=color, alpha=.25)); ax.axhline(0, color='gray', lw=5); ax.plot(0, 0, 'ko', ms=9)
    for x, z in ps: ax.plot(x, z, color=color, lw=.7, alpha=.07)
    ax.plot([p[0][0] for p in ps], [p[1][0] for p in ps], '*', color='#e8730c', ms=7, alpha=.5, ls='', label='★懸停判斷點（開始下降）')
    ax.plot([p[0][-1] for p in ps], [p[1][-1] for p in ps], 'D', color='#7b2d8e', ms=4, alpha=.5, ls='', label='◆下降判斷點（合爪）')
    u = np.linspace(0, 1, 100); R = lambda j: np.median([np.interp(u, np.linspace(0, 1, len(p[j])), p[j]) for p in ps], axis=0)
    ax.plot(R(0), R(1), color='#0b0b0b', lw=2.2, label='路線中位數')
    ax.set_title(name, fontsize=14); ax.set_xlabel('x (cm)，0＝積木原點'); ax.set_xlim(-8, 6); ax.set_ylim(-.5, 25)
axes[0].set_ylabel('離桌面高度 (cm)')
h, l = axes[0].get_legend_handles_labels()
leg = fig.legend(h, l, loc='lower center', ncol=3, frameon=False, fontsize=11)
for x in leg.legend_handles: x.set_alpha(1)
fig.suptitle(f'下降路線與停頓判斷點（{repo}，全部 {len(paths[0])} 集）', fontsize=15)
plt.tight_layout(rect=(0, .05, 1, .96)); out = f'outputs/descent_plot/{repo}_overlay.png'; plt.savefig(out, dpi=110); print(out)
for (name, _), cs in zip(BLOCKS, curves):  # 起點水平距離：刻意偏移是 x、y 各 ±3 cm，最遠 4.24 cm
    d = np.array([c[2][0] for c in cs])
    print(f'{name}: 起點水平距離 <=4.3cm {np.mean(d <= 4.3):.1%}  4.3-5 {np.mean((d > 4.3) & (d <= 5)):.1%}  >5cm {(d > 5).sum()} 次')
