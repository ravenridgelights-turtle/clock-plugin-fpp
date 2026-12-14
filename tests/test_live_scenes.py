"""Opt-in live-game scene creation is idempotent and never arms playback."""
import copy
import tempfile
import unittest
from pathlib import Path
from clock.config import default_config,validate,widget
from clock.live_scenes import create
from clock.service import Clock
from clock.sports import Sports,sports_widgets
from test_sports import game


class LiveScenesTests(unittest.TestCase):
    def config(self):
        c=validate(dict(default_config(),widgets=[widget('scoreboard',0,0,128,64,font='pixel8x8',color='#ffffff',scoreboardText={'status':dict(color='#00ffff',fontSize=9)})]));c['liveScenes'].update(leagues=['nfl','mlb'],duration=22);return c
    def test_create_once_per_live_game_copies_style_and_leaves_actions_off(self):
        c=self.config();scores={'nfl':[game('one'),game('future','pre'),game('final','post')],'mlb':[game('two')]}
        new,report=create(c,scores,{'nfl':1000,'mlb':1000},1001)
        self.assertEqual(len(report['added']),2);self.assertEqual(len(new['scenes']),3);self.assertEqual(len(c['scenes']),1)
        self.assertEqual(new['playMode'],c['playMode']);self.assertEqual(new['selectedScene'],c['selectedScene'])
        for s in new['scenes'][1:]:
            self.assertEqual(s['duration'],22);w=s['widgets'][0];self.assertEqual(w['type'],'scoreboard');self.assertFalse(w['scoreboardActions']);self.assertFalse(w['trigger']);self.assertFalse(w['scoreboardStreaming']);self.assertEqual(w['scoreboardText']['status']['color'],'#00ffff')
        new['scenes'][1]['enabled']=False;again,report=create(new,scores,{'nfl':1000,'mlb':1000},1002)
        self.assertEqual(report['added'],[]);self.assertFalse(again['scenes'][1]['enabled'])
        ended,_=create(new,{'nfl':[],'mlb':[]},{'nfl':1000,'mlb':1000},1003);self.assertEqual(len(ended['scenes']),3)
    def test_dismissed_games_stale_data_and_capacity_are_respected(self):
        c=self.config();c['liveScenes']['ignored']=['nfl:one'];new,report=create(c,{'nfl':[game('one'),game('two')]},{'nfl':1000},1001)
        self.assertEqual(len(report['added']),1);self.assertEqual(new['scenes'][1]['autoGame']['id'],'two')
        _,report=create(c,{'nfl':[game('one')]},{'nfl':800},1001);self.assertEqual(report['added'],[]);self.assertIn('nfl',report['stale'])
        c['liveScenes']['ignored']=[]
        for i in range(15):c['scenes'].append(dict(copy.deepcopy(c['scenes'][0]),id='manual_'+str(i),widgets=[]))
        new,report=create(c,{'nfl':[game('one')]},{'nfl':1000},1001);self.assertEqual(len(new['scenes']),17);self.assertEqual(report['limited'],0)
    def test_auto_sources_work_without_any_sports_widget_and_manual_generation_does_not_save(self):
        c=validate(dict(default_config(),widgets=[]));c['liveScenes'].update(enabled=True,leagues=['mlb'])
        self.assertEqual(sports_widgets(c)[0]['leagues'],['mlb'])
        with tempfile.TemporaryDirectory() as tmp:
            sports=Sports(Path(tmp)/'scores.json',now=lambda:1000);sports.cache={'mlb':dict(scores=dict(at=1000,value=[game('baseball')]))}
            clock=Clock(Path(tmp)/'data',Path(tmp)/'run',sports=sports,now=lambda:1000);clock.configure(c)
            preview=clock.dispatch(dict(action='generate_live_scenes',config=c));self.assertEqual(len(preview['config']['scenes']),2);self.assertEqual(len(clock.config['scenes']),1)
            clock.sync_live_scenes();self.assertEqual(len(clock.config['scenes']),1,'Clock off does not create automatic scenes')
            clock.config['enabled']=True;clock.sync_live_scenes();self.assertEqual(len(clock.config['scenes']),2)
            saved=clock.snapshot();self.assertEqual(len(saved['autoScenes']),1)
            reloaded=Clock(Path(tmp)/'data',Path(tmp)/'run',sports=sports,now=lambda:1001);reloaded.sync_live_scenes();self.assertEqual(len(reloaded.config['scenes']),2)
    def test_settings_and_markers_are_validated(self):
        for value in ({'leagues':[]},{'leagues':['bad']},{'ignored':['bad:123']},{'duration':0}):
            with self.assertRaises(ValueError):validate(dict(default_config(),liveScenes=value))
        c=self.config();c['scenes'][0]['autoGame']=dict(league='nfl',id='../bad')
        with self.assertRaises(ValueError):validate(c)
