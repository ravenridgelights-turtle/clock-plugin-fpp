"""Permanent teams in quiet weeks, off-board reschedules and stale editors."""
import tempfile
import time
import unittest
from pathlib import Path

from clock.config import widget, validate
from clock.live_scenes import create
from clock.render import render
from clock.scoreboard import team_rows
from clock.sports import Sports, scoreboard_game, games_from
from test_sports import game,wire
from test_sports_lifecycle import setup_config, stamp


class FollowedCard(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.now=stamp('2026-12-19T17:00:00Z')
        self.path=Path(temp.name)/'scores.json'
        self.calls=[];self.schedule=[];self.board=[];self.outage=False
        self.profile=dict(id='1',displayName='Test City Owls',shortDisplayName='Owls',abbreviation='OWL',
                          color='499ABC',alternateColor='FFDD22',standingSummary='2nd in division',
                          record={'items':[dict(type='total',summary='7-5',stats=[dict(name=k,value=v)
                                           for k,v in [('wins',7),('losses',5),('ties',0)]])]})
        w=widget('scoreboard',0,0,128,64,scoreboardLeague='nfl',scoreboardTeam='1',scoreboardCard='club',
                 scoreboardOfflineText='CHECK AGAIN LATER')
        self.c=setup_config([w],enabled=True);self.c['liveScenes']['enabled']=False
        self.c['brightness']=100
        self.w=self.c['widgets'][0]
        self.sports=self.service()

    def service(self):
        return Sports(self.path,now=lambda:self.now,fetch=self.fetch)

    def fetch(self,league,resource):
        self.calls.append(resource)
        if resource=='scoreboard':return dict(events=self.board)
        if resource=='teams/1':return dict(team=self.profile)
        if resource=='teams/1/schedule':
            if self.outage:raise TimeoutError('test outage')
            return dict(events=self.schedule)
        raise AssertionError(resource)

    def update(self):
        s=self.sports
        s.refresh(self.c)
        end=time.monotonic()+3
        while s.busy and time.monotonic()<end:time.sleep(.005)
        self.assertFalse(s.busy)
        return s.current(self.c)

    def test_offseason_record_retains_colors_and_does_not_claim_season_completion(self):
        state=self.update()
        t=state['_teams']['nfl']['1']
        self.assertEqual((t['wins'],t['losses'],t['ties']),(7,5,0))
        self.assertEqual(team_rows(self.w,t,'UTC'),('7-5  12/19/26','Schedule not announced'))
        self.assertEqual(t['standing'],'2nd in division')
        self.sports.save_cache(True)
        self.sports=self.service()
        self.assertEqual(self.sports.current(self.c)['_teams']['nfl']['1'],t)
        image=render(self.c,self.now,scores=state)
        self.assertEqual(image.getpixel((2,0)),(73,154,188))
        self.assertEqual(image.getpixel((120,0)),(255,221,34))
        self.now+=21600;self.outage=True
        t=self.update()['_teams']['nfl']['1']
        self.assertEqual(team_rows(self.w,t,'UTC')[1],'CHECK AGAIN LATER')
        self.assertEqual(t['name'],'Test City Owls')
        count=len(self.calls)
        self.now+=119;self.update()
        self.assertEqual(len(self.calls),count)
        self.outage=False;self.now+=1
        self.assertNotIn('scheduleUnavailable',self.update()['_teams']['nfl']['1'])

    def test_cached_future_match_refreshes_and_earlier_addition_wins(self):
        future=game('winter','pre',date='2027-01-09T18:00:00Z')
        self.schedule=[wire(future)]
        def chosen():return scoreboard_game(self.w,self.update(),self.now)
        self.assertEqual(chosen()['id'],'winter')
        self.now+=21599;count=len(self.calls)
        self.assertEqual(chosen()['id'],'winter');self.assertEqual(len(self.calls),count)
        self.now+=1
        future.update(date='2027-01-10T21:00:00Z')
        future['home'].update(id='52',abbreviation='MOV')
        self.schedule=[wire(future)]
        revised=chosen()
        self.assertEqual(revised['date'],future['date'])
        self.assertEqual(revised['home']['id'],'52')
        self.now+=21600
        self.schedule.append(wire(game('added','pre',date='2026-12-28T20:00:00Z')))
        self.assertEqual(chosen()['id'],'added')
        self.assertEqual(self.calls.count('teams/1/schedule'),3)
        self.now+=21600
        self.board=[self.schedule[-1]]
        self.assertEqual(chosen()['id'],'added')
        self.assertEqual(self.calls.count('teams/1/schedule'),3)

    def test_profile_saves_display_colors_only(self):
        p=dict(league='nfl',id='1',name='Owls',abbreviation='OWL',color='#ab2211',alternateColor='#2211CC',logo='http://invalid.example')
        c=validate(dict(self.c,widgets=[dict(self.w,scoreboardProfile=p)]))
        saved=c['widgets'][0]['scoreboardProfile']
        self.assertNotIn('logo',saved)
        self.assertEqual(saved['alternateColor'],'#2211cc')
        image=render(dict(c,brightness=100),self.now,scores={'_teams':{'nfl':{'1':dict(id='1',scheduleUnavailable=True)}}})
        self.assertEqual(image.getpixel((0,0)),(171,34,17))

    def test_confirmed_cancellations_and_moves_only_retire_automatic_scenes(self):
        pre=game('today','pre',date='2026-12-19T22:00:00Z')
        other=game('later','pre',date='2026-12-27T22:00:00Z')
        c,_=create(setup_config([self.w]),{'nfl':[pre]},{'nfl':self.now},self.now)
        self.assertEqual(len(c['scenes']),2)
        for name in ('Canceled','Postponed','Moved'):
            raw=wire(pre)
            if name=='Moved':raw['date']='2026-12-30T22:00:00Z'
            else:raw['status']['type'].update(name='STATUS_'+name.upper(),completed=True,state='post')
            raw.update(season=dict(year=2026),seasonType=dict(name='Regular Season'))
            raw['competitions'][0]['broadcasts']=[dict(market={'type':'National'},media=dict(shortName='TEST'))]
            g=games_from({'events':[raw]})[0]
            self.assertEqual((g['info']['season'],g['info']['seasonType'],g['info']['broadcast']),(2026,'Regular Season','TEST'))
            scores={'nfl':[g,other]}
            self.assertEqual(scoreboard_game(self.w,scores,self.now)['id'],'later')
            stale,_=create(c,scores,{'nfl':self.now-180},self.now)
            self.assertEqual(len(stale['scenes']),2)
            clean,report=create(c,scores,{'nfl':self.now},self.now)
            self.assertEqual(report['removed'],[c['scenes'][-1]['id']])
            self.assertEqual(clean['scenes'][0]['widgets'][0]['scoreboardTeam'],'1')
            self.assertEqual(len(clean['scenes']),1)
            if name!='Moved':
                pin=dict(self.w,scoreboardGame='today')
                self.assertEqual(scoreboard_game(pin,scores,self.now)['detail'],name)
        absent,_=create(c,{'nfl':[]},{'nfl':self.now},self.now)
        self.assertEqual(len(absent['scenes']),2)
