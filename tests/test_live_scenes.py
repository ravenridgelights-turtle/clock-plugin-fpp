"""Opt-in live-game scene creation is idempotent and never arms playback."""
import copy
import tempfile
import unittest
from pathlib import Path
from clock.config import default_config,validate,widget
from clock.live_scenes import create,expire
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
        self.assertEqual(validate(dict(default_config(),liveScenes={'leagues':[]}))['liveScenes']['leagues'],[])
        for value in ({'leagues':'nfl'},{'leagues':['bad']},{'ignored':['bad:123']},{'duration':0}):
            with self.assertRaises(ValueError):validate(dict(default_config(),liveScenes=value))
        c=self.config();c['scenes'][0]['autoGame']=dict(league='nfl',id='../bad')
        with self.assertRaises(ValueError):validate(c)
    def test_unchecking_league_removes_only_managed_scenes_and_repairs_selection(self):
        c,_=create(self.config(),{'nfl':[game('football')],'mlb':[game('baseball')]},{'nfl':1000,'mlb':1000},1000)
        removed=c['scenes'][-1];removed['enabled']=False;c['selectedScene']=c['singleScene']=removed['id']
        for key in ('widgets','brightness','background','backgroundImage','backgroundFit','backgroundOpacity'):c[key]=removed[key]
        c['liveScenes']['leagues']=['nfl'];new,report=expire(c,{},1000)
        self.assertEqual(report['removed'],[removed['id']]);self.assertEqual(len(new['scenes']),2);self.assertEqual(new['widgets'],new['scenes'][0]['widgets']);self.assertEqual(new['selectedScene'],new['singleScene']);self.assertEqual(new['liveScenes']['ignored'],[])
        new['liveScenes']['leagues'].append('mlb');again,report=create(new,{'mlb':[game('baseball')]},{'mlb':1000},1000)
        self.assertEqual(report['added'],[removed['id']]);self.assertEqual(len(again['scenes']),3)
    def test_kept_manual_and_user_extended_scenes_survive_league_removal(self):
        c,_=create(self.config(),{'mlb':[game('kept'),game('extended'),game('remove')]},{'mlb':1000},1000)
        c['scenes'][1].pop('autoGame');c['scenes'][2]['widgets'].append(widget('text',0,0,12,8,id='custom_note',text='Dad'))
        c['liveScenes']['leagues']=['nfl'];new,report=expire(c,{},1000)
        self.assertEqual(len(report['removed']),1);self.assertEqual(len(new['scenes']),3);self.assertFalse(any(s.get('autoGame') for s in new['scenes']))
    def test_all_leagues_can_be_cleared_and_last_scene_becomes_waiting_clock(self):
        c=validate(dict(default_config(),enabled=False,widgets=[],liveScenes=dict(enabled=True,leagues=['mlb'])))
        c,_=create(c,{'mlb':[game('only')]},{'mlb':1000},1000);last=c['scenes'][-1];c['scenes']=[last];c['selectedScene']=c['singleScene']=last['id']
        for key in ('widgets','brightness','background','backgroundImage','backgroundFit','backgroundOpacity'):c[key]=last[key]
        c['liveScenes']['leagues']=[];new,report=expire(c,{},1000)
        self.assertEqual(report['removed'],[last['id']]);self.assertEqual(new['widgets'][0]['type'],'clock');self.assertEqual(new['selectedScene'],'scene_live_waiting')
        with tempfile.TemporaryDirectory() as tmp:
            calls=[];sports=Sports(Path(tmp)/'scores.json',now=lambda:1000,fetch=lambda *args:calls.append(args))
            self.assertFalse(sports.refresh(dict(new,enabled=True)));self.assertEqual(calls,[])
    def test_explicit_recreate_restores_dismissed_today_games_only_in_requested_league(self):
        c=self.config();c['liveScenes']['ignored']=['nfl:football','mlb:baseball','mlb:old']
        scores={'nfl':[game('football')],'mlb':[game('baseball'),game('old','post')]};updated={'nfl':1000,'mlb':1000}
        normal,report=create(c,scores,updated,1000);self.assertEqual(report['added'],[])
        restored,report=create(c,scores,updated,1000,restore_leagues=['mlb']);self.assertEqual(report['restored'],1);self.assertEqual(len(report['added']),1);self.assertEqual(restored['liveScenes']['ignored'],['nfl:football','mlb:old'])
    def test_checkbox_search_fetches_only_requested_league_and_never_saves_or_arms(self):
        with tempfile.TemporaryDirectory() as tmp:
            calls=[];sports=Sports(Path(tmp)/'scores.json',now=lambda:1000,fetch=lambda league,resource:calls.append((league,resource)) or dict(events=[]))
            clock=Clock(Path(tmp)/'data',Path(tmp)/'run',sports=sports,now=lambda:1000);c=self.config();before=copy.deepcopy(clock.config)
            clock.dispatch(dict(action='sports',config=c,force=True,league='mlb'))
            import time
            deadline=time.monotonic()+2
            while sports.busy and time.monotonic()<deadline:time.sleep(.002)
            self.assertEqual(calls,[('mlb','scoreboard')]);self.assertEqual(clock.config,before)
            with self.assertRaises(ValueError):clock.dispatch(dict(action='sports',config=c,league='invalid'))
