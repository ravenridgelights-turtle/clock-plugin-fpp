"""Customizable clock layouts built from the same widget text styles."""
import math
from PIL import Image,ImageDraw

STYLES=('digital','flip','analog','stacked','diagonal','words','dots','ring')
ONES=('ZERO','ONE','TWO','THREE','FOUR','FIVE','SIX','SEVEN','EIGHT','NINE','TEN','ELEVEN','TWELVE','THIRTEEN','FOURTEEN','FIFTEEN','SIXTEEN','SEVENTEEN','EIGHTEEN','NINETEEN')

def words(n):return ONES[n] if n<20 else ('TWENTY','THIRTY','FORTY','FIFTY')[n//10-2]+(' '+ONES[n%10] if n%10 else '')


# Layout uses integer, half-open cells. Keep in sync with assets/clock-widgets.js.
def has_period(w):
    if not w.get('clockShowAmPm') or not w.get('textStyles',{}).get('ampm',{}).get('visible',True):
        return False
    if w.get('style') not in ('digital','dots','ring'):
        return True
    value=w.get('textStyles',{}).get('value',{}).get('text','')
    return '{ampm}' not in (value+' '+w.get('textTemplate','')).lower()


def caption_style(w,key,side=False):
    from .render import part_style
    # A fixed size or effect margin intended for the digits can swallow a short label.
    return part_style(dict(w,fontSize=0,textSizing='fit',minFont=1,maxFont=0,align='center',
        textPadding=0,textOffsetX=0,textOffsetY=0,verticalAlign='middle',wrapText=side,
        effectFit='clip',letterSpacing=0,wordSpacing=0,textWidth=100,integerScale=False),key)


def period_size(w,width,height):
    s=w.get('textStyles',{}).get('ampm',{})
    h=min(height,s.get('partHeight') or max(7,w['h']*2//5))
    return min(width,s.get('partWidth') or max(12,h*2)),h


def display_layers(config):
    """A detached period shares its parent's visibility, timing and place in the layer stack."""
    for w in config['widgets']:
        yield w
        if (w['type']!='clock' or w.get('hidden') or w.get('clockAmPmPosition')!='free'
                or not has_period(w)):
            continue
        a,b=period_size(w,config['width'],config['height'])
        yield dict(w,id=w['id']+':ampm',_period=True,background='',w=a,h=b,
                   x=min(w.get('clockAmPmX',0),config['width']-a),
                   y=min(w.get('clockAmPmY',0),config['height']-b),
                   widgetAngle=0,layerRotate=0,layerScale=100,layerFlipX=False,layerFlipY=False,
                   layerAnimate=False,layerX=0,layerY=0)


def inline_width(w,value,height):
    from .render import part_style,run_width,text_height,text_font,size_reference
    from .text_effects import insets
    s=part_style(w,'value')
    if w['style']=='dots' and 'value' not in w.get('textStyles',{}):s['font']='dots'
    left,right,top,bottom,*_=insets(s,height)
    pad=2*s.get('textPadding',0)
    h=text_height(s,max(1,height-top-bottom-pad))
    return left+right+pad+max(run_width(t,s,text_font(s),h) for t in {value,size_reference(value,s)})


def layout(w,date,weather,period,seconds,value=''):
    width,height=w['w'],w['h']
    sides={k:[] for k in ('top','bottom','left','right')}
    styles=w.get('textStyles',{})
    for key,text,edge in [('date',date,w.get('clockDatePosition','bottom')),
                          ('weather',weather,w.get('clockWeatherPosition','bottom')),
                          ('second',seconds,'bottom')]:
        if text and styles.get(key,{}).get('visible',True):
            sides[edge].append((key,text))
    cells=[]
    x=y=0
    # Leave at least one row and one column for the face, even on tiny widgets.
    rows=sum(bool(sides[k]) for k in ('top','bottom'))
    if rows:
        band=min((height-1)//rows, max(7,height//4), max(1,(height-5)//rows))
        for edge in ('top','bottom'):
            group=sides[edge]
            if not group or not band:continue
            weights=[max(3,len(text)) for key,text in group]
            used=0
            for (key,text),units in zip(group,weights):
                start=used*width//sum(weights)
                used+=units
                cells.append((key,text,(start,y if edge=='top' else y+height-band,
                                       used*width//sum(weights)-start,band),False))
            if edge=='top':y+=band
            height-=band
    limit=width//(2+int(bool(sides['left']) and bool(sides['right'])))
    for edge in ('left','right'):
        group=sides[edge]
        if not group or not limit:continue
        span=min(limit,max(12,max(len(text) for _,text in group)*max(4,min(8,height//3))))
        for i,(key,text) in enumerate(group):
            start=i*height//len(group)
            cells.append((key,text,(x if edge=='left' else x+width-span,y+start,span,
                                    (i+1)*height//len(group)-start),True))
        if edge=='left':x+=span
        width-=span
    pos=w.get('clockAmPmPosition','inline')
    if has_period(w) and pos!='free' and width>=2:
        style=styles.get('ampm',{})
        if pos=='inline':
            # Share the baseline and keep the two runs together on wide canvases.
            h=min(height,style.get('partHeight') or height)
            digits=8 if w.get('seconds') else 5
            simple=w['style'] in ('digital','dots') and not w.get('textTemplate') and not styles.get('value',{}).get('text')
            size=min(height,w.get('fontSize') or height)
            separate=any(key in styles for key in ('hour','minute','separator','second'))
            natural=inline_width(w,value,height) if simple and value and not separate else digits*size
            want=style.get('partWidth') or max(10,min(h,style.get('fontSize') or size)*2)
            if simple and not style and value:
                from .render import run_width,text_font
                want=run_width(period,w,text_font(w),size)
            a=style.get('partWidth') or min(want,max(9,width*2//(digits+1)))
            if simple and width>natural+a+1:
                spare=width-natural-a-1
                x+=dict(left=0,right=spare).get(w.get('align'),spare//2)
                width-=spare
            a=min(width-1,a)
            top=(height-h)//2
        else:
            a,h=period_size(w,width-1,height)
            top=0 if pos.startswith('top') else height-h if pos.startswith('bottom') else (height-h)//2
        left=pos.lower().endswith('left')
        cells.append(('ampm',period,(x if left else x+width-a,y+top,a,h),False))
        shift=a+int(width>a+1)
        if left:x+=shift
        width-=shift
    return (x,y,width,height),cells


def paint(canvas,w,now,config,weather):
    from .render import paint_text,part_style,content,shown_content,calendar_date,rgb
    period='AM' if now.hour<12 else 'PM'
    if w.get('_period'):
        paint_text(canvas,period,caption_style(w,'ampm'))
        return
    style=w['style']
    date=calendar_date(w,now) if w.get('clockShowDate') else ''
    temp=content(dict(w,type='temperature'),now,weather,config['timezone']) if w.get('clockShowWeather') else ''
    seconds=f'{now.second:02}' if w.get('seconds') and style in ('stacked','diagonal','words') else ''
    value=shown_content(w,now,weather,config['timezone']) if style in ('digital','dots','ring') else ''
    (ox,oy,width,body),cells=layout(w,date,temp,period,seconds,value)
    inline=any(k=='ampm' for k,*_ in cells) and w.get('clockAmPmPosition','inline')=='inline'
    tile=canvas if (width,body)==canvas.size else Image.new('RGBA',(width,body))
    d=ImageDraw.Draw(tile)
    height=body
    hour=now.hour if w.get('hour24') else now.hour%12 or 12
    hh=f'{hour:02}' if w.get('hour24') or w.get('clockLeadingZero') else str(hour)
    minute=f'{now.minute:02}'
    def text(value,rect,part='value',settings=None):
        x,y,ww,h=rect;setting=part_style(w,part)
        if inline and part=='value' and style in ('digital','dots'):setting['align']='right'
        if ww<1 or h<1:return
        if not setting.get('visible',True):return
        if settings:setting.update(settings)
        area=Image.new('RGBA',(max(1,ww),max(1,h)));paint_text(area,value,setting);tile.alpha_composite(area,(x,y))
    def digits(rect):
        x,y,ww,h=rect
        if w.get('textTemplate') or not any(key in w.get('textStyles',{}) for key in ('hour','minute','separator','second')):
            text(value,rect,'value',dict(font='dots') if style=='dots' and 'value' not in w.get('textStyles',{}) else None)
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

    if tile is not canvas:canvas.alpha_composite(tile,(ox,oy))
    for key,label,(x,y,bw,bh),side in cells:
        if bw<1 or bh<1:continue
        setting=caption_style(w,key,side)
        if inline and key=='ampm' and key not in w.get('textStyles',{}):setting['align']='left'
        area=Image.new('RGBA',(bw,bh))
        paint_text(area,label,setting)
        canvas.alpha_composite(area,(x,y))
