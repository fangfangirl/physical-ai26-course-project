"""Plot actual initial lighting and instruction counts. Outputs PNG only."""
from pathlib import Path
from collections import Counter
import numpy as np
from rdflib import Graph,Namespace
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'outputs/analysis'
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
c=Namespace('http://taica.course/cp/ontology#');g=Graph().parse(ROOT/'stores/toyblocks_sm_v1/dataset.ttl')
lights=[];texts=Counter()
for ep in g.objects(None,c.hasEpisode):
 texts.update(str(t) for t in g.objects(ep,c.taskDescription))
 for l in g.objects(ep,c.hasLightCondition):lights.append([float(g.value(l,c.lightIntensity)),float(g.value(l,c.colorTemperature))])
a=np.asarray(lights);assert len(a)==175
fig,ax=plt.subplots(figsize=(9,7))
ax.add_patch(Rectangle((4500,5300),1000,600,fc='#eef5fa',ec='#376580',lw=2))
ax.scatter(a[:,0],a[:,1],s=17,color='#217a9c',alpha=.7)
ax.set_xticks(np.linspace(4500,5500,6));ax.set_yticks(np.linspace(5300,5900,6));ax.grid(alpha=.3)
ax.set_xlim(4500,5500);ax.set_ylim(5300,5900)
ax.set_xlabel('光線強度（模擬器參數）',fontproperties=font,fontsize=12)
ax.set_ylabel('色溫（K）',fontproperties=font,fontsize=12)
ax.set_title('175 段示範的起始光照\n蒐集範圍：5 × 5 格，每格至少 1 段',fontproperties=font,fontsize=16)
h,_,_=np.histogram2d(a[:,0],a[:,1],bins=[np.linspace(4500,5500,6),np.linspace(5300,5900,6)])
for i in range(5):
 for j in range(5):ax.text(4500+(i+.5)*200,5300+(j+.5)*120,str(int(h[i,j])),ha='center',va='center',bbox={'fc':'white','ec':'none','alpha':.8})
fig.text(.5,.025,'圓點＝每段起始光照；格內數字＝示範數。只檢查蒐集範圍，非公開測試範圍。',ha='center',fontproperties=font)
fig.tight_layout(rect=(0,.06,1,1));fig.savefig(OUT/'toyblocks_lighting_collection.png',dpi=180);plt.close(fig)
name='pick up the bridge, the cylinder and the triangle and place them into the storage box.'
color='pick up the green object, the blue object and the red object and place them into the storage box.'
counts=[texts[name],texts[color]];assert sum(counts)==175
fig,ax=plt.subplots(figsize=(8,6));bars=ax.bar([0,1],counts,color=['#356a9f','#c97b36'],width=.55)
ax.set_xticks([0,1],['依名稱描述','依顏色描述'],fontproperties=font,fontsize=13)
ax.set_ylim(0,195);ax.set_ylabel('示範數（episodes）',fontproperties=font,fontsize=12)
ax.set_title('175 段示範的任務指令用詞',fontproperties=font,fontsize=16)
ax.axhline(1,color='#555',ls='--',lw=1)
for bar,n in zip(bars,counts):ax.text(bar.get_x()+bar.get_width()/2,n+4,f'{n} 段（{n/175:.2%}）',ha='center',fontproperties=font,fontsize=12)
fig.text(.5,.025,'虛線＝至少1段的門檻。兩類都有出現，但數量不均衡；物件本身未換色。',ha='center',fontproperties=font)
fig.tight_layout(rect=(0,.06,1,1));fig.savefig(OUT/'toyblocks_instruction_counts.png',dpi=180);plt.close(fig)
print('lighting covered',int((h>=1).sum()),'/25; min',int(h.min()),'max',int(h.max()))
print('instruction counts',counts)
