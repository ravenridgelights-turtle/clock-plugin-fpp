"""Small RGB frames rendered without a browser; fonts are local and offline."""
import json
import math
import unicodedata
import bisect
import re
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .config import FONT_FILES, animated, target_date, zone
from .image_resize import composite_visible
from .sports import ticker_text
from .font_coverage import safe_text
from . import emoji
from . import countdown as countdown_api
from . import text_effects
from . import widget_effects, layers as layer_effects
from .weather import condition

from .layout import RULES, EPSILON

GLYPHS = json.loads((Path(__file__).parent.parent / 'assets/glyphs.json').read_text())
SEGMENTS = {
    'a': [(2, 0), (7, 0), (8, 1), (7, 2), (2, 2), (1, 1)],
    'b': [(8, 2), (9, 3), (9, 7), (8, 8), (7, 7), (7, 3)],
    'c': [(8, 9), (9, 10), (9, 14), (8, 15), (7, 14), (7, 10)],
    'd': [(2, 15), (7, 15), (8, 16), (7, 17), (2, 17), (1, 16)],
    'e': [(1, 9), (2, 10), (2, 14), (1, 15), (0, 14), (0, 10)],
    'f': [(1, 2), (2, 3), (2, 7), (1, 8), (0, 7), (0, 3)],
    'g': [(2, 7), (7, 7), (8, 8), (7, 9), (2, 9), (1, 8)]}
DIGITS = dict(zip('0123456789', ['abcdef', 'bc', 'abdeg', 'abcdg', 'bcfg', 'acdfg', 'acdefg', 'abc', 'abcdefg', 'abcdfg']))


def rgb(value):
    return tuple(int(value[i:i+2], 16) for i in (1, 3, 5))


def dim(value, factor):
    return tuple(round(c * factor) for c in rgb(value))


def weather_value(weather, key, suffix=''):
    v = weather.get(key) if weather else None
    return '--' + suffix if v is None else ('~' if weather.get('stale') else '') + str(math.floor(float(v) + 0.5)) + suffix


def countdown(w, now, tz):
    return countdown_api.plain(w,countdown_api.describe(w,now,tz))


WEEK=('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday')
MONTHS=('January','February','March','April','May','June','July','August','September','October','November','December')


def calendar_name(w,kind,index,short=False,upper=False):
    label=w.get(kind+('ShortNames' if short else 'Names'),'').split('|')
    if index<len(label) and label[index].strip():return label[index].strip()
    original=(WEEK if kind=='weekday' else MONTHS)[index]
    value=original[:3] if short else original
    return value.upper() if upper else value


def calendar_date(w,now):
    def replace(m):
        key=m[1]
        if key in 'aAbB':
            weekday=key in 'aA'
            return calendar_name(w,'weekday' if weekday else 'month',now.weekday() if weekday else now.month-1,key.islower())
        return now.strftime(m[0])
    return re.sub('%([a-zA-Z%])',replace,w.get('clockDateFormat') or '%a %b %d')


def expand(template,tokens):
    # Replace once. Saved values and feed strings are never evaluated as templates.
    return re.sub(r'\{([A-Za-z0-9_]+)\}',lambda match:str(tokens.get(match[1].lower(),match[0])),template)


def template_text(w,template,now,weather,tz,value=None,weekday=None):
    if '{' not in template:return template
    i=now.weekday() if weekday is None else weekday
    celsius=weather.get('units')=='celsius'
    tokens=dict(year=str(now.year),year2=now.strftime('%y'),month=str(now.month),month2=now.strftime('%m'),
                monthname=calendar_name(w,'month',now.month-1),monthshort=calendar_name(w,'month',now.month-1,True),
                weekday=calendar_name(w,'weekday',i),weekdayshort=calendar_name(w,'weekday',i,True),
                day=str(now.day),day2=now.strftime('%d'),hour=str(now.hour%12 or 12),hour24=f'{now.hour:02}',
                minute=f'{now.minute:02}',second=f'{now.second:02}',ampm='AM' if now.hour<12 else 'PM',
                time=content(dict(type='clock',timeSeparator=w.get('timeSeparator',':')),now,weather,tz),
                date=now.strftime('%m/%d/%Y').replace('/',w.get('dateSeparator','/')),location=w.get('locationLabel',''),
                tempunit=w.get('temperatureUnit','°C' if celsius else '°F'),
                windunit=w.get('windUnit','KPH' if celsius else 'MPH'),humidityunit=w.get('humidityUnit','%'))
    if value is not None:tokens['value']=value
    if w['type']=='tune':tokens.update(station=w['station'],band=w['band'],label=w['label'])
    for k in ('temp','humidity','wind','weather'):
        kind='temperature' if k=='temp' else k
        tokens[k]=content(dict(w,type=kind),now,weather,tz)
        if k!='weather':tokens[k+'value']=weather_value(weather,k,'') if weather.get(k) is not None else w.get('weatherFallback','--')
    return expand(template,tokens)


def content(w, now, weather, tz):
    kind = w['type']
    if kind == 'clock':
        hour = now.hour if w.get('hour24') else (now.hour % 12 or 12)
        hour_text = f'{hour:02}' if w.get('hour24') or w.get('clockLeadingZero') else str(hour)
        sep=':' if w.get('style')=='flip' else w.get('timeSeparator',':')
        return hour_text+sep+f'{now.minute:02}' + (sep+f'{now.second:02}' if w.get('seconds') else '')
    if kind == 'date':
        fmt=w.get('format')
        if fmt=='MON DD':return calendar_name(w,'month',now.month-1,True,True)+w.get('dateSeparator',' ')+now.strftime('%d')
        if fmt=='YYYY-MM-DD':return now.strftime('%Y-%m-%d').replace('-',w.get('dateSeparator','-'))
        return now.strftime('%d/%m' if fmt=='DD/MM' else '%m/%d').replace('/',w.get('dateSeparator','/'))
    if kind in ('weekday', 'weekdays'):
        return calendar_name(w,'weekday',now.weekday(),w.get('weekdayFormat')=='short',True)
    if kind in WEATHER_FIELDS:
        key=WEATHER_FIELDS[kind]
        if weather.get(key) is None and (w.get('hideMissing') or w.get('weatherFallback')):
            return '' if w.get('hideMissing') else w['weatherFallback']
        if kind=='weather':
            return ('~' if weather.get('stale') else '') + condition(weather.get('code'), weather.get('isDay', True))[0] if weather.get('code') is not None else 'NO WEATHER'
        celsius=weather.get('units')=='celsius'
        default={'humidity':'%','temperature':'°C' if celsius else '°F','wind':'KPH' if celsius else 'MPH'}
        return weather_value(weather,key,w.get(kind+'Unit',default[kind]))
    if kind == 'countdown':return countdown(w,now,tz)
    if kind == 'text':return template_text(w,w.get('text',''),now,weather,tz)
    if kind == 'tune':return ' '.join(x for x in (w['label'],w['station'],w['band']) if x).strip()
    return ''


WEATHER_FIELDS={'temperature':'temp','humidity':'humidity','wind':'wind','weather':'code'}


def part_style(w,part):
    result=dict(w,**w.get('textStyles',{}).get(part,{}));result['_partText']=w.get('textStyles',{}).get(part,{}).get('text','')
    if part!='value' and 'textMotion' not in w.get('textStyles',{}).get(part,{}):result['textMotion']='none'
    return result


def shown_content(w,now,weather,tz):
    raw=content(w,now,weather,tz)
    if not w.get('textTemplate'):return raw
    if w['type'] in WEATHER_FIELDS and w.get('hideMissing') and not raw:return ''
    return template_text(w,w['textTemplate'],now,weather,tz,raw)


@lru_cache(maxsize=80)
def ttf(name, size):
    try:return ImageFont.truetype(FONT_FILES[name], size)
    except (OSError,ValueError,RuntimeError):
        if name.removesuffix('Crisp')=='sans':raise
        return ttf('sans',size)


