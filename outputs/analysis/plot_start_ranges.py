from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.font_manager import FontProperties
from matplotlib.ticker import MultipleLocator, FormatStrFormatter
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['axes.unicode_minus']=False
fig,ax=plt.subplots(figsize=(10,7))
for label,x,y,color in [('綠色積木',3.20,.90,'#16834a'),('藍色積木',3.35,.75,'#2376c8'),('紅色積木',3.45,.85,'#ce4942')]:
 ax.add_patch(Rectangle((x,y),.10,.10,facecolor=color,edgecolor=color,alpha=.20,lw=2))
 ax.add_patch(Rectangle((x,y),.10,.10,fill=False,edgecolor=color,lw=2))
 ax.plot(x+.05,y+.05,'+',color=color,ms=12,mew=2)
 ax.text(x+.05,y+.063,label,ha='center',fontproperties=font,fontsize=13,color=color)
 ax.text(x+.05,y+.025,'10 × 10 cm',ha='center',fontsize=11,color=color)
ax.plot(3.45,.85,'ko',ms=6,zorder=5)
ax.annotate('藍色與紅色只在此角點相接\n(3.45, 0.85)，交集面積 = 0',xy=(3.45,.85),xytext=(3.535,.775),ha='center',fontproperties=font,fontsize=11,arrowprops={'arrowstyle':'->','lw':1.5},bbox={'boxstyle':'round,pad=.5','fc':'white','ec':'#999'})
ax.set_xlim(3.175,3.615);ax.set_ylim(.715,1.025);ax.set_aspect('equal')
ax.xaxis.set_major_locator(MultipleLocator(.05));ax.yaxis.set_major_locator(MultipleLocator(.05))
ax.xaxis.set_major_formatter(FormatStrFormatter('%.2f'));ax.yaxis.set_major_formatter(FormatStrFormatter('%.2f'))
ax.grid(alpha=.22);ax.set_axisbelow(True)
ax.set_xlabel('X：環境座標（公尺）',fontproperties=font,fontsize=12)
ax.set_ylabel('Y：環境座標（公尺）',fontproperties=font,fontsize=12)
ax.set_title('三個積木的起始位置範圍：等比例俯視圖',fontproperties=font,fontsize=17,pad=18)
fig.text(.5,.035,'色框表示物件起始參考點的允許範圍，不是積木本體大小；＋表示名義中心位置。\n來源：Toy Blocks 基本蒐集設定，各中心的 X、Y 偏移均為 ±5 cm。',ha='center',fontproperties=font,fontsize=11)
fig.subplots_adjust(bottom=.19,top=.89,left=.10,right=.98)
p=Path(__file__).parent
for ext in ['png']:
 fig.savefig(p/f'toyblocks_start_ranges.{ext}',dpi=180)
print(p/'toyblocks_start_ranges.png')
