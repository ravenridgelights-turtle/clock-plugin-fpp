"""Visible text height and complete letter shapes across source font grids."""
import string
import unittest

from clock.config import FONTS, FONT_FILES, default_config, validate, widget
from clock.render import (GLYPHS, font_for_height, paint_text, plain_measure,
                          pixel_resize, text_image, ticker_layout, ticker_strip)
from PIL import Image


class Fonts(unittest.TestCase):
    def test_long_ticker_survives_validation_without_changing_its_layout(self):
        text=('Happy holidays! JOIN US III gyp 89.3 FM '*80)+'THE END'
        config=validate(dict(default_config(),widgets=[widget('ticker',0,0,128,21,text=text,font='pixel24x32')]))
        self.assertEqual(config['widgets'][0]['text'],text)
        self.assertEqual(ticker_layout(config['widgets'][0]['text'],'pixel24x32',128,128),ticker_layout(text,'pixel24x32',128,128))
        config=validate(dict(default_config(),widgets=[widget('ticker',0,0,128,21,text='A'*7000)]))
        self.assertEqual(len(config['widgets'][0]['text']),6000)

    def test_awkward_strip_scaling_uses_exact_pixel_centers(self):
        source=Image.new('RGBA',(459,41))
        source.putdata([(x%256,y,(x+3*y)%256,255) for y in range(41) for x in range(459)])
        scaled=pixel_resize(source,(1432,128))
        for y in (0,22,61,127):
            for x in range(1432):
                self.assertEqual(scaled.getpixel((x,y)),source.getpixel((((2*x+1)*459)//2864,((2*y+1)*41)//256)))

    def test_selected_height_means_the_same_visible_height_across_fonts(self):
        for font in FONTS:
            if font=='dots': continue  # Deliberate gaps between LED dots.
            for height in (7,9,12,16,21,24,32,64):
                with self.subTest(font=font,height=height):
                    strip=ticker_strip('HINO 01238',font,0,height,'#ffffff','#000000')
                    box=strip.getchannel('A').getbbox()
                    self.assertEqual(strip.height,height)
                    self.assertEqual(box[3]-box[1],height)

    def test_static_and_scrolling_text_share_the_same_height_rule(self):
        for font in FONTS:
            if font=='dots': continue
            canvas=Image.new('RGBA',(512,21))
            paint_text(canvas,'HINO08',dict(font=font,fontSize=0,color='#ffffff',dimColor='#000000',align='left'))
            box=canvas.getchannel('A').getbbox()
            self.assertEqual(box[3]-box[1],21,font)
            canvas=Image.new('RGBA',(512,40))
            paint_text(canvas,'HINO08',dict(font=font,fontSize=21,color='#ffffff',dimColor='#000000',align='left'))
            box=canvas.getchannel('A').getbbox()
            self.assertEqual(box[3]-box[1],21,font)

    def test_bold_alphabet_uses_full_digit_height_and_open_counters(self):
        for char in string.ascii_uppercase+string.digits:
            im=text_image(char,'bold',(255,255,255),(0,0,0))
            box=im.getchannel('A').getbbox()
            self.assertEqual((box[1],box[3]),(0,9),char)
        for char in 'BO08':
            self.assertEqual(text_image(char,'bold',(255,255,255),(0,0,0)).getpixel((3,2))[3],0,char)
        self.assertEqual(len({tuple(GLYPHS['bold'][char]) for char in 'MNWH'}),4)

    def test_large_sources_fall_back_to_readable_grids_at_short_heights(self):
        for font in ('pixel24x32','pixel24x32bold','pixel16x24','pixel16x24bold'):
            self.assertIn(font_for_height(font,7),('compact','pixel'))
            resolved=font_for_height(font,21)
            self.assertLessEqual(GLYPHS['metrics'][resolved].get('cap',7),21)
        self.assertEqual(font_for_height('pixel24x32',64),'pixel24x32')
        self.assertEqual(font_for_height('pixel24x32bold',64),'pixel24x32bold')

    def test_generated_capitals_have_no_blank_margins(self):
        for font in FONTS:
            metrics=GLYPHS['metrics'].get(font,{})
            if metrics.get('family') not in ('regular','bold'): continue
            im=text_image('H',font,(255,255,255),(0,0,0))
            box=im.getchannel('A').getbbox()
            self.assertEqual(box,(0,0,im.width,metrics['cap']),font)
            self.assertLessEqual(len(GLYPHS[font][' '][0]),metrics['cap']//2,font)
            bar=text_image('|',font,(255,255,255),(0,0,0))
            self.assertEqual(bar.getchannel('A').getbbox()[3],metrics['cap'],font)

    def test_measured_width_matches_pixels_for_caps_and_descenders(self):
        for font in FONTS:
            for text in ('JOIN US 89.3 FM','Happy holidays! gyp','III WIDE 123'):
                with self.subTest(font=font,text=text):
                    expected=plain_measure(text,font,21)
                    strip=ticker_strip(text,font,0,21,'#ffffff','#000000')
                    self.assertEqual(strip.size,expected)

    def test_long_variable_width_tickers_keep_every_chunk_and_descender_baseline(self):
        text=('JOIN US III HAPPy gyp 89.3 FM '*150)+'THE END'
        for font in ('bold','pixel24x32','pixel24x32bold','sans'):
            chunks,total,height=ticker_layout(text,font,128,128)
            self.assertEqual(''.join(value for value,_,_ in chunks),text)
            self.assertGreater(total,128)
            for value,start,width in chunks:
                strip=ticker_strip(value,font,128,height,'#ffffff','#000000',text)
                self.assertEqual(strip.width,width,(font,value[-20:]))
                self.assertLessEqual(strip.width*strip.height,262144)

    def test_narrow_letters_are_not_trimmed_when_the_whole_label_fits(self):
        for font in FONTS:
            if font in FONT_FILES: continue
            text='I'*30
            width=plain_measure(text,font,21)[0]
            strip=ticker_strip(text,font,0,21,'#ffffff','#000000')
            self.assertEqual(strip.width,width,font)
            self.assertIsNotNone(strip.getchannel('A').crop((max(0,width-10),0,width,21)).getbbox(),font)


if __name__=='__main__': unittest.main()
