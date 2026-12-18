import unittest
from unittest.mock import Mock
from PIL import Image
from clock.config import widget,validate,default_config
from clock.render import natural_part,paint_text,paint_ticker,render,ticker_layout,ticker_strip
from clock.fonts import usable


class Typography(unittest.TestCase):
    def test_baseline_and_dimensions(self):
        for font in ('sans','sansItalic','serifBold','mono'):
            m=[natural_part(t,font,28) for t in ('HELLO','hello','gyp','.',':','Ág','jazz')]
            self.assertEqual(len({(face.size,baseline) for face,baseline,*_ in m}),1)
            self.assertLessEqual(m[3][-1],m[3][0].size)
            self.assertLess(m[0][0].size,35)
            self.assertGreater(natural_part(' hello ',font,28)[-1],m[1][-1])
            def strip(t):return ticker_strip(t,'@'+font,28,28,'#ffffff','#000000').getbbox()
            self.assertLess(strip('.')[3]-strip('.')[1],strip('HELLO')[3]-strip('HELLO')[1])
            self.assertGreater(strip('gyp')[3],strip('HELLO')[3])
            self.assertIsNotNone(strip('jazz'))

    def test_reject_extreme_invisible_and_missing(self):
        font=Mock(size=24)
        font.getmetrics.return_value=(18,6)
        font.getlength.return_value=229152
        font.getbbox.return_value=(0,0,229152,20)
        self.assertFalse(usable(font))
        font.getmask.assert_not_called()
        font.getlength.return_value=12
        font.getbbox.return_value=(0,-16,12,4)
        font.getmask.return_value=Image.new('L',(12,20)).im
        self.assertFalse(usable(font))
        font.getmask.return_value=Image.new('L',(12,20),255).im
        self.assertFalse(usable(font))

    def test_missing_selection_round_trip(self):
        w=widget('text',0,0,120,16,text='Aa',font='os_111111111111',fontFamily='Missing family',fontStyle='italic')
        c=validate(validate(dict(default_config(),widgets=[w])))
        f=c['widgets'][0]
        self.assertEqual((f['font'],f['fontMissing'],f['fontFamily'],f['fontStyle']),('sans',w['font'],'Missing family','italic'))
        self.assertTrue(render(c).getbbox())

    def test_effect_padding_and_ticker_identity(self):
        w=widget('ticker',0,0,124,16,text='Hi 89.3 gyp',font='sans',fontRendering='smooth',textMetrics='natural',effectFit='clip',direction='left',gap=140,speed=30,color='#ffffff')
        def pixels(motion,**extra):
            im=Image.new('RGBA',(124,16))
            (paint_ticker(im,dict(w,**extra),w['text'],0) if motion else paint_text(im,w['text'],dict(w,align='left',**extra)))
            return im.getchannel('R').point(lambda v:255 if v>220 else 0).tobytes()
        self.assertEqual(pixels(True),pixels(False))
        w.update(font='pixel',text='SHOW')
        self.assertEqual(pixels(True),pixels(True,textEffect='both',outlineSize=2,shadowX=3))
        self.assertNotEqual(pixels(True),pixels(True,textEffect='both',outlineSize=2,effectFit='inside'))

    def test_chunks_and_small_to_large_output(self):
        text='Test gyp 🎄 12:31 '*220
        for font in ('@sansItalic','@pixel24x32'):
            pieces,_,_=ticker_layout(text,font,60,60)
            self.assertEqual(''.join(v for v,_,_ in pieces),text)
            for v,_,width in pieces:
                im=ticker_strip(v,font,60,60,'#ffffff','#000000',text)
                self.assertEqual(width,im.width)
                self.assertLessEqual(width*60,262144)
        for width,height in ((32,32),(64,32),(64,64),(128,64),(192,96),(256,128),(512,256),(32,96),(512,24)):
            c=validate(dict(default_config(),width=width,height=height,widgets=[widget('text',0,0,width,height,text='Hyg!',font='sansItalic',textMetrics='natural')]))
            self.assertIsNotNone(render(c).getbbox())

    def test_text_lines_overrides_and_templates(self):
        from clock.render import line_plan,content
        from datetime import datetime
        t=datetime(2026,12,17,3,4,5)
        self.assertEqual(content(dict(type='clock',clockLeadingZero=True),t,{},'UTC'),'03:04')
        self.assertEqual(content(dict(type='text',text='{hour}:{minute}:{second} {monthName} {unknown}'),t,{},'UTC'),'3:04:05 December {unknown}')
        w=widget('text',0,0,128,64,text='ONE TWO\nTHREE',wrapText=True,textPadding=2,lineGap=3,verticalAlign='top',textOffsetX=3,fontSize=7,textSizing='height',align='left')
        self.assertEqual(line_plan(w['text'],w,36,64),(['ONE','TWO','THREE'],7,27))
        c=validate(validate(dict(default_config(),widgets=[w])))
        self.assertEqual(render(c).getbbox()[:2],(5,2))
        for style in ('dots','flip','digital'):
            clock=widget('clock',0,0,128,64,style=style,textStyles={('hour' if style=='flip' else 'value'):dict(font='pixel',text='ABC',color='#ff0000')})
            c=validate(dict(default_config(),brightness=100,widgets=[clock]))
            self.assertIn((255,0,0),render(c).getdata())
