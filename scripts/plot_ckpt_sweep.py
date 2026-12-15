"""報告用：checkpoint 掃描曲線（公開情境、seed 42、每點 16 集）。用法: python scripts/plot_ckpt_sweep.py"""
import csv
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import figlang
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def point(model, k):  # (步數, 成功集數)；一集有 3 列，同一集的 status 相同
    f = f'outputs/eval_damp10/{model}_{k:03d}000__public__te__seed42/videos/analysis.csv'
    ep = {r['episode']: r['status'] for r in csv.DictReader(open(f))}
    assert len(ep) == 16, (f, len(ep))
    return sum(v == 'succeeded' for v in ep.values())

def curve(ax, model, ks, color, marker, label):
    y = [point(model, k) for k in ks]
    ax.plot(ks, y, color=color, marker=marker, ms=6, lw=2, label=label, clip_on=False)
    print(model, dict(zip(ks, y)))

fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3.2), sharey=True)
curve(a, 'base', [25, 50, 65, 70, 75, 80, 85, 100, 150, 200, 270], '#2a78d6', 'o', None)
a.set_title('Stage 1: trained on wide_v2', fontsize=10); a.set_ylabel('successful episodes (of 16)')
curve(b, 'new', list(range(5, 45, 5)), '#2a78d6', 'o', 'fine-tuned from Stage 1 75k')
curve(b, 'scratch', [5, 10, 20, 40, 75, 115], '#eb6834', 's', 'from scratch')
b.set_title('Trained on nodwell_v3', fontsize=10); b.legend(fontsize=8, frameon=False, loc='center right')
for ax in (a, b):
    ax.set_xlabel('training steps (thousands)'); ax.set_ylim(0, 16); ax.set_yticks([0, 4, 8, 12, 16])
    ax.grid(alpha=.25); ax.spines[['top', 'right']].set_visible(False)
fig.tight_layout(); fig.savefig('report_zh/figures/ckpt_sweep.png', dpi=200)
