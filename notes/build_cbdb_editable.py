from pathlib import Path
import math
from functools import wraps
from pptx import Presentation
from pptx.util import Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN, MSO_AUTO_SIZE
from pptx.enum.chart import XL_CHART_TYPE, XL_TICK_MARK, XL_TICK_LABEL_POSITION
from pptx.chart.data import CategoryChartData
from pptx.oxml.xmlchemy import OxmlElement
from PIL import ImageFont

OUTPUT=Path('CBDB-KG_总览图_可编辑.pptx')
prs=Presentation()
prs.slide_width=Pt(950)
prs.slide_height=Pt(475)
slide=prs.slides.add_slide(prs.slide_layouts[6])
slide.background.fill.solid()
slide.background.fill.fore_color.rgb=RGBColor(255,255,255)
count=0

def py(y):
 y=y/2
 if y>=941: y-=44
 elif y>=90: y-=26
 return y*.5

def px(x):return x*.25

def color(c):return RGBColor.from_string({'white':'FFFFFF'}.get(c,c.lstrip('#')))

def style(sh,fill=None,outline=None,width=0):
 if hasattr(sh,'fill'):
  if fill:
   sh.fill.solid();sh.fill.fore_color.rgb=color(fill)
  else:sh.fill.background()
 if outline:
  sh.line.color.rgb=color(outline);sh.line.width=Pt(max(.25,width*.25))
 else:sh.line.fill.background()
 effect_list=OxmlElement('a:effectLst')
 sh._element.spPr.append(effect_list)
 for effect_ref in sh._element.xpath('./p:style/a:effectRef'):
  effect_ref.set('idx','0')
 return sh

def name(sh,prefix):
 global count
 count+=1;sh.name=f'{prefix}_{count:04d}'
 return sh

class NativeDraw:
 def rounded_rectangle(self,xy,radius=0,fill=None,outline=None,width=1):
  x1,y1,x2,y2=xy
  sh=slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,Pt(px(x1)),Pt(py(y1)),Pt(px(x2-x1)),Pt(py(y2)-py(y1)))
  if radius:
   sh.adjustments[0]=min(.5,radius/min(x2-x1,y2-y1))
  name(style(sh,fill,outline,width),'框')
 def rectangle(self,xy,fill=None,outline=None,width=1):self.rounded_rectangle(xy,0,fill,outline,width)
 def ellipse(self,xy,fill=None,outline=None,width=1):
  x1,y1,x2,y2=xy
  sh=slide.shapes.add_shape(MSO_SHAPE.OVAL,Pt(px(x1)),Pt(py(y1)),Pt(px(x2-x1)),Pt(py(y2)-py(y1)))
  name(style(sh,fill,outline,width),'椭圆')
 def polygon(self,points,fill=None,outline=None,width=1):
  pts=[(px(x),py(y)) for x,y in points]
  fb=slide.shapes.build_freeform(pts[0][0]*12700,pts[0][1]*12700)
  fb.add_line_segments([(x*12700,y*12700) for x,y in pts[1:]],close=True)
  sh=fb.convert_to_shape();name(style(sh,fill,outline,width),'矢量轮廓')
 def pieslice(self,xy,start,end,fill=None,outline=None,width=1):
  x1,y1,x2,y2=xy;cx=(x1+x2)/2;cy=(y1+y2)/2
  pts=[(cx,cy)]
  for i in range(25):
   a=math.radians(start+(end-start)*i/24)
   pts.append((cx+(x2-x1)/2*math.cos(a),cy+(y2-y1)/2*math.sin(a)))
  self.polygon(pts,fill,outline,width)
 def line(self,pts,fill=None,width=1,joint=None):
  for (x1,y1),(x2,y2) in zip(pts,pts[1:]):
   sh=slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Pt(px(x1)),Pt(py(y1)),Pt(px(x2)),Pt(py(y2)))
   name(style(sh,None,fill,width),'连接线')
 def text(self,xy,t,font,fill,anchor=None,spacing=None):
  x,y=xy;bbox=font.getbbox(t);w=font.getlength(t);z=font.size
  if anchor and anchor[0]=='m':x-=w/2
  if anchor=='mm':top=y-(bbox[3]-bbox[1])/2
  elif anchor and anchor.endswith('t'):top=y
  else:top=y+bbox[1]
  h=max((bbox[3]-bbox[1])+z*.45,z*1.4)
  top_pt=py(top)-z*.25*.13
  height_pt=min(px(h),475-top_pt)
  sh=slide.shapes.add_textbox(Pt(px(x)),Pt(top_pt),Pt(px(w)+8),Pt(height_pt))
  tf=sh.text_frame;tf.clear();tf.margin_left=0;tf.margin_right=0;tf.margin_top=0;tf.margin_bottom=0
  tf.word_wrap=False
  tf.auto_size=MSO_AUTO_SIZE.NONE
  tf.vertical_anchor=MSO_ANCHOR.TOP
  p=tf.paragraphs[0];p.space_before=0;p.space_after=0
  p.line_spacing=1.0
  run=p.add_run();run.text=t
  run.font.name='Microsoft YaHei';run.font.size=Pt(z*.25);run.font.bold='bd' in str(font.path)
  run.font.color.rgb=color(fill)
  rpr=run._r.get_or_add_rPr()
  for tag in ['a:ea','a:cs']:
   el=OxmlElement(tag);el.set('typeface','Microsoft YaHei');rpr.append(el)
  name(sh,'标题' if '构建方法' in t else '文字')

