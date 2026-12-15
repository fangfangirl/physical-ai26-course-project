"""自訂評估情境的位置和燈光範圍圖（數值照 eval/toy_blocks_scenarios_eval.py 的 SCENARIOS）。情境跑完後重跑可更新數字。"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import figlang
import glob
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import figlang
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, pandas as pd
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle
cjk = [f for f in fm.findSystemFonts() if any(k in f for k in ('uming', 'CJK', 'wqy'))][0]
fm.fontManager.addfont(cjk)
plt.rcParams['font.family'] = ['DejaVu Sans', fm.FontProperties(fname=cjk).get_name()]  # 英數字用 DejaVu，中文自動退到 CJK
def res(s):
    k = n = 0
    for f in glob.glob(f'outputs/eval_damp10/new_040000__{s}__te__seed*/videos/analysis.csv'):
        g = pd.read_csv(f).groupby('episode').status.first(); k += int((g == 'succeeded').sum()); n += len(g)
    return f'{k}/{n}'
col = {'blue_block': '#2a78d6', 'red_block': '#d9443c', 'green_block': '#1f9d46'}; zh = {'blue_block': '藍', 'red_block': '紅', 'green_block': '綠'}
pub = pd.concat([pd.read_csv(f) for f in glob.glob('outputs/eval_damp10/new_040000__public__te__*/videos/analysis.csv')])
fig, (a, b) = plt.subplots(1, 2, figsize=(15, 7), dpi=120, gridspec_kw=dict(width_ratios=[1, 1.35]))
a.add_patch(Rectangle((3.21, 0.64), 0.39, 0.41, fc='#eef3e8', ec='#333', lw=2))
for n, g in pub.groupby('object'):
    cx = (g.start_x.min() + g.start_x.max()) / 2; cy = (g.start_y.min() + g.start_y.max()) / 2
    a.add_patch(Rectangle((cx - 0.03, cy - 0.03), 0.06, 0.06, fc=col[n], alpha=0.55, ec=col[n]))
    a.add_patch(Rectangle((cx - 0.12, cy - 0.12), 0.24, 0.24, fc='none', ec=col[n], ls='--', lw=1.6))
    a.text(cx, cy, zh[n], ha='center', va='center', color='white', fontsize=13)
a.set_xlim(3.66, 3.14); a.set_ylim(1.12, 0.53); a.set_aspect('equal'); a.set_xticks([]); a.set_yticks([])
a.text(3.40, 0.555, '手臂底座（上方）', ha='center', fontsize=11); a.text(3.165, 0.85, '收納箱（右側）', rotation=90, va='center', fontsize=11)
a.set_title('位置情境（俯視）', fontsize=15)
a.text(3.65, 1.135, f'實心小框：公開評估 ±3 cm\n虛線框：較寬位置 ±12 cm　{res("wide_pos")}\n黑框綠底：整個桌面（= 訓練範圍 39×41 cm）　{res("full_space")}\n'
       f'另有只改間距的兩組（圖上不畫）：\n近距離 8-10 cm　{res("near_8_10")}　　遠距離 10 cm 以上　{res("far_10")}', va='top', fontsize=11 if figlang.EN else 12, linespacing=1.9 if figlang.EN else 1.6)
def box(x1, x2, y1, y2, c, text, ty=None, ls='-'):
    b.add_patch(Rectangle((x1, y1), x2 - x1, y2 - y1, fc=c, alpha=0.3, ec=c, lw=1.8, ls=ls))
    b.text((x1 * x2) ** 0.5, ty or (y1 + y2) / 2, text, ha='center', va='center', fontsize=9 if figlang.EN else 11.5)
b.set_xscale('log'); b.set_xlim(150, 40000); b.set_ylim(1300, 10800)
box(2500, 8000, 3000, 6500, '#1f9d46', '訓練資料\n= 公開評估\n\n強度 2500-8000\n色溫 3000-6500 K', 5200)
box(2500, 8000, 2000, 2500, '#eb6834', f'暖色　{res("ct_warm_ood")}')
box(2500, 8000, 8000, 10000, '#2a78d6', f'冷色　{res("ct_cool_ood")}')
box(1000, 2500, 3000, 6500, '#666666', f'偏暗\n{res("dark_ood")}')
box(200, 800, 3000, 6500, '#222222', f'極暗\n{res("ext_dark")}')
box(8000, 12000, 3000, 6500, '#eda100', f'偏亮\n{res("bright_ood")}')
box(15000, 30000, 3000, 6500, '#d9443c', f'超亮\n{res("ext_bright")}')
box(1500, 2500, 2000, 3000, '#4a3aa7', '', ls='--')
b.text(1900, 1650, f'困難組合（紫框燈光 + 較寬位置）　{res("hard_combo")}', ha='center', fontsize=11.5)
b.plot([2500, 8000], [3000, 3000], color='#c0392b', lw=3); b.text(4470, 3300, f'固定 3000 K　{res("ct_3000")}', ha='center', fontsize=11)
b.set_xticks([200, 500, 1000, 2500, 8000, 15000, 30000], ['200', '500', '1000', '2500', '8000', '15000', '30000']); b.minorticks_off()
b.set_xlabel('燈光強度（對數刻度）', fontsize=12); b.set_ylabel('色溫 K（小 = 偏黃，大 = 偏藍）', fontsize=12); b.set_title('燈光情境', fontsize=15)
fig.text(0.5, -0.07 if figlang.EN else -0.02, '數字為改進後模型的成功 / 集數（temporal ensemble、阻尼 10）。這些情境是我們自己定義的，不是課程評分條件。', ha='center', fontsize=12, color='#555')
fig.tight_layout(); fig.savefig('outputs/report_figs/scenario_ranges.png', bbox_inches='tight')
