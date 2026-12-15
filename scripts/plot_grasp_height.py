"""夾取高度示意圖（三色：原版目標 vs 最終目標）。高度與手寬照比例（Franka 手寬約 21 cm）。
積木外形與桌面高度由 Bridge/Cylinder/Triangle.usd 的凸包量得（積木靜止時，桌面相對積木原點的高度）；
手掌目標來自 toy_blocks_collection.py 的 _GRASP_Z_PER_OBJECT。合爪滑動為相同起始位置各跑一集的實測。"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import figlang
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle, Polygon, Circle
from matplotlib.transforms import Affine2D
cjk = sorted([f for f in fm.findSystemFonts() if 'NotoSansCJK' in f] or [f for f in fm.findSystemFonts() if any(k in f for k in ('uming', 'wqy'))])[0]
fm.fontManager.addfont(cjk)
plt.rcParams['font.family'] = ['DejaVu Sans', fm.FontProperties(fname=cjk).get_name()]
PAD = 10.3                         # 指墊在手掌下方
RED, DARK, TABLEC = '#c0392b', '#444', '#d9b98c'
# 名稱, 顏色, 桌面相對原點, 手掌最終目標, 原版/最終 合爪滑動(cm), 形狀
ACT = [10.0, 9.5, 11.3]            # 原版實測停住高度（scripts/probe_original_descent.py，延長下降到 500 步仍停在這裡）
OBJ = [('綠色橋形（高 6.4 cm）', '#2a9d3f', -3.03, 10.9, 2.1, 0.3),
       ('藍色圓柱（橫放，直徑 3.6 cm）', '#2b78c2', -2.05, 9.5, 1.2, 0.4),
       ('紅色三角柱（高 3.5 cm）', '#d64541', 0.0, 11.5, 1.5, 0.2)]

def shape(ax, i, t, col):
    if i == 0:   # 橋形：從夾爪合攏的方向看，是 3.9 cm 寬的實心面（凹槽在前後面，沒有被夾）
        ax.add_patch(Rectangle((-1.95, t), 3.9, 6.4, fc=col, ec='none', zorder=2)); return 1.95
    if i == 1:
        ax.add_patch(Circle((0, t + 1.8), 1.8, fc=col, ec='none', zorder=2)); return 1.8
    ax.add_patch(Rectangle((-1.77, t), 3.54, 3.54, fc=col, ec='none', zorder=2)); return 1.77  # 三角柱厚 3.54 cm：夾兩個三角形端面

BODY = 6.6                         # 手本體（panda_hand）高度；手掌目標高度是它最上緣的控制點
def hand(ax, h, half, color=DARK, ghost=False, tilt=0, dx=0):
    kw = dict(fc='none', ec=color, ls='--', lw=1.6) if ghost else dict(fc=color, ec=color)
    tr = Affine2D().rotate_deg_around(dx, h, tilt) + ax.transData
    w = 21.0                                                                     # Franka 手寬約 21 cm（照比例）
    ax.add_patch(Rectangle((dx - w / 2, h - BODY), w, BODY, transform=tr, zorder=3, **kw))       # 手本體
    for x in (-half - 1.0, half):                                                                # 兩根手指，指墊中心在 h-10.3
        ax.add_patch(Rectangle((dx + x, h - PAD - 0.9), 1.0, PAD + 0.9 - BODY, transform=tr, zorder=3, **kw))

fig, axes = plt.subplots(2, 3, figsize=(15, 7.8), dpi=130, sharey=True)
for i, (name, col, t, tgt, s0, s1) in enumerate(OBJ):
    for r in (0, 1):
        ax = axes[r, i]
        ax.add_patch(Rectangle((-14, -11), 28, t + 11, fc=TABLEC, ec='none'))
        half = shape(ax, i, t, col)
        ax.axhline(0, color='#888', lw=0.8, ls=':')
        ax.set_xlim(-14, 14); ax.set_ylim(-11, 17); ax.set_aspect('equal'); ax.set_xticks([])
        for s in ('top', 'right', 'bottom'): ax.spines[s].set_visible(False)
        ax.text(-13.6, t - 1.2, '桌面', fontsize=10)
        if r == 0:
            ax.set_title(name, fontsize=12, color=col, fontweight='bold')
            ax.add_patch(Rectangle((-13.8, 0), 27.6, 2, fc=RED, alpha=0.18, ec='none'))
            hand(ax, 1.0, half, RED, ghost=True)           # 程式要求的位置（到不了）
            hand(ax, ACT[i], half, DARK, tilt=2, dx=1.0)   # 實際：停住，傾斜約 2°
            ax.plot(0, 1.0, 'o', c='#f1c40f', mec=RED, ms=9, zorder=6)                          # 要求的 panda_hand
            ax.annotate('要求的 panda_hand\n（0–2 cm）', xy=(0, 1.0), xytext=(-13.5, 3.0), fontsize=8.5, color=RED, ha='left', bbox=dict(fc='white', ec=RED, lw=0.8, pad=2), zorder=8, arrowprops=dict(arrowstyle='->', lw=1, color=RED))
            ax.plot(1.0, ACT[i], 'o', c='#f1c40f', mec='k', ms=9, zorder=6)                       # 實際 panda_hand
            ax.annotate(f'實際的 panda_hand\n（約 {ACT[i]} cm）', xy=(1.0, ACT[i]), xytext=(6, 14.2), fontsize=8.5, ha='left', arrowprops=dict(arrowstyle='->', lw=1))
        else:
            hand(ax, tgt, half)
            ax.plot(0, tgt, 'o', c='#f1c40f', mec='k', ms=9, zorder=6)                       # panda_hand 控制點
            ax.annotate('panda_hand\n（控制點）', xy=(0, tgt), xytext=(5, tgt + 3.2), fontsize=9, ha='left', arrowprops=dict(arrowstyle='->', lw=1))
            ax.plot(0, tgt - PAD, 'o', c='#f1c40f', mec='k', ms=6, zorder=6); ax.text(0.9, tgt - PAD - 1.6, '指墊中心', fontsize=8, ha='left')
            pad = tgt - PAD - t
            if pad > 2: ax.annotate('', xy=(12.2, t), xytext=(12.2, tgt - PAD), arrowprops=dict(arrowstyle='<->', lw=1)); (ax.text(12.4, (t + tgt - PAD) / 2, f'{pad:.1f} cm', fontsize=9, ha='left', va='center') if pad > 2 else None)
            ax.annotate('', xy=(-12.8, 0), xytext=(-12.8, tgt), arrowprops=dict(arrowstyle='<->', lw=1)); ax.text(-12.2, tgt / 2, f'{tgt} cm', fontsize=9, rotation=90, ha='left', va='center')
axes[0, 0].set_ylabel('原版\n高度：相對積木原點 (cm)', fontsize=11)
axes[1, 0].set_ylabel('最終\n高度：相對積木原點 (cm)', fontsize=11)
fig.tight_layout(rect=(0, 0.02, 1, 1)); fig.savefig('report_zh/figures/grasp_height.png', bbox_inches='tight')
