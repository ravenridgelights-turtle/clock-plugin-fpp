"""Independent scoreboard text styles, readable cells and stable scoring identity."""
import copy
import unittest
from PIL import Image
from clock.config import validate
from clock.render import render
from clock.scoreboard import geometry,label_plan,display_status
from clock.score_events import signature
from test_sports import config,game


class ScoreboardTextTests(unittest.TestCase):
    def test_old_boards_gain_readable_styles_without_changing_score(self):
        c=config();c['widgets'][0].update(font='sansItalic',color='#112233')
        c['widgets'][0].pop('scoreboardText');w=validate(c)['widgets'][0]
        self.assertEqual(w['font'],'sansItalic');self.assertEqual(w['color'],'#112233')
        self.assertEqual(set(w['scoreboardText']),{'team','status','start','matchup','meta'})
        self.assertTrue(all(s['font']=='pixel' and s['fontSize']==0 and s['visible'] for s in w['scoreboardText'].values()))
        self.assertEqual(config(scoreboardText=[])['widgets'][0]['scoreboardText'],w['scoreboardText'])
        for style in ({'font':'unknown'},{'fontSize':-1},{'fontSize':2049},{'color':'bad'},{'align':'bad'}):
            with self.assertRaises(ValueError):config(scoreboardText={'status':style})

    def test_small_panel_default_rows_are_seven_pixels_and_do_not_overlap(self):
        w=config()['widgets'][0];g=geometry(w,128,64)
        for part,text in [('start','12/14 8:15P'),('matchup','PIT VS JAX'),('meta','NFL NEXT GAME')]:
            rect=g['footer'][part];planned=label_plan(text,w,part,*rect[2:])
            self.assertGreaterEqual(rect[3],7);self.assertGreaterEqual(planned['style']['fontSize'],7);self.assertEqual(planned['text'],text)
        self.assertGreaterEqual(g['status'][1],g['score'][1]+g['score'][3])
        self.assertTrue(all(rect[1]>=g['body']+1 and rect[1]+rect[3]<=64 for rect in g['footer'].values()))
        planned=label_plan('Pittsburgh Steelers',w,'team',32,7,'PIT')
        self.assertEqual(planned['text'],'PIT');self.assertEqual(planned['style']['fontSize'],7)

    def test_visibility_reclaims_footer_space_and_large_styles_stay_in_cells(self):
        w=config()['widgets'][0];initial=geometry(w,128,64)
        w['scoreboardText']['start']['visible']=False;g=geometry(w,128,64)
        self.assertEqual(g['footer']['matchup'][2],126)
        for key in ('matchup','meta'):w['scoreboardText'][key]['visible']=False
        g=geometry(w,128,64);self.assertFalse(g['footer']);self.assertGreater(g['body'],initial['body'])
        for style in w['scoreboardText'].values():style.update(visible=True,fontSize=2048)
        g=geometry(w,128,64)
        self.assertGreaterEqual(g['body'],32)
        for rect in g['footer'].values():self.assertLessEqual(rect[1]+rect[3],64)

    def test_colors_fonts_and_explicit_height_are_independent_of_score(self):
        c=config(scoreboardText={'status':dict(font='pixel8x8',fontSize=8,color='#ff00ff',align='left')});w=c['widgets'][0]
        w.update(color='#ffffff',font='sevenSolid',fontSize=0)
        p=label_plan('Q2 4:20',w,'status',58,8)
        self.assertEqual((p['style']['font'],p['style']['fontSize'],p['style']['color'],p['style']['align']),('pixel8x8',8,'#ff00ff','left'))
        im=render(c,1797198400,scores={'nfl':[game(home=17)]})
        self.assertIn((255,0,255),im.getdata());self.assertIn((255,255,255),im.getdata())
        self.assertEqual(w['color'],'#ffffff')

    def test_short_board_keeps_team_code_and_clock(self):
        w=config()['widgets'][0]
        for part,text,width in [('away','ATL',15),('home','CLE',15),('status','Q4 04:20',28)]:
            plan=label_plan(text,w,part,width,7)
            self.assertEqual(plan['text'],text)
            self.assertGreaterEqual(plan['style']['fontSize'],5)

    def test_section_tokens_and_independent_cells(self):
        from clock.scoreboard import section_text
        c=config(scoreboardLayout='broadcast',scoreboardSeparator=':',scoreboardVs='AT',
                 scoreboardText={'holder':dict(color='#fe02f0'),'ball':dict(color='#85ff03'),
                                 'status':dict(textSizing='fit',textDepth=2)})
        w=c['widgets'][0]
        g=dict(game(home=17),info={'possession':'1'})
        self.assertEqual(section_text(w,g,'{AWAYteam} {HomeScore} {value}','$&{league}'),'ATL 17 $&{league}')
        self.assertEqual(section_text(w,game(state='pre'),'{awayScore}:{homeScore}','AT'),'AT')
        status=label_plan('LIVE',w,'status',40,12)['style']
        self.assertEqual((status['textSizing'],status['textDepth']),('fit',2))
        colors=set(render(c,1797198400,scores={'nfl':[g]}).getdata())
        self.assertTrue({(254,2,240),(133,255,3)} <= colors)

    def test_upcoming_uses_short_status_and_live_clock_uses_espn_value(self):
        g=game(state='pre');g['detail']='12/14 - 8:15 PM EST'
        self.assertEqual(display_status(g,'nfl'),'UPCOMING')
        g.update(state='in',period=3,clock='09:51',detail='9:51 - 3rd')
        self.assertEqual(display_status(g,'nfl'),'Q3 09:51');self.assertEqual(g['clock'],'09:51')
        self.assertEqual(display_status(dict(g,period=2),'nhl'),'P2 09:51')
        self.assertEqual(display_status(dict(g,detail='Halftime'),'nfl'),'Halftime')
        self.assertEqual(display_status(dict(g,state='post'),'nfl'),'FINAL')
        self.assertEqual(display_status(dict(g,detail='Top 3rd',clock='0:00'),'mlb'),'Top 3rd')

    def test_styling_never_rearms_score_actions(self):
        w=config(scoreboardActions=True,scoreActions={'win':dict(sequence='Win')})['widgets'][0];before=signature(w)
        w['scoreboardText']['status'].update(font='monoBold',fontSize=12,color='#00ffff',visible=False)
        self.assertEqual(signature(w),before)

    def test_score_motion_leaves_labels_steady(self):
        from PIL import ImageChops
        c=config();w=c['widgets'][0];w.update(textMotion='float',motionAmount=2,motionPeriod=3)
        a=render(c,1797198400,scores={'nfl':[game(home=17)]},animation_time=0);b=render(c,1797198400,scores={'nfl':[game(home=17)]},animation_time=.75)
        self.assertIsNotNone(ImageChops.difference(a,b).getbbox())
        y=geometry(w,128,64)['status'][1]
        self.assertIsNone(ImageChops.difference(a.crop((0,y,128,64)),b.crop((0,y,128,64))).getbbox())
