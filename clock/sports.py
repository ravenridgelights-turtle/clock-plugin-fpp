"""Optional ESPN scoreboards, cached per league, independent of team filters."""
from .provider_limits import limits
from . import football
import copy
import json
import logging
import threading
import time
from datetime import datetime
from urllib.request import Request, urlopen

from .game_info import side_info, game_info, integer, obj, short, strings, TEAM_STATS, PLAY_FIELDS
from .config import LEAGUES, atomic_json, read_json, zone


def espn_widgets(config):
    return [w for w in config['widgets'] if w['type'] == 'ticker' and w.get('source') == 'espn']


def get_json(base, league, resource):
    if league not in LEAGUES:raise ValueError('Choose a supported ESPN league.')
    if resource=='teams' and league=='ncaaf':resource+='?limit=1000'
    if resource=='scoreboard' and league=='ncaaf':resource+='?groups=80&limit=100'
    url=base.rstrip('/')+'/'+LEAGUES[league]+'/'+resource
    limit=2097152 if resource.startswith(('summary?','teams')) else 1048576
    request=Request(url,headers={'User-Agent':'TurtleClock/1.10 (FPP personal scoreboard)'})
    with limits.open('sports',urlopen,request) as response:raw=response.read(limit+1)
    if len(raw)>limit:raise ValueError('ESPN response is too large.')
    result=json.loads(raw)
    if not isinstance(result,dict):raise ValueError('Invalid ESPN response.')
    return result


def teams_from(data):
    result = {}
    for sport in data.get('sports', []):
        for league in sport.get('leagues', []):
            for item in league.get('teams', []):
                team = item.get('team', {})
                ident = str(team.get('id', ''))
                if ident.isdigit() and len(ident) <= 8:
                    result[ident] = team_profile(team)
    if not result:
        raise ValueError('ESPN did not return a team list.')
    return sorted(result.values(), key=lambda t: t['name'])


def team_profile(team):
    tint=str(team.get('color','303947')).lower()
    logo=team.get('logo') or next((x['href'] for x in strings(team.get('logos')) if obj(x).get('href')),'')
    profile=dict(id=str(team.get('id',''))[:8],name=short(team.get('displayName') or team.get('name'),100),
                 shortName=short(team.get('shortDisplayName'),100),abbreviation=short(team.get('abbreviation'),12),
                 color='#'+tint if re_full_color(tint) else '#303947',logo=short(logo,300))
    alternate=str(team.get('alternateColor','')).lower()
    if re_full_color(alternate):profile['alternateColor']='#'+alternate
    standing=short(team.get('standingSummary'),64)
    if standing:profile['standing']=standing
    venue=obj(team.get('venue'));address=obj(venue.get('address'))
    for key,raw in (('city',address.get('city') or team.get('city')),('state',address.get('state') or team.get('state')),
                    ('location',team.get('location')),('conference',team.get('conference')),('division',team.get('division')),
                    ('divisionStanding',team.get('divisionStanding')),('conferenceStanding',team.get('conferenceStanding')),
                    ('leagueStanding',team.get('leagueStanding')),('previousRecord',team.get('previousSeasonRecord'))):
        value=short(obj(raw).get('name',raw),64)
        if value:profile[key]=value
    point=obj(venue.get('geo')) or venue
    lat=point.get('latitude');lon=point.get('longitude')
    if (type(lat) in (float,int) and type(lon) in (float,int) and -90<=lat<=90 and -180<=lon<=180
            and (lat or lon)):
        profile.update(latitude=lat,longitude=lon)
    rank=integer(obj(team.get('curatedRank')).get('current'),100)
    if rank:profile['rank']=rank
    for item in strings(obj(team.get('record')).get('items'))[:12]:
        if obj(item).get('type')=='conference' and short(item.get('summary'),20):
            profile['conferenceRecord']=short(item.get('summary'),20)
    for item in strings(obj(team.get('record')).get('items'))[:12]:
        if obj(item).get('type')!='total':continue
        record=short(item.get('summary'),20)
        if record:profile['record']=record
        for stat in strings(item.get('stats'))[:80]:
            if obj(stat).get('name') in ('wins','losses','ties'):
                value=integer(stat.get('value'))
                if value is not None:profile[stat['name']]=value
        break
    if not profile['name']:profile['name']=profile['shortName'] or profile['abbreviation'] or profile['id']
    return profile


def merge_team(previous,current):
    # A partial catalog response must not discard a saved identity or logo.
    out=dict(previous)
    for key,val in current.items():
        if val=='' or (key=='color' and val=='#303947' and previous.get(key)):continue
        out[key]=val
    return out


def season_summary(source,games,ident,now):
    # A partial or empty schedule is never proof of an opener or season end.
    season=obj(source.get('season'))
    phase=short(obj(source.get('seasonType')).get('name') or obj(season.get('type')).get('name') or season.get('name'))
    year=integer(season.get('year'),2200)
    out={}
    if year and year>=1900:out['season']=year
    names={'preseason':'PRESEASON','regularseason':'REGULAR SEASON','postseason':'POSTSEASON','offseason':'OFFSEASON'}
    normalized=names.get(phase.replace(' ','').replace('-','').lower())
    if normalized:out['seasonType']=normalized
    if season.get('completed') is True and out.get('season'):out['seasonComplete']=True
    matches=sorted((g for g in games if not g.get('withdrawn') and ident in (g['away']['id'],g['home']['id']) and game_time(g)>0),key=game_time)
    recent=[g for g in matches if g.get('completed') and g['state']=='post' and game_time(g)<=now]
    if recent:
        last=recent[-1]
        result=' '.join(last[k]['abbreviation']+' '+last[k]['score'] for k in ('away','home'))
        if '?' not in result:out['lastGame']=dict(date=last['date'],result=result)
    full=(source.get('isCompleteSchedule') is True and len(source.get('events') or [])<=100 and
          len(matches)==len(source.get('events') or []) and year and all(g.get('info',{}).get('season')==year for g in matches))
    for i,g in enumerate(matches):
        if not (g.get('info',{}).get('opener') or (i==0 and full)):continue
        other=g['home'] if g['away']['id']==ident else g['away']
        out['opener']=dict(date=g['date'],opponent=other['name'],id=g['id'])
        break
    return out


