"""圖解「覆蓋內 / 覆蓋外」怎麼算（改進後模型，參照 nodwell_v3）。重算一次並跟 store.py compare 的結果核對。"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import figlang
import glob, json
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import figlang
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, numpy as np, pandas as pd
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle, FancyBboxPatch
cjk = [f for f in fm.findSystemFonts() if any(k in f for k in ('uming', 'CJK', 'wqy'))][0]
fm.fontManager.addfont(cjk)
plt.rcParams['font.family'] = ['DejaVu Sans', fm.FontProperties(fname=cjk).get_name()]
BLOCKS = ['red_block', 'blue_block', 'green_block']
cols = ['frame_index', 'lighting.rect_light'] + [f'object_position.{b}' for b in BLOCKS]
d = pd.concat(pd.read_parquet(f, columns=cols) for f in glob.glob('datasets/fangfang777/toyblocks_nodwell_v3/data/*/*.parquet'))
d = d[d.frame_index == 0]
XE, YE = np.linspace(3.21, 3.60, 13), np.linspace(0.64, 1.05, 13)
IE, TE = np.linspace(2500, 8000, 6), np.linspace(3000, 6500, 6)
def count(col, xe, ye):
    v = np.stack(d[col].values)
    return np.histogram2d(v[:, 0], v[:, 1], bins=[xe, ye])[0]
pos_n = {b: count(f'object_position.{b}', XE, YE) for b in BLOCKS}
light_n = count('lighting.rect_light', IE, TE)
def covered(x, y, n, xe, ye, need):
    if not (xe[0] <= x <= xe[-1] and ye[0] <= y <= ye[-1]): return False
    i = min(np.searchsorted(xe, x, 'right') - 1, len(xe) - 2); j = min(np.searchsorted(ye, y, 'right') - 1, len(ye) - 2)
    return n[i, j] >= need
runs = []
for line in open('outputs/coverage_damp10/new_040000.jsonl').read().splitlines()[1:]:
    r = json.loads(line)
    if r['status'] not in ('succeeded', 'failed'): continue
    p, l = r['factors']['object_position'], r['factors']['lighting']['rect_light']
    pos_ok = all(covered(*p[b][:2], pos_n[b], XE, YE, 3) for b in BLOCKS)
    runs.append(dict(ok=r['status'] == 'succeeded', pos=pos_ok, light=covered(*l, light_n, IE, TE, 5), red=p['red_block'][:2], l=l))
r = pd.DataFrame(runs); r['inside'] = r.pos & r.light
inside, out = r[r.inside], r[~r.inside]
only_l, both, only_p = (r.pos & ~r.light).sum(), (~r.pos & ~r.light).sum(), (~r.pos & r.light).sum()
print(len(r), len(inside), inside.ok.sum(), len(out), out.ok.sum(), only_l, both, only_p)

fig = plt.figure(figsize=(15, 10), dpi=120)
gs = fig.add_gridspec(2, 2, height_ratios=[2.5, 1], hspace=0.3, wspace=0.22)
def dots(ax, xy, mask_ok):
    ax.scatter(*xy[mask_ok].T, s=16, c='#111', edgecolors='white', linewidths=0.5, label='rollout 成功', zorder=3)
    ax.scatter(*xy[~mask_ok].T, s=90, c='#e34948', marker='X', edgecolors='white', linewidths=0.8, label='rollout 失敗', zorder=4)
def heat(ax, xe, ye, n, fs):
    m = ax.pcolormesh(xe, ye, n.T, cmap='Blues', vmin=0, vmax=n.max() * 1.4, edgecolors='white', linewidth=0.5)
    for i in range(n.shape[0]):
        for j in range(n.shape[1]):
            ax.text((xe[i] + xe[i+1]) / 2, ye[j] + (ye[j+1] - ye[j]) * 0.78, int(n[i, j]), ha='center', va='center', fontsize=fs, color='#14365f')
    ax.add_patch(Rectangle((xe[0], ye[0]), xe[-1]-xe[0], ye[-1]-ye[0], fc='none', ec='#222', lw=2))
a = fig.add_subplot(gs[0, 0]); heat(a, XE, YE, pos_n['red_block'], 7.5); dots(a, np.stack(r.red.values), r.ok.values)
a.set_xlim(3.66, 3.14); a.set_ylim(1.11, 0.57); a.set_aspect('equal')
a.set_title('① 位置：12×12 格，每格 ≥3 集才算覆蓋\n（以紅色方塊為例；藍、綠各有一張）', fontsize=13)
a.set_xlabel('x (m)'); a.set_ylabel('y (m)　上方靠近手臂底座')
b = fig.add_subplot(gs[0, 1]); heat(b, IE, TE, light_n, 10); dots(b, np.stack(r.l.values), r.ok.values)
b.set_xscale('log'); b.set_xlim(180, 36000); b.set_ylim(1800, 10500)
b.set_xticks([200, 500, 1000, 2500, 8000, 15000, 30000], ['200', '500', '1000', '2500', '8000', '15000', '30000']); b.minorticks_off()
b.set_title('② 燈光：5×5 格，每格 ≥5 集才算覆蓋', fontsize=13); b.set_xlabel('燈光強度（對數刻度）'); b.set_ylabel('色溫 (K)')
b.text(600, 9300, '黑框外 = 超出訓練範圍\n→ 覆蓋外', ha='center', fontsize=12)
b.legend(loc='lower right', fontsize=10)
c = fig.add_subplot(gs[1, :]); c.axis('off'); c.set_xlim(0, 100); c.set_ylim(0, 10)
def card(x, w, head, body, fc):
    c.add_patch(FancyBboxPatch((x, 0.5), w, 8.5, boxstyle='round,pad=0,rounding_size=1', fc=fc, ec='none'))
    c.text(x + w / 2, 6.8, head, ha='center', va='center', fontsize=13)
    c.text(x + w / 2, 3.0, body, ha='center', va='center', fontsize=13.5, linespacing=1.6)
card(0, 30, '③ 每一集：紅、藍、綠位置＋燈光\n四項都在覆蓋格子裡？', f'共 {len(r)} 集，成功 {r.ok.sum()} 集', '#eeeeee')
card(34, 30, '全部都是 → 覆蓋內', f'{len(inside)} 集\n成功 {inside.ok.sum()}（{inside.ok.mean():.0%}）', '#dcebd5')
card(68, 32, '任一項不是 → 覆蓋外', f'{len(out)} 集，成功 {out.ok.sum()}（{out.ok.mean():.0%}）\n只有燈光 {only_l}｜兩者 {both}｜只有位置 {only_p}', '#f8e0d0')
fig.text(0.5, 0.04, '藍色格子裡的數字 = nodwell_v3 有幾集從這格開始；黑點和叉 = 評估時的起始條件', ha='center', fontsize=11.5, color='#555')
fig.savefig('outputs/report_figs/coverage_how.png', bbox_inches='tight')
