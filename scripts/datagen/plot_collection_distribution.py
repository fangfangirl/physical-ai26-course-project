"""PNG-only spatial snapshot of saved demonstrations and per-object failed outcomes."""
import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import sqlite3
from zoneinfo import ZoneInfo

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import Normalize
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run_dir', type=Path)
    args = parser.parse_args()
    with sqlite3.connect(f'file:{(args.run_dir / "coverage.db").resolve()}?mode=ro', uri=True) as db:
        db.execute('BEGIN')
        config = json.loads(db.execute("SELECT value FROM metadata WHERE key='config'").fetchone()[0])
        rows = db.execute('SELECT id,worker,positions,status,reason FROM episodes ORDER BY id').fetchall()
    now = datetime.now(ZoneInfo('Asia/Taipei'))
    completed = [r for r in rows if r[3] in ('saved', 'failed')]
    totals = Counter(r[3] for r in completed)
    font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    plt.rcParams.update({'font.family': 'Noto Sans CJK JP', 'axes.unicode_minus': False, 'font.size': 11})
    names = [('green_block', '綠色積木', '#16834a'), ('blue_block', '藍色積木', '#2376c8'),
             ('red_block', '紅色積木', '#ce4942')]
    nx, ny = config['nx'], config['ny']
    grids = {}
    for name, label, color in names:
        area = config['areas'][name]
        xe, ye = np.linspace(*area[:2], nx+1), np.linspace(*area[2:], ny+1)
        saved = np.zeros((ny, nx), dtype=int)
        failed = np.zeros_like(saved)
        attempts = np.zeros_like(saved)
        unknown = 0
        for _, _, pos, status, reason in completed:
            x, y = json.loads(pos)[name]
            i = min(nx-1, max(0, int((x-area[0])/(area[1]-area[0])*nx)))
            j = min(ny-1, max(0, int((y-area[2])/(area[3]-area[2])*ny)))
            attempts[j,i] += 1
            if status == 'saved':
                saved[j,i] += 1
            elif reason.startswith('outside_box:'):
                # storage_box is a known erroneous extra label; never attribute it to an object.
                outside = set(reason.split(':',1)[1].split(',')) - {'storage_box'}
                failed[j,i] += int(name in outside)
            else:
                unknown += 1
        assert saved.sum() == totals['saved']
        assert attempts.sum() == len(completed)
        grids[name] = dict(saved=saved, failed=failed, attempts=attempts, xe=xe, ye=ye, unknown=unknown)
    success_max = max(1, max(int(g['saved'].max()) for g in grids.values()))
    fail_max = max(1, max(int(g['failed'].max()) for g in grids.values()))
    fig, axes = plt.subplots(3, 2, figsize=(14, 17))
    fig.subplots_adjust(left=.075,right=.91,bottom=.16,top=.86,hspace=.38,wspace=.28)
    summary = {}
    for row, (name,label,color) in enumerate(names):
        g = grids[name]
        saved, failed, attempts = g['saved'],g['failed'],g['attempts']
        occupied = int((saved>0).sum())
        for col, (counts, cmap, vmax) in enumerate([(saved,'YlGnBu',success_max),(failed,'YlOrRd',fail_max)]):
            ax=axes[row,col]
            cm=plt.get_cmap(cmap).copy(); cm.set_bad('#ededed')
            mask = counts == 0 if col==0 else attempts == 0
            mesh=ax.pcolormesh(g['xe'],g['ye'],np.ma.array(counts,mask=mask),
                               cmap=cm,norm=Normalize(0,vmax),edgecolors='#c8cdd2',linewidth=.45)
            ax.set_aspect('equal')
            ax.set_xticks([3.21,3.30,3.40,3.50,3.60]); ax.set_yticks([.66,.70,.80,.90,1.00])
            ax.set_xlabel('X 起始位置（公尺）');ax.set_ylabel('Y 起始位置（公尺）')
            for j in range(ny):
                for i in range(nx):
                    if col==0:
                        value=str(counts[j,i]) if counts[j,i] else '—'
                    else:
                        value=f'{failed[j,i]}/{attempts[j,i]}' if failed[j,i] else ''
                    if value:
                        ax.text((g['xe'][i]+g['xe'][i+1])/2,(g['ye'][j]+g['ye'][j+1])/2,value,
                                ha='center',va='center',fontsize=8.5,
                                color='white' if counts[j,i]>.58*vmax else '#243044')
            if col==0:
                title=f'{label}｜成功示範起點\n有資料 {occupied}/100 格（{occupied}%）；共 {saved.sum()} 段'
            else:
                title=f'{label}｜未進盒子的起點\n共 {failed.sum()} 次；格內數字＝失敗／總嘗試'
            ax.set_title(title,color=color,fontsize=13,pad=12,fontweight='bold')
        hotspots=[]
        for j,i in np.argwhere(failed>0):
            hotspots.append(dict(x=[round(float(g['xe'][i]),3),round(float(g['xe'][i+1]),3)],
                                 y=[round(float(g['ye'][j]),3),round(float(g['ye'][j+1]),3)],
                                 failures=int(failed[j,i]),attempts=int(attempts[j,i])))
        summary[name]=dict(saved=int(saved.sum()),occupied=occupied,failures=int(failed.sum()),
                           hotspots=sorted(hotspots,key=lambda v:v['failures'],reverse=True),
                           unknown_failure_episodes=g['unknown'])
    for col,(cmap,vmax,label) in enumerate([('YlGnBu',success_max,'成功示範段數'),('YlOrRd',fail_max,'該積木未進盒子的次數')]):
        cax=fig.add_axes([.44 if col==0 else .925,.20,.012,.60])
        bar=fig.colorbar(plt.cm.ScalarMappable(norm=Normalize(0,vmax),cmap=cmap),cax=cax)
        bar.set_label(label)
        bar.set_ticks(range(vmax+1))
    fig.suptitle('目前蒐集分布與失敗位置',fontsize=23,fontweight='bold',y=.98)
    fig.text(.5,.945,f'{now:%Y/%m/%d %H:%M:%S}（台北）｜已完成 {len(completed)} 次：成功 {totals["saved"]}、失敗 {totals["failed"]}',ha='center',fontsize=13)
    fig.text(.5,.915,'每種積木各自 10 × 10 格；每格約 3.9 × 3.4 公分。X 向右、Y 向上。',ha='center',fontsize=12)
    note=('左圖灰格＝尚無成功示範；右圖淡黃＝有嘗試但該積木未失敗，灰格＝尚無嘗試。\n'
          '右圖只計該積木最後未進盒子的紀錄，不把其他積木的失敗算進來；同一段可能有多個積木失敗。\n'
          '數字 3/5 代表該格嘗試 5 次，其中該積木未進盒子 3 次；樣本少時不能視為穩定失敗率。\n'
          '位置來自共享抽樣紀錄；排除進行中、未確認匯出與取消的預約。收納盒在圖示範圍外。')
    fig.text(.5,.065,note,ha='center',va='center',fontsize=11,linespacing=1.7)
    out=args.run_dir/'plots';out.mkdir(exist_ok=True)
    stem=f'distribution_failures_{now:%Y%m%d_%H%M%S}'
    fig.savefig(out/f'{stem}.png',dpi=160,facecolor='white')
    (out/f'{stem}.json').write_text(json.dumps(dict(time=now.isoformat(),rows=rows,config=config,summary=summary),indent=2))
    print(out/f'{stem}.png')
    print(json.dumps(summary,ensure_ascii=False))


if __name__=='__main__':
    main()
