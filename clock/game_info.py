"""Optional scoreboard fields. Only store whitelisted scalars in game snapshots."""
import math
from datetime import datetime
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

MODES=('classic','adaptive','stadium','compact','broadcast')
FIELDS=('auto','status','periods','possession','timeouts','down','counts','hits','shots','records',
        'venue','city','weather','local','venueStart','broadcast','matchup','message','rankings','attendance','lastPlay','lastScore','scoringSummary','redZone',
        'rebounds','assists','fieldGoals','period','clock','rotate','fouls','shootoutScore','bonus','shotClock','bases','pitcher',
        'batter','penalty','penaltyClock','powerPlay','emptyNet','season','actualStart')
# These are display defaults only. No option schedules an additional fetch.
DEFAULT_PAGES={'pre':['broadcast','weather','city','records','rankings'],
               'in':['down','periods','lastScore','shots','hits','rebounds','assists'],
               'post':['periods','lastScore','hits','shots','records','attendance']}
TEAM_STATS=('fouls','shootoutScore','rebounds','assists','fieldGoalsMade','fieldGoalsAttempted','shotsOnGoal','hits','errors')
PLAY_FIELDS=('down','yard','downNumber','distance','yardLine','possession','homeTimeouts','awayTimeouts',
             'balls','strikes','outs','lastPlay','redZone','clockRunning','bases','batter','pitcher',
             'bonus','shotClock','powerPlay','penalty','penaltyClock','emptyNet')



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
    for record in strings(item.get('records') or item.get('record'))[:8]:
        if obj(record).get('type') in ('total','ytd'):
            value=short(record.get('summary') or record.get('displayValue'),16)
            if value:
                out['record']=value
                if record['type']=='total':break
    rank=integer(obj(item.get('curatedRank')).get('current'),25)
    if rank:out['rank']=rank
    color=short(obj(item.get('team')).get('alternateColor'),10).lower()
    if len(color)==6 and all(c in '0123456789abcdef' for c in color):out['alternateColor']='#'+color
    for stat in strings(item.get('statistics'))[:64]:
        name=obj(stat).get('name')
        if name not in TEAM_STATS:continue
        value=integer(stat.get('displayValue',stat.get('value')))
        if value is not None:out[name]=value
    for name in TEAM_STATS:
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


def coordinates(venue):
    for point in (venue.get('geo'),venue,venue.get('address')):
        if not isinstance(point,dict):continue
        lat,lon=point.get('latitude'),point.get('longitude')
        if (type(lat) in (float,int) and type(lon) in (float,int) and -90<=lat<=90 and -180<=lon<=180
                and (lat or lon)):
            return dict(venueLat=round(lat,5),venueLon=round(lon,5))
    return {}


