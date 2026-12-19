"""Optional scoreboard fields. Only store whitelisted scalars in game snapshots."""
import math
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

MODES=('classic','adaptive','stadium','compact')
FIELDS=('auto','status','periods','possession','timeouts','down','counts','hits','shots','records',
        'venue','city','weather','local','broadcast','matchup','message','rankings','attendance','lastPlay','lastScore','redZone',
        'rebounds','assists','fieldGoals','period','clock','rotate')
# These are display defaults only. No option schedules an additional fetch.
DEFAULT_PAGES={'pre':['broadcast','weather','city','records','rankings'],
               'in':['down','periods','lastScore','shots','hits','rebounds','assists'],
               'post':['periods','lastScore','hits','shots','records','attendance']}
TEAM_STATS=('rebounds','assists','fieldGoalsMade','fieldGoalsAttempted','shotsOnGoal','hits','errors')
PLAY_FIELDS=('down','yard','downNumber','distance','yardLine','possession','homeTimeouts','awayTimeouts',
             'balls','strikes','outs','lastPlay','redZone')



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
    broadcasts=[obj(b) for b in strings(competition.get('broadcasts'))[:8]]
    def regional(b):
        market=b.get('market')
        return short(obj(market).get('type',market)).lower()!='national'
    networks=[short(n,32) for b in sorted(broadcasts,key=regional)
              for n in (strings(b.get('names'))[:4] or [obj(b.get('media')).get('shortName')]) if short(n,32)]
    season=obj(event.get('season'))
    year=integer(season.get('year'),2200)
    if year and year>=1900:info['season']=year
    phase=short(obj(event.get('seasonType')).get('name'))
    if phase:info['seasonType']=phase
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


def footer(w,game,now,start,status):
    a,b=game['away'],game['home']
    league=w['scoreboardLeague']
    state=game['state']
    matchup=a['abbreviation']+' VS '+b['abbreviation']
    meta=league.upper()+{'in':' LIVE','post':' FINAL'}.get(state,' NEXT GAME')
    if w.get('scoreboardLayout','classic')=='classic':
        return dict(start=start,matchup=matchup,meta=meta)
    info=game.get('info',{})
    data=dict(status=status,matchup=matchup)
    pages=[]
    data['rankings']=' '.join('#'+str(t['rank'])+' '+t['abbreviation'] for t in (a,b) if t.get('rank'))
    if info.get('attendance'):data['attendance']=f"ATT {info['attendance']:,}"

    for k in ('venue','city','broadcast'):data[k]=info.get(k,'')
    tz=info.get('zone')
    if tz:
        try:
            local=now.astimezone(ZoneInfo(tz))
            data['local']=f"{local.hour%12 or 12}:{local.minute:02d}"+('A' if local.hour<12 else 'P')+' '+local.tzname()
        except (ZoneInfoNotFoundError,ValueError,TypeError):pass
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
    if w.get('scoreboardMessage'):data['message']=message(w,game,data)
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
    if field=='rotate':
        fields=w.get('scoreboardPages',{}).get(state,DEFAULT_PAGES.get(state,[]))
        items=[]
        for key in fields:
            for row in (pages if key=='periods' else [data.get(key)]):
                if row and row not in items:items.append(row)
        if items:meta=items[int(now.timestamp()//w.get('scoreboardPageSeconds',4))%len(items)]
        return dict(start=start,matchup=matchup,meta=meta)
    if field!='auto':default=[field]
    meta=next((data[k] for k in default if data.get(k)),meta)
    return dict(start=start,matchup=matchup,meta=meta)
