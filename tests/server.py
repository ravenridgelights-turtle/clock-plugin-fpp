"""Local integration fixture: real daemon, documented FPP API mock, and web shell.

Use --php to exercise the actual PHP bridge. Without PHP, the web fixture forwards
the same JSON socket protocol so browser/editor and daemon checks can still run.
This is a development fixture, never installed or started on FPP.
"""
import argparse
import base64
import json
import mimetypes
import os
import re
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from clock.config import LEAGUES
STATE = dict(status=dict(fppd='running', status=0, status_name='idle'),
             model=dict(Name='LED Panels', Type='Channel', StartChannel=1, ChannelCount=24576,
                        width=128, height=64, isActive=0, effectRunning=False), frames=0, commands=[], paths=[])
STATE['sports']={}
CONTROL = ''
CLOCK = None


def shell(body, status=False):
    scripts = ('<script defer src="plugin.php?file=assets/status.js"></script>' if status else '')
    return ('<!DOCTYPE html><html lang="en" data-bs-theme="dark"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<link rel="stylesheet" href="tests/shell.css">'
            '<link rel="stylesheet" href="plugin.php?file=assets/status.css">'+scripts+
            '</head><body><header>FPP 10.5 <span>POCKETSCROLLER · Turtle Clock development fixture</span></header>'
            '<div class="shell-content">'+body+'</div></body></html>').encode()


class Base(BaseHTTPRequestHandler):
    def log_message(self, *_): pass

    def send(self, value, kind='application/json', code=200, headers=None):
        body = value if isinstance(value, bytes) else json.dumps(value).encode()
        self.send_response(code)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(body)))
        for key,val in (headers or {}).items():self.send_header(key,val)
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        return self.rfile.read(int(self.headers.get('Content-Length', 0)))


class FppHandler(Base):
    def do_GET(self):
        path = unquote(urlsplit(self.path).path)
        STATE['paths'].append(['GET', self.path])
        if path == '/api/fppd/status': return self.send(STATE['status'])
        if path == '/api/settings/Latitude': return self.send(dict(value='33.99'))
        if path == '/api/settings/Longitude': return self.send(dict(value='-83.57'))
        if path == '/api/overlays/models': return self.send([STATE['model']])
        if path == '/api/overlays/model/LED Panels': return self.send(STATE['model'])
        if path == '/api/overlays/model/LED Panels/clear': return self.send(dict(Status='OK'))
        if path == '/api/sequence': return self.send(['New Year', 'Test Sequence'])
        if path == '/api/playlists': return self.send(['Christmas Show'])
        # Match FPP's Panels tab. co-other intentionally returns 404 here:
        # a panel-only PocketScroller need not have an Other Outputs file.
        if path in ('/api/channel/output/channelOutputsJSON', '/api/configfile/channeloutputs.json'):
            return self.send(dict(channelOutputs=[dict(type='LEDPanelMatrix', enabled=1, panelWidth=64, panelHeight=32,
                                                        ledPanelsLayout='2x2', startChannel=1, channelCount=24576)]))
        if path.startswith('/espn/'):
            league = next((key for key,value in LEAGUES.items() if path.startswith('/espn/'+value+'/')),'nfl')
            teams = [{'id':'1','displayName':'Atlanta Fixture Team','abbreviation':'ATL'}, {'id':'23','displayName':'Pittsburgh Fixture Team','abbreviation':'PIT'}]
            if path.endswith('/teams'):
                if league=='ncaaf':
                    teams.append(dict(id='59',displayName='Georgia Tech Yellow Jackets',abbreviation='GT'))
                    teams.extend(dict(id=str(i),displayName='Test College '+str(i),abbreviation='C'+str(i)) for i in range(100,175))
                return self.send(dict(sports=[dict(leagues=[dict(teams=[dict(team=t) for t in teams])])]))
            def game(ident,first,second):
                return dict(id=ident,date='2026-12-13T18:00:00Z',status=dict(displayClock='04:20',period=2,type=dict(state='in',shortDetail='Q2 04:20')),competitions=[dict(competitors=[dict(homeAway='away',team=first,score='14'),dict(homeAway='home',team=second,score='21')])])
            games=[game('fixture_'+league,*teams),game('other_'+league,dict(id='3',displayName='Other Away Team',abbreviation='OTH'),dict(id='4',displayName='Other Home Team',abbreviation='NEW'))]
            overrides=STATE['sports'].get(league,{})
            for g in games:
                override=overrides.get(g['id'],{})
                if 'state' in override:g['status']['type'].update(state=override['state'],completed=override['state']=='post',shortDetail='FINAL' if override['state']=='post' else 'Scheduled' if override['state']=='pre' else 'Q2 04:20')
                if 'date' in override:g['date']=override['date']
                for side in g['competitions'][0]['competitors']:
                    if side['homeAway']+'Score' in override:side['score']=str(override[side['homeAway']+'Score'])
                if 'clock' in override:g['status']['displayClock']=override['clock']
            if path.endswith('/summary'):
                ident=parse_qs(urlsplit(self.path).query).get('event',[''])[0];selected=next((g for g in games if g['id']==ident),games[0]);meta=dict(lastPlayWallClock=overrides.get(selected['id'],{}).get('finished',''));return self.send(dict(header=selected,meta=meta,scoringPlays=[]))
            if path.endswith('/schedule'):return self.send(dict(events=[]))
            if '/teams/' in path:return self.send(dict(team=dict(nextEvent=[])))
            return self.send(dict(events=games))
        if path == '/fixture/fpp': return self.send(STATE)
        return self.send(dict(error='Not found: '+path), code=404)

    def do_PUT(self):
        path = unquote(urlsplit(self.path).path)
        STATE['paths'].append(['PUT', self.path])
        raw = self.body()
        if path.endswith('/data'):
            if len(raw) != 128*64*3: return self.send(dict(error='Wrong RGB length'), code=400)
            STATE['frames'] += 1
            STATE['model']['isActive'] = 1
        elif path.endswith('/state'):
            STATE['model']['isActive'] = json.loads(raw)['State']
        return self.send(dict(Status='OK'))

    def do_POST(self):
        body = json.loads(self.body())
        if self.path == '/fixture/sports':
            STATE['sports'].update(body);return self.send(dict(ok=True))
        if self.path == '/fixture/fpp':
            for key in ('status', 'model'):
                if key in body: STATE[key].update(body[key])
            return self.send(STATE)
        if self.path == '/api/command':
            STATE['commands'].append(body)
            STATE['status'].update(status=1, status_name='playing', current_sequence=body['args'][0])
            return self.send('Playlist Starting')
        self.send(dict(error='Not found'), code=404)


