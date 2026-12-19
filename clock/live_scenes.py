"""Manage selected leagues' game scenes and retire confirmed 24-hour finals."""
import copy
import hashlib
from datetime import datetime
from .config import SCENE_FIELDS,validate,widget,zone
from .sports import game_time


def game_key(league,ident):return league+':'+ident


def finish_time(scene,finals):
    auto=scene.get('autoGame',{});return finals.get(game_key(auto.get('league',''),auto.get('id','')),auto.get('finalAt',0))


def expire(config,finals,now,withdrawn=(),*,shared=False):
    # Background reconciliation only edits scene metadata. Copies for the
    # editor remain independent. Changed layouts are validated before use.
    if shared:
        scenes=[dict(s,autoGame=dict(s['autoGame'])) if s.get('autoGame') else s for s in config['scenes']]
        c=dict(config,scenes=scenes,liveScenes=dict(config['liveScenes']))
    else:c=copy.deepcopy(config)
    removed=[];changed=False;kept=[];leagues=set(c['liveScenes']['leagues'])
    for scene in c['scenes']:
        auto=scene.get('autoGame')
        if not auto:kept.append(scene);continue
        # User-added widgets or a switch to a permanent team board makes it a user scene.
        widgets=scene['widgets']
        managed=len(widgets)==1 and widgets[0]['type']=='scoreboard' and widgets[0].get('scoreboardLeague')==auto['league'] and widgets[0].get('scoreboardGame')==auto['id']
        if not managed:scene.pop('autoGame');changed=True;kept.append(scene);continue
        if auto['league'] not in leagues or game_key(auto['league'],auto['id']) in withdrawn:
            removed.append(scene['id']);changed=True;continue
        final=finish_time(scene,finals)
        if final and auto.get('finalAt')!=final:auto['finalAt']=final;changed=True
        delay=widgets[0].get('scoreboardDelay',0) if widgets[0].get('scoreboardStreaming') else 0
        if final and now>=final+delay+86400:removed.append(scene['id']);changed=True
        else:kept.append(scene)
    if not changed:return c,dict(removed=[],changed=False)
    if not kept:
        kept=[dict(id='scene_live_waiting',name='Clock · waiting for games',enabled=True,duration=15,day=True,night=True,widgets=[widget('clock',0,0,c['width'],c['height'],id='waiting_clock',font='sevenSolid',color='#ffffff')],brightness=c['brightness'],background='#000000',backgroundImage='',backgroundFit='cover',backgroundOpacity=100)]
    c['scenes']=kept
    ids={s['id'] for s in kept}
    if c['selectedScene'] not in ids:c['selectedScene']=next((s['id'] for s in kept if s['enabled']),kept[0]['id'])
    if c['singleScene'] not in ids:c['singleScene']=c['selectedScene']
    selected=next(s for s in kept if s['id']==c['selectedScene'])
    for key in SCENE_FIELDS:c[key]=selected[key]
    return validate(c),dict(removed=removed,changed=True)


def withdrawals(config,scores,updated,now):
    tz=zone(config['timezone']);today=datetime.fromtimestamp(now,tz).date()
    # An absent game or stale response is not evidence of cancellation.
    withdrawn=set()
    for league in config['liveScenes']['leagues']:
        for game in scores.get(league,[]):
            seen=game.get('observedAt',updated.get(league,0))
            if not 0<=now-seen<=120:continue
            rescheduled=game['state']=='pre' and datetime.fromtimestamp(game_time(game),tz).date()>today
            if game.get('withdrawn') or rescheduled:withdrawn.add(game_key(league,game['id']))
    return withdrawn


def create(config,scores,updated,now,finals=None,allow_create=True,restore_leagues=(),*,shared=False):
    tz=zone(config['timezone']);today=datetime.fromtimestamp(now,tz).date()
    withdrawn=withdrawals(config,scores,updated,now)
    c,cleanup=expire(config,finals or {},now,withdrawn,shared=shared);settings=c['liveScenes'];ignored=set(settings['ignored'])
    existing={game_key(s['autoGame']['league'],s['autoGame']['id']) for s in c['scenes'] if s.get('autoGame')}
    existing.update(game_key(w['scoreboardLeague'],w['scoreboardGame']) for s in c['scenes'] for w in s['widgets'] if w['type']=='scoreboard' and w.get('scoreboardGame'))
    template=next((w for w in c['widgets'] if w['type']=='scoreboard'),{})
    added=[];live=0;scheduled=0;limited=0;stale=[];restored=0;total=sum(len(s['widgets']) for s in c['scenes']);automatic=sum(bool(s.get('autoGame')) for s in c['scenes'])
    if allow_create:
        for league in settings['leagues']:
            if league not in updated or now-updated[league]>120:stale.append(league);continue
            for game in scores.get(league,[]):
                if game.get('withdrawn'):continue
                day=datetime.fromtimestamp(game_time(game),tz).date()
                if game['state']=='in':live+=1
                elif game['state']=='pre' and day==today:scheduled+=1
                else:continue
                key=game_key(league,game['id'])
                if league in restore_leagues and key in ignored:ignored.remove(key);restored+=1
                if key in existing or key in ignored:continue
                if automatic>=64 or len(c['scenes'])>=80 or total>=320:limited+=1;continue
                token=hashlib.sha256(key.encode()).hexdigest()[:16]
                if any(s['id']=='live_'+token for s in c['scenes']):limited+=1;continue
                board=widget('scoreboard',0,0,c['width'],c['height'],color='#ffffff',scoreboardLayout='adaptive')
                board.update(copy.deepcopy(template));board.update(id='score_'+token,type='scoreboard',name=league.upper()+' scoreboard',x=0,y=0,w=c['width'],h=c['height'],locked=False,hidden=False,scoreboardLeague=league,scoreboardTeam='',scoreboardGame=game['id'],scoreboardActions=False,scoreActions={},scoreboardStreaming=False,scoreboardDelay=0,trigger=False,sequence='',target='')
                scene=dict(id='live_'+token,name=(game['away']['abbreviation']+' @ '+game['home']['abbreviation']+' · '+league.upper())[:80],enabled=True,day=True,night=True,duration=settings['duration'],widgets=[board],brightness=c['brightness'],background='#000000',backgroundImage='',backgroundFit='cover',backgroundOpacity=100,autoGame=dict(league=league,id=game['id']))
                c['scenes'].append(scene);existing.add(key);added.append(scene['id']);total+=1;automatic+=1
    if restored:c['liveScenes']['ignored']=[key for key in settings['ignored'] if key in ignored]
    return (validate(c) if added or restored else c),dict(added=added,removed=cleanup['removed'],withdrawn=sorted(withdrawn),changed=bool(added or restored) or cleanup['changed'],restored=restored,live=live,scheduled=scheduled,limited=limited,stale=stale)
