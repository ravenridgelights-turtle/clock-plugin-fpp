"""Load gates, media lifecycle, scoring visuals and native remote command contracts."""
import base64
import copy
import json
import shutil
import subprocess
import tempfile
import threading
import time
import unittest
from datetime import datetime,timezone
from pathlib import Path
from unittest.mock import patch
from PIL import Image,ImageChops
from clock.config import default_config,validate,widget
from clock.performance import FramePacer,PlayerIO
from clock.celebrations import Celebrations,TITLES,paint
from clock.remote import action,payload,host,peers,catalog
from clock.video import Video,url
from clock.render import render
from clock.sports import Sports,event_kind
from test_sports import game,wire,config

class PerformanceTests(unittest.TestCase):
 def test_20fps_target_adapts_to_cpu_budget_and_reports_observed_rate(self):
  at=[0];p=FramePacer(lambda:at[0])
  for _ in range(20):p.observe(.002,.004);at[0]+=.05
  self.assertAlmostEqual(p.interval(20),.05);self.assertAlmostEqual(p.snapshot(20)['renderFPS'],20)
  for _ in range(80):p.observe(.024,.03);at[0]+=.2
  self.assertGreaterEqual(p.interval(20),.053);self.assertLessEqual(p.snapshot(20)['effectiveLimit'],18.8)
 def test_read_worker_does_not_block_animation_and_status_expires_closed(self):
  class Fpp:
   def status(self):gate.wait(1);return dict(status=0)
   def model(self,name):return dict(Name=name,width=128,height=64)
  at=[1];gate=threading.Event();worker=PlayerIO(Fpp(),lambda:at[0]);start=time.monotonic();self.assertTrue(worker.refresh(True,'panels'));self.assertLess(time.monotonic()-start,.1)
  self.assertFalse(worker.refresh(True,'panels'))
  with self.assertRaises(RuntimeError):worker.snapshot('panels')
  gate.set();end=time.monotonic()+1
  while worker.busy and time.monotonic()<end:time.sleep(.002)
  self.assertEqual(worker.snapshot('panels')[1]['Name'],'panels');at[0]+=3
  with self.assertRaises(RuntimeError):worker.snapshot('panels')
  self.assertFalse(worker.refresh(False,'panels'))
 def test_explicit_start_waits_for_fresh_async_cache_without_return_delay(self):
  from clock.service import Clock
  from test_clock import FakeFPP
  with tempfile.TemporaryDirectory() as tmp:
   at=[1];c=Clock(Path(tmp)/'data',Path(tmp)/'run',FakeFPP(),monotonic=lambda:at[0]);c.configure(dict(default_config(),enabled=False,model='LED Panels',widgets=[]));c.async_player=True;c.enabled(True);c.tick();self.assertEqual(c.state['state'],'starting');self.assertFalse(c.resume_pending)
   c.player_io.status=dict(status=0,status_name='idle');c.player_io.status_at=at[0];c.player_io.name='LED Panels';c.player_io.model=c.fpp.model('LED Panels');c.player_io.model_at=at[0];c.tick();self.assertEqual(c.state['state'],'running');self.assertFalse(c.resume_pending)
 def test_next_scene_only_prepares_near_switch_and_never_during_show(self):
  from clock.service import Clock
  class Fpp:pass
  with tempfile.TemporaryDirectory() as tmp:
   at=[0];c=Clock(Path(tmp)/'data',Path(tmp)/'run',Fpp(),monotonic=lambda:at[0],now=lambda:1797292800)
   raw=validate(dict(default_config(),enabled=True,model='panels',widgets=[]));first=raw['scenes'][0];first['duration']=10;second=copy.deepcopy(first);second.update(id='second',name='Second');third=copy.deepcopy(first);third.update(id='third',name='Third');raw['scenes']+=[second,third];raw['playMode']='cycle';c.configure(raw);c.resume_pending=False;c.update_scene(True);c.state['state']='running'
   calls=[]
   with patch('clock.service.prepare',side_effect=lambda view,*args,**kw:calls.append(view['sceneDuration']) or {'sentinel':True}),patch('clock.service.compose'):
    c.prepare_next_scene();self.assertFalse(c.prefetch_busy);self.assertEqual(calls,[]);at[0]=8.5;c.prepare_next_scene();end=time.monotonic()+1
    while c.prefetch_busy and time.monotonic()<end:time.sleep(.002)
    self.assertEqual(c.prefetch['key'][0],'second');self.assertEqual(len(calls),1);at[0]=9.6;c.prepare_next_scene();self.assertEqual(len(calls),1);c.background_blocked=True;c.prefetch=None;at[0]=9.8;c.prepare_next_scene();self.assertIsNone(c.prefetch)
 def test_in_flight_lookahead_stops_between_steps_when_show_starts(self):
  from clock.service import Clock
  with tempfile.TemporaryDirectory() as tmp:
   at=[0];c=Clock(Path(tmp)/'data',Path(tmp)/'run',monotonic=lambda:at[0],now=lambda:1797292800)
   raw=validate(dict(default_config(),enabled=True,model='panels',widgets=[]))
   first=raw['scenes'][0];first['duration']=10
   raw['scenes'].append(dict(first,id='second',name='Second'));raw['playMode']='cycle'
   c.configure(raw);c.update_scene(True);c.state['state']='running';at[0]=9
   with patch.object(c.logos,'refresh',side_effect=lambda *_:setattr(c,'background_blocked',True)) as started,patch('clock.service.prepare') as load,patch('clock.service.compose') as render:
    c.prepare_next_scene();end=time.monotonic()+1
    while c.prefetch_busy and time.monotonic()<end:time.sleep(.002)
    started.assert_called_once();load.assert_not_called();render.assert_not_called()
    self.assertIsNone(c.prefetch);self.assertFalse(c.prefetch_busy)
 def test_show_pause_freezes_scene_and_suspends_asset_work(self):
  from test_return_delay import FakeFPP
  from clock.service import Clock
  with tempfile.TemporaryDirectory() as tmp:
   at=[0];fpp=FakeFPP();c=Clock(Path(tmp)/'data',Path(tmp)/'run',fpp,monotonic=lambda:at[0]);c.configure(dict(default_config(),enabled=True,model='LED Panels'));c.resume_pending=False
   fpp.status_value=dict(status=1,status_name='playing',current_sequence='Show.fseq') if hasattr(fpp,'status_value') else None
   with patch.object(fpp,'status',return_value=dict(status=1,status_name='playing',current_sequence='Show.fseq')):
    c.tick();self.assertTrue(c.background_blocked);self.assertTrue(c.sports.suspended);self.assertTrue(c.images.suspended);self.assertFalse(c.video.active);self.assertEqual(c.state['state'],'paused')

