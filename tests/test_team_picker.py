"""Logo requests must stay local to cached IDs, bounded and quiet during a show."""
import io
import tempfile
import time
import unittest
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
