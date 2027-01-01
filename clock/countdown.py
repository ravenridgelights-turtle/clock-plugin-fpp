"""Holiday display dates and readable countdown data, separate from playback actions."""
import math
from datetime import datetime, timezone
from .config import target_date, zone

PRESETS = {
    'christmas': dict(title='CHRISTMAS', month=12, day=25, icon='🎄', greeting='MERRY CHRISTMAS'),
    'newyear': dict(title='NEW YEAR', month=1, day=1, icon='🎆', greeting='HAPPY NEW YEAR'),
    'halloween': dict(title='HALLOWEEN', month=10, day=31, icon='🎃', greeting='HAPPY HALLOWEEN'),
}
MONTH_ICONS = ('❄️','❤️','🍀','🌷','🌼','☀️','🎆','🌻','🍂','🎃','🦃','🎄')


def next_holiday(preset, timestamp, tz, include_today=False):
    if preset not in PRESETS:
        raise ValueError('Choose Christmas, New Year or Halloween.')
    info = PRESETS[preset]
    now = datetime.fromtimestamp(timestamp, timezone.utc).astimezone(zone(tz))
    year = now.year
    value = target_date(f'{year:04}-{info["month"]:02}-{info["day"]:02}T00:00:00', tz)
    if value.timestamp() <= timestamp and not (include_today and value.date() == now.date()):
        value = target_date(f'{year+1:04}-{info["month"]:02}-{info["day"]:02}T00:00:00', tz)
    return value


def preset_values(preset, timestamp, tz):
    info = PRESETS.get(preset)
    if not info:
        raise ValueError('Choose Christmas, New Year or Halloween.')
    return dict(countdownPreset=preset, countdownStyle='card', countdownTitle=info['title'],
                countdownIconMode='event', countdownIcon=info['icon'], countdownLabelFont='pixel',
                repeatYearly=True, countdownDays='calendar', format='days', doneText=info['greeting'],
                target=next_holiday(preset,timestamp,tz).isoformat(), font='seven',
                color={'christmas':'#ffdf68','newyear':'#ffcf4a','halloween':'#ff8f22'}[preset],
                accent={'christmas':'#ffffff','newyear':'#d4e9ff','halloween':'#c997ff'}[preset])


def target(w, now, tz):
    if w.get('repeatYearly') and not w.get('trigger') and w.get('countdownPreset') in PRESETS:
        return next_holiday(w['countdownPreset'],now.timestamp(),tz,include_today=True)
    return target_date(w.get('target',''),tz)


def icon(w, now):
    mode = w.get('countdownIconMode','event')
    if mode == 'none':
        return ''
    if mode == 'month':
        return MONTH_ICONS[now.month-1]
    if mode == 'custom':
        return w.get('countdownIcon','')
    return PRESETS.get(w.get('countdownPreset'),{}).get('icon',w.get('countdownIcon') or '📅')


def remaining(w, now, tz):
    goal=target(w,now,tz)
    return goal.timestamp()-now.timestamp() if goal else None


def logo_team(w):
    if (w.get('type')=='countdown' and w.get('countdownPreset')=='newyear'
            and w.get('newYearLeague') and w.get('newYearTeam') and not w.get('hidden')):
        return w['newYearLeague'],w['newYearTeam']


def newyear_phase(w, now, tz):
    if w.get('type')!='countdown' or w.get('countdownPreset')!='newyear' or not w.get('newYearAnimation',True):
        return ''
    delta=remaining(w,now,tz)
    if delta is None:return ''
    return 'drop' if 0<delta<=60 else 'fireworks' if -90<delta<=0 else ''


def display_format(w, seconds):
    # Existing New Year widgets saved as Days or Compact automatically
    # show hours and minutes during the last 24 hours.
    return 'newyear-unit' if w.get('countdownPreset')=='newyear' and 0<seconds<=86400 else w.get('format')


def newyear_value(delta):
    # Count complete hours/minutes; omit zero hours and do not zero-pad.
    # Round seconds up so zero never appears before midnight.
    if delta>=3600:return f'{int(delta//3600)}H {int(delta//60)%60}M'
    if delta>=60:return f'{int(delta//60)}M'
    return f'{max(1,math.ceil(delta))}S'


def describe(w, now, tz):
    goal = target(w,now,tz)
    result = dict(title=w.get('countdownTitle',PRESETS.get(w.get('countdownPreset'),{}).get('title','COUNTDOWN')),
                  icon=icon(w,now), target=goal, done=False, value=w.get('missingTarget','SET DATE'), unit=w.get('missingCaption','CHOOSE A TARGET'), days=None)
    if goal is None:
        return result
    delta=goal.timestamp()-now.timestamp()
    seconds = max(0, math.ceil(delta))
    duration_days, leftover = divmod(seconds,86400)
    hours,leftover = divmod(leftover,3600)
    minutes,seconds_part = divmod(leftover,60)
    days = max(0,(goal.astimezone(now.tzinfo).date()-now.date()).days) if w.get('countdownDays') == 'calendar' else duration_days
    fmt=display_format(w,seconds)
    result.update(days=days,done=seconds==0,format=fmt,seconds=seconds)
    sep=w.get('timeSeparator',':')
    timer=sep.join(f'{i:02}' for i in (hours,minutes,seconds_part))
    days_label=str(duration_days)+w.get('daySuffix','D')
    if not seconds:
        result.update(value=w.get('doneText','00:00:00'),unit='')
    elif fmt=='newyear-unit':
        result.update(value=newyear_value(delta),unit='',tower=bool(result['icon']),icon='')
    elif fmt=='days':
        result.update(value=str(days),unit=w.get('singleCaption','DAY TO GO') if days==1 else w.get('manyCaption','DAYS TO GO'))
    elif fmt=='hms':
        result.update(value=f'{duration_days*24+hours:02}'+sep+f'{minutes:02}'+sep+f'{seconds_part:02}',unit=w.get('hmsCaption','HRS : MIN : SEC'))
    elif fmt=='compact':
        result.update(value=days_label+f' {hours:02}'+w.get('hourSuffix','H') if duration_days else timer,unit=w.get('compactCaption','TIME TO GO'))
    else:
        result.update(value=days_label+' '+timer,unit=w.get('fullCaption','DAYS · HRS : MIN : SEC'))
    return result


def plain(w,data):
    if data['target'] and not data['done'] and data.get('format',w.get('format'))=='days':
        return str(data['days'])+w.get('daySuffix','D')
    return data['value']
