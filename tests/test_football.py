"""Replay synthetic football snapshots. No network, live scores or player commands."""
import copy
import tempfile
import unittest
from pathlib import Path

from clock import football
from clock.celebrations import Celebrations
from clock.config import validate
from clock.preview import sample_scores
from clock.render import prepare,compose,render
from clock.sports import Sports,games_from,summary_from
from clock.sports_delay import SportsDelay
from test_sports import config,game,wire

STAMP=1797188400


def board(**kw):
    return config(scoreboardLayout='adaptive',scoreboardInfo='auto',**kw)


def kick(ident='11',touchback=False):
    return dict(id=ident,type=dict(text='Kickoff'),start=dict(team=dict(id='1')),
                end=dict(team=dict(id='5')),period=dict(number=1),clock=dict(displayValue='15:00'),
                text='T. Moss kicks 65 yards from ATL 35 for a touchback' if touchback else
                'T. Moss kicks 61 yards from ATL 35 to CLE 4. A. Test to CLE 28 for 24 yards.')


def feed(play):
    e=wire(game())
    e['competitions'][0]['situation']=dict(lastPlay=play,possessionText='CLE 28')
    return games_from(dict(events=[e]),'nfl')[0]


class FootballTests(unittest.TestCase):
    def test_kick_distance_landing_and_final_spot_are_distinct(self):
        p=feed(kick())['play']
        self.assertEqual((p['start'],p['landing'],p['end']),(35,96,72))
        self.assertEqual(football.caption(p,0),'RETURN 24 YD')
        self.assertIn('MOSS 61 YD TO CLE 4',football.caption(p,3))
        self.assertIn('CLE 28',football.caption(p,5))
        p=feed(kick(touchback=True))['play']
        self.assertEqual(p['title'],'TOUCHBACK')
        self.assertEqual((p['start'],p['end']),(35,100))
        self.assertEqual(football.parse_play(game(),dict(kick(),text='No play. Penalty'))['penaltyStatus'],'NO PLAY')

    def test_field_goal_rushing_and_unsupported_data(self):
        for label,title in [('Field Goal Good','FG GOOD'),('Missed Field Goal','FG MISSED')]:
            p=football.parse_play(game(),dict(kick(),type=dict(text=label),text='A. Ball 43 Yd Field Goal'))
            self.assertEqual(p['title'],title)
            self.assertEqual((p['start'],p['end']),(74,100))
            self.assertIn('BALL 43 YD',p['detail'])
        p=football.parse_play(game(),dict(id='2',type=dict(text='Rush'),statYardage=-2,
            start=dict(team=dict(id='5')),end=dict(team=dict(id='5'),possessionText='CLE 23')))
        self.assertEqual((p['start'],p['end'],p['title']),(75,77,'RUN -2 YD'))
        for bad in ({},None,dict(id='0',type='bad',text='END QUARTER 2'),dict(kick(),id='')):
            self.assertIsNone(football.parse_play(game(),bad))
        football_game=feed(dict(kick(),type=dict(text='Penalty'),text='Penalty'))
        self.assertEqual(football_game['play']['title'],'PENALTY')
        self.assertIsNone(football_game['play']['start'])
        self.assertEqual(football_game['state'],'in')

    def test_halftime_never_infers_from_possession_and_official_receiver_wins(self):
        g=game();g.update(detail='Halftime',info=dict(possession='5'))
        data=dict(header=wire(g),drives=dict(previous=[dict(plays=[kick()])]))
        sample=summary_from('ncaaf',data)['game']
        self.assertEqual((sample['receiver'],sample['projected']),('ATL',True))
        for opening in (dict(kick(),text='Onside kick'),dict(kick(),period=dict(number=2)),{},None):
            football.receiver(g,[g['info']],opening)
            self.assertNotIn('receiver',g)
        football.receiver(g,[dict(text='CLE to receive 2nd half kickoff')])
        self.assertEqual((g['receiver'],g['projected']),('CLE',False))
        with tempfile.TemporaryDirectory() as tmp:
            sport=Sports(Path(tmp)/'cache.json')
            for ix,val in enumerate([sample,g,sample,dict(game(),detail='Halftime')]):
                sport._remember('nfl',val,STAMP+ix)
            self.assertEqual(sport.cache['nfl']['history']['game']['receiver'],'CLE')
            sport._remember('nfl',game(),STAMP+9)
            self.assertNotIn('receiver',sport.cache['nfl']['history']['game'])

    def test_visual_only_new_play_deduplication_and_stop(self):
        c=board();w=c['widgets'][0];key=w['id']
        celebrations=Celebrations()
        def tick(g,sec,elapsed=None):
            scores={'nfl':[g]}
            celebrations.process(c,scores,{},STAMP+sec)
            output=celebrations.view(c,scores,STAMP+sec,sec if elapsed is None else elapsed)
            self.assertNotIn('_celebrations',output)
            self.assertNotIn('_replays',scores)
            return output.get('_replays',{}).get(key)
        self.assertIsNone(tick(feed(kick('1')),0))
        self.assertTrue(tick(feed(kick('2')),15))
        self.assertIsNone(tick(feed(kick('2')),21))
        self.assertIsNone(tick(feed(kick('1')),24))
        self.assertIsNone(tick(dict(game(),detail='Halftime'),25))
        self.assertTrue(tick(feed(kick('3')),26))
        self.assertIsNone(tick(feed(kick('3')),27,.1))
        self.assertIsNone(tick(dict(feed(kick('4')),stale=True),28))
        self.assertIsNone(tick(feed(kick('5')),29))
        self.assertIsNone(tick(game(state='post'),30))
        w['scoreboardReplay']=False
        self.assertIsNone(tick(feed(kick('6')),31))
        self.assertFalse(football.enabled(validate(c)['widgets'][0]))

    def test_delay_offscreen_expiry_and_custom_layouts(self):
        c=board(scoreboardStreaming=True,scoreboardDelay=20)
        w=c['widgets'][0]
        replay=football.Replays()
        delay=SportsDelay()
        for sec,expected in [(0,False),(15,False),(34,False),(35,True)]:
            current,_=delay.view(c,{'nfl':[feed(kick('a' if not sec else 'b'))]}, {},STAMP+sec)
            replay.observe(c,current,STAMP+sec)
            self.assertEqual(bool(replay.pending),expected)
        self.assertNotIn('_replays',replay.visible(c,current,STAMP+66,0))
        for override in (dict(w=64),dict(h=32),dict(scoreboardLivePeriods=True),dict(scoreboardReplay=False),
                         dict(scoreboardLeague='nba'),dict(scoreboardText={'start':{'text':'Hi'}})):
            self.assertFalse(football.enabled(dict(w,**override)))

    def test_native_field_animation_preserves_upper_board_and_returns(self):
        for size in [(96,48),(128,64),(256,128)]:
            c=board();w=c['widgets'][0];w['w'],w['h']=size;c['width'],c['height']=size
            for mode in football.SAMPLES:
                scores=sample_scores(c,dict(state=mode),STAMP)
                before=copy.deepcopy(scores)
                plan=prepare(c,STAMP,scores=scores)
                duration=scores['_replays'][w['id']]['duration']
                frames=[compose(plan,age) for age in (.3,1.5,2.9,5,duration-.1,duration)]
                self.assertGreaterEqual(len({im.tobytes() for im in frames}),4,mode)
                if mode!='rush':self.assertNotEqual(frames[0].tobytes(),frames[1].tobytes())
                self.assertEqual(len({im.crop((0,0,size[0],size[1]//2)).tobytes() for im in frames}),1)
                self.assertEqual(before,scores)
                scores.pop('_replays')
                self.assertEqual(frames[-1].tobytes(),render(c,STAMP,scores=scores).tobytes())
