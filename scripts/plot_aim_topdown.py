"""三色積木的瞄準點（俯視示意，x 向右、y 向上，單位 cm）。
原版瞄準點 = 模型原點 + _GRASP_XY_OFFSET（第一版：綠 (-0.5,-1.0)、藍 (-4.0,+1.5)、紅 (0,0)）；
最終瞄準點 = 積木幾何中心（相對原點：綠 (-0.6,+1.55)、藍 (-3.6,0)、紅 (+1.05,0)）。原點在圖中以黑點標示。
積木外形：綠 3.9 cm 方塊（轉 18.5°）；藍橫放圓柱 7.2×3.6 cm；紅三角柱 3.5×7.1 cm（外形與擺向為示意）。不含藍色原版另有的 2.5 cm 後退量。"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import figlang
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Polygon
cjk = sorted([f for f in fm.findSystemFonts() if 'NotoSansCJK' in f] or [f for f in fm.findSystemFonts() if any(k in f for k in ('uming', 'wqy'))])[0]
fm.fontManager.addfont(cjk)
plt.rcParams['font.family'] = ['DejaVu Sans', fm.FontProperties(fname=cjk).get_name()]
def rect(c, w, h, ang):
    a = np.radians(ang); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    return np.array([[-w/2, -h/2], [w/2, -h/2], [w/2, h/2], [-w/2, h/2]]) @ R.T + c
# 名稱, 顏色, 中心(相對原點), 原版瞄準點, (寬, 高, 角度)
OBJ = [('綠色橋形', '#2a9d3f', (-0.6, 1.55), (-0.5, -1.0), (3.9, 3.9, 18.5), 22),
       ('藍色圓柱（橫放）', '#2b78c2', (-3.6, 0.0), (-4.0, 1.5), (7.2, 3.6, 0), 90),
       ('紅色三角柱', '#d64541', (1.05, 0.0), (0.0, 0.0), (3.54, 7.07, 0), 0)]
fig, axes = plt.subplots(1, 3, figsize=(11, 3.6))
for ax, (name, col, c, old, (w, h, ang), wrist) in zip(axes, OBJ):
    c, old = np.array(c), np.array(old)
    ax.add_patch(Polygon(rect(c, w, h, ang), fc=col, ec='#222', lw=1.3, alpha=.9, zorder=2))
    th = np.radians(wrist); d = np.array([np.cos(th), np.sin(th)])       # 原版手腕角度＝兩指合攏方向
    rel = np.radians(wrist - ang); ext = w * abs(np.cos(rel)) + h * abs(np.sin(rel))   # 積木沿合攏方向的寬度
    for sgn in (-1, 1):                                                   # 兩指以瞄準點為中心對稱張開
        ctr = old + sgn * (ext / 2 + 0.3 + 0.4) * d
        ax.add_patch(Polygon(rect(ctr, 0.8, 2.0, wrist), fc='#333', ec='#333', zorder=3))
    ax.plot(0, 0, 's', c='k', ms=5, zorder=4)                                 # 模型原點
    ax.plot(*c, 'o', c='white', mec='k', ms=8, zorder=5)                      # 幾何中心＝最終瞄準點
    ax.plot(*old, 'x', c='#d62728', ms=12, mew=2.8, zorder=5)                 # 原版瞄準點
    ax.annotate('', xy=c, xytext=old, arrowprops=dict(arrowstyle='->', color='#d62728', lw=1.5, ls='--'), zorder=4)
    d = np.linalg.norm(c - old)
    ax.set_title(f'{name}：原版偏離中心 {d:.1f} cm', fontsize=11, color=col, fontweight='bold')
    ax.set_xlim(c[0] - 6.5, c[0] + 6.5); ax.set_ylim(c[1] - 5.8, c[1] + 5.2); ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([])
fig.text(0.5, 0.0, '俯視示意（x 向右、y 向上）。白點：積木中心（最終的瞄準點）；紅叉：原版瞄準點；深色：原版手腕角度下的兩指；黑方塊：模型原點。', ha='center', fontsize=9.5, color='#444')
fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.savefig('report_zh/figures/aim_topdown.png', dpi=170, bbox_inches='tight')
