"""Validated, versioned layouts and persistent one-shot countdown identities."""
import copy
import hashlib
import json
import math
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

TYPES = ('clock', 'date', 'weekday', 'weekdays', 'temperature', 'weather', 'icon',
         'humidity', 'wind', 'countdown', 'text', 'line', 'rectangle')
FONTS = ('pixel', 'compact', 'bold', 'dots', 'seven', 'sans', 'mono', 'serif')
FONT_FILES = dict(sans='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                  mono='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',
                  serif='/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf')


def system_zone():
    try:
        return str(Path('/etc/localtime').resolve()).split('/zoneinfo/')[1]
    except (IndexError, OSError):
        return 'UTC'


def zone(name):
    return ZoneInfo(system_zone() if name == 'system' else name)


def target_date(value, tz):
    if not isinstance(value, str) or not value:
        return None
    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if dt.tzinfo is None:
        tzinfo = zone(tz)
        aware = dt.replace(tzinfo=tzinfo)
        # Do not silently shift a time in the spring DST gap.
        if aware.astimezone(timezone.utc).astimezone(tzinfo).replace(tzinfo=None) != dt:
            raise ValueError('That local time does not exist because of daylight saving time.')
        if aware.utcoffset() != dt.replace(tzinfo=tzinfo, fold=1).utcoffset():
            raise ValueError('That local time occurs twice. Enter an ISO date with a UTC offset.')
        dt = aware
    return dt


def widget(kind, x, y, w, h, **kw):
    result = dict(id=kw.pop('id', kind), type=kind, name=kind.title(), x=x, y=y, w=w, h=h,
                color='#42a5ff', background='', font='pixel', fontSize=0,
                accent='#ffcf4a', dimColor='#17283d', style='digital',
                align='center', text='', locked=False)
    result.update(kw)
    return result


def default_config():
    return dict(version=1, enabled=False, model='', width=128, height=64,
                timezone='system', brightness=70, background='#000000', pauseDuringPlayback=True,
                weather=dict(enabled=False, latitude=None, longitude=None, label='', units='fahrenheit'),
                widgets=[
                    widget('weekdays', 1, 1, 19, 62),
                    widget('clock', 21, 7, 76, 43, font='seven', hour24=False, seconds=False),
                    widget('temperature', 99, 2, 28, 12),
                    widget('icon', 104, 16, 18, 15),
                    dict(widget('date', 99, 37, 28, 12), format='MM/DD'),
                    widget('line', 99, 33, 28, 1),
                    dict(widget('text', 23, 54, 73, 8), text='FINCH LANDING')])


def number(v, lo, hi, name, integer=False):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not lo <= v <= hi:
        raise ValueError(f'{name} must be between {lo} and {hi}.')
    return int(v) if integer else v