def future_games(games,team,now):
    return sorted((g for g in games if team in (g['away']['id'],g['home']['id']) and not g.get('withdrawn')
                   and (g['state']=='in' or (g['state']=='pre' and game_time(g)>now-1800))),key=game_time)


def needs_schedule(entry,team,games,now):
    # The live league feed already covers these games. Recheck schedules for
    # games found only on the longer-range team feed, even before kickoff.
    if any(g['state']=='in' and team in (g['home']['id'],g['away']['id']) for g in games):return False
    upcoming=future_games(games,team,now)
    if not upcoming:return True
    source=entry.get('scores',{})
    return upcoming[0]['id'] not in source.get('ids',()) or now-source.get('at',0)>21600


def re_full_color(value):return len(value)==6 and all(ch in '0123456789abcdef' for ch in value)


def games_from(data,league=None):
    if not isinstance(data.get('events'), list):
        raise ValueError('ESPN did not return a scoreboard.')
    result = []
    for event in data['events'][:100]:
        competitions = event.get('competitions', [])
        if not competitions:
            continue
        competition = competitions[0]
        sides = competition.get('competitors', [])
        home = next((t for t in sides if t.get('homeAway') == 'home'), None)
        away = next((t for t in sides if t.get('homeAway') == 'away'), None)
        if home is None or away is None:
            continue
        def side(item):
            team = item.get('team', {})
            raw=item.get('score')
            if isinstance(raw,dict):raw=raw.get('displayValue',raw.get('value'))
            score=integer(raw)
            return dict(**side_info(item),id=str(team.get('id', ''))[:8], name=str(team.get('displayName',team.get('shortDisplayName') or team.get('name') or team.get('abbreviation','?')))[:100], abbreviation=str(team.get('abbreviation', '?'))[:12],
                        score=str(score) if score is not None else '?', color=('#'+str(team.get('color','')).lower()) if len(str(team.get('color','')))==6 and all(ch in '0123456789abcdefABCDEF' for ch in str(team.get('color',''))) else '#303947', logo=str(team.get('logo') or next((x.get('href') for x in team.get('logos',[]) if x.get('href')),''))[:300],winner=bool(item.get('winner',False)))
        details=obj(competition.get('status') or event.get('status'))
        status=obj(details.get('type'))
        extras=game_info(event,competition)
        marker=' '.join(short(status.get(k),80) for k in ('name','description','shortDetail')).upper()
        withdrawn='Canceled' if 'CANCEL' in marker else 'Postponed' if 'POSTPON' in marker else ''
        result.append(dict(**({'info':extras} if extras else {}),id=str(event.get('id', ''))[:40], date=str(event.get('date') or competition.get('date',''))[:40],
                           home=side(home), away=side(away), state='post' if status.get('completed') else status.get('state', 'pre'),
                           detail=str(status.get('shortDetail', status.get('description', '')))[:80],completed=bool(status.get('completed',status.get('state')=='post')),clock=short(details.get('displayClock'),20),period=integer(details.get('period'),100) or 0))
        if (not league or league in football.LEAGUES) and result[-1]['state']=='in':
            football.add_situation(result[-1],dict(competition,status=details))
        if withdrawn:result[-1].update(withdrawn=True,detail=withdrawn,state='pre',completed=False)
    return result


def iso_time(value):
    try:return datetime.fromisoformat(str(value).replace('Z','+00:00')).timestamp()
    except (ValueError,TypeError):return 0


def final_time(game):return game.get('finalAt') or game_time(game)


def game_time(game):
    try:return datetime.fromisoformat(game.get('date','').replace('Z','+00:00')).timestamp()
    except (ValueError,TypeError):return 0


def scoreboard_game(w,scores,at=None):
    scores=scores.get('_delayed',{}).get(w.get('id'),scores)
    games=scores.get(w.get('scoreboardLeague','nfl'),[]);ident=w.get('scoreboardGame','');team=w.get('scoreboardTeam','')
    if ident:return next((g for g in games if g['id']==ident),None)
    choices=[g for g in games if not g.get('withdrawn') and (not team or team in (g['home']['id'],g['away']['id']))]
    live=[g for g in choices if g['state']=='in']
    if live:return live[0]
    at=time.time() if at is None else at
    recent=sorted((g for g in choices if g['state']=='post' and (0<=at-final_time(g)<86400 or (not g.get('finalAt') and game_time(g)>at))),key=final_time,reverse=True)
    if team and recent:return recent[0]
    upcoming=sorted((g for g in choices if g['state']=='pre'),key=game_time)
    if upcoming:return upcoming[0]
    return recent[0] if recent else None


def sports_widgets(config):
    widgets=[w for w in config['widgets'] if w['type']=='scoreboard' or (w['type']=='ticker' and w.get('source')=='espn')]
    if config.get('liveScenes',{}).get('enabled'):widgets.append(dict(type='ticker',source='espn',leagues=config['liveScenes']['leagues'],teams={},selectedGames={},includeLive=True))
    managed={}
    for scene in config.get('scenes',[]):
        if scene.get('autoGame'):
            game=scene['autoGame'];managed.setdefault(game['league'],[]).append(game['id'])
    if managed:widgets.append(dict(type='ticker',source='espn',leagues=list(managed),teams={},selectedGames=managed,includeLive=False))
    return widgets


def pins_from(config):
    pins={k:set() for k in LEAGUES}
    widgets=list(config.get('widgets',[]))
    for scene in config.get('scenes',[]):
        widgets.extend(scene['widgets'])
        if scene.get('autoGame'):pins[scene['autoGame']['league']].add(scene['autoGame']['id'])
    for w in widgets:
        if w['type']=='scoreboard' and w.get('scoreboardGame'):pins[w['scoreboardLeague']].add(w['scoreboardGame'])
    return pins


