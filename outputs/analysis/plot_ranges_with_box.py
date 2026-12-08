from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.font_manager import FontProperties
from matplotlib.ticker import MultipleLocator, FormatStrFormatter
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
fig,axes=plt.subplots(1,2,figsize=(15,6),sharex=True,sharey=True)
colors=['#16834a','#2376c8','#ce4942']
labels=['綠色','藍色','紅色']
cases=[('蒐集範圍：各 10 × 10 cm',[(3.25,.95),(3.4,.8),(3.5,.9)],.10),('公開測試範圍：各 6 × 6 cm',[(3.45,.82),(3.33,.82),(3.39,.72)],.06)]
# Model local bounds, rotated +90 degrees about Z, then translated to (3.0, 0.8).
box_x=3.0-.10316787012291245;box_y=.8-.15248798983198425
box_w=.20911416540039707;box_h=.29564258868301085
for ax,(title,centers,width) in zip(axes,cases):
 ax.add_patch(Rectangle((box_x,box_y),box_w,box_h,fc='#e8e3d9',ec='#6b6256',lw=2,hatch='..'))
 ax.plot(3,.8,'kx',ms=7)
 ax.text(3,.86,'固定收納盒',ha='center',fontproperties=font,fontsize=12)
 ax.text(3,.735,'外框約\n20.9 × 29.6 cm',ha='center',fontproperties=font,fontsize=10)
 for label,(x,y),color in zip(labels,centers,colors):
  ax.add_patch(Rectangle((x-width/2,y-width/2),width,width,fc=color,alpha=.20))
  ax.add_patch(Rectangle((x-width/2,y-width/2),width,width,fill=False,ec=color,lw=2))
  ax.plot(x,y,'+',color=color,ms=10,mew=2)
  ax.text(x,y+width/2+.012,label,ha='center',fontproperties=font,fontsize=11,color=color)
 ax.set_xlim(2.85,3.59);ax.set_ylim(.61,1.055);ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_axisbelow(True)
 ax.xaxis.set_major_locator(MultipleLocator(.10));ax.yaxis.set_major_locator(MultipleLocator(.10))
 ax.xaxis.set_major_formatter(FormatStrFormatter('%.2f'));ax.yaxis.set_major_formatter(FormatStrFormatter('%.2f'))
 ax.set_title(title,fontproperties=font,fontsize=15,pad=16)
 ax.set_xlabel('X：環境座標（公尺）',fontproperties=font,fontsize=11)
axes[0].set_ylabel('Y：環境座標（公尺）',fontproperties=font,fontsize=11)
fig.suptitle('收納盒與積木起始範圍：相同座標、相同比例',fontproperties=font,fontsize=19,y=.97)
fig.text(.5,.07,'彩色方框＝積木起始參考點範圍（不是積木本體）；＋＝名義中心。\n灰色框＝收納盒模型的俯視外接框（不是成功判定區域）；兩種設定的收納盒位置與旋轉相同。',ha='center',fontproperties=font,fontsize=11)
fig.subplots_adjust(left=.065,right=.985,bottom=.20,top=.84,wspace=.10)
p=Path(__file__).parent
for ext in ['png']:fig.savefig(p/f'toyblocks_ranges_with_box.{ext}',dpi=180)
