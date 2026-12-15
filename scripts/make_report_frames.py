"""報告用截圖：F1 場景、F8 失敗、F9 成功、F11 兩種推論方式並排。用法: python scripts/make_report_frames.py"""
import csv, glob, io, json, subprocess
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image

OUT = 'outputs/report_figs'
NEW, OLD = 'outputs/eval_act_ft_nodwell', 'outputs/eval_act_wide_v2'

def frame(path, t):
    """t 秒的畫面；t < 0 表示從結尾往回算。"""
    if t < 0:
        d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                                 capture_output=True, text=True, check=True).stdout)
        t = d + t
    png = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.2f}', '-i', path, '-frames:v', '1', '-f', 'image2pipe', '-c:v', 'png', '-'],
                         capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(png))

def grid(name, rows, size):
    """rows: [[(影像, 標題), ...], ...]"""
    fig, axes = plt.subplots(len(rows), len(rows[0]), figsize=size, squeeze=False)
    for axs, row in zip(axes, rows):
        for ax, (img, title) in zip(axs, row):
            ax.imshow(img); ax.axis('off'); ax.set_title(title, fontsize=9)
    fig.tight_layout(pad=.4); fig.savefig(f'{OUT}/{name}.png', dpi=200, bbox_inches='tight'); plt.close(fig)

# F1: 資料集第 247 集開頭 0.5 秒，兩個相機（第一幀留有上一集的渲染殘影）
root = 'datasets/fangfang777/toyblocks_nodwell_v3'
m = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob(f'{root}/meta/episodes/*/*.parquet')))
r = m[m.episode_index == 247].iloc[0]
tpl = json.load(open(f'{root}/meta/info.json'))['video_path']
row = []
for cam, title in (('front', 'front camera'), ('wrist', 'wrist camera')):
    k = f'observation.images.{cam}'
    path = tpl.format(video_key=k, chunk_index=r[f'videos/{k}/chunk_index'], file_index=r[f'videos/{k}/file_index'])
    row.append((frame(f'{root}/{path}', float(r[f'videos/{k}/from_timestamp']) + .5), title))
grid('F1_scene', [row], (8, 3.2))

# F8: 舊 75k 公開情境失敗集的最後畫面（各 seed 取第一個失敗集）
row = []
for d, seed in (('s75_te', 42), ('s75_te_seed43', 43), ('s75_te_seed44', 44), ('s75_te_seed45', 45)):
    rows = list(csv.DictReader(open(f'{OLD}/{d}/videos/analysis.csv')))
    ep = min(int(x['episode']) for x in rows if x['status'] == 'failed')
    left = [x['object'].split('_')[0] for x in rows if int(x['episode']) == ep and x['stage'] != 'in_box']
    row.append((frame(f'{OLD}/{d}/videos/ep{ep:02d}_failed.mp4', -0.2), f'seed {seed}, episode {ep}\nnot in box: {", ".join(left)}'))
grid('F8_failures', [row], (12, 2.8))

# F9: 新模型一集成功過程（seed 43 第 1 集）
p = f'{NEW}/s040000_seed43/videos/ep01_succeeded.mp4'
d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout)
grid('F9_success', [[(frame(p, t), f'{t:.0f} s') for t in (0, d * .2, d * .4, d * .6, d * .8, d - .2)]], (15, 2.3))
print('F9 video length', d)

# F11: 同一起點，100 步 vs temporal ensemble
rows = []
for mode, pre, tag in (('100 steps', 'chunk_s040000', 'failed'), ('temporal ensemble', 's040000', 'succeeded')):
    p = f'{NEW}/{pre}_seed43/videos/ep02_{tag}.mp4'
    rows.append([(frame(p, t), f'{mode}, {t:.1f} s') for t in (3.3, 5.3, 6.0, 7.5)])
grid('F11_inference', rows, (12, 3.4))
