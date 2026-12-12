"""Useful label sizing and bounded optional outline/shadow masks."""
import unittest
from PIL import Image
from clock.config import default_config,validate,widget
from clock.render import paint_text,paint_ticker,font_for_height,text_font


class TextControls(unittest.TestCase):
    def options(self,**extra):
        return dict(font='sans',fontSize=14,fontRendering='crisp',textSizing='height',textEffect='none',color='#00ffff',dimColor='#17283d',align='left',**extra)

    def test_three_outline_fonts_have_crisp_pixels_at_independent_heights(self):
        for font in ('sans','mono','serif'):
            for height in (7,10,14,21):
                w=self.options();w.update(font=font,fontSize=height)
                canvas=Image.new('RGBA',(200,32));paint_text(canvas,'CHRISTMAS',w)
                alpha=canvas.getchannel('A')
                self.assertEqual(alpha.getbbox()[3]-alpha.getbbox()[1],height,(font,height))
                self.assertLessEqual(set(alpha.getdata()),{0,255})
            self.assertEqual(font_for_height(font+'Crisp',7),'pixel')

    def test_smooth_rendering_stays_available(self):
        w=self.options();w['fontRendering']='smooth'
        canvas=Image.new('RGBA',(200,32));paint_text(canvas,'CHRISTMAS',w)
        self.assertTrue(any(0<a<255 for a in canvas.getchannel('A').getdata()))
        self.assertEqual(text_font(w),'sans')

    def test_height_mode_keeps_size_when_long_label_overflows(self):
        for font in ('pixel','sans','mono','serif'):
            w=self.options();w.update(font=font,fontSize=14)
            clip=Image.new('RGBA',(50,24));paint_text(clip,'CHRISTMAS AT TURTLE PLATES',w)
            fit=Image.new('RGBA',(50,24));paint_text(fit,'CHRISTMAS AT TURTLE PLATES',dict(w,textSizing='fit'))
            self.assertEqual(clip.getchannel('A').getbbox()[3]-clip.getchannel('A').getbbox()[1],14,font)
            self.assertLess(fit.getchannel('A').getbbox()[3]-fit.getchannel('A').getbbox()[1],14,font)
        canvas=Image.new('RGBA',(50,24));paint_text(canvas,'🎄CHRISTMAS',dict(w,font='pixel'))
        self.assertEqual(canvas.getchannel('A').getbbox()[3]-canvas.getchannel('A').getbbox()[1],14)

    def test_outline_and_shadow_colors_paint_only_inside_widget(self):
        w=self.options();w.update(font='pixel',fontSize=7,textEffect='both',outlineColor='#ff0000',outlineSize=1,shadowColor='#0000ff',shadowX=3,shadowY=3)
        im=Image.new('RGBA',(32,18));paint_text(im,'HI',w)
        pixels=set(im.getdata())
        self.assertIn((255,0,0,255),pixels)
        self.assertIn((0,0,255,255),pixels)
        self.assertIn((0,255,255,255),pixels)
        self.assertIsNone(im.getchannel('A').crop((0,0,32,2)).getbbox())

    def test_effects_handle_tiny_and_scrolling_widgets_without_large_message_masks(self):
        c=validate(dict(default_config(),widgets=[widget('ticker',0,0,128,20,text='WELCOME '*500,textEffect='both',outlineSize=2,shadowX=-3,shadowY=2)]))
        w=c['widgets'][0];im=Image.new('RGBA',(128,20));paint_ticker(im,w,w['text'],1000)
        self.assertEqual(im.size,(128,20));self.assertIsNotNone(im.getchannel('A').getbbox())
        for size in ((1,1),(4,4)):
            im=Image.new('RGBA',size);paint_text(im,'HI',w)
            self.assertEqual(im.size,size)

    def test_new_settings_validate_and_legacy_defaults_are_usable(self):
        c=validate(default_config());w=c['widgets'][1]
        self.assertEqual((w['textEffect'],w['fontRendering'],w['textSizing']),('none','crisp','fit'))
        for key,value in (('outlineSize',5),('shadowX',9),('fontRendering','bad'),('textSizing','bad')):
            raw=dict(default_config(),widgets=[widget('text',0,0,50,8,**{key:value})])
            with self.assertRaises(ValueError):validate(raw)
