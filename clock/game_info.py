"""Optional scoreboard fields. Only store whitelisted scalars in game snapshots."""
import math
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

MODES=('classic','adaptive','stadium','compact')
FIELDS=('auto','status','periods','possession','timeouts','down','counts','hits','shots','records',
        'venue','city','weather','local','broadcast','matchup','message')


def strings(items):
    return items if isinstance(items, list) else []


def obj(value):
    return value if isinstance(value, dict) else {}


def short(value, limit=32):
    return ' '.join(value.split())[:limit] if isinstance(value,str) else ''


def integer(value, high=999):
    if isinstance(value, str) and value.isascii() and value.isdigit() and len(value)<=4:
        value=int(value)
    if type(value) in (int,float) and 0<=value<=high and int(value)==value:
        return int(value)


def side_info(item):
    out={}
    for record in strings(item.get('records'))[:8]:
        if obj(record).get('type')=='total':
            value=short(record.get('summary'),16)
            if value:out['record']=value
    for name in ('hits','errors','shotsOnGoal'):
        value=integer(item.get(name))
        if value is not None:out[name]=value
    # An absent period is a gap. Never synthesize a zero or shift the following periods.
    values={}
    for i,line in enumerate(strings(item.get('linescores'))[:20],1):
        row=obj(line)
        period=integer(row.get('period',i),20)
        score=integer(row.get('value',row.get('displayValue')))
        if period and score is not None:values[period]=score
    if values:out['lines']=[values.get(k) for k in range(1,max(values)+1)]
    return out


def game_info(event,competition):
    info={}
    venue=obj(competition.get('venue'))
    address=obj(venue.get('address'))
    situation=obj(competition.get('situation'))
    weather=obj(competition.get('weather') or event.get('weather'))
    tz=venue.get('timeZone') or venue.get('timezone')
    zone=short(obj(tz).get('id',tz),50)
    if zone:
        try:
            ZoneInfo(zone)
            info['zone']=zone
        except (ZoneInfoNotFoundError,ValueError):pass
    for key,value in [('venue',venue.get('fullName')),('city',address.get('city')),
                      ('down',situation.get('shortDownDistanceText') or situation.get('downDistanceText')),
                      ('yard',situation.get('possessionText')),('broadcast',competition.get('broadcast')),
                      ('weather',weather.get('displayValue'))]:
        text=short(value,60 if key=='venue' else 32)
        if text:info[key]=text
    if venue.get('indoor') is True:info['indoor']=True
    temp=weather.get('temperature')
    if type(temp) in (int,float) and -140<=temp<=150:info['tempF']=math.floor(temp+.5)
    team=str(situation.get('possession',''))
    if team.isascii() and team.isdigit() and len(team)<=8:info['possession']=team
    for key,maximum in [('homeTimeouts',10),('awayTimeouts',10),('balls',4),('strikes',3),('outs',3)]:
        value=integer(situation.get(key),maximum)
        if value is not None:info[key]=value
    return info


def footer(w,game,now,start,status):
    a,b=game['away'],game['home']
    league=w['scoreboardLeague']
    state=game['state']
    matchup=a['abbreviation']+' VS '+b['abbreviation']
    meta=league.upper()+{'in':' LIVE','post':' FINAL'}.get(state,' NEXT GAME')
    if w.get('scoreboardLayout','classic')=='classic':
        return dict(start=start,matchup=matchup,meta=meta)
    info=game.get('info',{})
    data=dict(status=status,matchup=matchup,message=w.get('scoreboardMessage',''))
    for k in ('venue','city','broadcast'):data[k]=info.get(k,'')
    tz=info.get('zone')
    if tz:
        local=now.astimezone(ZoneInfo(tz))
        data['local']=f"{local.hour%12 or 12}:{local.minute:02d}"+('A' if local.hour<12 else 'P')+' '+local.tzname()
    if info.get('weather') or 'tempF' in info:
        parts=['OUTSIDE'] if info.get('indoor') else ['FCST'] if state=='pre' else []
        if 'tempF' in info:
            temp=info['tempF']
            parts.append(str(math.floor((temp-32)*5/9+.5))+'C' if w.get('scoreboardCelsius') else str(temp)+'F')
        if info.get('weather'):parts.append(info['weather'])
        data['weather']=' '.join(parts)
    if a.get('record') and b.get('record'):data['records']=a['record']+' / '+b['record']
    if state!='pre':
        if 'homeTimeouts' in info and 'awayTimeouts' in info:
            data['timeouts']=f"TO {info['awayTimeouts']} - {info['homeTimeouts']}"
        for team in (a,b):
            if team['id'] and team['id']==info.get('possession'):data['possession']=team['abbreviation']+' BALL'
        data['down']=' '.join(info[k] for k in ('down','yard') if info.get(k))
        if all(k in info for k in ('balls','strikes','outs')):
            data['counts']=f"B{info['balls']} S{info['strikes']} O{info['outs']}"
        if all(k in side for side in (a,b) for k in ('hits','errors')):
            data['hits']=f"H {a['hits']}-{b['hits']} E {a['errors']}-{b['errors']}"
        if 'shotsOnGoal' in a and 'shotsOnGoal' in b:
            data['shots']=f"SOG {a['shotsOnGoal']}-{b['shotsOnGoal']}"
        lines=list(zip(a.get('lines',[]),b.get('lines',[])))
        if lines:
            prefix='P' if league=='nhl' else 'I' if league=='mlb' else 'Q'
            length=max(1,min(5,w['w']//42))
            data['periods']=' '.join(f'{prefix}{i+1} {x}-{y}' for i,(x,y) in list(enumerate(lines))[-length:] if None not in (x,y))
    if state=='pre':
        default=['broadcast','weather','city','records']
    elif state=='post':
        start='FINAL'
        winner=next((team for team in (a,b) if team.get('winner')),None)
        if winner:start=winner['abbreviation']+' WINS'
        default=['periods','hits','shots','records']
    else:
        start=data.get('possession') or data.get('counts') or league.upper()
        matchup=data.get('timeouts') or matchup
        default=['down','hits','shots','periods','city']
    field=w.get('scoreboardInfo','auto')
    if w.get('scoreboardLayout')=='stadium' and state!='pre':default=['periods']+default
    if field!='auto':default=[field]
    meta=next((data[k] for k in default if data.get(k)),meta)
    return dict(start=start,matchup=matchup,meta=meta)
