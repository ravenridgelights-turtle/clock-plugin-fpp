"""Clock and ticker regressions use synthetic local values only."""
import unittest
import itertools
from datetime import datetime, timezone
from PIL import Image, ImageChops
from clock.config import default_config, validate, widget
from clock.clock_faces import STYLES, layout, display_layers, has_period
from clock.render import calendar_date, content, paint_text, render, plain_raster, font_for_height


def scene(**kw):
    w=widget('clock',4,14,124,31,font='serif',color='#ffcc00',textEffect='both',
             outlineSize=1,shadowX=5,shadowY=1,textDepth=2,clockShowAmPm=True,
             textStyles={'ampm':dict(color='#00ff00')})
    w.update(kw)
    return validate(dict(default_config(),timezone='UTC',brightness=100,widgets=[w]))


def sample(h=16):
    return datetime(2026,12,29,h,32,9,tzinfo=timezone.utc)


class ClockParts(unittest.TestCase):
    def test_saved_legacy_clock_has_inline_period_and_no_lost_digit_rows(self):
        c=scene()
        w=c['widgets'][0]
        face,parts=layout(w,'','','PM','')
        self.assertEqual(face[3],31)
        self.assertEqual(len(parts),1)
        self.assertEqual(parts[0][0],'ampm')
        self.assertGreater(parts[0][2][0],face[0]+face[2]-1)
        masks=[]
        for hour in (0,4,11,12,16,23):
            frame=render(c,sample(hour).timestamp())
            mask=ImageChops.subtract(frame.getchannel('G'),frame.getchannel('R'))
            x,y,r,d=mask.getbbox()
            self.assertGreaterEqual(d-y,10)
            self.assertGreaterEqual(r-x,12)
            self.assertLessEqual(d,45)
            masks.append(mask.tobytes())
        self.assertEqual(len(set(masks)),2)
        self.assertNotEqual(masks[2],masks[3])
        self.assertEqual(content(w,sample(4),{},'UTC'),'4:32')
        self.assertEqual(content(dict(w,clockLeadingZero=True),sample(4),{},'UTC'),'04:32')
        self.assertEqual(content(dict(w,hour24=True),sample(16),{},'UTC'),'16:32')

    def test_single_free_period_does_not_change_time_or_survive_uncheck(self):
        c=scene(clockAmPmPosition='free',clockAmPmX=122,clockAmPmY=58,
                textStyles={'ampm':dict(color='#00ff00',font='pixel',partWidth=18,partHeight=9)})
        layers=list(display_layers(c))
        self.assertEqual(len(layers),2)
        self.assertEqual([layers[-1][k] for k in ('x','y','w','h')],[110,55,18,9])
        stamp=sample().timestamp()
        with_period=render(c,stamp)
        clock=c['widgets'][0]
        clock['clockShowAmPm']=False
        without_period=render(c,stamp)
        x,y,r,d=ImageChops.difference(with_period,without_period).getbbox()
        self.assertTrue(x>=110 and y>=55 and r<=128 and d<=64)
        self.assertEqual(len(list(display_layers(c))),1)
        clock.update(clockShowAmPm=True,hidden=True)
        self.assertIsNone(render(c,stamp).getbbox())
        clock.update(hidden=False,textTemplate='{value} {AMPM}')
        self.assertFalse(has_period(clock))
        self.assertEqual(len(list(display_layers(c))),1)

    def test_independent_date_and_weather_and_all_face_boundaries(self):
        edges=('top','bottom','left','right')
        positions=('inline','topRight','bottomRight','topLeft','bottomLeft','left','right')
        for w,h in ((1,1),(12,6),(31,9),(60,15),(124,31),(256,64)):
            item=widget('clock',0,0,w,h,clockShowAmPm=True)
            for date,temp,pos in itertools.product(edges,edges,positions):
                item.update(clockDatePosition=date,clockWeatherPosition=temp,clockAmPmPosition=pos)
                body,cells=layout(item,'Tue Dec 29','43°F','PM','09')
                boxes=[body]+[p[2] for p in cells if all(p[2][2:])]
                for x,y,a,b in boxes:
                    self.assertTrue(0<=x<x+a<=w and 0<=y<y+b<=h,(w,h,date,temp,pos,boxes))
                for (x,y,a,b),(i,j,m,n) in itertools.combinations(boxes,2):
                    self.assertTrue(x+a<=i or i+m<=x or y+b<=j or j+n<=y,boxes)
        for style,pos in itertools.product(STYLES,positions):
            c=scene(style=style,clockAmPmPosition=pos,clockShowDate=True,
                    clockShowWeather=True,seconds=True,font='pixel')
            self.assertIsNotNone(render(c,sample().timestamp(),{'temp':43}).getbbox())

    def test_caption_visibility_date_codes_and_invalid_fields(self):
        base=scene(clockShowAmPm=False)
        hidden=scene(clockShowAmPm=False,clockShowWeather=True,hideMissing=True)
        self.assertEqual(render(base,0).tobytes(),render(hidden,0).tobytes())
        fmt='%a %A %b %B %d %m %y %Y %H %I %M %S %p %%'
        self.assertEqual(calendar_date({'clockDateFormat':fmt},sample()),
                         'Tue Tuesday Dec December 29 12 26 2026 16 04 32 09 PM %')
        for key,value in [('clockAmPmPosition','none'),('clockWeatherPosition','free'),
                          ('clockDatePosition','free'),('clockAmPmX',-1),('clockAmPmY',2049)]:
            with self.assertRaises(ValueError):scene(**{key:value})

    def test_inline_pair_alignment_and_hidden_animation(self):
        from clock.config import animated
        for align in ('left','center','right'):
            c=scene(x=0,y=0,w=128,h=12,align=align,font='pixel',textStyles={},
                    textDepth=0,textEffect='none')
            im=render(c,sample().timestamp())
            x,_,right,_=im.getbbox()
            if align=='center':self.assertLess(abs(x+right-128),7)
            if align=='left':self.assertLess(x,3)
            if align=='right':self.assertGreater(right,121)
        w=scene(textStyles={'ampm':dict(textMotion='scrollLeft')})['widgets'][0]
        self.assertTrue(animated(w))
        self.assertFalse(animated(dict(w,clockShowAmPm=False)))

    def test_only_weak_natural_heights_use_the_substitute_grid(self):
        from unittest.mock import patch
        from clock.render import small_grid_header
        with patch('clock.render.weak_line',side_effect=lambda face,h:h in ((11,13) if face.endswith('Crisp') else (5,))):
            self.assertEqual(small_grid_header('sans'),'11,13;5')
            self.assertEqual(font_for_height('@sansCrisp',11),'@pixel')
            self.assertEqual(font_for_height('@sansCrisp',12),'@sansCrisp')
            self.assertEqual(font_for_height('sansCrisp',11),'sansCrisp')
            self.assertEqual(font_for_height('@sans',5),'@compact')
            self.assertEqual(font_for_height('@sans',10),'@sans')

    def test_five_pixel_value_beats_unused_placeholder(self):
        for alignment in ('top','middle','bottom'):
            w=widget('temperature',0,0,15,5,textMetrics='natural',verticalAlign=alignment)
            tile=Image.new('RGBA',(15,5))
            paint_text(tile,'43°F',w)
            self.assertEqual(tile.getbbox()[1::2],(0,5))

    def test_crisp_natural_small_fonts_and_effects(self):
        for h in range(5,10):
            font='@serifItalicCrisp'
            self.assertIn(font_for_height(font,h),('@compact','@pixel'))
            self.assertIsNotNone(plain_raster('4:32 PM',font,h,'#ffffff','#000000',128).getbbox())
        for value,width in [('43°F',15),('DEC 29',22),('TUE',18)]:
            settings=widget('text',0,0,width,5,font='pixel',color='#ffffff',textEffect='both',textDepth=1)
            canvas=Image.new('RGBA',(width,5))
            paint_text(canvas,value,settings)
            self.assertEqual(canvas.getchannel('R').getbbox()[1::2],(0,5))
