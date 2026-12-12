"""Small RGB frames rendered without a browser; fonts are local and offline."""
import json
import math
import re
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .config import FONT_FILES, animated, target_date, zone
from .sports import ticker_text
from . import emoji
from . import countdown as countdown_api
from .weather import condition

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
    return '--' + suffix if v is None else str(math.floor(float(v) + 0.5)) + suffix


def countdown(w, now, tz):
    data = countdown_api.describe(w,now,tz)
    if data['target'] is None or data['done']:
        return data['value']
    return str(data['days'])+'D' if w.get('format') == 'days' else data['value']


def content(w, now, weather, tz):
    kind = w['type']
    if kind == 'clock':
        hour = now.hour if w.get('hour24') else (now.hour % 12 or 12)
        hour_text = f'{hour:02}' if w.get('hour24') else str(hour)
        return f'{hour_text}:{now.minute:02}' + (f':{now.second:02}' if w.get('seconds') else '')
    if kind == 'date':
        return {'MM/DD': now.strftime('%m/%d'), 'DD/MM': now.strftime('%d/%m'),
                'YYYY-MM-DD': now.strftime('%Y-%m-%d'), 'MON DD': now.strftime('%b %d').upper()}.get(w.get('format'), now.strftime('%m/%d'))
    if kind in ('weekday', 'weekdays'):
        return now.strftime('%a' if w.get('weekdayFormat') == 'short' else '%A').upper()
    if kind == 'temperature':
        return weather_value(weather, 'temp', '°' + ('C' if weather.get('units') == 'celsius' else 'F'))
    if kind == 'humidity':
        return weather_value(weather, 'humidity', '%')
    if kind == 'wind':
        return weather_value(weather, 'wind', 'KPH' if weather.get('units') == 'celsius' else 'MPH')
    if kind == 'weather':
        return condition(weather.get('code'), weather.get('isDay', True))[0] if weather.get('code') is not None else 'NO WEATHER'
    if kind == 'countdown':
        return countdown(w, now, tz)
    if kind == 'text':
        tokens = dict(time=content(dict(type='clock'), now, weather, tz), date=now.strftime('%m/%d/%Y'),
                      weekday=now.strftime('%A'), temp=content(dict(type='temperature'), now, weather, tz),
                      humidity=weather_value(weather, 'humidity', '%'), wind=content(dict(type='wind'), now, weather, tz),
                      weather=content(dict(type='weather'), now, weather, tz), ampm=now.strftime('%p'))
        return re.sub(r'\{(\w+)\}', lambda m: tokens.get(m[1].lower(), m[0]), w.get('text', ''))
    return ''


@lru_cache(maxsize=80)
def ttf(name, size):
    return ImageFont.truetype(FONT_FILES[name], size)


def pixel_resize(im, size):
    # Define nearest-neighbor sampling at pixel centers, nudged away from
    # floating-point boundary ties. Pillow's resize otherwise accumulates a
    # rounding error at some non-integer scales (for example 48 -> 75).
    width, height = size
    return im.transform(size, Image.Transform.AFFINE,
                        (im.width/width, 0, 1e-7, 0, im.height/height, 1e-7), Image.Resampling.NEAREST)


def text_image(text, font, color, dark):
    text = text[:1800]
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
    height = GLYPHS['metrics'].get(font, {}).get('h', 7)
    if font not in GLYPHS or font in ('pixel', 'compact'):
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


def paint_text(im, text, w):
    if emoji.contains(text):
        paint_mixed(im, text, w)
        return
    text = emoji.normalize(text)
    width, height = im.size
    color, dark = rgb(w['color']), rgb(w.get('dimColor', '#17283d'))
    font = w.get('font', 'pixel')
    if font in FONT_FILES:
        size = min(2048, w.get('fontSize') or height)
        f = ttf(font, max(1, size))
        if text and f.getlength(text) > width:
            size = max(1, int(size*width/f.getlength(text)))
            f = ttf(font, size)
        box = f.getbbox(text)
        base = Image.new('RGBA', (max(1, math.ceil(f.getlength(text))), max(1, box[3]-box[1])))
        ImageDraw.Draw(base).text((0, -box[1]), text, fill=color, font=f)
    else:
        base = text_image(text, font, color, dark)
    factor = min(width / base.width, height / base.height)
    if w.get('fontSize'):
        factor = min(factor, w['fontSize'] / base.height)
    if font not in FONT_FILES and font not in ('seven', 'sevenSolid') and factor >= 1:
        factor = max(1, math.floor(factor))
    bw, bh = max(1, math.floor(base.width*factor)), max(1, math.floor(base.height*factor))
    base = pixel_resize(base, (bw, bh)) if font not in FONT_FILES else base.resize((bw, bh), Image.Resampling.LANCZOS)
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


