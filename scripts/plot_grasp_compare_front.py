"""合爪前後比較（固定的前方相機）。虛線 = 合爪前積木的左、右、下緣，前後兩格畫在同一位置。
資料來自 outputs/grasp_original_vs_ours/（run.py 的截圖與 log.json）。"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import figlang
import json
import numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
from matplotlib import font_manager as fm
cjk = [f for f in fm.findSystemFonts() if any(k in f for k in ('uming', 'CJK', 'wqy'))][0]
fm.fontManager.addfont(cjk)
plt.rcParams['font.family'] = ['DejaVu Sans', fm.FontProperties(fname=cjk).get_name()]
D = 'outputs/grasp_original_vs_ours'
def load(v, c, t): return np.array(Image.open(f'{D}/{v}/{c}_block_{t}_front.png').convert('RGB')).astype(int)
def bbox(im, c):
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    m = (r > 100) & (r > 2.2 * g) & (r > 2.2 * b) if c == 'red' else (g > 90) & (g > 1.8 * r) & (g > 1.8 * b)
    ys, xs = np.nonzero(m); return xs.min(), xs.max(), ys.min(), ys.max()
fig, axes = plt.subplots(2, 4, figsize=(15, 6.2), dpi=130)
for row, (v, vn) in enumerate((('teacher', '課程原版'), ('ours', '最終版本'))):
    log = {(x['obj'], x['moment']): x for x in json.load(open(f'{D}/{v}/log.json'))['rows']}
    for k, (c, cn) in enumerate((('green', '綠色'), ('red', '紅色'))):
        x0, x1, y0, y1 = bbox(load(v, c, 'approach_end'), c)
        cx, cy = (x0 + x1) // 2, y1 - 40          # 前後用同一個裁切框
        for j, (t, tn) in enumerate((('approach_end', '合爪前'), ('close_end', '合爪後'))):
            ax = axes[row, 2 * k + j]
            im = load(v, c, t)
            ax.imshow(im[cy - 80:cy + 70, cx - 105:cx + 105].astype(np.uint8), extent=(cx - 105, cx + 105, cy + 70, cy - 80))
            for x in (x0, x1): ax.axvline(x, color='#0b3bd6', ls='--', lw=1.3)
            ax.axhline(y1, color='#0b3bd6', ls='--', lw=1.3)
            ax.set_xticks([]); ax.set_yticks([])
            if row == 0: ax.set_title(f'{cn}：{tn}', fontsize=13)
            if j == 0 and k == 0: ax.set_ylabel(vn, fontsize=13)
            if j == 1:
                moved = log[(f'{c}_block', 'close_end')]['block_moved_cm']
                ax.text(0.03, 0.05, f'積木移動 {moved:.1f} cm', transform=ax.transAxes, fontsize=11.5, color='white', bbox=dict(fc='#c0392b' if moved > 0.5 else '#2b8a3e', ec='none'))
            a, b, _, d = bbox(im, c); print(v, c, t, 'dx', a - x0, b - x1, 'dy', d - y1)
fig.text(0.5, 0.005, '藍色虛線 = 合爪前積木的左右緣與下緣（前後兩格位置相同）。固定的前方相機。', ha='center', fontsize=12, color='#333')
fig.tight_layout(rect=(0, 0.03, 1, 1), w_pad=0.6); fig.savefig('outputs/report_figs/grasp_original_vs_ours_front.png', bbox_inches='tight')
