"""Logo requests must stay local to cached IDs, bounded and quiet during a show."""
import io
import tempfile
import time
import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
from clock.service import Clock
from clock.team_logos import TeamLogos
from test_sports import config, game

PREFIX='https://a.espncdn.com/i/teamlogos/nfl/500/'


class PickerLogos(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.now=1000
        self.calls=[]
        stream=io.BytesIO()
        Image.new('RGBA',(32,32),'green').save(stream,'PNG')
        self.png=stream.getvalue()
        self.logos=TeamLogos(self.root,now=lambda:self.now,fetch=self.fetch)

    def fetch(self,url):
        self.calls.append(url)
        return self.png

    def wait(self):
        end=time.monotonic()+4
        while self.logos.busy and time.monotonic()<end:time.sleep(.002)
        self.assertFalse(self.logos.busy)

    def test_cached_ids_only_and_show_gate_even_when_forced(self):
        clock=Clock(self.root/'data',self.root/'run',now=lambda:self.now)
        self.logos=clock.logos
        self.logos.fetch=self.fetch
        clock.sports.cache={'nfl':dict(teams=dict(value=[
            dict(id='1',logo=PREFIX+'atl.png'),dict(id='2',logo='https://other.invalid/team.png')]))}
        def select(ids):
            return clock.dispatch(dict(action='picker_logos',league='nfl',ids=ids,logo=PREFIX+'ignored.png'))
        for invalid in (['../1'], [], ['1']*5, '1', [None], ['１２'], ['222222222']):
            with self.assertRaises(ValueError):select(invalid)
        clock.background_blocked=True
        select(['1'])
        self.assertFalse(self.calls)
        self.assertFalse(clock.sports.refresh(config(),force=True,preview=True))
        clock.background_blocked=False
        self.logos.suspended=True  # The stopped clock permits an explicit editor preview.
        select(['1','2','1','3'])
        self.wait()
        self.assertEqual(self.calls,[PREFIX+'atl.png'])
        self.assertIn('nfl_1',TeamLogos(self.logos.root).available())

    def test_backoff_and_recovery(self):
        jobs=[('nfl',dict(id='5',logo=PREFIX+'five.png'))]
        self.logos.fetch=lambda _:b'invalid'
        for delay in (60,120,240,480,960,1920,3600,3600):
            self.assertTrue(self.logos.request(jobs))
            self.wait()
            self.now+=delay-1
            self.assertFalse(self.logos.request(jobs))
            self.now+=1
        self.logos.fetch=self.fetch
        self.assertTrue(self.logos.request(jobs))
        self.wait()
        self.assertFalse(self.logos.failures)
        self.assertFalse(self.logos.next_check)
        self.assertIn('nfl_5',self.logos.available())

    def test_one_index_flush_per_batch_outside_the_reader_lock(self):
        jobs=[('nfl',dict(id=str(i),logo=PREFIX+str(i)+'.png')) for i in range(8)]
        ready=[]
        def write(*args,**kwargs):
            # The index is complete and readers can acquire the lock.
            import threading
            t=threading.Thread(target=lambda:ready.append(len(self.logos.available())))
            t.start();t.join(1)
            ready.append(t.is_alive())
        with patch('clock.team_logos.atomic_json',side_effect=write) as saving:
            self.assertTrue(self.logos.request(jobs));self.wait()
            self.assertEqual(saving.call_count,1)
        self.assertEqual(ready,[8,False])

    def test_new_year_fetches_only_the_selected_logo_without_game_polling(self):
        from test_newyear import build, GOAL
        clock=Clock(self.root/'data',self.root/'run',now=lambda:self.now)
        self.logos=clock.logos;self.logos.fetch=self.fetch
        c=build(newYearLeague='nfl',newYearTeam='23',countdownIconMode='event')
        c['enabled']=True
        catalog=[]
        def teams(league,path):
            catalog.append((league,path))
            return dict(sports=[dict(leagues=[dict(teams=[
                dict(team=dict(id='1',logo=PREFIX+'one.png')),
                dict(team=dict(id='23',logo=PREFIX+'selected.png'))])])])
        clock.sports.fetch=teams
        key=lambda:clock.render_key(c,'test',GOAL.timestamp()-7200,{},{})
        before=key()
        clock.background_blocked=True
        self.assertFalse(self.logos.refresh(c,{},True))
        clock.background_blocked=False
        c['widgets'][0]['hidden']=True
        self.assertFalse(self.logos.refresh(c,{}))
        c['widgets'][0]['hidden']=False
        self.assertFalse(catalog)
        self.assertTrue(self.logos.refresh(c,{}));self.wait()
        self.assertEqual(catalog,[('nfl','teams')])
        self.assertEqual(self.calls,[PREFIX+'selected.png'])
        self.assertNotEqual(key(),before)
        self.assertFalse(self.logos.refresh(c,{}))
        self.assertIsNotNone(TeamLogos(self.logos.root).fitted('nfl','23',29,29))

    def test_new_year_catalog_rejects_non_logo_urls(self):
        self.logos.team_list=lambda league:[dict(id='1',logo='https://other.invalid/team.png')]
        self.assertTrue(self.logos.request([],picks=[('nfl','1')]))
        self.wait()
        self.assertFalse(self.calls)
        self.assertIn('nfl_1',self.logos.next_check)

    def test_followed_side_first_and_show_interruption_does_not_defer_other_side(self):
        c=config()
        c['widgets'][0]['scoreboardTeam']='5'
        g=game()
        g['away']['logo']=PREFIX+'atl.png'
        g['home']['logo']=PREFIX+'cle.png'
        self.logos.blocked=lambda:bool(self.calls)
        self.assertTrue(self.logos.refresh(c,{'nfl':[g]},force=True))
        self.wait()
        self.assertEqual(self.calls,[PREFIX+'cle.png'])
        self.assertFalse(self.logos.next_check)
        self.logos.blocked=lambda:False
        self.assertTrue(self.logos.refresh(c,{'nfl':[g]},force=True))
        self.wait()
        self.assertEqual(self.calls,[PREFIX+'cle.png',PREFIX+'cle.png',PREFIX+'atl.png'])

    def test_many_failed_badges_are_bounded(self):
        self.logos.fetch=lambda _:b''
        for start in range(1,266,8):
            self.assertTrue(self.logos.request([('nfl',dict(id=str(i),logo=PREFIX+'logo.png')) for i in range(start,start+8)]))
            self.wait()
        self.assertEqual(len(self.logos.next_check),256)
        self.assertEqual(set(self.logos.next_check),set(self.logos.failures))

class CatalogDetails(unittest.TestCase):
    def test_geo_metadata_and_retry(self):
        from clock.sports import Sports, team_profile
        from clock.scoreboard import team_rows
        now=[1700000000]
        calls=[]
        team=dict(id='59',displayName='Georgia Tech',conference={'name':'ACC'},division='Atlantic',
                  conferenceStanding='1st',divisionStanding='2nd',leagueStanding='3rd',
                  record=dict(items=[dict(type='conference',summary='8-0')]),
                  curatedRank={'current':8},previousSeasonRecord='7-6',
                  venue=dict(address=dict(city='Atlanta',state='GA'),geo=dict(latitude=33.77,longitude=-84.39)))
        def fetch(league,path):
            calls.append(path)
            if len(calls)==2:raise ValueError('offline')
            return dict(sports=[dict(leagues=[dict(teams=[dict(team=team)])])])
        with tempfile.TemporaryDirectory() as tmp:
            sports=Sports(Path(tmp)/'sports.json',now=lambda:now[0],fetch=fetch)
            profile=sports.team_list('ncaaf')[0]
            self.assertEqual((profile['city'],profile['state'],profile['latitude']),('Atlanta','GA',33.77))
            for geo in [(91,42),(31,181),(0,0),(None,1),(True,1)]:
                self.assertNotIn('latitude',team_profile(dict(team,venue=dict(latitude=geo[0],longitude=geo[1]))))
            for advance,expected in [(59,1),(1,2),(59,2),(1,3)]:
                now[0]+=advance
                self.assertEqual(sports.team_list('ncaaf',True),[profile])
                self.assertEqual(len(calls),expected)
            sports.blocked=lambda:True
            now[0]+=10*86400
            self.assertEqual(sports.team_list('ncaaf',True),[profile])
            self.assertEqual(len(calls),3)
            profile['profileAt']=1700000000
            for key,value in dict(conference='ACC',division='Atlantic',conferenceRecord='CONF 8-0',rank='#8',
                    previousRecord='PREV 7-6',conferenceStanding='1st',divisionStanding='2nd',leagueStanding='3rd').items():
                w=dict(scoreboardCard='club',scoreboardStat=key)
                self.assertEqual(team_rows(w,profile,'UTC')[0],value+'  11/14/23')
                self.assertEqual(team_rows(dict(w,scoreboardStreaming=True,scoreboardDelay=30),profile,'UTC')[0],'NEXT GAME')