def bitmap_metrics(font):
    seven = font in ('seven', 'sevenSolid')
    gh = 18 if seven else 21 if font == 'dots' else GLYPHS['metrics'].get(font, {}).get('h', 7)
    return seven, gh, 3 if font == 'dots' else 1


def plain_measure(text, font, height):
    if font in FONT_FILES:
        f = ttf(font, height)
        box = f.getbbox(text)
        width, actual_height = max(1, math.ceil(f.getlength(text))), max(1, box[3]-box[1])
        if actual_height > height:
            width, actual_height = max(1, int(width*height/actual_height)), height
        return width, actual_height
    seven, gh, mag = bitmap_metrics(font)
    if not seven and (font not in GLYPHS or font in ('pixel','compact')):
        text = text.upper()
    if seven:
        widths = [4 if ch in ':.' else 6 if ch == ' ' else 10 for ch in text]
    else:
        glyphs = GLYPHS.get(font, GLYPHS['pixel'])
        widths = [len(glyphs.get(ch, glyphs['?'])[0]) for ch in text]
    factor = height/gh
    if not seven and factor >= 1:
        factor = math.floor(factor)
    return max(1, int((sum(widths)+max(0,len(text)-1))*mag*factor)), max(1, int(gh*factor))


def mixed_spacing(font, height):
    if font in FONT_FILES:
        return 0
    seven, gh, mag = bitmap_metrics(font)
    factor = height/gh
    if not seven and factor >= 1:
        factor = math.floor(factor)
    return max(1, int(mag*factor))


