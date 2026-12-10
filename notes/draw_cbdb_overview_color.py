from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import math
S=2
W,H=1900,1000
im=Image.new('RGB',(W*S,H*S),'white'); d=ImageDraw.Draw(im)
N='#082D62'; muted='#365D89'; line='#A8D6F2'; teal='#00AFA2'; amber='#F39116'; olive='#1EB780'; violet='#8958ED'
fonts={}
def font(z,b=False):
 key=(z,b)
 if key not in fonts: fonts[key]=ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if b else '')+'.ttc',int(z*S))
 return fonts[key]
def text(x,y,t,z=18,c=N,b=False,anchor=None):
 d.text((int(x*S),int(y*S)),t,font=font(z,b),fill=c,anchor=anchor,spacing=6*S)
def box(x,y,w,h,fill='white',stroke=line,r=5,lw=1):
 d.rounded_rectangle((x*S,y*S,(x+w)*S,(y+h)*S),radius=r*S,fill=fill,outline=stroke,width=lw*S)
def path(pts,c=N,lw=2,arrow=False):
 d.line([(int(x*S),int(y*S)) for x,y in pts],fill=c,width=lw*S,joint='curve')
 if arrow:
  x,y=pts[-1]; a,b=pts[-2]; th=math.atan2(y-b,x-a); q=8
  p=[(x,y),(x-q*math.cos(th-.48),y-q*math.sin(th-.48)),(x-q*math.cos(th+.48),y-q*math.sin(th+.48))]
  d.polygon([(int(a*S),int(b*S)) for a,b in p],fill=c)
