"""報告用：固定步數 vs 依狀態切換的示意圖。用法: python scripts/plot_ctrl_schematic.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import figlang
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
matplotlib.rcParams['font.sans-serif'] = ['Noto Sans CJK JP']
GRAY, ORG, GRN = '#66748b', '#f5b95a', '#4caf6a'
fig, a = plt.subplots(figsize=(6.4, 3.0)); a.axis('off'); a.set_xlim(0, 20); a.set_ylim(0, 10)
def bar(x, w, y, c, t=''):
    a.add_patch(FancyBboxPatch((x, y), w, 1.5, boxstyle='round,pad=0,rounding_size=.15', fc=c, ec='none'))
    a.text(x + w / 2, y + .75, t, ha='center', va='center', color='white' if c != ORG else '#333', fontsize=10)
a.text(0, 9.6, '固定步數', fontsize=10, fontweight='bold', va='center')
bar(0, 6, 7.2, GRAY, '移動'); bar(6, 7, 7.2, ORG, '等待'); bar(13, 4.5, 7.2, GRAY, '下降')
for x, t in [(6, '已到達目標'), (13, '固定步數結束')]:
    a.plot([x, x], [6.9, 6.1], ls=':', c='#555', lw=1); a.text(x, 5.6, t, ha='center', va='center', fontsize=8.5)
a.plot([0, 20], [4.7, 4.7], c='#ddd', lw=1)
a.text(0, 4.1, '依狀態切換', fontsize=10, fontweight='bold', va='center')
bar(0, 6, 1.9, GRAY, '移動'); bar(6, 1.5, 1.9, GRN); bar(7.5, 4.5, 1.9, GRAY, '下降')
a.text(6.75, 1.4, '穩定後即切換（連續 5–15 步）', ha='left', va='center', fontsize=8.5, color=GRN)
a.annotate('', (19.6, .5), (0, .5), arrowprops=dict(arrowstyle='->', color='#888', lw=1.2)); a.text(19.6, .95, '時間', ha='right', fontsize=8, color='#555')
fig.savefig('report_zh/figures/ctrl_schematic.png', dpi=200, bbox_inches='tight')
