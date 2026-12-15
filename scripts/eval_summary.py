"""彙整 outputs/eval_act_wide_v2/*/：完整評估表（EVAL_TABLE.md）+ checkpoint 曲線（ckpt_curve.png）。
每個子資料夾需有 meta.json（suite 腳本寫的）與 videos/analysis.csv、actions_epNN.npy。"""
import csv, glob, json, math, os, statistics as st
import numpy as np
OUT = 'outputs/eval_act_wide_v2'
BLOCKS = ('blue_block', 'red_block', 'green_block')

def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)

def jitter(a):
    j, d = a[:, :7], np.diff(a[:, :7], axis=0); g = a[:, 7] > 0
    return (np.abs(np.diff(j, 2, axis=0)).mean() * 1e3, np.abs(d).mean() * 1e3,
            int((g[1:] != g[:-1]).sum()), float((np.abs(d).max(1) < 1e-4).mean() * 100))

def med(v): return f"{st.median(v):.1f}" if v else "-"

runs = []
for d in sorted(glob.glob(f'{OUT}/*/')):
    mp, ap = d + 'meta.json', d + 'videos/analysis.csv'
    if not (os.path.exists(mp) and os.path.exists(ap)): continue
    rows = list(csv.DictReader(open(ap)))
    if not rows: continue
    m = json.load(open(mp)); eps = {}
    for r in rows: eps.setdefault(r['episode'], r)
    n, ok = len(eps), sum(r['status'] == 'succeeded' for r in eps.values())
    per = {}
    for b in BLOCKS:
        rs = [r for r in rows if r['object'] == b]
        per[b] = dict(box=sum(r['stage'] == 'in_box' for r in rs), n=len(rs),
                      close=[float(r['closest_cm']) for r in rs], lift=[float(r['lift_time_s']) for r in rs if r['lift_time_s']])
    js = [jitter(np.load(x)) for x in sorted(glob.glob(d + 'videos/actions_ep*.npy')) if len(np.load(x)) > 3]
    runs.append(dict(m=m, n=n, ok=ok, per=per, jit=np.mean(js, axis=0) if js else None, rows=rows))

L = ["# ACT wide_v2 評估表", "", f"共 {len(runs)} 組；成功率後面是 95% 信賴區間（Wilson）。", ""]
L += ["## 1. 總表", "",
      "| 組別 | ckpt | 模式 | 情境 | 時限 | 集數 | 成功 | 成功率 [95% CI] | 藍進箱 | 紅進箱 | 綠進箱 | 抖動(二階差分) | 夾爪切換 |",
      "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
def key(r): return (r['m']['scenario'] != 'public', r['m']['scenario'], r['m']['timeout_s'] != '60', r['m']['mode'], r['m']['ckpt_k'])
for r in sorted(runs, key=key):
    m, lo_hi = r['m'], wilson(r['ok'], r['n'])
    blk = [f"{r['per'][b]['box']}/{r['per'][b]['n']}" for b in BLOCKS]
    jt = f"{r['jit'][0]:.2f}" if r['jit'] is not None else "-"; gt = f"{r['jit'][2]:.1f}" if r['jit'] is not None else "-"
    L.append(f"| {m['name']} | {m['ckpt_k']}k | {m['mode']} | {m['scenario']} | {m['timeout_s']}s | {r['n']} | {r['ok']} | "
             f"{r['ok']/r['n']*100:.0f}% [{lo_hi[0]*100:.0f}–{lo_hi[1]*100:.0f}] | {blk[0]} | {blk[1]} | {blk[2]} | {jt} | {gt} |")
L += ["", "## 2. 各積木的表現", "", "| 組別 | 積木 | 進箱 | 最近距離中位數(cm) | 夾起時間中位數(s) | 階段分布 |", "|---|---|---|---|---|---|"]
for r in sorted(runs, key=key):
    for b in BLOCKS:
        c = {}
        for x in r['rows']:
            if x['object'] == b: c[x['stage']] = c.get(x['stage'], 0) + 1
        p = r['per'][b]; L.append(f"| {r['m']['name']} | {b} | {p['box']}/{p['n']} | {med(p['close'])} | {med(p['lift'])} | {c} |")
L += ["", "## 3. 失敗的每一集", "", "| 組別 | 集 | 藍 | 紅 | 綠 |", "|---|---|---|---|---|"]
for r in sorted(runs, key=key):
    byep = {}
    for x in r['rows']: byep.setdefault(x['episode'], {})[x['object']] = x
    for e, o in byep.items():
        if next(iter(o.values()))['status'] != 'succeeded':
            L.append(f"| {r['m']['name']} | {e} | " + " | ".join(o[b]['stage'] if b in o else '-' for b in BLOCKS) + " |")
try:  # 示範資料的抖動基準
    import pandas as pd
    f = sorted(glob.glob('datasets/fangfang777/toyblocks_wide_v2/data/*/*.parquet'))[0]
    df = pd.read_parquet(f, columns=['episode_index', 'action'])
    m = np.mean([jitter(np.stack(g.action.values)) for _, g in list(df.groupby('episode_index'))[:30]], axis=0)
    L += ["", f"抖動基準（示範資料 30 集）：二階差分 {m[0]:.2f}、每步移動 {m[1]:.2f}（1e-3 rad）、夾爪切換 {m[2]:.1f}、靜止 {m[3]:.1f}%。越接近示範越平順。"]
except Exception as e:
    L.append(f"(示範基準略過: {e})")
open(f'{OUT}/EVAL_TABLE.md', 'w').write("\n".join(L) + "\n"); print("\n".join(L))
# checkpoint 曲線：公開情境、60 秒、temporal ensemble
try:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    cur = sorted((r['m']['ckpt_k'], r['ok'] / r['n'], *wilson(r['ok'], r['n'])) for r in runs
                 if r['m']['scenario'] == 'public' and r['m']['mode'] == 'te' and r['m']['timeout_s'] == '60')
    if cur:
        x, y, lo, hi = zip(*cur); plt.figure(figsize=(8, 4))
        plt.errorbar(x, np.array(y) * 100, yerr=[(np.array(y) - lo) * 100, (np.array(hi) - np.array(y)) * 100], marker='o', capsize=3)
        plt.xlabel('checkpoint (k steps)'); plt.ylabel('success %'); plt.grid(alpha=.3); plt.title('public scenario, temporal ensemble')
        plt.tight_layout(); plt.savefig(f'{OUT}/ckpt_curve.png', dpi=110)
except Exception as e:
    print("曲線略過:", e)
