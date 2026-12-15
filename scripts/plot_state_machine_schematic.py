"""報告圖 2：原版 state machine 六個階段（側視示意，畫法同抬起路線示意圖）。用法: python scripts/plot_state_machine_schematic.py"""
import os, matplotlib; matplotlib.use('Agg')
EN = os.environ.get('FIG_LANG') == 'en'   # FIG_LANG=en → 英文圖，輸出到 report_en/figures
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle, Circle
cjk = [f for f in fm.findSystemFonts() if any(k in f for k in ('uming', 'CJK', 'wqy'))][0]
fm.fontManager.addfont(cjk)
plt.rcParams['font.family'] = ['DejaVu Sans', fm.FontProperties(fname=cjk).get_name()]
GREEN, GRAY = '#2b8a3e', '#444444'
fig, a = plt.subplots(figsize=(11, 5.6), dpi=140)

a.axhspan(-3, 0, color='#d9b98c')
a.add_patch(Rectangle((1, 0), 2, 3.5, fc='#2a9d3f'))              # 要夾的積木
a.add_patch(Rectangle((4.2, 0), 2, 3.5, fc='#888'))               # 旁邊的積木
a.add_patch(Rectangle((14, 0), 7, 6, fc='none', ec='#555', lw=2))  # 收納箱
a.add_patch(Rectangle((16.5, 0), 2, 3.5, fc='#2a9d3f', alpha=.35, ec='#2a9d3f', ls='--'))  # 放進箱子後的位置
a.text(2, -2.3, 'Block' if EN else '積木', ha='center', fontsize=10); a.text(17.5, -2.3, 'Storage box' if EN else '收納箱', ha='center', fontsize=10)

def gripper(x, y, gap, alpha=1):  # 手腕在 (x, y)，兩根手指向下
    a.add_patch(Circle((x, y), .35, fc=GRAY, ec=GRAY, alpha=alpha, zorder=6))
    for s in (-1, 1):
        a.plot([x, x + s * gap / 2, x + s * gap / 2], [y, y - .5, y - 2.4], color=GRAY, lw=3, alpha=alpha, solid_capstyle='round', zorder=6)

def arrow(p, q, **k): a.annotate('', xy=q, xytext=p, arrowprops=dict(arrowstyle='->', color=GREEN, lw=2.2, **k), zorder=4)
def num(x, y, n):
    a.add_patch(Circle((x, y), .75, fc='white', ec=GREEN, lw=2, zorder=7)); a.text(x, y, n, color=GREEN, ha='center', va='center', fontsize=12, fontweight='bold', zorder=8)

HOV, LOW, BOXH, REL = 12, 5.2, 12, 8.0
arrow((-1.6, HOV), (1.7, HOV)); gripper(2, HOV, 2.6)                       # 1 移到積木上方
arrow((1.3, HOV - .2), (1.3, LOW + .4)); arrow((2.7, LOW + .4), (2.7, HOV - .2), ls='--')   # 2 下降、4 抬起
gripper(2, LOW, 2.6, .25)                                                   # 3 夾爪在抓取位置，合爪
gripper(2, LOW, 1.9)
arrow((3.0, HOV + .5), (17.2, HOV + .5))                                    # 5 移到收納箱上方
arrow((17.5, HOV), (17.5, REL + .4)); gripper(17.5, REL, 2.6)               # 6 下降並釋放
num(-0.6, HOV + 1.5, '1'); num(0.1, 8.6, '2'); num(-0.5, LOW - 1.2, '3'); num(3.9, 8.6, '4'); num(10, HOV + 1.7, '5'); num(19.3, 9.5, '6')

rows = ([('1 Move above block', '250 steps (4.2 s)'), ('2 Descend to grasp', '100 steps (1.7 s)'), ('3 Close gripper', '30 steps (0.5 s)'),
         ('4 Lift block', '100 steps (1.7 s)'), ('5 Move above box', '250 steps (4.2 s)'), ('6 Lower and release', '50+30 steps (1.3 s)')] if EN else
        [('1 移動至積木上方', '250 步（4.2 秒）'), ('2 下降至抓取位置', '100 步（1.7 秒）'), ('3 閉合夾爪', '30 步（0.5 秒）'),
         ('4 抬起積木', '100 步（1.7 秒）'), ('5 移動至收納盒', '250 步（4.2 秒）'), ('6 下降並釋放積木', '50＋30 步（1.3 秒）')])
for i, (t, s) in enumerate(rows):
    x, y = -2.3 + (i // 2) * (10.4 if EN else 9.0), 18.2 - (i % 2) * 1.9
    a.text(x, y, t, fontsize=10 if EN else 10.5, color=GREEN, fontweight='bold', va='center'); a.text(x, y - .95, s, fontsize=9.5, color='#555', va='center')
a.text(10.5, -4.7, 'Each of the three blocks repeats steps 1–6; schematic only, not to scale' if EN else '三顆積木各重複一輪 1–6；示意圖僅表示動作順序，比例不是實際尺寸', ha='center', fontsize=10, color='#555')
a.set_xlim(-2.5, 23); a.set_ylim(-5.4, 19.3); a.set_aspect('equal'); a.axis('off')
fig.savefig(('report_en' if EN else 'report_zh') + '/figures/state_machine.png', bbox_inches='tight')
