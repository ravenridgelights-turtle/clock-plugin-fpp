import copy
from datetime import datetime,timezone
from pathlib import Path
import unittest

from clock.config import validate, animated
from clock.game_info import ticking_game, field_position, footer
from clock.scoreboard import geometry
from clock.sports import Sports, games_from
from clock.render import render
from test_sports import config,game,wire


class Broadcast(unittest.TestCase):
    def setUp(self):
        self.c=config('ncaaf',scoreboardLayout='broadcast')
        self.w=self.c['widgets'][0]
        self.g=game(away=16,home=7)
        self.g.update(observedAt=100,info=dict(yard='CLE 35',down='3RD & 6',possession='5',homeTimeouts=2,awayTimeouts=2))
        self.g['away']['lines']=[9,7]
        self.g['home']['lines']=[0,7]
        self.now=datetime.fromtimestamp(106,timezone.utc)

    def test_game_clock_estimates_only_one_poll(self):
        original=copy.deepcopy(self.g)
        for seconds,clock in [(0,'04:20'),(1,'4:19'),(15,'4:05'),(90,'4:05')]:
            self.assertEqual(ticking_game(self.w,self.g,100+seconds)['clock'],clock)
        for updates in [dict(state='pre'),dict(state='post'),dict(detail='TIMEOUT'),dict(detail='HALFTIME'),dict(clockHeld=True),dict(info=dict(clockRunning=False))]:
            g=dict(self.g,**updates)
            self.assertIs(ticking_game(self.w,g,110),g)
        self.assertEqual(ticking_game(dict(self.w,scoreboardStreaming=True,scoreboardDelay=30),self.g,132)['clock'],'4:18')
        self.assertEqual(ticking_game(self.w,dict(self.g,clock='0:03'),112)['clock'],'0:00')
        self.assertEqual(self.g,original)

    def test_same_game_clock_stops(self):
        s=Sports(Path('/nonexistent/fixture.json'))
        for at in (100,101,115):s._remember('ncaaf',self.g,at)
        self.assertTrue(s.cache['ncaaf']['history']['game']['clockHeld'])
        s._remember('ncaaf',dict(self.g,clock='4:17'),130)
        self.assertFalse(s.cache['ncaaf']['history']['game'].get('clockHeld'))

    def test_possession_and_cell_controls(self):
        for yard,pos in [('ATL 35',35),('CLE 35',65),('50',50),('20',None),('CLE 85',None),('AAA 22',None)]:
            self.assertEqual(field_position(dict(self.g,info=dict(yard=yard))),pos)
        styles={'ball':dict(visible=False),'holder':dict(text='{value}!'),'away':dict(text='A'),
                'down':dict(textMotion='scrollLeft',motionSpeed=20,partWidth=36,partHeight=7)}
        c=config('nfl',scoreboardLayout='broadcast',scoreboardText=styles)
        w=validate(c)['widgets'][0]
        self.assertTrue(animated(w))
        self.assertEqual(footer(w,self.g,self.now,'','')['start'],'CLE!')
        self.g['info']['possession']='1'
        self.assertEqual(footer(w,self.g,self.now,'','')['start'],'ATL!')
        self.assertEqual(w['scoreboardText']['down']['partWidth'],36)
        a,b=[render(c,106,animation_time=t,scores={'nfl':[self.g]}).tobytes() for t in (0,1)]
        self.assertNotEqual(a,b)

    def test_broadcast_sizes_and_state(self):
        for width,height in ((64,32),(104,54),(128,64),(256,128),(384,192),(512,64)):
            for league in ('nba','mlb','nhl','ncaaf','nfl'):
                c=config(league,scoreboardLayout='broadcast')
                c.update(width=width,height=height)
                w=c['widgets'][0];w.update(w=width,h=height)
                box=geometry(w,width,height)
                self.assertEqual(box['ribbon'],height>=54)
                self.assertLess(box['status'][1],box['score'][1])
                for state in ('pre','in','post'):
                    im=render(c,106,scores={league:[dict(self.g,state=state)]})
                    self.assertEqual(im.size,(width,height))
                    self.assertIsNotNone(im.getbbox())

    def test_sports_metadata(self):
        raw=wire(self.g);competition=raw['competitions'][0]
        competition['situation']=dict(powerPlay=True,penalty='Slashing',penaltyClock='0:44',emptyNet=True,
            shotClock=9,bonus=True,awayTimeouts=2,homeTimeouts=1,onFirst=True,onSecond=False,onThird=True,
            batter=dict(athlete=dict(displayName='Test Hitter')),pitcher=dict(shortName='Pitcher'))
        for side in competition['competitors']:side.update(fouls=2,shootoutScore=1)
        match=games_from({'events':[raw]})[0]
        for key,expected in [('powerPlay','POWER PLAY'),('penalty','Slashing'),('penaltyClock','0:44'),('emptyNet','EMPTY NET'),
            ('shotClock','SHOT 9'),('bonus','BONUS'),('timeouts','TO 2 - 1'),('bases','BASES 1-3'),('batter','AT BAT Test Hitter'),
            ('pitcher','P Pitcher'),('fouls','FOULS 2-2'),('shootoutScore','SO 1-1')]:
            self.assertEqual(footer(dict(self.w,scoreboardInfo=key),match,self.now,'','')['meta'],expected)