def circle(x,y,r,fill,stroke=N): d.ellipse(((x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S),fill=fill,outline=stroke,width=2*S)
def centered(x,y,w,t,z=18,c=N,b=False): text(x+w/2,y,t,z,c,b,'mt')
xs=[24,264,630,960,1146,1530]; ws=[216,342,306,162,360,346]
colors=['#12A9F0',teal,amber,olive,violet,'#1686E8']
fills=['#E7F6FF','#E6FBF5','#FFF3E1','#E9FBF0','#F0E9FF','#EAF5FF']
heads=['数据来源','全量抽取','核心筛选与收边','繁体转简体','制度规则补入','核心子集']
subs=['','build','select','simplify','supplement','kg_core']
text(24,22,'CBDB-KG 历史人物知识图谱构建方法',31,N,True)
for x,w,c,f,h,sub in zip(xs,ws,colors,fills,heads,subs):
 box(x,104,w,752,f,c,7,1)
 box(x+1,105,w-2,77,{'#12A9F0':'#D1EEFF',teal:'#CFF8EB',amber:'#FFE6BC',olive:'#D5F7E5',violet:'#E2D5FF','#1686E8':'#D4EAFE'}[c],None,6)
 path([(x,104),(x+w,104)],c,3)
 centered(x,120,w,h,24 if w>200 else 21,c,True)
 if sub: centered(x,154,w,sub,17,muted)
# source cylinder
x=42;y=246;w=180;h=120
box(x,y+16,w,h-16,'white',N,0,2)
d.ellipse((x*S,(y+h-17)*S,(x+w)*S,(y+h+17)*S),fill='white',outline=N,width=2*S)
d.rectangle(((x+2)*S,(y+20)*S,(x+w-2)*S,(y+h-2)*S),fill='white')
d.ellipse((x*S,y*S,(x+w)*S,(y+34)*S),fill='#CFEAFF',outline=N,width=2*S)
centered(x,y+52,w,'只读 CBDB 快照',20,N,True)
centered(26,399,212,'cbdb_20261107.sqlite3',15)
for i,t in enumerate(['BIOG_MAIN','ASSOC_DATA','POSTED_TO_OFFICE_DATA','ADDR_BELONGS_DATA']):
 yy=468+i*59;box(36,yy,192,43,'white',line,1);text(44,yy+12,t,13 if len(t)>20 else 16)
 path([(37,yy+7),(226,yy+7)],line,1)
# extraction tabs converge
for i,t in enumerate(['人物','社会关系','任官','政区']):
 xx=278+i*80;box(xx,211,72,39,'white',teal,3);centered(xx,220,72,t,17)
 path([(xx+36,250),(xx+36,274),(435,300)],teal,1,True)
pts=[(362,327),(440,305),(505,349),(473,417),(390,424),(325,384),(424,367)]
for a,b in [(0,1),(1,2),(2,3),(3,4),(4,5),(5,0),(0,6),(1,6),(3,6),(4,6)]:path([pts[a],pts[b]],teal,2)
for i,(a,b) in enumerate(pts):circle(a,b,12 if i!=6 else 17,['#B8EFFF','#BEF6DD','#D5C3FF','#FFD9A2','#B9E8FF','#C9F4EB',teal][i],teal)
centered(274,452,322,'8 类实体 · 12 类关系',23,teal,True)
for yy,t in [(506,'人物身份按 c_personid 解析合并号'),(544,'师承方向依据繁体原句判定'),(582,'籍贯与任职按源表规则映射')]:text(278,yy,t,17)
path([(473,417),(590,417),(590,678),(435,678),(435,693)],teal,2,True)
box(292,693,286,98,'white',N,4,2)
centered(292,712,286,'全量图谱 kg_full',24,N,True)
centered(292,754,286,'保留源编号与事实溯源',18,muted)
# main inter-panel arrows: graph to select and all subsequent
path([(222,344),(254,344),(254,367),(312,367)],N,3,True)
path([(519,367),(617,367),(617,214),(644,214)],N,3,True)
# core selection
box(644,190,278,60,'white',amber,4)
centered(644,201,278,'有师从、交往或同僚关系，',18,N,True)
centered(644,224,278,'且可归朝',18,N,True)
path([(783,250),(783,273)],amber,2,True)
# formula wrapped mathematically equivalent
text(648,282,'s(p) = d(p) + 3d_teacher(p)',16,N,True)
text(670,311,'+ 2I_work(p) + 2I_event(p)',16,N,True)
text(648,351,'d：师从、交往与同僚度数之和',17)
text(648,379,'d_teacher：师从度数',17)
text(648,405,'I_work / I_event：著作 / 事件',15)
text(648,426,'有则为 1，无则为 0',14,muted)
text(648,453,'主要朝代配额（最大余额法）',18,N,True)
text(648,483,'按各朝候选人数比例分配 1,200 人',16,muted)
for i,(lab,v) in enumerate([('宋',351),('明',272),('唐',230),('清',214),('元',85)]):
 yy=510+i*37;text(649,yy-3,lab,18)
 box(681,yy,170*v/351,21,'#FFB13F',None,0)
 text(690+170*v/351,yy-3,str(v),18,N,True)
text(648,710,'朝内按分数排序 · 按关系限额收边',16,N,True)
centered(644,757,278,'1,200 人',28,amber,True)
centered(644,801,278,'19,118 条三元组',23,N,True)
path([(936,748),(948,748),(948,443),(974,443)],N,3,True)
# simplify
centered(966,319,150,'繁體名稱',26,olive,True)
path([(1041,368),(1041,413)],olive,2,True)
centered(966,445,150,'简体名称',26,olive,True)
centered(966,526,150,'OpenCC t2s',20,olive,True)
centered(966,582,150,'仅转换显示文字',17)
centered(966,610,150,'保留实体编号',17)
path([(1122,443),(1134,443),(1134,514),(1160,514)],N,3,True)
# supplementation candidates two independent cards
for xx in [1160,1338]:box(xx,202,154,123,'white',violet,4)
centered(1160,216,154,'皇帝／庙号',20,violet,True)
centered(1160,255,154,'身份含皇帝或',17)
centered(1160,282,154,'别名类型码 14',17)
centered(1338,216,154,'二十四史专篇',20,violet,True)
centered(1338,255,154,'冻结目录 JSON',17)
centered(1338,282,154,'唯一对齐 CBDB 编号',14)
circle(1326,393,26,'white',violet);text(1326,393,'并集',18,violet,True,'mm')
path([(1237,325),(1237,350),(1307,375)],violet,2,True)
path([(1415,325),(1415,350),(1345,375)],violet,2,True)
path([(1326,419),(1326,451)],violet,2,True)
box(1160,451,332,54,'white',violet,3)
centered(1160,461,332,'限核心外且全量图谱中有编号的人物',17)
path([(1326,505),(1326,536)],violet,2,True)
box(1190,536,272,46,'white',violet,3);centered(1190,546,272,'按制度规则排序',20)
path([(1326,582),(1326,613)],violet,2,True)
box(1190,613,272,52,'white',violet,3);centered(1190,626,272,'从全量图谱复制事实边',20,N,True)
# normalized core enters copy stage from left reserved vertical inset lane
path([(1160,514),(1175,514),(1175,639),(1190,639)],N,3,True)
path([(1326,665),(1326,693)],violet,2,True)
box(1160,693,332,93,'white',line,3)
text(1168,702,'按（头名、关系、尾名）去重',18)
text(1168,731,'去除头尾同名边',18)
text(1168,760,'显示层去重 · 同名异人保留不同编号',15,muted)
centered(1160,811,332,'补入 108 人 · 533 条边',23,violet,True)
# full graph fact lane below panels
path([(435,791),(435,888),(1506,888),(1506,639),(1462,639)],N,2,True)
text(826,866,'全量图谱提供既有事实边',17,muted)
# output
path([(1492,739),(1518,739),(1518,433),(1544,433)],N,3,True)
text(1549,257,'kg_core/triples.csv',23,N,True)
# table miniature
for r in range(4):
 for c in range(3):
  box(1548+c*101,310+r*45,101,45,'#CFE8FF' if r==0 else 'white',line,0)
  centered(1548+c*101,321+r*45,101,(['头实体','关系','尾实体'][c] if r==0 else '…'),18,N,r==0)
centered(1544,559,318,'19,651',46,N,True)
centered(1544,622,318,'条三元组',28,N,True)
centered(1544,688,318,'19,118 筛选 ＋ 533 补入',22)
centered(1544,744,318,'6,686 个实体 · 1,308 位人物',21)
centered(1544,803,318,'源编号与事实溯源随输出保留',18,muted)
# quiet footer aligned to panel grid
path([(24,921),(1876,921)],line,1)
for x,w in [(24,582),(630,492),(1146,730)]:box(x,933,w,56,'#F0F7FF',None,1)
text(38,940,'全量图谱规模',17,N,True)
text(38,965,'732,749 个实体 · 2,992,433 条三元组',19)
text(644,940,'核心输出检验',17,N,True)
text(644,965,'头尾中文名相同的三元组为 0',19)
text(1160,940,'复现条件',17,N,True)
text(1160,965,'相同快照 ＋ 冻结目录 ＋ 代码',19)
out=Path('CBDB-KG_科学总览图_明亮配色.png')
im.save(out,dpi=(542,542))
print(out.resolve())
