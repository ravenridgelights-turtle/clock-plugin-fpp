"""One daemon per player. The web editor is never needed to keep a clock running."""
import base64
import copy
import fcntl
import io
import json
import logging
import logging.handlers
import math
import os
import signal
import socketserver
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from . import preview as preview_data

from .config import (number, animated, atomic_json, default_config, event_signature, read_json,
                     system_zone, target_date, validate, zone, scene_layout, scene_widgets, LEAGUES)
from .fpp import FPP, geometry, model_issue, playback_busy
from .images import Images
from .video import Video
from .sports import Sports
from .team_logos import TeamLogos
from .venue_weather import VenueWeather
from .score_events import ScoreEvents
from .sports_delay import SportsDelay
from .celebrations import Celebrations
from .render import compose, prepare, render
from . import widget_effects
from . import weather as weather_api
from . import countdown as countdown_api
from .solar import Solar
from .scenes import ScenePlayer
from . import live_scenes
from .performance import FramePacer,PlayerIO,PlaybackDiagnostics


class Clock:
    def __init__(self, data, run, fpp=None, now=time.time, sports=None, monotonic=time.monotonic):
        self.data, self.run, self.fpp, self.now = Path(data), Path(run), fpp or FPP(), now
        self.data.mkdir(parents=True, exist_ok=True)
        self.run.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        from .user_fonts import UserFonts
        self.user_fonts=UserFonts(self.data)
        self.config = validate(read_json(self.data/'layout.json', default_config()))
        self.images = Images(self.data/'images',self.run/'uploads')
        self.video=Video(self.data/'videos',self.data.parent.parent/'videos',monotonic);self.images.media=self.video;self.video_preview_check=0
        self.video.reserve=self.images.reserve=self.config['storageReserveMiB']
        self.sports = sports or Sports(self.data/'sports.json', now=now)
        if isinstance(self.sports,Sports):self.sports.blocked=lambda:self.background_blocked
        self.logos=TeamLogos(self.data/'team-logos',now=now,team_list=getattr(self.sports,'team_list',None))
        self.logos.blocked=lambda:self.background_blocked
        self.venues=VenueWeather(now,lambda:self.background_blocked or not self.config['enabled'])
        self.score_events=ScoreEvents(self.data/'sports-events.json')
        self.celebrations=Celebrations()
        self.sports_delay=SportsDelay();self.preview_sports_delay=SportsDelay()
        self.solar=Solar(self.fpp,now)
        self.scene_player=ScenePlayer()
        self.active_config=None
        self.next_live_scenes=0;self.live_scene_status={}
        self.monotonic = monotonic
        self.animation_start = monotonic()
        self.last_frame_at = -float('inf')
        self.diagnostics=PlaybackDiagnostics()
        self.pacer=FramePacer(monotonic);self.wake=threading.Event();self.player_io=PlayerIO(self.fpp,monotonic,self.wake);self.async_player=False;self.start_pending=False;self.background_blocked=False;self.prefetch_generation=0;self.prefetch_busy=False;self.prefetch=None;self.next_prefetch_check=0;self.sports_resume_after=0;self.was_background_blocked=False
        self.events = read_json(self.data/'events.json', {})
        # This lease lives only in /run, survives a service crash/restart, and never a reboot.
        self.owned = read_json(self.run/'owner.json', {}).get('model', '')
        self.weather = read_json(self.data/'weather.json', {})
        self.weather_busy = False
        self.next_weather = 0
        self.weather_generation = 0
        self.hold_until = 0
        self.trigger_waiting = False
        # On an enabled service restart, observe a full idle period before
        # displaying again; the restart might fall in a gap between songs.
        self.resume_pending = self.config['enabled'] and self.config['pauseDuringPlayback']
        self.idle_since = None
        self.last_tick = self.now()
        self.state = dict(state='stopped', message='Clock is off.', model=self.config['model'],
                          frames=0, updated=self.now(), error='', weatherError='', sportsError='')
        self.running = True
        self.last_error = ''
        self.frame_key = None
        self.frame_cache = None
        self.frame_bytes=None;self.frame_retry=None;self.next_frame_at=0
        self.prefetch_timing={}
        self.render_plan = None
        self.model_cache = None
        self.model_checked = 0

    def output_metrics(self):
        return dict(self.pacer.snapshot(self.config['animationFPS']),
                    **(self.fpp.output_status() if isinstance(self.fpp,FPP) else {}),**self.prefetch_timing,**self.diagnostics.summary)

    def snapshot(self, include_config=True, *, skip_visual=False, known_auto=()):
        with self.lock:
            weather = {} if skip_visual else self.current_weather()
            catalogs={}
            if include_config:
                used={w.get('videoFile') for w in scene_widgets(self.config)}
                catalogs=dict(images=self.images.list(self.config),videos=self.video.files(used=used))
            return dict(**catalogs,config=copy.deepcopy(self.config) if include_config else dict(enabled=self.config['enabled']), status=copy.deepcopy(self.state),
                        weather=copy.deepcopy(weather), events=copy.deepcopy(self.events),
                        video=self.video.snapshot(), skipVisual=skip_visual, sports={} if skip_visual else self.visual_scores(self.active_config or scene_layout(self.config)),sportsUpdated=self.sports.updated(),sportsBusy=self.sports.busy,sportsPolling=self.sports.polling(),sportsActions=self.score_events.snapshot(),teamLogos={} if skip_visual else self.logos.available(),
                        animationTime=self.scene_player.snapshot(self.monotonic())['elapsed'],
                        autoScenes=copy.deepcopy([s for s in self.config['scenes'] if s.get('autoGame') and s['id'] not in known_auto]),liveScenes=copy.deepcopy(self.live_scene_status),gameFinalTimes=self.sports.final_times(),fallbackScene=copy.deepcopy(next((s for s in self.config['scenes'] if s['id']=='scene_live_waiting'),None)),
                        scene=self.scene_player.snapshot(self.monotonic()),solar=self.solar.snapshot(self.config['dayNight']),
                        performance=self.output_metrics(),serverTime=self.now(), systemTimezone=system_zone(), version='3.0.12')

    def current_weather(self):
        settings=self.config['weather']
        # A retention change alone must not discard the last valid observation.
        source=lambda s: {k:s.get(k) for k in ('enabled','latitude','longitude','units')}
        cached=self.weather.get('settings')
        if not isinstance(cached,dict) or source(cached)!=source(settings):
            return {}
        age=self.now()-self.weather.get('fetchedAt',0)
        if age<0 or age>60*settings.get('maxAgeMinutes',60):
            return {}
        value=self.weather.get('value') or {}
        return dict(value,stale=True) if value and age>900 else value

    def save_events(self):
        atomic_json(self.data/'events.json', self.events)

    def configure(self, raw, *, snapshot=True):
        candidate = validate(raw)
        if any(s.get('autoGame') for s in candidate['scenes']):
            now=self.now()
            withdrawn=live_scenes.withdrawals(candidate,self.sports.current(candidate),self.sports.updated(),now)
            candidate,_=live_scenes.expire(candidate,self.sports.final_times(),now,withdrawn)
        self.images.validate_layout(candidate)
        with self.lock:
            events = copy.deepcopy(self.events)
            widgets=scene_widgets(candidate)
            for w in widgets:
                if not w['trigger']:
                    events.pop(w['id'], None)
                    continue
                signature = event_signature(w)
                if events.get(w['id'], {}).get('signature') != signature:
                    if target_date(w['target'], candidate['timezone']).timestamp() <= self.now():
                        raise ValueError('Choose a future date before arming a new countdown sequence.')
                    events[w['id']] = dict(signature=signature, state='armed', message='Waiting for target date.')
            events = {k: v for k, v in events.items() if any(w['id'] == k for w in widgets)}
            # Save consumed/armed records before the layout, so an interrupted save cannot replay a consumed event.
            atomic_json(self.data/'events.json', events)
            atomic_json(self.data/'layout.json', candidate)
            if self.config['weather'] != candidate['weather']:
                self.weather_generation += 1
                self.next_weather = 0
            if self.config['pauseDuringPlayback'] and not candidate['pauseDuringPlayback']:
                self.resume_pending, self.idle_since = False, None
            if candidate['enabled'] and not self.config['enabled']:self.start_pending=True
            self.events, self.config = events, candidate
            self.venues.settings_changed(scene_widgets(candidate,True) if candidate['enabled'] else ())
            self.video.reserve=self.images.reserve=candidate['storageReserveMiB']
            self.frame_key = None
            self.render_plan = None
            self.frame_retry=None;self.next_frame_at=0
            self.model_cache = None
            self.active_config=None
            self.next_live_scenes=0;self.prefetch_generation+=1;self.prefetch=None
            self.wake.set()
            self.last_tick = self.now()
        if snapshot:return self.snapshot()

    def enabled(self, value):
        with self.lock:
            if value and not self.config['model']:
                raise ValueError('Choose an overlay model and save the layout first.')
            self.config['enabled'] = value
            self.active_config=None
            self.last_tick = self.now()
            atomic_json(self.data/'layout.json', self.config)
            if value:
                self.start_pending=True
                self.set_state('starting', 'Clock is starting. Waiting for the next FPP check.')
            else:
                self.start_pending=False
                self.score_events.reset();self.celebrations.reset();self.sports_delay.reset()
                self.update_scene(False)
                self.resume_pending, self.idle_since = False, None
                self.release_owned()
                self.set_state('stopped', 'Clock is off. Countdown triggers are paused.')
        return self.snapshot()

    def release_owned(self):
        name = self.owned
        if not name:
            return
        # Never clear an effect that another plugin has started since we acquired the model.
        closer=getattr(self.fpp,'close_frame_writer',None)
        if closer:closer()
        live = self.fpp.model(name)
        if live and not live.get('effectRunning'):
            self.fpp.release(name)
        self.owned = ''
        # The cached active state belonged to our old lease, not another
        # overlay. Re-read it before trying to acquire the model again.
        self.model_cache = None
        atomic_json(self.run/'owner.json', {})

    def set_state(self, state, message, error=''):
        if state!=self.state['state']:
            self.diagnostics.state(self.state['state'],state,self.monotonic(),self.state['frames'])
            if state!='running':
                self.pacer.frames.clear()
                self.pacer.sent.clear()
        self.state.update(state=state, message=message, error=error, model=self.config['model'], updated=self.now())

    def update_scene(self,visible,refresh=True):
        if not visible:self.frame_retry=None;self.next_frame_at=0
        if not visible and self.config['enabled']:self.video.stop()
        solar=self.solar.snapshot(self.config['dayNight']) if self.config['playMode']=='cycle' and self.config['dayNight']['enabled'] else None
        previous=self.scene_player.current
        if refresh:
            snapshot=dict(self.config,_wallTime=self.now())
            if visible and self.config['playMode']=='cycle':
                conditions={s.get('availability') for s in self.config['scenes'] if s['enabled']}
                if 'weather' in conditions:snapshot['_weather']=self.current_weather()
                if conditions & {'game','live'}:snapshot['_scores']=self.delayed_sports()[0]
            if (not visible and self.active_config and self.scene_player.signature and self.config['playMode']=='cycle'
                    and self.scene_player.current and any(s.get('availability') for s in self.config['scenes'])):
                # Preserve the actual cycle position through a show pause.
                ident=self.scene_player.advance(self.monotonic(),False)
            else:ident=self.scene_player.choose(snapshot,self.monotonic(),solar,visible)
        else:ident=self.scene_player.advance(self.monotonic(),visible)
        if ident!=previous or self.active_config is None:
            self.video.stop()
            self.active_config=scene_layout(self.config,ident) if ident else None
            self.frame_key=None;self.render_plan=None;self.frame_retry=None;self.next_frame_at=0
            self.animation_start=self.monotonic()
        return ident

    def play_scenes(self,ident=None):
        with self.lock:
            if not self.config['model']:raise ValueError('Choose an overlay model and save first.')
            candidate=copy.deepcopy(self.config)
            if ident is not None:
                scene=next((s for s in candidate['scenes'] if s['id']==ident),None)
                if not scene:raise ValueError('Scene not found.')
                if not scene['enabled']:raise ValueError('Enable this scene and save before playing it.')
                candidate.update(playMode='single',singleScene=ident)
            else:
                if not any(s['enabled'] for s in candidate['scenes']):raise ValueError('Enable at least one scene before playing scenes.')
                candidate['playMode']='cycle'
            candidate['enabled']=True
            self.configure(candidate,snapshot=False)
            self.scene_player.reset();self.last_frame_at=float('-inf');self.update_scene(False)
            self.set_state('starting','Starting scene playback; waiting for FPP to be idle.')
            self.solar.refresh(self.config['dayNight'],candidate['playMode']=='cycle' and candidate['dayNight']['enabled'])
        return self.snapshot()

    def process_events(self, now, busy):
        changed = False
        for w in self.sports_config(actions=True)['widgets']:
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

    def play_score_action(self,action):
        if not action.get('host'):
            self.release_owned();self.hold_until=self.now()+3;self.trigger_waiting=True
        return self.fpp.play(action)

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
                    if generation == self.weather_generation:
                        self.next_weather = self.now()+120
                        self.state['weatherError'] = 'Weather update unavailable. Older readings are marked with ~ after 15 minutes.'
                logging.warning('Weather update unavailable: %s', type(e).__name__)
            finally:
                with self.lock:
                    self.weather_busy = False
        threading.Thread(target=work, name='clock-weather', daemon=True).start()

    def tick(self):
        now = self.now()
        with self.lock:
            if not self.config['enabled']:
                if self.monotonic()>self.video.preview_until:self.video.stop()
                self.background_blocked=False;self.images.suspended=False
                self.update_scene(False)
                self.resume_pending, self.idle_since = False, None
                if self.owned:
                    self.release_owned()
                self.last_tick = now
                self.score_events.reset();self.celebrations.reset();self.sports_delay.reset()
                self.set_state('stopped', 'Clock is off. Countdown triggers are paused.')
                return
            try:
                status = self.player_io.snapshot(self.config['model'])[0] if self.async_player else self.fpp.status()
            except Exception as exc:
                self.update_scene(False)
                if self.async_player and self.start_pending:
                    # Explicit Start waits for its first fresh read. An empty
                    # async cache is not an observed interruption or show.
                    self.set_state('starting','Waiting for a fresh FPP playback check.',str(exc)[:200]);return
                # An unavailable status cannot count as observed idle time.
                self.resume_pending = self.config['pauseDuringPlayback'] or self.trigger_waiting
                self.idle_since = None
                self.release_owned()
                raise
            self.start_pending=False
            busy = playback_busy(status)
            self.was_background_blocked=self.background_blocked
            self.background_blocked=bool(self.config['pauseBackgroundDuringShow'] and (busy or self.resume_pending))
            self.sports.suspended=self.background_blocked;self.logos.suspended=self.background_blocked;self.images.suspended=self.background_blocked
            self.process_events(now,busy)
            sports_view=self.sports_config(actions=True)
            watch_sports=any(w['type']=='scoreboard' or w['type']=='ticker' and w.get('source')=='espn' for w in sports_view['widgets'])
            delayed_scores,delayed_details=({}, {}) if self.background_blocked or not watch_sports else self.delayed_sports()
            if self.background_blocked:
                self.video.stop()
                self.score_events.reset();self.celebrations.reset();self.sports_resume_after=now
            elif not self.sports.busy and all(self.sports.updated().get(w['scoreboardLeague'],0)>=self.sports_resume_after for w in sports_view['widgets'] if w['type']=='scoreboard' and (w.get('scoreboardActions') or w.get('celebrationEnabled',True))):
                busy=self.score_events.process(sports_view,delayed_scores,delayed_details,now,busy or now<self.hold_until,self.play_score_action)
                self.celebrations.process(sports_view,delayed_scores,delayed_details,now)
            self.last_tick = now
            if self.trigger_waiting and not busy and now >= self.hold_until:
                self.trigger_waiting = False
            if (busy and (self.config['pauseDuringPlayback'] or self.trigger_waiting)) or now < self.hold_until:
                self.update_scene(False)
                self.resume_pending, self.idle_since = True, None
                self.release_owned()
                self.set_state('paused', 'FPP is playing or testing. The clock will return after the configured idle delay.')
                return
            if self.resume_pending:
                at = self.monotonic()
                if self.idle_since is None:
                    self.idle_since = at
                remaining = self.config['returnDelay'] - max(0, at-self.idle_since)
                if remaining > 0:
                    self.update_scene(False)
                    self.release_owned()
                    self.set_state('paused', f'Playback ended. Clock returns after {math.ceil(remaining)} more seconds idle.')
                    return
                self.diagnostics.resume(at,self.state['frames'],self.idle_since)
                self.resume_pending, self.idle_since = False, None
            name = self.config['model']
            if self.owned and self.owned != name:
                self.release_owned()
            model_time = self.monotonic()
            if not self.async_player and (self.model_cache is None or model_time-self.model_checked >= 2 or self.model_cache.get('Name') != name):
                self.model_cache = self.fpp.model(name)
                self.model_checked = model_time
            model = self.player_io.snapshot(name)[1] if self.async_player else self.model_cache
            if model is None:
                self.update_scene(False)
                if self.async_player:self.set_state('starting','Waiting for FPP overlay details.');return
                raise RuntimeError('Overlay model not found. Enable auto-created overlay models in FPP, then refresh the editor.')
            self.model_cache=model
            issue = model_issue(model)
            if issue:
                self.update_scene(False)
                self.release_owned()
                raise RuntimeError(issue)
            if geometry(model) != (self.config['width'], self.config['height']):
                self.update_scene(False)
                self.release_owned()
                raise RuntimeError('Display size changed. Refresh model detection and save the resized layout.')
            if model.get('effectRunning') or (model.get('isActive', 0) and self.owned != name):
                self.update_scene(False)
                self.owned = ''
                atomic_json(self.run/'owner.json', {})
                self.set_state('waiting', 'Another overlay owns this model. Stop it to display the clock.')
                return
            if self.background_blocked:
                self.sports_resume_after=now;self.score_events.reset()
                self.sports.next_check={k:0 for k in self.sports.next_check};self.sports.next_detail={k:0 for k in self.sports.next_detail}
            self.background_blocked=False;self.sports.suspended=False;self.logos.suspended=False;self.images.suspended=False
            if not self.update_scene(True):
                self.release_owned()
                self.set_state('waiting',self.scene_player.error)
                return
            self.output_frame(now, force=self.owned != name or not model.get('isActive'))
            if self.owned != name:
                self.owned = name
                atomic_json(self.run/'owner.json', dict(model=name))
            scene=self.scene_player.snapshot(self.monotonic())
            self.set_state('running', 'Clock is displaying '+scene['name']+' on ' + name + '.')

    def scene_timing(self):
        return self.scene_player.timing(self.monotonic())

    def animation_needed(self):
        view=self.active_config
        if not view:return False
        elapsed,duration=self.scene_timing()
        key=widget_effects.stages(view,elapsed,duration)
        visible=dict(view,widgets=[
            dict(w,layerAnimate=False) if widget_effects.one_shot(w) and widget_effects.layer_finished(w,elapsed) else w
            for w in view['widgets'] if widget_effects.timing(w,elapsed,duration)[0] not in (0,4)])
        local_now=datetime.fromtimestamp(self.now(),timezone.utc).astimezone(zone(view['timezone']))
        newyear=any(countdown_api.newyear_phase(w,local_now,view['timezone']) for w in visible['widgets'] if not w.get('hidden'))
        return newyear or bool(self.render_plan and any(self.render_plan.get('scores',{}).get(k) for k in ('_celebrations','_replays'))) or self.images.moving(visible) or widget_effects.moving(view,elapsed,duration) or bool(key and key!=getattr(self,'transition_key',None))

    def visual_deadline(self,at):
        if not self.active_config or self.state['state']!='running':return None
        elapsed,duration=self.scene_timing();change=widget_effects.next_change(self.active_config,elapsed,duration)
        if duration is not None:
            remaining=max(0,duration-elapsed)
            change=min(change,remaining) if change is not None else remaining
        return at+max(.001,change) if change is not None else None

    def frame_sources(self,view,*,playing=True):
        sports=any(w['type']=='scoreboard' or w['type']=='ticker' and w.get('source')=='espn' for w in view['widgets'])
        return self.current_weather(),self.visual_scores(view,True,playing=playing) if sports else {}

    def render_key(self,view,ident,now,weather,scores,timing=(0,None)):
        local_now=datetime.fromtimestamp(now,timezone.utc).astimezone(zone(view['timezone']))
        goals=[(w,countdown_api.target(w,local_now,view['timezone'])) for w in view['widgets'] if w['type']=='countdown']
        fast=any(goal and (goal.timestamp()>now and countdown_api.display_format(w,math.ceil(goal.timestamp()-now)) not in ('days','newyear-unit') or countdown_api.newyear_phase(w,local_now,view['timezone'])) for w,goal in goals) or any(w['type']=='clock' and (w.get('seconds') or w.get('style')=='ring' or w.get('clockShowDate') and '%S' in w.get('clockDateFormat','')) or
                  '{second}' in w.get('textTemplate','').lower() or
                  any(s.get('visible',True) and '{second}' in s.get('text','').lower()
                      for s in w.get('textStyles',{}).values()) or
                  (w['type'] in ('text','ticker') and '{second}' in w.get('text','').lower())
                  for w in view['widgets'] if not w.get('hidden'))
        # Interpolation is local to visible boards, between feed observations.
        from .sports import scoreboard_game
        if not fast:
            for w in view['widgets']:
                if (w['type']!='scoreboard' or w.get('hidden') or w['scoreboardLeague']=='mlb'
                    or not w.get('scoreboardTicks',w.get('scoreboardLayout')=='broadcast')):continue
                game=scoreboard_game(w,scores,now)
                if game and game['state']=='in' and game.get('clock') and not game.get('clockHeld'):
                    offset=w.get('scoreboardDelay',0) if w.get('scoreboardStreaming') else 0
                    if -1<=now-game.get('observedAt',0)-offset<17:
                        fast=True
                        break
        arrivals=tuple((w['id'],bool(goal and goal.timestamp()<=now),countdown_api.newyear_phase(w,local_now,view['timezone']),
                        countdown_api.newyear_value(goal.timestamp()-now) if goal and countdown_api.display_format(w,math.ceil(goal.timestamp()-now))=='newyear-unit' else None) for w,goal in goals)
        # Rotate only visible footer pages, without a new sports fetch or per-frame rebuild.
        pages=tuple(int(now//w.get('scoreboardPageSeconds',4)) for w in view['widgets']
                    if w['type']=='scoreboard' and w.get('scoreboardInfo') in ('rotate','scoringSummary') and not w.get('hidden')
                    and w.get('scoreboardDetails') and w.get('scoreboardLayout') in ('adaptive','stadium','broadcast')
                    and w['h']>=40 and w.get('scoreboardText',{}).get('meta',{}).get('visible',True))
        for w in view['widgets']:
            if (w['type']!='scoreboard' or w.get('hidden') or w.get('scoreboardLayout')!='adaptive'
                    or not w.get('scoreboardDetails') or w.get('scoreboardInfo')!='auto'):continue
            game=scoreboard_game(w,scores,now)
            from .scoreboard import game_strip,period_window,weather_due
            if w['id'] in scores.get('_venue',{}):pages+=(weather_due(now,*timing),)
            if game_strip(w,game,w['w'],w['h'])=='table':
                unit=max(7,w['h']*7//64)
                left=max(w['w']*27//100*3//4,3*unit+max(1,w['h']//64))
                pages+=(period_window(game,w['scoreboardLeague'],w['w']-left,unit,now).start,)
        # A badge arriving in the editor must not rebuild an unrelated
        # countdown. No need to sort/encode the full logo index every tick.
        logo_key=self.logos.revision if scores else tuple(
            self.logos.version(*team) for w,_ in goals if (team:=countdown_api.logo_team(w)))
        return (ident,int(now) if fast else int(now)//60,arrivals,pages,json.dumps(weather,sort_keys=True),json.dumps(scores,sort_keys=True),logo_key)

    def output_frame(self, now, force=False, refresh=True):
        view=self.active_config or scene_layout(self.config);elapsed,duration=self.scene_timing()
        visible_video=next((w for w in view['widgets'] if w['type']=='video' and widget_effects.timing(w,elapsed,duration)[0] not in (0,4)),None)
        self.video.show(visible_video,self.config['animationFPS']) if visible_video else (self.video.stop() if self.video.key else None)
        moving=self.animation_needed();transition_key=widget_effects.stages(view,elapsed,duration)
        stale=self.render_plan is None or getattr(self,'transition_key',None)!=transition_key
        if refresh or stale:
            weather,scores=self.frame_sources(view);key=self.render_key(view,self.scene_player.current,now,weather,scores,(elapsed,duration))
            stale=stale or self.frame_key!=key or self.render_plan is None
            if stale:
                begin=time.monotonic();cpu=time.thread_time();cached=self.prefetch
                reused=cached and cached['key']==key and cached['generation']==self.prefetch_generation
                previous=self.render_plan if self.frame_key==key else None
                self.render_plan=cached['plan'] if reused else prepare(view,now,weather,scores,self.images,elapsed,duration,self.logos,previous=previous)
                if reused:self.prefetch=None
                self.pacer.preparation(time.monotonic()-begin,time.thread_time()-cpu);self.frame_key=key
        at=self.monotonic()
        retry=self.frame_retry is not None
        # A new static plan must replace the last animation frame even between FPS deadlines.
        if moving and not force and (not stale or retry or self.animation_needed()) and (at<(self.frame_retry if retry else self.next_frame_at)-.001):return
        if not stale and not moving and not force and not retry:return
        ready=getattr(self.fpp,'frame_ready',None)
        if ready and not ready(activate=force and not (self.model_cache or {}).get('isActive')):
            self.frame_retry=self.monotonic()+.003;self.pacer.backpressure=True;return
        render_start=time.monotonic();render_cpu=time.thread_time()
        frame=compose(self.render_plan,elapsed,elapsed,duration,wall_timestamp=now);data=frame.tobytes()
        cpu=time.thread_time()-render_cpu;render_time=time.monotonic()-render_start
        self.transition_key=transition_key;changed=self.frame_bytes is None or data!=self.frame_bytes
        sent=changed or force;accepted=True;send_time=send_cpu=0
        if sent:
            begin=time.monotonic();begin_cpu=time.thread_time();accepted=self.fpp.frame(self.config['model'],frame) is not False
            send_time=time.monotonic()-begin;send_cpu=time.thread_time()-begin_cpu
            if accepted:
                self.model_cache=dict(self.model_cache,isActive=1)
                if self.async_player:self.player_io.mark_active(self.config['model'])
                self.state['frames']+=1
                self.diagnostics.accepted(self.scene_player.current,self.monotonic())
        if accepted:self.frame_cache=frame;self.frame_bytes=data;self.frame_retry=None
        else:self.frame_retry=self.monotonic()+.003
        self.last_frame_at=at
        self.pacer.observe(cpu,render_time,send_time,accepted,sent,send_cpu)
        if accepted:
            interval=self.pacer.interval(self.config['animationFPS'])
            deadline=self.next_frame_at+interval
            # A short acknowledgement wait must not shift every later frame.
            # Skip missed slots rather than queueing catch-up frames.
            if force or not moving or self.next_frame_at<=0:deadline=at+interval
            elif deadline<=at:deadline+=((at-deadline)//interval+1)*interval
            self.next_frame_at=deadline

    def prepare_next_scene(self):
        if self.monotonic()<self.next_prefetch_check or self.prefetch_busy or self.background_blocked or not self.config['enabled'] or not self.config.get('preloadSeconds') or self.state['state']!='running':return
        self.next_prefetch_check=self.monotonic()+1
        state=self.scene_player.snapshot(self.monotonic());pool=self.scene_player.pool
        if state['remaining'] is None or state['remaining']>self.config['preloadSeconds'] or len(pool)<2:return
        index=next((i for i,s in enumerate(pool) if s['id']==state['id']),0);scene=pool[(index+1)%len(pool)];view=copy.deepcopy(scene_layout(self.config,scene['id']));now=self.now();generation=self.prefetch_generation
        now+=max(0,state['remaining'])
        weather,scores=self.frame_sources(view,playing=False);key=self.render_key(view,scene['id'],now,weather,scores,(0,scene['duration']))
        if self.prefetch and self.prefetch['key']==key:return
        self.prefetch_busy=True
        def cancelled():
            return (generation!=self.prefetch_generation or self.background_blocked or
                    not self.config['enabled'] or self.state['state']!='running' or
                    state['id']!=self.scene_player.current)
        def work():
            started=time.monotonic()
            try:
                if cancelled():return
                self.logos.refresh(view,scores)
                for w in view['widgets']:
                    if cancelled():return
                    if w['type']=='image':self.images.fitted(w['image'],w['w'],w['h'],w.get('fit','contain'),w.get('opacity',100),0,self.config['animationFPS'])
                if cancelled():return
                plan=prepare(view,now,weather,scores,self.images,0,scene['duration'],self.logos)
                if cancelled():return
                # Warm the first moving frame/font strip too. The result is
                # never sent to FPP, and video decoding remains current-only.
                if not any(w['type']=='video' for w in view['widgets']):compose(plan,0,0,scene['duration'])
                with self.lock:
                    if not cancelled():self.prefetch=dict(key=key,plan=plan,generation=generation)
            except Exception:pass
            finally:
                self.prefetch_timing=dict(prefetchMilliseconds=round((time.monotonic()-started)*1000,2));self.prefetch_busy=False
        threading.Thread(target=work,name='clock-next-scene',daemon=True).start()

    def animate(self):
        with self.lock:
            if self.config['enabled'] and self.active_config and self.model_cache is not None and self.state['state']=='running' and self.owned==self.config['model']:
                # Only local scene timing and cached state here. FPP/show checks
                # still run once per second; widgets cannot delay show priority.
                previous=self.scene_player.current
                if self.update_scene(True,refresh=False):
                    self.output_frame(self.now(),force=previous!=self.scene_player.current,refresh=False)

    def visual_scores(self,view,slim=False,*,playing=False):
        elapsed,_=self.scene_timing();scores=self.delayed_sports()[0]
        if slim:scores=preview_data.frame_scores(view,scores,self.now())
        scores=self.venues.view(view,scores)
        if playing:
            _,duration=self.scene_timing()
            visible=[w for w in view['widgets'] if w['type']=='scoreboard' and not w.get('hidden')
                     and widget_effects.timing(w,elapsed,duration)[0] not in (0,4)]
            return self.celebrations.view(dict(widgets=visible),scores,self.now(),elapsed)
        # Looking ahead or opening the editor cannot consume a queued score.
        if slim:return scores
        result=copy.deepcopy(scores)
        active={w['id']:copy.deepcopy(item) for w in view['widgets']
                if (item:=self.celebrations.active.get(w['id'])) and self.now()-item['started']<item['duration']}
        if active:result['_celebrations']=active
        replays={w['id']:copy.deepcopy(item) for w in view['widgets']
                 if (item:=self.celebrations.replays.active.get(w['id'])) and self.now()-item['started']<item['duration']}
        if replays:result['_replays']=replays
        return result

    def delayed_sports(self,preview=None):
        c=preview or dict(self.config,widgets=[w for s in self.config['scenes'] for w in s['widgets']])
        buffer=self.preview_sports_delay if preview else self.sports_delay
        scores,reports=self.sports.playback_data(c)
        return buffer.view(c,scores,reports,self.now())

    def sports_config(self,actions=False):
        """Refresh every enabled scene; only eligible playback scenes arm actions."""
        phase=self.scene_player.phase
        if self.config['playMode']=='single':
            scenes=[s for s in self.config['scenes'] if s['enabled'] and s['id']==self.config['singleScene']]
        else:
            scenes=[s for s in self.config['scenes'] if s['enabled'] and (not self.config['dayNight']['enabled'] or (phase and s[phase]))]
        from .birthdays import upcoming
        if any(s.get('birthdayOnly') for s in scenes):scenes=[s for s in scenes if not s.get('birthdayOnly') or upcoming(self.config,self.now())]
        eligible={w['id'] for scene in scenes for w in scene['widgets']}
        widgets=[w for scene in self.config['scenes'] if scene['enabled'] for w in scene['widgets'] if not w.get('hidden')]
        if actions:widgets=[w for w in widgets if w['id'] in eligible]
        else:widgets=[dict(w,scoreboardActions=False) if w['type']=='scoreboard' and w['id'] not in eligible else w for w in widgets]
        # Managed disabled games still need their final summary to expire on
        # time. Keep only their metadata while discovery is enabled; their
        # widgets/actions never join the active interest list.
        manager=self.config['liveScenes'];scenes=[]
        for scene in self.config['scenes']:
            if scene['enabled']:scenes.append(scene)
            elif manager['enabled'] and scene.get('autoGame',{}).get('league') in manager['leagues']:scenes.append(dict(scene,widgets=[]))
        return dict(self.config,widgets=widgets,scenes=scenes)

    def sync_live_scenes(self):
        managed=any(s.get('autoGame') for s in self.config['scenes'])
        if self.now()<self.next_live_scenes or (not managed and (not self.config['enabled'] or not self.config['liveScenes']['enabled'])):return
        with self.lock:
            self.next_live_scenes=self.now()+15
            try:
                c,report=live_scenes.create(self.config,self.sports.current(self.config,shared=True),self.sports.updated(),self.now(),self.sports.final_times(),allow_create=self.config['enabled'] and self.config['liveScenes']['enabled'],shared=True)
                if report['changed']:self.configure(c,snapshot=False)
                self.next_live_scenes=self.now()+15
                self.live_scene_status=dict(report,at=self.now())
            except ValueError as exc:self.live_scene_status=dict(error=str(exc),at=self.now())

    def loop(self):
        logging.info('Clock service started')
        try:
            next_control = 0
            self.async_player=isinstance(self.fpp,FPP)
            while self.running:
                start = self.monotonic()
                try:
                    if self.async_player:self.player_io.refresh(self.config['enabled'],self.config['model'])
                    if start >= next_control or self.wake.is_set():
                        self.wake.clear();next_control = start+1
                        self.pacer.refresh_resources()
                        self.tick()
                        allowed=self.config['enabled'] and (not self.config['pauseBackgroundDuringShow'] or not self.background_blocked)
                        if allowed:
                            self.refresh_weather()
                            self.sports.refresh(self.sports_config())
                            view=self.active_config or scene_layout(self.config)
                            scores=self.frame_sources(view,playing=False)[1]
                            self.logos.refresh(view,scores)
                            self.venues.refresh(view,scores)
                        if allowed or not self.config['enabled']:self.sync_live_scenes()
                        self.sports.suspended=not allowed;self.logos.suspended=not allowed;self.images.suspended=self.background_blocked
                        if not allowed:self.prefetch=None
                        self.solar.refresh(self.config['dayNight'],allowed and self.config['enabled'] and self.config['playMode']=='cycle' and self.config['dayNight']['enabled'])
                        self.state['sportsError'] = self.sports.error()
                    else:
                        self.animate()
                    self.last_error = ''
                except Exception as e:
                    with self.lock:
                        self.background_blocked=True
                        self.sports.suspended=True;self.logos.suspended=True;self.images.suspended=True;self.video.stop()
                        self.update_scene(False)
                        self.set_state('error', 'Clock is waiting for FPP.', str(e)[:300])
                    if str(e) != self.last_error:
                        logging.warning('Clock: %s', e)
                        self.last_error = str(e)
                self.prepare_next_scene()
                moving = self.config['enabled'] and self.active_config and self.render_plan is not None and self.model_cache is not None and self.state['state'] == 'running' and self.animation_needed()
                # Keep absolute frame deadlines across short acknowledgement
                # waits. Control/status ticks have their own slower cadence.
                deadline_at=min(next_control,self.frame_retry if self.frame_retry is not None else self.next_frame_at) if moving or self.frame_retry is not None else next_control
                visual=self.visual_deadline(self.monotonic())
                if visual is not None:deadline_at=min(deadline_at,visual)
                delay = max(.001 if self.frame_retry is not None else .01, deadline_at-self.monotonic())
                deadline = self.monotonic()+delay
                if self.async_player:self.wake.wait(delay)
                else:
                    while self.running and self.monotonic() < deadline:time.sleep(min(.1, max(0, deadline-self.monotonic())))
        finally:
            self.video.stop()
            try:
                with self.lock:
                    self.release_owned()
            except Exception as e:
                logging.warning('Could not release clock overlay on shutdown: %s', e)
            logging.info('Clock service stopped')

    def dispatch(self, request):
        action = request.get('action', 'get')
        if action == 'get':
            from .config import WIDGET_SCHEMA
            return dict(self.snapshot(),widgetSchema=WIDGET_SCHEMA)
        if action == 'measure_output':
            with self.lock:
                scene=next((s for s in self.scene_player.pool if s['id']==self.scene_player.current),{})
                return dict(clockState=self.state['state'],scene=scene.get('name',''),sampleTime=self.now(),
                            performance=self.output_metrics() if self.state['state']=='running' else {})
        if action == 'live':
            if request.get('sportsBusyOnly') is True:return dict(sportsBusy=self.sports.busy)
            known=request.get('knownAuto',[])
            known={s for s in known[:80] if isinstance(s,str)} if isinstance(known,list) else set()
            return self.snapshot(False,skip_visual=bool(request.get('skipVisual')),known_auto=known)
        if action == 'status':
            with self.lock:
                upcoming = [w for w in scene_widgets(self.config,True) if not w.get('hidden') and w['trigger'] and self.events.get(w['id'], {}).get('state') == 'armed']
                upcoming.sort(key=lambda w: target_date(w['target'], self.config['timezone']).timestamp())
                return dict(enabled=self.config['enabled'], status=copy.deepcopy(self.state),
                            scene=self.scene_player.snapshot(self.monotonic()),
                            nextCountdown=dict(name=upcoming[0]['name'], target=upcoming[0]['target']) if upcoming else None)
        if action == 'validate':
            c=validate(request.get('config'));self.images.validate_layout(c);return c
        if action == 'save':
            return self.configure(request.get('config'))
        if action in ('start', 'stop'):
            return self.enabled(action == 'start')
        if action=='play_scene':return self.play_scenes(request.get('id',''))
        if action=='play_scenes':return self.play_scenes()
        if action=='solar':
            self.solar.refresh(self.config['dayNight'],True,True)
            return self.snapshot()
        if action == 'discover':
            return self.fpp.discover()
        if action == 'fpp_location':
            try:
                lat,lon=self.fpp.solar_settings()
            except (TypeError,ValueError,OSError,RuntimeError) as exc:
                raise ValueError('Set Latitude and Longitude in FPP Settings or choose a city or map point.') from exc
            return dict(latitude=lat,longitude=lon,label='FPP location',timezone=system_zone())
        if action == 'location_zone':
            return weather_api.timezone_at(request.get('latitude'),request.get('longitude'))
        if action == 'search':
            return weather_api.search(request.get('query', ''))
        if action == 'weather':
            self.refresh_weather(True)
            return self.snapshot()
        if action == 'countdown_preset':
            return countdown_api.preset_values(request.get('preset',''),self.now(),request.get('timezone',self.config['timezone']))
        if action == 'font_upload':
            return self.user_fonts.upload(request,self.config['storageReserveMiB'],lambda:self.background_blocked or self.state['state']=='paused')
        if action == 'font_catalog':
            from .fonts import catalog
            return catalog()
        if action == 'font_file':
            from .fonts import file_for
            from .font_coverage import header
            name=request.get('font','')
            from .render import small_grid_header
            return dict(path=file_for(name),coverage=header(name),smallGrid=small_grid_header(name))
        if action == 'fpp_peers':
            from .remote import peers
            return peers(self.fpp)
        if action == 'fpp_catalog':
            from .remote import catalog
            return catalog(self.fpp,request.get('host',''))
        if action == 'teams':
            league=request.get('league','')
            if request.get('refresh') is True:return self.sports.team_list(league,refresh=True)
            return self.sports.team_list(league)
        if action == 'picker_logos':
            teams=self.sports.cached_picker_teams(request.get('league'),request.get('ids'))
            if self.background_blocked:return dict(retry=60)
            if self.logos.busy:return dict(retry=4)
            self.logos.request(teams,force=True)
            return dict(retry=60)
        if action == 'generate_live_scenes':
            c=validate(request.get('config',self.config));restore=()
            if request.get('restoreDismissed'):
                league=request.get('league')
                if league is not None and (not isinstance(league,str) or league not in LEAGUES):raise ValueError('Choose a supported ESPN league.')
                restore=[league] if league else c['liveScenes']['leagues']
            c,report=live_scenes.create(c,self.sports.current(c),self.sports.updated(),self.now(),self.sports.final_times(),restore_leagues=restore)
            return dict(config=c,report=report)
        if action == 'sports':
            c = validate(request.get('config', self.config))
            source=c
            if 'league' in request:
                league=request['league']
                if not isinstance(league,str) or league not in LEAGUES:raise ValueError('Choose a supported ESPN league.')
                source=dict(c,widgets=[],scenes=[],liveScenes=dict(c['liveScenes'],enabled=True,leagues=[league]))
            requested = self.sports.refresh(source,bool(request.get('force',True)),preview=True)
            self.logos.refresh(c,self.sports.current(c),True)
            scores=self.delayed_sports(c)[0]
            self.venues.refresh(c,scores)
            return dict(requested=requested,scores=self.venues.view(c,scores),updated=self.sports.updated(),busy=self.sports.busy,polling=self.sports.polling(),logos=self.logos.available(),error=self.sports.error())
        if action=='video_files':return self.video.files()
        if action=='begin_video':return self.video.begin(request.get('name',''),request.get('size'))
        if action=='video_part':return self.video.part(request.get('token'),request.get('offset'),request.get('data'))
        if action=='finish_video':return self.video.finish(request.get('token'))
        if action=='cancel_video':return self.video.cancel(request.get('token'))
        if action=='delete_video':return self.video.remove(request.get('id',''),self.config)
        if action=='video_preview':
            if request.get('stop'):
                self.video.preview_until=0
                if not self.config['enabled']:self.video.stop()
                return {}
            c=validate(request.get('config',self.config));w=next((w for w in c['widgets'] if w['type']=='video'),None)
            if not w:return dict(png='',error='')
            if self.background_blocked:return dict(png='',error='Video sleeps during show playback and the return delay.')
            if not self.config['enabled']:
                if self.monotonic()>=self.video_preview_check:
                    self.video_preview_busy=playback_busy(self.fpp.status());self.video_preview_check=self.monotonic()+2
                if self.video_preview_busy:self.video.stop();return dict(png='',error='Video sleeps while FPP is playing.')
                self.video.show(w,c['animationFPS'],True)
            elif not self.active_config or not any(a['id']==w['id'] for a in self.active_config['widgets']):return dict(png='',error='Video preview follows the active panel scene. Stop the clock to preview this scene.')
            frame=self.video.frame(w);stream=io.BytesIO()
            if frame is not None:frame.save(stream,'PNG')
            return dict(png=base64.b64encode(stream.getvalue()).decode() if frame is not None else '',**self.video.snapshot())
        if action=='edit_media':
            from . import storage
            return storage.edit_item(self.images,self.video,request)
        if action in ('media_page','media_storage'):
            from . import storage
            if action=='media_storage':return storage.report(self.images,self.video)
            return storage.page(self.images,self.video,request)
        if action == 'upload_image':
            return self.images.upload(request.get('data'), request.get('name', 'Image'),request.get('animation'),request.get('rendering','smooth'))
        if action == 'begin_image':
            return self.images.begin(request.get('name','Image'),request.get('size'),request.get('width',256),request.get('height',256),request.get('animation'),request.get('rendering','panel'),request.get('fps',5))
        if action == 'image_part':return self.images.part(request.get('token'),request.get('offset'),request.get('data'))
        if action == 'finish_image':return self.images.finish(request.get('token'))
        if action == 'image_upload':return self.images.upload_status(request.get('token'))
        if action == 'cancel_image':return self.images.cancel(request.get('token'))
        if action == 'export_font':
            if self.background_blocked:raise ValueError('Font backup is paused during playback.')
            from .portable import export_face
            return export_face(request.get('font'),request.get('offset',0))
        if action == 'export_video':
            if self.background_blocked:raise ValueError('Video backup is paused during playback.')
            return self.video.export_part(request.get('id'),request.get('offset'))
        if action == 'export_image':
            return self.images.export(request.get('id', ''))
        if action == 'delete_image':
            with self.lock:
                self.images.remove(request.get('id', ''), self.config)
                return self.images.list(self.config)
        if action == 'preview':
            if self.background_blocked:raise ValueError('Preview is paused during playback.')
            c = validate(request.get('config', self.config))
            c=scene_layout(c,request.get('scene') or c['selectedScene'])
            elapsed=number(request.get('sceneTime',0),0,86400,'Preview scene time')
            duration=c['sceneDuration'] if request.get('finite',True) else None
            timestamp=number(request.get('timestamp',self.now()),0,4102444800,'Preview timestamp')
            weather=preview_data.sample_weather(c,request.get('sampleWeather'))
            sample=request.get('sampleSports')
            scores=preview_data.sample_scores(c,sample,timestamp)
            if request.get('samplesOnly'):
                return dict(weather=weather,sports=scores,timestamp=timestamp)
            if weather is None:weather=self.current_weather()
            if scores is not None and sample.get('board'):
                others=dict(c,widgets=[w for w in c['widgets'] if w['id']!=sample['board']])
                if any(w['type']=='scoreboard' or w.get('source')=='espn' for w in others['widgets']):
                    # Read the existing cache without advancing a streaming delay or fetching scores.
                    buffer=SportsDelay()
                    with self.lock:
                        for other in others['widgets']:
                            ident=other['id']
                            if not other.get('scoreboardStreaming'):continue
                            state=self.preview_sports_delay.states.get(ident) or self.sports_delay.states.get(ident)
                            if state:
                                # view updates queue membership and timestamps, never the stored payloads.
                                buffer.states[ident]=dict(state,queue=[dict(e) for e in state['queue']],
                                                          shown=state['shown'] and dict(state['shown']))
                    snapshot,_=buffer.view(others,*self.sports.playback_data(others),self.now())
                    cached=self.venues.view(others,preview_data.frame_scores(others,snapshot,timestamp))
                    scores=preview_data.board_sample(cached,scores,sample['board'])
            elif scores is None:
                scores=self.venues.view(c,preview_data.frame_scores(c,self.delayed_sports(c)[0],timestamp))
            scores=preview_data.with_demos(c,scores,request.get('demos'),timestamp)
            if self.background_blocked:raise ValueError('Preview is paused during playback.')
            frame=render(c,timestamp,weather,scores,self.images,elapsed,elapsed,duration,self.logos)
            stream = io.BytesIO()
            frame.save(stream, 'PNG')
            result=dict(png=base64.b64encode(stream.getvalue()).decode())
            if request.get('compare'):
                result.update(weather=weather,sports=scores,timestamp=timestamp)
            return result
        raise ValueError('Unknown clock action.')


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(20)
        try:
            line = self.rfile.readline(512*1024+1)
            if len(line) > 512*1024:
                raise ValueError('Request too large.')
            request = json.loads(line)
            if not isinstance(request, dict):
                raise ValueError('Invalid request.')
            result = dict(ok=True, data=self.server.clock.dispatch(request))
        except Exception as e:
            result = dict(ok=False, error=str(e)[:400])
        try:
            self.wfile.write(json.dumps(result,ensure_ascii=False,separators=(',',':')).encode()+b'\n')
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
    parser.add_argument('--espn-url', default='https://site.api.espn.com/apis/site/v2/sports')
    args = parser.parse_args()
    Path(args.run).mkdir(parents=True, exist_ok=True)
    lease = open(Path(args.run)/'service.lock', 'w')
    fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
    handler = logging.handlers.WatchedFileHandler(Path(args.logs)/'plugin-clock-plugin-fpp.log')
    logging.basicConfig(level=logging.INFO, handlers=[handler], format='%(asctime)s %(levelname)s %(message)s')
    clock = Clock(args.data, args.run, FPP(args.fpp_url), sports=Sports(Path(args.data)/'sports.json', base=args.espn_url))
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