d=NativeDraw()

def native_table():
 table_shape=slide.shapes.add_table(4,3,Pt(1247*.5),Pt(py(748*2)),Pt(243*.5),Pt(136*.5))
 name(table_shape,'核心CSV表')
 table=table_shape.table
 table.first_row=False
 table.horz_banding=False
 table._tbl.tblPr.find('{http://schemas.openxmlformats.org/drawingml/2006/main}tableStyleId').text='{00000000-0000-0000-0000-000000000000}'
 for r in range(4):
  for c in range(3):
   cell=table.cell(r,c);cell.text=['头实体','关系','尾实体'][c] if r==0 else '…'
   cell.fill.solid();cell.fill.fore_color.rgb=color('#CFEAFF' if r==0 else '#FFFFFF')
   cell.margin_left=0;cell.margin_right=0;cell.margin_top=0;cell.margin_bottom=0
   cell.vertical_anchor=MSO_ANCHOR.MIDDLE
   cell.text_frame.auto_size=MSO_AUTO_SIZE.NONE
   p=cell.text_frame.paragraphs[0];p.alignment=PP_ALIGN.CENTER
   for run in p.runs:
    run.font.name='Microsoft YaHei';run.font.size=Pt(8.5);run.font.bold=r==0;run.font.color.rgb=color('#082D62')
   tcpr=cell._tc.get_or_add_tcPr()
   for side in ['L','R','T','B']:
    for old_line in tcpr.findall('{http://schemas.openxmlformats.org/drawingml/2006/main}ln'+side):
     tcpr.remove(old_line)
    ln=OxmlElement('a:ln'+side);ln.set('w','6350')
    solid=OxmlElement('a:solidFill');rgb=OxmlElement('a:srgbClr');rgb.set('val','A8D6F2');solid.append(rgb);ln.append(solid)
    dash=OxmlElement('a:prstDash');dash.set('val','solid');ln.append(dash)
    tcpr.append(ln)