class CelebrationTests(unittest.TestCase):
 def setUp(self):self.c=config(celebrationEnabled=True);self.w=self.c['widgets'][0];self.visual=Celebrations();self.g=game();self.now=1797188400
 def report(self,events):return {'nfl:game':dict(at=self.now,value=dict(game=self.g,events=events))}
 def event(self,ident,kind='touchdown',score=7):return dict(id=ident,kind=kind,team='1',homeScore='0',awayScore=str(score))
 def test_start_baselines_then_touchdown_and_win_are_separate_and_bounded(self):
  old=self.event('old');self.visual.process(self.c,{'nfl':[self.g]},self.report([old]),self.now);self.assertNotIn('_celebrations',self.visual.view(self.c,{'nfl':[self.g]},self.now,0))
  self.g['away']['score']='7';new=self.event('new');self.visual.process(self.c,{'nfl':[self.g]},self.report([old,new]),self.now+1);shown=self.visual.view(self.c,{'nfl':[self.g]},self.now+1,1);self.assertEqual(shown['_celebrations'][self.w['id']]['kind'],'touchdown')
  self.g['state']='post';self.visual.process(self.c,{'nfl':[self.g]},self.report([old,new]),self.now+2);self.assertEqual(self.visual.queue[self.w['id']][0]['kind'],'win');shown=self.visual.view(self.c,{'nfl':[self.g]},self.now+9,9);self.assertEqual(shown['_celebrations'][self.w['id']]['kind'],'win')
  self.visual.reset();self.visual.process(self.c,{'nfl':[self.g]},self.report([old,new]),self.now+10);self.assertFalse(self.visual.queue.get(self.w['id']))
 def test_no_score_or_win_animation_for_other_team_or_tied_final(self):
  self.w['celebrationTeam']='follow';self.visual.process(self.c,{'nfl':[self.g]},self.report([]),self.now);self.g['home']['score']='7';self.visual.process(self.c,{'nfl':[self.g]},self.report([dict(self.event('other'),team='5')]),self.now+1);self.assertFalse(self.visual.queue.get(self.w['id']));self.g['away']['score']='7';self.g['state']='post';self.visual.process(self.c,{'nfl':[self.g]},self.report([]),self.now+2);self.assertFalse(any(e['kind']=='win' for e in self.visual.queue.get(self.w['id'],[])))
 def test_all_builtin_animations_move_at_small_and_large_panel_sizes(self):
  for kind in TITLES:
   for size in ((128,64),(384,192)):
    w=dict(self.w,w=size[0],h=size[1]);event=dict(kind=kind,team=self.g['away'],league={'goal':'nhl','run':'mlb','homeRun':'mlb','twoPointer':'nba','threePointer':'nba','freeThrow':'nba'}.get(kind,'nfl'),duration=7);a=Image.new('RGBA',size);b=a.copy();paint(a,w,event,.3);paint(b,w,event,3);self.assertIsNotNone(ImageChops.difference(a.convert('RGB'),b.convert('RGB')).getbbox(),kind)
 def test_custom_widgets_validate_render_tokens_and_forbid_recursive_actions(self):
  custom=dict(width=60,height=48,widgets=[widget('text',0,0,60,24,text='{event} {team}',color='#ff00ff'),widget('shape',20,26,20,20,id='star')]);self.w['celebrationCustom']=custom;self.w['celebrationStyle']='custom';c=validate(self.c);event=dict(kind='win',team=self.g['away'],league='nfl',sceneStart=0,duration=10);im=render(c,self.now,scores={'nfl':[self.g],'_celebrations':{self.w['id']:event}},animation_time=1);self.assertIn((255,0,255),im.getdata())
  custom['widgets']=[widget('scoreboard',0,0,60,48)]
  with self.assertRaises(ValueError):validate(self.c)
 def test_win_without_cached_logo_labels_the_team_once(self):
  event=dict(kind='win',team=self.g['away'],league='nfl',duration=10)
  with patch('clock.render.paint_text') as draw:
   paint(Image.new('RGBA',(128,64)),self.w,event,1)
   labels=[call.args[1] for call in draw.call_args_list];self.assertEqual(labels.count('ATL'),1)
 def test_custom_team_logo_uses_normal_widget_visibility_and_fade(self):
  self.w.update(celebrationStyle='custom',celebrationCustom=dict(width=60,height=48,widgets=[widget('image',0,0,60,48,celebrationTeamLogo=True,startDelay=1,inTransition='fade',inSeconds=1)]))
  event=dict(kind='win',team=self.g['away'],league='nfl',duration=10)
  a=Image.new('RGBA',(128,64));b=a.copy();paint(a,self.w,event,.5);paint(b,self.w,event,2.5);self.assertNotEqual(a.tobytes(),b.tobytes())
 def test_changing_streaming_delay_baselines_the_current_score(self):
  from clock.score_events import ScoreEvents
  with tempfile.TemporaryDirectory() as tmp:
   c=config(celebrationEnabled=True,scoreboardActions=True,scoreActions={'touchdown':dict(sequence='TD')});events=ScoreEvents(Path(tmp)/'events.json');sent=[];self.visual.process(c,{'nfl':[self.g]},self.report([]),self.now);events.process(c,{'nfl':[self.g]},self.report([]),self.now,False,sent.append)
   c['widgets'][0].update(scoreboardStreaming=True,scoreboardDelay=45);self.g['away']['score']='7';report=self.report([self.event('previous')]);events.process(c,{'nfl':[self.g]},report,self.now+1,False,sent.append);self.visual.process(c,{'nfl':[self.g]},report,self.now+1);self.assertFalse(sent);self.assertFalse(self.visual.queue.get(self.w['id']))
 def test_extra_point_has_its_own_official_event_kind(self):self.assertEqual(event_kind('nfl',dict(type=dict(text='Extra Point Good'))),'extraPoint')
 def test_visual_only_details_fetch_at_baseline_and_score_change_not_each_tick(self):
  with tempfile.TemporaryDirectory() as tmp:
   calls=[];at=[self.now]
   def fetch(league,resource):
    calls.append(resource);return dict(header=wire(self.g),scoringPlays=[]) if resource.startswith('summary') else dict(events=[wire(self.g)])
   s=Sports(Path(tmp)/'sports.json',now=lambda:at[0],fetch=fetch)
   def wait():
    end=time.monotonic()+2
    while s.busy and time.monotonic()<end:time.sleep(.002)
   s.refresh(self.c);wait();self.assertEqual(len(calls),2);at[0]+=15;s.refresh(self.c);wait();self.assertEqual(len(calls),3);self.g['away']['score']='7';at[0]+=15;s.refresh(self.c);wait();self.assertEqual(len(calls),5)

