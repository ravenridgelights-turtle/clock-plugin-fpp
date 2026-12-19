"""Keep shrinking labels stable and keep offscreen pixels out of composites."""
import unittest
from unittest.mock import patch
from PIL import Image
from clock.config import widget
from clock.image_resize import composite_visible
from clock.render import (line_plan, paint_text, paint_ticker, ticker_layout, ticker_strip,
                          visible_chunks, text_font)


class NumericText(unittest.TestCase):
    def test_width_changes_keep_the_same_fitted_line_height(self):
        pairs=[
            ('clock',{},'9:59','10:00'),
            ('clock',dict(timeSeparator='.'),'9.59','10.00'),
            ('clock',dict(timeSeparator=''),'959','1000'),
            ('clock',dict(timeSeparator=' | '),'9 | 59 | 59','10 | 00 | 00'),
            ('temperature',{},'3°F','-12°F'),
            ('temperature',dict(temperatureUnit=' F'),'2 F','102 F'),
            ('scoreboard',{},'7 - 3','14 - 10'),
            ('scoreboard',dict(scoreboardLeague='nba'),'9 - 9','104 - 101')]
        for kind,options,a,b in pairs:
            for align in ('top','middle','bottom'):
                for gap in (0,1):
                    w=widget(kind,0,0,64,32,verticalAlign=align,textMetrics='natural',letterSpacing=gap,**options)
                    self.assertEqual(line_plan(a,w,64,32)[1],line_plan(b,w,64,32)[1])
                    def painted(text):
                        tile=Image.new('RGBA',(64,32))
                        paint_text(tile,text,w)
                        bounds=tile.getbbox()
                        return bounds[1],bounds[3]
                    self.assertEqual(painted(a),painted(b),(w,a,b))

    def test_fixed_and_old_layouts_keep_their_rules(self):
        w=widget('clock',0,0,64,32,verticalAlign='top')
        self.assertNotEqual(line_plan('9:59',w,64,32)[1],line_plan('10:00',w,64,32)[1])
        for size in (8,16,30):
            exact=dict(w,textSizing='height',fontSize=size,textMetrics='natural')
            self.assertEqual(line_plan('10:00',exact,64,32)[1],size)


class VisiblePixels(unittest.TestCase):
    def test_offsets_match_whole_alpha_composite(self):
        dest=Image.new('RGBA',(21,11),(61,94,136,170))
        art=Image.frombytes('RGBA',(80,26),bytes(n%256 for n in range(80*26*4)))
        for x in (-81,-80,-79,-65,-1,0,5,20,21,25):
            for y in (-27,-25,-18,-2,0,7,10,12):
                expected=dest.copy()
                expected.alpha_composite(art,(x,y))
                actual=dest.copy()
                composite_visible(actual,art,x,y)
                self.assertEqual(actual.tobytes(),expected.tobytes(),(x,y))

    def test_only_visible_area_is_composited(self):
        art=Image.new('RGBA',(16384,16),'white')
        target=Image.new('RGBA',(128,16))
        with patch.object(target,'alpha_composite') as combine:
            composite_visible(target,art,-9400,0)
            combine.assert_called_once_with(art,(0,0),(9400,0,9528,16))
        chunks=[('x',n*16,16) for n in range(6000)]
        self.assertEqual(list(visible_chunks(chunks,-5995*16,128)),chunks[-5:])
        self.assertEqual(list(visible_chunks([],0,64)),[])

    def test_both_directions_at_every_boundary_and_wrap(self):
        text='TUNE TO 89.3 FM 🎄  '*250+'FINISH'
        for height in (16,64):
            w=widget('ticker',0,0,128,height,textMetrics='natural',speed=1,gap=12)
            font=text_font(w)
            chunks,total,_=ticker_layout(text,font,height,height)
            self.assertGreater(len(chunks),1)
            period=total+w['gap']
            for direction in ('left','right'):
                w['direction']=direction
                for _,start,_ in chunks:
                    offset=(start-61)%period
                    elapsed=offset if direction=='left' else (-offset)%period
                    actual=Image.new('RGBA',(128,height))
                    expected=actual.copy()
                    paint_ticker(actual,w,text,elapsed)
                    for x in (-offset,period-offset):
                        for part,x0,width in chunks:
                            left=x+x0
                            if left>=128 or left+width<=0:continue
                            strip=ticker_strip(part,font,height,height,w['color'],w['dimColor'],text)
                            self.assertEqual(strip.width,width)
                            expected.alpha_composite(strip,(left,0))
                    self.assertEqual(expected.tobytes(),actual.tobytes(),(height,direction,start))
