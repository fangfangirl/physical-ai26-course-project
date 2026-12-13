import pandas as pd, glob
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'); plt.rcParams['font.family']='Noto Sans CJK JP'
r=[]
for ds in ('v1','v2'):
    for f in sorted(glob.glob(f'datasets/fangfang777/toyblocks_extremelight_{ds}/data/**/*.parquet',recursive=True)):
        try: d=pd.read_parquet(f,columns=['episode_index','frame_index','lighting.rect_light'])
        except Exception: continue  # chunk still being written
        d=d[d.frame_index==0]
        r+= [(ds,e,float(v[0]),float(v[1])) for e,v in zip(d.episode_index,d['lighting.rect_light'])]
E=pd.DataFrame(r,columns=['ds','ep','I','T'])
V1=E[E.ds=='v1'];V2=E[E.ds=='v2']
fig=plt.figure(figsize=(7.5,6.5)); g=fig.add_gridspec(2,2,width_ratios=(4,1),height_ratios=(1,4),wspace=.05,hspace=.05)
a=fig.add_subplot(g[1,0]); ax=fig.add_subplot(g[0,0],sharex=a); ay=fig.add_subplot(g[1,1],sharey=a)
a.add_patch(plt.Rectangle((3000,2500),3500,5500,fc='#e4e4e4',ec='#555',ls='--',label='舊範圍（已排除）'))
a.add_patch(plt.Rectangle((2200,1500),5800,8500,fc='none',ec='#c9453f',lw=1.2,label='目前極端範圍 2200–8000 K × 1500–10000'))
a.add_patch(plt.Rectangle((1000,1000),9000,11500,fc='none',ec='#1a7f4b',lw=1.8,label='v2 範圍 1000–10000 K × 1000–12500'))
a.scatter(V1['T'],V1['I'],s=14,c='#2a6fc9',alpha=.75,lw=0,label=f'v1 {len(V1)} 集')
a.scatter(V2['T'],V2['I'],s=18,c='#e08a1e',alpha=.9,lw=0,label=f'v2 {len(V2)} 集（每 50 集更新）')
a.set_xlim(800,10200);a.set_ylim(500,13500);a.set_xlabel('色溫 (K)');a.set_ylabel('強度')
a.legend(loc='upper center',bbox_to_anchor=(.5,-.12),ncol=2,frameon=False,fontsize=9)
ax.hist(E['T'],bins=30,color='#2a6fc9');ay.hist(E['I'],bins=30,orientation='horizontal',color='#2a6fc9')
ax.axis('off');ay.axis('off')
import datetime
fig.suptitle(f'extremelight v1+v2 光線分布 {datetime.datetime.now():%m/%d %H:%M}（v2 落在紅框內：{int(((V2.I.between(1500,10000))&(V2["T"].between(2200,8000))).sum())} 集；全部落在舊範圍內：{int(((E.I.between(2500,8000))&(E["T"].between(3000,6500))).sum())} 集）',fontsize=12)
plt.savefig('plots/light_v1v2.png',dpi=150,bbox_inches='tight')
print(len(E),E.I.min(),E.I.max(),E['T'].min(),E['T'].max())
