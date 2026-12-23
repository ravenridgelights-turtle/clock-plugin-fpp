"""Drive a real FPP HTTP API and inspect the actual HTTP Virtual Display output.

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

from PIL import Image
from Xlib import X, display
from clock.config import default_config
from clock.fpp import FPP, playback_busy

if os.environ.get('SHELLGLOW_TEST_CONTAINER') != '1' or not Path('/.dockerenv').exists():
    raise SystemExit('Run only inside the isolated CI FPP container.')

W, H = 128, 64
MODEL = 'CI Virtual Matrix'
xserver = None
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


def framebuffer_color(rgb):
    for win in xserver.screen().root.query_tree().children:
        if win.get_wm_name() == 'CI Framebuffer':
            img = win.get_image(0, 0, W, H, X.ZPixmap, 0xffffffff)
            image = Image.frombytes('RGB', (W,H), img.data, 'raw', 'BGRX')
            return image.getextrema() == tuple((c,c) for c in rgb)
    return False


def color_on_screen(rgb):
    if stream_error:
        raise RuntimeError(stream_error)
    color = tuple(c >> 2 for c in rgb)
    snapshot = pixels.copy()
    return len(snapshot) >= W * H and all(c == color for c in snapshot.values()) and framebuffer_color(rgb)


def rpc(sockpath, action, **params):
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(12)
        sock.connect(str(sockpath))
        sock.sendall(json.dumps(dict(action=action, **params)).encode() + b'\n')
        res = json.loads(sock.makefile('rb').readline())
        if not res.get('ok'):
            raise RuntimeError(str(res))
        return res['data']


def main():
    global xserver
    xserver = display.Display(os.environ['DISPLAY'])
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
    print('PASS: live FPP framebuffer overlay discovery and dimensions', flush=True)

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
            wait_for('ShellGlow red pixels visibly rendered by FPP HTTP Virtual Display and X11 framebuffer',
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
