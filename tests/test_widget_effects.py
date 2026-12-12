"""Per-widget timing, exact transition masks and show-safe visible scene time."""
import copy
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
from clock.config import default_config,validate,widget
from clock.render import render,prepare,compose
from clock.service import Clock
from clock import widget_effects as fx
from test_clock import FakeFPP

ROOT=Path(__file__).resolve().parents[1]


def layout(**values):
    w=widget('line',0,0,64,32,color='#ff0000',**values)
    return validate(dict(default_config(),brightness=100,background='#000000',widgets=[w,widget('line',80,0,16,16,id='steady',color='#00ff00')]))


class WidgetEffects(unittest.TestCase):
    def test_each_widget_fades_independently_and_none_never_changes(self):
        c=layout(inTransition='fade',inSeconds=2,outTransition='fade',outSeconds=2,transitionEase='linear')
        for at,red in ((0,0),(.5,64),(1,128),(2,255),(6,255),(7,128),(8,0)):
            im=render(c,0,animation_time=at,scene_duration=8)
            self.assertEqual(im.getpixel((10,10)),(red,0,0),at)
            self.assertEqual(im.getpixel((85,5)),(0,255,0),at)

    def test_delay_and_display_window_include_in_and_out_times(self):
        w=layout(startDelay=2,displaySeconds=4,inTransition='fade',inSeconds=1,outTransition='fade',outSeconds=1)['widgets'][0]
        self.assertEqual([fx.timing(w,t,20)[0] for t in (0,2,3,4,5,6,19)],[0,1,2,2,3,4,4])
        self.assertEqual(fx.next_change(dict(widgets=[w]),0,20),2)
        self.assertEqual(fx.next_change(dict(widgets=[w]),3,20),2)
        short=dict(w,startDelay=0,displaySeconds=1,inSeconds=2,outSeconds=2)
        self.assertAlmostEqual(fx.timing(short,.25,20)[1],.5)
        self.assertEqual(fx.timing(short,.5,20)[0],3)
        late=dict(w,startDelay=30)
        self.assertEqual(fx.timing(late,1,20),(4,0.,'none'))

    def test_held_scene_does_not_fade_out_unless_widget_has_its_own_end(self):
        c=layout(inTransition='fade',inSeconds=1,outTransition='fade',outSeconds=1)
        self.assertEqual(render(c,0,animation_time=1000).getpixel((10,10)),(255,0,0))
        c['widgets'][0]['displaySeconds']=4
        self.assertEqual(render(c,0,animation_time=4).getpixel((10,10)),(0,0,0))
        self.assertEqual(render(c,0,animation_time=4).getpixel((85,5)),(0,255,0))

    def test_all_transition_types_are_clipped_and_reach_complete_endpoints(self):
        tile=Image.new('RGBA',(31,17),(80,140,220,153))
        for kind in fx.KINDS[1:]:
            w=dict(inTransition=kind,inSeconds=2,transitionEase='linear')
            self.assertIsNone(fx.apply(tile,w,0).getbbox(),kind)
            self.assertEqual(fx.apply(tile,w,2).tobytes(),tile.tobytes(),kind)
            middle=fx.apply(tile,w,1)
            self.assertEqual(middle.size,tile.size)
            self.assertIsNotNone(middle.getbbox(),kind)
            self.assertNotEqual(middle.tobytes(),tile.tobytes(),kind)
        for kind in ('iris','clock','dissolve'):self.assertLessEqual(fx.gradient(kind).width,64)
        self.assertEqual(fx.gradient.cache_info().maxsize,3)

    def test_finished_static_transitions_flatten_and_many_fades_are_allowed(self):
        widgets=[widget('line',i*2,0,2,8,id='fade'+str(i),inTransition='fade',inSeconds=1) for i in range(20)]
        c=validate(dict(default_config(),widgets=widgets))
        plan=prepare(c,0,scene_time=2,scene_duration=15)
        self.assertEqual(len(plan['layers']),1)
        self.assertIsInstance(plan['layers'][0],Image.Image)
        self.assertFalse(fx.moving(c,2,15))
        self.assertEqual(compose(plan,2,2,15).tobytes(),render(c,0,animation_time=2,scene_duration=15).tobytes())

    def test_validation_defaults_and_bad_times(self):
        c=validate(default_config());w=c['widgets'][0]
        self.assertFalse(fx.configured(w));self.assertEqual(w['inTransition'],'none')
        for key,bad in (('inTransition','everything'),('outTransition','invalid'),('inSeconds',121),('outSeconds',-1),('inSeconds',True),('startDelay',float('nan')),('displaySeconds',86401),('transitionEase','invalid'),('motionSpeed',81),('motionGap',257)):
            with self.subTest(key=key,bad=bad):
                with self.assertRaises(ValueError):layout(**{key:bad})

    @unittest.skipUnless(shutil.which('node'),'Node is needed to compare preview timing')
    def test_browser_and_player_agree_on_delays_short_windows_and_hold(self):
        rows=[]
        for delay,hold,in_time,out_time in ((0,0,1,1),(2,4,1,2),(0,1,4,3),(20,3,1,1),(0,0,0,0)):
            w=layout(startDelay=delay,displaySeconds=hold,inTransition='fade',inSeconds=in_time,outTransition='wipeLeft',outSeconds=out_time)['widgets'][0]
            for duration in (None,1,8):
                for at in (0,.1,.5,1,2,3,5,7.5,8,20,100):rows.append(dict(w=w,at=at,duration=duration))
        code="const fs=require('fs'),vm=require('vm');const context={window:{},Uint8Array,Map,Math};vm.runInNewContext(fs.readFileSync('assets/widget-effects.js','utf8'),context);const rows=JSON.parse(fs.readFileSync(0,'utf8'));console.log(JSON.stringify(rows.map(r=>context.window.TurtleEffects.timing(r.w,r.at,r.duration))));"
        actual=json.loads(subprocess.check_output(['node','-e',code],input=json.dumps(rows),text=True,cwd=ROOT))
        for row,value in zip(rows,actual):
            expected=fx.timing(row['w'],row['at'],row['duration']);self.assertEqual(value[0],expected[0]);self.assertAlmostEqual(value[1],expected[1]);self.assertEqual(value[2],expected[2])

    def test_all_text_motion_choices_keep_depth_and_support_four_directions(self):
        for motion in ('scrollLeft','scrollRight','scrollUp','scrollDown','flipHorizontal','flipVertical','spin'):
            c=validate(dict(default_config(),brightness=100,widgets=[widget('text',0,0,128,32,text='MERRY CHRISTMAS',font='pixel',fontSize=14,textDepth=2,textMotion=motion,motionSpeed=16,motionPeriod=4)]))
            frames=[render(c,0,animation_time=t).tobytes() for t in (0,.5,1,2,3)]
            self.assertGreater(len(set(frames)),1,motion)


