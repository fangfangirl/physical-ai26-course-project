"""2.4.3 示意：懸停點隨機偏移 ±3 cm 與下降階段長度隨機 ±20%。用法: python scripts/plot_perturb.py（FIG_LANG=en 輸出英文版）"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import figlang
import random
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle, FancyBboxPatch
cjk = sorted([f for f in fm.findSystemFonts() if 'NotoSansCJK' in f])[0]
fm.fontManager.addfont(cjk); plt.rcParams['font.family'] = ['DejaVu Sans', fm.FontProperties(fname=cjk).get_name()]
GRAY, GRN, RED = '#66748b', '#2a9d3f', '#c0392b'
fig = plt.figure(figsize=(10, 2.9), dpi=200); a = fig.add_axes([0.0, 0, 0.3, 0.9]); b = fig.add_axes([0.37, 0.16, 0.6, 0.68])
# (a) 俯視：懸停點落在積木中心 ±3 cm 的方形內，下降時回到中心
random.seed(3)
a.add_patch(Rectangle((-3, -3), 6, 6, fc='#eef3fb', ec=GRAY, ls='--', lw=1))
a.add_patch(Rectangle((-1.8, -1.8), 3.6, 3.6, fc=GRN, ec='none', zorder=2))
for _ in range(6):
    x, y = random.uniform(-3, 3), random.uniform(-3, 3)
    a.annotate('', xy=(0, 0), xytext=(x, y), arrowprops=dict(arrowstyle='->', color=RED, lw=1, shrinkA=2, shrinkB=0), zorder=3)
    a.plot(x, y, 'o', c=RED, ms=5, zorder=4)
a.plot(0, 0, 'o', c='white', ms=4, zorder=5); a.text(1.7, -1.55, '積木', ha='right', fontsize=8, color='white', zorder=6)
a.text(0, -3.9, '懸停點隨機落在 ±3 cm 內', ha='center', fontsize=9); a.text(0, 3.5, '下降時修正回積木正上方', ha='center', fontsize=9, color=RED)
a.set_xlim(-4.2, 4.2); a.set_ylim(-4.6, 4.4); a.set_aspect('equal'); a.axis('off')
# (b) 下降階段長度 150 步 ±20%：目標高度在 (步數-31) 步內由 30 cm 線性降到 10.9 cm（綠色），步數越多下降越慢
Z0, Z1 = 30.0, 10.9
for row, (n, c) in enumerate([(120, '#d98a1f'), (150, GRAY), (180, '#2b78c2')]):
    k = n - 31
    b.plot([0, k, 180], [Z0, Z1, Z1], c=c, lw=2)
    b.text(105, 28 - 2.8 * row, f'{n} 步：每步降 {(Z0 - Z1) / k:.2f} cm', va='center', fontsize=9, color=c)
b.set_xlim(0, 190); b.set_ylim(8, 32); b.set_xlabel('下降階段內的步數', fontsize=9); b.set_ylabel('手的目標高度 (cm)', fontsize=9)
for sp in ('top', 'right'): b.spines[sp].set_visible(False)
b.tick_params(labelsize=8)
fig.text(0.15, 0.96, '(a) 懸停點偏移（俯視）', ha='center', fontsize=10, fontweight='bold'); fig.text(0.67, 0.96, '(b) 下降階段長度隨機 120–180 步', ha='center', fontsize=10, fontweight='bold')
fig.savefig('report_zh/figures/perturb.png', bbox_inches='tight')
