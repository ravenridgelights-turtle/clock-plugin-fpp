"""Test layout, ink bounds, word gaps and clipped scrolling at real panel sizes."""
import unittest
from PIL import Image,ImageDraw
from clock.config import default_config,validate,widget
from clock.render import (natural_part,bitmap_letters,font_for_height,text_height,spaced_plan,
    paint_text,paint_ticker,render,plain_measure,plain_raster,spacing_style)


class TextRuns(unittest.TestCase):
    def test_fixed_text_keeps_height_and_alignment_when_clipped(self):
        settings=dict(font='pixel',integerScale=True,textSizing='height',fontSize=10,
                      color='#ffffff',textMetrics='natural')
        self.assertEqual(text_height(settings,8),10)
        for align,x in [('left',0),('center',40),('right',80)]:
            wide=Image.new('RGBA',(100,10))
            small=Image.new('RGBA',(20,10))
            for target in (wide,small):
                paint_text(target,'FRI SUN',dict(settings,align=align))
            self.assertTrue(small.getbbox())
            self.assertEqual(small.tobytes(),wide.crop((x,0,x+20,10)).tobytes())

    def test_overhangs_kerning_and_whitespace(self):
        for name in ('sansItalic','serifItalic','monoItalic'):
            for height in (8,14,24,36):
                for value in ('fj','j_!','Áf.','É','gyp',' AV '):
                    face,baseline,left,width=natural_part(value,name,height)
                    image=Image.new('RGBA',(width+16,height+16))
                    ImageDraw.Draw(image).text((8-left,8+baseline),value,anchor='ls',font=face,fill='#ffffff')
                    a,t,b,d=image.getbbox()
                    self.assertTrue(8<=a<=b<=8+width and 8<=t<=d<=8+height,(name,height,value,image.getbbox()))
                    tile=plain_raster(value,'@'+name,height,'#ffffff','#000000',width)
                    self.assertEqual(tile.tobytes(),image.crop((8,8,width+8,height+8)).tobytes())
            self.assertGreater(plain_measure(' hi  ','@'+name,25)[0],plain_measure('hi','@'+name,25)[0])
        self.assertLess(plain_measure('AV','@sans',42)[0],sum(plain_measure(t,'@sans',42)[0] for t in 'AV'))

    def test_bitmap_fallback_and_integer_sizes(self):
        self.assertEqual(bitmap_letters('José—Zoë','pixel'),'Jose-Zoe')
        self.assertEqual(font_for_height('@pixel24x32',7),'@pixel')
        self.assertEqual(font_for_height('@pixel24x32',5),'@compact')
        for step in (7,14,21,28):
            self.assertEqual(text_height(dict(font='pixel',integerScale=True),step+2),step)
        for x,y in [(32,32),(64,32)]:
            c=validate(dict(default_config(),width=x,height=y,widgets=[widget('text',0,0,x,y,font='pixel24x32',textMetrics='natural',integerScale=True,text='12:34')]))
            self.assertIsNotNone(render(c).getbbox())

    def test_spacing_and_emoji_geometry(self):
        settings=dict(font='pixel',letterSpacing=2,textWidth=100,wordSpacing=3)
        items,length=spaced_plan('A B',7,spacing_style(settings))
        self.assertEqual(items[1][0]-items[0][2],3)
        self.assertEqual(items[2][0]-items[1][0]-items[1][2],6)
        self.assertEqual(items[2][0]+items[2][2],length)
        self.assertGreater(spaced_plan('A B',7,spacing_style(dict(settings,textWidth=200)))[1],length)
        self.assertEqual(len(spaced_plan('🎄é',7,spacing_style(settings))[0]),2)
        for k,bad in [('textWidth',0),('wordSpacing',-3),('letterSpacing',321)]:
            with self.assertRaises(ValueError):
                validate(dict(default_config(),widgets=[widget('text',0,0,64,32,**{k:bad})]))

    def test_static_ticker_and_end_of_long_message(self):
        w=widget('text',0,0,128,24,font='pixel',text='A B 🎄',letterSpacing=2,wordSpacing=3,
                 textWidth=110,textMetrics='natural',align='left',fontSize=14,speed=1,direction='left',gap=160)
        a=Image.new('RGBA',(128,24));b=a.copy()
        paint_text(a,w['text'],w)
        paint_ticker(b,w,w['text'],0)
        self.assertEqual(a.tobytes(),b.tobytes())
        message='I '*2999+'Z'
        items,width=spaced_plan(message,14,spacing_style(w))
        c=Image.new('RGBA',(128,24));paint_ticker(c,w,message,items[-1][0])
        self.assertTrue(c.getbbox())
        self.assertGreater(width,16384)
