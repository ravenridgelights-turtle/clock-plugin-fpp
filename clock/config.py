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
         'ticker', 'tune', 'image', 'marquee', 'scoreboard', 'shape', 'birthday', 'video')
LEAGUES = {'nfl': 'football/nfl', 'nba': 'basketball/nba', 'nhl': 'hockey/nhl', 'ncaaf':'football/college-football','mlb':'baseball/mlb'}
SPORT_EVENTS={'nfl':('score','touchdown','fieldGoal','extraPoint','safety','win'),'ncaaf':('score','touchdown','fieldGoal','extraPoint','safety','win'),'nba':('score','twoPointer','threePointer','freeThrow','win'),'nhl':('score','goal','win'),'mlb':('score','run','homeRun','win')}

from .fonts import FONTS, FONT_FILES, PIXELS as PIXEL_FONTS, normalize as normalize_font, remember_face
SCENE_FIELDS = ('widgets','brightness','background','backgroundImage','backgroundFit','backgroundOpacity')
MAX_LAYOUT_BYTES = 448*1024


# Sent once with the initial editor snapshot. Creation defaults are distinct
# from the legacy fallbacks used when a saved field was never present.
WIDGET_SCHEMA=json.loads(Path(__file__).with_name('widget-schema.json').read_text())


def field_number(key,value,label=None):
    return number(value,*WIDGET_SCHEMA['limits'][key],label or key,key not in WIDGET_SCHEMA['decimal'])


def extensions(source,target):
    # Preserve opaque future metadata without forwarding unknown properties
    # into active settings or rendering/command options.
    if 'extensions' not in source:return
    extra=source['extensions']
    def safe(item,depth):
        if depth>8:return False
        if isinstance(item,list):return all(safe(v,depth+1) for v in item)
        if isinstance(item,dict):
            return all(isinstance(k,str) and k not in ('__proto__','constructor','prototype')
                       and safe(v,depth+1) for k,v in item.items())
        return item is None or isinstance(item,(int,str,bool)) or isinstance(item,float) and math.isfinite(item)
    if not isinstance(extra,dict) or not safe(extra,0) or len(json.dumps(extra).encode())>16384:
        raise ValueError('Invalid or oversized extension metadata.')
    target['extensions']=copy.deepcopy(extra)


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


def type_effects(v,w,nested=False):
    if 'textMetrics' in v:
        w['textMetrics']=choice(v['textMetrics'],('natural','legacy'),'type metrics')
    if 'effectFit' in v:
        w['effectFit']=choice(v['effectFit'],('clip','inside'),'effect fit')
    if not nested or 'textEffect' in v:
        w['textEffect'] = choice(v.get('textEffect','none'),('none','outline','shadow','both'),'text effect')
    if not nested or 'fontRendering' in v:
        w['fontRendering'] = choice(v.get('fontRendering','crisp'),('crisp','smooth'),'font rendering')
    if not nested or 'textSizing' in v:
        w['textSizing'] = choice(v.get('textSizing','fit'),('fit','height','native'),'text sizing')
    if not nested or 'outlineColor' in v:
        w['outlineColor'] = color(v.get('outlineColor','#000000'))
    if not nested or 'outlineSize' in v:
        w['outlineSize'] = field_number('outlineSize',v.get('outlineSize', 1),'Outline width')
    if not nested or 'shadowColor' in v:
        w['shadowColor'] = color(v.get('shadowColor','#000000'))
    if not nested or 'shadowX' in v:
        w['shadowX'] = field_number('shadowX',v.get('shadowX', 1),'Shadow X')
    if not nested or 'shadowY' in v:
        w['shadowY'] = field_number('shadowY',v.get('shadowY', 1),'Shadow Y')
    if not nested or 'textDepth' in v:
        w['textDepth']=field_number('textDepth',v.get('textDepth', 0),'3D text depth')
    if not nested or 'depthColor' in v:
        w['depthColor']=color(v.get('depthColor','#6b1820'))
    if not nested or 'depthDirection' in v:
        w['depthDirection']=choice(v.get('depthDirection','downright'),('downright','downleft','upright','upleft'),'3D depth direction')
    if 'outlineShape' in v:w['outlineShape']=choice(v['outlineShape'],('square','cross','open'),'outline shape')


