"""Small RGB frames rendered without a browser; fonts are local and offline."""
import json
import math
import re
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .config import FONT_FILES, target_date, zone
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
    target = target_date(w.get('target', ''), tz)
    if target is None:
        return 'SET DATE'
    remaining = max(0, math.ceil(target.timestamp() - now.timestamp()))
    if remaining == 0:
        return w.get('doneText', '00:00:00')
    days, remaining = divmod(remaining, 86400)
    hours, remaining = divmod(remaining, 3600)
    minutes, seconds = divmod(remaining, 60)
    f = w.get('format', 'dhms')
    if f == 'days':
        return f'{days}D'
    if f == 'hms':
        return f'{days * 24 + hours:02}:{minutes:02}:{seconds:02}'
    if f == 'compact':
        return f'{days}D {hours:02}H' if days else f'{hours:02}:{minutes:02}:{seconds:02}'
    return f'{days}D {hours:02}:{minutes:02}:{seconds:02}'


def content(w, now, weather, tz):
    kind = w['type']
    if kind == 'clock':
        hour = now.hour if w.get('hour24') else (now.hour % 12 or 12)
        hour_text = f'{hour:02}' if w.get('hour24') else str(hour)
        return f'{hour_text}:{now.minute:02}' + (f':{now.second:02}' if w.get('seconds') else '')
    if kind == 'date':
        return {'MM/DD': now.strftime('%m/%d'), 'DD/MM': now.strftime('%d/%m'),
                'YYYY-MM-DD': now.strftime('%Y-%m-%d'), 'MON DD': now.strftime('%b %d').upper()}.get(w.get('format'), now.strftime('%m/%d'))
    if kind == 'weekday':
        return now.strftime('%A').upper()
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


def text_image(text, font, color, dark):
    text = text[:500]
    if font == 'seven':
        widths = [4 if ch in ':.' else 6 if ch == ' ' else 10 for ch in text]
        im = Image.new('RGB', (max(1, sum(widths) + len(text) - 1), 18))
        draw = ImageDraw.Draw(im)
        x = 0
        for ch, width in zip(text, widths):
            if ch in DIGITS or ch == '-':
                active = DIGITS.get(ch, 'g')
                for key, points in SEGMENTS.items():
                    draw.polygon([(a+x, b) for a, b in points], fill=color if key in active else dark)
            elif ch in ':.':
                for y in ([5, 12] if ch == ':' else [15]):
                    draw.rectangle((x+1, y, x+2, y+1), fill=color)
            elif ch != ' ':
                small = text_image(ch, 'pixel', color, dark)
                im.paste(small.resize((width, 14), Image.Resampling.NEAREST), (x, 2))
            x += width + 1
        return im
    glyph_set = GLYPHS['compact' if font == 'compact' else 'pixel']
    height = 5 if font == 'compact' else 7
    text = text.upper()
    widths = [len(glyph_set.get(ch, glyph_set['?'])[0]) for ch in text]
    magnify = 3 if font == 'dots' else 1
    bold = 1 if font == 'bold' else 0
    im = Image.new('RGB', (max(1, sum(widths) + max(0, len(text)-1) + bold) * magnify, height * magnify))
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
    width, height = im.size
    color, dark = rgb(w['color']), rgb(w.get('dimColor', '#17283d'))
    font = w.get('font', 'pixel')
    if font in FONT_FILES:
        size = min(256, w.get('fontSize') or height)
        f = ttf(font, max(1, size))
        if text and f.getlength(text) > width:
            size = max(1, int(size*width/f.getlength(text)))
            f = ttf(font, size)
        box = f.getbbox(text)
        base = Image.new('RGB', (max(1, math.ceil(f.getlength(text))), max(1, box[3]-box[1])))
        ImageDraw.Draw(base).text((0, -box[1]), text, fill=color, font=f)
    else:
        base = text_image(text, font, color, dark)
    factor = min(width / base.width, height / base.height)
    if w.get('fontSize'):
        factor = min(factor, w['fontSize'] / base.height)
    if font not in FONT_FILES and font != 'seven' and factor >= 1:
        factor = max(1, math.floor(factor))
    bw, bh = max(1, math.floor(base.width*factor)), max(1, math.floor(base.height*factor))
    base = base.resize((bw, bh), Image.Resampling.NEAREST if font not in FONT_FILES else Image.Resampling.LANCZOS)
    x = 0 if w.get('align') == 'left' else width-bw if w.get('align') == 'right' else (width-bw)//2
    im.paste(base, (x, (height-bh)//2), base.convert('L').point(lambda v: 255 if v else 0))


def paint_icon(im, w, weather):
    icon = condition(weather.get('code'), weather.get('isDay', True))[1]
    source = Image.new('RGB', (16, 16))
    d = ImageDraw.Draw(source)
    color, accent = rgb(w['color']), rgb(w.get('accent', '#ffcf4a'))
    if icon in ('sun', 'partly'):
        d.ellipse((5, 2, 11, 8), fill=accent)
        for a, b in [((8, 0), (8, 0)), ((8, 10), (8, 10)), ((3, 5), (3, 5)), ((13, 5), (13, 5)),
                     ((3, 0), (4, 1)), ((12, 0), (13, 1)), ((3, 9), (4, 10)), ((12, 9), (13, 10))]:
            d.line((a, b), fill=accent)
    if icon == 'moon':
        d.ellipse((3, 1, 13, 12), fill=accent)
        d.ellipse((7, 0, 15, 9), fill=(0, 0, 0))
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
    im.paste(source, ((im.width-size[0])//2, (im.height-size[1])//2))


def render(config, timestamp=None, weather=None):
    now = datetime.fromtimestamp(timestamp, timezone.utc) if timestamp is not None else datetime.now(timezone.utc)
    now = now.astimezone(zone(config['timezone']))
    weather = weather or {}
    im = Image.new('RGB', (config['width'], config['height']), rgb(config['background']))
    for w in config['widgets']:
        tile = Image.new('RGB', (w['w'], w['h']), rgb(w['background']) if w.get('background') else rgb(config['background']))
        d = ImageDraw.Draw(tile)
        kind = w['type']
        if kind == 'weekdays':
            for index, name in enumerate(('MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN')):
                y0, y1 = index*tile.height//7, (index+1)*tile.height//7
                row = Image.new('RGB', (tile.width, max(1, y1-y0-1)))
                paint_text(row, name, dict(w, color=w['color'] if index == now.weekday() else w['dimColor']))
                tile.paste(row, (0, y0))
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
                card = Image.new('RGB', (cw, tile.height), rgb(w['dimColor']))
                paint_text(card, part, w)
                ImageDraw.Draw(card).line((0, tile.height//2, cw-1, tile.height//2), fill=rgb(w.get('background') or config['background']))
                tile.paste(card, (i*(cw+gap), 0))
        else:
            paint_text(tile, content(w, now, weather, config['timezone']), w)
        if w.get('background'):
            im.paste(tile, (w['x'], w['y']))
        else:
            # Transparent widget boxes preserve objects below them, including deliberate black backgrounds.
            im.paste(tile, (w['x'], w['y']), tile.convert('L').point(lambda v: 255 if v else 0))
    if config['brightness'] < 100:
        im = im.point([round(i*config['brightness']/100) for i in range(256)]*3)
    return im
