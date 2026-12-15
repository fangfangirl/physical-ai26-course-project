"""搬運高度示意：夾起後手垂直抬 13 cm，積木底部離收納箱邊緣與桌上其他積木多遠。高度相對桌面，手照比例。"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import figlang
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle, Circle
cjk = sorted([f for f in fm.findSystemFonts() if 'NotoSansCJK' in f])[0]
fm.fontManager.addfont(cjk); plt.rcParams['font.family'] = ['DejaVu Sans', fm.FontProperties(fname=cjk).get_name()]
LIFT, BOX, PAD, BODY, W = 13.0, 10.9, 10.3, 6.6, 21.0
TABLEC, DARK = '#d9b98c', '#444'
# 名稱, 色, 手掌高(離桌面), 積木高, 桌上其他積木(色,高)
OBJ = [('搬綠色橋形', '#2a9d3f', 10.9 + 3.03, 6.4, ('#2b78c2', 3.6)),
       ('搬藍色圓柱', '#2b78c2', 9.5 + 2.05, 3.6, ('#2a9d3f', 6.4)),
       ('搬紅色三角柱', '#d64541', 11.5, 3.54, ('#2a9d3f', 6.4))]
fig, axes = plt.subplots(1, 3, figsize=(15, 5.6), dpi=130, sharey=True)
for ax, (name, col, hand0, bh, (oc, oh)) in zip(axes, OBJ):
    ax.add_patch(Rectangle((-16, -4), 32, 4, fc=TABLEC, ec='none'))
    ax.add_patch(Rectangle((5, 0), 1.5, BOX, fc='#999', ec='none')); ax.add_patch(Rectangle((5, 0), 11, 0.3, fc='#999'))   # 收納箱邊
    ax.text(11, 5, '收納箱\n邊緣高 10.9 cm', ha='center', fontsize=9, color='#555')
    ax.add_patch(Rectangle((-15, 0), 3.9, oh, fc=oc, ec='none')); ax.text(-13.05, oh + 0.5, f'桌上其他積木\n{oh} cm', ha='center', fontsize=8.5, color='#555')
    h = hand0 + LIFT                                             # 抬起後手掌高度
    ax.add_patch(Rectangle((-W / 2 - 3, h - BODY), W, BODY, fc=DARK, ec='none', zorder=3))
    for x in (-5.8, -1.2): ax.add_patch(Rectangle((x, h - PAD - 0.9), 1.0, PAD + 0.9 - BODY, fc=DARK, ec='none', zorder=3))
    ax.add_patch(Rectangle((-3 - 1.8, LIFT), 3.6, bh, fc=col, ec='none', zorder=4))     # 積木底部原本貼桌面 → 抬起後在 13 cm
    ax.add_patch(Rectangle((-3 - 1.8, 0), 3.6, bh, fc='none', ec=col, ls='--', lw=1))   # 原位
    ax.annotate('', xy=(-7.3, LIFT), xytext=(-7.3, 0), arrowprops=dict(arrowstyle='<->', lw=1)); ax.text(-7.3, -2.8, f'抬 {LIFT:.0f} cm', ha='center', va='center', fontsize=9)
    ax.axhline(LIFT, color='#c0392b', lw=0.9, ls=':'); ax.text(15.8, LIFT + 0.4, '抬起後積木底部', ha='right', fontsize=8.5, color='#c0392b')
    ax.annotate('', xy=(5.75, BOX), xytext=(5.75, LIFT), arrowprops=dict(arrowstyle='<->', lw=1, color='#c0392b'))
    ax.text(7, (BOX + LIFT) / 2, f'{LIFT - BOX:.1f} cm', fontsize=9, color='#c0392b', va='center')
    ax.annotate('', xy=(-10.6, oh), xytext=(-10.6, LIFT), arrowprops=dict(arrowstyle='<->', lw=1, color='#c0392b'))
    ax.text(-10.2, (oh + LIFT) / 2 + 1.5, f'{LIFT - oh:.1f} cm', fontsize=9, color='#c0392b', va='center')
    ax.set_title(name, color=col, fontweight='bold', fontsize=12)
    ax.set_xlim(-16, 16); ax.set_ylim(-4, 31); ax.set_aspect('equal'); ax.set_xticks([])
    for s in ('top', 'right', 'bottom'): ax.spines[s].set_visible(False)
axes[0].set_ylabel('離桌面高度 (cm)')
fig.tight_layout(); fig.savefig('report_zh/figures/carry_clearance.png', bbox_inches='tight')