def native_quota_chart():
 data=CategoryChartData();data.categories=['宋','明','唐','清','元'];data.add_series('配额',[351,272,230,214,85])
 sh=slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED,Pt(652*.5),Pt(py(445*2)),Pt(160*.5),Pt(140*.5),data)
 name(sh,'朝代配额图');ch=sh.chart;ch.has_legend=False;ch.has_title=False
 ch.chart_style=2
 plot=ch.plots[0];plot.gap_width=65
 plot.series[0].format.fill.solid();plot.series[0].format.fill.fore_color.rgb=color('#FFB13F');plot.series[0].format.line.fill.background()
 plot.series[0].format._element.get_or_add_spPr().append(OxmlElement('a:effectLst'))
 for ax in [ch.category_axis,ch.value_axis]:
  ax.visible=False;ax.has_major_gridlines=False;ax.major_tick_mark=XL_TICK_MARK.NONE;ax.minor_tick_mark=XL_TICK_MARK.NONE
  ax.tick_label_position=XL_TICK_LABEL_POSITION.NONE
 ch.category_axis.reverse_order=True;ch.value_axis.minimum_scale=0;ch.value_axis.maximum_scale=351
 pa=ch._chartSpace.chart.plotArea
 layout=pa.find('{http://schemas.openxmlformats.org/drawingml/2006/chart}layout')
 if layout is None:layout=OxmlElement('c:layout');pa.insert(0,layout)
 ml=OxmlElement('c:manualLayout')
 for tag,val in [('layoutTarget','inner'),('xMode','edge'),('yMode','edge'),('wMode','factor'),('hMode','factor'),('x','0'),('y','0'),('w','1'),('h','1')]:
  e=OxmlElement('c:'+tag);e.set('val',val);ml.append(e)
 layout.append(ml)

src=Path('draw_cbdb_overview_compact.py').read_text(encoding='utf-8')
src=src.replace("im=Image.new('RGB',(W*S,H*S),'white'); d=ImageDraw.Draw(im)",'')
# Remove obscured trial-table objects from the original raster construction.
a=src.index("for i,t in enumerate(['人物','社会关系','任官','政区']):")
b=src.index("for i,t in enumerate(['人物','社会关系','任官','政区']):",a+10)
src=src[:a]+src[b:]
a=src.index('for r in range(4):\n for c in range(3):')
b=src.index("text(1530,714,",a)
src=src[:a]+'native_table()\n'+src[b:]
src=src.replace("yy=445+i*28;text(622,yy,t,17);box(652,yy+3,v/351*160,17,'#FFB13F',None,0);text(820 if v==351 else 660+v/351*160,yy,str(v),17,N,True)","yy=445+i*28;text(622,yy,t,17);text(820 if v==351 else 660+v/351*160,yy,str(v),17,N,True)")
src=src.replace("box(909,402,274,195", "native_quota_chart()\nbox(909,402,274,195")
# Group atomic icons while retaining all their editable vector children.
pos=src.index("text(24,20,'CBDB-KG")
wrappers='''
def grouped_icon(fn):
 @wraps(fn)
 def grouped(*args,**kwargs):
  before=set(s.shape_id for s in slide.shapes)
  result=fn(*args,**kwargs)
  children=[s for s in slide.shapes if s.shape_id not in before]
  if children:
   gr=slide.shapes.add_group_shape(children)
   name(gr,fn.__name__)
  return result
 return grouped
for fn_name in ['person','entity_icon','gear','search','triple_glyph','ordered_list','graph']:
 globals()[fn_name]=grouped_icon(globals()[fn_name])
'''
src=src[:pos]+wrappers+src[pos:]
src=src[:src.index("out=Path(")]
exec(compile(src,'approved_compact_figure','exec'))
slide.notes_slide.notes_text_frame.text='CBDB-KG overview. Reconstructed from the approved compact PNG. Source authority: manuscript sections 2.1–2.6 and Table 5, cbdb_20261107. All artwork consists of native editable text, shapes, freeforms and line segments. CSV miniature is a native table. Quotas are a native chart with embedded data. Routed arrows use editable free line segments, so endpoints may require adjustment after moving icons. Composite icons are grouped and can be ungrouped. Fonts are Microsoft YaHei, not embedded.'
prs.save(OUTPUT)
print(OUTPUT.resolve())
print('Top-level objects',len(slide.shapes))