class RemoteTests(unittest.TestCase):
 def test_native_fpp106_command_argument_order_and_target_validation(self):
  a=action(dict(sequence='Patio',actionType='effect',host='192.168.4.86',startChannel=100,loop=False,background=True,ifNotRunning=True,model='Patio'))
  self.assertEqual(payload(a),dict(command='Effect Start',args=['Patio','100','false','true','true','Patio'],multisyncCommand=False))
  a['actionType']='fseqEffect';self.assertEqual(payload(a)['args'],['Patio.fseq','false','true','true']);a['actionType']='sequence';self.assertEqual(payload(a)['command'],'Start Playlist')
  for bad in ('http://example.com','user@192.168.1.2','foo/bar','localhost:99999'):
   with self.assertRaises(ValueError):host(bad)
 def test_discovery_is_a_passive_fpp_peer_list_and_catalog_uses_public_apis(self):
  class Fpp:
   def request(self,path):
    calls.append(path);return {'systems':[dict(address='192.168.1.2',hostname='Patio')]} if 'multiSyncSystems' in path else ['Lights']
  calls=[];f=Fpp();self.assertEqual(peers(f),[dict(host='192.168.1.2',name='Patio')]);self.assertEqual(catalog(f)['effects'],['Lights']);self.assertIn('/api/effects',calls)

