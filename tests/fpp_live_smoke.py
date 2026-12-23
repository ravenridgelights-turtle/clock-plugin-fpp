"""Drive a real FPP HTTP API and inspect the actual X11 matrix output.

The FPP daemon, Apache, output driver and X server are real, not mocks.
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
import urllib.request

from PIL import Image
from Xlib import X, display
from clock.config import default_config
from clock.fpp import FPP, playback_busy

if os.environ.get('SHELLGLOW_TEST_CONTAINER') != '1' or not Path('/.dockerenv').exists():
    raise SystemExit('Run only inside the isolated CI FPP container.')

W, H = 128, 64
MODEL = 'CI Matrix'
TITLE = 'ShellGlow CI Matrix'
fpp = FPP()
xserver = None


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


def window():
    for win in xserver.screen().root.query_tree().children:
        if win.get_wm_name() == TITLE:
            return win


def screenshot():
    win = window()
    if win is None:
        return None
    img = win.get_image(0, 0, W * 2, H * 2, X.ZPixmap, 0xffffffff)
    return Image.frombytes('RGB', (W * 2, H * 2), img.data, 'raw', 'BGRX')


def color_on_screen(rgb):
    img = screenshot()
    return img is not None and all(img.getpixel((x,y)) == rgb
                                  for x,y in ((8,8),(128,64),(246,118)))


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
    wait_for('FPP idle API ready', lambda: not playback_busy(fpp.status()), 60)
    xserver = display.Display(os.environ['DISPLAY'])
    wait_for('real X11 virtual display window exists', window)
    found = fpp.discover()
    model = next(m for m in found['models'] if m['name'] == MODEL)
    assert model['available'] and model['kind'] == 'virtual', found
    assert (model['width'], model['height']) == (W, H), found
    print('PASS: actual FPP virtual matrix discovery and dimensions', flush=True)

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
            wait_for('ShellGlow red pixels visibly rendered by FPP X11 output',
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
            img = screenshot()
            if img is not None:
                img.save('/tmp/shellglow-last-output.png')


if __name__ == '__main__':
    main()