# Prefer a readable base character to a missing-glyph mark in the small LED alphabets.
PUNCTUATION=str.maketrans({'’':"'",'‘':"'",'“':'"','”':'"','–':'-','—':'-','−':'-',' ':' ','…':'...'})

@lru_cache(maxsize=256)
def bitmap_letters(text,font):
    if text.isascii():return text
    glyphs=GLYPHS.get(font,GLYPHS['pixel'])
    result=[]
    for char in unicodedata.normalize('NFC',text).translate(PUNCTUATION):
        if char in glyphs or char.isascii():result.append(char)
        else:
            result.extend(c for c in unicodedata.normalize('NFD',char) if not unicodedata.combining(c))
    return ''.join(result)


def font_for_height(font, height):
    """Use a readable smaller grid instead of deleting strokes on downscale."""
    if font.startswith('@'):
        # Keep the baseline mode when a smaller native bitmap grid fits better.
        base=font[1:]
        face=font_for_height(base,height)
        # Thin outlines can erase a colon or turn different digits into the same pixels.
        if face in FONT_FILES and weak_at_height(face,height):
            return '@pixel' if height>=RULES['pixelMinimum'] else '@compact'
        return '@'+face
    small='pixel' if height>=RULES['pixelMinimum'] else 'compact'
    if font in ('seven','sevenSolid','miniSeven') and height<RULES['segments']['minimum']:
        return 'miniSeven' if height>=RULES['segments']['mini'] else small
    if font=='dots' and height<RULES['dotMinimum']:return small
    if font.endswith('Crisp') and height<RULES['crispMinimum']:return small
    metrics = GLYPHS['metrics'].get(font, {})
    cap = metrics.get('cap', metrics.get('h', 7))
    if height >= cap or font in FONT_FILES or font in ('seven','sevenSolid','dots'):
        return font
    family = metrics.get('family','block')
    choices = RULES['grid'].get(family,RULES['grid']['regular'])
    return max((key for key in choices if GLYPHS['metrics'][key].get('cap',GLYPHS['metrics'][key]['h'])<=height),
               key=lambda key:GLYPHS['metrics'][key].get('cap',GLYPHS['metrics'][key]['h']), default='compact')


def bitmap_metrics(font, text=''):
    if font.startswith('@'):
        font=font[1:]
        text=RULES['baseline']
    seven = font in ('seven', 'sevenSolid')
    metrics = GLYPHS['metrics'].get(font, {})
    if seven or font=='dots':
        return seven, RULES['segmentHeight'] if seven else RULES['dotHeight'], 3 if font=='dots' else 1
    gh = max(metrics.get('cap',metrics.get('h',7)),max((metrics.get('bottoms',{}).get(ch,0) for ch in text),default=0))
    return False, gh, 1