def label_options(v,w):
    # Optional labels stay sparse even on layouts with dozens of generated games.
    keys={}
    if w['type'] in ('clock','date','text','ticker','weekday','weekdays','tune','weather','temperature','wind','humidity'):
        keys.update(weekdayNames=280,weekdayShortNames=140,monthNames=480,monthShortNames=240,
                    dateSeparator=8,timeSeparator=8,locationLabel=80,weatherFallback=80,
                    temperatureUnit=16,humidityUnit=16,windUnit=16)
        if 'hideMissing' in v:w['hideMissing']=bool(v['hideMissing'])
    if w['type'] in ('weekday','weekdays'):
        if 'weekStart' in v:w['weekStart']=number(v['weekStart'],0,6,'First weekday',True)
        if 'weekDirection' in v:w['weekDirection']=choice(v['weekDirection'],('row','column'),'Week direction')
        if 'weekGap' in v:w['weekGap']=field_number('weekGap',v['weekGap'],'Weekday gap')
    if w['type']=='countdown':
        keys.update(daySuffix=12,hourSuffix=12,timeSeparator=8,singleDay=40,manyDays=40,
                    singleCaption=80,manyCaption=80,compactCaption=80,hmsCaption=80,
                    fullCaption=80,missingTarget=80,missingCaption=80)
    if w['type']=='birthday':keys.update(birthdayFormat=200)
    for key,limit in keys.items():
        if key in v and str(v[key])!='':w[key]=str(v[key])[:limit]


def typography(raw,style):
    # Store only chosen options. Old layouts need no extra bytes per field.
    for key in ('textOpacity','textPadding','textOffsetX','textOffsetY','letterSpacing','wordSpacing','textWidth','lineGap','minFont','maxFont'):
        if key in raw:style[key]=field_number(key,raw[key])
    if 'integerScale' in raw:style['integerScale']=bool(raw['integerScale'])
    if 'verticalAlign' in raw:style['verticalAlign']=choice(raw['verticalAlign'],('top','middle','bottom'),'vertical alignment')
    if 'wrapText' in raw:style['wrapText']=bool(raw['wrapText'])
    if style.get('maxFont') and style.get('minFont',1)>style['maxFont']:
        raise ValueError('Minimum text height exceeds maximum height.')


def section_motion(raw,style):
    for key in ('partWidth','partHeight'):
        if key in raw:style[key]=field_number(key,raw[key])
    if 'textMotion' in raw:
        style['textMotion']=choice(raw['textMotion'],('none','scrollOverflow','scrollLeft','scrollRight','scrollUp','scrollDown','float','tilt','pop'),'Section motion')
    if 'motionPeriod' in raw:style['motionPeriod']=field_number('motionPeriod',raw['motionPeriod'],'Section animation period')
    if 'motionSpeed' in raw:style['motionSpeed']=field_number('motionSpeed',raw['motionSpeed'],'Section scroll speed')


def animated(w):
    if w.get("hidden"):return False
    flags={'ampm':'clockShowAmPm','date':'clockShowDate','weather':'clockShowWeather'} if w['type']=='clock' else {}
    if any(s.get('visible',True) and s.get('textMotion','none')!='none' and (key not in flags or w.get(flags[key]))
           for k in ('textStyles','scoreboardText') for key,s in w.get(k,{}).items()):return True
    return (w['type']=='image' and w.get('pictureMotion','still')!='still') or bool(w.get('layerAnimate')) or w['type'] in ('ticker','video') or (w['type'] == 'marquee' and w.get('marqueeStyle', 'chase') != 'solid') or (w.get('textMotion','none')!='none' and w['type'] not in ('image','line','rectangle','marquee','icon') and not (w['type']=='clock' and w.get('style')=='analog'))


