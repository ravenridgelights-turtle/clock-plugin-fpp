"""Provider-shaped samples are deliberately synthetic. No team or network commands."""
import unittest
from datetime import datetime,timezone
from clock.sports import games_from,scoreboard_game
from clock.sports_delay import SportsDelay
from clock.config import default_config,validate,widget
from clock.game_info import footer
from clock.render import render
from test_sports import game,wire


class GameInfo(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,13,19,tzinfo=timezone.utc)
        self.raw=wire(game())
        c=self.raw['competitions'][0]
        c.update(situation=dict(shortDownDistanceText='3rd & 6',possession='1',possessionText='CLE 35',homeTimeouts=0,awayTimeouts=2),
                 venue=dict(fullName='Test Stadium', address=dict(city='Cleveland'), timeZone='America/New_York'),
                 weather=dict(displayValue='Cloudy',temperature=32))
        for team in c['competitors']:
            team.update(linescores=[dict(period=1,value=7.0),dict(period=3,value=0.0)],hits=1,errors=0)
        self.config=validate(dict(default_config(),brightness=100,widgets=[widget('scoreboard',0,0,128,64,id='info',scoreboardLeague='nfl',scoreboardLayout='adaptive')]))
        self.w=self.config['widgets'][0]
        self.g=games_from(dict(events=[self.raw]))[0]

    def values(self,field='auto'):
        return footer(dict(self.w,scoreboardInfo=field),self.g,self.now,'KICKOFF','Q2')

    def test_display(self):
        self.assertEqual(self.values(),dict(start='ATL BALL',matchup='TO 2 - 0',meta='3rd & 6 CLE 35'))
        self.assertEqual(self.values('periods')['meta'],'Q1 7-7 Q3 0-0')
        self.assertEqual(self.values('hits')['meta'],'H 1-1 E 0-0')
        self.assertEqual(self.values('local')['meta'],'2:00P EST')
        self.assertEqual(self.values('weather')['meta'],'32F Cloudy')
        self.assertEqual(self.values('shots')['meta'],'NFL LIVE')
        adaptive=render(self.config,self.now.timestamp(),scores={'nfl':[self.g]})
        self.w['scoreboardLayout']='classic'
        self.assertNotEqual(adaptive.tobytes(),render(self.config,self.now.timestamp(),scores={'nfl':[self.g]}).tobytes())

    def test_delay_and_missing_data(self):
        d=SportsDelay()
        self.w.update(scoreboardStreaming=True,scoreboardDelay=60)
        def shown(g,t):
            return scoreboard_game(self.w,d.view(self.config,{'nfl':[g]}, {},t)[0],t)
        self.assertIn('possession',shown(self.g,100)['info'])
        self.assertIn('possession',shown(game(),115)['info'])
        self.assertNotIn('info',shown(game(),175))
        self.g['info']={}
        self.g['away'].pop('lines')
        self.assertEqual(self.values('timeouts')['meta'],'NFL LIVE')
        self.assertEqual(self.values('periods')['meta'],'NFL LIVE')

    def test_pregame_and_final(self):
        self.g['state']='pre';self.w['scoreboardCelsius']=True
        self.assertEqual(self.values()['start'],'KICKOFF')
        self.assertEqual(self.values()['meta'],'FCST 0C Cloudy')
        self.g['state']='post';self.g['away']['winner']=True
        self.assertEqual(self.values()['start'],'ATL WINS')
        with self.assertRaises(ValueError):
            validate(dict(default_config(),widgets=[dict(self.w,scoreboardInfo='unsupported')]))

    def test_waiting_without_score_or_profile_feed(self):
        from clock.scoreboard import label_plan
        p=dict(id='59',league='ncaaf',name='Georgia Tech Yellow Jackets',abbreviation='GT',logo='http://invalid.example')
        config=validate(dict(default_config(),brightness=100,widgets=[widget('scoreboard',0,0,128,64,scoreboardTeam='59',scoreboardLeague='ncaaf',scoreboardProfile=p)]))
        w=config['widgets'][0]
        self.assertNotIn('logo',w['scoreboardProfile'])
        self.assertEqual(label_plan('Schedule not announced',w,'status',124,7,minimum_size=5)['text'],'Schedule not announced')
        card=render(config,scores={})
        for y in (26,34,42,51):
            self.assertIsNone(card.crop((0,y,128,y+1)).getbbox(),'Each row should have a clear separator')
        for option in ('identity','next','banner'):
            w['scoreboardCard']=option
            self.assertEqual(render(config,scores={}).tobytes(),render(config,scores={'ncaaf':[],'_teams':{'ncaaf':{'59':p}}}).tobytes())
        stale=validate(dict(default_config(),widgets=[dict(w,scoreboardTeam='61')]))
        self.assertNotIn('scoreboardProfile',stale['widgets'][0])
        self.assertNotEqual(render(config).tobytes(),render(stale).tobytes())
