"""Read the ingested episode starts and plot occupied cells; PNG output only."""
from pathlib import Path
import json
import numpy as np
from rdflib import Graph, Namespace
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle, Patch
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator, FormatStrFormatter
ROOT=Path(__file__).resolve().parents[2]
CP=Namespace('http://taica.course/cp/ontology#')
g=Graph().parse(ROOT/'stores/toyblocks_sm_v1/dataset.ttl')
spec=Graph().parse(ROOT/'my_specs/toyblocks_shared_area_1cm.ttl')
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
fig,ax=plt.subplots(figsize=(10,10))
summary={}
legend=[]
for name,label,color in [('green_block','綠色積木','#16834a'),('blue_block','藍色積木','#2376c8'),('red_block','紅色積木','#ce4942')]:
 req=next(r for r in spec.subjects(CP.hasTaskObject,None) if str(spec.value(spec.value(r,CP.hasTaskObject),CP.name))==name)
 area=spec.value(req,CP.hasAreaConfiguration); grid=spec.value(area,CP.hasCoverageGrid)
 xmin,xmax,ymin,ymax=[float(spec.value(area,k)) for k in [CP.areaXMin,CP.areaXMax,CP.areaYMin,CP.areaYMax]]
 nx,ny=[int(spec.value(grid,k)) for k in [CP.numCellW,CP.numCellH]]
 minimum=int(spec.value(req,CP.minEpisodesPerCell))
 pts=[]
 for ep in g.objects(None,CP.hasEpisode):
  for obj in g.objects(ep,CP.hasTaskObject):
   if str(g.value(obj,CP.name))==name:
    p=g.value(obj,CP.hasPosition)
    pts.append([float(g.value(p,CP.positionX)),float(g.value(p,CP.positionY))])
 pts=np.asarray(pts)
 xe=np.linspace(xmin,xmax,nx+1);ye=np.linspace(ymin,ymax,ny+1)
 counts,_,_=np.histogram2d(pts[:,0],pts[:,1],bins=(xe,ye))
 assert len(pts)==175 and int(counts.sum())==175
 for i,j in np.argwhere(counts>=minimum):
  ax.add_patch(Rectangle((xe[i],ye[j]),xe[i+1]-xe[i],ye[j+1]-ye[j],fc=color,alpha=.30,lw=0))
 ax.scatter(pts[:,0],pts[:,1],s=9,color=color,zorder=4,alpha=.85)
 covered=int((counts>=minimum).sum())
 summary[name]={'episodes':len(pts),'in_range':int(counts.sum()),'covered_cells':covered,'total_cells':nx*ny,'min_episodes':minimum}
 legend.append(Patch(fc=color,alpha=.6,label=f'{label}：{covered} / {nx*ny} 格有資料'))
ax.set_xlim(xmin,xmax);ax.set_ylim(ymin,ymax);ax.set_aspect('equal')
for axis in [ax.xaxis,ax.yaxis]:
 axis.set_major_locator(MultipleLocator(.05));axis.set_minor_locator(MultipleLocator(.01));axis.set_major_formatter(FormatStrFormatter('%.2f'))
ax.grid(which='minor',color='#ccc',alpha=.65,lw=.4);ax.grid(which='major',color='#aaa',alpha=.7,lw=.7)
ax.set_xlabel('X：環境座標（公尺）',fontproperties=font,fontsize=12)
ax.set_ylabel('Y：環境座標（公尺）',fontproperties=font,fontsize=12)
ax.set_title('實際示範起點與覆蓋格子\n45 × 40 格，每格 1 × 1 公分；至少 1 段就算覆蓋',fontproperties=font,fontsize=16,pad=16)
legend.append(Line2D([],[],marker='.',linestyle='',color='#333',label='每個點＝一段示範的積木起始位置'))
ax.legend(handles=legend,prop=font,loc='lower left',framealpha=.95)
fig.text(.5,.035,'來源：toyblocks_sm_v1 的 175 段成功示範；各積木分開統計，再疊加顯示。\n白格＝沒有任何積木的示範起點；色塊深淺不表示數量。收納盒位於本圖 X 範圍外。',ha='center',fontproperties=font,fontsize=11)
fig.subplots_adjust(bottom=.16,top=.88,left=.12,right=.96)
out=ROOT/'outputs/analysis'
fig.savefig(out/'toyblocks_coverage_1cm.png',dpi=200)
(out/'toyblocks_coverage_1cm_counts.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
