"""One-shot native comparisons and offline simulations are read-only."""
import base64
import copy
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from clock.config import SPORT_EVENTS, default_config, scene_layout, validate, widget
from clock.service import Clock
from clock.render import render
from clock.sports import scoreboard_game
from test_sports import config
from test_clock import FakeFPP


class PreviewSamples(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        self.clock=Clock(root/'data',root/'run',FakeFPP())
        self.stamp=1798228800

    def preview(self,layout,**kw):
        return self.clock.dispatch(dict(action='preview',timestamp=self.stamp,config=layout,compare=True,sceneTime=1.25,**kw))

    def test_same_inputs_and_pixels_with_no_command_or_feed_access(self):
        c=config(celebrationEnabled=True,scoreboardGame='saved',scoreboardStreaming=True,scoreboardDelay=80)
        w=c['widgets'][0]
        before=copy.deepcopy(self.clock.config)
        with patch.object(self.clock,'delayed_sports',side_effect=AssertionError),patch.object(self.clock,'play_score_action',side_effect=AssertionError),patch.object(self.clock.sports,'refresh',side_effect=AssertionError):
            args=dict(sampleWeather=dict(temp=26,humidity=80,wind=6,code=73,isDay=False),
                      sampleSports=dict(state='final',away=27,home=14,period=4))
            sample=self.preview(c,samplesOnly=True,**args)
            data=self.preview(c,demos={w['id']:dict(kind='win',sceneStart=.2)},**args)
        self.assertNotIn('png',sample)
        self.assertEqual(data['weather'],sample['weather'])
        self.assertEqual(data['sports']['nfl'],sample['sports']['nfl'])
        self.assertEqual(data['sports']['_celebrations'][w['id']]['kind'],'win')
        view=scene_layout(c)
        expected=render(view,self.stamp,data['weather'],data['sports'],animation_time=1.25,scene_duration=view['sceneDuration'])
        img=Image.open(io.BytesIO(base64.b64decode(data['png'])))
        self.assertEqual(expected.tobytes(),img.tobytes())
        self.assertEqual(self.clock.config,before)
        self.assertFalse(self.clock.fpp.frames)
        self.assertFalse(self.clock.celebrations.queue)
        self.assertFalse(self.clock.sports_delay.states)
        self.assertFalse(self.clock.preview_sports_delay.states)

    def test_phases_across_leagues_and_missing_data(self):
        for league in SPORT_EVENTS:
            c=config(league,scoreboardGame='pinned',scoreboardLayout='stadium')
            for mode,state in [('opener','pre'),('upcoming','pre'),('live','in'),('half','in'),('final','post'),('idle',None),('missing',None)]:
                with self.subTest(league=league,mode=mode):
                    data=self.preview(c,sampleSports=dict(state=mode,period=3,clock='02:13',away=24,home=17,awayTimeouts=1,homeTimeouts=3),sampleWeather=dict(missing=True))
                    self.assertEqual(data['weather'],{})
                    g=scoreboard_game(c['widgets'][0],data['sports'],self.stamp)
                    if not state:
                        self.assertIsNone(g)
                        self.assertEqual(league in data['sports'],mode=='idle')
                        continue
                    self.assertEqual((g['id'],g['state']),('pinned',state))
                    if mode=='live':
                        self.assertEqual(sum(g['away']['lines']),24)
                        self.assertEqual(g['period'],3)
                        if league=='mlb':self.assertEqual(g['detail'],'TOP 3')
                        else:self.assertEqual(g['clock'],'02:13')
                        if league in ('nfl','ncaaf','nba'):self.assertEqual(g['info']['awayTimeouts'],1)

    def test_two_different_teams_and_a_ticker(self):
        c=validate(dict(default_config(),widgets=[
            widget('scoreboard',0,0,64,46,scoreboardTeam='22',scoreboardLeague='nfl',scoreboardProfile=dict(id='22',league='nfl',name='Example Team',abbreviation='EX')),
            widget('scoreboard',64,0,64,46,id='second',scoreboardTeam='55',scoreboardLeague='nfl'),
            widget('ticker',0,49,128,14,source='espn',leagues=['nhl'])]))
        data=self.preview(c,sampleSports=dict(state='live'))
        teams=[scoreboard_game(w,data['sports'],self.stamp)['away'] for w in c['widgets'][:2]]
        self.assertEqual([team['id'] for team in teams],['22','55'])
        self.assertEqual(teams[0]['name'],'Example Team')
        self.assertTrue(data['sports']['nhl'])

    def test_invalid_controls_and_show_pause(self):
        c=config()
        for kw in [dict(sampleWeather=dict(temp=1000)),dict(sampleSports=dict(state='live',period=0)),
                   dict(sampleSports=dict(state='live',clock='09:88')),dict(sampleSports=dict(state='other')),
                   dict(demos={c['widgets'][0]['id']:dict(kind='homeRun')})]:
            with self.assertRaises(ValueError):self.preview(c,**kw)
        self.clock.background_blocked=True
        with patch('clock.service.render',side_effect=AssertionError):
            with self.assertRaisesRegex(ValueError,'paused'):self.preview(c)

    def test_play_on_one_board_leaves_other_delay_and_ticker_intact(self):
        from test_sports import game
        c=validate(dict(default_config(),widgets=[
            widget('scoreboard',0,0,128,48,id='board',scoreboardLayout='adaptive',scoreboardLeague='nfl',startDelay=1),
            widget('scoreboard',0,48,64,16,id='other',scoreboardLeague='nfl',scoreboardStreaming=True,scoreboardDelay=50),
            widget('ticker',64,48,64,16,id='feed',source='espn',leagues=['nfl'],includeLive=True)]))
        matchup=dict(home=dict(id='8',abbreviation='AUB',score='999'),away=dict(id='12',abbreviation='LOU'))
        sample=dict(board='board',state='kickReturn',matchup=matchup)
        original=dict(nfl=[game(home='13')])
        self.clock.preview_sports_delay.view(c,original,{},self.clock.now()-1)
        before=copy.deepcopy(self.clock.preview_sports_delay.states)
        with patch.object(self.clock.sports,'playback_data',return_value=(dict(nfl=[game(home='20')]),{})), \
             patch.object(self.clock,'play_score_action',side_effect=AssertionError):
            data=self.preview(c,sampleSports=sample,samplesOnly=True)['sports']
            self.assertEqual(set(data),{'_delayed','_replays'})
            self.assertEqual(set(data['_delayed']),{'board'})
            self.assertEqual(data['_replays']['board']['sceneStart'],1)
            scores=self.preview(c,sampleSports=sample)['sports']
        self.assertEqual(scores['nfl'][0]['home']['score'],'20')
        self.assertEqual(scores['_delayed']['other']['nfl'][0]['home']['score'],'13')
        board=scores['_delayed']['board']['nfl'][0]
        self.assertEqual((board['home']['abbreviation'],board['away']['abbreviation'],board['home']['score']),('AUB','LOU','7'))
        self.assertEqual(self.clock.preview_sports_delay.states,before)
        self.assertFalse(self.clock.sports_delay.states)
        self.assertFalse(self.clock.fpp.frames)
        self.assertFalse(self.clock.celebrations.queue)
        for receiver in ('confirmed','likely','unknown'):
            scores=self.preview(c,sampleSports=dict(sample,state='half',receiver=receiver),samplesOnly=True)['sports']
            g=scores['_delayed']['board']['nfl'][0]
            self.assertEqual(g.get('receiver'),None if receiver=='unknown' else 'AUB')
            self.assertEqual(bool(g.get('projected')),receiver=='likely')
            self.assertNotIn('_replays',scores)
        for bad in (dict(board='other'),dict(board='feed'),dict(board='missing'),dict(state='live')):
            with self.assertRaises(ValueError):self.preview(c,sampleSports=dict(sample,**bad))
