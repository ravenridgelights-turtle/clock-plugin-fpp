"""Customizable clock layouts built from the same widget text styles."""
import math
from PIL import Image,ImageDraw

STYLES=('digital','flip','analog','stacked','diagonal','words','dots','ring')
ONES=('ZERO','ONE','TWO','THREE','FOUR','FIVE','SIX','SEVEN','EIGHT','NINE','TEN','ELEVEN','TWELVE','THIRTEEN','FOURTEEN','FIFTEEN','SIXTEEN','SEVENTEEN','EIGHTEEN','NINETEEN')

def words(n):return ONES[n] if n<20 else ('TWENTY','THIRTY','FORTY','FIFTY')[n//10-2]+(' '+ONES[n%10] if n%10 else '')


def paint(tile,w,now,config,weather):
 from .render import paint_text,part_style,content,shown_content,calendar_date,rgb
 width,height=tile.size;d=ImageDraw.Draw(tile);style=w['style'];date_h=max(1,height//6) if w.get('clockShowDate') else 0;weather_h=max(1,height//6) if w.get('clockShowWeather') else 0;extra_seconds=w.get('seconds') and style in ('stacked','diagonal','words')
 caption_h=max(1,height//6) if w.get('clockShowAmPm') or extra_seconds else 0
 body=max(1,height-date_h-weather_h-caption_h);hour=now.hour if w.get('hour24') else now.hour%12 or 12;hh=f'{hour:02}' if w.get('hour24') or w.get('clockLeadingZero') else str(hour);minute=f'{now.minute:02}'
 def text(value,rect,part='value',settings=None):
  x,y,ww,h=rect;setting=part_style(w,part)
  if not setting.get('visible',True):return
  if settings:setting.update(settings)
  area=Image.new('RGBA',(max(1,ww),max(1,h)));paint_text(area,value,setting);tile.alpha_composite(area,(x,y))
 def digits(rect):
  x,y,ww,h=rect
  if w.get('textTemplate') or not any(key in w.get('textStyles',{}) for key in ('hour','minute','separator','second')):
   text(shown_content(w,now,weather,config['timezone']),rect,'value',dict(font='dots') if style=='dots' and 'value' not in w.get('textStyles',{}) else None)
   return
  sep=('separator',w.get('timeSeparator',':'))
  items=[('hour',hh),sep,('minute',minute)]
  if w.get('seconds'):items.extend([sep,('second',f'{now.second:02}')])
  items=[(key,v) for key,v in items if part_style(w,key).get('visible',True)]
  total=sum(1 if key=='separator' else 2 for key,v in items)
  units=0
  for key,v in items:
   left=units*ww//total;units+=1 if key=='separator' else 2
   text(v,(x+left,y,units*ww//total-left,h),key,dict(font='dots') if style=='dots' and key not in w.get('textStyles',{}) else None)
 if style=='stacked':
  text(hh,(0,0,width,body//2),'hour');text(minute,(0,body//2,width,body-body//2),'minute')
 elif style=='diagonal':
  pad=max(1,min(width,height)//20);text(hh,(pad,pad,max(1,width*3//5),max(1,body*3//5)),'hour');text(minute,(width*2//5,body*2//5,max(1,width*3//5-pad),max(1,body*3//5-pad)),'minute');d.line((width//8,body-1,width*7//8,0),fill=w.get('dimColor','#17283d'),width=max(1,min(width,height)//64))
 elif style=='words':
  text(words(hour),(0,0,width,body//2),'hour');text(('OH ' if now.minute<10 else '')+words(now.minute),(0,body//2,width,body-body//2),'minute')
 elif style == 'analog':
     cx, cy = (tile.width-1)/2, (body-1)/2
     r = max(1, min(cx, cy)-1)
     d.ellipse((cx-r, cy-r, cx+r, cy+r), outline=rgb(w['dimColor']))
     for i in range(12):
         a = i*math.pi/6
         d.point((round(cx+math.sin(a)*(r-1)), round(cy-math.cos(a)*(r-1))), fill=rgb(w['color']))
     for value, radius, c in [(now.hour%12+now.minute/60, r*.53, w['color']),
                               (now.minute/5+now.second/300, r*.8, w['color'])] + (
                                   [(now.second/5, r*.9, w['accent'])] if w.get('seconds') else []):
         a = value*math.pi/6
         d.line((cx, cy, round(cx+math.sin(a)*radius), round(cy-math.cos(a)*radius)), fill=rgb(c))
 elif style == 'flip':
     parts = content(w, now, weather, config['timezone']).split(':')
     gap, cw = 2, max(1, (tile.width-(len(parts)-1)*2)//len(parts))
     for i, part in enumerate(parts):
         card = Image.new('RGBA', (cw, body), rgb(w['dimColor'])+(255,))
         paint_text(card, part, part_style(w,('hour','minute','second')[i]))
         ImageDraw.Draw(card).line((0, body//2, cw-1, body//2), fill=rgb(w.get('background') or config['background']))
         tile.paste(card, (i*(cw+gap), 0))
 elif style=='ring':
  cx,cy=width/2,body/2;radius=max(1,min(cx,cy)-1)
  for i in range(60):
   angle=i*math.pi/30;x=math.floor(cx+math.sin(angle)*radius);y=math.floor(cy-math.cos(angle)*radius);d.rectangle((x,y,x+max(0,width//128),y+max(0,body//64)),fill=w['color'] if i<=now.second else w.get('dimColor','#17283d'))
  digits((width//8,body//3,width*3//4,max(1,body//3)))
 else:digits((0,0,width,body))
 if caption_h:
  split=width//2 if extra_seconds and w.get('clockShowAmPm') else width
  if extra_seconds:text(f'{now.second:02}',(0,body,split,caption_h),'second')
  start=split if extra_seconds else 0
  if w.get('clockShowAmPm'):text('AM' if now.hour<12 else 'PM',(start,body,width-start,caption_h),'ampm')
  body+=caption_h
 if date_h:text(calendar_date(w,now),(0,body,width,date_h),'date')
 if weather_h:text(content(dict(w,type='temperature'),now,weather,config['timezone']),(0,body+date_h,width,weather_h),'weather')