def game_info(event,competition):
    info={}
    venue=obj(competition.get('venue')) or obj(event.get('venue'))
    address=obj(venue.get('address'))
    info.update(coordinates(venue))
    venue_id=str(venue.get('id',''))
    if venue_id.isascii() and venue_id.isdigit() and len(venue_id)<=16:info['venueId']=venue_id
    for name,value in (('venueRegion',address.get('state') or address.get('province')),
                       ('venueCountry',address.get('countryCode') or address.get('country')),
                       ('venueZip',address.get('zipCode') or address.get('postalCode'))):
        if short(value):info[name]=short(value)
    situation=obj(competition.get('situation'))
    weather=obj(competition.get('weather') or event.get('weather'))
    tz=venue.get('timeZone') or venue.get('timezone')
    zone=short(obj(tz).get('id',tz),50)
    if zone:
        try:
            ZoneInfo(zone)
            info['zone']=zone
        except (ZoneInfoNotFoundError,ValueError):pass
    broadcasts=[obj(b) for b in strings(competition.get('broadcasts'))[:8]]
    def regional(b):
        market=b.get('market')
        return short(obj(market).get('type',market)).lower()!='national'
    networks=[short(n,32) for b in sorted(broadcasts,key=regional)
              for n in (strings(b.get('names'))[:4] or [obj(b.get('media')).get('shortName')]) if short(n,32)]
    season=obj(event.get('season'))
    year=integer(season.get('year'),2200)
    if year and year>=1900:info['season']=year
    phase=short(obj(event.get('seasonType')).get('name') or season.get('name'))
    if phase:info['seasonType']=phase
    if event.get('isSeasonOpener') is True or competition.get('isSeasonOpener') is True:info['opener']=True
    actual=short(competition.get('actualStartDate') or event.get('actualStartDate'),40)
    if actual:
        try:
            stamp=datetime.fromisoformat(actual.replace('Z','+00:00'))
            if stamp.tzinfo and 1900<=stamp.year<=2200:info['actualStart']=int(stamp.timestamp())
        except (ValueError,OverflowError):pass
    attendance=integer(competition.get('attendance'),500000)
    if attendance:info['attendance']=attendance
    periods=integer(obj(obj(competition.get('format')).get('regulation')).get('periods'),20)
    if periods:info['regulation']=periods
    # Weather displayValue may be another bare numeric reading, not a condition.
    condition=short(weather.get('conditionId'),32) or short(weather.get('displayValue'),32)
    if not any(c.isalpha() for c in condition):condition=''
    for key,value in [('venue',venue.get('fullName')),('city',address.get('city')),
                      ('down',situation.get('shortDownDistanceText') or situation.get('downDistanceText')),
                      ('yard',situation.get('possessionText')),('broadcast',short(competition.get('broadcast')) or next(iter(networks),'')),
                      ('weather',condition)]:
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
    for key,limit in (('down',4),('distance',100),('yardLine',100)):
        value=integer(situation.get(key),limit)
        if value is not None:info['downNumber' if key=='down' else key]=value
    if type(situation.get('isRedZone')) is bool:info['redZone']=situation['isRedZone']
    for source,key in ((situation,'clockRunning'),(obj(competition.get('status') or event.get('status')),'clockRunning'),
                      (situation,'emptyNet'),(situation,'powerPlay'),(situation,'bonus')):
        if type(source.get(key)) is bool:info[key]=source[key]
    bases=[situation.get('on'+name) for name in ('First','Second','Third')]
    if all(type(b) is bool for b in bases):info['bases']=''.join(str(i) if b else '-' for i,b in enumerate(bases,1))
    for key in ('batter','pitcher'):
        player=obj(situation.get(key));player=obj(player.get('athlete')) or player
        name=short(player.get('shortName') or player.get('displayName'),48)
        if name:info[key]=name
    shot=integer(situation.get('shotClock'),60)
    if shot is not None:info['shotClock']=shot
    for key in ('penalty','penaltyClock'):
        if text:=short(situation.get(key),48):info[key]=text
    play=obj(situation.get('lastPlay'))
    text=short(play.get('text'),120) or short(obj(play.get('type')).get('text'),60)
    if text:
        info['lastPlay']=text
        if integer(play.get('scoreValue')):info['lastScore']=text
    return info


def period_name(game,league,n):
    if type(n) is not int or n<=0:return ''
    if league=='mlb':return 'I'+str(n)
    limit=game.get('info',{}).get('regulation') or (3 if league=='nhl' else 4)
    if n<=limit:return ('P' if league=='nhl' else 'Q')+str(n)
    detail=game.get('detail','').upper()
    if league=='nhl' and n==game.get('period') and ('SHOOTOUT' in detail or 'SO' in detail.split('/') or detail.startswith('SO ')):
        return 'SO'
    return 'OT'+(str(n-limit) if n>limit+1 else '')


