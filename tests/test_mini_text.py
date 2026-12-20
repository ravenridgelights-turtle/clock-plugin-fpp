"""Small-panel digits, component opacity and conditional movement."""
import unittest
from PIL import Image
from clock.config import default_config, validate, widget, animated
from clock.fonts import catalog
from clock.render import (text_image, paint_text, paint_ticker, part_style, font_for_height,
                          plain_measure, plain_raster, text_height)
from clock.scoreboard import label_plan


class MiniText(unittest.TestCase):
    def test_small_font_punctuation(self):
        from clock.render import GLYPHS
        for font in ('pixel','bold','compact','miniSeven','pixel8x8'):
            for ch in map(chr, range(33,127)):
                rows=GLYPHS[font][ch.upper()]
                self.assertEqual(len(rows),GLYPHS['metrics'][font]['h'])
                self.assertEqual(len(set(map(len,rows))),1)
                self.assertIn('1',''.join(rows))
            for ch in '~@#|':
                self.assertNotEqual(GLYPHS[font][ch],GLYPHS[font]['?'])

    def test_cardinal_scroll_steps(self):
        from PIL import ImageChops
        from clock.render import prepare, compose
        for fps in (10,20):
            for name,sx,sy in [('Left',-1,0),('Right',1,0),('Down',0,1),('Up',0,-1)]:
                w=widget('text',0,0,128,64,text='Hello! 🎄',fontSize=14,textMotion='scroll'+name,motionSpeed=40)
                plan=prepare(validate(dict(default_config(),brightness=100,animationFPS=fps,widgets=[w])))
                prev=compose(plan,0)
                dx,dy=sx*40//fps,sy*40//fps
                inside=(max(0,dx),max(0,dy),min(128,128+dx),min(64,64+dy))
                visible=0
                for i in range(1,10*fps):
                    frame=compose(plan,i/fps)
                    diff=ImageChops.difference(ImageChops.offset(prev,dx,dy),frame).crop(inside)
                    self.assertIsNone(diff.getbbox(),(name,fps,i))
                    visible+=bool(frame.getbbox())
                    prev=frame
                self.assertGreater(visible,5*fps)

    def test_rare_accents_and_bold_italic_descenders_fit(self):
        from clock.render import natural_part
        from clock.fonts import LEGACY
        for font in LEGACY:
            for h in (7,8,9,12,13,14,18,23,28,64,96):
                for text in ('ÁgjÉ','ÖgyÁf','ÊÅÿ|_','Ág','gypQîș','WÉg','Ḯẁŷj','ÅÅ ÇýpÉ'):
                    face,base,x,width=natural_part(text,font,h)
                    l,t,r,d=face.getbbox(text,anchor='ls')
                    self.assertTrue(0<=t+base<=d+base<=h,(font,text,h))
                    self.assertTrue(0<=l-x<=r-x<=width)

    def test_sizing_rendering_alignment_matrix(self):
        from itertools import product
        for mode,rendering,align,vertical in product(('fit','height','native'),('smooth','crisp'),
                                                      ('left','center','right'),('top','middle','bottom')):
            for font in ('pixel8x12','sansItalic','serifBoldItalic'):
                w=widget('text',0,0,128,64,font=font,fontSize=18,textSizing=mode,fontRendering=rendering,
                         textMetrics='natural',verticalAlign=vertical,align=align)
                tile=Image.new('RGBA',(128,64))
                paint_text(tile,'ÁgjÉ.',w)
                x,y,r,d=tile.getbbox()
                center=(x+r)//2,(y+d)//2
                self.assertLess(abs(center[0]-{'left':20,'center':64,'right':108}[align]),18,(w,center))
                self.assertLess(abs(center[1]-{'top':9,'middle':32,'bottom':55}[vertical]),7,(w,center))

    def test_small_strokes_and_punctuation(self):
        self.assertIn('miniSeven', [v for f in catalog() for v in f['styles'].values()])
        self.assertEqual(text_height(dict(font='miniSeven',textSizing='native'),40),9)
        for font in ('dots','seven','sevenSolid','miniSeven'):
            self.assertEqual(font_for_height('@'+font,7),'@pixel')
            for size in (5,7,8,9,11,13,14,15,16,17,18,19,20,21,28):
                digits = set()
                for letter in '0123456789:.':
                    width = plain_measure(letter,font,size)[0]
                    im = plain_raster(letter,font,size,'#ffffff','#000000',256)
                    self.assertEqual(im.width,width)
                    self.assertIsNotNone(im.getchannel('R').getbbox(),(font,size,letter))
                    if letter.isdigit():
                        digits.add(im.tobytes())
                self.assertEqual(len(digits),10,(font,size))
        self.assertEqual(text_image('8','miniSeven','white','black').getchannel('A').histogram()[-1],21)
        self.assertEqual(text_image(':','miniSeven','white','black').getchannel('A').histogram()[-1],2)

    def test_alpha_scales_once_with_effects_and_motion(self):
        for motion in ('none','float','scrollLeft','trainToward'):
            for opacity,peak in ((100,255),(60,153),(0,0)):
                output = Image.new('RGBA',(128,48))
                paint_text(output,'ABC',dict(font='pixel',fontSize=14,textDepth=1,textEffect='outline',
                                             textOpacity=opacity,textMotion=motion,dimColor='#000000',color='#ffffff',_elapsed=7))
                self.assertEqual(output.getchannel('A').getextrema()[1],peak,motion)
        im=Image.new('RGBA',(128,32))
        paint_ticker(im,dict(textOpacity=40,font='pixel',speed=10,gap=3,direction='left',
                             color='#ffffff',dimColor='#000000'),'ABC',11)
        self.assertEqual(im.getchannel('A').getextrema()[1],102)

    def test_fit_and_overflow_use_the_same_cell(self):
        style = dict(fontSize=9, font='miniSeven', textOpacity=40, partWidth=43,
                     partHeight=9, textMotion='scrollOverflow', motionSpeed=9)
        w1=widget('tune',0,0,128,32,textStyles={'label':style},textOpacity=85)
        w2=widget('scoreboard',0,0,128,64,scoreboardText={'start':style})
        tune,board=validate(dict(default_config(),widgets=[w1,w2]))['widgets']
        for w in (tune,board):
            self.assertTrue(animated(w))
        for part in (part_style(tune,'label'),label_plan('0123456789',board,'start',43,9)['style']):
            self.assertEqual(part['textOpacity'],40)
            def frame(text,elapsed):
                im=Image.new('RGBA',(90,32))
                paint_text(im,text,dict(part,_elapsed=elapsed))
                return im
            self.assertEqual(frame('88',0).tobytes(),frame('88',1).tobytes())
            self.assertNotEqual(frame('0123456789',0).tobytes(),frame('0123456789',2).tobytes())
            self.assertEqual(frame('88',0).getchannel('A').getextrema()[1],102)
        for invalid in (-1,101):
            with self.assertRaises(ValueError):
                validate(dict(default_config(),widgets=[dict(w1,textOpacity=invalid)]))