class WebHandler(Base):
    def do_GET(self): self.route()
    def do_POST(self): self.route()

    def route(self):
        url = urlsplit(self.path)
        q = {k:v[0] for k,v in parse_qs(url.query).items()}
        core = {'/api/files/Sequences': ['Test Sequence.fseq'], '/api/files/Logs': ['fpp_plugin_manager.log'],
                '/api/settings/mode': dict(mode='remote'), '/api/plugin': ['clock-plugin-fpp']}
        if url.path in core: return self.send(core[url.path])
        if url.path == '/tests/shell.css': return self.send((ROOT/'tests/shell.css').read_bytes(), 'text/css')
        if url.path == '/index.php':
            remote = q.get('mode') == 'remote'
            body = ('<div id="programControl"><div id="remoteModeInfo" style="display:'+('block' if remote else 'none')+'"><div class="statusTable">Remote Status: Idle</div></div>'
                    '<div id="playerModeInfo" style="display:'+('none' if remote else 'block')+'"><div id="playerStatusTop"><div class="playerStatusRow">Player Status: Idle</div></div></div></div>')
            return self.send(shell(body, True), 'text/html')
        if q.get('page') == 'clock-api.php':
            request = json.loads(self.body()) if self.command == 'POST' else dict(action=q.get('action', 'get'))
            try:
                if CLOCK is not None:
                    return self.send(dict(ok=True, data=CLOCK.dispatch(request)))
                with socket.socket(socket.AF_UNIX) as sock:
                    sock.settimeout(20)
                    sock.connect(CONTROL)
                    sock.sendall(json.dumps(request).encode()+b'\n')
                    result = sock.makefile('rb').readline()
                return self.send(result, code=200 if json.loads(result)['ok'] else 400)
            except Exception as e:
                return self.send(dict(ok=False, error=str(e)), code=503)
        if q.get('page') == 'image.php':
            ident = q.get('image', '')
            if not re.fullmatch(r'[a-f0-9]{32}', ident): return self.send(b'', code=404)
            try: return self.send((CLOCK.images.root/(ident+'.png')).read_bytes(), 'image/png')
            except OSError: return self.send(b'', code=404)
        if q.get('page') == 'team-logo.php':
            league,team=q.get('league',''),q.get('team','')
            if league not in ('nfl','ncaaf','nba','nhl','mlb') or not re.fullmatch(r'[0-9]{1,8}',team):return self.send(b'',code=404)
            try:return self.send((CLOCK.data/'team-logos'/(league+'_'+team+'.png')).read_bytes(),'image/png')
            except OSError:return self.send(b'',code=404)
        if q.get('page') == 'font.php':
            from clock.config import FONT_FILES
            font_path=FONT_FILES.get(q.get('font'))
            font=Path(font_path).name if font_path and not q.get('font','').endswith('Crisp') else None
            if font:
                from clock.font_coverage import header
                from clock.render import small_grid_header
                return self.send(Path(font_path).read_bytes(),'font/ttf',headers={
                    'X-Turtle-Glyphs':header(q['font']),'X-Turtle-Small-Grid':small_grid_header(q['font'])})
        if q.get('file') == 'icon.png': return self.send((ROOT/'icon.png').read_bytes(), 'image/png')
        file = q.get('file')
        if file and file.startswith('assets/') and '..' not in file:
            return self.send((ROOT/file).read_bytes(), mimetypes.guess_type(file)[0] or 'application/octet-stream')
        html = (ROOT/'editor.php').read_text()
        html = re.sub(r'<\?php[\s\S]*?\?>', '', html)
        html = html.replace('<?= htmlspecialchars($tcVersion, ENT_QUOTES) ?>', (ROOT/'VERSION').read_text().strip())
        html = html.replace('<?= $tcAsset ?>', 'plugin.php?plugin=clock-plugin-fpp&amp;nopage=1&amp;file=')
        self.send(shell(html), 'text/html')


