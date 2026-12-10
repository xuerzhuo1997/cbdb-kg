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

# Three-column, multi-region composition inspired by the supplied reference.
BLUE='#119FEA'; GREEN='#00AE92'; ORANGE='#F08B16'; PURPLE='#8855E8'
def panel(x,y,w,h,title,c,fill):
 box(x,y,w,h,fill,c,7,1)
 box(x+1,y+1,w-2,43,fill,c,6,1)
 text(x+15,y+7,title,24,N,True)
def mini_table(x,y,w,labels,c=BLUE):
 box(x,y,w,90,'white',c,3)
 for i,t in enumerate(labels):
  yy=y+i*30
  if i: path([(x,yy),(x+w,yy)],'#C5E0EF',1)
  text(x+8,yy+5,t,17,N,i==0)
def person(x,y,k=1,selected=False):
 if selected: circle(x,y,25*k,'#FFD48B',ORANGE)
 d.ellipse(((x-7*k)*S,(y-20*k)*S,(x+7*k)*S,(y-5*k)*S),fill='#24557C')
 d.pieslice(((x-15*k)*S,(y-5*k)*S,(x+15*k)*S,(y+26*k)*S),180,360,fill='#24557C')
 d.rectangle(((x-15*k)*S,(y+8*k)*S,(x+15*k)*S,(y+11*k)*S),fill='#24557C')
def entity_icon(x,y,kind,k=1):
 if kind=='人物': person(x,y,k,True)
 elif kind in ['著作','术语']:
  box(x-16*k,y-22*k,32*k,42*k,'white',BLUE,1)
  for j in range(3):path([(x-9*k,y+(-9+j*9)*k),(x+9*k,y+(-9+j*9)*k)],BLUE,1)
  if kind=='术语':text(x,y-14*k,'制',int(13*k),PURPLE,True,'mt')
 elif kind=='地点':
  circle(x,y-8*k,13*k,'#BEEDFF',BLUE)
  d.polygon([((x-10*k)*S,(y+1*k)*S),(x*S,(y+22*k)*S),((x+10*k)*S,(y+1*k)*S)],fill=BLUE)
  circle(x,y-8*k,4*k,'white',BLUE)
 elif kind=='机构':
  d.polygon([((x-23*k)*S,(y-9*k)*S),(x*S,(y-24*k)*S),((x+23*k)*S,(y-9*k)*S)],fill='#D8C6FF',outline=BLUE)
  for dx in [-14,0,14]:box(x+(dx-3)*k,y-7*k,6*k,25*k,'white',BLUE,0)
  box(x-23*k,y+18*k,46*k,5*k,'#D8C6FF',BLUE,0)
 elif kind=='职官':
  box(x-21*k,y-13*k,42*k,31*k,'#D4F3E7',BLUE,3)
  box(x-9*k,y-22*k,18*k,9*k,'white',BLUE,1)
  path([(x-21*k,y),(x+21*k,y)],BLUE,1)
  box(x-4*k,y-4*k,8*k,9*k,'#FFD48B',BLUE,1)
 elif kind=='时间':
  box(x-21*k,y-21*k,42*k,42*k,'white',BLUE,2)
  box(x-21*k,y-21*k,42*k,12*k,'#BFE8FF',BLUE,1)
  for dx in [-10,2,12]:
   for dy in [0,11]:box(x+(dx-2)*k,y+dy*k,4*k,4*k,BLUE,None,0)
 elif kind=='事件':
  path([(x-15*k,y+22*k),(x-15*k,y-24*k)],BLUE,2)
  d.polygon([((x-14*k)*S,(y-23*k)*S),((x+21*k)*S,(y-16*k)*S),((x-14*k)*S,(y-3*k)*S)],fill='#FFD48B',outline=BLUE)
  path([(x-23*k,y+23*k),(x-5*k,y+23*k)],BLUE,2)
def graph(x,y,scale=1,labels=False):
 pp=[(-90,-12),(-46,-66),(35,-75),(100,-22),(75,55),(-15,67),(-93,59),(0,0)]
 pp=[(x+a*scale,y+b*scale) for a,b in pp]
 labs=['地点','职官','机构','事件','著作','时间','术语','人物']
 for i in range(7):
  a,b=pp[i];dx=a-x;dy=b-y;length=math.hypot(dx,dy)
  path([(x+dx/length*27*scale,y+dy/length*27*scale),(a-dx/length*24*scale,b-dy/length*24*scale)],BLUE,1,True)
 for i,(a,b) in enumerate(pp):
  entity_icon(a,b,labs[i],scale*.74)
  if labels:text(a,b+23*scale,labs[i],16,N,True,'mt')
 return pp