@lru_cache(maxsize=64)
def mixed_measure(text, font, height):
    runs = emoji.runs(text)
    return max(1, sum(height if is_emoji else plain_measure(part,font,height)[0]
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
        tile = pixel_resize(emoji.sprite(part),(height,height)) if is_emoji else ticker_strip(part,font,0,height,color,dark)
        im.alpha_composite(tile,(x,(height-tile.height)//2))
        x += (height if is_emoji else plain_measure(part,font,height)[0])+gap
    return im


def paint_mixed(im, text, w):
    font = w.get('font','pixel')
    height = max(1,min(512,im.height,w.get('fontSize') or im.height))
    while height > 1:
        width = mixed_measure(text,font,height)
        if width <= im.width:
            break
        height = max(1,min(height-1,int(height*im.width/width)))
    base = mixed_image(text,font,height,w['color'],w.get('dimColor','#17283d'),min(16384,262144//height))
    if base.width > im.width:
        factor = im.width/base.width
        base = pixel_resize(base,(im.width,max(1,int(base.height*factor))))
    x = 0 if w.get('align') == 'left' else im.width-base.width if w.get('align') == 'right' else (im.width-base.width)//2
    im.alpha_composite(base,(x,(im.height-base.height)//2))


@lru_cache(maxsize=8)
def ticker_strip(text, font, font_size, height, color, dark):
    """Cache height-fitted text, bounded to 256K pixels per moving strip."""
    height = max(1, min(512, height, font_size or height))
    max_width = min(16384, 262144//height)
    if emoji.contains(text):
        return mixed_image(text,font,height,color,dark,max_width)
    text = emoji.normalize(text)
    if font in FONT_FILES:
        f = ttf(font, height)
        # Trim before allocation; a user cannot create an unbounded text raster.
        text = text[:min(1800, max_width)]
        while text and f.getlength(text) > max_width:
            text = text[:max(0, int(len(text)*max_width/f.getlength(text))-1)]
        box = f.getbbox(text)
        base = Image.new('RGBA', (max(1, math.ceil(f.getlength(text))), max(1, box[3]-box[1])))
        ImageDraw.Draw(base).text((0, -box[1]), text, font=f, fill=rgb(color))
    else:
        gh = 18 if font in ('seven', 'sevenSolid') else 21 if font == 'dots' else GLYPHS['metrics'].get(font, {}).get('h', 7)
        char_width = 11 if font in ('seven', 'sevenSolid') else 18 if font == 'dots' else GLYPHS['metrics'].get(font, {}).get('w', 6)+1
        factor = height/gh
        if font not in ('seven', 'sevenSolid') and factor >= 1:
            factor = math.floor(factor)
        text = text[:min(1800, max(1, int(max_width/(char_width*factor))))]
        base = text_image(text, font, rgb(color), rgb(dark))
        base = pixel_resize(base, (max(1, min(max_width, int(base.width*factor))), max(1, int(gh*factor))))
    if base.height > height:
        base = base.resize((max(1, int(base.width*height/base.height)), height), Image.Resampling.LANCZOS)
    return base


@lru_cache(maxsize=8)
def ticker_layout(text, font, font_size, height):
    """A virtual line of small chunks: long messages are never cropped to RAM."""
    text = (text or ' ')[:6000]
    height = max(1, min(512, height, font_size or height))
    max_width = min(16384, 262144//height)
    if emoji.contains(text):
        units = emoji.tokens(text)
        spacing = mixed_spacing(font,height)
        advance = max(height if part in emoji.GLYPHS else plain_measure(part,font,height)[0] for part in units)+spacing+2
        chunk_count = max(1,min(1800,max_width//max(1,advance)))
        chunks, x = [], 0
        for i in range(0,len(units),chunk_count):
            value = ''.join(units[i:i+chunk_count])
            width = min(max_width,mixed_measure(value,font,height))
            chunks.append((value,x,width))
            x += width+spacing
        return tuple(chunks),max(1,x-spacing),height
    text = emoji.normalize(text)
    if font in FONT_FILES:
        f = ttf(font, height)
        advance = max(1, math.ceil(max(f.getlength(ch) for ch in set(text)))+2)
        spacing = 0
        def width(value):
            return max(1, math.ceil(f.getlength(value)))
    else:
        seven = font in ('seven', 'sevenSolid')
        gh = 18 if seven else 21 if font == 'dots' else GLYPHS['metrics'].get(font, {}).get('h', 7)
        mag = 3 if font == 'dots' else 1
        factor = height/gh
        if not seven and factor >= 1:
            factor = math.floor(factor)
        glyphs = GLYPHS.get(font, GLYPHS['pixel'])
        def char_width(ch):
            if seven:
                return 4 if ch in ':.' else 6 if ch == ' ' else 10
            if font not in GLYPHS or font in ('pixel', 'compact'):
                ch = ch.upper()
            return len(glyphs.get(ch, glyphs['?'])[0])
        advance = max(1, math.ceil((max(char_width(ch) for ch in set(text))+1)*mag*factor))
        spacing = max(1, int(mag*factor))
        def width(value):
            return max(1, int((sum(char_width(ch) for ch in value)+len(value)-1)*mag*factor))
    chunk_chars = max(1, min(1800, max_width//advance))
    chunks, x = [], 0
    for i in range(0, len(text), chunk_chars):
        value = text[i:i+chunk_chars]
        size = min(max_width, width(value))
        chunks.append((value, x, size))
        x += size+spacing
    return tuple(chunks), max(1, x-spacing), height


def paint_ticker(tile, w, text, elapsed):
    chunks, total, height = ticker_layout(text, w['font'], w['fontSize'], tile.height)
    period = total+w['gap']
    offset = int(max(0, elapsed)*w['speed']) % period
    x = -offset if w['direction'] == 'left' else offset-period
    while x < tile.width:
        for value, start, width in chunks:
            left = x+start
            if left < tile.width and left+width > 0:
                strip = ticker_strip(value, w['font'], w['fontSize'], height, w['color'], w['dimColor'])
                tile.alpha_composite(strip, (left, (tile.height-strip.height)//2))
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


def paint_countdown(tile, w, now, tz):
    data = countdown_api.describe(w,now,tz)
    if tile.width < 10 or tile.height < 10:
        paint_text(tile,data['value'],w)
        return
    pad, gap = 1, 2 if tile.height >= 24 else 1
    x, width = pad, max(1,tile.width-2*pad)
    if data['icon'] and width >= 24:
        size = max(1,min(tile.height-2*pad,width//3))
        picture = Image.new('RGBA',(size,max(1,tile.height-2*pad)))
        paint_text(picture,data['icon'],dict(w,font='pixel',fontSize=0,align='center'))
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
    if not data['title']:
        title_height = 0
    if title_height:
        row(data['title'],pad,title_height,label)
    top = pad+title_height+(1 if title_height else 0)
    available = max(1,tile.height-pad-top)
    if data['done']:
        words = data['value'].split()
        lines = [' '.join(words[:max(1,len(words)//2)]),' '.join(words[max(1,len(words)//2):])] if len(words)>1 and available>=12 else [data['value']]
        lines = [line for line in lines if line]
        for i,line in enumerate(lines):
            y = top+i*available//len(lines)
            row(line,y,max(1,(i+1)*available//len(lines)-i*available//len(lines)),dict(label,color=w['color']))
    elif w.get('countdownStyle') == 'badge':
        value = data['value']+(' DAY' if data['days']==1 else ' DAYS') if w.get('format')=='days' and data['days'] is not None else data['value']
        row(value,top,available,w)
    else:
        footer = max(1,available//4) if data['unit'] else 0
        row(data['value'],top,max(1,available-footer-(1 if footer else 0)),w)
        if footer:
            row(data['unit'],tile.height-pad-footer,footer,label)


def paint_widget(config, w, now, weather, scores, images, elapsed=0):
    tile = Image.new('RGBA', (w['w'], w['h']), rgb(w['background'])+(255,) if w.get('background') else (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    kind = w['type']
    if kind in ('weekday', 'weekdays') and w.get('weekdayMode', 'all' if kind == 'weekdays' else 'current') == 'all':
        names = ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday')
        for index, name in enumerate(names):
            y0, y1 = index*tile.height//7, (index+1)*tile.height//7
            row = Image.new('RGBA', (tile.width, max(1, y1-y0-1)))
            paint_text(row, (name[:3] if w.get('weekdayFormat', 'short') == 'short' else name).upper(),
                       dict(w, color=w['color'] if index == now.weekday() else w['dimColor']))
            tile.alpha_composite(row, (0, y0))
    elif kind == 'countdown' and w.get('countdownStyle','plain') != 'plain':
        paint_countdown(tile,w,now,config['timezone'])
    elif kind == 'ticker':
        text = ticker_text(w, scores, config['timezone']) if w['source'] == 'espn' else content(dict(w, type='text'), now, weather, config['timezone'])
        paint_ticker(tile, w, text, elapsed)
    elif kind == 'marquee':
        paint_marquee(tile, w, elapsed)
    elif kind == 'image':
        source = images.fitted(w['image'], tile.width, tile.height, w['fit'], w['opacity']) if images else None
        if source is not None:
            tile.alpha_composite(source)
    elif kind == 'tune':
        station = (w['station']+' '+w['band']).strip()
        if w['tuneLayout'] == 'inline':
            paint_text(tile, (w['label']+' '+station).strip(), w)
        else:
            h = max(1, tile.height//3)
            label = Image.new('RGBA', (tile.width, h))
            paint_text(label, w['label'], dict(w, color=w['accent']))
            tile.alpha_composite(label)
            value = Image.new('RGBA', (tile.width, max(1, tile.height-h-1)))
            paint_text(value, station, w)
            tile.alpha_composite(value, (0, h+1))
    elif kind == 'icon':
        paint_icon(tile, w, weather)
    elif kind == 'line':
        d.rectangle((0, 0, tile.width-1, tile.height-1), fill=rgb(w['color']))
    elif kind == 'rectangle':
        d.rectangle((0, 0, tile.width-1, tile.height-1), outline=rgb(w['color']))
    elif kind == 'clock' and w.get('style') == 'analog':
        cx, cy = (tile.width-1)/2, (tile.height-1)/2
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
    elif kind == 'clock' and w.get('style') == 'flip':
        text = content(w, now, weather, config['timezone'])
        parts = text.split(':')
        gap, cw = 2, max(1, (tile.width-(len(parts)-1)*2)//len(parts))
        for i, part in enumerate(parts):
            card = Image.new('RGBA', (cw, tile.height), rgb(w['dimColor'])+(255,))
            paint_text(card, part, w)
            ImageDraw.Draw(card).line((0, tile.height//2, cw-1, tile.height//2), fill=rgb(w.get('background') or config['background']))
            tile.paste(card, (i*(cw+gap), 0))
    else:
        paint_text(tile, content(w, now, weather, config['timezone']), w)
    return tile


def prepare(config, timestamp=None, weather=None, scores=None, images=None):
    """Flatten static runs between moving widgets, preserving exact layer order."""
    now = datetime.fromtimestamp(timestamp, timezone.utc) if timestamp is not None else datetime.now(timezone.utc)
    now = now.astimezone(zone(config['timezone']))
    weather, scores = weather or {}, scores or {}
    size = (config['width'], config['height'])
    background = Image.new('RGBA', size, rgb(config['background'])+(255,))
    source = images.fitted(config['backgroundImage'], *size, config['backgroundFit'], config['backgroundOpacity']) if images and config.get('backgroundImage') else None
    if source is not None:
        background.alpha_composite(source)
    layers, group = [], background
    for w in config['widgets']:
        if animated(w):
            if group is not None:
                layers.append(group)
                group = None
            layers.append(w)
        else:
            if group is None:
                group = Image.new('RGBA', size)
            group.alpha_composite(paint_widget(config, w, now, weather, scores, images), (w['x'], w['y']))
    if group is not None:
        layers.append(group)
    return dict(config=config, now=now, weather=weather, scores=scores, images=images, layers=layers)


def compose(plan, elapsed=0):
    config = plan['config']
    frame = Image.new('RGBA', (config['width'], config['height']))
    for layer in plan['layers']:
        if isinstance(layer, dict):
            tile = paint_widget(config, layer, plan['now'], plan['weather'], plan['scores'], plan['images'], elapsed)
            frame.alpha_composite(tile, (layer['x'], layer['y']))
        else:
            frame.alpha_composite(layer)
    im = frame.convert('RGB')
    if config['brightness'] < 100:
        im = im.point([round(i*config['brightness']/100) for i in range(256)]*3)
    return im


def render(config, timestamp=None, weather=None, scores=None, images=None, animation_time=0):
    return compose(prepare(config, timestamp, weather, scores, images), animation_time)