def widget_leagues(w):return [w['scoreboardLeague']] if w['type']=='scoreboard' else w['leagues']


def event_kind(league,play):
    name=(' '.join(str(play.get('scoringType',{}).get(k,'')) for k in ('name','displayName','abbreviation'))+' '+str(play.get('type',{}).get('text',''))+' '+str(play.get('type',{}).get('abbreviation',''))+' '+str(play.get('alternativeType',{}).get('text',''))+' '+str(play.get('alternativeType',{}).get('type',''))).lower()
    if league in ('nfl','ncaaf'):
        if 'touchdown' in name or ' td' in name:return 'touchdown'
        if any(value in name for value in ('extra point','extra-point','pat kick','point after')):return 'extraPoint'
        if 'field goal' in name or 'field-goal' in name:return 'fieldGoal'
        if 'safety' in name:return 'safety'
    if league=='nhl':return 'goal'
    if league=='mlb':return 'homeRun' if 'home run' in name or 'home-run' in name or 'homerun' in name else 'run'
    if league=='nba':
        if 'free throw' in name or 'free-throw' in name:return 'freeThrow'
        points=play.get('scoreValue',play.get('points',0))
        if str(points) in ('3','3.0') or any(x in name for x in ('three point','3-point','3 point','three-point')):return 'threePointer'
        return 'twoPointer'
    return 'score'


def summary_from(league,data):
    header=obj(data.get('header'))
    competitions=strings(header.get('competitions'))
    if competitions:
        comp=obj(competitions[0])
        # Summary headers often omit the actual venue, especially at neutral sites.
        venue=obj(obj(data.get('gameInfo')).get('venue')) or obj(comp.get('venue'))
        if venue and comp.get('venue') and obj(comp['venue']).get('id')==venue.get('id'):
            saved=obj(comp['venue'])
            venue={**saved,**venue,'address':{**obj(saved.get('address')),**obj(venue.get('address'))}}
        situation=obj(data.get('situation')) or obj(comp.get('situation'))
        header=dict(header,competitions=[dict(comp,venue=venue,situation=situation)])
    games=games_from(dict(events=[header]),league);game=games[0] if games else None
    if game and league in football.LEAGUES:football.add_summary(game,data)
    if game and game['state']=='post':
        stamp=iso_time(data.get('meta',{}).get('lastPlayWallClock'))
        if stamp and stamp>=game_time(game):game['finalAt']=stamp
    source=data.get('scoringPlays')
    if not isinstance(source,list):source=[p for p in data.get('plays',[]) if p.get('scoringPlay') or p.get('scoreValue',0)>0]
    events=[]
    for play in source[-500:]:
        ident=str(play.get('id',''))[:64];team=str(play.get('team',{}).get('id',''))[:8]
        if not ident:continue
        if not team and game:
            home=str(play.get('homeScore',''));away=str(play.get('awayScore',''))
            previous=events[-1] if events else dict(homeScore='0',awayScore='0')
            team=game['home']['id'] if home!=previous['homeScore'] else game['away']['id'] if away!=previous['awayScore'] else ''
        events.append(dict(id=ident,team=team,kind=event_kind(league,play),text=str(play.get('text',''))[:240],homeScore=str(play.get('homeScore','0'))[:8],awayScore=str(play.get('awayScore','0'))[:8]))
    if game and events and game['state']!='pre':
        last=events[-1]
        if all(last[k+'Score']==game[k]['score'] for k in ('away','home')):
            if short(last['text']):game.setdefault('info',{})['lastScore']=short(last['text'],120)
            sides={game[k]['id']:game[k]['abbreviation'] for k in ('away','home') if game[k]['id']}
            codes=dict(touchdown='TD',extraPoint='PAT',fieldGoal='FG',safety='SAFETY',homeRun='HR',
                       run='RUN',goal='GOAL',freeThrow='FT',twoPointer='2PT',threePointer='3PT')
            summary=[]
            for event in reversed(events):
                if event['team'] not in sides:continue
                summary.append(sides[event['team']]+' '+codes.get(event['kind'],'SCORE'))
                if len(summary)==5:break
            if summary:game.setdefault('info',{})['scoringSummary']='|'.join(summary)
    return dict(game=game,events=events)