def _validate_layout(raw, nested=False):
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
    c['storageReserveMiB']=number(raw.get('storageReserveMiB',128),32,1048576,'FPP storage reserve',True)
    c['brightness'] = number(raw.get('brightness', 70), 1, 100, 'Brightness', True)
    c['background'] = color(raw.get('background', '#000000'))
    c['backgroundImage'] = image_id(raw.get('backgroundImage', ''))
    c['backgroundFit'] = choice(raw.get('backgroundFit', 'cover'), ('cover', 'contain', 'stretch'), 'background fit')
    c['backgroundOpacity'] = number(raw.get('backgroundOpacity', 100), 0, 100, 'Background opacity', True)
    c['animationFPS'] = choice(raw.get('animationFPS', 2), (2,5,10,20), 'animation frame rate')
    c['pauseDuringPlayback'] = bool(raw.get('pauseDuringPlayback', True))
    c['pauseBackgroundDuringShow']=bool(raw.get('pauseBackgroundDuringShow',True))
    c['preloadSeconds']=number(raw.get('preloadSeconds',2),0,5,'Next-scene look-ahead',True)
    c['returnDelay'] = number(raw.get('returnDelay', 10), 0, 600, 'Return delay', True)
    weather = raw.get('weather', {})
    if not isinstance(weather, dict):
        raise ValueError('Invalid weather settings.')
    c['weather'] = dict(enabled=bool(weather.get('enabled', False)),
                        label=str(weather.get('label', ''))[:120],
                        latitude=weather.get('latitude'), longitude=weather.get('longitude'),
                        units=weather.get('units', 'fahrenheit'))
    for name in ('city','region'):
        if weather.get(name):c['weather'][name]=str(weather[name])[:80]
    age=number(weather.get('maxAgeMinutes',60),15,60,'Weather retention',True)
    if age!=60:c['weather']['maxAgeMinutes']=age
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
                 font=normalize_font(v.get('font','pixel'),v.get('fontFamily',''),v.get('fontStyle','regular')), align=v.get('align', 'center'),
                 style=v.get('style', 'digital'),
                 fontSize=field_number('fontSize',v.get('fontSize', 0),'Text height'))
        if v.get('groupId'):
            if not isinstance(v['groupId'],str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',v['groupId']):
                raise ValueError('Invalid layer group ID.')
            w['groupId']=v['groupId']
        origins=v.get('pixelOrigins')
        if origins:
            if not isinstance(origins,dict) or len(origins)>192:raise ValueError('Invalid design coordinates.')
            w['pixelOrigins']={}
            for key,entry in origins.items():
                if (not isinstance(key,str) or not re.fullmatch(r'(?:(?:scoreboardText|textStyles)\.[a-zA-Z]{1,24}\.)?[a-zA-Z]{1,24}',key)
                    or not isinstance(entry,list) or len(entry)!=3 or any(type(n)!=int or abs(n)>2048 for n in entry) or not 1<=entry[2]<=2048):
                    raise ValueError('Invalid design coordinates.')
                w['pixelOrigins'][key]=entry
        if v.get("hidden") is True:w["hidden"]=True
        if 'unavailable' in v:
            w['unavailable']=choice(v['unavailable'],('default','hide','text','image'),'Missing data behavior')
            if 'fallbackText' in v:w['fallbackText']=str(v['fallbackText'])[:120]
            if 'fallbackImage' in v:w['fallbackImage']=image_id(v['fallbackImage'])
        if 'missingInfo' in v:w['missingInfo']=str(v['missingInfo'])[:80]
        remember_face(v,w)
        typography(v,w)
        if w['font'] not in FONTS or w['align'] not in ('left', 'center', 'right'):
            raise ValueError('Invalid font or text alignment.')
        w['blendMode']=choice(v.get('blendMode','normal'),('normal','add','screen','multiply','difference','lighten','darken','overlay'),'layer blending')
        w['layerOpacity']=field_number('layerOpacity',v.get('layerOpacity', 100),'Layer opacity')
        for key in ('layerBrightness','layerContrast','layerHue','layerSaturation','layerScale','layerScaleEnd',
                    'layerRotate','layerRotateEnd','layerX','layerY','layerXEnd','layerYEnd'):
            w[key]=field_number(key,v.get(key,WIDGET_SCHEMA['shared'][key]))
        if v.get('widgetAngle'):
            w['widgetAngle']=field_number('widgetAngle',v['widgetAngle'],'Widget angle')
        w['layerAnimate']=bool(v.get('layerAnimate',False));w['layerLoop']=bool(v.get('layerLoop',True));w['layerSeconds']=field_number('layerSeconds',v.get('layerSeconds', 5),'Layer animation seconds')
        frames=v.get('layerKeys',[])
        if not isinstance(frames,list) or len(frames)>16 or len(frames)==1:
            raise ValueError('Use 2 to 16 keyframes or clear the motion path.')
        if frames:
            path=[]
            for point in frames:
                if not isinstance(point,dict):raise ValueError('Invalid layer keyframe.')
                key=dict(tint=color(point.get('tint','#ffffff')),
                         ease=choice(point.get('ease','linear'),('linear','smooth','in','out','hold'),'keyframe curve'))
                for name,lo,hi,default in (('at',0,100,None),('x',-200,200,0),('y',-200,200,0),
                                           ('rotate',-360,360,0),('scale',1,400,100),('opacity',0,100,100)):
                    key[name]=number(point.get(name,default),lo,hi,'Keyframe '+name,True)
                if path and key['at']<=path[-1]['at']:raise ValueError('Keyframe times must increase.')
                path.append(key)
            if path[0]['at']!=0 or path[-1]['at']!=100:
                raise ValueError('Start the motion path at 0% and end at 100%.')
            w['layerKeys']=path
        w['layerFlipX']=bool(v.get('layerFlipX',False));w['layerFlipY']=bool(v.get('layerFlipY',False));w['chromaKey']=bool(v.get('chromaKey',False));w['chromaColor']=color(v.get('chromaColor','#000000'));w['chromaTolerance']=field_number('chromaTolerance',v.get('chromaTolerance', 0),'Chroma tolerance')
        palette=v.get('colorPalette',[])
        if not isinstance(palette,list) or len(palette)>8:raise ValueError('Use up to eight palette colors.')
        w['colorPalette']=[color(item) for item in palette];w['paletteMode']=choice(v.get('paletteMode','original'),('original','tint','horizontal','luminance'),'palette mode')
        if w['type']=='shape':
            from .shapes import KINDS
            w['shape']=choice(v.get('shape','star'),KINDS,'shape');w['shapeFilled']=bool(v.get('shapeFilled',True));w['shapeThickness']=field_number('shapeThickness',v.get('shapeThickness', 1),'Shape thickness')
        w['textTemplate']=str(v.get('textTemplate',''))[:500]
        label_options(v,w)
        styles=v.get('textStyles',{})
        if styles==[]:styles={}
        if not isinstance(styles,dict) or len(styles)>12:raise ValueError('Use up to twelve text sections.')
        w['textStyles']={}
        for part,style in styles.items():
            if part not in ('title','caption','label','value','hour','minute','date','weather','ampm','unit','band','second','separator','completed','icon','empty') or not isinstance(style,dict):raise ValueError('Invalid text section.')
            w['textStyles'][part]=dict(font=normalize_font(style.get('font',w['font'])),fontSize=field_number('fontSize',style.get('fontSize', 0),'Section font size'),color=color(style.get('color',w['color'])),align=choice(style.get('align','center'),('left','center','right'),'section alignment'),visible=bool(style.get('visible',True)),text=str(style.get('text',''))[:200],fontRendering=choice(style.get('fontRendering',w.get('fontRendering','crisp')),('crisp','smooth'),'section rendering'))
            remember_face(style,w['textStyles'][part])
            typography(style,w['textStyles'][part])
            type_effects(style,w['textStyles'][part],True)
            section_motion(style,w['textStyles'][part])
        if w['type']=='clock':
            for key in ('clockShowDate','clockShowWeather','clockShowAmPm','clockLeadingZero'):w[key]=bool(v.get(key,False))
            w['clockDateFormat']=str(v.get('clockDateFormat','%a %b %d'))[:80]
            w['clockAmPmPosition']=choice(v.get('clockAmPmPosition','inline'),
                ('inline','left','right','topLeft','topRight','bottomLeft','bottomRight','free'),'AM / PM position')
            for key in ('clockAmPmX','clockAmPmY'):
                w[key]=field_number(key,v.get(key,0),'AM / PM coordinate')
            for key in ('clockDatePosition','clockWeatherPosition'):
                w[key]=choice(v.get(key,'bottom'),('top','bottom','left','right'),'clock caption position')
        if w['type']=='birthday':
            w['birthdayPerson']=str(v.get('birthdayPerson',''))[:80];w['birthdayDays']=field_number('birthdayDays',v.get('birthdayDays', 0),'Upcoming birthday days');w['birthdayAge']=bool(v.get('birthdayAge',True));w['birthdayGreeting']=str(v.get('birthdayGreeting','HAPPY BIRTHDAY'))[:100];w['birthdayEmpty']=str(v.get('birthdayEmpty',''))[:100]
        type_effects(v,w)
        w['textMotion']=choice(v.get('textMotion','none'),('none','pop','float','tilt','scrollOverflow','scrollLeft','scrollRight','scrollUp','scrollDown','flipHorizontal','flipVertical','spin','trainToward','trainAway','approach','recede')+(('path',) if w['type']=='text' else ()),'Text motion')
        w['motionPeriod']=field_number('motionPeriod',v.get('motionPeriod', 3),'Text animation period')
        w['motionAmount']=field_number('motionAmount',v.get('motionAmount', 3),'Text animation amount')
        w['motionSpeed']=field_number('motionSpeed',v.get('motionSpeed', 10),'Text scroll speed')
        w['motionGap']=field_number('motionGap',v.get('motionGap', 24),'Text scroll gap')
        for side in ('in','out'):
            w[side+'Transition']=choice(v.get(side+'Transition','none'),TRANSITIONS,side.title()+' transition')
            w[side+'Seconds']=field_number(side+'Seconds',v.get(side+'Seconds',1),side.title()+' transition seconds')
        w['startDelay']=field_number('startDelay',v.get('startDelay', 0),'Widget start delay')
        w['displaySeconds']=field_number('displaySeconds',v.get('displaySeconds', 0),'Widget display seconds')
        w['transitionEase']=choice(v.get('transitionEase','smooth'),('linear','smooth'),'Transition easing')
        if w['style'] not in ('digital','flip','analog','stacked','diagonal','words','dots','ring'):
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
            w['newYearAnimation'] = bool(v.get('newYearAnimation',True))
            w['newYearLogoFireworks']=bool(v.get('newYearLogoFireworks',True))
            # Store a league-scoped team ID and display text only. Logo URLs
            # are always resolved from the server's own team catalog.
            w['newYearLeague']=choice(v.get('newYearLeague',''),('',*LEAGUES),'New Year logo league')
            w['newYearTeam']=str(v.get('newYearTeam','')) if w['newYearLeague'] else ''
            if w['newYearTeam'] and not re.fullmatch(r'[0-9]{1,8}',w['newYearTeam']):
                raise ValueError('Choose a New Year logo from the team list.')
            w['newYearTeamName']=' '.join(str(v.get('newYearTeamName','')).split())[:100] if w['newYearTeam'] else ''
            w['countdownStyle'] = choice(v.get('countdownStyle','plain'),('plain','card','badge'),'countdown style')
            w['countdownDays'] = choice(v.get('countdownDays','duration'),('calendar','duration'),'countdown day counting')
            w['countdownTitle'] = str(v.get('countdownTitle',{'christmas':'CHRISTMAS','newyear':'NEW YEAR','halloween':'HALLOWEEN'}.get(w['countdownPreset'],'COUNTDOWN')))[:60]
            w['countdownIconMode'] = choice(v.get('countdownIconMode','event'),('event','month','custom','none'),'countdown icon')
            w['countdownIcon'] = str(v.get('countdownIcon',''))[:32]
            if any(ord(ch)<32 for ch in w['countdownTitle']+w['countdownIcon']):
                raise ValueError('Use a single line for the countdown title and icon.')
            w['countdownLabelFont'] = normalize_font(v.get('countdownLabelFont','pixel'))
            remember_face(v,w,'countdownLabelFont')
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
            w['speed'] = field_number('speed',v.get('speed', 10),'Scroll speed')
            w['gap'] = field_number('gap',v.get('gap', 24),'Ticker gap')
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
            w['celebrationEnabled']=bool(v.get('celebrationEnabled',True));w['celebrationWin']=bool(v.get('celebrationWin',True))
            w['celebrationStyle']=choice(v.get('celebrationStyle','sport'),('sport','custom'),'celebration style');w['celebrationArea']=choice(v.get('celebrationArea','center'),('center','full'),'celebration area');w['celebrationTeam']=choice(v.get('celebrationTeam','both'),('both','follow','home','away'),'celebration team')
            for key,default in (('celebrationSeconds',7),('celebrationWinSeconds',10)):w[key]=field_number(key,v.get(key,default),'Celebration seconds')
            w['celebrationFont']=normalize_font(v.get('celebrationFont','pixel'));w['celebrationFontSize']=field_number('celebrationFontSize',v.get('celebrationFontSize', 0),'Celebration font size');w['celebrationColor']=color(v.get('celebrationColor','#ffffff'));w['celebrationSpeed']=field_number('celebrationSpeed',v.get('celebrationSpeed', 20),'Celebration scroll speed')
            remember_face(v,w,'celebrationFont')
            palette=v.get('celebrationPalette',[])
            if not isinstance(palette,list) or len(palette)>8:raise ValueError('Use up to eight celebration colors.')
            w['celebrationPalette']=[color(item) for item in palette]
            labels=v.get('celebrationLabels',{}) or {}
            if not isinstance(labels,dict):raise ValueError('Invalid celebration labels.')
            from .celebrations import TITLES
            w['celebrationLabels']={kind:str(value)[:100] for kind,value in labels.items() if kind in TITLES}
            custom=v.get('celebrationCustom')
            if custom:
                if not isinstance(custom,dict) or len(custom.get('widgets',[]))>8:raise ValueError('Use up to eight custom celebration widgets.')
                allowed=('text','shape','image','marquee','line','rectangle','clock','tune','ticker')
                if nested or any(item.get('type') not in allowed or item.get('source')=='espn' for item in custom.get('widgets',[]) if isinstance(item,dict)):raise ValueError('Use text, shapes, pictures and clock widgets in custom celebrations.')
                cw=number(custom.get('width',60),8,512,'Celebration canvas width',True);ch=number(custom.get('height',48),8,512,'Celebration canvas height',True)
                inner=_validate_layout(dict(raw,widgets=custom['widgets'],width=cw,height=ch),True)
                w['celebrationCustom']=dict(width=cw,height=ch,widgets=inner['widgets'])
            w['scoreboardLeague']=choice(v.get('scoreboardLeague','nfl'),LEAGUES,'scoreboard league')
            w['scoreboardTeam']=str(v.get('scoreboardTeam',''))
            w['scoreboardGame']=str(v.get('scoreboardGame',''))
            if w['scoreboardTeam'] and not re.fullmatch(r'[0-9]{1,8}',w['scoreboardTeam']):raise ValueError('Choose a team from the ESPN list.')
            if w['scoreboardGame'] and not re.fullmatch(r'[A-Za-z0-9_-]{1,40}',w['scoreboardGame']):raise ValueError('Choose a game from the ESPN list.')
            profile=v.get('scoreboardProfile')
            if (isinstance(profile,dict) and w['scoreboardTeam'] and profile.get('id')==w['scoreboardTeam']
                    and profile.get('league')==w['scoreboardLeague'] and isinstance(profile.get('name'),str) and profile['name'].strip()):
                # Retain display text and colors. Remote logo locations always come from ESPN.
                w['scoreboardProfile']=dict(id=w['scoreboardTeam'],league=w['scoreboardLeague'],name=profile['name'].strip()[:100],
                    shortName=str(profile.get('shortName') or '')[:100],abbreviation=str(profile.get('abbreviation') or '')[:12])
                for key in ('color','alternateColor'):
                    if isinstance(profile.get(key),str) and re.fullmatch(r'#[0-9a-fA-F]{6}',profile[key]):
                        w['scoreboardProfile'][key]=profile[key].lower()
            if 'scoreboardStat' in v:
                w['scoreboardStat']=choice(v['scoreboardStat'],('record','conference','division','conferenceRecord',
                    'conferenceStanding','divisionStanding','leagueStanding','rank','previousRecord','standing'),'team statistic')
            w['scoreboardCard']=choice(v.get('scoreboardCard','next'),('next','identity','banner','club','season'),'waiting card')
            if 'scoreboardOfflineText' in v:w['scoreboardOfflineText']=str(v['scoreboardOfflineText'])[:100]
            w['scoreboardLogos']=bool(v.get('scoreboardLogos',True))
            w['scoreboardNames']=choice(v.get('scoreboardNames','abbr'),('abbr','name'),'team label style')
            from .game_info import MODES,FIELDS
            w['scoreboardLayout']=choice(v.get('scoreboardLayout','classic'),MODES,'scoreboard layout')
            w['scoreboardInfo']=choice(v.get('scoreboardInfo','auto'),FIELDS,'scoreboard footer')
            pages=v.get('scoreboardPages',{})
            if pages==[]:pages={}
            if not isinstance(pages,dict):raise ValueError('Invalid scoreboard information rows.')
            if pages or w['scoreboardInfo'] in ('rotate','scoringSummary'):
                w['scoreboardPages']={}
                w['scoreboardPageSeconds']=field_number('scoreboardPageSeconds',v.get('scoreboardPageSeconds', 4),'Information row seconds')
                for state,fields in pages.items():
                    if (state not in ('pre','in','post') or not isinstance(fields,list) or len(fields)>8 or
                        any(k not in FIELDS or k in ('rotate','auto') for k in fields)):
                        raise ValueError('Choose up to eight information rows for each game state.')
                    w['scoreboardPages'][state]=list(dict.fromkeys(fields))
            w['scoreboardVs']=str(v.get('scoreboardVs','VS'))[:32]
            w['scoreboardSeparator']=str(v.get('scoreboardSeparator',' - '))[:12]
            w['scoreboardMessage']=str(v.get('scoreboardMessage',''))[:100]
            if 'scoreboardStartZone' in v:
                w['scoreboardStartZone']=choice(v['scoreboardStartZone'],('panel','venue','both'),'start time zone')
            if 'scoreboardVenueClock' in v:
                w['scoreboardVenueClock']=choice(v['scoreboardVenueClock'],('short','ampm','24'),'venue clock format')
            for key in ('scoreboardVenueFormat','scoreboardWeatherFormat'):
                if key in v:w[key]=str(v[key])[:80]
            for key in ('scoreboardVenueDate','scoreboardHideZone','scoreboardHideWeather','scoreboardWeatherIcon'):
                if key in v:w[key]=bool(v[key])
            w['scoreboardOutdoor']=v.get('scoreboardOutdoor') is True
            w['scoreboardCelsius']=bool(v.get('scoreboardCelsius',False))
            w['scoreboardDetails']=bool(v.get('scoreboardDetails',True))
            for key,default in (('scoreboardWaitingTitle','NEXT GAME'),('scoreboardWaitingText','Schedule not announced'),('scoreboardTeamLabel','')):
                w[key]=str(v.get(key,default))[:100]
            text=v.get('scoreboardText',{})
            if text==[]:text={}
            if not isinstance(text,dict):raise ValueError('Invalid scoreboard text styles.')
            w['scoreboardText']={}
            for key in ('scoreboardTicks','scoreboardField','scoreboardTopClock','scoreboardClock','scoreboardWinner',
                        'scoreboardTimeouts','scoreboardPossession','scoreboardDown','scoreboardYard','scoreboardPeriods','scoreboardLivePeriods','scoreboardReplay'):
                if key in v:w[key]=bool(v[key])
            for part in ('team','status','start','matchup','meta','away','home','holder','ball','timeouts','down',
                         'periods','awayPeriods','homePeriods','score','missing','yard','awayTimeouts','homeTimeouts','winner'):
                if part not in ('team','status','start','matchup','meta') and part not in text:continue
                style=text.get(part,{})
                if not isinstance(style,dict):raise ValueError('Invalid scoreboard text section.')
                w['scoreboardText'][part]=dict(font=normalize_font(style.get('font','pixel')),fontSize=field_number('fontSize',style.get('fontSize', 0),'Scoreboard label height'),color=color(style.get('color','#dce3ec')),align=choice(style.get('align','center'),('left','center','right'),'scoreboard label alignment'),visible=bool(style.get('visible',True)),fontRendering=choice(style.get('fontRendering','crisp'),('crisp','smooth'),'scoreboard label rendering'),text=str(style.get('text',''))[:200])
                remember_face(style,w['scoreboardText'][part])
                typography(style,w['scoreboardText'][part])
                type_effects(style,w['scoreboardText'][part],True)
                section_motion(style,w['scoreboardText'][part])

            w['scoreboardStreaming']=bool(v.get('scoreboardStreaming',False))
            w['scoreboardDelay']=field_number('scoreboardDelay',v.get('scoreboardDelay', 0),'Streaming delay (seconds)')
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
                from .remote import action as validate_action
                w['scoreActions'][event]=validate_action(action)
            if w['scoreboardActions']:
                if not any(a['sequence'] for a in w['scoreActions'].values()):raise ValueError('Choose at least one scoring sequence or playlist before enabling actions.')
                if not (w['scoreboardTeam'] or w['scoreboardGame']):raise ValueError('Choose a team or a specific game before enabling actions.')
                if w['scoreboardActionTeam']=='follow' and not w['scoreboardTeam']:raise ValueError('Choose a followed team, or use Home, Away or Both for actions.')
        if w['type']=='video':
            from .video import url as video_url
            w['videoSource']=choice(v.get('videoSource','file'),('file','url'),'video source');w['videoFile']=str(v.get('videoFile',''))[:250];w['videoUrl']=video_url(v.get('videoUrl',''));w['videoLoop']=bool(v.get('videoLoop',True));w['videoLive']=bool(v.get('videoLive',False));w['videoStart']=field_number('videoStart',v.get('videoStart', 0),'Video start (seconds)');w['fit']=choice(v.get('fit','contain'),('contain','cover','stretch'),'video fit')
            if w['videoFile'] and not (re.fullmatch(r'[a-f0-9]{32}',w['videoFile']) or w['videoFile'].startswith('fpp:') and '/' not in w['videoFile'][4:] and '\\' not in w['videoFile'][4:]):raise ValueError('Choose a video from the library.')
        for key in ('cropLeft','cropRight','cropTop','cropBottom'):w[key]=field_number(key,v.get(key,0),'Picture crop (%)')
        if w['cropLeft']+w['cropRight']>=100 or w['cropTop']+w['cropBottom']>=100:raise ValueError('Picture crop must leave some of the image visible.')
        if w['type']=='image' or w['type']=='text' and w['textMotion']=='path':
            from . import pictures
            pictures.validate(v,w)
            if w['type']=='image':
                for flag in ('trimTransparent','transparentBlack'):
                    if flag in v:w[flag]=bool(v[flag])
                if 'blackThreshold' in v:w['blackThreshold']=field_number('blackThreshold',v['blackThreshold'],'Black threshold')
            if w['type']=='text':
                w['pictureMotion']=w.get('pictureMotion','left')
                w['textFlow']=choice(v.get('textFlow','block'),('block','words','vertical'),'Moving text layout')
                w['wordSeconds']=field_number('wordSeconds',v.get('wordSeconds', 1),'Word time')
        if w['type'] == 'image':
            w['celebrationTeamLogo']=bool(v.get('celebrationTeamLogo',False)) if nested else False
            w['image'] = image_id(v.get('image', ''))
            w['fit'] = choice(v.get('fit', 'contain'), ('contain', 'cover', 'stretch'), 'image fit')
            w['opacity'] = field_number('opacity',v.get('opacity', 100),'Image opacity')
        if w['type'] == 'marquee':
            w['marqueeStyle'] = choice(v.get('marqueeStyle', 'chase'), ('chase', 'blink', 'solid'), 'marquee style')
            palette = v.get('palette', ['#ff3b4e', '#ffe55c', '#42a5ff'])
            if not isinstance(palette, list) or not 1 <= len(palette) <= 6:
                raise ValueError('Choose one to six marquee colors.')
            w['palette'] = [color(c) for c in palette]
            w['speed'] = field_number('speed',v.get('speed', 8),'Marquee speed')
            w['bulbSize'] = field_number('bulbSize',v.get('bulbSize', 2),'Bulb size')
            w['bulbGap'] = field_number('bulbGap',v.get('bulbGap', 1),'Bulb gap')
            w['thickness'] = field_number('thickness',v.get('thickness', 1),'Border thickness')
        extensions(v,w)
        c['widgets'].append(w)
    if sum(animated(w) for w in c['widgets']) > 4:
        raise ValueError('Use up to four moving text, ticker or marquee widgets per scene to limit player load.')
    if sum(w['type']=='video' for w in c['widgets'])>1:raise ValueError('Use one video widget per scene to limit decoder load.')
    if sum(w['type']=='scoreboard' and w['scoreboardActions'] for w in c['widgets'])>8:raise ValueError('Use up to eight action-enabled scoreboards per scene.')
    return c


def scene_layout(config, ident=None):
    """A small view of one scene; only this view is rendered or animated."""
    scenes=config.get('scenes',[])
    if not scenes: return config
    ident=ident or config['selectedScene']
    selected=next((s for s in scenes if s['id']==ident),None)
    if selected is None: raise ValueError('Scene not found.')
    view=dict({k:v for k,v in config.items() if k!='scenes'},sceneDuration=selected['duration'],**{k:selected[k] for k in SCENE_FIELDS})
    view['widgets']=[w for w in view['widgets'] if not w.get('hidden')]
    return view


def scene_widgets(config, enabled_only=False):
    if not config.get('scenes'): return config['widgets']
    return [w for s in config['scenes'] if not enabled_only or s['enabled'] for w in s['widgets']]


def validate(raw):
    if not isinstance(raw,dict): raise ValueError('The layout must be a JSON object.')
    version=raw.get('version',1)
    if type(version)!=int or version not in (1,2):
        raise ValueError('Unsupported layout version. Keep the original file and update ShellGlow before importing.')
    source=raw.get('scenes')
    if source is None:
        source=[dict(id='scene_1',name='Scene 1',**{k:raw[k] for k in SCENE_FIELDS if k in raw})]
    if not isinstance(source,list) or not 1<=len(source)<=80:
        raise ValueError('Use up to 80 scenes including up to 64 automatic game scenes.')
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
                   day=bool(value.get('day',True)),night=bool(value.get('night',True)),birthdayOnly=bool(value.get('birthdayOnly',False)),
                   **{k:layout[k] for k in SCENE_FIELDS})
        extensions(value,scene)
        if 'availability' in value:
            scene['availability']=choice(value['availability'],('always','weather','game','live','fallback'),'Scene availability')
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
    if sum(bool(s.get('autoGame')) for s in scenes)>64:raise ValueError('Use up to 64 automatic game scenes.')
    if sum(w['type']=='scoreboard' and w['scoreboardActions'] for s in scenes for w in s['widgets'])>8:raise ValueError('Use up to eight action-enabled scoreboards across all scenes.')
    if len(widget_ids)>320: raise ValueError('Use up to 320 widgets across all scenes (40 per scene).')
    if sum(w['type']=='scoreboard' and w.get('scoreboardStreaming') for s in scenes for w in s['widgets'])>8:raise ValueError('Use up to eight streaming-delay scoreboards across all scenes.')
    live=raw.get('liveScenes',{})
    if live==[]:live={}
    if not isinstance(live,dict):raise ValueError('Invalid live-game scene settings.')
    leagues=live.get('leagues',['nfl'])
    if not isinstance(leagues,list) or any(k not in LEAGUES for k in leagues):raise ValueError('Choose supported live-game scene leagues.')
    ignored=live.get('ignored',[])
    if not isinstance(ignored,list) or len(ignored)>128 or any(not isinstance(k,str) or not re.fullmatch(r'(nfl|ncaaf|nba|nhl|mlb):[A-Za-z0-9_-]{1,40}',k) for k in ignored):raise ValueError('Invalid dismissed live-game scenes.')
    live_settings=dict(enabled=bool(live.get('enabled',False)),leagues=list(dict.fromkeys(leagues)),duration=number(live.get('duration',15),1,86400,'Live-game scene duration',True),ignored=list(dict.fromkeys(ignored)))
    birthdays=raw.get('birthdays',[])
    if not isinstance(birthdays,list) or len(birthdays)>100:raise ValueError('Use up to 100 birthdays.')
    birthday_list=[];birthday_ids=set()
    for item in birthdays:
        if not isinstance(item,dict):raise ValueError('Invalid birthday.')
        ident=str(item.get('id',''));name=str(item.get('name','')).strip()[:100];birthday=str(item.get('date',''))
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',ident) or ident in birthday_ids or not name:raise ValueError('Each birthday needs a name and unique ID.')
        try:datetime.strptime('2000-'+birthday,'%Y-%m-%d')
        except ValueError:raise ValueError('Choose a valid birthday month and day.') from None
        year=item.get('year')
        if year not in (None,''):year=number(year,1900,2200,'Birth year',True)
        birthday_ids.add(ident);birthday_list.append(dict(id=ident,name=name,date=birthday,year=year or None))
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
                   birthdays=birthday_list,playMode=choice(raw.get('playMode','single'),('single','cycle'),'scene playback mode'),dayNight=daynight,liveScenes=live_settings)
    extensions(raw,current)
    if len(json.dumps(current,ensure_ascii=False).encode())>MAX_LAYOUT_BYTES:
        raise ValueError('The scene collection is too large. Use less ticker text or fewer widgets (448 KiB limit).')
    return current


def event_signature(w):
    return hashlib.sha256(json.dumps([w['target'], w['sequence'], w['actionType'], w['busyPolicy']]).encode()).hexdigest()[:24]


def atomic_json(path, value, *, compact=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.' + path.name, dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as f:
            if compact:
                f.write(json.dumps(value,ensure_ascii=False,separators=(',',':')))
            else:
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