class VideoTests(unittest.TestCase):
 def test_video_validation_limits_and_url_protocols(self):
  c=validate(dict(default_config(),animationFPS=20,widgets=[widget('video',0,0,128,64,videoSource='url',videoUrl='rtsp://192.168.1.2/live',videoLive=True)]));self.assertEqual(c['animationFPS'],20)
  with self.assertRaises(ValueError):validate(dict(default_config(),widgets=[widget('video',0,0,60,64),widget('video',65,0,60,64,id='other')]))
  for bad in ('file:///etc/passwd','ftp://example.com/movie','javascript:alert(1)'):
   with self.assertRaises(ValueError):url(bad)
  with tempfile.TemporaryDirectory() as tmp:
   v=Video(tmp);self.assertFalse(v.active)
   with self.assertRaises(ValueError):v.path('fpp:../secret.mp4')
   job=v.begin('clip.mp4',3);v.part(job['token'],0,base64.b64encode(b'abc').decode());v.cancel(job['token']);self.assertFalse(list(Path(tmp).glob('*.part')))
 @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg not installed locally; CI exercises real decoder')
 def test_real_decoder_upload_loop_and_stop_have_one_latest_frame(self):
  with tempfile.TemporaryDirectory() as tmp:
   source=Path(tmp)/'fixture.mp4';subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=red:s=64x32:r=20','-t','0.3','-threads','1','-pix_fmt','yuv420p',str(source)],check=True)
   v=Video(Path(tmp)/'library');raw=source.read_bytes();job=v.begin('clip.mp4',len(raw));v.part(job['token'],0,base64.b64encode(raw).decode());result=v.finish(job['token']);w=dict(id='video',w=64,h=32,videoFile=result['id'],videoLoop=True,videoSource='file',fit='contain');v.show(w,20)
   entry=v.files(all_files=True)[0]
   self.assertEqual((entry['width'],entry['height']),(64,32));self.assertGreater(entry['duration'],0)
   end=time.monotonic()+5
   while v.latest is None and time.monotonic()<end:time.sleep(.01)
   self.assertIsNotNone(v.latest,v.error);self.assertEqual(v.latest.size,(64,32));old=v.worker;v.show(w,20);self.assertIs(v.worker,old);v.stop();old.join(2);self.assertFalse(old.is_alive());self.assertIsNone(v.latest)
