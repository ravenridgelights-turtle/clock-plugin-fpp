"""Exercise the real shared-memory protocol, backpressure and a slow HTTP path."""
import copy
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import http.client
import json
import os
from pathlib import Path
import statistics
import struct
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from PIL import Image,ImageChops

from clock.config import default_config,validate,widget
from clock.frame_output import HEADER,PREFIX,SharedFrame
from clock.fpp import FPP
from clock.performance import FramePacer,Resources
from clock.render import prepare,compose
from clock.service import Clock


def create_buffer(root,name='LED Panels',width=128,height=64,bpp=3):
    path=Path(root)/(PREFIX+name.replace('/','_'))
    path.write_bytes(HEADER.pack(width,height,bpp<<8)+bytes(width*height*bpp+4))
    return path


class LocalFPP(FPP):
    def __init__(self,root,slow=.15):
        super().__init__('http://127.0.0.1:9800',shm_root=root)
        self.paths=[];self.slow=slow;self.overlay=dict(Name='LED Panels',width=128,height=64,isActive=0,effectRunning=False);self.playing=False
    def request(self,path,data=None,method='GET',binary=False):
        self.paths.append(path)
        if path=='/api/fppd/status':return dict(status=1 if self.playing else 0,status_name='playing' if self.playing else 'idle')
        if path.endswith('/mmap'):
            create_buffer(self.shm_root);return dict(Status='OK')
        if path.endswith('/state'):self.overlay['isActive']=data['State'];return dict(Status='OK')
        if path.endswith('/clear'):return dict(Status='OK')
        if '/data?' in path:time.sleep(self.slow);self.overlay['isActive']=1;return dict(Status='OK')
        return copy.deepcopy(self.overlay)


