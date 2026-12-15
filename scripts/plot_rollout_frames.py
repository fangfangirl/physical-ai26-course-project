"""M3 在公開情境（seed 42，第 1 集）的 rollout 連續截圖（前方相機）。用法: python scripts/plot_rollout_frames.py（FIG_LANG=en 輸出英文版）"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import figlang
import subprocess, tempfile
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from PIL import Image
cjk = sorted([f for f in fm.findSystemFonts() if 'NotoSansCJK' in f])[0]
fm.fontManager.addfont(cjk); plt.rcParams['font.family'] = ['DejaVu Sans', fm.FontProperties(fname=cjk).get_name()]
VIDEO = 'outputs/eval_damp10/new_040000__public__te__seed42/videos/ep01_succeeded.mp4'
SHOTS = [(1, '開始'), (8, '夾起藍色'), (17, '藍色放入箱中'), (23, '夾起紅色'), (29, '搬運紅色'), (36, '夾起綠色'), (42, '搬運綠色'), (None, '完成')]
fig, axes = plt.subplots(2, 4, figsize=(10, 3.7), dpi=200)
with tempfile.TemporaryDirectory() as tmp:
    for i, ((t, label), ax) in enumerate(zip(SHOTS, axes.ravel())):
        out = f'{tmp}/{i}.png'
        seek = ['-sseof', '-0.1'] if t is None else ['-ss', str(t)]
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *seek, '-i', VIDEO, '-frames:v', '1', '-vf', 'crop=640:400:0:30', out], check=True)
        ax.imshow(Image.open(out)); ax.axis('off'); ax.set_title(f'({i + 1}) {label}', fontsize=10)
fig.subplots_adjust(left=0.01, right=0.99, top=0.93, bottom=0.01, wspace=0.03, hspace=0.2)
fig.savefig('outputs/report_figs/rollout_frames.png')