class VisibleSceneTime(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.mono=0.;self.wall=1797080400.;self.fpp=FakeFPP()
        self.clock=Clock(self.root/'data',self.root/'run',self.fpp,lambda:self.wall,monotonic=lambda:self.mono)
        c=layout(inTransition='fade',inSeconds=2,outTransition='fade',outSeconds=1,transitionEase='linear')
        c.update(model='LED Panels',enabled=True,returnDelay=10)
        self.clock.configure(c);self.clock.tick()

    def advance(self,tick=False,seconds=.5):
        self.mono+=seconds;self.wall+=seconds
        self.clock.tick() if tick else self.clock.animate()

    def test_pause_and_return_delay_freeze_the_widgets_visible_time(self):
        self.advance(seconds=.5)
        self.fpp.current=dict(status=0,mode=8,current_sequence='show.fseq')
        self.advance(True,seconds=.5);paused=self.clock.scene_timing()[0]
        frames=len(self.fpp.frames)
        self.advance(True,seconds=200);self.assertEqual(self.clock.scene_timing()[0],paused)
        self.advance(seconds=20);self.assertEqual(len(self.fpp.frames),frames)
        self.fpp.current=dict(status=0,status_name='idle')
        self.advance(True,seconds=1);self.advance(True,seconds=10)
        self.assertEqual(self.clock.state['state'],'running')
        self.assertEqual(self.clock.scene_timing()[0],paused)
        self.advance(seconds=.5);self.assertAlmostEqual(self.clock.scene_timing()[0],paused+.5)

    def test_transition_frames_are_paced_and_settle_to_a_cached_static_frame(self):
        self.assertEqual(self.fpp.frames[-1][1][:3],bytes((0,0,0)))
        count=len(self.fpp.frames);self.advance(seconds=.1);self.assertEqual(len(self.fpp.frames),count)
        self.advance(seconds=.4);self.assertEqual(self.fpp.frames[-1][1][:3],bytes((64,0,0)))
        for _ in range(3):self.advance()
        self.assertEqual(self.fpp.frames[-1][1][:3],bytes((255,0,0)))
        self.assertFalse(self.clock.animation_needed())
        self.assertTrue(all(isinstance(layer,Image.Image) for layer in self.clock.render_plan['layers']))
        count=len(self.fpp.frames);self.advance(True,seconds=1);self.assertEqual(len(self.fpp.frames),count)

    def test_replay_restarts_the_selected_widgets_entrance(self):
        self.advance(seconds=3);self.assertGreater(self.clock.scene_timing()[0],2)
        self.clock.play_scenes(self.clock.config['selectedScene']);self.clock.tick()
        self.assertEqual(self.clock.scene_timing()[0],0)
        self.assertEqual(self.fpp.frames[-1][1][:3],bytes((0,0,0)))

    def test_cycle_exit_and_next_entrance_keep_steady_widgets_without_a_clear(self):
        c=layout(inTransition='fade',inSeconds=1,outTransition='fade',outSeconds=1,transitionEase='linear')
        first=dict(c['scenes'][0],duration=3)
        second=copy.deepcopy(first);second.update(id='next',name='Next',duration=4)
        for w in second['widgets']:w['id']+='next'
        second['widgets'][0]['color']='#0000ff'
        c.update(scenes=[first,second],playMode='cycle',enabled=True,model='LED Panels')
        self.clock.configure(c);self.clock.play_scenes();self.clock.tick()
        with patch.object(self.fpp,'status',wraps=self.fpp.status) as status,patch.object(self.fpp,'model',wraps=self.fpp.model) as model:
            self.advance(seconds=.5);self.assertEqual(self.fpp.frames[-1][1][:3],bytes((128,0,0)))
            self.advance(seconds=.5);self.assertEqual(self.fpp.frames[-1][1][:3],bytes((255,0,0)))
            self.assertAlmostEqual(self.clock.visual_deadline(self.mono),2)
            self.advance(seconds=1.5);self.assertEqual(self.fpp.frames[-1][1][:3],bytes((128,0,0)))
            self.advance(seconds=.5);self.assertEqual(self.clock.scene_player.current,'next')
            self.assertEqual(self.fpp.frames[-1][1][:3],bytes((0,0,0)))
            self.assertEqual(status.call_count,0);self.assertEqual(model.call_count,0)
        for _,rgb in self.fpp.frames:
            self.assertEqual(rgb[(5*128+85)*3:(5*128+85)*3+3],bytes((0,255,0)))
        self.assertEqual(self.fpp.releases,[])

    def test_preview_time_is_explicit_bounded_and_does_not_start_output(self):
        c=layout(inTransition='fade',inSeconds=2)
        frames=len(self.fpp.frames)
        self.assertIn('png',self.clock.dispatch(dict(action='preview',config=c,sceneTime=1.25)))
        self.assertEqual(len(self.fpp.frames),frames)
        with self.assertRaises(ValueError):self.clock.dispatch(dict(action='preview',config=c,sceneTime=-1))
