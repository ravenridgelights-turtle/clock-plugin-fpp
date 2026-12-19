"""Useful label sizing and bounded optional outline/shadow masks."""
import unittest
from PIL import Image
from pathlib import Path
from clock import text_effects
from clock.config import default_config,validate,widget,animated,FONT_FILES
from clock.render import paint_text,paint_ticker,font_for_height,text_font,text_height,render,prepare,compose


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

    def test_native_bitmap_fonts_keep_their_real_size_in_any_box(self):
        for font,height in (('pixel',7),('pixel7x10bold',10),('pixel12x15bold',15),('pixel24x32bold',32)):
            w=self.options();w.update(font=font,textSizing='native',fontSize=64)
            for box_height in (40,64):
                im=Image.new('RGBA',(256,box_height));paint_text(im,'HINO08',w)
                bounds=im.getchannel('A').getbbox()
                self.assertEqual(bounds[3]-bounds[1],height,(font,box_height))
            self.assertEqual(text_height(w,8),height)
        w.update(textSizing='height',fontSize=30)
        self.assertEqual(text_height(w,8),30)
        im=Image.new('RGBA',(256,8));paint_text(im,'HINO08',w)
        self.assertEqual(im.getchannel('A').getbbox()[3],8)

    def test_real_bold_and_italic_styles_are_local_fonts(self):
        for font in ('sansBold','sansItalic','sansBoldItalic','monoBold','serifBold','serifItalic'):
            self.assertTrue(Path(FONT_FILES[font]).is_file(),font)
            w=self.options();w.update(font=font,fontSize=21)
            im=Image.new('RGBA',(300,32));paint_text(im,'CHRISTMAS',w)
            bounds=im.getchannel('A').getbbox()
            self.assertEqual(bounds[3]-bounds[1],21,font)
            self.assertLessEqual(set(im.getchannel('A').getdata()),{0,255})

    def test_three_dimensional_text_has_colored_sides_in_all_directions(self):
        for direction in ('downright','downleft','upright','upleft'):
            w=self.options();w.update(font='pixel',fontSize=14,textDepth=4,depthDirection=direction,depthColor='#ff0000')
            im=Image.new('RGBA',(90,36));paint_text(im,'HI',w)
            pixels=set(im.getdata())
            self.assertIn((255,0,0,255),pixels,direction)
            self.assertIn((0,255,255,255),pixels,direction)
            self.assertTrue(any(0<r<255 and g==b==0 and a==255 for r,g,b,a in pixels))
            self.assertEqual(im.size,(90,36))

    def test_motion_changes_frames_and_counts_toward_existing_moving_limit(self):
        for motion in ('pop','float','tilt'):
            w=widget('text',0,0,128,64,text='MERRY',font='pixel',textSizing='height',fontSize=21,textDepth=3,textMotion=motion,motionAmount=4,motionPeriod=4)
            c=validate(dict(default_config(),widgets=[w],brightness=100))
            plan=prepare(c,0);frames=[compose(plan,elapsed).tobytes() for elapsed in (0,1,2,3)]
            self.assertGreater(len(set(frames)),1,motion)
            self.assertTrue(animated(c['widgets'][0]))
        w['textMotion']='none'
        self.assertFalse(animated(w))
        raw=dict(default_config(),widgets=[dict(w,id='text'+str(i),textMotion='float') for i in range(5)])
        with self.assertRaises(ValueError):validate(raw)
        # Ignore text-motion settings on widgets that have no text.
        self.assertFalse(animated(dict(w,type='image',textMotion='tilt')))
        for size in ((1,1),(4,4)):
            im=Image.new('RGBA',size);paint_text(im,'HI',dict(w,textDepth=8,textMotion='float'))
            self.assertEqual(im.size,size)

    def test_new_settings_validate_and_legacy_defaults_are_usable(self):
        c=validate(default_config());w=c['widgets'][1]
        self.assertEqual((w['textEffect'],w['fontRendering'],w['textSizing']),('none','crisp','fit'))
        for key,value in (('outlineSize',5),('shadowX',9),('fontRendering','bad'),('textSizing','bad'),('textDepth',9),('depthDirection','bad'),('textMotion','spiral'),('motionPeriod',0),('motionAmount',9)):
            raw=dict(default_config(),widgets=[widget('text',0,0,50,8,**{key:value})])
            with self.assertRaises(ValueError):validate(raw)


class OutlineShapes(unittest.TestCase):
    def test_open_mask_keeps_small_counters_and_corner_gaps(self):
        from PIL import ImageDraw
        alpha=Image.new('L',(9,9))
        d=ImageDraw.Draw(alpha)
        d.rectangle((2,2,6,6),outline=255)
        square=text_effects.border(alpha,2,'square')
        beveled=text_effects.border(alpha,2,'cross')
        opened=text_effects.border(alpha,2,'open')
        self.assertEqual([im.getpixel((4,4)) for im in (square,beveled,opened)],[255,255,0])
        self.assertEqual([im.getpixel((0,0)) for im in (square,beveled,opened)],[255,0,0])
        d.point((4,2),fill=0)
        self.assertEqual(text_effects.border(alpha,2,'open').getpixel((4,4)),255)
        for size in [(1,1),(2,8),(8,2)]:
            im=Image.new('L',size,100)
            self.assertEqual(text_effects.border(im,2,'open').getextrema(),(100,100))

    def test_section_overrides_survive_validation_and_reset(self):
        from clock.render import part_style
        override=dict(textSizing='native',font='pixel',textMetrics='natural',effectFit='clip',
                      textEffect='both',outlineSize=3,outlineShape='open',outlineColor='#ff0000',
                      shadowColor='#0000ff',shadowX=-6,shadowY=4,fontRendering='smooth')
        c=validate(dict(default_config(),widgets=[widget('tune',0,0,128,64,textStyles={'label':override})]))
        w=validate(c)['widgets'][0]
        for k,v in override.items():self.assertEqual(part_style(w,'label')[k],v)
        self.assertEqual(part_style(w,'value')['textEffect'],'none')
        w['textStyles'].clear()
        self.assertEqual(part_style(w,'label')['textEffect'],'none')
        for bad in [dict(outlineShape='miss'),dict(shadowX=9),dict(outlineSize=-1)]:
            with self.assertRaises(ValueError):
                validate(dict(default_config(),widgets=[widget('tune',0,0,128,64,textStyles={'label':bad})]))
