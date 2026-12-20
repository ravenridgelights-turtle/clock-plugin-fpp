"""Scene migration, ordered playback, show priority, and independent countdowns."""
import copy
import tempfile
import unittest
from datetime import datetime,timezone
from pathlib import Path

from clock.config import default_config,validate,widget,scene_layout,scene_widgets
from clock.scenes import ScenePlayer
from clock.service import Clock
from test_clock import FakeFPP


def collection():
    raw=default_config()
    raw.update(widgets=[],model='LED Panels',enabled=True,playMode='cycle',scenes=[
        dict(id='one',name='Morning',duration=3,day=True,night=False,background='#ff0000',widgets=[]),
        dict(id='two',name='Always',duration=7,day=True,night=True,background='#00ff00',widgets=[]),
        dict(id='three',name='Evening',duration=5,day=False,night=True,background='#0000ff',widgets=[]),
        dict(id='off',name='Disabled',duration=1,enabled=False,day=True,night=True,widgets=[])
    ],selectedScene='one')
    raw['background']='#ff0000'
    return validate(raw)


class SceneConfig(unittest.TestCase):
    def test_old_layout_migrates_without_losing_the_design(self):
        raw=default_config();raw['widgets'][1]['color']='#123456'
        c=validate(raw)
        self.assertEqual(c['version'],2)
        self.assertEqual(c['scenes'][0]['widgets'],c['widgets'])
        self.assertIs(c['scenes'][0]['widgets'],c['widgets'])
        self.assertEqual(c['widgets'][1]['color'],'#123456')
        self.assertEqual(validate(c),c)

    def test_selected_view_changes_do_not_replace_other_scenes(self):
        c=collection();c['widgets']=[widget('text',0,0,50,8,text='DAY')]
        c=validate(c)
        self.assertEqual(c['scenes'][0]['widgets'][0]['text'],'DAY')
        self.assertEqual(scene_layout(c,'two')['background'],'#00ff00')
        self.assertEqual(scene_layout(c,'two')['widgets'],[])
        self.assertEqual(len(c['scenes']),4)

    def test_more_than_one_day_night_and_both_flags_are_valid(self):
        c=collection();c['dayNight']['enabled']=True
        self.assertEqual(sum(s['day'] and s['enabled'] for s in c['scenes']),2)
        self.assertEqual(sum(s['night'] and s['enabled'] for s in c['scenes']),2)
        self.assertEqual(validate(c),c)

    def test_duplicate_widget_ids_and_invalid_duration_are_rejected(self):
        c=collection();c['widgets']=[widget('text',0,0,50,8)]
        c['scenes'][1]['widgets']=copy.deepcopy(c['widgets'])
        with self.assertRaisesRegex(ValueError,'unique across scenes'):validate(c)
        for duration in (0,86401,True,float('nan')):
            c=collection();c['scenes'][1]['duration']=duration
            with self.assertRaises(ValueError):validate(c)

    def test_disabled_scenes_keep_their_data_and_leave_runtime_widgets(self):
        c=collection();c['scenes'][-1]['widgets']=[widget('text',0,0,50,8,id='disabled_text',text='KEEP ME')]
        c=validate(c)
        self.assertIn('disabled_text',[w['id'] for w in scene_widgets(c)])
        self.assertNotIn('disabled_text',[w['id'] for w in scene_widgets(c,True)])


class SceneTiming(unittest.TestCase):
    def setUp(self):self.c=collection();self.player=ScenePlayer()

    def test_cycle_respects_saved_order_and_each_duration(self):
        for at,ident,remaining in ((0,'one',3),(2,'one',1),(3,'two',7),(9,'two',1),(10,'three',5),(15,'one',3)):
            self.assertEqual(self.player.choose(self.c,at,visible=True),ident)
            self.assertEqual(self.player.remaining,remaining)

    def test_pause_freezes_duration_and_wall_clock_is_irrelevant(self):
        self.player.choose(self.c,100,visible=True)
        self.player.choose(self.c,101,visible=False)
        self.assertEqual(self.player.remaining,2)
        self.player.choose(self.c,10000,visible=False)
        self.player.choose(self.c,10001,visible=True)
        self.assertEqual(self.player.remaining,2)
        self.assertEqual(self.player.choose(self.c,10003,visible=True),'two')

    def test_late_tick_skips_whole_rotations_without_looping(self):
        self.player.choose(self.c,0,visible=True)
        self.assertEqual(self.player.choose(self.c,150000010,visible=True),'three')
        self.assertEqual(self.player.remaining,5)

    def test_multiple_day_scenes_and_night_scenes_use_separate_pools(self):
        self.c['dayNight']['enabled']=True
        self.assertEqual(self.player.choose(self.c,0,{'phase':'day'},True),'one')
        self.assertEqual(self.player.choose(self.c,3,{'phase':'day'},True),'two')
        self.assertEqual(self.player.choose(self.c,4,{'phase':'night'},True),'two')
        self.assertEqual(self.player.choose(self.c,11,{'phase':'night'},True),'three')
        self.assertEqual(self.player.choose(self.c,16,{'phase':'night'},True),'two')

    def test_single_scene_holds_even_when_another_scene_is_selected_in_editor(self):
        self.c.update(playMode='single',singleScene='three',selectedScene='one')
        self.c['dayNight']['enabled']=True
        self.assertEqual(self.player.choose(self.c,0,{'phase':'day'},True),'three')
        self.assertEqual(self.player.choose(self.c,100000,{'phase':'day'},True),'three')
        self.assertIsNone(self.player.snapshot(100000)['remaining'])

    def test_unavailable_solar_or_empty_pool_waits_without_guessing(self):
        self.c['dayNight']['enabled']=True
        self.assertIsNone(self.player.choose(self.c,0,{'phase':None,'error':'Set FPP location.'},True))
        self.assertEqual(self.player.error,'Set FPP location.')
        for s in self.c['scenes']:s['night']=False
        self.assertIsNone(self.player.choose(self.c,1,{'phase':'night'},True))
        self.assertIn('No enabled night scenes',self.player.error)


