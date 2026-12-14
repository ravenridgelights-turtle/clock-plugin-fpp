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
from .widget_effects import KINDS as TRANSITIONS

TYPES = ('clock', 'date', 'weekday', 'weekdays', 'temperature', 'weather', 'icon',
         'humidity', 'wind', 'countdown', 'text', 'line', 'rectangle',
         'ticker', 'tune', 'image', 'marquee', 'scoreboard')
LEAGUES = {'nfl': 'football/nfl', 'nba': 'basketball/nba', 'nhl': 'hockey/nhl', 'ncaaf':'football/college-football','mlb':'baseball/mlb'}
SPORT_EVENTS={'nfl':('score','touchdown','fieldGoal','safety','win'),'ncaaf':('score','touchdown','fieldGoal','safety','win'),'nba':('score','twoPointer','threePointer','freeThrow','win'),'nhl':('score','goal','win'),'mlb':('score','run','homeRun','win')}

PIXEL_FONTS = ('pixel8x8', 'pixel8x12', 'pixel8x16', 'pixel10x16', 'pixel12x20',
               'pixel16x24', 'pixel16x24bold', 'pixel24x32', 'pixel24x32bold', 'pixel7x10bold', 'pixel12x15bold')
FONTS = ('pixel', 'compact', 'bold', 'dots', 'seven', 'sevenSolid', 'sans', 'mono', 'serif') + PIXEL_FONTS + ('sansBold','sansItalic','sansBoldItalic','monoBold','serifBold','serifItalic')
FONT_FILES = dict(sans='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                  mono='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',
                  serif='/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf')
