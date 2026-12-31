"""New Year timer and native-resolution, clock-driven celebration."""
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo
from clock.config import default_config, validate, widget
from clock.countdown import describe, newyear_phase, preset_values
from clock.render import render, prepare, compose

TZ='America/New_York'
GOAL=datetime(2027,1,1,tzinfo=ZoneInfo(TZ))

def build(width=128,height=64,**overrides):
    data=preset_values('newyear',(GOAL-timedelta(days=1)).timestamp(),TZ)
    data.update(countdownIconMode='none')
    data.update(overrides)
    c=default_config()
    c.update(width=width,height=height,timezone=TZ,brightness=100,
             widgets=[widget('countdown',0,0,width,height,**data)])
    return validate(c)

class NewYear(unittest.TestCase):
    def test_existing_days_preset_switches_to_hours(self):
        w=build()['widgets'][0]
        for offset,value in ((86400,'24H 0M'),(43200,'12H 0M'),(19500,'5H 25M'),(3900,'1H 5M'),(3661,'1H 1M'),(3600,'1H 0M'),(3599.9,'59M'),(1500,'25M'),(61,'1M'),(59,'59S'),(9,'9S'),(1,'1S'),(.1,'1S')):
            now=GOAL-timedelta(seconds=offset)
            self.assertEqual(describe(w,now,TZ)['value'],value)
        self.assertEqual(describe(w,GOAL-timedelta(days=2),TZ)['format'],'days')

    def test_daytime_icon_is_static_and_has_no_fireworks(self):
        for width,height in ((32,16),(64,32),(96,48),(128,64),(256,128),(32,64)):
            c=build(width,height,countdownIconMode='event')
            w=c['widgets'][0]
            data=describe(w,GOAL-timedelta(hours=5),TZ)
            self.assertTrue(data['tower'])
            self.assertEqual(data['icon'],'')
            self.assertFalse(describe(dict(w,countdownIconMode='none'),GOAL-timedelta(hours=5),TZ)['tower'])
            with patch('clock.newyear.bursts',side_effect=AssertionError('no fireworks during daytime')):
                a=render(c,(GOAL-timedelta(hours=5)).timestamp())
                b=render(c,(GOAL-timedelta(minutes=25)).timestamp())
            region=min(height-2,(width-2)//3)+1
            self.assertEqual(a.crop((0,0,region,height)).tobytes(),b.crop((0,0,region,height)).tobytes())
            self.assertNotEqual(a.tobytes(),b.tobytes())

    def test_exact_local_midnight_boundaries_and_opt_out(self):
        w=build()['widgets'][0]
        for offset,phase in ((61,''),(60,'drop'),(1,'drop'),(.1,'drop'),(0,'fireworks'),(-89.9,'fireworks'),(-90,'')):
            self.assertEqual(newyear_phase(w,GOAL-timedelta(seconds=offset),TZ),phase)
        self.assertEqual(newyear_phase(dict(w,newYearAnimation=False),GOAL,TZ),'')
        self.assertEqual(newyear_phase(dict(w,countdownPreset='christmas'),GOAL,TZ),'')

    def test_countdown_title_row_grows_to_fixed_height(self):
        # User's countdown occupies 128 x 53 below a separate weather line.
        from clock.render import paint_text
        c=build(128,53,countdownIconMode='event',
                textStyles={'title':{'font':'pixel','fontSize':14,'textSizing':'height','color':'#ffffff','visible':True}})
        at=(GOAL-timedelta(hours=5,minutes=29)).timestamp()
        with patch('clock.render.paint_text',wraps=paint_text) as draw:
            render(c,at)
        title=next(call.args[0] for call in draw.call_args_list if call.args[1]=='NEW YEAR')
        value=next(call.args[0] for call in draw.call_args_list if call.args[1]=='5H 29M')
        self.assertEqual(title.size,(82,14))
        self.assertEqual(value.size,(82,36))

        c['widgets'][0]['textStyles']['title']['partHeight']=18
        with patch('clock.render.paint_text',wraps=paint_text) as draw:
            render(c,at)
        title=next(call.args[0] for call in draw.call_args_list if call.args[1]=='NEW YEAR')
        self.assertEqual(title.size,(82,18))

    def test_final_seconds_are_not_zero_padded(self):
        from clock.newyear import label
        c=build()
        with patch('clock.newyear.label',wraps=label) as draw:
            render(c,(GOAL-timedelta(seconds=9)).timestamp())
        labels=[call.args[2] for call in draw.call_args_list]
        self.assertIn('9',labels)
        self.assertNotIn('09',labels)

    def test_native_sizes_and_continuous_wall_clock(self):
        for width,height in ((16,8),(32,16),(64,32),(96,48),(128,64),(256,128),(32,64)):
            with self.subTest(size=(width,height)):
                c=build(width,height)
                frames=[render(c,(GOAL-timedelta(seconds=s)).timestamp()) for s in (3600,60,30,1,0,-3,-9,-90)]
                self.assertTrue(all(f.size==(width,height) and f.getbbox() for f in frames))
                self.assertNotEqual(frames[1].tobytes(),frames[2].tobytes())
                self.assertNotEqual(frames[4].tobytes(),frames[5].tobytes())
                plan=prepare(c,(GOAL-timedelta(seconds=60)).timestamp())
                self.assertTrue(any(isinstance(layer,dict) for layer in plan['layers']))
                a=compose(plan,wall_timestamp=(GOAL-timedelta(seconds=60)).timestamp())
                b=compose(plan,wall_timestamp=(GOAL-timedelta(seconds=30)).timestamp())
                self.assertNotEqual(a.tobytes(),b.tobytes())
