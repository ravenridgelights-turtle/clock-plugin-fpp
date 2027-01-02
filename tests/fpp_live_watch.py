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
from clock.sports import games_from, Sports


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
    worst_age={};last_report=-10;seen={};rows=0;lost_id=0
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
                if ident in reported and reported[ident][-1] and not g.get('lastPlayId'):
                    lost_id+=1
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
        max_age=worst_age,frames=accepted,errors=errors,final=seen,lost_id=lost_id),sort_keys=True))
    return polls,reported,confirmed,stale,lost_id


def recorded_feed():
    # Score, clock and play ID transitions observed in the Dec 31 live run.
    # Produce intentionally sparse summaries to exercise the quarter boundary.
    from test_sports import game,wire
    counts=Counter()
    def fetch(league,path):
        if path=='scoreboard':counts[league]+=1
        n=counts[league]
        if league=='nfl':
            ident,a,h,score='401873156','BAL','CIN',(24,23)
            timer,play=('15:00','3069') if n<=7 else ('15:00','3089') if n<=11 else ('14:16','3114')
        else:
            ident,a,h,score='401874431','BAY','MIZ',(22,31)
            timer,play=('7:30','619') if n==1 else ('7:29','623')
        g=game(ident,away=score[0],home=score[1],date='2027-01-01T01:15:00Z')
        for side,abbr in [('away',a),('home',h)]:
            g[side].update(abbreviation=abbr,name=abbr)
        g.update(period=4,clock=timer,detail=timer+' - 4th')
        event=wire(g)
        if path!='scoreboard':return dict(header=event)
        event['competitions'][0]['situation']=dict(lastPlay=dict(id=ident+play))
        return dict(events=[event])
    return fetch


def main():
    if os.environ.get('SHELLGLOW_TEST_CONTAINER')!='1' or not Path('/.dockerenv').exists():
        raise SystemExit('Disposable FPP container only.')
    import fpp_live_smoke as virtual
    from clock.sports import get_json
    from PIL import Image
    player=FPP()
    virtual.wait_for('FPP ready',lambda:not playback_busy(player.status()),60)
    threading.Thread(target=virtual.stream_pixels,daemon=True).start()
    # The virtual display streams only changes. Light every channel first
    # and learn the location of every pixel from its unique six-bit color.
    colors=[(4*(i//4096+1),4*(i//64%64),4*(i%64)) for i in range(8192)]
    pattern=Image.new('RGB',(128,64));pattern.putdata(colors)
    def calibrate():
        if player.frame_ready():player.frame(virtual.MODEL,pattern)
        mapping={v:k for k,v in virtual.pixels.copy().items()}
        if len(mapping)!=8192:return
        return [mapping[tuple(x>>2 for x in rgb)] for rgb in colors]
    try:
        locations=virtual.wait_for('8192 panel pixel locations calibrated',calibrate,18)
    finally:
        player.release(virtual.MODEL)
    table=bytes(i>>2 for i in range(256))
    def check_panel(shots):
        pixels=virtual.pixels.copy()
        observed=bytes(channel for loc in locations for channel in pixels[loc])
        for key,stamp,img in shots:
            if img.tobytes().translate(table)==observed:return key
    def fetch(league,path):
        return get_json('https://site.api.espn.com/apis/site/v2/sports',league,path)
    replay=os.getenv('FOOTBALL_SOURCE')=='replay'
    if replay:
        fetch=recorded_feed()
        print('REPLAY of recorded game states, no live source',flush=True)
    else:
        # Inspect stoppages in the archived ESPN drives. No player or
        # play descriptions are saved, only IDs, clock and wall-clock times.
        for league,ident,ids in [('nfl','401873156',('3069','3089','3114')),('ncaaf','401874431',('619','623'))]:
            try:
                drives=fetch(league,'summary?event='+ident).get('drives',{})
                plays=[p for d in drives.get('previous',[])+[drives.get('current') or {}] for p in d.get('plays',[])]
                for ix,p in enumerate(plays):
                    if str(p.get('id')) in {ident+i for i in ids}:
                        print('Archived drive',league,[(row.get('id'),row.get('type',{}).get('text'),row.get('clock',{}).get('displayValue'),row.get('wallclock')) for row in plays[ix:ix+2]],flush=True)
            except Exception as exc:print('Archive unavailable',type(exc).__name__,flush=True)
    with tempfile.TemporaryDirectory() as folder:
        polls,reported,confirmed,stale,lost=watch(Path(folder),player,virtual.MODEL,fetch,check_panel,190)
        print('RGB666 pixels',len(virtual.pixels),'stream error',virtual.stream_error,flush=True)
        assert all(polls.values()),'ESPN scoreboards missing'
        assert sum(confirmed.values())>=170,'Too few matching FPP frames'
        assert not stale,'Live game became stale'
        if replay:
            assert not lost,'Game ID disappeared after a sparse summary'
            assert all(confirmed[key]>20 for key in ('401873156','401874431')),'Missing football panel frames'
        if not reported:print('No live games in ESPN responses. Score changes unverified.')


if __name__=='__main__':main()