FONT_FILES.update(dict(sansBold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',sansItalic='/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf',sansBoldItalic='/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf',monoBold='/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf',serifBold='/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf',serifItalic='/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf'))
FONT_FILES.update({key+'Crisp':value for key,value in list(FONT_FILES.items())})
SCENE_FIELDS = ('widgets','brightness','background','backgroundImage','backgroundFit','backgroundOpacity')
MAX_LAYOUT_BYTES = 448*1024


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
                timezone='system', brightness=70, background='#000000', pauseDuringPlayback=True, returnDelay=10,
                backgroundImage='', backgroundFit='cover', backgroundOpacity=100, animationFPS=2,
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


def image_id(value):
    if value == '':
        return ''
    if not isinstance(value, str) or not re.fullmatch(r'[a-f0-9]{32}', value):
        raise ValueError('Choose an uploaded image.')
    return value


def choice(value, options, name):
    if value not in options:
        raise ValueError('Invalid ' + name + '.')
    return value


def animated(w):
    return w['type'] == 'ticker' or (w['type'] == 'marquee' and w.get('marqueeStyle', 'chase') != 'solid') or (w.get('textMotion','none')!='none' and w['type'] not in ('image','line','rectangle','marquee','icon') and not (w['type']=='clock' and w.get('style')=='analog'))


def _validate_layout(raw):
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
    c['backgroundImage'] = image_id(raw.get('backgroundImage', ''))
    c['backgroundFit'] = choice(raw.get('backgroundFit', 'cover'), ('cover', 'contain', 'stretch'), 'background fit')
    c['backgroundOpacity'] = number(raw.get('backgroundOpacity', 100), 0, 100, 'Background opacity', True)
    c['animationFPS'] = choice(raw.get('animationFPS', 2), (2, 5), 'animation frame rate')
    c['pauseDuringPlayback'] = bool(raw.get('pauseDuringPlayback', True))
    c['returnDelay'] = number(raw.get('returnDelay', 10), 0, 600, 'Return delay', True)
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
                 text=str(v.get('text', ''))[:6000 if v['type']=='ticker' else 500], locked=bool(v.get('locked', False)),
                 font=v.get('font', 'pixel'), align=v.get('align', 'center'),
                 style=v.get('style', 'digital'),
                 fontSize=number(v.get('fontSize', 0), 0, 2048, 'Text height', True))
        if w['font'] not in FONTS or w['align'] not in ('left', 'center', 'right'):
            raise ValueError('Invalid font or text alignment.')
        w['textEffect'] = choice(v.get('textEffect','none'),('none','outline','shadow','both'),'text effect')
        w['fontRendering'] = choice(v.get('fontRendering','crisp'),('crisp','smooth'),'font rendering')
        w['textSizing'] = choice(v.get('textSizing','fit'),('fit','height','native'),'text sizing')
        w['outlineColor'] = color(v.get('outlineColor','#000000'))
        w['outlineSize'] = number(v.get('outlineSize',1),1,4,'Outline width',True)
        w['shadowColor'] = color(v.get('shadowColor','#000000'))
        w['shadowX'] = number(v.get('shadowX',1),-8,8,'Shadow X',True)
        w['shadowY'] = number(v.get('shadowY',1),-8,8,'Shadow Y',True)
        w['textDepth']=number(v.get('textDepth',0),0,8,'3D text depth',True)
        w['depthColor']=color(v.get('depthColor','#6b1820'))
        w['depthDirection']=choice(v.get('depthDirection','downright'),('downright','downleft','upright','upleft'),'3D depth direction')
        w['textMotion']=choice(v.get('textMotion','none'),('none','pop','float','tilt','scrollLeft','scrollRight','scrollUp','scrollDown','flipHorizontal','flipVertical','spin'),'Text motion')
        w['motionPeriod']=number(v.get('motionPeriod',3),.5,60,'Text animation period')
        w['motionAmount']=number(v.get('motionAmount',3),1,8,'Text animation amount',True)
        w['motionSpeed']=number(v.get('motionSpeed',10),1,80,'Text scroll speed',True)
        w['motionGap']=number(v.get('motionGap',24),0,256,'Text scroll gap',True)
        for side in ('in','out'):
            w[side+'Transition']=choice(v.get(side+'Transition','none'),TRANSITIONS,side.title()+' transition')
            w[side+'Seconds']=number(v.get(side+'Seconds',1),0,120,side.title()+' transition seconds')
        w['startDelay']=number(v.get('startDelay',0),0,86400,'Widget start delay')
        w['displaySeconds']=number(v.get('displaySeconds',0),0,86400,'Widget display seconds')
        w['transitionEase']=choice(v.get('transitionEase','smooth'),('linear','smooth'),'Transition easing')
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
        if w['type'] == 'countdown':
            w['countdownPreset'] = choice(v.get('countdownPreset','custom'),('custom','christmas','newyear','halloween'),'holiday preset')
            w['countdownStyle'] = choice(v.get('countdownStyle','plain'),('plain','card','badge'),'countdown style')
            w['countdownDays'] = choice(v.get('countdownDays','duration'),('calendar','duration'),'countdown day counting')
            w['countdownTitle'] = str(v.get('countdownTitle',{'christmas':'CHRISTMAS','newyear':'NEW YEAR','halloween':'HALLOWEEN'}.get(w['countdownPreset'],'COUNTDOWN')))[:60]
            w['countdownIconMode'] = choice(v.get('countdownIconMode','event'),('event','month','custom','none'),'countdown icon')
            w['countdownIcon'] = str(v.get('countdownIcon',''))[:32]
            if any(ord(ch)<32 for ch in w['countdownTitle']+w['countdownIcon']):
                raise ValueError('Use a single line for the countdown title and icon.')
            w['countdownLabelFont'] = choice(v.get('countdownLabelFont','pixel'),FONTS,'countdown label font')
            w['repeatYearly'] = bool(v.get('repeatYearly',False)) and w['countdownPreset']!='custom' and not w['trigger']

        w['sequence'] = str(v.get('sequence', ''))[:240]
        w['actionType'] = v.get('actionType', 'sequence')
        w['busyPolicy'] = v.get('busyPolicy', 'skip')
        if w['busyPolicy'] not in ('skip', 'replace') or w['actionType'] not in ('sequence', 'playlist'):
            raise ValueError('Invalid countdown playback action.')
        if w['sequence'] and (any(ch in w['sequence'] for ch in ('/', '\\', '\0')) or w['sequence'] in ('.', '..')):
            raise ValueError('Choose a sequence or playlist name, without a path.')
        if w['trigger'] and (not dt or not w['sequence']):
            raise ValueError('A sequence trigger needs a target date and a sequence or playlist.')
        if w['type'] in ('weekday', 'weekdays'):
            w['weekdayMode'] = choice(v.get('weekdayMode', 'all' if w['type'] == 'weekdays' else 'current'),
                                      ('current', 'all'), 'weekday display')
            w['weekdayFormat'] = choice(v.get('weekdayFormat', 'short' if w['type'] == 'weekdays' else 'long'),
                                        ('short', 'long'), 'weekday name')
        if w['type'] == 'tune':
            w['label'] = str(v.get('label', 'TUNE TO'))[:60]
            w['station'] = str(v.get('station', '89.3'))[:30]
            w['band'] = str(v.get('band', 'FM'))[:20]
            w['tuneLayout'] = choice(v.get('tuneLayout', 'stacked'), ('stacked', 'inline'), 'Tune To layout')
        if w['type'] == 'ticker':
            w['source'] = choice(v.get('source', 'custom'), ('custom', 'espn'), 'ticker source')
            w['direction'] = choice(v.get('direction', 'left'), ('left', 'right'), 'ticker direction')
            w['speed'] = number(v.get('speed', 10), 1, 40, 'Scroll speed', True)
            w['gap'] = number(v.get('gap', 24), 4, 256, 'Ticker gap', True)
            leagues = v.get('leagues', ['nfl'])
            if not isinstance(leagues, list) or not leagues or any(k not in LEAGUES for k in leagues):
                raise ValueError('Choose NFL, college football, NBA, NHL or MLB.')
            w['leagues'] = list(dict.fromkeys(leagues))
            teams = v.get('teams', {})
            if teams==[]:teams={}  # PHP's associative JSON bridge encodes an empty object as [].
            if not isinstance(teams, dict):
                raise ValueError('Invalid team selection.')
            w['sportsLogos']=bool(v.get('sportsLogos',False))
            w['sportsNames']=choice(v.get('sportsNames','abbr'),('abbr','name'),'ticker team labels')
            w['includeLive']=bool(v.get('includeLive',False))
            game_picks=v.get('selectedGames',{})
            if game_picks==[]:game_picks={}
            if not isinstance(game_picks,dict):raise ValueError('Invalid game selection.')
            w['selectedGames']={}
            w['teams'] = {}
            for league in LEAGUES:
                entries = teams.get(league, [])
                if not isinstance(entries, list) or len(entries) > 40 or any(not isinstance(t, str) or not re.fullmatch(r'[0-9]{1,8}', t) for t in entries):
                    raise ValueError('Choose teams from the league list.')
                w['teams'][league] = list(dict.fromkeys(entries))
                games=game_picks.get(league,[])
                if not isinstance(games,list) or len(games)>40 or any(not isinstance(ident,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}',ident) for ident in games):
                    raise ValueError('Choose up to 40 games from the live game list per league.')
                w['selectedGames'][league]=list(dict.fromkeys(games))
        if w['type']=='scoreboard':
            w['scoreboardLeague']=choice(v.get('scoreboardLeague','nfl'),LEAGUES,'scoreboard league')
            w['scoreboardTeam']=str(v.get('scoreboardTeam',''))
            w['scoreboardGame']=str(v.get('scoreboardGame',''))
            if w['scoreboardTeam'] and not re.fullmatch(r'[0-9]{1,8}',w['scoreboardTeam']):raise ValueError('Choose a team from the ESPN list.')
            if w['scoreboardGame'] and not re.fullmatch(r'[A-Za-z0-9_-]{1,40}',w['scoreboardGame']):raise ValueError('Choose a game from the ESPN list.')
            w['scoreboardLogos']=bool(v.get('scoreboardLogos',True))
            w['scoreboardNames']=choice(v.get('scoreboardNames','abbr'),('abbr','name'),'team label style')
            w['scoreboardDetails']=bool(v.get('scoreboardDetails',True))
            text=v.get('scoreboardText',{})
            if text==[]:text={}
            if not isinstance(text,dict):raise ValueError('Invalid scoreboard text styles.')
            w['scoreboardText']={}
            for part in ('team','status','start','matchup','meta'):
                style=text.get(part,{})
                if not isinstance(style,dict):raise ValueError('Invalid scoreboard text section.')
                w['scoreboardText'][part]=dict(font=choice(style.get('font','pixel'),FONTS,'scoreboard label font'),fontSize=number(style.get('fontSize',0),0,2048,'Scoreboard label height',True),color=color(style.get('color','#dce3ec')),align=choice(style.get('align','center'),('left','center','right'),'scoreboard label alignment'),visible=bool(style.get('visible',True)),fontRendering=choice(style.get('fontRendering','crisp'),('crisp','smooth'),'scoreboard label rendering'))

            w['scoreboardStreaming']=bool(v.get('scoreboardStreaming',False))
            w['scoreboardDelay']=number(v.get('scoreboardDelay',0),0,600,'Streaming delay (seconds)',True)
            w['scoreboardActions']=bool(v.get('scoreboardActions',False))
            w['scoreboardActionTeam']=choice(v.get('scoreboardActionTeam','follow'),('follow','home','away','both'),'scoring action team')
            w['scoreboardBusyPolicy']=choice(v.get('scoreboardBusyPolicy','skip'),('skip','queue','replace'),'scoring playback policy')
            actions=v.get('scoreActions',{})
            if actions==[]:actions={}
            if not isinstance(actions,dict):raise ValueError('Invalid scoring actions.')
            w['scoreActions']={}
            for event in SPORT_EVENTS[w['scoreboardLeague']]:
                action=actions.get(event,{})
                if not isinstance(action,dict):raise ValueError('Invalid scoring action.')
                name=str(action.get('sequence',''))[:240]
                if name and (any(ch in name for ch in ('/','\\','\0')) or name in ('.','..')):raise ValueError('Choose a sequence or playlist name, without a path.')
                w['scoreActions'][event]=dict(sequence=name,actionType=choice(action.get('actionType','sequence'),('sequence','playlist'),'scoring action type'))
            if w['scoreboardActions']:
                if not any(a['sequence'] for a in w['scoreActions'].values()):raise ValueError('Choose at least one scoring sequence or playlist before enabling actions.')
                if not (w['scoreboardTeam'] or w['scoreboardGame']):raise ValueError('Choose a team or a specific game before enabling actions.')
                if w['scoreboardActionTeam']=='follow' and not w['scoreboardTeam']:raise ValueError('Choose a followed team, or use Home, Away or Both for actions.')
        if w['type'] == 'image':
            w['image'] = image_id(v.get('image', ''))
            w['fit'] = choice(v.get('fit', 'contain'), ('contain', 'cover', 'stretch'), 'image fit')
            w['opacity'] = number(v.get('opacity', 100), 0, 100, 'Image opacity', True)
        if w['type'] == 'marquee':
            w['marqueeStyle'] = choice(v.get('marqueeStyle', 'chase'), ('chase', 'blink', 'solid'), 'marquee style')
            palette = v.get('palette', ['#ff3b4e', '#ffe55c', '#42a5ff'])
            if not isinstance(palette, list) or not 1 <= len(palette) <= 6:
                raise ValueError('Choose one to six marquee colors.')
            w['palette'] = [color(c) for c in palette]
            w['speed'] = number(v.get('speed', 8), 1, 40, 'Marquee speed', True)
            w['bulbSize'] = number(v.get('bulbSize', 2), 1, 16, 'Bulb size', True)
            w['bulbGap'] = number(v.get('bulbGap', 1), 0, 16, 'Bulb gap', True)
            w['thickness'] = number(v.get('thickness', 1), 1, 8, 'Border thickness', True)
        c['widgets'].append(w)
    if sum(animated(w) for w in c['widgets']) > 4:
        raise ValueError('Use up to four moving text, ticker or marquee widgets per scene to limit player load.')
    if sum(w['type']=='scoreboard' and w['scoreboardActions'] for w in c['widgets'])>8:raise ValueError('Use up to eight action-enabled scoreboards per scene.')
    return c


def scene_layout(config, ident=None):
    """A small view of one scene; only this view is rendered or animated."""
    scenes=config.get('scenes',[])
    if not scenes: return config
    ident=ident or config['selectedScene']
    selected=next((s for s in scenes if s['id']==ident),None)
    if selected is None: raise ValueError('Scene not found.')
    return dict({k:v for k,v in config.items() if k!='scenes'},sceneDuration=selected['duration'],**{k:selected[k] for k in SCENE_FIELDS})


def scene_widgets(config, enabled_only=False):
    if not config.get('scenes'): return config['widgets']
    return [w for s in config['scenes'] if not enabled_only or s['enabled'] for w in s['widgets']]


def validate(raw):
    if not isinstance(raw,dict): raise ValueError('The layout must be a JSON object.')
    source=raw.get('scenes')
    if source is None:
        source=[dict(id='scene_1',name='Scene 1',**{k:raw[k] for k in SCENE_FIELDS if k in raw})]
    if not isinstance(source,list) or not 1<=len(source)<=80:
        raise ValueError('Use up to 16 user scenes and 64 automatic game scenes (80 total).')
    selected=raw.get('selectedScene',source[0].get('id') if isinstance(source[0],dict) else '')
    scenes=[];ids=set();widget_ids=set();current=None
    for value in source:
        if not isinstance(value,dict): raise ValueError('Invalid scene.')
        ident=value.get('id','')
        if not isinstance(ident,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',ident) or ident in ids:
            raise ValueError('Each scene needs a unique ID.')
        ids.add(ident)
        data=dict(raw,**{k:v for k,v in value.items() if k in SCENE_FIELDS})
        # The top-level view is the selected editor scene. Keeping it writable
        # preserves old layouts and API clients while the other scenes survive.
        if ident==selected: data.update({k:raw[k] for k in SCENE_FIELDS if k in raw})
        layout=_validate_layout(data)
        name=str(value.get('name','Scene '+str(len(scenes)+1)))[:80].strip() or 'Scene'
        if any(ord(ch)<32 for ch in name): raise ValueError('Use a single line for the scene name.')
        scene=dict(id=ident,name=name,enabled=bool(value.get('enabled',True)),
                   duration=number(value.get('duration',15),1,86400,'Scene duration',True),
                   day=bool(value.get('day',True)),night=bool(value.get('night',True)),
                   **{k:layout[k] for k in SCENE_FIELDS})
        auto=value.get('autoGame')
        if auto is not None:
            if not isinstance(auto,dict) or auto.get('league') not in LEAGUES or not isinstance(auto.get('id'),str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}',auto['id']):raise ValueError('Invalid live-game scene marker.')
            scene['autoGame']=dict(league=auto['league'],id=auto['id'])
            if auto.get('finalAt'):scene['autoGame']['finalAt']=number(auto['finalAt'],0,4102444800,'Game final timestamp')
        for w in scene['widgets']:
            if w['id'] in widget_ids: raise ValueError('Widget IDs must be unique across scenes. Duplicate a scene in the editor to create fresh IDs.')
            widget_ids.add(w['id'])
        if ident==selected: current=layout
        scenes.append(scene)
    if current is None: raise ValueError('Choose a valid selected scene.')
    if sum(not s.get('autoGame') for s in scenes)>16:raise ValueError('Use up to 16 user-created scenes.')
    if sum(bool(s.get('autoGame')) for s in scenes)>64:raise ValueError('Use up to 64 automatic game scenes.')
    if sum(w['type']=='scoreboard' and w['scoreboardActions'] for s in scenes for w in s['widgets'])>8:raise ValueError('Use up to eight action-enabled scoreboards across all scenes.')
    if len(widget_ids)>320: raise ValueError('Use up to 320 widgets across all scenes (40 per scene).')
    if sum(w['type']=='scoreboard' and w.get('scoreboardStreaming') for s in scenes for w in s['widgets'])>8:raise ValueError('Use up to eight streaming-delay scoreboards across all scenes.')
    live=raw.get('liveScenes',{})
    if live==[]:live={}
    if not isinstance(live,dict):raise ValueError('Invalid live-game scene settings.')
    leagues=live.get('leagues',['nfl'])
    if not isinstance(leagues,list) or not leagues or any(k not in LEAGUES for k in leagues):raise ValueError('Choose a live-game scene league.')
    ignored=live.get('ignored',[])
    if not isinstance(ignored,list) or len(ignored)>128 or any(not isinstance(k,str) or not re.fullmatch(r'(nfl|ncaaf|nba|nhl|mlb):[A-Za-z0-9_-]{1,40}',k) for k in ignored):raise ValueError('Invalid dismissed live-game scenes.')
    live_settings=dict(enabled=bool(live.get('enabled',False)),leagues=list(dict.fromkeys(leagues)),duration=number(live.get('duration',15),1,86400,'Live-game scene duration',True),ignored=list(dict.fromkeys(ignored)))
    solar=raw.get('dayNight',{})
    if not isinstance(solar,dict): raise ValueError('Invalid day/night settings.')
    daynight=dict(enabled=bool(solar.get('enabled',False)),
                  dayStart=choice(solar.get('dayStart','Dawn'),('Dawn','SunRise','time'),'day start'),
                  nightStart=choice(solar.get('nightStart','Dusk'),('Dusk','SunSet','time'),'night start'))
    for period,default in (('day','07:00'),('night','19:00')):
        value=solar.get(period+'Time',default)
        if not isinstance(value,str) or not re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]',value):
            raise ValueError('Use HH:MM for day/night clock times.')
        daynight[period+'Time']=value
        daynight[period+'Offset']=number(solar.get(period+'Offset',0),-720,720,'Solar offset (minutes)',True)
    if daynight['dayStart']==daynight['nightStart']=='time' and daynight['dayTime']==daynight['nightTime'] and daynight['dayOffset']==daynight['nightOffset']:
        raise ValueError('Day and night must start at different times.')
    single=raw.get('singleScene',scenes[0]['id'])
    if single not in ids: single=next((s['id'] for s in scenes if s['enabled']),scenes[0]['id'])
    current.update(version=2,scenes=scenes,selectedScene=selected,singleScene=single,
                   playMode=choice(raw.get('playMode','single'),('single','cycle'),'scene playback mode'),dayNight=daynight,liveScenes=live_settings)
    if len(json.dumps(current,ensure_ascii=False).encode())>MAX_LAYOUT_BYTES:
        raise ValueError('The scene collection is too large. Use less ticker text or fewer widgets (448 KiB limit).')
    return current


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
