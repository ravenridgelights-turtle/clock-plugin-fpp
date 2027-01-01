"""Drive a real FPP HTTP API and inspect the actual HTTP Virtual Display output from an auto-created FBMatrix channel overlay.

The FPP daemon, Apache, output driver are real, not mocks.
This is intentionally separate from unittest discovery and guarded so it
cannot write to a customer's display or start one of their sequences.
"""
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time
import http.client
import threading

from clock.config import default_config
from clock.fpp import FPP, playback_busy

if os.environ.get('SHELLGLOW_TEST_CONTAINER') != '1' or not Path('/.dockerenv').exists():
    raise SystemExit('Run only inside the isolated CI FPP container.')

W, H = 128, 64
MODEL = 'CI Virtual Matrix'
fpp = FPP()
pixels = {}
stream_error = None
ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz+/"


def wait_for(label, predicate, seconds=35):
    end = time.monotonic() + seconds
    latest = None
    while time.monotonic() < end:
        try:
            latest = predicate()
            if latest:
                print('PASS:', label, flush=True)
                return latest
        except (OSError, ValueError, RuntimeError, AttributeError) as exc:
            latest = str(exc)
        time.sleep(.25)
    raise AssertionError(f'{label} timed out; last={latest!r}')


def stream_pixels():
    # FPP's SSE uses RGB666 and compact base-64 coordinates. HTTPConnection
    # decodes chunk framing, so only actual matrix pixel updates are inspected.
    global stream_error
    try:
        connection = http.client.HTTPConnection('127.0.0.1', 32328, timeout=120)
        connection.request('GET', '/')
        response = connection.getresponse()
        assert response.status == 200
        for line in response:
            if not line.startswith(b'data: '):
                continue
            for group in line[6:].strip().decode().split('|'):
                if ':' not in group:
                    continue
                rgb, locs = group.split(':', 1)
                if len(rgb) != 3:
                    continue
                color = tuple(ALPHABET.index(c) for c in rgb)
                for loc in locs.split(';'):
                    if len(loc) == 4:
                        pixels[loc] = color
    except Exception as exc:
        stream_error = repr(exc)


def color_on_screen(rgb):
    if stream_error:
        raise RuntimeError(stream_error)
    color = tuple(c >> 2 for c in rgb)
    snapshot = pixels.copy()
    return len(snapshot) >= W * H and all(c == color for c in snapshot.values())


def rpc(sockpath, action, **params):
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(12)
        sock.connect(str(sockpath))
        sock.sendall(json.dumps(dict(action=action, **params)).encode() + b'\n')
        res = json.loads(sock.makefile('rb').readline())
        if not res.get('ok'):
            raise RuntimeError(str(res))
        return res['data']


def verify_saved_clock(sock):
    """Exercise real geometry discovery, daemon saves, animation and release per model."""
    from clock.config import widget
    from clock.fpp import geometry

    for width,height in [(64,32),(96,48),(128,32),(256,32),(128,64)]:
        target=MODEL if (width,height)==(W,H) else f'CI {width}x{height}'
        assert geometry(fpp.model(target))==(width,height),target
        top=height*14//64
        line=height*31//64
        band=height*18//64
        options=dict(font='serif',color='#ffff00',textEffect='both',textDepth=2,
                     shadowX=5,shadowY=1,clockShowAmPm=True,
                     textStyles={'ampm':dict(font='pixel',color='#00ff00')})
        face=widget('clock',4,top,width-4,line,**options)
        ticker=widget('ticker',2,height-band,width-4,band,text='TEST 12345   WELCOME  89.3 FM   ',
                      font='sans',textMotion='scrollLeft',motionGap=24,motionSpeed=42,
                      color='#ff0000',textEffect='both',outlineSize=2,shadowX=3)
        c=dict(default_config(),model=target,width=width,height=height,brightness=100,
               animationFPS=10,widgets=[face,ticker])
        rpc(sock,'save',config=c)
        rpc(sock,'start')
        def read():
            picture=pixels.copy()
            colors=set(picture.values())
            if {(63,63,0),(0,63,0),(63,0,0)}<=colors:
                return {k for k,v in picture.items() if v==(63,0,0)}
        first=wait_for(target+' saved clock, period and ticker',read)
        wait_for(target+' scrolling ticker changes pixels',lambda: read() not in (None,first))
        face.update(clockAmPmPosition='free',clockAmPmX=1,clockAmPmY=0)
        face['textStyles']['ampm'].update(color='#00ffff',partWidth=15,partHeight=7)
        c['enabled']=True
        rpc(sock,'save',config=c)
        wait_for(target+' moved and restyled period',lambda: (0,63,63) in pixels.copy().values()
                 and (0,63,0) not in pixels.copy().values())
        face['clockShowAmPm']=False
        rpc(sock,'save',config=c)
        wait_for(target+' disabled period leaves time visible',
                 lambda: (0,63,63) not in pixels.copy().values() and (63,63,0) in pixels.copy().values())
        rpc(sock,'stop')
        wait_for(target+' release',lambda: not fpp.model(target).get('isActive'))


