"""Small procedural shapes with crisp, resolution-independent polygon masks."""
import math
from PIL import ImageDraw
KINDS=('circle','square','triangle','diamond','star','heart','tree','snowflake','hexagon')


def points(kind,width,height):
 if kind=='square':return [(0,0),(width,0),(width,height),(0,height)]
 if kind=='triangle':return [(width/2,0),(width,height),(0,height)]
 if kind=='diamond':return [(width/2,0),(width,height/2),(width/2,height),(0,height/2)]
 if kind=='tree':return [(width/2,0),(width*.9,height*.72),(width*.6,height*.72),(width*.6,height),(width*.4,height),(width*.4,height*.72),(width*.1,height*.72)]
 if kind=='heart':
  return [(width*(.5+math.sin(i*math.pi/32)**3*.48),height*(.48-(13*math.cos(i*math.pi/32)-5*math.cos(i*math.pi/16)-2*math.cos(3*i*math.pi/32)-math.cos(i*math.pi/8))/34)) for i in range(64)]
 n=10 if kind=='star' else 24 if kind=='snowflake' else 6 if kind=='hexagon' else 64
 return [(width/2+math.sin(i*math.pi*2/n)*width/2*(.45 if kind in ('star','snowflake') and i%2 else 1),height/2-math.cos(i*math.pi*2/n)*height/2*(.45 if kind in ('star','snowflake') and i%2 else 1)) for i in range(n)]


def paint(im,w):
 pts=points(w.get('shape','star'),im.width,im.height);d=ImageDraw.Draw(im)
 if w.get('shapeFilled',True):
  for y in range(im.height):
   crossing=[]
   for i,(ax,ay) in enumerate(pts):
    bx,by=pts[(i+1)%len(pts)]
    if (ay<=y+.5<by) or (by<=y+.5<ay):crossing.append(ax+(y+.5-ay)*(bx-ax)/(by-ay))
   crossing.sort()
   for a,b in zip(crossing[::2],crossing[1::2]):
    left=max(0,math.ceil(a-.5));right=min(im.width-1,math.ceil(b-.5)-1)
    if left<=right:d.line((left,y,right,y),fill=w['color'])
 else:
  d.line([(max(0,min(im.width-1,math.floor(x+.5))),max(0,min(im.height-1,math.floor(y+.5)))) for x,y in pts+[pts[0]]],fill=w['color'],width=w.get('shapeThickness',1))
