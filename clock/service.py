"""One daemon per player. The web editor is never needed to keep a clock running."""
import base64
import copy
import fcntl
import io
import json
import logging
import logging.handlers
import os
import signal
import socketserver
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from .config import (atomic_json, default_config, event_signature, read_json,
                     system_zone, target_date, validate)
from .fpp import FPP, geometry, playback_busy
from .render import render
from . import weather as weather_api


class Clock:
    def __init__(self, data, run, fpp=None, now=time.time):
        self.data, self.run, self.fpp, self.now = Path(data), Path(run), fpp or FPP(), now
        self.data.mkdir(parents=True, exist_ok=True)
        self.run.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.config = validate(read_json(self.data/'layout.json', default_config()))
        self.events = read_json(self.data/'events.json', {})
        # This lease lives only in /run, survives a service crash/restart, and never a reboot.
        self.owned = read_json(self.run/'owner.json', {}).get('model', '')
        self.weather = read_json(self.data/'weather.json', {})
        self.weather_busy = False
        self.next_weather = 0
        self.weather_generation = 0
        self.hold_until = 0
        self.trigger_waiting = False
        self.last_tick = self.now()
        self.state = dict(state='stopped', message='Clock is off.', model=self.config['model'],
                          frames=0, updated=self.now(), error='', weatherError='')
        self.running = True
        self.last_error = ''
        self.frame_key = None
        self.frame_cache = None
        self.model_cache = None
        self.model_checked = 0

    def snapshot(self):
        with self.lock:
            weather = self.current_weather()
            return dict(config=copy.deepcopy(self.config), status=copy.deepcopy(self.state),
                        weather=copy.deepcopy(weather), events=copy.deepcopy(self.events),
                        serverTime=self.now(), systemTimezone=system_zone(), version='1.0.0')

    def current_weather(self):
        if self.weather.get('settings') != self.config['weather']:
            return {}
        if self.now() - self.weather.get('fetchedAt', 0) > 3600:
            return {}
        return self.weather.get('value', {})

    def save_events(self):
        atomic_json(self.data/'events.json', self.events)

    def configure(self, raw):
        candidate = validate(raw)
        with self.lock:
            events = copy.deepcopy(self.events)
            for w in candidate['widgets']:
                if not w['trigger']:
                    events.pop(w['id'], None)
                    continue
                signature = event_signature(w)
                if events.get(w['id'], {}).get('signature') != signature:
                    if target_date(w['target'], candidate['timezone']).timestamp() <= self.now():
                        raise ValueError('Choose a future date before arming a new countdown sequence.')
                    events[w['id']] = dict(signature=signature, state='armed', message='Waiting for target date.')
            events = {k: v for k, v in events.items() if any(w['id'] == k for w in candidate['widgets'])}
            # Save consumed/armed records before the layout, so an interrupted save cannot replay a consumed event.
            atomic_json(self.data/'events.json', events)
            atomic_json(self.data/'layout.json', candidate)
            if self.config['weather'] != candidate['weather']:
                self.weather_generation += 1
                self.next_weather = 0
            self.events, self.config = events, candidate
            self.frame_key = None
            self.model_cache = None
            self.last_tick = self.now()
        return self.snapshot()

    def enabled(self, value):
        with self.lock:
            if value and not self.config['model']:
                raise ValueError('Choose an overlay model and save the layout first.')
            self.config['enabled'] = value
            self.last_tick = self.now()
            atomic_json(self.data/'layout.json', self.config)
            if not value:
                self.release_owned()
                self.set_state('stopped', 'Clock is off. Countdown triggers are paused.')
        return self.snapshot()

    def release_owned(self):
        name = self.owned
        if not name:
            return
        # Never clear an effect that another plugin has started since we acquired the model.
        live = self.fpp.model(name)
        if live and not live.get('effectRunning'):
            self.fpp.release(name)
        self.owned = ''
        atomic_json(self.run/'owner.json', {})

    def set_state(self, state, message, error=''):
        self.state.update(state=state, message=message, error=error, model=self.config['model'], updated=self.now())

    def process_events(self, now, busy):
        changed = False
        for w in self.config['widgets']:
            record = self.events.get(w['id'], {})
            if not w['trigger'] or record.get('state') != 'armed' or record.get('signature') != event_signature(w):
                continue
            target = target_date(w['target'], self.config['timezone']).timestamp()
            if now < target:
                continue
            record['at'] = now
            if target <= self.last_tick or now-target > 30:
                record.update(state='missed', message='Target passed while stopped or unavailable; no playback was started.')
                changed = True
                continue
            if busy and w['busyPolicy'] == 'skip':
                record.update(state='skipped', message='FPP was busy at the target time; current playback was preserved.')
                changed = True
                continue
            # Claim on durable storage BEFORE submitting the command. Never retry an uncertain response.
            record.update(state='attempted', message='Playback command submitted; automatic retry is disabled.')
            self.save_events()
            try:
                self.release_owned()
                self.hold_until = now + 3
                self.trigger_waiting = True
                result = self.fpp.play(w)
                record.update(state='fired', message='FPP accepted the playback command.', result=str(result)[:240])
                logging.info('Countdown %s: playback command accepted', w['id'])
                busy = True
            except Exception as e:
                record.update(state='error', message='Playback outcome could not be confirmed: ' + str(e)[:180])
                logging.warning('Countdown %s: %s', w['id'], record['message'])
            self.save_events()
        if changed:
            self.save_events()

    def refresh_weather(self, force=False):
        with self.lock:
            if self.weather_busy or not self.config['weather']['enabled']:
                return
            if not force and (not self.config['enabled'] or self.now() < self.next_weather):
                return
            settings, generation = copy.deepcopy(self.config['weather']), self.weather_generation
            self.weather_busy = True
            self.next_weather = self.now() + 600

        def work():
            try:
                value = weather_api.fetch(settings)
                with self.lock:
                    if generation == self.weather_generation:
                        self.weather = dict(settings=settings, fetchedAt=self.now(), value=value)
                        atomic_json(self.data/'weather.json', self.weather)
                        self.state['weatherError'] = ''
            except Exception as e:
                with self.lock:
                    self.next_weather = self.now()+120
                    self.state['weatherError'] = 'Weather update unavailable. Last good data expires after one hour.'
                logging.warning('Weather update unavailable: %s', type(e).__name__)
            finally:
                with self.lock:
                    self.weather_busy = False
        threading.Thread(target=work, name='clock-weather', daemon=True).start()

    def tick(self):
        now = self.now()
        with self.lock:
            if not self.config['enabled']:
                if self.owned:
                    self.release_owned()
                self.last_tick = now
                self.set_state('stopped', 'Clock is off. Countdown triggers are paused.')
                return
            try:
                status = self.fpp.status()
            except Exception:
                self.release_owned()
                raise
            busy = playback_busy(status)
            self.process_events(now, busy)
            self.last_tick = now
            if self.trigger_waiting and not busy and now >= self.hold_until:
                self.trigger_waiting = False
            if (busy and (self.config['pauseDuringPlayback'] or self.trigger_waiting)) or now < self.hold_until:
                self.release_owned()
                self.set_state('paused', 'FPP is playing or testing. The clock will return when idle.')
                return
            name = self.config['model']
            if self.owned and self.owned != name:
                self.release_owned()
            if self.model_cache is None or now-self.model_checked >= 2 or self.model_cache.get('Name') != name:
                self.model_cache = self.fpp.model(name)
                self.model_checked = now
            model = self.model_cache
            if model is None:
                raise RuntimeError('Overlay model not found. Enable auto-created overlay models in FPP, then refresh the editor.')
            if geometry(model) != (self.config['width'], self.config['height']):
                self.release_owned()
                raise RuntimeError('Panel size changed. Refresh panel detection and save the resized layout.')
            if model.get('effectRunning') or (model.get('isActive', 0) and self.owned != name):
                self.owned = ''
                atomic_json(self.run/'owner.json', {})
                self.set_state('waiting', 'Another overlay owns this model. Stop it to display the clock.')
                return
            fast = any((w['type'] == 'countdown' and w['target'] and target_date(w['target'], self.config['timezone']).timestamp() > now)
                       or (w['type'] == 'clock' and w.get('seconds')) for w in self.config['widgets'])
            key = (int(now) if fast else int(now)//60, json.dumps(self.current_weather(), sort_keys=True))
            changed = self.frame_key != key
            if changed:
                frame = render(self.config, now, self.current_weather())
                changed = self.frame_cache is None or frame.tobytes() != self.frame_cache.tobytes()
                self.frame_cache, self.frame_key = frame, key
            if changed or self.owned != name or not model.get('isActive'):
                self.fpp.frame(name, self.frame_cache)
                self.model_cache = dict(model, isActive=1)
                self.state['frames'] += 1
            if self.owned != name:
                self.owned = name
                atomic_json(self.run/'owner.json', dict(model=name))
            self.set_state('running', 'Clock is displaying on ' + name + '.')

    def loop(self):
        logging.info('Clock service started')
        try:
            while self.running:
                start = time.monotonic()
                try:
                    self.tick()
                    self.last_error = ''
                except Exception as e:
                    with self.lock:
                        self.set_state('error', 'Clock is waiting for FPP.', str(e)[:300])
                    if str(e) != self.last_error:
                        logging.warning('Clock: %s', e)
                        self.last_error = str(e)
                self.refresh_weather()
                # Use monotonic pacing; wall clock corrections never cause a busy loop.
                delay = max(.05, 1-(time.monotonic()-start))
                deadline = time.monotonic()+delay
                while self.running and time.monotonic() < deadline:
                    time.sleep(min(.1, max(0, deadline-time.monotonic())))
        finally:
            try:
                with self.lock:
                    self.release_owned()
            except Exception as e:
                logging.warning('Could not release clock overlay on shutdown: %s', e)
            logging.info('Clock service stopped')

    def dispatch(self, request):
        action = request.get('action', 'get')
        if action == 'get':
            return self.snapshot()
        if action == 'status':
            with self.lock:
                upcoming = [w for w in self.config['widgets'] if w['trigger'] and self.events.get(w['id'], {}).get('state') == 'armed']
                upcoming.sort(key=lambda w: target_date(w['target'], self.config['timezone']).timestamp())
                return dict(enabled=self.config['enabled'], status=copy.deepcopy(self.state),
                            nextCountdown=dict(name=upcoming[0]['name'], target=upcoming[0]['target']) if upcoming else None)
        if action == 'validate':
            return validate(request.get('config'))
        if action == 'save':
            return self.configure(request.get('config'))
        if action in ('start', 'stop'):
            return self.enabled(action == 'start')
        if action == 'discover':
            return self.fpp.discover()
        if action == 'search':
            return weather_api.search(request.get('query', ''))
        if action == 'weather':
            self.refresh_weather(True)
            return self.snapshot()
        if action == 'preview':
            c = validate(request.get('config', self.config))
            frame = render(c, self.now(), self.current_weather())
            stream = io.BytesIO()
            frame.save(stream, 'PNG')
            return dict(png=base64.b64encode(stream.getvalue()).decode())
        raise ValueError('Unknown clock action.')


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(20)
        try:
            line = self.rfile.readline(128*1024+1)
            if len(line) > 128*1024:
                raise ValueError('Request too large.')
            request = json.loads(line)
            if not isinstance(request, dict):
                raise ValueError('Invalid request.')
            result = dict(ok=True, data=self.server.clock.dispatch(request))
        except Exception as e:
            result = dict(ok=False, error=str(e)[:400])
        try:
            self.wfile.write(json.dumps(result).encode()+b'\n')
        except (BrokenPipeError, ConnectionResetError):
            pass


class Server(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', required=True)
    parser.add_argument('--run', default='/run/clock-plugin-fpp')
    parser.add_argument('--logs', required=True)
    parser.add_argument('--fpp-url', default='http://127.0.0.1')
    args = parser.parse_args()
    Path(args.run).mkdir(parents=True, exist_ok=True)
    lease = open(Path(args.run)/'service.lock', 'w')
    fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
    handler = logging.handlers.WatchedFileHandler(Path(args.logs)/'plugin-clock-plugin-fpp.log')
    logging.basicConfig(level=logging.INFO, handlers=[handler], format='%(asctime)s %(levelname)s %(message)s')
    clock = Clock(args.data, args.run, FPP(args.fpp_url))
    path = Path(args.run)/'control.sock'
    path.unlink(missing_ok=True)
    server = Server(str(path), Handler)
    server.clock = clock
    os.chmod(path, 0o660)
    def stop(_sig, _frame):
        clock.running = False
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    threading.Thread(target=server.serve_forever, name='clock-control', daemon=True).start()
    clock.loop()
    server.shutdown()
    server.server_close()
    path.unlink(missing_ok=True)


if __name__ == '__main__':
    try:
        main()
    except Exception:
        logging.exception('Clock service could not start or continue')
        raise
