"""桌面俯視圖：課程收集預設、公開評估、最終收集範圍（照實際座標，公尺）。
桌子半徑量自 table_0000.usd；起點取自 upstream 的 env cfg、eval/toy_blocks_collection_eval.py。"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import figlang
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import figlang
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle, Circle, Patch
from matplotlib.lines import Line2D
cjk = [f for f in fm.findSystemFonts() if any(k in f for k in ('uming', 'CJK', 'wqy'))][0]
fm.fontManager.addfont(cjk)
plt.rcParams['font.family'] = ['DejaVu Sans', fm.FontProperties(fname=cjk).get_name()]
COL = {'綠': '#2a9d3f', '藍': '#2a78d6', '紅': '#d9443c'}
COURSE = {'綠': (3.25, 0.95), '藍': (3.40, 0.80), '紅': (3.50, 0.90)}   # ±5 cm
PUBLIC = {'綠': (3.45, 0.82), '藍': (3.33, 0.82), '紅': (3.39, 0.72)}   # ±3 cm
from matplotlib.patches import ConnectionPatch
fig, (a, b) = plt.subplots(1, 2, figsize=(14, 6.4), dpi=130, gridspec_kw=dict(width_ratios=[1.15, 1]))
def common(ax):
    ax.add_patch(Circle((3.3, 1.1), 0.616, fc='#ead7b7', ec='#8a6d45', lw=2))
    ax.add_patch(Rectangle((3.21, 0.64), 0.39, 0.41, fc='#bfe0b4', ec='#1d5c2a', lw=2.5, alpha=0.75))
    for n, (x, y) in COURSE.items():
        ax.add_patch(Rectangle((x - .05, y - .05), .10, .10, fc='none', ec=COL[n], ls='--', lw=2.2))
    for n, (x, y) in PUBLIC.items():
        ax.add_patch(Rectangle((x - .03, y - .03), .06, .06, fc=COL[n], ec='#222', lw=1, zorder=3))
    ax.add_patch(Rectangle((2.897, 0.648), 0.209, 0.296, fc='#b9b4ad', ec='#444', lw=2))
    ax.set_aspect('equal'); ax.set_xlabel('x (m)　→ 往收納箱', fontsize=11); ax.set_ylabel('y (m)　↓ 離手臂底座越遠', fontsize=11); ax.tick_params(labelsize=10)
# 左：靠手臂的那半張桌子
common(a)
a.text(3.0, 0.80, '收納箱', ha='center', va='center', fontsize=12)
a.add_patch(Circle((3.3, 0.35), 0.05, fc='#666')); a.text(3.3, 0.275, '手臂底座', ha='center', fontsize=11)
a.text(3.3, 1.16, '圓桌直徑約 123 cm（只畫靠手臂的一半）', ha='center', fontsize=11)
a.add_patch(Rectangle((3.17, 0.59), 0.48, 0.51, fc='none', ec='#c0392b', lw=1.5))
a.set_xlim(3.97, 2.63); a.set_ylim(1.21, 0.24)
a.set_title('(a) 桌面', fontsize=13)
# 右：收集範圍放大
common(b)
for k in range(1, 12):
    b.plot([3.21 + k * 0.39 / 12] * 2, [0.64, 1.05], color='#7aa87f', lw=0.6, zorder=1)
    b.plot([3.21, 3.60], [0.64 + k * 0.41 / 12] * 2, color='#7aa87f', lw=0.6, zorder=1)
for n, (x, y) in PUBLIC.items():
    b.text(x, y, n, color='white', ha='center', va='center', fontsize=11, fontweight='bold', zorder=4)
    b.text(x, y + .048, f'({x:.2f}, {y:.2f})', color='#222', ha='center', va='top', fontsize=9.5, zorder=5, bbox=dict(fc='white', ec='none', alpha=.85, pad=1.2))
b.set_xlim(3.65, 3.17); b.set_ylim(1.10, 0.59)
b.text(3.405, 0.615, 'y 下限 0.64：手肘會碰到後方窗戶', ha='center', fontsize=10.5, bbox=dict(fc='white', ec='none', alpha=.8, pad=1.5))
b.text(3.405, 1.082, 'y 上限 1.05：1.15 部分到不了', ha='center', fontsize=10.5, bbox=dict(fc='white', ec='none', alpha=.8, pad=1.5))
b.text(3.19, 0.845, 'x 下限 3.21：手會被收納箱擋住', rotation=90, ha='center', va='center', fontsize=10.5, bbox=dict(fc='white', ec='none', alpha=.8, pad=1.5))
b.text(3.627, 0.845, 'x 上限 3.60：3.76 在桌邊失敗', rotation=90, ha='center', va='center', fontsize=10.5, bbox=dict(fc='white', ec='none', alpha=.8, pad=1.5))
b.set_title('(b) 收集範圍放大：39×41 cm，12×12 格（每格約 3.3 cm）', fontsize=13)
for y in (0.59, 1.10):
    fig.add_artist(ConnectionPatch((3.17, y), (3.65, y), 'data', 'data', axesA=a, axesB=b, color='#c0392b', lw=0.8, alpha=0.6))
fig.legend(handles=[Patch(fc='#bfe0b4', ec='#1d5c2a', lw=2, label='最終收集範圍（三色共用）'),
                    Line2D([], [], color='#555', ls='--', lw=2, label='課程收集預設（各色 ±5 cm）'),
                    Patch(fc='#888', ec='#222', label='公開評估起點（各色 ±3 cm）')], loc='lower center', ncol=3, fontsize=11.5, frameon=False)
fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.savefig('outputs/report_figs/ranges_table.png', bbox_inches='tight')