def verify_clock_output():
    """Sample real RGB666 updates after FPP has consumed each independent RGB frame."""
    from collections import Counter
    from clock.config import validate, widget
    from clock.fonts import catalog
    from clock.render import render
    from PIL import Image

    faces=sorted({font for family in catalog() for font in family['styles'].values()})
    positions=('inline','topRight','bottomLeft','free')
    try:
        for index,font in enumerate(faces):
            width,height=((64,32),(96,48),(128,64),(128,32))[index%4]
            position=positions[(index//4)%4]
            show_date=height>=48
            a=widget('clock',2,1,width-4,height*2//3-1,clockShowAmPm=True,
                     clockShowDate=show_date,clockShowWeather=show_date,
                     clockAmPmPosition=position,clockAmPmX=width-17,clockAmPmY=1,
                     font=font,color='#ffff00',textEffect='both',textDepth=1,
                     textStyles={'ampm':dict(color='#00ff00',partWidth=16 if position=='free' else 0,
                                              partHeight=8 if position=='free' else 0),
                                 'date':dict(color='#00ffff'),'weather':dict(color='#ff00ff')})
            b=widget('ticker',2,height*2//3,width-4,height//3,font=font,
                     text='TEST 89.3  ABC  1234567890',color='#ff0000',speed=30,gap=12)
            c=validate(dict(default_config(),width=width,height=height,timezone='UTC',
                            brightness=100,widgets=[a,b]))
            # Native-resolution viewports. No resampling or output configuration changes.
            panel=Image.new('RGB',(W,H))
            stamp=1798560420+(index%2)*43200
            panel.paste(render(c,stamp,{'temp':43},animation_time=width/30),(0,0))
            expected=Counter(tuple(v>>2 for v in px) for px in panel.getdata())
            for rgb in [(63,63,0),(0,63,0),(63,0,0)]+([(0,63,63),(63,0,63)] if show_date else []):
                assert expected[rgb]>0,(font,position,width,rgb,expected)
            wait_for('matrix accepts '+font,lambda: fpp.frame_ready() and fpp.frame(MODEL,panel))
            wait_for(f'{width}x{height} {font} {position} clock and ticker RGB666 counts',
                     lambda: Counter(pixels.copy().values())==expected,8)
    finally:
        fpp.release(MODEL)
    print('PASS: clock and ticker via real FPP for',len(faces),'installed faces',flush=True)


def verify_football_output():
    from collections import Counter
    from clock.config import validate, widget
    from clock.preview import sample_scores
    from clock.render import render
    w=widget('scoreboard',0,0,W,H,scoreboardLayout='adaptive',scoreboardLeague='ncaaf',scoreboardInfo='auto',scoreboardOutdoor=True)
    c=validate(dict(default_config(),brightness=100,widgets=[w]))
    stamp=1797188400
    try:
        for state in ('fieldGoal','kickoff','kickReturn','rush','pass','puntReturn','penalty','playPenalty','interception','touchdown','timeout','gameWeather','cycleWeather','half','likely','unknown','upcoming'):
            if state=='cycleWeather':
                scores=sample_scores(c,dict(state='live'),stamp)
                game=scores['ncaaf'][0]
                game['info'].update(city='Nashville',venue='Nissan Stadium',venueRegion='TN')
                scores['_venue']={w['id']:dict(id=game['id'],state='in',date=game['date'],
                    info=dict(weatherSource='city',tempF=40,weather='CLEAR'))}
            elif state=='upcoming':
                from clock.scoreboard import geometry
                scores=sample_scores(c,dict(state=state),stamp)
                game=scores['ncaaf'][0]
                game['info']['broadcast']='ESPN'
                cells=geometry(c['widgets'][0],W,H,game)['footer']
                assert cells['start'][1]==cells['meta'][1]<cells['matchup'][1]
            else:
                options=dict(state='half',receiver=state) if state in ('likely','unknown') else dict(state=state)
                scores=sample_scores(c,dict(options,board=w['id']),stamp)
            replay=state in ('fieldGoal','kickoff','kickReturn','rush','pass','puntReturn','penalty','playPenalty','interception','touchdown')
            length=scores['_replays'][w['id']]['duration'] if replay else 0
            for age in ([1,2.9,5,length+0.1] if replay else [1,8] if state=='cycleWeather' else [1]):
                frame=render(c,stamp,scores=scores,animation_time=age,scene_duration=10 if state=='cycleWeather' else None)
                if state=='cycleWeather':
                    assert (frame.getpixel((0,48))==(16,45,64))==(age==8)
                expected=Counter(tuple(v>>2 for v in pixel) for pixel in frame.getdata())
                assert bool(expected[(63,31,11)])==(replay and age<length),(state,age)
                wait_for('matrix accepts '+state,lambda: fpp.frame_ready() and fpp.frame(MODEL,frame))
                wait_for(f'{state} at {age}s virtual output',lambda:Counter(pixels.copy().values())==expected,8)
        for angle in (90,-45,37,-158,180):
            x,y,width,height=(13,27,100,9) if angle in (37,-158) else (48,30,32,4)
            strip=widget('line',x,y,width,height,widgetAngle=angle,color='#00ff00')
            label=widget('text',2,3,28,12,layerFlipX=True,widgetAngle=15,color='#ff0000',text='FPP')
            layout=validate(dict(default_config(),brightness=100,widgets=[strip,label]))
            frame=render(layout,stamp)
            if angle==90:assert frame.getchannel('G').getbbox()==(62,16,66,48)
            expected=Counter(tuple(v>>2 for v in pixel) for pixel in frame.getdata())
            assert expected[(63,0,0)] and expected[(0,63,0)]
            wait_for('matrix accepts rotated widget',lambda: fpp.frame_ready() and fpp.frame(MODEL,frame))
            wait_for(f'rotation {angle} and mirrored text',lambda:Counter(pixels.copy().values())==expected,8)
    finally:
        fpp.release(MODEL)
    print('PASS: real FPP field goal, touchback, return, rush, pass, punt, penalty, interception, touchdown, timeout, weather, halftime, upcoming, mirrors and whole-widget rotation',flush=True)


def main():
    wait_for('FPP idle API ready', lambda: not playback_busy(fpp.status()), 60)
    threading.Thread(target=stream_pixels, daemon=True).start()
    found = fpp.discover()
    model = next(m for m in found['models'] if m['name'] == MODEL)
    assert model['available'] and model['kind'] == 'virtual', found
    assert (model['width'], model['height']) == (W, H), found
    print('PASS: actual FPP auto-created virtual matrix discovery and dimensions', flush=True)
    fb = next(m for m in found['models'] if m['name'] == 'CI Framebuffer')
    assert fb['available'] and fb['kind'] == 'framebuffer'
    assert (fb['width'], fb['height']) == (W,H)
    print('PASS: live FPP framebuffer model discovery and dimensions (no physical framebuffer in Docker)', flush=True)

    with tempfile.TemporaryDirectory(prefix='shellglow-ci-') as tmp:
        root = Path(tmp)
        data, run, logs = (root / x for x in ('data','run','logs'))
        for folder in (data, run, logs):
            folder.mkdir(mode=0o750)
        # Same production daemon and IPC protocol as installed on a controller.
        # Docker has no systemd. The separate installation test exercises it.
        proc = subprocess.Popen(['/usr/bin/python3','-m','clock.service',
                                 '--data',str(data),'--run',str(run),
                                 '--logs',str(logs)])
        sock = run / 'control.sock'
        try:
            wait_for('ShellGlow daemon control socket', sock.exists)
            c = default_config()
            c.update(model=MODEL,width=W,height=H,brightness=100,
                     background='#ff0000',widgets=[],returnDelay=1,
                     animationFPS=10)
            rpc(sock,'save',config=c)
            rpc(sock,'start')
            wait_for('ShellGlow red pixels visibly rendered by FPP HTTP Virtual Display',
                     lambda: color_on_screen((255,0,0)))
            c['background'] = '#00ff00'
            c['enabled'] = True
            rpc(sock,'save',config=c)
            wait_for('updated ShellGlow scene visibly rendered green',
                     lambda: color_on_screen((0,255,0)))
            # Run a known eight-second sequence on the disposable player.
            fpp.request('/api/sequence/shellglow-ci-blue.fseq/start/0',{},'POST')
            wait_for('show starts in real FPP',lambda: playback_busy(fpp.status()),6)
            wait_for('ShellGlow releases its overlay during the sequence',
                     lambda: rpc(sock,'status')['status']['state']=='paused'
                     and not fpp.model(MODEL).get('isActive'), 5)
            wait_for('actual FPP sequence displays blue without overlay',
                     lambda: color_on_screen((0,0,255)), 5)
            wait_for('test sequence finishes', lambda: not playback_busy(fpp.status()), 20)
            wait_for('ShellGlow resumes the green display after idle delay',
                     lambda: color_on_screen((0,255,0)))
            rpc(sock,'stop')
            wait_for('ShellGlow releases its model when stopped',
                     lambda: not fpp.model(MODEL).get('isActive'))
            verify_clock_output()
            verify_football_output()
            verify_saved_clock(sock)
            print('PASS: real FPP virtual output, saved layout update, sequence priority and return',flush=True)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=12)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            log = logs / 'plugin-clock-plugin-fpp.log'
            if log.exists():
                print(log.read_text()[-12000:])
            print('Virtual Display pixels observed:', len(pixels), 'stream error:', stream_error)


if __name__ == '__main__':
    main()
