"""Readable celebrations and footer cells, including compact 128 x 64 panels."""
import unittest
from unittest.mock import patch
from PIL import Image
from clock.celebrations import paint,layout,TITLES
from clock.config import widget
from clock.scoreboard import geometry,label_plan,paint as scoreboard
from datetime import datetime,timezone
from test_sports import game


class ScoreboardVisuals(unittest.TestCase):
    def setUp(self):
        self.w=widget('scoreboard',0,0,128,64,celebrationFont='pixel',celebrationFontSize=0)
        self.game=game();self.team=self.game['away']
    def test_kick_and_late_win_have_one_caption_and_one_team_label(self):
        for kind in ('fieldGoal','extraPoint','win'):
            for age in (.5,6.7):
                with self.subTest(kind=kind,age=age),patch('clock.render.paint_text') as draw:
                    paint(Image.new('RGBA',(128,64)),self.w,dict(kind=kind,team=self.team,league='nfl',duration=10 if kind=='win' else 7),age)
                    labels=[c.args[1] for c in draw.call_args_list]
                    self.assertEqual(labels.count(self.team['abbreviation']),1)
                    self.assertEqual(' '.join(v for v in labels if v!=self.team['abbreviation']),TITLES[kind])
                    self.assertNotIn('KICK!',labels)
                    for call in draw.call_args_list:
                        self.assertLessEqual(call.args[2]['fontSize'],call.args[0].height)
                        self.assertEqual(call.args[2]['textDepth'],0)
    def test_caption_art_and_team_cells_never_overlap_at_small_or_large_sizes(self):
        for width,height in ((16,8),(30,20),(60,46),(128,64),(180,138),(384,192)):
            for kind in TITLES:
                for font_size in (0,7,128):
                    planned=layout(dict(self.w,celebrationFontSize=font_size),width,height,TITLES[kind],kind)
                    boxes=[c['box'] for c in planned['captions']]+[b for b in (planned['art'],planned['team']) if b]
                    for i,(x,y,w,h) in enumerate(boxes):
                        self.assertGreater(w,0);self.assertGreater(h,0);self.assertLessEqual(x+w,width);self.assertLessEqual(y+h,height)
                        for xx,yy,ww,hh in boxes[i+1:]:self.assertFalse(x<xx+ww and xx<x+w and y<yy+hh and yy<y+h,(width,height,kind,font_size,boxes))
        custom=layout(self.w,60,46,'A REALLY LONG CUSTOM WINNING CAPTION','win')
        self.assertTrue(any(c['scroll'] for c in custom['captions']),'Keep long captions readable instead of shrinking them to a few pixels')
    def test_oversized_footer_fonts_fit_their_allocated_rows(self):
        w=dict(self.w,scoreboardDetails=True,scoreboardText={k:dict(font='pixel',fontSize=96,visible=True) for k in ('start','matchup','meta')})
        g=geometry(w,128,64)
        for part,(x,y,width,height) in g['footer'].items():
            plan=label_plan('12/14 8:15P' if part=='start' else 'PIT VS JAX',w,part,width,height)
            self.assertLessEqual(plan['style']['fontSize'],height)
            self.assertGreaterEqual(y,g['body']);self.assertLessEqual(y+height,64)
    def test_footer_off_omits_every_footer_caption_and_reclaims_body_space(self):
        now=datetime(2026,12,15,12,tzinfo=timezone.utc);g=self.game;g['state']='in'
        w=dict(self.w,scoreboardDetails=False,scoreboardLeague='nfl',scoreboardText={k:dict(text='FOOTER '+k,visible=True) for k in ('start','matchup','meta')})
        self.assertFalse(geometry(w,128,64)['footer']);self.assertEqual(geometry(w,128,64)['body'],64)
        with patch('clock.render.paint_text') as draw:
            scoreboard(Image.new('RGBA',(128,64)),w,{'nfl':[g]},now,'UTC')
            self.assertFalse(any('FOOTER' in call.args[1] for call in draw.call_args_list))