class Sports:
    def __init__(self,path,now=time.time,fetch=None,base='https://site.api.espn.com/apis/site/v2/sports'):
        self.path,self.now=path,now;self.fetch=fetch or (lambda league,resource:get_json(base,league,resource))
        self.catalog_locks={k:threading.Lock() for k in LEAGUES};self.catalog_retry={}
        self.cache=read_json(path,{});self.lock=threading.RLock();self.busy=False
        self.cache_writer=threading.Lock()
        self.last_extra=float('-inf')
        self.football_progress={}
        self.blocked=lambda:False
        self.next_check={};self.next_detail={};self.next_team={};self.errors={};self.interests={};self.preview_interests={};self.persisted=0;self.pinned={};self.preview_pinned={};self.retry_after={};self.live_timeouts={};self.last_attempt={};self.suspended=False

    def _ensure(self,league):
        entry=self.cache.setdefault(league,{})
        entry.setdefault('finalTimes',{})
        if 'history' not in entry:
            entry['history']={}
            for game in entry.get('scores',{}).get('value',[]):self._remember(league,game,entry['scores'].get('at',self.now()))
            for source in entry.get('nextGames',{}).values():
                for game in source.get('value',[]):self._remember(league,game,source.get('at',self.now()))
        return entry

    def _remember(self,league,game,at,verified=False):
        entry=self._ensure(league);ident=game['id'];old=entry['history'].get(ident,{})
        value=copy.deepcopy(game);value['observedAt']=at
        if (old.get('state')=='in' and value.get('state')=='in' and value.get('clock') and
            value['clock']==old.get('clock') and value.get('period')==old.get('period') and
            value.get('info',{}).get('clockRunning') is not True):
            # A second snapshot at the same time usually means the clock stopped.
            # A summary arriving immediately after the league feed is not a second tick.
            value['clockSeenAt']=old.get('clockSeenAt',old.get('observedAt',at))
            if at-value['clockSeenAt']>=3:value['clockHeld']=True
        # A stale league response must not reopen an officially completed game.
        if old.get('state')=='post' and entry['finalTimes'].get(ident,{}).get('verified') and value['state']!='post' and not verified:return
        if value['state']=='post':
            final=entry['finalTimes'].get(ident,{})
            official=value.get('finalAt') if verified and value.get('finalAt',0)<=at+300 else None
            if official and (not final.get('verified') or not final.get('official')):
                final=dict(at=official,verified=True,official=True)
            elif not final:final=dict(at=value.get('finalAt') or at,verified=verified,official=bool(official))
            elif verified:final=dict(final,verified=True)
            entry['finalTimes'][ident]=final;value['finalAt']=final['at']
        # A summary can arrive just after a richer league response. Keep only
        # fields compatible with this matchup, score and play clock.
        if old and all(old[k]['id'] and old[k]['id']==value[k]['id'] for k in ('away','home')):
            previous=old.get('info',{})
            def retain(keys):
                for name in keys:
                    if name in previous:value.setdefault('info',{}).setdefault(name,previous[name])
            info=value.get('info',{})
            identity=('venueId','venue','city','venueRegion','venueCountry','venueZip')
            if not any(info.get(k) and previous.get(k) and info[k]!=previous[k] for k in identity):
                retain((*identity,'zone','indoor','venueLat','venueLon'))
            retain(('broadcast','regulation','attendance','season','seasonType','opener','actualStart'))
            for side in ('away','home'):
                for name in ('alternateColor','rank','record'):
                    if name in old[side]:value[side].setdefault(name,old[side][name])
            same=old.get('state')==value['state'] and all(value[k]['score']!='?' and old[k]['score']==value[k]['score'] for k in ('away','home'))
            if same:retain(('lastScore','scoringSummary'))
            if same and football.halftime(value) and football.halftime(old) and old.get('receiver'):
                if not value.get('receiver') or (value.get('projected') and not old.get('projected')):
                    value.update(receiver=old['receiver'],projected=old.get('projected',False))
            if (league in football.LEAGUES and same and value['state']=='in' and value.get('period')==old.get('period')
                    and value.get('clock')==old.get('clock') and not football.halftime(value)):
                football.reconcile(value,old,verified,at)
            if same and verified:
                for side in ('away','home'):
                    for name in ('lines',*TEAM_STATS):
                        if name in old[side]:value[side].setdefault(name,old[side][name])
                if value.get('period')==old.get('period') and value.get('clock')==old.get('clock'):
                    observed=old.get('situationAt',old.get('observedAt',0))
                    if 0<=at-observed<=35 and not any(k in value.get('info',{}) for k in PLAY_FIELDS):
                        retain(PLAY_FIELDS)
                        if any(k in previous for k in PLAY_FIELDS):value['situationAt']=observed
        entry['history'][ident]=value

    def _prune(self,league):
        entry=self._ensure(league);now=self.now();pins=self.pinned.get(league,set())|self.preview_pinned.get(league,set())
        entry['history']={ident:g for ident,g in entry['history'].items() if ident in pins or (g['state']=='post' and now-final_time(g)<86400) or (g['state']=='in' and now-g.get('observedAt',0)<600) or (g['state']=='pre' and game_time(g)>now-86400)}
        while len(entry['history'])>200:
            keys=[k for k in entry['history'] if k not in pins] or list(entry['history'])
            entry['history'].pop(min(keys,key=lambda k:entry['history'][k].get('observedAt',0)))
        while len(entry['finalTimes'])>256:
            keys=[k for k in entry['finalTimes'] if k not in pins] or list(entry['finalTimes'])
            entry['finalTimes'].pop(min(keys,key=lambda k:entry['finalTimes'][k]['at']))

    def save_cache(self,force=False):
        # Serialize writers, but never hold up the FPP editor or panel while
        # flushing to the SD card. Published game/profile rows are replaced.
        with self.cache_writer:
            with self.lock:
                if not force and self.now()-self.persisted<120:return
                saved={}
                for league,entry in self.cache.items():
                    self._prune(league)
                    saved[league]={k:copy.copy(v) for k,v in entry.items() if k!='details'}
                    if 'scores' in saved[league]:saved[league]['scores'].pop('value',None)
            atomic_json(self.path,saved,compact=True)
            self.persisted=self.now()

    def cached_picker_teams(self,league,ids):
        if not isinstance(league,str) or league not in LEAGUES:raise ValueError('Choose a supported league.')
        if (not isinstance(ids,list) or not 1<=len(ids)<=4 or
                any(not isinstance(i,str) or not i.isascii() or not i.isdigit() or len(i)>8 for i in ids)):
            raise ValueError('Select up to four team IDs.')
        with self.lock:
            catalog=self.cache.get(league,{}).get('teams',{}).get('value',[])
            teams={team['id']:team for team in catalog if team['id'] in ids}
            return [(league,teams[i]) for i in dict.fromkeys(ids) if i in teams]

    def team_list(self,league,refresh=False):
        if league not in LEAGUES:raise ValueError('Choose NFL, college football, NBA, NHL or MLB.')
        with self.catalog_locks[league]:
            return self._team_list(league,refresh)

    def _team_list(self,league,refresh=False):
        with self.lock:cache=self.cache.get(league,{}).get('teams',{})
        if cache and (self.blocked() or self.now()-cache.get('at',0)<(60 if refresh else 7*86400)):return copy.deepcopy(cache['value'])
        if self.blocked():raise ValueError('Team search is paused during playback.')
        if self.now()<self.catalog_retry.get(league,0):
            if cache:return copy.deepcopy(cache['value'])
            raise ValueError('ESPN team list is unavailable. Retrying shortly.')
        try:
            value=teams_from(self.fetch(league,'teams'))
            with self.lock:self.cache.setdefault(league,{})['teams']=dict(at=self.now(),value=value)
            self.save_cache(True)
            return value
        except Exception:
            self.catalog_retry[league]=self.now()+60
            if cache:return copy.deepcopy(cache['value'])
            raise ValueError('ESPN team list is unavailable. Try again later.') from None

    def current(self,config=None,*,shared=False):
        # History entries are published by replacement in _remember. Only
        # read-only in-process consumers may share them across refreshes.
        with self.lock:
            now=self.now();result={};extra=pins_from(config) if config else {}
            for league in list(self.cache):
                entry=self._ensure(league);pins=self.pinned.get(league,set())|extra.get(league,set());source=entry.get('scores',{})
                games=[g for ident,g in entry['history'].items() if (g['state']=='in' and now-g.get('observedAt',0)<=600) or (g['state']=='pre' and (game_time(g)>now-1800 or g.get('withdrawn') and (ident in pins or now-g.get('observedAt',0)<600))) or (g['state']=='post' and (now-final_time(g)<86400 or ident in pins))]
                games.sort(key=lambda g:(0 if g['id'] in pins else 1,0 if g['state']=='in' else 1 if g['state']=='pre' else 2,game_time(g) if g['state']=='pre' else -final_time(g)))
                # Flag the displayed snapshot, never mutate history or renew the
                # observation time. Streaming queues release this with its score.
                games=[dict(g,stale=True) if g['state']=='in' and now-g.get('observedAt',0)>90 else g for g in games]
                if games or ('scores' in entry and now-source.get('at',0)<=600):result[league]=games[:120] if shared else copy.deepcopy(games[:120])
            profiles={}
            wanted={league:set() for league in LEAGUES}
            if config:
                for w in list(config.get('widgets',[]))+[w for s in config.get('scenes',[]) for w in s['widgets']]:
                    if w['type']=='scoreboard' and w.get('scoreboardTeam'):wanted[w['scoreboardLeague']].add(w['scoreboardTeam'])
            for league,entry in self.cache.items():
                if config and not wanted.get(league):continue
                known=dict(entry.get('profiles',{}))
                for team in entry.get('teams',{}).get('value',[]):
                    if team['id'] in wanted.get(league,set()):
                        detail=known.get(team['id'],{})
                        identity={k:team[k] for k in ('id','name','logo','abbreviation','shortName','color','alternateColor') if k in team}
                        known[team['id']]=merge_team(identity if detail.get('profileAt') else team,detail)
                for ident in wanted.get(league,set()):
                    if league+':team:'+ident in self.errors:
                        known[ident]=dict(known.get(ident,{}),id=ident,scheduleUnavailable=True)
                for ident,team in known.items():
                    if not config or ident in wanted.get(league,set()):profiles.setdefault(league,{})[ident]=team
            if profiles:result['_teams']=profiles if shared else copy.deepcopy(profiles)
            return result

    def final_times(self):
        with self.lock:
            return {league+':'+ident:value['at'] for league in list(self.cache) for ident,value in self._ensure(league)['finalTimes'].items()}

    def updated(self):
        with self.lock:return {league:entry['scores']['at'] for league,entry in self.cache.items() if 'scores' in entry}

    def details(self,*,shared=False):
        with self.lock:
            now=self.now()
            reports={league+':'+ident:value for league,entry in self.cache.items()
                     for ident,value in entry.get('details',{}).items() if now-value.get('at',0)<=90}
            return reports if shared else copy.deepcopy(reports)

    def playback_data(self,config):
        # Sample scores and the matching event reports under one lock. Queued
        # streaming snapshots get their own copy when they enter the queue.
        with self.lock:
            return self.current(config,shared=True),self.details(shared=True)

    def _track_football(self,league,games,stamp):
        # Compare successful scoreboard observations only. A failed poll,
        # delayed scene or supplementary drive request is not a new play.
        if league not in football.LEAGUES:return
        previous=self.football_progress.get(league,{})
        active={}
        for game in games:
            if game['state']!='in':continue
            info=game.get('info',{})
            signal=(game['away']['score'],game['home']['score'],game['period'],game['clock'],
                    game.get('lastPlayId'),game.get('timeout'),info.get('down'),info.get('yard'),
                    info.get('possession'),info.get('homeTimeouts'),info.get('awayTimeouts'))
            old,changed=previous.get(game['id'],(None,stamp))
            active[game['id']]=(signal,changed if signal==old and stamp>=changed else stamp)
        self.football_progress[league]=active

    def polling(self):
        with self.lock:
            held={league:{ident:int(self.cache[league]['scores']['at']-since)
                          for ident,(_,since) in games.items()}
                  for league,games in self.football_progress.items() if games}
            return dict(leagues=dict(self.next_check),games=dict(self.next_detail),busy=self.busy,
                        errors=dict(self.errors),unchangedSeconds=held)

    def _wanted(self,league,config,scores):
        result=[]
        for w in sports_widgets(config):
            if league not in widget_leagues(w):continue
            if w['type']=='ticker':
                result.extend(selected_games(w,league,scores.get(league,[])))
                if w.get('includeLive'):result.extend(g for g in scores.get(league,[]) if g['state']=='pre')
            else:
                game=scoreboard_game(w,scores,self.now())
                if game:result.append(game)
                if w.get('scoreboardTeam') and not w.get('scoreboardGame'):result.extend(g for g in scores.get(league,[]) if g['state']=='pre' and not g.get('withdrawn') and w['scoreboardTeam'] in (g['home']['id'],g['away']['id']))
        return result

    def _next(self,league,config):
        now=self.now();games=self._wanted(league,config,self.current(shared=True))
        board=any(w['type']=='scoreboard' and w['scoreboardLeague']==league for w in sports_widgets(config))
        discovery=config.get('liveScenes',{}).get('enabled') and league in config['liveScenes']['leagues']
        if any(g['state']=='in' for g in games):return now+(15 if board or discovery else 30)
        if any(g['state']=='pre' and -120<=now-game_time(g)<1800 for g in games):return now+(15 if board or discovery else 30)
        future=[game_time(g) for g in games if g['state']=='pre' and game_time(g)>now]
        if future:return max(now+30,min(min(future)-60,now+(900 if discovery else 21600)))
        return now+(300 if discovery else 21600)

    def refresh(self,config,force=False,preview=False):
        widgets=sports_widgets(config);leagues=list(dict.fromkeys(k for w in widgets for k in widget_leagues(w)))
        with self.lock:
            pins=pins_from(config)
            if preview:self.preview_pinned=pins
            else:self.pinned=pins
            if self.blocked() or self.busy or self.suspended and not preview and not force or not leagues or (not force and not preview and not config['enabled']):return False
            now=self.now();day=datetime.fromtimestamp(now,zone(config.get('timezone','system'))).date().isoformat();due=[]
            for k in leagues:
                entry=self._ensure(k);last=entry.get('scores',{}).get('at',0)
                interest=json.dumps([{name:w.get(name) for name in ('type','teams','includeLive','selectedGames','scoreboardTeam','scoreboardGame')} for w in widgets if k in widget_leagues(w)],sort_keys=True)
                interests=self.preview_interests if preview else self.interests;changed=interests.get(k)!=interest;interests[k]=interest
                if changed and not preview:self.next_check[k]=max(self.retry_after.get(k,0),min(self.next_check.get(k,now),now))
                if force:
                    if now-max(last,self.last_attempt.get(k,0))>=10:due.append(k)
                elif now<self.retry_after.get(k,0):continue
                elif now-last>=10 and (entry.get('scores',{}).get('day')!=day or (preview and changed and now-last>=30) or now>=self.next_check.get(k,last+30)):due.append(k)
            scores=self.current(shared=True);targets={};teams=[]
            for w in widgets:
                if w['type']!='scoreboard':continue
                league=w['scoreboardLeague'];team=w.get('scoreboardTeam');game=scoreboard_game(w,scores,now)
                if team and not w.get('scoreboardGame'):
                    entry=self.cache.get(league,{})
                    stamp=entry.get('nextGames',{}).get(team,{}).get('at',0)
                    if now>=self.next_team.get(league+':'+team,stamp+21600) and needs_schedule(entry,team,scores.get(league,[]),now):
                        teams.append((league,team))
                if game:
                    key=(league,game['id']);targets[key]=(1 if w.get('scoreboardActions') else 0)|(2 if w.get('celebrationEnabled',True) else 0)|targets.get(key,0)
            for league,ids in pins.items():
                for ident in ids:targets.setdefault((league,ident),False)
            summaries=[]
            for (league,ident),armed in targets.items():
                entry=self._ensure(league);g=entry['history'].get(ident);old=entry.get('details',{}).get(ident,{})
                known_final=entry['finalTimes'].get(ident,{})
                if g and g.get('withdrawn'):continue
                missing=g is None
                off_board=g is not None and (g['state']=='in' or (g['state']=='pre' and game_time(g)<=now+120)) and ident not in entry.get('scores',{}).get('ids',[x['id'] for x in entry.get('scores',{}).get('value',[])])
                active=g is not None and (g['state']=='in' or (g['state']=='pre' and game_time(g)<=now+120))
                final=g is not None and g['state']=='post' and not known_final.get('verified')
                old_game=old.get('value',{}).get('game',{});visual_changed=bool(armed&2) and (not old_game or any(old_game.get(side,{}).get('score')!=g.get(side,{}).get('score') for side in ('home','away')) or old_game.get('state')!=g.get('state')) if g else False
                if (missing or final or off_board or (armed&1 and active) or (active and visual_changed)) and now>=self.next_detail.get(league+':'+ident,old.get('at',0)+15):summaries.append((league,ident))
            teams=sorted(set(teams),key=lambda pair:self.next_team.get(':'.join(pair),0))[:2]
            summaries=sorted(set(summaries),key=lambda pair:self.next_detail.get(':'.join(pair),0))[:8]
            if not due and not teams and not summaries:return False
            self.busy=True
            due.sort(key=lambda league:self.next_check.get(league,now))
        def work():
            try:
                failed=set();team_changed=set();completed=False;checked=set()
                for league in due:
                    if self.blocked() or (self.suspended and not preview):break
                    with self.lock:self.last_attempt[league]=self.now()
                    try:
                        value=games_from(self.fetch(league,'scoreboard'),league)
                        with self.lock:
                            entry=self._ensure(league)
                            for g in value:self._remember(league,g,self.now())
                            entry['scores']=dict(at=self.now(),day=day,ids=[g['id'] for g in value],value=value);self.errors.pop(league,None);self.retry_after.pop(league,None);self.live_timeouts.pop(league,None)
                            self._track_football(league,value,entry['scores']['at'])
                            checked.add(league)
                            self.next_check[league]=self._next(league,config)
                    except Exception as exc:
                        failed.add(league)
                        with self.lock:
                            # Retry transient live connection timeouts at the normal polling
                            # interval first. HTTP failures keep the provider's backoff.
                            transient=isinstance(getattr(exc,'reason',exc),TimeoutError)
                            active=any(g.get('state')=='in' for g in scores.get(league,[]))
                            retry=120
                            if transient and active:
                                count=min(3,self.live_timeouts.get(league,0))
                                self.live_timeouts[league]=count+1
                                retry=15*(2**count)
                                self.errors[league]=f'{league.upper()} scores unavailable. ESPN timed out. Retrying in {retry}s.'
                            else:self.errors[league]=league.upper()+' scores unavailable: '+str(exc)[:180]
                            self.retry_after[league]=self.now()+retry
                            self.next_check[league]=self.retry_after[league]
                        logging.warning('ESPN %s: %s',league,type(exc).__name__)
                # One bounded worker. Yield between optional lookups when a
                # league poll is due. Never count unstarted requests as sent.
                deadline=min((self.next_check.get(k,float('inf')) for k in leagues),default=float('inf'))
                def take_extra_slot():
                    if self.blocked() or (self.suspended and not preview):return False
                    at=self.now()
                    # Several slow leagues can fill an entire polling interval.
                    # After checking scores, allow one detail or schedule to
                    # make progress per interval even under sustained load.
                    if at+1>=deadline and (not checked or at-self.last_extra<15 or at-deadline>45):
                        return False
                    self.last_extra=at
                    return True
                # New live/final watched games can establish a detail baseline now.
                fresh=self.current(shared=True)
                for w in widgets:
                    if w['type']!='scoreboard':continue
                    g=scoreboard_game(w,fresh,self.now())
                    if not g or g.get('withdrawn'):continue
                    pair=(w['scoreboardLeague'],g['id']);key=':'.join(pair);known=self.cache.get(pair[0],{}).get('finalTimes',{}).get(pair[1],{})
                    old_game=self.cache.get(pair[0],{}).get('details',{}).get(pair[1],{}).get('value',{}).get('game',{});visual_changed=w.get('celebrationEnabled',True) and (not old_game or any(old_game.get(side,{}).get('score')!=g[side]['score'] for side in ('home','away')) or old_game.get('state')!=g['state'])
                    # A delayed opening drive can appear after the first halftime update.
                    if football.enabled(w) and football.halftime(g) and (not g.get('receiver') or g.get('projected')):
                        last=self.cache.get(pair[0],{}).get('details',{}).get(pair[1],{}).get('at',0)
                        if (not football.halftime(old_game or {}) or self.now()-last>=60) and pair not in summaries and self.now()>=self.next_detail.get(key,0):
                            summaries.append(pair)
                    # If the compact feed leaves out a play or timeout, ask for
                    # the selected game's drive. Never poll from a render frame.
                    prior=scoreboard_game(w,scores,self.now())
                    if (football.enabled(w) and pair[0] in checked and g['state']=='in'
                            and prior and prior['id']==g['id'] and not g.get('timeout') and not football.halftime(g)):
                        before=prior.get('info',{})
                        current=g.get('info',{})
                        used=any(current.get(k,10)<before.get(k,0) for k in ('homeTimeouts','awayTimeouts'))
                        moved=any(current.get(k)!=before.get(k) for k in ('down','yard','possession','lastPlay'))
                        flag=g.get('play',{})
                        penalty_changed=flag.get('penalty') and flag!=prior.get('play')
                        # A flag can follow a snap in the full drive before the
                        # compact scoreboard publishes the new play ID. Fetch
                        # only for selected games, within the existing budget.
                        new_id=g.get('lastPlayId')!=prior.get('lastPlayId')
                        last_check=self.cache.get(pair[0],{}).get('details',{}).get(pair[1],{}).get('at',0)
                        if (used or penalty_changed or moved or new_id or (g.get('lastPlayId') and self.now()-last_check>=30)) and pair not in summaries and self.now()>=self.next_detail.get(key,0):
                            summaries.append(pair)
                    needed=(g['state']=='post' and not known.get('verified')) or ((w.get('scoreboardActions') or visual_changed) and (g['state']=='in' or (g['state']=='pre' and game_time(g)<=self.now()+120)))
                    if needed and pair not in summaries and self.now()>=self.next_detail.get(key,0):summaries.append(pair)
                for league,ident in summaries[:8]:
                    if not take_extra_slot():break
                    try:
                        value=summary_from(league,self.fetch(league,'summary?event='+ident))
                        if not value.get('game') or value['game']['id']!=ident:raise ValueError('ESPN did not return the selected game.')
                        with self.lock:
                            self.errors.pop(league+':'+ident,None);entry=self._ensure(league)
                            entry.setdefault('details',{})[ident]=dict(at=self.now(),value=value)
                            while len(entry['details'])>8:entry['details'].pop(next(iter(entry['details'])))
                            self._remember(league,value['game'],self.now(),True)
                            value['game']=copy.deepcopy(entry['history'][ident])
                            final=value['game']['state']=='post';completed=completed or final
                            self.next_detail[league+':'+ident]=0 if final else self.now()+15
                    except Exception as exc:
                        with self.lock:self.errors[league+':'+ident]='Game details: '+str(exc)[:180];self.next_detail[league+':'+ident]=self.now()+120
                        logging.warning('ESPN game detail %s: %s',ident,type(exc).__name__)
                for league,ident in teams:
                    current=self.current(shared=True).get(league,[])
                    if not needs_schedule(self.cache.get(league,{}),ident,current,self.now()):
                        self.next_team.pop(league+':'+ident,None);continue
                    if not take_extra_slot():break
                    try:
                        data=self.fetch(league,'teams/'+ident)
                        events=obj(data.get('team')).get('nextEvent',[])
                        value=games_from(dict(events=events))
                        future=future_games(value,ident,self.now())
                        metadata=season_summary(obj(data.get('team')),value,ident,self.now())
                        # Keep team identity even if the separate schedule request fails.
                        with self.lock:
                            entry=self._ensure(league)
                            profile=team_profile(data.get('team',{}))
                            if profile['id']==ident:
                                profile['profileAt']=self.now()
                                if profile.get('record'):profile['recordAt']=profile['profileAt']
                                profiles=entry.setdefault('profiles',{})
                                # Don't re-date stats missing from a partial team response.
                                previous=profiles.get(ident,{})
                                profiles[ident]=merge_team({k:previous[k] for k in
                                    ('name','logo','abbreviation','shortName','color','alternateColor','record','recordAt') if k in previous},profile)
                                while len(entry['profiles'])>128:entry['profiles'].pop(next(iter(entry['profiles'])))
                        if not future:
                            if self.blocked() or (self.suspended and not preview):break
                            # ESPN's nextEvent can continue pointing at yesterday's final.
                            schedule=self.fetch(league,'teams/'+ident+'/schedule')
                            scheduled=games_from(schedule)
                            metadata.update(season_summary(schedule,scheduled,ident,self.now()))
                            value.extend(scheduled)
                            future=future_games(scheduled,ident,self.now())[:2]
                        with self.lock:
                            entry=self._ensure(league)
                            for g in value:
                                if g.get('withdrawn') and g['id'] in entry['history'] and ident in (g['home']['id'],g['away']['id']):
                                    self._remember(league,g,self.now())
                            for g in future[:2]:
                                old=entry['history'].get(g['id'],{})
                                if old.get('state') in ('in','post') and g['state']=='pre':continue
                                self._remember(league,g,self.now())
                            if metadata and ident in entry.get('profiles',{}):
                                entry['profiles'][ident]=dict(entry['profiles'][ident],**metadata)
                            entry.setdefault('nextGames',{})[ident]=dict(at=self.now(),value=future[:2])
                            self.next_team[league+':'+ident]=self.now()+21600
                            self.errors.pop(league+':team:'+ident,None)
                            team_changed.add(league)
                    except Exception as exc:
                        with self.lock:self.errors[league+':team:'+ident]='Team schedule: '+str(exc)[:180];self.next_team[league+':'+ident]=self.now()+120
                with self.lock:
                    # A summary can reveal an earlier kickoff, but time spent
                    # fetching it must not postpone the next score request.
                    for league in (team_changed|checked)-failed:
                        self.next_check[league]=min(self.next_check.get(league,self.now()),self._next(league,config))
                self.save_cache(completed)
            finally:
                with self.lock:self.busy=False
        threading.Thread(target=work,name='clock-espn',daemon=True).start();return True

    def error(self):
        with self.lock:return ' '.join(self.errors.values())

