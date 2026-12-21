import unittest
from datetime import datetime,timezone
from unittest.mock import patch
from PIL import Image
from clock.config import validate,widget,default_config
from clock.scoreboard import game_strip,paint,period_window
from test_sports import game


class GameStrip(unittest.TestCase):
    def setUp(self):
        self.w=validate(dict(default_config(),widgets=[widget('scoreboard',0,0,128,64,
            scoreboardLayout='adaptive',scoreboardLeague='nfl',scoreboardGame='game')]))['widgets'][0]
        self.g=game()
        self.g.update(info=dict(awayTimeouts=0,homeTimeouts=3,possession='1',down='4TH & 1 ATL 13',yard='ATL 13'))

    def labels(self):
        tile=Image.new('RGBA',(128,64))
        with patch('clock.render.paint_text') as draw:
            paint(tile,self.w,{'nfl':[self.g]},datetime.now(timezone.utc),'UTC')
        return [call.args[1] for call in draw.call_args_list],tile

    def test_live_cells(self):
        labels,tile=self.labels()
        for value in ('TO 0','TO 3','4TH & 1','ATL 13','Q2 04:20'):self.assertIn(value,labels)
        self.assertNotIn('ATL BALL',labels)
        self.assertIn((198,101,48,255),set(tile.getdata()))
        self.w.update(scoreboardTimeouts=False,scoreboardPossession=False,scoreboardClock=False,scoreboardYard=False)
        labels,tile=self.labels()
        self.assertIn('Q2',labels)
        self.assertNotIn('TO 0',labels)
        self.assertNotIn('ATL 13',labels)
        self.assertNotIn((198,101,48,255),set(tile.getdata()))

    def test_final(self):
        self.g=game(state='post',home=35,away=33)
        self.g.update(period=6)
        self.g['away']['lines']=[7,None,10,3,7,6]
        self.g['home']['lines']=[7,0,7,6,7,8]
        labels,_=self.labels()
        for value in ('CLE WINS','Q1','Q2','Q3','Q4','OT','OT2','-','0'):self.assertIn(value,labels)
        self.assertNotIn('ATL VS CLE',labels)
        self.w.update(scoreboardPeriods=False)
        labels,_=self.labels()
        self.assertIn('FINAL/OT2',labels)
        self.assertIn('CLE WINS',labels)
        self.assertEqual(labels.count('CLE'),1)
        self.w.update(scoreboardWinner=False)
        labels,_=self.labels()
        self.assertIn('FINAL/OT2',labels)
        self.assertNotIn('Q1',labels)

    def test_overflow_and_fallback(self):
        self.g.update(period=12,state='post')
        self.g['home']['lines']=[1]*12
        self.assertEqual([n for t in (0,4) for n in period_window(self.g,'mlb',103,7,t)],list(range(1,13)))
        for changes in [dict(scoreboardInfo='rotate'),dict(scoreboardLayout='classic'),
                        dict(scoreboardDetails=False),dict(scoreboardText={'meta':{'text':'custom'}})]:
            self.assertFalse(game_strip(dict(self.w,**changes),self.g,128,64))
