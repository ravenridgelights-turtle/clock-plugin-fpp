"""Exercise the same path at different rates without a controller or network."""
import unittest
from unittest.mock import patch
from clock import render,pictures
from clock.config import default_config,validate,widget,animated


class Paths(unittest.TestCase):
    def make(self,**extra):
        item=dict(textMotion='path',pictureMotion='vector',text='HI',artWidth=28,artHeight=12,
                  artX=-78,artY=0,artEndX=0,artEndY=0,travelTiming='duration',travelSeconds=2,
                  travelRepeat='once',textMetrics='natural')
        item.update(extra)
        return validate(dict(default_config(),brightness=100,widgets=[widget('text',0,0,128,64,**item)]))

    def test_first_displayed_frame_to_held_center(self):
        c=self.make()
        with patch('clock.render.travel_art',wraps=render.travel_art) as painter:
            plan=render.prepare(c,0)
            self.assertIsNone(render.compose(plan,0).getbbox())
            start=render.compose(plan,1).getbbox()
            end=render.compose(plan,2).getbbox()
            self.assertLess(start[0],end[0])
            self.assertAlmostEqual((end[0]+end[2])/2,64,delta=1)
            self.assertEqual(render.compose(plan,500).getbbox(),end)
            self.assertEqual(painter.call_count,1)
        self.assertTrue(animated(c['widgets'][0]))
        for rate in (2,5,10,20):
            c['animationFPS']=rate
            self.assertEqual(render.render(c,0,animation_time=1).tobytes(),render.compose(plan,1).tobytes())

    def test_repeat_reverse_holds_and_offscreen(self):
        c=self.make(pictureMotion='downRight',artX=0,travelRepeat='pingpong',startHold=1,endHold=1)
        plan=render.prepare(c,0)
        self.assertIsNone(render.compose(plan,.9).getbbox())
        self.assertIsNone(render.compose(plan,3.1).getbbox())
        self.assertEqual(render.compose(plan,2).tobytes(),render.compose(plan,6).tobytes())
        self.assertIsNotNone(render.compose(plan,2).getbbox())
        w=self.make(pictureMotion='tileLeft',travelRepeat='loop',travelTiming='speed',travelSpeed=18,artGap=8,artX=0)['widgets'][0]
        self.assertEqual([pictures.position(w,128,64,128,64,t)[2] for t in [0,.5,1,2]],[0,-9,-18,0])

    def test_words_and_vertical_letters(self):
        options=dict(textFlow='words',wordSeconds=.1,travelRepeat='pingpong')
        self.assertEqual([render.travel_text(options,'one two three',i/10) for i in range(5)],['one','two','three','two','one'])
        self.assertEqual(render.travel_text(dict(options,travelRepeat='once'),'one two three',50),'three')
        self.assertEqual(render.travel_text(dict(textFlow='vertical'),'Hi! ',0),'H\ni\n!\n ')
        for flow in ('words','vertical'):
            plan=render.prepare(self.make(textFlow=flow,text='BOOK IT',artHeight=55),0)
            self.assertIsNotNone(render.compose(plan,3).getbbox())

    def test_validate_modes_and_cap(self):
        for mode in pictures.MODES:
            plan=render.prepare(self.make(pictureMotion=mode,artX=0),0)
            self.assertIsNotNone(render.compose(plan,1).getbbox(),mode)
        plan=render.prepare(self.make(artWidth=1024,artHeight=1024),0)
        art=next(layer['_travelTile'] for layer in plan['layers'] if isinstance(layer,dict))
        self.assertLessEqual(art.width*art.height,65536)
        for invalid in (dict(pictureMotion='invalid'),dict(wordSeconds=0),dict(travelSpeed=-1)):
            with self.assertRaises(ValueError):self.make(**invalid)
        with self.assertRaises(ValueError):validate(dict(default_config(),widgets=[widget('ticker',0,0,128,16,textMotion='path')]))
