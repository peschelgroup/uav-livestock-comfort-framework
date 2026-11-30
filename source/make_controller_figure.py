from pathlib import Path
import math
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor,Color,white,black
import pypdfium2 as pdfium
from pypdf import PdfReader,PdfWriter
F=Path(__file__).resolve().parents[1]/'figures'
INK=HexColor('#171717');GRAY=HexColor('#777777');GRID=HexColor('#dddddd')
COLORS=[black,HexColor('#555555'),HexColor('#888888')];DASH=[[],[7,3],[1.5,3]]
ENDS=[math.sqrt(.392**2-.15**2+.25**2),.5,.6]
def label(c,x,y,s,size=13):c.setFillColor(INK);c.setFont('Helvetica',size);c.drawString(x,y,s)
def line(c,x1,y1,x2,y2,dash=None,width=1.6):c.setStrokeColor(INK);c.setLineWidth(width);c.setDash(*(dash or []));c.line(x1,y1,x2,y2);c.setDash()
def arrow(c,x1,y1,x2,y2):
 line(c,x1,y1,x2,y2);a=math.atan2(y2-y1,x2-x1);p=c.beginPath();p.moveTo(x2,y2)
 for da in [2.65,-2.65]:p.lineTo(x2+7*math.cos(a+da),y2+7*math.sin(a+da))
 p.close();c.setFillColor(INK);c.drawPath(p,fill=1,stroke=0)
def box(c,x,y,w,h,title,body):
 c.setFillColor(white);c.setStrokeColor(INK);c.setLineWidth(1.3);c.roundRect(x,y,w,h,6,fill=1)
 label(c,x+12,y+h-24,title,16)
 for i,s in enumerate(body):label(c,x+12,y+h-46-18*i,s,13)
def plot(c,x,y,w,h,xlim,ylim,xticks,yticks,xlabel,ylabel,series):
 X=lambda v:x+(v-xlim[0])/(xlim[1]-xlim[0])*w;Y=lambda v:y+(v-ylim[0])/(ylim[1]-ylim[0])*h
 c.saveState();p=c.beginPath();p.rect(x,y,w,h);c.clipPath(p,stroke=0)
 c.setStrokeColor(GRID);c.setLineWidth(.5)
 for v in yticks:c.line(x,Y(v),x+w,Y(v))
 for xx,yy,idx in series:
  c.setStrokeColor(COLORS[idx]);c.setDash(*DASH[idx]);c.setLineWidth(1.8);p=c.beginPath()
  for j,(a,b) in enumerate(zip(xx,yy)):
   if j==0:p.moveTo(X(a),Y(b))
   else:p.lineTo(X(a),Y(b))
  c.drawPath(p)
 c.restoreState();c.setStrokeColor(INK);c.setLineWidth(.8);c.rect(x,y,w,h)
 c.setFont('Helvetica',12);c.setFillColor(INK)
 for v in xticks:c.drawCentredString(X(v),y-17,f'{v:g}')
 for v in yticks:c.drawRightString(x-7,Y(v)-4,f'{v:g}')
 c.setFont('Helvetica',13);c.drawCentredString(x+w/2,y-37,xlabel)
 c.saveState();c.translate(x-43,y+h/2);c.rotate(90);c.drawCentredString(0,0,ylabel);c.restoreState()
def legend(c,y,names):
 for i,(x,s) in enumerate(zip([58,255,452],names)):
  c.setStrokeColor(COLORS[i]);c.setDash(*DASH[i]);c.setLineWidth(1.8);c.line(x,y,x+27,y);c.setDash();label(c,x+34,y-4,s,12)
def save(c,path):
 c.save();doc=pdfium.PdfDocument(str(path));doc[0].render(scale=1.7).to_pil().save(path.with_suffix('.png'))
LIGHT=HexColor('#f7f7f7')
def center(c,x,y,s,size=14,bold=False):
 c.setFont('Helvetica-Bold' if bold else 'Helvetica',size);c.setFillColor(INK);c.drawCentredString(x,y,s)
def oldbox(c,x,y,w,h,title,body=[]):
 c.setFillColor(LIGHT);c.setStrokeColor(HexColor('#555555'));c.setLineWidth(1.1);c.roundRect(x,y,w,h,6,fill=1,stroke=1)
 center(c,x+w/2,y+h-25,title,15,True)
 for i,s in enumerate(body):center(c,x+w/2,y+h-51-20*i,s,14)
p=F/'Figure_5.pdf';c=canvas.Canvas(str(p),pagesize=(640,520))
c.setStrokeColor(HexColor('#888888'));c.setFillColor(white);c.roundRect(10,120,620,390,7,fill=1)
oldbox(c,225,400,190,80,'OBSERVE',['Stopped and monitoring'])
oldbox(c,225,270,190,80,'APPROACH',['Arrival speed rule'])
oldbox(c,225,140,190,80,'HOLD',['Stopped at endpoint'])
oldbox(c,25,260,170,100,'RETREAT',['Brake, then withdraw','Stop and reassess'])
oldbox(c,445,270,165,80,'END',['No further approach'])
arrow(c,320,400,320,350);label(c,333,373,'Clear inputs',13)
arrow(c,320,270,320,220);label(c,333,243,'Arrived and stopped',12)
arrow(c,225,310,195,310)
line(c,225,180,110,180);arrow(c,110,180,110,260)
label(c,118,237,'Adverse change',12)
line(c,110,360,110,440,[5,3]);arrow(c,110,440,225,440)
label(c,32,467,'Retreat complete',12)
arrow(c,415,310,445,310)
save(c,p)
reader=PdfReader(p);page=reader.pages[0]
page.mediabox.lower_left=(0,110);page.cropbox.lower_left=(0,110)
writer=PdfWriter();writer.add_page(page)
with p.open('wb') as f:writer.write(f)
doc=pdfium.PdfDocument(p);doc[0].render(scale=1.7).to_pil().save(p.with_suffix('.png'))
