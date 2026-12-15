"""綠色橋形夾取俯視示意圖：原版 22°／曾用 90°／最終 18.5°。
數值來自 toy_blocks_collection.py：橋形在 USD 中轉 18.5°；幾何中心相對原點 (-0.6,+1.55) cm；
原版瞄準點 = 原點 + (-0.5,-1.0) cm（第一版 _GRASP_XY_OFFSET），最終 = 原點 + (-0.6,+1.55)（即中心）。
手腕 yaw 角 = 兩指合攏方向相對世界 x 軸的角度。圖為示意（俯視，x 向右、y 向上，單位 cm）。"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import figlang
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Polygon
cjk = sorted([f for f in fm.findSystemFonts() if 'NotoSansCJK' in f] or [f for f in fm.findSystemFonts() if any(k in f for k in ('uming', 'wqy'))])[0]
fm.fontManager.addfont(cjk)
plt.rcParams['font.family'] = ['DejaVu Sans', fm.FontProperties(fname=cjk).get_name()]
YAW_B, S = np.radians(18.5), 3.9            # 積木轉角、邊長
C = np.array([-0.6, 1.55])                  # 積木中心（相對原點）
PAD_W, PAD_T = 2.0, 0.8                     # 指墊寬（沿面）、厚

def rect(cx, cy, w, h, ang):
    c, s = np.cos(ang), np.sin(ang); R = np.array([[c, -s], [s, c]])
    pts = np.array([[-w/2, -h/2], [w/2, -h/2], [w/2, h/2], [-w/2, h/2]]) @ R.T
    return pts + [cx, cy]

cases = [('① 原版：手腕 22°', 22, (-0.5, -1.0), '瞄準點偏離中心 2.6 cm\n指墊落在積木邊緣', '#c0392b'),
         ('② 曾用：手腕 90°', 90, (-0.5, -1.0), '瞄準點偏離中心，指墊夾在角上\n積木被夾歪', '#c0392b'),
         ('③ 最終：手腕 18.5°', 18.5, tuple(C), '瞄準中心，兩指平貼兩個相對的面', '#1e7a34')]
fig, axes = plt.subplots(1, 3, figsize=(11, 3.2))
for ax, (title, wrist, aim, note, col) in zip(axes, cases):
    ax.add_patch(Polygon(rect(*C, S, S, YAW_B), fc='#2a9d3f', ec='#145a22', lw=1.5, zorder=2))
    a = np.radians(wrist); d = np.array([np.cos(a), np.sin(a)])      # 合攏方向
    n = np.array([np.cos(YAW_B), np.sin(YAW_B)]); m = np.array([-n[1], n[0]])   # 積木的兩個面法向
    ts = [t for t in np.linspace(-6, 6, 2401) if abs((np.array(aim) + t * d - C) @ n) <= S / 2 and abs((np.array(aim) + t * d - C) @ m) <= S / 2]
    lo, hi = (min(ts), max(ts)) if ts else (-0.6, 0.6)               # 合爪線穿過積木的範圍；沒穿過就是夾空
    for t, sgn in ((lo, -1), (hi, 1)):
        ctr = np.array(aim) + (t + sgn * PAD_T / 2) * d
        ax.add_patch(Polygon(rect(*ctr, PAD_T, PAD_W, a), fc='#333', ec='#333', zorder=3))
    ax.plot(*C, 'o', c='white', ms=7, mec='k', zorder=4)
    ax.plot(*aim, 'x', c='#d62728', ms=11, mew=2.5, zorder=4)
    ax.set_xlim(-5.5, 4.5); ax.set_ylim(-3.2, 4.8); ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(title, fontsize=12, color=col, fontweight='bold'); ax.set_xlabel(note, fontsize=10, color=col)
fig.text(0.5, 0.0, '俯視示意（x 向右、y 向上）。綠：積木（轉 18.5°）；白點：積木中心；紅叉：程式的瞄準點；深色：兩根手指的指墊。', ha='center', fontsize=9.5, color='#444')
fig.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig('report_zh/figures/green_grasp_topdown.png', dpi=170, bbox_inches='tight')
