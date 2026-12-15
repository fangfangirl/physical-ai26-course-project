"""箱內落點和成功判定範圍（俯視，照實際數值）。原版數值取自 upstream/main 的 toy_blocks_collection.py。"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import figlang
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import figlang
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle
cjk = [f for f in fm.findSystemFonts() if any(k in f for k in ('uming', 'CJK', 'wqy'))][0]
fm.fontManager.addfont(cjk)
plt.rcParams['font.family'] = ['DejaVu Sans', fm.FontProperties(fname=cjk).get_name()]
RED, GREEN = '#c0392b', '#2b8a3e'
COL = {'綠': '#2a9d3f', '藍': '#2a78d6', '紅': '#d9443c'}
ORIG = {'綠': (-5, 4), '藍': (2, 0), '紅': (3, 4)}     # 世界座標 (x, y) cm，相對箱子
NEW = {'綠': (-5, 0), '藍': (2, -4), '紅': (3, 8)}
fig, (b, c) = plt.subplots(1, 2, figsize=(10, 4.6), dpi=130)

def box(ax, title):  # 橫軸 = 世界 y（箱子長邊），縱軸 = 世界 x
    ax.add_patch(Rectangle((-15.25, -10.32), 29.57, 20.91, fc='#efe6da', ec='#555', lw=2.5))
    ax.set_xlim(-17, 17); ax.set_ylim(-17, 17); ax.set_aspect('equal'); ax.set_title(title, fontsize=13)
    ax.set_xticks([-10, 0, 10]); ax.set_yticks([-10, 0, 10]); ax.set_xlabel('箱子長邊方向 (cm)', fontsize=10)

box(b, '(a) 箱內落點（俯視）')
for n in ORIG:
    (x0, y0), (x1, y1) = ORIG[n], NEW[n]
    b.scatter(y0, x0, s=260, facecolors='none', edgecolors=COL[n], lw=2, ls='--')
    b.scatter(y1, x1, s=260, c=COL[n]); b.text(y1, x1, n, color='white', ha='center', va='center', fontsize=8 if figlang.EN else 11)
b.text(0, 13.5, '虛線圈 = 原版，實心 = 最終\n紅、藍落點距離 4.1 → 12.0 cm', ha='center', fontsize=10.5)

box(c, '(b) 成功判定範圍（俯視）')
c.add_patch(Rectangle((-12, -12), 24, 24, fc='none', ec=RED, lw=2, ls='--'))
c.add_patch(Rectangle((-14.25, -9.32), 27.57, 18.91, fc=GREEN, alpha=0.25, ec=GREEN, lw=2))
c.text(0, 13.5, '紅虛線 = 原版（超出箱壁）', color=RED, ha='center', fontsize=10.5)
c.text(0, -14.5, '綠色 = 任務評分條件', color=GREEN, ha='center', fontsize=10.5)
c.text(0, 0, '灰框 = 收納箱外緣', color='#555', ha='center', fontsize=10)
fig.tight_layout(); fig.savefig('outputs/report_figs/place_success.png', bbox_inches='tight')