def main():
    global CONTROL, CLOCK
    parser = argparse.ArgumentParser()
    parser.add_argument('--php', action='store_true')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='turtle-clock-tests-') as tmp:
        root = Path(tmp)
        (root/'logs').mkdir()
        from sports_fixtures import seed_logos
        seed_logos(root/'data/team-logos')
        CONTROL = str(root/'run/control.sock')
        env = dict(os.environ, TURTLE_CLOCK_SOCKET=CONTROL, TURTLE_CLOCK_DATA=str(root/'data'), PYTHONPATH=str(ROOT))
        fpp = ThreadingHTTPServer(('127.0.0.1', 9800), FppHandler)
        threading.Thread(target=fpp.serve_forever, daemon=True).start()
        daemon = None
        clock_thread = None
        if args.php:
            daemon = subprocess.Popen([sys.executable, '-m', 'clock.service', '--data', str(root/'data'),
                                       '--run', str(root/'run'), '--logs', str(root/'logs'), '--fpp-url', 'http://127.0.0.1:9800', '--espn-url', 'http://127.0.0.1:9800/espn'], cwd=ROOT, env=env)
        else:
            # Some hosted development sandboxes prohibit AF_UNIX sockets. Exercise
            # the same Clock loop/dispatcher in-process here; CI uses the real PHP/socket path.
            sys.path.insert(0, str(ROOT))
            from clock.service import Clock
            from clock.fpp import FPP
            from clock.sports import Sports
            CLOCK = Clock(root/'data', root/'run', FPP('http://127.0.0.1:9800'), sports=Sports(root/'data/sports.json', base='http://127.0.0.1:9800/espn'))
            clock_thread = threading.Thread(target=CLOCK.loop, daemon=True)
            clock_thread.start()
        php = None
        web = None
        stopped = threading.Event()
        signal.signal(signal.SIGTERM, lambda *_: stopped.set())
        signal.signal(signal.SIGINT, lambda *_: stopped.set())
        try:
            if args.php:
                php = subprocess.Popen(['php', '-S', '127.0.0.1:9801', 'tests/router.php'], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                web = ThreadingHTTPServer(('127.0.0.1', 9801), WebHandler)
                threading.Thread(target=web.serve_forever, daemon=True).start()
            deadline = time.monotonic()+10
            while args.php and not Path(CONTROL).exists() and time.monotonic()<deadline: time.sleep(.05)
            print('Fixture ready: http://127.0.0.1:9801 · '+('PHP bridge' if args.php else 'Python web fixture'), flush=True)
            stopped.wait()
        finally:
            if daemon:
                daemon.terminate()
                daemon.wait(timeout=8)
            if CLOCK:
                CLOCK.running = False
                clock_thread.join(timeout=8)
            if php: php.terminate(); php.wait(timeout=5)
            if web: web.shutdown()
            fpp.shutdown()


if __name__ == '__main__': main()