def rows(w,game,league):
    a,b=game['away'],game['home']
    items=[f'{period_name(game,league,i)} {x}-{y}' for i,(x,y) in
           enumerate(zip(a.get('lines',[]),b.get('lines',[])),1) if x is not None and y is not None]
    # Keep the latest page full, and use the same page width in both renderers.
    width=max(1,min(5,w['w']//42))
    return [' '.join(items[max(0,end-width):end]) for end in range(len(items),0,-width)]


def message(w,game,data):
    from .render import expand
    tokens={key.lower():value for key,value in data.items() if value!='' and value is not None}
    tokens['league']=w['scoreboardLeague'].upper()
    for key in ('away','home'):
        t=game[key]
        tokens[key+'team']=t['abbreviation']
        if game['state']!='pre' and t.get('score') not in ('?',None,''):tokens[key+'score']=t['score']
        if t.get('record'):tokens[key+'record']=t['record']
        if t.get('rank'):tokens[key+'rank']=t['rank']
    template=w.get('scoreboardMessage','')
    # Do not display half a score or leave a stray separator when data is absent.
    if any(k.lower() not in tokens for k in re.findall(r'\{([A-Za-z0-9_]+)\}',template)):return ''
    return expand(template,tokens).strip()[:240]


def _venue_clock(w, local):
    # Use the offset for this instant, including kickoff on the far side of a
    # daylight saving change. Named US zones share their ordinary short labels.
    zone=local.tzname() or ''
    if zone not in ('EST','EDT','CST','CDT','MST','MDT','PST','PDT','AKST','AKDT','HST','UTC'):
        offset=int(local.utcoffset().total_seconds())//60
        zone='UTC'+(f"{'+' if offset>0 else '-'}{abs(offset)//60:02d}:{abs(offset)%60:02d}" if offset else '')
    date=f'{local.month:02d}/{local.day:02d}'
    period='AM' if local.hour<12 else 'PM'
    twelve=f"{local.hour%12 or 12}:{local.minute:02d}"
    full=f"{local.hour:02d}:{local.minute:02d}"
    style=w.get('scoreboardVenueClock','short')
    clock=full if style=='24' else twelve+(' '+period if style=='ampm' else period[0])
    return dict(date=date,time=clock,zone=zone,hour=str(local.hour%12 or 12),hour24=f'{local.hour:02d}',
                minute=f'{local.minute:02d}',ampm=period)


def venue_times(w,game,now):
    from .render import expand
    name=game.get('info',{}).get('zone')
    if not name:return {}
    try:
        tz=ZoneInfo(name)
        local=_venue_clock(w,now.astimezone(tz))
    except (ValueError,ZoneInfoNotFoundError,TypeError,OverflowError):return {}
    suffix=' {zone}' if not w.get('scoreboardHideZone') else ''
    template=w.get('scoreboardVenueFormat') or (('{date} ' if w.get('scoreboardVenueDate') else '')+'{time}'+suffix)
    values={'local':expand(template,local).strip()[:120]}
    try:
        start=datetime.fromisoformat(game['date'].replace('Z','+00:00'))
        if start.tzinfo:
            kickoff=_venue_clock(w,start.astimezone(tz))
            values['venueStart']=expand('{date} {time}'+suffix,kickoff)
            values['shortStart']=expand('{date} {time}',kickoff)
    except (KeyError,ValueError,TypeError,AttributeError,OverflowError):pass
    return values


def venue_weather(w,info,state):
    from .render import expand
    if w.get('scoreboardHideWeather') or ('tempF' not in info and not info.get('weather')):return ''
    temp=''
    if 'tempF' in info:
        f=info['tempF']
        temp=str(math.floor((f-32)*5/9+.5))+'C' if w.get('scoreboardCelsius') else str(f)+'F'
    condition=info.get('weather','')
    template=w.get('scoreboardWeatherFormat') or '{temp} {condition}'
    values=dict(temp=temp,condition=condition,city=info.get('city',''),wind='',humidity='',rain='',chance='')
    for field,key,unit in (('windMph','wind','MPH'),('humidity','humidity','%'),('rainMm','rain','MM'),('chance','chance','%')):
        if field in info:values[key]=f'{info[field]:g}'+unit
    text=expand(template,values).strip()[:100]
    if not text:return ''
    return ('STALE ' if info.get('weatherStale') else '')+('FCST ' if state=='pre' else '')+('OUTSIDE ' if info.get('indoor') else '')+text


def possession(w,game):
    team=next((t for t in (game['away'],game['home']) if t['id'] and t['id']==game.get('info',{}).get('possession')),None)
    if not team:return ''
    def token(key,default):
        part=w.get('scoreboardText',{}).get(key,{})
        from .scoreboard import section_text
        return section_text(w,game,part.get('text'),default) if part.get('visible',True) else ''
    return (token('holder',team['abbreviation'])+' '+token('ball','BALL')).strip()


def ticking_game(w,g,at):
    """Interpolate only the displayed clock. Never mutate event or action data."""
    if (not g or g.get('state')!='in' or w['scoreboardLeague']=='mlb' or
        not w.get('scoreboardTicks',w.get('scoreboardLayout')=='broadcast') or
        not g.get('observedAt') or g.get('timeout') or g.get('clockHeld') or g.get('info',{}).get('clockRunning') is False or
        re.search(r'HALFTIME|INTERMISSION|END|DELAY|SUSPEND|POSTPON|CANCEL|TIME\s*OUT|BREAK|SHOOTOUT|STOPPED|FINAL',g.get('detail',''),re.I)):
        return g
    parts=re.fullmatch(r'([0-9]{1,2}):([0-5][0-9])',g.get('clock',''))
    if not parts:return g
    delay=w.get('scoreboardDelay',0) if w.get('scoreboardStreaming') else 0
    age=int(at)-int(g['observedAt'])-delay
    if age<=0:return g
    # Cover a single normal polling interval. Freeze on loss of the feed.
    seconds=max(0,int(parts[1])*60+int(parts[2])-min(age,15))
    clock=f"{seconds//60}:{seconds%60:02d}"
    return dict(g,clock=clock,detail=g.get('detail','').replace(g['clock'],clock),estimated=True)


def field_position(game):
    """Display the ball from the away goal line. Use only an identified side."""
    info=game.get('info',{})
    match=re.fullmatch(r'([A-Z0-9]{1,12})\s+([0-9]{1,2})',info.get('yard','').upper())
    if info.get('yard')=='50':return 50
    if not match or int(match[2])>50:return None
    yard=int(match[2])
    if match[1]==game['away']['abbreviation'].upper():return yard
    if match[1]==game['home']['abbreviation'].upper():return 100-yard
    return None


def footer(w,game,now,start,status):
    a,b=game['away'],game['home']
    league=w['scoreboardLeague']
    state=game['state']
    matchup=a['abbreviation']+' VS '+b['abbreviation']
    meta=league.upper()+{'in':' LIVE','post':' FINAL'}.get(state,' NEXT GAME')
    classic=w.get('scoreboardLayout','classic')=='classic'
    mode=w.get('scoreboardStartZone','panel')
    if classic and mode=='panel':return dict(start=start,matchup=matchup,meta=meta)
    info=game.get('info',{})
    times=venue_times(w,game,now)
    if mode=='venue':start=times.get('shortStart','ZONE TBD' if not times else 'START TBD')
    if mode=='both' and state=='pre' and times.get('venueStart'):
        return dict(start=start,matchup=matchup,meta='AT '+times['venueStart'])
    if classic:return dict(start=start,matchup=matchup,meta=meta)
    data=dict(status=status,matchup=matchup,weather=venue_weather(w,info,state),**times)
    pages=[]
    data['season']=' '.join(filter(None,[str(info.get('season','')),'OPENER' if info.get('opener') else info.get('seasonType')]))
    if info.get('actualStart') and state!='pre':
        data['actualStart']='START '+datetime.fromtimestamp(info['actualStart'],now.tzinfo).strftime('%H:%M')
    data['rankings']=' '.join('#'+str(t['rank'])+' '+t['abbreviation'] for t in (a,b) if t.get('rank'))
    if info.get('attendance'):data['attendance']=f"ATT {info['attendance']:,}"

    for k in ('venue','city','broadcast'):data[k]=info.get(k,'')
    if a.get('record') and b.get('record'):data['records']=a['record']+' / '+b['record']
    if state!='pre':
        if 'homeTimeouts' in info and 'awayTimeouts' in info:
            data['timeouts']=f"TO {info['awayTimeouts']} - {info['homeTimeouts']}"
        for team in (a,b):
            if team['id'] and team['id']==info.get('possession'):data['possession']=possession(w,game)
        data['period']=period_name(game,league,game.get('period'))
        if state=='in' and league!='mlb':data['clock']=game.get('clock','')
        down=info.get('down','')
        if not down and info.get('downNumber') and 'distance' in info:
            down=str(info['downNumber'])+' & '+str(info['distance'])
        if info.get('yard') and info['yard'] not in down:down=(down+' '+info['yard']).strip()
        data['down']=down
        if info.get('redZone') and state=='in':data['redZone']='RED ZONE'
        for key in ('lastPlay','lastScore'):
            if info.get(key):data[key]=info[key]
        for key,title in (('rebounds','REB'),('assists','AST'),('fieldGoalsMade','FG')):
            if key in a and key in b:
                data['fieldGoals' if key=='fieldGoalsMade' else key]=f"{title} {a[key]}-{b[key]}"

        if all(k in info for k in ('balls','strikes','outs')):
            data['counts']=f"B{info['balls']} S{info['strikes']} O{info['outs']}"
        if all(k in side for side in (a,b) for k in ('hits','errors')):
            data['hits']=f"H {a['hits']}-{b['hits']} E {a['errors']}-{b['errors']}"
        if 'shotsOnGoal' in a and 'shotsOnGoal' in b:
            data['shots']=f"SOG {a['shotsOnGoal']}-{b['shotsOnGoal']}"
        pages=rows(w,game,league)
        if pages:data['periods']=pages[0]
    if state=='in':
        for key in ('penalty','penaltyClock','batter','pitcher','bases','shotClock'):
            if key in info:data[key]={'bases':'BASES ','shotClock':'SHOT ','batter':'AT BAT ','pitcher':'P '}.get(key,'')+str(info[key])
        for key,title in [('bonus','BONUS'),('emptyNet','EMPTY NET'),('powerPlay','POWER PLAY')]:
            if info.get(key):data[key]=title
    for key,title in [('fouls','FOULS'),('shootoutScore','SO')]:
        if key in a and key in b:data[key]=f"{title} {a[key]}-{b[key]}"
    if w.get('scoreboardMessage'):data['message']=message(w,game,data)
    if state=='pre':
        default=['broadcast','weather','city','records']
    elif state=='post':
        start='FINAL'
        winner=next((team for team in (a,b) if team.get('winner')),None)
        if winner:start=winner['abbreviation']+' WINS'
        default=['periods','hits','shots','records']
    else:
        start=data['possession'] if 'possession' in data else data.get('counts') or league.upper()
        matchup=data.get('timeouts') or matchup
        default=['down','hits','shots','periods','city']
    field=w.get('scoreboardInfo','auto')
    if w.get('scoreboardLayout')=='stadium' and state!='pre':default=['periods']+default
    summary=info['scoringSummary'].split('|') if state!='pre' and info.get('scoringSummary') else []
    if summary:data['scoringSummary']=summary[int(now.timestamp()//w.get('scoreboardPageSeconds',4))%len(summary)]
    if field=='rotate':
        fields=w.get('scoreboardPages',{}).get(state,DEFAULT_PAGES.get(state,[]))
        items=[]
        for key in fields:
            for row in (pages if key=='periods' else summary if key=='scoringSummary' else [data.get(key)]):
                if row and row not in items:items.append(row)
        if items:meta=items[int(now.timestamp()//w.get('scoreboardPageSeconds',4))%len(items)]
        elif w.get('missingInfo'):meta=w['missingInfo']
        return dict(start=start,matchup=matchup,meta=meta)
    if field!='auto':default=[field]
    meta=next((data[k] for k in default if data.get(k)),w.get('missingInfo') or meta)
    return dict(start=start,matchup=matchup,meta=meta)