text(24,20,'CBDB-KG 历史人物知识图谱构建方法',32,N,True)
# left column: database, table-to-graph and independent full output
panel(24,93,536,230,'数据来源',BLUE,'#E8F7FF')
# database cylinder
box(43,162,174,107,'white',N,1,2)
d.ellipse((43*S,248*S,217*S,283*S),fill='white',outline=N,width=2*S)
d.rectangle((45*S,181*S,215*S,262*S),fill='white')
d.ellipse((43*S,146*S,217*S,182*S),fill='#CFEAFF',outline=N,width=2*S)
centered(43,196,174,'只读 CBDB 快照',19,N,True)
text(40,288,'cbdb_20261107.sqlite3',17)
for i,t in enumerate(['BIOG_MAIN','ASSOC_DATA','POSTED_TO_OFFICE_DATA','ADDR_BELONGS_DATA']):
 yy=150+i*40;box(260,yy,279,32,'white',BLUE,2);text(269,yy+5,t,16)
path([(217,218),(245,218)],N,3,True)
path([(292,323),(292,349)],N,3,True)
panel(24,349,536,421,'全量抽取 / build',GREEN,'#E6FBF4')
for i,t in enumerate(['人物','社会关系','任官','政区']):
 yy=410+i*78;mini_table(43,yy,113,[t,'…  …  …','…  …  …'],GREEN)
 # compressed source table motifs
 if i<3: pass
# cover trailing rows with correct compact 4x miniature layout
box(39,405,125,352,'#E6FBF4',None,0)
for i,t in enumerate(['人物','社会关系','任官','政区']):
 yy=410+i*68;box(43,yy,113,54,'white',GREEN,2);text(54,yy+5,t,19,N,True)
 for k in range(3):path([(54+k*31,yy+35),(76+k*31,yy+35)],'#A3CEC8',2)
 path([(156,yy+27),(177,yy+27),(210,526)],GREEN,1,True)
graph(350,519,1.12,True)
centered(190,635,346,'8 类实体 · 12 类关系',24,GREEN,True)
text(182,681,'人物身份按 c_personid 解析合并号',17)
text(182,710,'师承方向依据繁体原句判定',18)
text(182,739,'籍贯与任职按源表规则映射',18)
# split full graph before selection, explicit independent branch
path([(434,592),(548,592),(548,783),(170,783),(170,795)],GREEN,2,True)
box(24,795,536,104,'white',BLUE,6,2)
graph(92,844,.38,False)
text(161,808,'全量图谱 kg_full',26,N,True)
text(161,850,'源编号 · 源表记录 · 事实溯源',20,muted)
# middle column core selection principal scene
panel(590,93,610,527,'核心筛选与收边 / select',ORANGE,'#FFF3DF')
box(607,151,576,51,'white',ORANGE,4)
centered(607,161,576,'有师从、交往或同僚关系，且可归朝',22,N,True)
path([(456,519),(575,519),(575,176),(607,176)],N,3,True)
# social candidates visibly filtered to a bounded cohort
pp=[(635,241),(675,225),(715,247),(648,287),(691,283),(737,294)]
for a,b in [(0,1),(1,2),(0,3),(1,4),(2,4),(4,5),(3,4)]:path([pp[a],pp[b]],BLUE,2)
for i,(a,b) in enumerate(pp):person(a,b,.60,i in [1,3,4])
text(617,312,'社会连接候选',18)
path([(750,267),(784,267)],ORANGE,3,True)
text(804,225,'s(p) = d(p) + 3d_teacher(p)',20,N,True)
text(834,258,'+ 2I_work(p) + 2I_event(p)',20,N,True)
text(804,298,'d：师从、交往与同僚度数之和',18)
text(804,327,'d_teacher：师从度数',18)
text(617,362,'I_work / I_event：著作 / 历史事件参与，有则为 1，无则为 0',18)
# lower two subscenes quota and relation-bound retention
box(607,402,284,195,'white','#F5C57D',4)
text(619,411,'主要朝代配额（最大余额法）',17,N,True)
for i,(t,v) in enumerate([('宋',351),('明',272),('唐',230),('清',214),('元',85)]):
 yy=445+i*28;text(622,yy,t,17);box(652,yy+3,v/351*160,17,'#FFB13F',None,0);text(820 if v==351 else 660+v/351*160,yy,str(v),17,N,True)