def selected_games(w,league,games):
    teams=set(w.get('teams',{}).get(league,[]));picks=set(w.get('selectedGames',{}).get(league,[]))
    include_live=w.get('includeLive',False);filtered=bool(teams or picks or include_live)
    result=[];seen=set()
    for game in games:
        ident=game.get('id','')
        if filtered and not (game['home']['id'] in teams or game['away']['id'] in teams or ident in picks or (include_live and game.get('state')=='in')):continue
        if ident and ident in seen:continue
        if ident:seen.add(ident)
        result.append(game)
    return result


def no_games(w,league):
    teams=w.get('teams',{}).get(league,[]);picks=w.get('selectedGames',{}).get(league,[])
    if w.get('includeLive') and not teams and not picks:return 'NO LIVE GAMES RIGHT NOW'
    if picks or w.get('includeLive'):return 'NO LIVE OR SELECTED GAMES IN CURRENT SCOREBOARD'
    return 'NO GAMES IN CURRENT SCOREBOARD'+(' FOR SELECTED TEAMS' if teams else '')


def ticker_text(w, scores, tz):
    entries = []
    for league in w.get('leagues', ['nfl']):
        label = league.upper()
        if league not in scores:
            entries.append(label+' · ESPN UNAVAILABLE')
            continue
        games=selected_games(w,league,scores[league])
        if not games:entries.append(label+' · '+no_games(w,league))
        for game in games[:40]:
            away, home = game['away'], game['home']
            away_name=away['name'] if w.get('sportsNames')=='name' else away['abbreviation']
            home_name=home['name'] if w.get('sportsNames')=='name' else home['abbreviation']
            if game['state'] == 'pre':
                when = game['detail']
                try:
                    date = datetime.fromisoformat(game['date'].replace('Z', '+00:00')).astimezone(zone(tz))
                    when = date.strftime('%a %m/%d %I:%M%p').replace(' 0', ' ')
                except ValueError:
                    pass
                entries.append(f"{label} {away_name} @ {home_name} · {when}")
            else:
                status='STALE' if game.get('stale') else game['detail']
                entries.append(f"{label} {away_name} {away['score']} - {home_name} {home['score']} · {status}")
    if w.get('text'):
        entries.insert(0, w['text'])
    # Fixed upper bound also limits the cached raster strip.
    return '   |   '.join(entries)[:6000]


