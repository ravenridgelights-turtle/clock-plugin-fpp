"""Create ordinary editable scenes for fresh live games; never arm playback."""
import copy
import hashlib
from .config import validate,widget


def game_key(league,ident):return league+':'+ident


def create(config,scores,updated,now):
    c=copy.deepcopy(config);settings=c['liveScenes'];ignored=set(settings['ignored'])
    existing={game_key(s['autoGame']['league'],s['autoGame']['id']) for s in c['scenes'] if s.get('autoGame')}
    # A manually created board pinned to a game also counts as its existing scene.
    existing.update(game_key(w['scoreboardLeague'],w['scoreboardGame']) for s in c['scenes'] for w in s['widgets'] if w['type']=='scoreboard' and w.get('scoreboardGame'))
    template=next((w for w in c['widgets'] if w['type']=='scoreboard'),{})
    added=[];live=0;limited=0;stale=[];total=sum(len(s['widgets']) for s in c['scenes'])
    for league in settings['leagues']:
        if league not in updated or now-updated[league]>120:stale.append(league);continue
        for game in scores.get(league,[]):
            if game['state']!='in':continue
            live+=1;key=game_key(league,game['id'])
            if key in existing or key in ignored:continue
            if len(c['scenes'])>=16 or total>=320:limited+=1;continue
            token=hashlib.sha256(key.encode()).hexdigest()[:16]
            if any(s['id']=='live_'+token for s in c['scenes']):limited+=1;continue
            board=widget('scoreboard',0,0,c['width'],c['height'],color='#ffffff')
            board.update(copy.deepcopy(template));board.update(id='score_'+token,type='scoreboard',name=league.upper()+' scoreboard',x=0,y=0,w=c['width'],h=c['height'],locked=False,scoreboardLeague=league,scoreboardTeam='',scoreboardGame=game['id'],scoreboardActions=False,scoreActions={},scoreboardStreaming=False,scoreboardDelay=0,trigger=False,sequence='',target='')
            scene=dict(id='live_'+token,name=(game['away']['abbreviation']+' @ '+game['home']['abbreviation']+' · '+league.upper())[:80],enabled=True,day=True,night=True,duration=settings['duration'],widgets=[board],brightness=c['brightness'],background='#000000',backgroundImage='',backgroundFit='cover',backgroundOpacity=100,autoGame=dict(league=league,id=game['id']))
            c['scenes'].append(scene);existing.add(key);added.append(scene['id']);total+=1
    # No layout writes, ID changes or playback-mode changes on repeated checks.
    return (validate(c) if added else c),dict(added=added,live=live,limited=limited,stale=stale)