box(909,402,274,195,'white','#F5C57D',4)
text(924,413,'按各朝候选人数比例分配',18)
text(924,443,'朝内按分数排序',20,N,True)
# bounded graph selected edges, not historical network
for a,b in [((935,505),(986,481)),((986,481),(1035,511)),((1035,511),(1085,481)),((986,481),(990,537))]:path([a,b],ORANGE,2)
for a,b in [(935,505),(986,481),(1035,511),(1085,481),(990,537)]:person(a,b,.56,True)
text(1100,491,'…',21,ORANGE)
text(924,558,'按关系限额收边',20,N,True)
# score output at transition
box(664,633,463,47,'#FFF0D4',ORANGE,4)
centered(664,640,463,'1,200 人 · 19,118 条三元组',26,N,True)
path([(895,620),(895,633)],N,3,True)
# normalization scene wide compact horizontal specimens
panel(590,703,610,196,'繁体转简体 / simplify',GREEN,'#E5FAF0')
box(611,766,184,63,'white',GREEN,4);centered(611,778,184,'繁體名稱',28,GREEN,True)
path([(803,798),(872,798)],GREEN,3,True)
text(800,745,'OpenCC t2s',14,GREEN,True)
box(884,766,183,63,'white',GREEN,4);centered(884,778,183,'简体名称',28,GREEN,True)
text(617,853,'仅转换显示文字 · 保留实体编号',22)
path([(895,680),(895,703)],N,3,True)
# right institutional coverage
panel(1230,93,646,542,'制度规则补入 / supplement',PURPLE,'#EFE8FF')
for xx in [1247,1560]:box(xx,152,298,158,'white',PURPLE,4)
# emperor card symbol: source fields, no fictional person
for i,t in enumerate(['STATUS','ALTNAME_DATA']):
 box(1260,164+i*32,99,25,'#E7F2FF',BLUE,1);text(1266,169+i*32,t,10,N,True)
text(1371,166,'皇帝／庙号',23,PURPLE,True)
text(1262,245,'身份含皇帝或',21)
text(1262,276,'别名类型码 14',21)
# document stack feeding biography rule only
for j in [2,1,0]:
 box(1576+j*5,166-j*4,40,51,'white',BLUE,1)
 for k in range(3):path([(1584+j*5,179+k*10-j*4),(1607+j*5,179+k*10-j*4)],BLUE,1)
text(1634,166,'二十四史专篇',23,PURPLE,True)
text(1575,245,'冻结目录 JSON',21)
text(1575,276,'唯一对齐 CBDB 编号',21)
circle(1553,357,26,'white',PURPLE);text(1553,357,'并集',19,PURPLE,True,'mm')
path([(1396,310),(1396,331),(1530,346)],PURPLE,2,True)
path([(1709,310),(1709,331),(1576,346)],PURPLE,2,True)
path([(1553,383),(1553,402)],PURPLE,2,True)
box(1247,402,611,43,'white',PURPLE,3);centered(1247,410,611,'限核心外且全量图谱中有编号的人物',22)
path([(1553,445),(1553,463)],PURPLE,2,True)
box(1348,463,408,40,'white',PURPLE,3);centered(1348,469,408,'按制度规则排序',22)
path([(1553,503),(1553,521)],PURPLE,2,True)
box(1348,521,408,43,'white',PURPLE,3);centered(1348,529,408,'从全量图谱复制事实边',23,N,True)
# normalized core follows main flow into copying
path([(1067,798),(1211,798),(1211,480),(1268,480),(1268,543),(1348,543)],N,3,True)
# existing facts independent auxiliary lane, beyond main content
path([(286,899),(286,920),(1221,920),(1221,554),(1348,554)],BLUE,2,True)
text(620,900,'全量图谱提供既有事实边',16,BLUE)
text(1250,580,'按（头名、关系、尾名）去重 · 去除头尾同名边',21)
text(1250,610,'显示层去重 · 同名异人保留不同编号',18,muted)
# core output table and compact network, counts
path([(1553,635),(1553,658)],N,3,True)
panel(1230,658,646,241,'核心子集 / kg_core',BLUE,'#E6F4FF')
text(1247,713,'kg_core/triples.csv',21,N,True)
for r in range(3):
 for c in range(3):
  box(1247+c*81,750+r*38,81,38,'#CFEAFF' if r==0 else 'white',line,0)
  centered(1247+c*81,758+r*38,81,['头实体','关系','尾实体'][c] if r==0 else '…',17,N,r==0)
text(1530,714,'19,651 条三元组',34,N,True)
text(1530,770,'19,118 筛选 ＋ 533 补入',22)
text(1530,811,'6,686 个实体 · 1,308 位人物',20)
text(1530,853,'补入 108 人 · 533 条边',23,PURPLE,True)
# bottom aligned factual summary
for x,w in [(24,536),(590,610),(1230,646)]:box(x,941,w,50,'#F0F7FF',None,2)
text(36,945,'全量图谱规模',16,N,True)
text(36,966,'732,749 个实体 · 2,992,433 条三元组',19)
text(602,945,'核心输出检验',16,N,True)
text(602,966,'头尾中文名相同的三元组为 0',19)
text(1242,945,'复现条件',16,N,True)
text(1242,966,'相同快照 ＋ 冻结目录 ＋ 代码',19)
out=Path('CBDB-KG_科学总览图_实体图标版.png')
im.save(out,dpi=(542,542))
print(out.resolve())
