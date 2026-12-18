"""Customizable clock layouts built from the same widget text styles."""
import math
from PIL import Image,ImageDraw

STYLES=('digital','flip','analog','stacked','diagonal','words','dots','ring')
ONES=('ZERO','ONE','TWO','THREE','FOUR','FIVE','SIX','SEVEN','EIGHT','NINE','TEN','ELEVEN','TWELVE','THIRTEEN','FOURTEEN','FIFTEEN','SIXTEEN','SEVENTEEN','EIGHTEEN','NINETEEN')

def words(n):return ONES[n] if n<20 else ('TWENTY','THIRTY','FORTY','FIFTY')[n//10-2]+(' '+ONES[n%10] if n%10 else '')


def paint(tile,w,now,config,weather):
 from .render import paint_text,part_style,content,shown_content
 width,height=tile.size;d=ImageDraw.Draw(tile);style=w['style'];date_h=max(1,height//6) if w.get('clockShowDate') else 0;weather_h=max(1,height//6) if w.get('clockShowWeather') else 0;body=max(1,height-date_h-weather_h);hour=now.hour if w.get('hour24') else now.hour%12 or 12;hh=f'{hour:02}' if w.get('hour24') or w.get('clockLeadingZero') else str(hour);minute=f'{now.minute:02}'
 def text(value,rect,part='value',settings=None):
  x,y,ww,h=rect;setting=part_style(w,part)
  if not setting.get('visible',True):return
  if settings:setting.update(settings)
  area=Image.new('RGBA',(max(1,ww),max(1,h)));paint_text(area,value,setting);tile.alpha_composite(area,(x,y))
 if style=='stacked':
  text(hh,(0,0,width,body//2),'hour');text(minute,(0,body//2,width,body-body//2),'minute')
 elif style=='diagonal':
  pad=max(1,min(width,height)//20);text(hh,(pad,pad,max(1,width*3//5),max(1,body*3//5)),'hour');text(minute,(width*2//5,body*2//5,max(1,width*3//5-pad),max(1,body*3//5-pad)),'minute');d.line((width//8,body-1,width*7//8,0),fill=w.get('dimColor','#17283d'),width=max(1,min(width,height)//64))
 elif style=='words':
  text(words(hour),(0,0,width,body//2),'hour');text(('OH ' if now.minute<10 else '')+words(now.minute),(0,body//2,width,body-body//2),'minute')
 elif style=='dots':text(shown_content(w,now,weather,config['timezone']),(0,0,width,body),'value',None if 'value' in w.get('textStyles',{}) else dict(font='dots'))
 elif style=='ring':
  cx,cy=width/2,body/2;radius=max(1,min(cx,cy)-1)
  for i in range(60):
   angle=i*math.pi/30;x=math.floor(cx+math.sin(angle)*radius);y=math.floor(cy-math.cos(angle)*radius);d.rectangle((x,y,x+max(0,width//128),y+max(0,body//64)),fill=w['color'] if i<=now.second else w.get('dimColor','#17283d'))
  text(shown_content(w,now,weather,config['timezone']),(width//8,body//3,width*3//4,max(1,body//3)),'value')
 else:text(shown_content(w,now,weather,config['timezone']),(0,0,width,body),'value')
 if w.get('clockShowAmPm'):text(now.strftime('%p'),(width*3//4,body*3//4,max(1,width//4),max(1,body//4)),'ampm')
 if date_h:text(now.strftime(w.get('clockDateFormat','%a %b %d')),(0,body,width,date_h),'date')
 if weather_h:text(content(dict(type='temperature'),now,weather,config['timezone']),(0,body+date_h,width,weather_h),'weather')