class SceneService(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name);self.at=1797080400.;self.mono=0.;self.fpp=FakeFPP()
        self.clock=Clock(self.root/'data',self.root/'run',self.fpp,lambda:self.at,monotonic=lambda:self.mono)
        self.clock.configure(collection())

    def advance(self,seconds):self.at+=seconds;self.mono+=seconds;self.clock.tick()

    def test_live_poll_omits_the_whole_scene_collection(self):
        self.clock.tick()
        live=self.clock.dispatch(dict(action='live'))
        self.assertEqual(live['config'],dict(enabled=True))
        self.assertEqual(live['scene']['id'],'one')
        self.assertNotIn('scenes',live['config'])

    def test_renders_one_scene_and_survives_remote_show_and_return_delay(self):
        self.clock.tick();self.assertEqual(self.fpp.frames[-1][1][:3],bytes((178,0,0)))
        self.advance(3);self.assertEqual(self.clock.scene_player.current,'two')
        self.assertEqual(self.clock.output_metrics()['lastSwitchGapMilliseconds'],3000)
        self.fpp.current=dict(status=0,mode=8,current_sequence='remote.fseq')
        self.advance(1);remaining=self.clock.scene_player.remaining
        self.advance(200);self.assertEqual(self.clock.scene_player.remaining,remaining)
        self.fpp.current=dict(status=0,status_name='idle')
        self.advance(1);self.assertEqual(self.clock.state['state'],'paused')
        self.advance(9);self.assertEqual(self.clock.scene_player.remaining,remaining)
        self.advance(1);self.assertEqual(self.clock.state['state'],'running')
        self.assertEqual(self.clock.scene_player.remaining,remaining)
        metrics=self.clock.output_metrics()
        self.assertEqual(metrics['framesWhilePaused'],0)
        self.assertEqual(metrics['lastPauseSeconds'],211)
        self.assertEqual(metrics['lastIdleSeconds'],10)
        self.assertEqual(metrics['sceneSwitches'],1)

    def test_nested_second_template_wakes_only_visible_labels(self):
        view=scene_layout(self.clock.config,'one')
        part=dict(text='{SECOND}',visible=True)
        view['widgets']=[dict(type='clock',seconds=False,textStyles={'hour':part})]
        def stamp(delta):
            return self.clock.render_key(view,'one',self.at+delta,{},{})
        self.assertNotEqual(stamp(0),stamp(1))
        part['visible']=False
        self.assertEqual(stamp(0),stamp(1))

    def test_manual_play_and_cycle_commands_survive_saved_editor_selection(self):
        self.clock.dispatch(dict(action='play_scene',id='three'));self.clock.tick()
        self.assertEqual(self.clock.scene_player.current,'three')
        self.assertEqual(self.clock.config['selectedScene'],'one')
        self.advance(20);self.assertEqual(self.clock.scene_player.current,'three')
        self.clock.dispatch(dict(action='play_scenes'));self.clock.tick()
        self.assertEqual(self.clock.scene_player.current,'one')
        self.advance(3);self.assertEqual(self.clock.scene_player.current,'two')
        with self.assertRaisesRegex(ValueError,'Enable this scene'):self.clock.dispatch(dict(action='play_scene',id='off'))

    def test_countdown_in_another_enabled_scene_fires_once_without_scene_rearming(self):
        c=copy.deepcopy(self.clock.config)
        c['scenes'][2]['widgets']=[widget('countdown',0,0,128,32,id='event',target=datetime.fromtimestamp(self.at+2,timezone.utc).isoformat(),trigger=True,sequence='New Year')]
        self.clock.configure(c);self.clock.tick();self.advance(2)
        self.assertEqual(self.fpp.plays,['New Year'])
        c=copy.deepcopy(self.clock.config);c['scenes'][2]['background']='#222222'
        self.clock.configure(c);self.advance(20)
        self.assertEqual(self.fpp.plays,['New Year'])
        self.assertEqual(self.clock.events['event']['state'],'fired')

    def test_countdowns_in_disabled_scenes_do_not_start_playback(self):
        c=copy.deepcopy(self.clock.config)
        c['scenes'][-1]['widgets']=[widget('countdown',0,0,128,32,id='disabled_event',target=datetime.fromtimestamp(self.at+2,timezone.utc).isoformat(),trigger=True,sequence='No')]
        self.clock.configure(c);self.advance(3)
        self.assertEqual(self.fpp.plays,[])
        c=copy.deepcopy(self.clock.config);c['scenes'][-1]['enabled']=True
        self.clock.configure(c);self.advance(1)
        self.assertEqual(self.fpp.plays,[])
        self.assertEqual(self.clock.events['disabled_event']['state'],'missed')
