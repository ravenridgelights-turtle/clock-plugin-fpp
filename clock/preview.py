"""Build a frozen preview from validated controls. No player or feed access."""
from datetime import datetime, timezone
import re

from .config import SPORT_EVENTS, number
from .sports import scoreboard_game, selected_games
from . import football


def frame_scores(view, scores, now):
    """Keep only the games and profiles referenced by this one scene."""
    selected={};profiles={};wanted=set()
    for w in view['widgets']:
        if w['type']=='scoreboard':
            league=w['scoreboardLeague'];wanted.add(league)
            game=scoreboard_game(w,scores,now)
            if game:selected.setdefault(league,{})[game['id']]=game
            team=scores.get('_teams',{}).get(league,{}).get(w.get('scoreboardTeam'))
            if team:profiles.setdefault(league,{})[team['id']]=team
        elif w['type']=='ticker' and w.get('source')=='espn':
            for league in w['leagues']:
                wanted.add(league)
                for game in selected_games(w,league,scores.get(league,[])):
                    selected.setdefault(league,{})[game['id']]=game
    source={league:list(selected.get(league,{}).values()) for league in wanted if league in scores}
    if profiles:source['_teams']=profiles
    delayed={w['id']:scores['_delayed'][w['id']] for w in view['widgets'] if w['id'] in scores.get('_delayed',{})}
    if delayed:source['_delayed']=delayed
    return source


def sample_weather(view, options):
    if options is None:return None
    if not isinstance(options,dict):raise ValueError('Choose preview weather.')
    if options.get('missing'):return {}
    return dict(temp=number(options.get('temp',72),-150,160,'Temperature'),
                humidity=number(options.get('humidity',61),0,100,'Humidity'),
                wind=number(options.get('wind',4),0,300,'Wind'),
                code=number(options.get('code',2),0,99,'Weather code',True),
                isDay=bool(options.get('isDay',True)),units=view['weather']['units'])


def board_sample(scores,sample,ident):
    """Replace one board without changing another board or its league ticker."""
    result=dict(scores)
    for key in ('_delayed','_replays','_celebrations','_venue'):
        items=dict(scores.get(key,{}))
        items.pop(ident,None)
        items.update(sample.get(key,{}))
        if items:result[key]=items
        else:result.pop(key,None)
    return result


def _matchup(w, game, matchup):
    """Reuse only the two displayed team identities, never live plays or scores."""
    if not isinstance(matchup,dict):return
    sides={}
    for side in ('away','home'):
        item=matchup.get(side)
        if not isinstance(item,dict):return
        ident=item.get('id')
        if not isinstance(ident,str) or not re.fullmatch(r'[0-9]{1,8}',ident):return
        team=dict(id=ident)
        for key,limit in (('abbreviation',12),('name',100),('shortName',100)):
            if isinstance(item.get(key),str) and item[key].strip():team[key]=item[key].strip()[:limit]
        if 'abbreviation' not in team:return
        if isinstance(item.get('color'),str) and re.fullmatch(r'#[0-9a-fA-F]{6}',item['color']):
            team['color']=item['color']
        team.setdefault('name',team['abbreviation'])
        team.setdefault('shortName',team['name'])
        sides[side]=team
    ids={side['id'] for side in sides.values()}
    if len(ids)!=2 or (w.get('scoreboardTeam') and w['scoreboardTeam'] not in ids):return
    for side,identity in sides.items():
        game[side]=dict(color=game[side]['color'],logo='') | identity