def ticker_parts(w,scores,tz):
    """Text spans and optional local logos, in the same live/favorite order."""
    parts=[];used=0
    def text(value):
        nonlocal used
        value=value[:max(0,6000-used)];used+=len(value)
        if value:parts.append(dict(text=value))
    first=True
    if w.get('text'):text(w['text']);first=False
    for league in w.get('leagues',['nfl']):
        games=selected_games(w,league,scores.get(league,[]))
        if not games:
            if not first:text('   |   ')
            text(ticker_text(dict(w,leagues=[league],text=''),scores,tz));first=False
        for g in games[:40]:
            if used>=6000:break
            if not first:text('   |   ')
            first=False;text(league.upper()+' ')
            for index,side in enumerate((g['away'],g['home'])):
                parts.append(dict(league=league,team=side['id']))
                label=side['name'] if w.get('sportsNames')=='name' else side['abbreviation']
                text(' '+label+(' '+side['score'] if g['state']!='pre' else '')+(' @ ' if g['state']=='pre' else ' - ') if index==0 else ' '+label+(' '+side['score'] if g['state']!='pre' else ''))
            # Reuse the timezone-aware, battle-tested timestamp/status formatting.
            message=ticker_text(dict(w,leagues=[league],text='',teams={},selectedGames={league:[g['id']]},includeLive=False),{league:[g]},tz)
            text(' · '+message.rsplit(' · ',1)[-1])
    return parts