class SharedOutputTests(unittest.TestCase):
    def test_publish_a_whole_frame_then_wait_for_consumer_ack(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=create_buffer(tmp,width=4,height=2);writer=SharedFrame(tmp,'LED Panels',(4,2));red=bytes((255,0,0))*8;blue=bytes((0,0,255))*8
            try:
                self.assertTrue(writer.write(red));self.assertEqual(path.read_bytes()[12:36],red);self.assertEqual(writer.flags(),(3<<8)|1)
                self.assertFalse(writer.write(blue));self.assertEqual(path.read_bytes()[12:36],red,'A pending frame must never be torn by a second producer write')
                writer.store(writer.pointer,3<<8,3)
                self.assertTrue(writer.write(blue));self.assertEqual(writer.consumed,1);self.assertEqual(path.read_bytes()[12:36],blue)
            finally:writer.close()
            self.assertTrue(path.exists(),'Only FPP owns/unlinks this shared buffer')
    def test_slashes_follow_fpp_normalization_without_directory_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=create_buffer(tmp,'Area/../Top',4,2);writer=SharedFrame(tmp,'Area/../Top',(4,2));self.assertEqual(writer.path,path);writer.close()
    def test_wrong_geometry_format_or_symlink_cannot_be_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=create_buffer(tmp,width=4,height=2)
            with self.assertRaises(ValueError):SharedFrame(tmp,'LED Panels',(8,2))
            path=create_buffer(tmp,width=4,height=2,bpp=4)
            with self.assertRaises(ValueError):SharedFrame(tmp,'LED Panels',(4,2))
            path.unlink();other=Path(tmp)/'other';other.write_bytes(bytes(40));path.symlink_to(other)
            with self.assertRaises(OSError):SharedFrame(tmp,'LED Panels',(4,2))
            self.assertEqual(other.read_bytes(),bytes(40))
    def test_fpp_restart_replacement_is_detected_before_a_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=create_buffer(tmp,width=4,height=2);writer=SharedFrame(tmp,'LED Panels',(4,2));path.unlink();create_buffer(tmp,width=4,height=2)
            try:
                with self.assertRaises(ValueError):writer.write(bytes(24))
                self.assertEqual(path.read_bytes()[12:36],bytes(24))
            finally:writer.close()
    def test_frames_reuse_mapping_instead_of_slow_http_puts(self):
        with tempfile.TemporaryDirectory() as tmp:
            fpp=LocalFPP(tmp);frame=Image.new('RGB',(128,64),'red')
            try:
                for _ in range(20):
                    self.assertTrue(fpp.frame('LED Panels',frame));fpp.writer.store(fpp.writer.pointer,3<<8,3)
                self.assertEqual(sum(p.endswith('/mmap') for p in fpp.paths),1);self.assertEqual(sum(p.endswith('/state') for p in fpp.paths),1);self.assertFalse(any('/data?' in p for p in fpp.paths));self.assertEqual(fpp.output_status()['transport'],'shared-memory')
                fpp.frame('LED Panels',frame);fpp.overlay['isActive']=0;self.assertFalse(fpp.frame_ready(activate=True));self.assertEqual(fpp.overlay['isActive'],1,'An observed disabled model must be enabled again, including with a pending frame');fpp.writer.store(fpp.writer.pointer,3<<8,3);self.assertTrue(fpp.frame_ready())
                fpp.release('LED Panels');self.assertIsNone(fpp.writer)
            finally:fpp.close_frame_writer()
    def test_api_fallback_and_missing_atomics_preserve_display(self):
        with tempfile.TemporaryDirectory() as tmp:
            fpp=LocalFPP(tmp,slow=0)
            with patch('clock.frame_output.atomics',side_effect=OSError('Unavailable')):
                self.assertTrue(fpp.frame('LED Panels',Image.new('RGB',(128,64))));self.assertEqual(fpp.output_status()['transport'],'http');self.assertTrue(any('/data?' in p for p in fpp.paths))
                self.assertTrue(fpp.frame('LED Panels',Image.new('RGB',(128,64))));self.assertEqual(sum(p.endswith('/mmap') for p in fpp.paths),1,'Do not re-probe an unavailable transport every frame')
    def test_remote_players_never_open_a_local_mapping(self):
        fpp=FPP('http://192.0.2.10');self.assertIsNone(fpp.shm_root);self.assertFalse(fpp.local_output)
    def test_unwritable_shared_buffer_uses_one_persistent_local_http_connection(self):
        requests=[];ports=set();fail=[False]
        class Handler(BaseHTTPRequestHandler):
            protocol_version='HTTP/1.1'
            def log_message(self,*args):pass
            def do_PUT(self):
                requests.append((self.path,self.rfile.read(int(self.headers['Content-Length']))));ports.add(self.client_address[1]);body=json.dumps({'Status':'ERROR' if fail[0] else 'OK'}).encode();self.send_response(503 if fail[0] else 200);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever);thread.start();real_connection=http.client.HTTPConnection;fpp=FPP();frame=Image.new('RGB',(4,2),'red')
        try:
            with patch.object(fpp,'request',return_value={'Status':'OK'}) as public,patch('clock.frame_output.SharedFrame',side_effect=PermissionError('FPP buffer is read-only')),patch('clock.fpp.http.client.HTTPConnection',side_effect=lambda *a,**kw:real_connection('127.0.0.1',server.server_port,timeout=.5)):
                self.assertTrue(fpp.frame('LED Panels',frame));self.assertTrue(fpp.frame('LED Panels',frame));self.assertEqual(fpp.transport,'fpp-http');self.assertEqual(len(ports),1);self.assertTrue(all(path.startswith('/api/overlays/model/LED%20Panels/data?') and data==frame.tobytes() for path,data in requests));self.assertEqual(public.call_count,1)
                fail[0]=True;self.assertTrue(fpp.frame('LED Panels',frame));self.assertEqual(fpp.transport,'http');self.assertIn('/data?',public.call_args.args[0]);self.assertIsNone(fpp.output_connection)
                self.assertTrue(fpp.frame('LED Panels',frame));self.assertEqual(len(requests),3,'Do not retry a failed persistent transport every frame')
        finally:fpp.close_frame_writer();server.shutdown();server.server_close();thread.join(1)
    def test_waiting_for_fpp_does_not_redraw_or_shift_the_frame_schedule(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);at=[1.0];fpp=LocalFPP(root);clock=Clock(root/'data',root/'run',fpp,monotonic=lambda:at[0],now=lambda:1797292800+at[0])
            clock.configure(dict(default_config(),model='LED Panels',enabled=True,animationFPS=20,widgets=[widget('ticker',0,0,128,10,text='FINCH LANDING',speed=40)]));clock.tick();first=clock.next_frame_at;frames=clock.state['frames'];at[0]=first+.002
            try:
                with patch('clock.service.compose',side_effect=AssertionError('Do not render into a busy buffer')):clock.output_frame(clock.now(),refresh=False)
                self.assertIsNotNone(clock.frame_retry);self.assertEqual(clock.state['frames'],frames)
                fpp.writer.store(fpp.writer.pointer,3<<8,3);at[0]+=.004;clock.output_frame(clock.now(),refresh=False)
                self.assertEqual(clock.state['frames'],frames+1);self.assertAlmostEqual(clock.next_frame_at,first+.05,places=5)
            finally:fpp.close_frame_writer()


