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
fig, (a, b) = plt.subplots(1, 2, figsize=(10, 2.9), dpi=200, gridspec_kw={'width_ratios': [1, 1.7], 'wspace': 0.02})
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
# (b) 下降階段長度 150 步 ±20%
b.add_patch(Rectangle((120, 0.15), 60, 3.7, fc='#fbe9c8', ec='none'))
for y, n in [(3, 120), (2, 150), (1, 180)]:
    b.add_patch(FancyBboxPatch((0, y - .3), n, .6, boxstyle='round,pad=0,rounding_size=.15', fc=GRAY, ec='none'))
    b.text(n + 3, y, f'{n} 步', va='center', fontsize=9)
b.text(150, 4.0, '隨機範圍 120–180 步（150 × 0.8–1.2）', ha='center', fontsize=9)
b.text(-4, 2, '下降階段', ha='right', va='center', fontsize=9)
b.set_xlim(-40, 215); b.set_ylim(0, 4.4); b.axis('off')
a.set_title('(a) 懸停點偏移（俯視）', fontsize=10, fontweight='bold'); b.set_title('(b) 下降階段長度', fontsize=10, fontweight='bold')
fig.tight_layout(); fig.savefig('report_zh/figures/perturb.png', bbox_inches='tight')
