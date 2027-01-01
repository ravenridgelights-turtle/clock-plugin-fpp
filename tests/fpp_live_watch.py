"""Opt-in football feed and virtual panel test for a disposable FPP container."""
from collections import Counter, deque
from pathlib import Path
import json
import math
import os
import resource
import tempfile
import threading
import time

from clock.config import default_config, widget
from clock.fpp import FPP, playback_busy
from clock.service import Clock
from clock.sports import games_from, Sports, scoreboard_game


def football_layout(model):
    # Empty team selections mean "All". Let production discovery create game
    # scenes, so a missing event is observable instead of hard-coding scores.
    ticker=widget('ticker',0,0,128,12,id='both',source='espn',includeLive=True,
                  leagues=['nfl','ncaaf'],teams={'nfl':[],'ncaaf':[]},
                  sportsLogos=True,speed=30,color='#ffffff')
    clock=widget('clock',0,14,128,49,seconds=True,font='seven')
    return dict(default_config(),enabled=True,model=model,width=128,height=64,brightness=100,
                timezone='America/New_York',playMode='cycle',animationFPS=20,widgets=[ticker,clock],
                liveScenes=dict(enabled=True,leagues=['nfl','ncaaf'],duration=10))


def signature(g):
    return (g['away']['abbreviation'],g['away']['score'],g['home']['abbreviation'],g['home']['score'],
            g['period'],g['clock'],g.get('lastPlayId',''))


def timing(ms):
    values=sorted(ms)
    return dict(count=len(values),p95=round(values[math.ceil(.95*len(values))-1],1),max=round(values[-1],1)) if values else {}


def watch(root,player,model,feed,check_panel,seconds):
    t0=time.monotonic()
    def elapsed():return round(time.monotonic()-t0,2)
    def log(what,*data):print(elapsed(),what,*data,flush=True)
    polls={'nfl':[],'ncaaf':[]}
    reported={};errors=[]
    def fetch(league,path):
        start=elapsed()
        try:
            response=feed(league,path)
        except Exception as exc:
            errors.append((league,path.split('?')[0],type(exc).__name__))
            log('fetch error',errors[-1])
            raise
        if path=='scoreboard':
            active=[g for g in games_from(response,league) if g['state']=='in']
            polls[league].append(start)
            for g in active:reported[g['id']]=signature(g)
            log('ESPN',league,'request_s',round(elapsed()-start,2),[signature(g) for g in active])
        return response
    sports=Sports(root/'data'/'sports.json',fetch=fetch)
    c=Clock(root/'data',root/'run',player,sports=sports)
    frame=player.frame
    recent=deque(maxlen=10)
    accepted=Counter()
    def capture(name,image):
        sent=frame(name,image)
        if sent:
            view=c.active_config or c.config
            key=next((w['scoreboardGame'] for w in view['widgets'] if w['type']=='scoreboard'),'ticker')
            accepted[key]+=1
            recent.append((key,elapsed(),image.copy()))
        return sent
    player.frame=capture
    c.configure(football_layout(model),snapshot=False)
    worker=threading.Thread(target=c.loop,daemon=True)
    worker.start()
    api=[];editor=[];stale=Counter();confirmed=Counter();mismatches=0
    worst_age={};last_report=-10;seen={};rows=0
    try:
        while elapsed()<seconds:
            started=time.monotonic()
            try:
                player.status()
                api.append((time.monotonic()-started)*1000)
            except Exception as exc:
                errors.append(('FPP','status',type(exc).__name__))
            now=time.time()
            check=time.monotonic()
            data=c.dispatch(dict(action='live',knownAuto=[s['id'] for s in c.config['scenes'] if s.get('autoGame')]))
            json.dumps(data,separators=(',',':'))
            editor.append((time.monotonic()-check)*1000)
            rows+=1
            for league,stamp in data['sportsUpdated'].items():
                worst_age[league]=max(worst_age.get(league,0),round(now-stamp,1))
            games={g['id']:g for league in polls for g in data['sports'].get(league,[]) if g['state']=='in'}
            for ident,g in games.items():
                if g.get('stale'):stale[ident]+=1
                if seen.get(ident)!=signature(g):
                    seen[ident]=signature(g)
                    log('player',ident,seen[ident])
            if recent:
                shots=list(reversed(recent))
                match=check_panel(shots)
                if match:confirmed[match]+=1
                else:mismatches+=1
            if elapsed()-last_report>=10:
                last_report=elapsed()
                perf=data['performance']
                log('panel',data['scene'].get('name'),data['status']['state'],dict(accepted),
                    'confirmed',dict(confirmed),'RSS_KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    'fps',perf.get('outputFPS'),'transport',perf.get('transport'),'age_max',worst_age,
                    'last_error',data['status'].get('error','')[:100])
            time.sleep(max(.01,1-(time.monotonic()-started)))
    finally:
        c.running=False;c.wake.set();worker.join(6)
    log('result',json.dumps(dict(polls=polls,active=list(reported),stale=stale,api_ms=timing(api),
        editor_ms=timing(editor),samples=rows,confirmed=confirmed,unmatched=mismatches,
        max_age=worst_age,frames=accepted,errors=errors,final=seen),sort_keys=True))
    return polls,reported,confirmed,stale


def main():
    if os.environ.get('SHELLGLOW_TEST_CONTAINER')!='1' or not Path('/.dockerenv').exists():
        raise SystemExit('Disposable FPP container only.')
    import fpp_live_smoke as virtual
    from clock.sports import get_json
    player=FPP()
    virtual.wait_for('FPP ready',lambda:not playback_busy(player.status()),60)
    threading.Thread(target=virtual.stream_pixels,daemon=True).start()
    def check_panel(shots):
        # Compare the RGB666 colors in the real HTTP Virtual Display to
        # recent accepted frames, allowing for the 25 ms output interval.
        observed=Counter(virtual.pixels.copy().values())
        for key,stamp,img in shots:
            expected=Counter()
            for n,rgb in img.getcolors(8192):expected[tuple(x>>2 for x in rgb)]+=n
            if expected==observed and len(observed)>1:return key
    def fetch(league,path):
        return get_json('https://site.api.espn.com/apis/site/v2/sports',league,path)
    with tempfile.TemporaryDirectory() as folder:
        polls,reported,confirmed,stale=watch(Path(folder),player,virtual.MODEL,fetch,check_panel,190)
        print('RGB666 pixels',len(virtual.pixels),'stream error',virtual.stream_error,flush=True)
        assert all(polls.values()),'ESPN scoreboards missing'
        assert confirmed,'No matching FPP virtual display frames'
        assert not stale,'Live game became stale'
        if not reported:print('No live games in ESPN responses. Score changes unverified.')


if __name__=='__main__':main()