def color(v, optional=False):
    if optional and v == '':
        return v
    if not isinstance(v, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', v):
        raise ValueError('Colors must be six-digit hex values.')
    return v.lower()


def validate(raw):
    if not isinstance(raw, dict):
        raise ValueError('The layout must be a JSON object.')
    c = default_config()
    c['enabled'] = bool(raw.get('enabled', False))
    c['model'] = str(raw.get('model', ''))[:200]
    if any(ord(ch) < 32 for ch in c['model']):
        raise ValueError('Invalid overlay model name.')
    c['width'] = number(raw.get('width', 128), 8, 2048, 'Canvas width', True)
    c['height'] = number(raw.get('height', 64), 8, 2048, 'Canvas height', True)
    if c['width'] * c['height'] > 262144:
        raise ValueError('This clock supports up to 262144 pixels per canvas.')
    c['timezone'] = str(raw.get('timezone', 'system'))
    zone(c['timezone'])
    c['brightness'] = number(raw.get('brightness', 70), 1, 100, 'Brightness', True)
    c['background'] = color(raw.get('background', '#000000'))
    c['pauseDuringPlayback'] = bool(raw.get('pauseDuringPlayback', True))
    weather = raw.get('weather', {})
    if not isinstance(weather, dict):
        raise ValueError('Invalid weather settings.')
    c['weather'] = dict(enabled=bool(weather.get('enabled', False)),
                        label=str(weather.get('label', ''))[:120],
                        latitude=weather.get('latitude'), longitude=weather.get('longitude'),
                        units=weather.get('units', 'fahrenheit'))
    if c['weather']['units'] not in ('fahrenheit', 'celsius'):
        raise ValueError('Choose Fahrenheit or Celsius.')
    for key, limit in [('latitude', 90), ('longitude', 180)]:
        v = c['weather'][key]
        if v is not None:
            c['weather'][key] = number(v, -limit, limit, key)
        elif c['weather']['enabled']:
            raise ValueError('Choose a weather location first.')
    widgets = raw.get('widgets', [])
    if not isinstance(widgets, list) or len(widgets) > 40:
        raise ValueError('A layout can contain up to 40 widgets.')
    c['widgets'] = []
    ids = set()
    for v in widgets:
        if not isinstance(v, dict) or v.get('type') not in TYPES:
            raise ValueError('Unknown widget type.')
        ident = v.get('id', '')
        if not isinstance(ident, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', ident) or ident in ids:
            raise ValueError('Each widget needs a unique ID.')
        ids.add(ident)
        w = dict(id=ident, type=v['type'], name=str(v.get('name', v['type']))[:80],
                 color=color(v.get('color', '#42a5ff')), background=color(v.get('background', ''), True),
                 accent=color(v.get('accent', '#ffcf4a')), dimColor=color(v.get('dimColor', '#17283d')),
                 text=str(v.get('text', ''))[:500], locked=bool(v.get('locked', False)),
                 font=v.get('font', 'pixel'), align=v.get('align', 'center'),
                 style=v.get('style', 'digital'),
                 fontSize=number(v.get('fontSize', 0), 0, 256, 'Text height', True))
        if w['font'] not in FONTS or w['align'] not in ('left', 'center', 'right'):
            raise ValueError('Invalid font or text alignment.')
        if w['style'] not in ('digital', 'flip', 'analog'):
            raise ValueError('Invalid clock style.')
        w['x'] = number(v.get('x', 0), 0, c['width'] - 1, 'Widget X', True)
        w['y'] = number(v.get('y', 0), 0, c['height'] - 1, 'Widget Y', True)
        w['w'] = number(v.get('w', 20), 1, c['width'] - w['x'], 'Widget width', True)
        w['h'] = number(v.get('h', 10), 1, c['height'] - w['y'], 'Widget height', True)
        w['hour24'] = bool(v.get('hour24', False))
        w['seconds'] = bool(v.get('seconds', False))
        w['format'] = v.get('format', 'MM/DD')
        if w['format'] not in ('MM/DD', 'DD/MM', 'YYYY-MM-DD', 'MON DD', 'dhms', 'hms', 'days', 'compact'):
            raise ValueError('Invalid date or countdown format.')
        dt = target_date(v.get('target', ''), c['timezone'])
        w['target'] = dt.isoformat() if dt else ''
        w['doneText'] = str(v.get('doneText', '00:00:00'))[:100]
        w['trigger'] = bool(v.get('trigger', False)) and w['type'] == 'countdown'
        w['sequence'] = str(v.get('sequence', ''))[:240]
        w['actionType'] = v.get('actionType', 'sequence')
        w['busyPolicy'] = v.get('busyPolicy', 'skip')
        if w['busyPolicy'] not in ('skip', 'replace') or w['actionType'] not in ('sequence', 'playlist'):
            raise ValueError('Invalid countdown playback action.')
        if w['sequence'] and (any(ch in w['sequence'] for ch in ('/', '\\', '\0')) or w['sequence'] in ('.', '..')):
            raise ValueError('Choose a sequence or playlist name, without a path.')
        if w['trigger'] and (not dt or not w['sequence']):
            raise ValueError('A sequence trigger needs a target date and a sequence or playlist.')
        c['widgets'].append(w)
    return c


def event_signature(w):
    return hashlib.sha256(json.dumps([w['target'], w['sequence'], w['actionType'], w['busyPolicy']]).encode()).hexdigest()[:24]


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.' + path.name, dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as f:
            json.dump(value, f, ensure_ascii=False, indent=2)
            f.write('\n')
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, 0o660)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def read_json(path, default):
    try:
        return json.loads(Path(path).read_text())
    except FileNotFoundError:
        return copy.deepcopy(default)