@lru_cache(maxsize=80)
def natural_line(font,height):
    """One baseline per face/line box, independent of the current wording."""
    sample = 'HÅÉÁgjpqy_f|0'
    size = height
    for _ in range(3):
        face = ttf(font,size)
        _,top,_,bottom = face.getbbox(sample,anchor='ls')
        span = max(1,bottom-top)
        if span <= height:
            break
        size = max(1,min(size-1,size*height//span))
    return face, (height-span)//2-top


def natural_part(text,font,height):
    face,baseline = natural_line(font,height)
    left,top,right,bottom = face.getbbox(text,anchor='ls')
    # A rare stacked accent can be taller than the reference alphabet.
    # Only reduce that run when baseline adjustment alone cannot keep it.
    for _ in range(3):
        if bottom-top<=height or face.size<=1:break
        face=ttf(font,max(1,min(face.size-1,face.size*height//(bottom-top))))
        left,top,right,bottom=face.getbbox(text,anchor='ls')
    advance = face.getlength(text)
    if (not math.isfinite(advance) or max(abs(top),abs(bottom))>4*height
            or max(abs(left),abs(right),abs(advance))>4*height*max(1,len(text))):
        if font!='sans':
            return natural_part(text,'sans',height)
        raise ValueError('Invalid glyph bounds')
    # A face's hinted accent or descender can project one pixel beyond the reference.
    if bottom-top<=height:baseline=max(-top,min(height-bottom,baseline))
    return face,baseline,min(0,left),max(1,math.ceil(max(advance,right)-min(0,left)))


_NATURAL_THRESHOLD=bytes(255 if i>=RULES['naturalAlpha'] else 0 for i in range(256))


def probe_sizes(font):
    if font.endswith('Crisp'):return range(RULES['crispMinimum'],RULES['naturalProbeMax']+1)
    return range(5,RULES['smoothProbeMax']+1)


def weak_at_height(font,height):
    return height in probe_sizes(font) and weak_line(font,height)


@lru_cache(maxsize=1536)
def weak_line(font,height):
    """Probe only the requested tiny grid, once. Do no extra work for large type."""
    crisp=font.endswith('Crisp')
    masks=set()
    for ch in '0123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZ':
        face,baseline,left,width=natural_part(ch,font,height)
        if width>height*4:return True
        glyph=Image.new('L',(width,height))
        ImageDraw.Draw(glyph).text((-left,baseline),ch,anchor='ls',font=face,fill=255)
        ink=glyph.tobytes()
        if crisp:ink=ink.translate(_NATURAL_THRESHOLD)
        # Some faces intentionally draw O like zero. Compare within each alphabet.
        if ch=='A':masks.clear()
        if not any(ink) or ink in masks:return True
        masks.add(ink)
    return False


def small_grid_header(name):
    return ';'.join(','.join(str(h) for h in probe_sizes(face) if weak_line(face,h))
                    for face in (name+'Crisp',name))


@lru_cache(maxsize=64)
def outline_metrics(text, font, height):
    # The setting is visible text height, not a font's em square. Avoid the
    # usual 25-40% blank ascent/descent space, including in scrolling text.
    size = max(1,height)
    sample = ''.join(part for part,is_emoji in emoji.runs(text) if not is_emoji)
    sample = sample if sample.strip() else 'H'
    for _ in range(3):
        f = ttf(font,size)
        box = f.getbbox(sample)
        actual = max(1,box[3]-box[1])
        wanted = max(1,min(2048,height*3,round(size*height/actual)))
        if wanted==size: break
        size=wanted
    f=ttf(font,size)
    box=f.getbbox(sample)
    left=min(0,box[0])
    return f,box,left,max(1,math.ceil(max(f.getlength(text),f.getbbox(text)[2])-left))


def pixel_resize(im, size):
    # Define nearest-neighbor sampling at pixel centers, nudged away from
    # floating-point boundary ties. Keep Pillow's fast native resize path;
    # scrolling strips are cached after scaling.
    width,height=size
    return im.transform(size,Image.Transform.AFFINE,
                        (im.width/width,0,EPSILON,0,im.height/height,EPSILON),Image.Resampling.NEAREST)


def text_font(w):
    font=w.get('font','pixel')
    # Internal key separates new and legacy metrics in shared strip caches.
    mode = '@' if w.get('textMetrics')=='natural' else ''
    return mode + (font+'Crisp' if font in FONT_FILES and not font.endswith('Crisp') and w.get('fontRendering','crisp')=='crisp' else font)


def snap_height(w,height):
    font=w.get('font','pixel')
    if (w.get('textSizing')=='height' and w.get('fontSize')) or not w.get('integerScale') or font in FONT_FILES:return height
    font=font_for_height(text_font(w),height)
    step=bitmap_metrics(font)[1]
    # A five-pixel grid is the smallest. Never expand past the available box.
    return max(1,height//step*step) if height>=step else height


def text_height(w,available,limit=2048):
    mode=w.get('textSizing','fit');font=w.get('font','pixel')
    if mode=='native':
        wanted=18 if font in ('seven','sevenSolid') else 21 if font=='dots' else (w.get('fontSize') or 12) if font in FONT_FILES else GLYPHS['metrics'].get(font,{}).get('cap',GLYPHS['metrics'].get(font,{}).get('h',7))
    else:wanted=w.get('fontSize') or available
    if mode=='fit':wanted=max(w.get('minFont',1),min(available,wanted,w.get('maxFont') or limit))
    return snap_height(w,max(1,min(limit,wanted)))


def text_image(text, font, color, dark):
    text = bitmap_letters(text[:1800],font)
    if font in ('seven', 'sevenSolid'):
        widths = [4 if ch in ':.' else 6 if ch == ' ' else 10 for ch in text]
        im = Image.new('RGBA', (max(1, sum(widths) + len(text) - 1), 18))
        draw = ImageDraw.Draw(im)
        x = 0
        for ch, width in zip(text, widths):
            if ch in DIGITS or ch == '-':
                active = DIGITS.get(ch, 'g')
                masks = GLYPHS['solidSegments' if font == 'sevenSolid' else 'segments']
                # Paint every unlit segment first. A later dark segment must not
                # erase a lit segment where their beveled tips share a pixel.
                for lit in (False, True):
                    for key, rows in masks.items():
                        if (key in active) != lit:
                            continue
                        for yy, row in enumerate(rows):
                            for xx, bit in enumerate(row):
                                if bit == '1':
                                    draw.point((x+xx, yy), fill=color if lit else dark)
            elif ch in ':.':
                for y in ([5, 12] if ch == ':' else [15]):
                    draw.rectangle((x+1, y, x+2, y+1), fill=color)
            elif ch != ' ':
                small = text_image(ch, 'pixel', color, dark)
                im.paste(pixel_resize(small, (width, 14)), (x, 2))
            x += width + 1
        return im
    glyph_set = GLYPHS.get(font, GLYPHS['pixel'])
    height = bitmap_metrics(font,text)[1]//(3 if font=='dots' else 1)
    if font not in GLYPHS or font in ('pixel', 'compact') or GLYPHS['metrics'].get(font,{}).get('uppercase'):
        text = text.upper()
    widths = [len(glyph_set.get(ch, glyph_set['?'])[0]) for ch in text]
    magnify = 3 if font == 'dots' else 1
    bold = 0
    im = Image.new('RGBA', (max(1, sum(widths) + max(0, len(text)-1) + bold) * magnify, height * magnify))
    draw = ImageDraw.Draw(im)
    x = 0
    for ch, width in zip(text, widths):
        rows = glyph_set.get(ch, glyph_set['?'])
        for y, row in enumerate(rows):
            for xx, bit in enumerate(row):
                if bit != '1':
                    continue
                if font == 'dots':
                    draw.ellipse(((x+xx)*3, y*3, (x+xx)*3+1, y*3+1), fill=color)
                else:
                    draw.rectangle((x+xx, y, x+xx+bold, y), fill=color)
        x += width + 1
    return im


def paint_text(im,text,w):
    if not w.get('visible',True):return
    if w.get('_partText'):
        text=(template_text(w,w['_partText'],*w['_textContext'],value=text) if '_textContext' in w
              else expand(w['_partText'],dict(value=text)))
    if w.get('partWidth') or w.get('partHeight'):
        width=min(im.width,w.get('partWidth') or im.width);height=min(im.height,w.get('partHeight') or im.height)
        inner=Image.new('RGBA',(width,height))
        paint_text(inner,text,dict(w,partWidth=0,partHeight=0,_partText='',textOffsetX=0,textOffsetY=0))
        im.alpha_composite(inner,((im.width-width)//2+w.get('textOffsetX',0),(im.height-height)//2+w.get('textOffsetY',0)))
        return
    pad=min(w.get('textPadding',0),(min(im.size)-1)//2)
    dx,dy=w.get('textOffsetX',0),w.get('textOffsetY',0)
    if pad or dx or dy:
        inner=Image.new('RGBA',(im.width-2*pad,im.height-2*pad))
        paint_text(inner,text,dict(w,textPadding=0,textOffsetX=0,textOffsetY=0,_partText=''))
        im.alpha_composite(inner,(pad+dx,pad+dy));return
    motion=w.get('textMotion','none')
    if motion=='scrollOverflow':
        size=text_height(w,im.height,512)
        motion='scrollLeft' if run_width(text,w,text_font(w),size)>im.width else 'none'
        w=dict(w,textMotion=motion)
    if motion in ('trainToward','trainAway'):
        scroll=dict(w,textMotion='none',speed=w.get('motionSpeed',10),gap=w.get('motionGap',24),direction='left' if motion=='trainToward' else 'right')
        base=Image.new('RGBA',(im.width*2,im.height))
        text_effects.paint(base,scroll,lambda target:_paint_ticker(target,scroll,text,w.get('_elapsed',0)))
        im.alpha_composite(text_effects.perspective(base,im.width,w.get('motionAmount',3)))
    elif motion.startswith('scroll'):
        scroll=dict(w,textMotion='none',speed=w.get('motionSpeed',10),gap=w.get('motionGap',24),direction='right' if motion=='scrollRight' else 'left')
        callback=(lambda target:_paint_ticker(target,scroll,text,w.get('_elapsed',0))) if motion in ('scrollLeft','scrollRight') else (lambda target:_paint_vertical(target,scroll,text,w.get('_elapsed',0),motion=='scrollDown'))
        text_effects.paint(im,scroll,callback)
    else:text_effects.paint(im,w,lambda target:_paint_text(target,text,w))


def _paint_vertical(im,w,text,elapsed,down):
    height=text_height(w,im.height,512);base=Image.new('RGBA',(im.width,height))
    _paint_text(base,text,dict(w,textSizing='height',fontSize=height))
    period=im.height+base.height+w['gap'];offset=int(max(0,elapsed)*w['speed'])%period
    y=-base.height+offset if down else im.height-offset
    while y>im.height:y-=period
    while y+base.height<0:y+=period
    while y<im.height:
        composite_visible(im,base,0,y);y+=period


def size_reference(text,w):
    if w.get('textMetrics')!='natural':return text
    if w.get('type')=='clock':
        sep=w.get('timeSeparator',':')
        if not sep and re.fullmatch(r'[0-9]{1,6}',text):
            return '88'*((len(text)+1)//2)
        if sep:
            fields=text.split(sep)
            if (len(fields)<=3 and re.fullmatch(r'[0-9]{1,2}',fields[0])
                    and all(re.fullmatch(r'[0-9]{2}',v) for v in fields[1:])):
                return sep.join(['88']*len(fields))
    if w.get('type')=='temperature':
        match=re.fullmatch(r'-?[0-9]+(.*)',text)
        if match and match[1] in ('°F','°C',w.get('temperatureUnit')):return '888'+match[1]
    if w.get('type')=='scoreboard' and re.fullmatch(r'\d+ - \d+',text):
        return '888 - 888' if w.get('scoreboardLeague')=='nba' else '88 - 88'
    return text


def styled_spacing(w):
    return w.get('letterSpacing') or w.get('wordSpacing') or w.get('textWidth',100)!=100


def spacing_style(w):
    # Use a common baseline for isolated characters, including punctuation.
    return ('@'+text_font(w).lstrip('@'),w.get('letterSpacing',0),w.get('wordSpacing',0),w.get('textWidth',100))


@lru_cache(maxsize=512)
def unit_width(unit,font,height,scale):
    original=height if unit in emoji.GLYPHS else plain_measure(unit,font,height)[0]
    return max(1,(original*scale+50)//100)


@lru_cache(maxsize=12)
def spaced_plan(text,height,style):
    """A virtual row. Store positions, never a bitmap the length of the ticker."""
    font,tracking,extra,scale=style
    gap=mixed_spacing(font,height)+tracking
    # Treat combining marks and joined emoji as one unit for spacing and cropping.
    units=[]
    for token in emoji.tokens(unicodedata.normalize('NFC',text)):
        if units and len(token)==1 and unicodedata.category(token).startswith('M'):
            units[-1]+=token
        else:units.append(token)
    positions=[]
    x=extent=0
    for unit in units:
        width=unit_width(unit,font,height,scale)
        positions.append((x,unit,width))
        end=x+width+(extra if unit==' ' else 0)
        extent=max(extent,end)
        x=max(x+1,end+gap)
    return positions,max(1,extent)


def run_width(text,w,font,height):
    if styled_spacing(w):return spaced_plan(text,height,spacing_style(w))[1]
    return mixed_measure(text,font,height)


@lru_cache(maxsize=64)
def _unit_tile(unit,font,height,width,color,dark):
    return _render_unit(unit,font,height,width,color,dark)


def _render_unit(unit,font,height,width,color,dark):
    if unit in emoji.GLYPHS:source=scaled_emoji(unit,height)
    else:source=plain_raster(unit,font,height,color,dark,max(1,262144//height),clip=True)
    return pixel_resize(source,(width,height))


def paint_spaced(tile,text,w,elapsed=None):
    style=spacing_style(w)
    size=text_height(w,tile.height,512)
    fit=elapsed is None and w.get('textSizing','fit')=='fit'
    while True:
        items,width=spaced_plan(text,size,style)
        measured=max(width,spaced_plan(size_reference(text,w),size,style)[1]) if fit else width
        floor=w.get('minFont',1)
        if not fit or size<=floor or measured<=tile.width:break
        size=snap_height(w,max(floor,min(size-1,size*tile.width//measured)))
    if elapsed is None:
        x={'left':0,'right':tile.width-width}.get(w.get('align'),(tile.width-width)//2)
    else:
        period=width+w.get('gap',24)
        offset=int(max(elapsed,0)*w.get('speed',10))%period
        x=offset-period if w.get('direction')=='right' else -offset
    y=(tile.height-size)//2
    while x<tile.width:
        # Only composite glyphs intersecting this viewport. Negative tracking may overlap.
        start=bisect.bisect_left(items,(-x-12*size-8,)) if x<0 else 0
        for index in range(start,len(items)):
            pos,unit,advance=items[index]
            left=x+pos
            if left>=tile.width:break
            if left+advance<=0 or unit==' ':continue
            width_px=min(advance,262144//size)
            build=_unit_tile if width_px*size<=4096 else _render_unit
            glyph=build(unit,style[0],size,width_px,w['color'],w.get('dimColor','#17283d'))
            tile.alpha_composite(glyph,(left,y))
        if elapsed is None:break
        x+=period


def line_plan(text,w,width,height):
    font=text_font(w)
    gap=w.get('lineGap',0)
    fit=w.get('textSizing','fit')=='fit'
    size=text_height(w,height,512)
    minimum=min(size,w.get('minFont',1)) if fit else size
    while True:
        lines=[]
        for paragraph in text.replace('\r','').split('\n'):
            line=''
            if w.get('wrapText'):
                for word in re.findall(r'\S+\s*|^\s+',paragraph):
                    if line and run_width(line+word,w,font,size)>width:
                        lines.append(line.rstrip());line=''
                    line+=word
            else:line=paragraph
            lines.append(line)
        used=len(lines)*(size+gap)-gap
        wide=max(run_width(line,w,font,size) for line in lines)
        if fit and len(lines)==1:
            reference=size_reference(lines[0],w)
            if reference!=lines[0] and size!=5:wide=max(wide,run_width(reference,w,font,size))
        if size<=minimum or used<=height and wide<=width:break
        size=max(minimum,5 if size>5 else 1,min(size-1,(height+gap)//len(lines)-gap,width*size//wide))
    size=snap_height(w,size)
    return lines,size,len(lines)*(size+gap)-gap


def _paint_text(im, text, w):
    if '\n' in text or w.get('wrapText') or w.get('verticalAlign','middle')!='middle':
        lines,size,used=line_plan(text,w,*im.size)
        y={'top':0,'bottom':im.height-used}.get(w.get('verticalAlign'),(im.height-used)//2)
        style=dict(w,textSizing='height',fontSize=size,verticalAlign='middle',wrapText=False)
        for line in lines:
            if y>=im.height:break
            if line and y+size>0:
                row=Image.new('RGBA',(im.width,size));_paint_text(row,line,style);im.alpha_composite(row,(0,y))
            y+=size+w.get('lineGap',0)
        return
    if styled_spacing(w):
        paint_spaced(im,text,w)
        return
    if emoji.contains(text):
        paint_mixed(im, text, w)
        return
    text = emoji.normalize(text)
    width, height = im.size
    font = text_font(w)
    size=text_height(w,height)
    while size>w.get('minFont',1) and w.get('textSizing','fit')=='fit':
        # Keep room for a changing digit count unless it would erase a row of a 3x5 glyph.
        actual=plain_measure(text,font,size)[0]
        measured=max(actual,plain_measure(size_reference(text,w),font,size)[0])
        if measured<=width or (size==5 and actual<=width):break
        size=max(w.get('minFont',1),5 if size>5 else 1,min(size-1,size*width//measured))
    size=snap_height(w,size)
    # Keep the alignment origin when a fixed line extends beyond its crop.
    limit=max(width,min(16384,262144//size)) if w.get('textSizing')=='height' and w.get('fontSize') else width
    base=plain_raster(text,font,size,w['color'],w.get('dimColor','#17283d'),limit,clip=w.get('textSizing','fit')!='fit')
    bw,bh=base.size
    x = 0 if w.get('align') == 'left' else width-bw if w.get('align') == 'right' else (width-bw)//2
    im.alpha_composite(base, (x, (height-bh)//2))


def paint_icon(im, w, weather):
    icon = condition(weather.get('code'), weather.get('isDay', True))[1]
    source = Image.new('RGBA', (16, 16))
    d = ImageDraw.Draw(source)
    color, accent = rgb(w['color']), rgb(w.get('accent', '#ffcf4a'))
    if icon in ('sun', 'partly'):
        d.ellipse((5, 2, 11, 8), fill=accent)
        for a, b in [((8, 0), (8, 0)), ((8, 10), (8, 10)), ((3, 5), (3, 5)), ((13, 5), (13, 5)),
                     ((3, 0), (4, 1)), ((12, 0), (13, 1)), ((3, 9), (4, 10)), ((12, 9), (13, 10))]:
            d.line((a, b), fill=accent)
    if icon == 'moon':
        d.ellipse((3, 1, 13, 12), fill=accent)
        d.ellipse((7, 0, 15, 9), fill=(0, 0, 0, 0))
    if icon in ('partly', 'cloud', 'rain', 'snow', 'storm', 'fog'):
        d.ellipse((1, 6, 8, 12), fill=color)
        d.ellipse((5, 4, 12, 12), fill=color)
        d.ellipse((9, 7, 15, 12), fill=color)
        d.rectangle((4, 9, 12, 12), fill=color)
    if icon in ('rain', 'snow'):
        for x in (3, 8, 13):
            d.line((x, 14, x-1, 15), fill=accent)
    if icon == 'storm':
        d.polygon([(8, 10), (5, 14), (8, 14), (6, 15), (11, 12), (8, 12)], fill=accent)
    if icon == 'fog':
        d.line((2, 14, 13, 14), fill=accent)
    if icon == 'unknown':
        paint_text(source, '?', dict(w, font='pixel', fontSize=0))
    factor = min(im.width/16, im.height/16)
    size = (max(1, int(16*factor)), max(1, int(16*factor)))
    source = source.resize(size, Image.Resampling.NEAREST)
    im.alpha_composite(source, ((im.width-size[0])//2, (im.height-size[1])//2))


def plain_measure(text, font, height, reference=''):
    text=unicodedata.normalize('NFC',text)
    font=font_for_height(font,height)
    if font.lstrip('@') in FONT_FILES:
        if reference==text:reference=''
        text,font=safe_text(text,font)
    if font.startswith('@') and font[1:] in FONT_FILES:
        return natural_part(text,font[1:],height)[3],height
    if font in FONT_FILES:
        f,box,_,_=outline_metrics(reference or text,font,height)
        part=f.getbbox(text)
        width=max(1,math.ceil(max(f.getlength(text),part[2])-min(0,part[0])))
        return max(1,int(width*height/max(1,box[3]-box[1]))),height
    units,gh,_=bitmap_width(text,font,reference)
    return max(1,units*height//gh),height


def bitmap_width(text,font,reference):
    seven, gh, mag = bitmap_metrics(font,reference or text)
    font=font.lstrip('@')
    text=bitmap_letters(text,font)
    if not seven and (font not in GLYPHS or font in ('pixel','compact') or GLYPHS['metrics'].get(font,{}).get('uppercase')):
        text = text.upper()
    if seven:
        widths = [4 if ch in ':.' else 6 if ch == ' ' else 10 for ch in text]
    else:
        glyphs = GLYPHS.get(font, GLYPHS['pixel'])
        widths = [len(glyphs.get(ch, glyphs['?'])[0]) for ch in text]
    return (sum(widths)+max(0,len(text)-1))*mag,gh,mag


def mixed_spacing(font, height):
    font=font_for_height(font,height)
    if font.lstrip('@') in FONT_FILES:
        return 0
    font=font_for_height(font,height)
    seven, gh, mag = bitmap_metrics(font)
    factor = height/gh
    return max(1, int(mag*factor))


@lru_cache(maxsize=64)
def mixed_measure(text, font, height):
    runs = emoji.runs(text)
    return max(1, sum(height if is_emoji else plain_measure(part,font,height,text)[0]
                      for part,is_emoji in runs) + max(0,len(runs)-1)*mixed_spacing(font,height))


def mixed_image(text, font, height, color, dark, max_width):
    units = emoji.tokens(text)[:1800]
    # Fit whole Unicode sequences before allocating a raster. A flag, skin tone
    # or joined emoji cannot be cut into separate missing-character glyphs.
    lo, hi = 1, len(units)
    while lo < hi:
        middle = (lo+hi+1)//2
        if mixed_measure(''.join(units[:middle]),font,height) <= max_width:
            lo = middle
        else:
            hi = middle-1
    text = ''.join(units[:lo])
    width = min(max_width, mixed_measure(text,font,height))
    im, x = Image.new('RGBA',(max(1,width),height)), 0
    gap = mixed_spacing(font,height)
    parts = emoji.runs(text)
    # Warm sprites in sheet order so a long message does not thrash the small
    # sheet cache. Only 32-pixel source sprites stay cached, never huge copies.
    for token in sorted({part for part,is_emoji in parts if is_emoji},key=lambda part:emoji.GLYPHS[part][0]):
        emoji.sprite(token)
    for part,is_emoji in parts:
        tile = scaled_emoji(part,height) if is_emoji else ticker_strip(part,font,0,height,color,dark,text)
        im.alpha_composite(tile,(x,(height-tile.height)//2))
        x += (height if is_emoji else plain_measure(part,font,height,text)[0])+gap
    return im


def paint_mixed(im, text, w):
    font = text_font(w)
    height = text_height(w,im.height,512)
    reference=size_reference(text,w)
    while height > 1 and w.get('textSizing','fit')=='fit':
        width = mixed_measure(text,font,height)
        if reference!=text:width=max(width,mixed_measure(reference,font,height))
        if width <= im.width:
            break
        height = max(1,min(height-1,int(height*im.width/width)))
    base = mixed_image(text,font,height,w['color'],w.get('dimColor','#17283d'),min(16384,262144//height))
    if base.width > im.width and w.get('textSizing','fit')=='fit':
        factor = im.width/base.width
        base = pixel_resize(base,(im.width,max(1,int(base.height*factor))))
    x = 0 if w.get('align') == 'left' else im.width-base.width if w.get('align') == 'right' else (im.width-base.width)//2
    im.alpha_composite(base,(x,(im.height-base.height)//2))


def reduce_ink(source,width,height,limit):
    # Integrate every source pixel before clipping. Thin strokes get a minimum
    # brightness, but partially covered pixels still differ from solid stems.
    out=min(width,limit)
    resized=source.resize((out,height),Image.Resampling.BOX,
                          box=(0,0,source.width*out/width,source.height))
    resized.putalpha(resized.getchannel('A').point(INK_ALPHA))
    return resized


INK_ALPHA=[0]+[max(RULES['inkFloor'],v) for v in range(1,256)]


@lru_cache(maxsize=128)
def small_emoji(token,height):
    # Cache only reductions (at most 128 small sprite tiles).
    return emoji.sprite(token).resize((height,height),Image.Resampling.BOX)


def scaled_emoji(token,height):
    original=emoji.sprite(token)
    if height<original.height:return small_emoji(token,height)
    return pixel_resize(original,(height,height))


def plain_raster(text, font, height, color, dark, max_width, reference='',clip=False):
    """One visible-height rule for static labels, tickers and emoji text runs."""
    text = unicodedata.normalize('NFC',emoji.normalize(text))
    font=font_for_height(font,height)
    if font.lstrip('@') in FONT_FILES:
        if reference==text:reference=''
        text,font=safe_text(text,font)
    reference=reference or text
    text=text[:1800]
    if len(text)>1 and plain_measure(text,font,height,reference)[0]>max_width:
        lo,hi=1,len(text)
        while lo<hi:
            middle=(lo+hi+1)//2
            if plain_measure(text[:middle],font,height,reference)[0]<=max_width: lo=middle
            else: hi=middle-1
        text=text[:min(len(text),lo+1) if clip else lo]
    if font.startswith('@') and font[1:] in FONT_FILES:
        face,baseline,left,width=natural_part(text,font[1:],height)
        base=Image.new('RGBA',(min(max_width,width),height))
        ImageDraw.Draw(base).text((-left,baseline),text,anchor='ls',font=face,fill=rgb(color))
        if font.endswith('Crisp'):
            base.putalpha(base.getchannel('A').point(lambda a:255 if a>=RULES['naturalAlpha'] else 0))
        return base
    if font in FONT_FILES:
        f,box,_,_=outline_metrics(reference,font,height)
        factor=height/max(1,box[3]-box[1])
        part=f.getbbox(text);left=min(0,part[0])
        width=max(1,math.ceil(max(f.getlength(text),part[2])-left))
        if width*max(1,box[3]-box[1])>4194304 or max(1,box[3]-box[1])>height*4:
            return plain_raster(text,'@sans',height,color,dark,max_width,clip=True)
        base=Image.new('RGBA',(width,max(1,box[3]-box[1])))
        ImageDraw.Draw(base).text((-left,-box[1]),text,font=f,fill=rgb(color))
        full_width=max(1,int(base.width*factor));width=min(max_width,full_width)
        if clip and full_width>width:
            base=base.transform((width,height),Image.Transform.AFFINE,(base.width/full_width,0,0,0,base.height/height,0),Image.Resampling.NEAREST if font.endswith('Crisp') else Image.Resampling.BICUBIC)
        else:base=base.resize((width,height),Image.Resampling.NEAREST if font.endswith('Crisp') else Image.Resampling.LANCZOS)
        if font.endswith('Crisp'):
            base.putalpha(base.getchannel('A').point(lambda value:255 if value>=RULES['crispAlpha'] else 0))
        ink=base.getchannel('A').getbbox()
        if reference==text and ink and (ink[1] or ink[3]!=height):
            base=base.crop((0,ink[1],base.width,ink[3])).resize((base.width,height),Image.Resampling.NEAREST if font.endswith('Crisp') else Image.Resampling.LANCZOS)
        return base
    else:
        font=font_for_height(font,height)
        _,gh,_=bitmap_metrics(font,reference or text)
        base = text_image(text, font.lstrip('@'), rgb(color), rgb(dark))
        if base.height!=gh: base=base.crop((0,0,base.width,gh))
        full_width=max(1,base.width*height//gh)
        if height<gh:
            return reduce_ink(base,full_width if clip else min(full_width,max_width),height,max_width)
        if clip and full_width>max_width:return base.transform((max_width,height),Image.Transform.AFFINE,(base.width/full_width,0,EPSILON,0,base.height/height,EPSILON),Image.Resampling.NEAREST)
        return pixel_resize(base,(min(max_width,full_width),height))


@lru_cache(maxsize=8)
def ticker_strip(text, font, font_size, height, color, dark, reference=''):
    """Cache height-fitted text, bounded to 256K pixels per moving strip."""
    height=max(1,min(512,height,font_size or height))
    max_width=min(16384,262144//height)
    if emoji.contains(text): return mixed_image(text,font,height,color,dark,max_width)
    return plain_raster(text,font,height,color,dark,max_width,reference)


def ticker_sections(text,limit):
    """Keep short emoji runs packed, but never split a long word at an emoji."""
    packed=[]
    length=0
    for part,sprite in emoji.runs(text):
        count=1 if sprite else len(part)
        if packed and length+count>limit:
            yield ''.join(packed)
            packed=[]
            length=0
        if count>limit:
            yield part
        else:
            packed.append(part)
            length+=count
    if packed:yield ''.join(packed)


def outline_step(value,following,font,height,reference):
    """Locate ink relative to the pen. Include pair kerning at the seam."""
    value,font=safe_text(value,font)
    if font.startswith('@'):
        face,_,left,width=natural_part(value,font[1:],height)
        scale=1
    else:
        face,box,_,_=outline_metrics(reference,font,height)
        bounds=face.getbbox(value)
        left=min(0,bounds[0])
        scale=height/max(1,box[3]-box[1])
        width=max(1,int(math.ceil(max(face.getlength(value),bounds[2])-left)*scale))
    advance=face.getlength(value+following)
    if following:advance-=face.getlength(following)
    return left*scale,advance*scale,width


@lru_cache(maxsize=8)
def ticker_layout(text, font, font_size, height):
    """A virtual line of bounded strips with a continuous pen position."""
    text = unicodedata.normalize('NFC',text or ' ')[:6000]
    height = max(1, min(512, height, font_size or height))
    max_width = min(16384, 262144//height)
    mixed=emoji.contains(text)
    text=emoji.normalize(text) or ' '
    spacing=mixed_spacing(font,height)
    units=emoji.tokens(text) if mixed else text
    advance=max((height if mixed and ch in emoji.GLYPHS else
                 plain_measure(ch,font,height,'' if mixed else text)[0] for ch in set(units)),default=1)
    limit=max(1,min(1800,max_width//(advance+spacing+2)))
    face=font_for_height(font,height)
    sections=ticker_sections(text,limit) if mixed else (text,)
    chunks,steps,x=[],{},0
    for section in sections:
        if mixed and emoji.contains(section):
            width=min(max_width,mixed_measure(section,font,height))
            chunks.append((section,x,width))
            x+=width+spacing
            continue
        if len(section)<=limit:
            width=min(max_width,plain_measure(section,font,height,text)[0])
            chunks.append((section,x,width))
            x+=width+spacing
            continue
        # Advance by unrounded source units, never by the cropped strip width.
        pen=end=0
        for i in range(0,len(section),limit):
            value=section[i:i+limit]
            if face.lstrip('@') in FONT_FILES:
                following=section[i+limit:i+limit+1]
                key=(value,following)
                if key not in steps:steps[key]=outline_step(value,following,face,height,text)
                left,step,width=steps[key]
                if not i:pen=-left
                start=max(0 if not i else chunks[-1][1]-x,math.floor(pen+left+.5))
                pen+=step
            else:
                units,gh,mag=bitmap_width(value,face,text)
                start=pen*height//gh
                width=max(1,units*height//gh)
                pen+=units+mag
            width=min(max_width,width)
            chunks.append((value,x+start,width))
            end=max(end,start+width)
        if face.lstrip('@') not in FONT_FILES:end=max(end,(pen-mag)*height//gh)
        x+=end+spacing
    return tuple(chunks),max(1,x-spacing),height


def visible_chunks(chunks,x,width,key=1):
    """Seek to the last chunk starting before the viewport, then stop at its edge."""
    lo,hi=0,len(chunks)
    while lo<hi:
        middle=(lo+hi)//2
        if chunks[middle][key]+x<=0:lo=middle+1
        else:hi=middle
    first=max(0,lo-1)
    # A slanted glyph from the preceding strip can still cross the left edge.
    while first:
        prev=chunks[first-1]
        if prev[key]+x+prev[2 if key==1 else 'width']<=0:break
        first-=1
    for i in range(first,len(chunks)):
        if x+chunks[i][key]>=width:break
        yield chunks[i]


def paint_ticker(tile,w,text,elapsed):
    if w.get('textMotion','none').startswith(('scroll','train')):
        paint_text(tile,text,dict(w,_elapsed=elapsed));return
    text_effects.paint(tile,w,lambda target:_paint_ticker(target,w,text,elapsed))


def _paint_ticker(tile, w, text, elapsed):
    font=text_font(w)
    chosen=text_height(w,tile.height,512)
    if styled_spacing(w):
        paint_spaced(tile,text,w,elapsed)
        return
    chunks, total, height = ticker_layout(text, font, chosen, chosen)
    period = total+w['gap']
    offset = int(max(0, elapsed)*w['speed']) % period
    x = -offset if w['direction'] == 'left' else offset-period
    while x < tile.width:
        for value, start, width in visible_chunks(chunks,x,tile.width):
            left = x+start
            if left < tile.width and left+width > 0:
                strip = ticker_strip(value, font, chosen, height, w['color'], w['dimColor'],text)
                composite_visible(tile,strip,left,(tile.height-strip.height)//2)
        x += period


def paint_marquee(tile, w, elapsed):
    width, height = tile.size
    perimeter = ([(x, 0) for x in range(width)] + [(width-1, y) for y in range(1, height)] +
                 ([(x, height-1) for x in range(width-2, -1, -1)] if height > 1 else []) +
                 ([(0, y) for y in range(height-2, 0, -1)] if width > 1 else []))
    style = w['marqueeStyle']
    phase = int(max(0, elapsed)*w['speed'])
    if style == 'blink' and phase % 2:
        return
    unit = w['bulbSize'] + (0 if style == 'solid' else w['bulbGap'])
    colors = [rgb(c) for c in w['palette']]
    thickness = min(w['thickness'], max(1, min(width, height)//2))
    d = ImageDraw.Draw(tile)
    for i, (x, y) in enumerate(perimeter):
        pos = i+(phase if style == 'chase' else 0)
        if style != 'solid' and pos % unit >= w['bulbSize']:
            continue
        color = colors[(pos//unit) % len(colors)]
        if y == 0:
            d.line((x, 0, x, thickness-1), fill=color)
        elif x == width-1:
            d.line((width-thickness, y, width-1, y), fill=color)
        elif y == height-1:
            d.line((x, height-thickness, x, height-1), fill=color)
        else:
            d.line((0, y, thickness-1, y), fill=color)


def countdown_row_height(style, default, available):
    """Allocate room to explicit countdown section heights, not just glyphs.

    Keep the default layout when auto sizing is selected; explicit section
    height may grow or shrink the allocated row. Leave room for the value,
    and honor intentional clipping when a manual size is too large.
    """
    if style.get('partHeight'):
        wanted=style['partHeight']
    elif style.get('textSizing')=='height' and style.get('fontSize'):
        fixed=style['fontSize'];pad=style.get('textPadding',0)
        _,_,top,bottom,*_=text_effects.insets(style,max(available,fixed+2*pad))
        wanted=max(default,fixed+2*pad+top+bottom)
    else:
        wanted=default
    return max(1,min(available,wanted))


def paint_countdown(tile, w, now, tz, logos=None):
    data = countdown_api.describe(w,now,tz)
    if tile.width < 10 or tile.height < 10:
        paint_text(tile,data['value'],part_style(w,'completed' if data['done'] else 'value'))
        return
    pad, gap = 1, 2 if tile.height >= 24 else 1
    x, width = pad, max(1,tile.width-2*pad)
    if (data['icon'] or data.get('tower')) and width >= 24 and w.get('textStyles',{}).get('icon',{}).get('visible',True):
        size = max(1,min(tile.height-2*pad,width//3))
        picture = Image.new('RGBA',(size,max(1,tile.height-2*pad)))
        if data.get('tower'):
            from .newyear import tower, tower_icon
            if logos and countdown_api.logo_team(w):
                tower(picture,*picture.size,0,icon=True,w=w,logos=logos)
            else:
                picture=tower_icon(*picture.size)
        else:
            paint_text(picture,data['icon'],part_style(dict(w,font='pixel',fontSize=0,align='center'),'icon'))
        tile.alpha_composite(picture,(pad,pad))
        x += size+gap
        width = max(1,width-size-gap)
    height = max(1,tile.height-2*pad)
    label = dict(w,font=w.get('countdownLabelFont','pixel'),fontSize=0,color=w.get('accent',w['color']),align='center')
    def row(text,y,h,settings):
        canvas = Image.new('RGBA',(width,max(1,h)))
        paint_text(canvas,text,settings)
        tile.alpha_composite(canvas,(x,y))
    title_height = max(1,height//5) if w.get('countdownStyle') == 'card' else max(1,(height-1)//2)
    if not data['title'] or not w.get('textStyles',{}).get('title',{}).get('visible',True):
        title_height = 0
    if title_height:
        title_style=part_style(label,'title')
        title_height=countdown_row_height(title_style,title_height,max(1,height-1-min(5,max(1,height//3))))
        row(data['title'],pad,title_height,title_style)
    top = pad+title_height+(1 if title_height else 0)
    available = max(1,tile.height-pad-top)
    if data['done']:
        if w.get('textStyles',{}).get('completed'):
            row(data['value'],top,available,part_style(dict(label,color=w['color']),'completed'));return
        words = data['value'].split()
        lines = [' '.join(words[:max(1,len(words)//2)]),' '.join(words[max(1,len(words)//2):])] if len(words)>1 and available>=12 else [data['value']]
        lines = [line for line in lines if line]
        for i,line in enumerate(lines):
            y = top+i*available//len(lines)
            row(line,y,max(1,(i+1)*available//len(lines)-i*available//len(lines)),dict(label,color=w['color']))
    elif w.get('countdownStyle') == 'badge':
        value = data['value']+(' '+(w.get('singleDay','DAY') if data['days']==1 else w.get('manyDays','DAYS'))) if data.get('format',w.get('format'))=='days' and data['days'] is not None else data['value']
        row(value,top,available,part_style(w,'value'))
    else:
        footer = max(1,available//4) if data['unit'] and w.get('textStyles',{}).get('caption',{}).get('visible',True) else 0
        caption_style=part_style(label,'caption')
        if footer:
            footer=countdown_row_height(caption_style,footer,max(1,available-1-min(5,max(1,available//3))))
        row(data['value'],top,max(1,available-footer-(1 if footer else 0)),part_style(w,'value'))
        if footer:
            row(data['unit'],tile.height-pad-footer,footer,caption_style)


def travel_text(w,value,elapsed):
    flow=w.get('textFlow','block')
    if flow=='vertical':
        return '\n'.join(emoji.tokens(unicodedata.normalize('NFC',value))[:128])
    if flow!='words':return value
    words=value.split()
    if not words:return ''
    index=math.floor(max(0,elapsed)/w.get('wordSeconds',1)+1e-9)
    if w.get('travelRepeat')=='once':index=min(index,len(words)-1)
    elif w.get('travelRepeat')=='pingpong' and len(words)>1:
        edge=len(words)-1
        index=edge-abs(index%(edge*2)-edge)
    return words[index%len(words)]


def travel_art(w,value):
    from .pictures import position
    # Rasterize a single untransformed text block. Never scale the previous frame.
    width,height=position(dict(w,pictureMotion='still',artScale=100),w['w'],w['h'],w['w'],w['h'],0)[:2]
    art=Image.new('RGBA',(width,height))
    paint_text(art,value,dict(part_style(w,'value'),textMotion='none'))
    return art


def draw_travel(tile,w,value,elapsed):
    from .pictures import position,place
    geometry=position(w,*tile.size,*tile.size,elapsed)
    art=w.get('_travelTile')
    if art is None:art=travel_art(w,travel_text(w,value,elapsed))
    if art.size!=geometry[:2]:art=pixel_resize(art,geometry[:2])
    place(tile,w,art,geometry)


def missing_content(tile,w,images):
    mode=w.get('unavailable','default')
    if mode=='hide':tile.paste((0,0,0,0),(0,0,*tile.size))
    elif mode=='image':
        # Always use the first frame. A failed stream must not start a decoder.
        if images and w.get('fallbackImage'):
            source=images.fitted(w['fallbackImage'],*tile.size,'contain',100)
            if source is not None:tile.alpha_composite(source)
    elif mode=='text':
        paint_text(tile,w.get('fallbackText') or 'UNAVAILABLE',dict(w,textMotion='none'))
    elif w['type']=='video':paint_text(tile,'VIDEO',dict(w,font='pixel',fontSize=0))
    return tile


def _paint_widget(config, w, now, weather, scores, images, elapsed=0,logos=None):
    w=dict(w,_elapsed=elapsed)
    if w.get('textStyles'):w['_textContext']=(now,weather,config['timezone'])
    tile = Image.new('RGBA', (w['w'], w['h']), rgb(w['background'])+(255,) if w.get('background') else (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    kind = w['type']
    if w.get('unavailable','default')!='default':
        if kind=='scoreboard':
            from .sports import scoreboard_game
            if not scoreboard_game(w,scores,now.timestamp()):return missing_content(tile,w,images)
        field='code' if kind=='icon' else WEATHER_FIELDS.get(kind)
        if field and weather.get(field) is None:return missing_content(tile,w,images)
    if kind in ('weekday', 'weekdays') and w.get('weekdayMode', 'all' if kind == 'weekdays' else 'current') == 'all':
        horizontal=w.get('weekDirection')=='row'
        length=tile.width if horizontal else tile.height
        for pos in range(7):
            index=(int(w.get('weekStart',0))+pos)%7
            start=pos*length//7
            extent=max(1,(pos+1)*length//7-start-w.get('weekGap',1))
            row=Image.new('RGBA',(extent,tile.height) if horizontal else (tile.width,extent))
            name=calendar_name(w,'weekday',index,w.get('weekdayFormat','short')=='short',True)
            if w.get('textTemplate'):name=template_text(w,w['textTemplate'],now,weather,config['timezone'],name,index)
            paint_text(row,name,dict(w,color=w['color'] if index==now.weekday() else w['dimColor']))
            tile.alpha_composite(row,(start,0) if horizontal else (0,start))
    elif kind == 'birthday':
        from .birthdays import paint
        paint(tile,w,config,now)
    elif kind == 'clock':
        from .clock_faces import paint
        paint(tile,w,now,config,weather)
    elif kind=='countdown':
        if countdown_api.newyear_phase(w,now,config['timezone']):
            from .newyear import paint
            paint(tile,w,now,config['timezone'],logos)
        elif w.get('countdownStyle','plain')!='plain':paint_countdown(tile,w,now,config['timezone'],logos)
        else:
            data=countdown_api.describe(w,now,config['timezone'])
            value=countdown_api.plain(w,data)
            paint_text(tile,value,part_style(w,'completed' if data['done'] and 'completed' in w.get('textStyles',{}) else 'value'))
    elif kind == 'ticker':
        text = ticker_text(w, scores, config['timezone']) if w['source'] == 'espn' else content(dict(w, type='text'), now, weather, config['timezone'])
        if w['source']=='espn' and w.get('sportsLogos') and w.get('textMotion') not in ('scrollUp','scrollDown'):
            from .sports_ticker import paint
            paint(tile,w,scores,config['timezone'],elapsed,logos)
        else:paint_ticker(tile, w, text, elapsed)
    elif kind=='text' and w.get('textMotion')=='path':
        value='' if '_travelTile' in w else shown_content(w,now,weather,config['timezone'])
        draw_travel(tile,w,value,elapsed)
    elif kind == 'shape':
        from .shapes import paint
        paint(tile,w)
    elif kind == 'marquee':
        paint_marquee(tile, w, elapsed)
    elif kind == 'scoreboard':
        from .scoreboard import paint
        paint(tile,w,scores,now,config['timezone'],logos)
        event=scores.get('_celebrations',{}).get(w['id'])
        if event and 0<=elapsed-event.get('sceneStart',0)<event.get('duration',7):
            from .celebrations import paint as celebrate
            from .sports import scoreboard_game
            celebrate(tile,dict(w,_game=scoreboard_game(w,scores,now.timestamp())),event,max(0,elapsed-event.get('sceneStart',0)),logos,images,config,now)
    elif kind == 'video':
        media=getattr(images,'media',None);source=media.frame(w) if media else None
        if source is not None:tile.alpha_composite(source)
        else:return missing_content(tile,w,images)
    elif kind == 'image':
        if images and (w.get('pictureMotion','still')!='still' or any(w.get(k) for k in ('artWidth','artHeight','artNative','artX','artY','artAngle','trimTransparent','transparentBlack')) or w.get('artScale',100)!=100 or w.get('gifSpeed',100)!=100 or not w.get('gifLoop',True) or w.get('artAlign','center')!='center' or w.get('artVertical','middle')!='middle'):
            from .pictures import paint
            if paint(tile,w,images,elapsed,config['animationFPS']):return tile
            return missing_content(tile,w,images)
        source = images.fitted(w['image'], tile.width, tile.height, w['fit'], w['opacity'],elapsed,config['animationFPS'],tuple(w.get(k,0) for k in ('cropLeft','cropTop','cropRight','cropBottom'))) if images else None
        if source is None:return missing_content(tile,w,images)
        tile.alpha_composite(source)
    elif kind == 'tune':
        station = (w['station']+' '+w['band']).strip()
        if w['tuneLayout'] == 'inline':
            paint_text(tile,shown_content(w,now,weather,config['timezone']),part_style(w,'value'))
        else:
            h = max(1, tile.height//3)
            label = Image.new('RGBA', (tile.width, h))
            paint_text(label, w['label'], part_style(dict(w,color=w['accent']),'label'))
            tile.alpha_composite(label)
            value = Image.new('RGBA', (tile.width, max(1, tile.height-h-1)))
            if 'band' in w.get('textStyles',{}) and w['textStyles']['band'].get('visible',True):
                split=max(1,value.width*2//3)
                for name,left,ww,data in [('value',0,split,w['station']),('band',split,value.width-split,w['band'])]:
                    cell=Image.new('RGBA',(max(1,ww),value.height))
                    paint_text(cell,data,part_style(w,name));value.alpha_composite(cell,(left,0))
            else:paint_text(value, w['station'] if 'band' in w.get('textStyles',{}) else station, part_style(w,'value'))
            tile.alpha_composite(value, (0, h+1))
    elif kind == 'icon':
        paint_icon(tile, w, weather)
    elif kind == 'line':
        d.rectangle((0, 0, tile.width-1, tile.height-1), fill=rgb(w['color']))
    elif kind == 'rectangle':
        d.rectangle((0, 0, tile.width-1, tile.height-1), outline=rgb(w['color']))
    else:
        paint_text(tile, shown_content(w, now, weather, config['timezone']), part_style(w,'value'))
    return tile


def paint_widget(config,w,now,weather,scores,images,elapsed=0,scene_time=None,scene_duration=None,logos=None):
    at=elapsed if scene_time is None else scene_time
    if widget_effects.timing(w,at,scene_duration)[1]<=0:return Image.new('RGBA',(w['w'],w['h']))
    tile=w.get('_baseTile')
    if tile is None:tile=_paint_widget(config,w,now,weather,scores,images,elapsed,logos)
    return widget_effects.apply(layer_effects.apply(tile,w,elapsed),w,at,scene_duration)


def prepare(config, timestamp=None, weather=None, scores=None, images=None,scene_time=0,scene_duration=None,logos=None,previous=None):
    """Flatten static runs between moving widgets, preserving exact layer order."""
    now = datetime.fromtimestamp(timestamp, timezone.utc) if timestamp is not None else datetime.now(timezone.utc)
    now = now.astimezone(zone(config['timezone']))
    weather, scores = weather or {}, scores or {}
    size = (config['width'], config['height'])
    background = Image.new('RGBA', size, rgb(config['background'])+(255,))
    moving_background=images and images.is_animated(config.get('backgroundImage'))
    source = images.fitted(config['backgroundImage'], *size, config['backgroundFit'], config['backgroundOpacity']) if images and config.get('backgroundImage') and not moving_background else None
    if source is not None:
        background.alpha_composite(source)
    layers, group = [], background
    if moving_background:
        layers=[background,dict(type='image',image=config['backgroundImage'],x=0,y=0,w=size[0],h=size[1],fit=config['backgroundFit'],opacity=config['backgroundOpacity'])]
        group=None
    base_tiles={};base_pixels=0;max_base_pixels=min(1048576,size[0]*size[1]*8)
    old_bases=(previous or {}).get('baseTiles',{})
    from .clock_faces import display_layers
    for original in display_layers(config):
        if original.get('hidden'):continue
        w=dict(original,_sceneDuration=scene_duration) if original['type']=='scoreboard' else original
        stage=widget_effects.timing(w,scene_time,scene_duration)[0]
        live_overlay=w['type']=='scoreboard' and any(w['id'] in scores.get(key,{}) for key in ('_celebrations','_replays'))
        newyear_live=bool(countdown_api.newyear_phase(w,now,config['timezone']))
        intrinsic=newyear_live or animated(dict(w,layerAnimate=False)) or (w['type']=='image' and images and images.is_animated(w['image'])) or live_overlay
        pixels=w['w']*w['h']
        if stage not in (0,4) and w['type']=='text' and w.get('textMotion')=='path' and w.get('textFlow')!='words':
            value=shown_content(w,now,weather,config['timezone'])
            w=dict(w,_travelTile=travel_art(w,travel_text(w,value,scene_time)))
        if stage not in (0,4) and not intrinsic and base_pixels+pixels<=max_base_pixels:
            base=old_bases.get(w['id'])
            if base is None:base=_paint_widget(config,w,now,weather,scores,images,scene_time,logos)
            base_tiles[w['id']]=base;base_pixels+=pixels;w=dict(w,_baseTile=base)
        if newyear_live or live_overlay or w.get('blendMode','normal')!='normal' or stage in (1,3) or (stage not in (0,4) and (animated(w) or (w['type']=='image' and images and images.is_animated(w['image'])))):
            if group is not None:
                layers.append(group)
                group = None
            layers.append(w)
        else:
            if group is None:
                group = Image.new('RGBA', size)
            tile=paint_widget(config,w,now,weather,scores,images,scene_time,scene_time,scene_duration,logos)
            layer_effects.place(group,tile,w)
    if group is not None:
        layers.append(group)
    return dict(config=config, now=now, weather=weather, scores=scores, images=images, logos=logos, layers=layers,baseTiles=base_tiles)


@lru_cache(maxsize=100)
def brightness_lut(value):return [round(i*value/100) for i in range(256)]*3


def compose(plan, elapsed=0,scene_time=None,scene_duration=None,wall_timestamp=None):
    config = plan['config']
    frame = Image.new('RGBA', (config['width'], config['height']))
    for layer in plan['layers']:
        if isinstance(layer, dict):
            now=plan['now']
            if wall_timestamp is not None and layer.get('type')=='countdown' and layer.get('countdownPreset')=='newyear':
                now=datetime.fromtimestamp(wall_timestamp,timezone.utc).astimezone(now.tzinfo)
            tile = paint_widget(config, layer, now, plan['weather'], plan['scores'], plan['images'], elapsed,scene_time,scene_duration,plan.get('logos'))
            layer_effects.place(frame,tile,layer)
        else:
            frame.alpha_composite(layer)
    im = frame.convert('RGB')
    if config['brightness'] < 100:
        im = im.point(brightness_lut(config['brightness']))
    return im


def render(config, timestamp=None, weather=None, scores=None, images=None, animation_time=0,scene_time=None,scene_duration=None,logos=None):
    scene_time=animation_time if scene_time is None else scene_time
    return compose(prepare(config,timestamp,weather,scores,images,scene_time,scene_duration,logos),animation_time,scene_time,scene_duration)