class PacingAndPreparationTests(unittest.TestCase):
    def test_scene_load_does_not_reduce_following_animation_rate(self):
        now=[0];p=FramePacer(lambda:now[0]);p.preparation(.5,.1)
        for _ in range(12):p.observe(.003,.004,.001);now[0]+=.05
        self.assertEqual(p.interval(20),.05);self.assertEqual(p.snapshot(20)['prepareMilliseconds'],500)
        p.observe(.2,.5,.001);now[0]+=.05
        self.assertEqual(p.interval(20),.05,'One incidental stall must not cause seconds of slow subsequent animation')
    def test_rendered_and_handed_off_fps_are_distinct(self):
        now=[0];p=FramePacer(lambda:now[0])
        for i in range(80):p.observe(.001,.002,.001,accepted=i%2==0);now[0]+=.05
        state=p.snapshot(20);self.assertEqual(state['renderFPS'],20);self.assertEqual(state['outputFPS'],10);self.assertEqual(state['limiting'],'FPP buffer busy')
    def test_gap_summary_separates_an_isolated_hitch_from_normal_frame_spacing(self):
        now=[0];p=FramePacer(lambda:now[0])
        for i in range(40):
            now[0]+=.15 if i==10 else .05
            p.observe(.001,.002,.001,changed=i%2==0)
        report=p.snapshot(20)
        self.assertEqual((report['p95RenderGapMilliseconds'],report['maxRenderGapMilliseconds']),(50,150))
        self.assertEqual((report['maxOutputGapMilliseconds'],report['outputGapSamples']),(200,19))
        now[0]+=6
        self.assertEqual(p.snapshot(20)['renderGapSamples'],0)
        self.assertEqual(p.snapshot(20)['maxOutputGapMilliseconds'],0)
    def test_cgroup_throttling_is_reported_and_old_service_quota_is_visible(self):
        now=[0]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'cpu.max').write_text('15000 100000');(root/'cpu.stat').write_text('usage_usec 100\nnr_throttled 3\nthrottled_usec 100\n');r=Resources(lambda:now[0],root);self.assertEqual(r.snapshot()['cpuLimitPercent'],15)
            now[0]=1;(root/'cpu.stat').write_text('usage_usec 150100\nnr_throttled 5\nthrottled_usec 250100\n');state=r.snapshot();self.assertEqual(state['cpuUsedPercent'],15);self.assertEqual(state['cpuThrottledPercent'],25)
    def test_fading_static_artwork_is_rasterized_once_and_reused_at_settle(self):
        import clock.render as renderer
        c=validate(dict(default_config(),brightness=100,widgets=[widget('clock',0,0,128,64,font='sansItalic',inTransition='fade',inSeconds=2)]))
        with patch('clock.render._paint_widget',wraps=renderer._paint_widget) as draw:
            plan=prepare(c,1797300000,scene_time=.1,scene_duration=15)
            for i in range(20):compose(plan,.1+i*.08,.1+i*.08,15)
            settled=prepare(c,1797300000,scene_time=2.1,scene_duration=15,previous=plan);compose(settled,2.1,2.1,15)
            self.assertEqual(draw.call_count,1,'Fade/slide transforms should reuse the static text/clock raster')
            self.assertLessEqual(sum(im.width*im.height for im in plan['baseTiles'].values()),1048576)
    def test_disabled_auto_scenes_do_not_keep_polling_when_management_is_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Clock(Path(tmp)/'data',Path(tmp)/'run');raw=validate(dict(default_config(),widgets=[]));other=copy.deepcopy(raw['scenes'][0]);other.update(id='game',enabled=False,autoGame=dict(league='nhl',id='game'));other['widgets']=[widget('scoreboard',0,0,128,64,id='board',scoreboardLeague='nhl',scoreboardGame='game')];raw['scenes'].append(other);c.configure(raw)
            source=c.sports_config();self.assertFalse(source['widgets']);self.assertFalse(c.sports.refresh(source,preview=True))
            raw['liveScenes'].update(enabled=True,leagues=['nhl']);c.configure(raw);source=c.sports_config()
            from clock.sports import pins_from
            self.assertFalse(source['widgets']);self.assertIn('game',pins_from(source)['nhl'],'Managed disabled games need final metadata for automatic expiry');self.assertFalse(next(s for s in source['scenes'] if s.get('autoGame'))['widgets'])
    def test_non_sports_scene_does_not_copy_or_serialize_historical_scores(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Clock(Path(tmp)/'data',Path(tmp)/'run');view=validate(dict(default_config(),widgets=[widget('ticker',0,0,128,10,source='custom',text='WELCOME')]))
            with patch.object(c,'delayed_sports',side_effect=AssertionError('Unneeded sports read')):self.assertEqual(c.frame_sources(view)[1],{})


class ContinuousOutputTests(unittest.TestCase):
    def test_20fps_across_scene_switches_without_per_frame_http_or_show_frames(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);fpp=LocalFPP(root);clock=Clock(root/'data',root/'run',fpp)
            config=validate(dict(default_config(),model='LED Panels',enabled=True,brightness=100,animationFPS=20,returnDelay=0,widgets=[widget('ticker',0,0,128,10,text='WELCOME TO FINCH LANDING',speed=40),widget('clock',0,12,128,52,font='seven')]))
            config['scenes'][0]['duration']=2;other=copy.deepcopy(config['scenes'][0]);other.update(id='second',name='Second');other['widgets'][0].update(id='ticker2',text='TUNE TO 89.3 FM');other['widgets'][1]['id']='clock2';config['scenes'].append(other);config['playMode']='cycle';clock.configure(config)
            consumed=[];done=threading.Event()
            def consume():
                while not done.wait(.05):
                    with clock.lock:
                        writer=fpp.writer
                        if writer and fpp.overlay['isActive'] and writer.flags()&1:
                            consumed.append(time.monotonic());writer.store(writer.pointer,3<<8,3)
            # A nontrivial CPU cost exposes the old 12% pacing ceiling even on
            # a fast runner. This is synthetic slow-device work, not a claim
            # about measured PocketBeagle performance.
            from clock import service
            real_compose=service.compose
            def slow_compose(*args,**kw):
                started=time.thread_time();frame=real_compose(*args,**kw)
                while time.thread_time()-started<.012:pass
                return frame
            patched=patch('clock.service.compose',side_effect=slow_compose);patched.start()
            consumer=threading.Thread(target=consume);runner=threading.Thread(target=clock.loop);consumer.start();runner.start()
            try:
                deadline=time.monotonic()+3
                while len(consumed)<3 and time.monotonic()<deadline:time.sleep(.01)
                self.assertGreaterEqual(len(consumed),3,clock.state);start=len(consumed);time.sleep(2.5);samples=consumed[start:]
                self.assertGreater(len(samples),35,clock.snapshot(False)['performance']);gaps=[b-a for a,b in zip(samples,samples[1:])];self.assertLess(statistics.median(gaps),.075);self.assertLess(max(gaps),.3)
                self.assertFalse(any('/data?' in p for p in fpp.paths));fpp.playing=True;deadline=time.monotonic()+3
                while clock.state['state']!='paused' and time.monotonic()<deadline:time.sleep(.01)
                self.assertEqual(clock.state['state'],'paused');frames=clock.state['frames'];time.sleep(.15);self.assertEqual(clock.state['frames'],frames)
            finally:
                clock.running=False;clock.wake.set();runner.join(3);done.set();consumer.join(1);fpp.close_frame_writer();patched.stop()