def _game(w, options, timestamp):
    league=w['scoreboardLeague']
    mode=options['state']
    final=mode=='final'
    state='post' if final else 'pre' if mode in ('upcoming','opener') else 'in'
    period=number(options.get('period',2),1,20,'Period',True)
    clock=options.get('clock','04:20')
    if not isinstance(clock,str) or not re.fullmatch(r'[0-9]{1,2}:[0-5][0-9]',clock):
        raise ValueError('Use minutes and seconds, for example 04:20.')
    detail={'opener':'SEASON OPENER','upcoming':'UPCOMING','final':'FINAL','half':'INTERMISSION' if league=='nhl' else 'HALFTIME'}.get(mode,'LIVE')
    if league=='mlb' and state=='in':detail=('MID ' if mode=='half' else 'TOP ')+str(period)
    if league=='mlb' or mode!='live':clock=''
    start=timestamp+{'in':-3600,'pre':7200,'post':-10800}[state]
    info=dict(venue='Example Park',city='Atlanta',zone='America/New_York',tempF=68,weather='CLEAR',
              broadcast='SAMPLE',regulation={'nhl':3,'mlb':9}.get(league,4))
    if mode=='opener':info.update(opener=True,seasonType='Regular Season',season=datetime.fromtimestamp(start,timezone.utc).year)
    game=dict(id=w.get('scoreboardGame') or 'sample',state=state,completed=final,detail=detail,
              date=datetime.fromtimestamp(start,timezone.utc).isoformat(),info=info,
              period=period if state!='pre' else 0,clock=clock)
    if final:game['finalAt']=timestamp
    away=w.get('scoreboardTeam') or 'demo1'
    game['away']=dict(id=away,name='Comets',shortName='Comets',abbreviation='COM',color='#257ac6',logo='',record='7-2')
    game['away'].update(w.get('scoreboardProfile') or {})
    if not game['away']['abbreviation']:game['away']['abbreviation']='AWY'
    game['home']=dict(id='demo2',name='Rockets',shortName='Rockets',abbreviation='ROC',color='#a13d48',logo='',record='6-3')
    if options.get('board'):_matchup(w,game,options.get('matchup'))
    if league in ('nfl','ncaaf') and state=='in':info.update(possession=game['away']['id'],down='2ND & 4',yard=game['away']['abbreviation']+' 35')
    if league=='mlb':info.update(balls=2,strikes=1,outs=1)
    for side,default in (('away',14),('home',7)):
        team=game[side]
        value=number(options.get(side,default),0,999,'Score',True)
        team.update(score=str(value) if state!='pre' else '0',winner=False)
        if state=='pre':continue
        if league in ('nfl','ncaaf','nba'):
            info[side+'Timeouts']=number(options.get(side+'Timeouts',2),0,9,'Timeouts',True)
        team['lines']=[value//period+int(i<value%period) for i in range(period)]
        if league=='mlb':team.update(hits=value+2,errors=0)
        if league=='nhl':team.update(shotsOnGoal=value+14)
    if final:
        a,b=int(game['away']['score']),int(game['home']['score'])
        game['away']['winner']=a>b;game['home']['winner']=b>a
    return game


def sample_scores(view, options, timestamp):
    if options is None:return None
    sample=options.get('state') if isinstance(options,dict) else None
    if sample in (*football.SAMPLES,'timeout','gameWeather'):options=dict(options,state='live')
    if not isinstance(options,dict) or options.get('state') not in ('opener','upcoming','live','half','final','idle','offseason','missing'):
        raise ValueError('Choose a preview game state.')
    target=options.get('board')
    if target is not None:
        board=next((w for w in view['widgets'] if w['id']==target and not w.get('hidden')),None)
        if not board or not football.enabled(board) or sample not in (*football.SAMPLES,'half','timeout','gameWeather'):
            raise ValueError('Select a Game day football scoreboard with automatic stats and play animations.')
    if options['state']=='missing':return {}
    scores={}
    for w in view['widgets']:
        if target is not None and w['id']!=target:continue
        if w['type']=='scoreboard':
            league=w['scoreboardLeague']
            games=scores.setdefault(league,[]) if target is None else None
            if options['state']=='offseason':
                team=w.get('scoreboardTeam')
                if team:
                    profile=dict({'id':team,'name':'Comets','abbreviation':'COM'},**(w.get('scoreboardProfile') or {}))
                    profile.update(season=datetime.fromtimestamp(timestamp,timezone.utc).year,seasonType='OFFSEASON',seasonComplete=True)
                    scores.setdefault('_teams',{}).setdefault(league,{})[team]=profile
                continue
            if options['state']=='idle':continue
            game=_game(w,options,timestamp)
            if football.enabled(w):
                if sample=='half' and options.get('receiver')!='unknown':
                    game.update(receiver=game['home']['abbreviation'],projected=options.get('receiver')=='likely')
                if sample=='timeout':
                    game['timeout']=game['home']['abbreviation']+' TIMEOUT'
                if sample=='gameWeather':
                    game['info'].update(city='Nashville',weatherSource='sample',tempF=40,weather='CLEAR',windMph=2,humidity=56,weatherCode=0)
                if sample in football.SAMPLES:
                    code=game['home']['abbreviation']
                    other=game['away']['abbreviation']
                    play={
                        'kickoff':('TOUCHBACK','REED 65 YD',code+' 25',35,100,100,True),
                        'kickReturn':('RETURN 24 YD','REED 61 YD TO '+code+' 4',code+' 28',35,96,72,True),
                        'fieldGoal':('FG GOOD','LEE 43 YD','',74,100,100,True),
                        'rush':('RUN -2 YD','2ND & 12',code+' 23',75,None,77,False),
                        'pass':('PASS 22 YD','BALL '+code+' 47',code+' 47',31,None,53,True),
                        'puntReturn':('PUNT 40 YD','TO '+code+' 34',code+' 48',26,66,52,True),
                        'penalty':('PENALTY 5 YD',other+' FALSE START',other+' 26',31,None,26,False),
                        'playPenalty':('PENALTY 15 YD',other+' ROUGHING THE PASSER',other+' 19',34,None,19,False),
                        'interception':('INTERCEPTION','PICK AT '+other+' 40',code+' 45',48,40,55,True),
                        'touchdown':('TOUCHDOWN','PASS 46 YD','',54,None,100,True)
                    }[sample]
                    game['info'].update(yard=play[2],down='2ND & 12' if sample=='rush' else '1ST & 10' if sample!='fieldGoal' else '')
                    game['info'].pop('possession',None)
                    if sample not in ('fieldGoal','touchdown'):
                        game['info']['possession']=game['home' if sample in ('kickoff','kickReturn','rush','puntReturn','playPenalty') else 'away']['id']
                    if sample=='penalty':game['info']['down']='3RD & 18'
                    if sample=='playPenalty':game['info']['down']='1ST & 10'
                    if sample=='touchdown':game['info']['down']='TOUCHDOWN'
                    flags={'interception':dict(badge=other,finish='RETURN 15 YD'),'puntReturn':dict(finish='RETURN 14 YD'),
                           'penalty':dict(penalty=True,penaltyStatus='NO PLAY'),'touchdown':dict(badge=other)}.get(sample,{})
                    replay=dict(zip(('title','detail','spot','start','landing','end','arc'),play),**flags)
                    if sample=='playPenalty':
                        replay.update(penalty=True,penaltyExtra='AUTO FIRST DOWN',
                            prior=dict(title='PASS 9 YD',detail='BALL '+other+' 34',spot=other+' 34',
                                start=43,landing=None,end=34,arc=True))
                    # Keep the existing sample, now exercising no-play flag pages.
                    scores.setdefault('_replays',{})[w['id']]=dict(game=game['id'],duration=football.duration(replay),sceneStart=w.get('startDelay',0),play=replay)
            # A pinned board and a followed board can have different sample
            # opponents in one league. Use the existing per-widget selection.
            scores.setdefault('_delayed',{})[w['id']]={league:[game]}
            if games is not None and not games:games.append(game)
        elif w['type']=='ticker' and w.get('source')=='espn':
            for league in w['leagues']:
                games=scores.setdefault(league,[])
                if options['state'] in ('idle','offseason') or games:continue
                teams=w.get('teams',{}).get(league,[])
                picks=w.get('selectedGames',{}).get(league,[])
                games.append(_game(dict(scoreboardLeague=league,scoreboardTeam=next(iter(teams),''),
                                        scoreboardGame=next(iter(picks),'')),options,timestamp))
    return scores


def with_demos(view, scores, demos, timestamp):
    """Resolve only known visual events. No event histories or action queues."""
    if not demos:return scores
    if not isinstance(demos,dict):raise ValueError('Invalid preview animation.')
    events={}
    for w in view['widgets']:
        request=demos.get(w['id'])
        if w['type']!='scoreboard' or not isinstance(request,dict):continue
        league=w['scoreboardLeague'];kind=request.get('kind')
        if kind not in SPORT_EVENTS[league]:raise ValueError('Choose an animation for this league.')
        game=scoreboard_game(w,scores,timestamp)
        if game:
            team=next((t for t in (game['away'],game['home']) if t['id']==w.get('scoreboardTeam')),game['home'])
        else:
            team=scores.get('_teams',{}).get(league,{}).get(w.get('scoreboardTeam')) or w.get('scoreboardProfile')
        events[w['id']]=dict(kind=kind,league=league,team=team or dict(id='',abbreviation='TEAM',name='Your team',color=w['accent']),
                             sceneStart=number(request.get('sceneStart',0),0,86400,'Animation start'),
                             duration=w['celebrationWinSeconds'] if kind=='win' else w['celebrationSeconds'])
    return dict(scores,_celebrations=events)
