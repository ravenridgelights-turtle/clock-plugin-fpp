"""New Year timer and native-resolution, clock-driven celebration."""
import unittest
from datetime import datetime, timedelta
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
        for offset,value in ((86400,'24:00:00'),(43200,'12:00:00'),(3661,'01:01:01'),(61,'00:01:01')):
            now=GOAL-timedelta(seconds=offset)
            self.assertEqual(describe(w,now,TZ)['value'],value)
        self.assertEqual(describe(w,GOAL-timedelta(days=2),TZ)['format'],'days')

    def test_exact_local_midnight_boundaries_and_opt_out(self):
        w=build()['widgets'][0]
        for offset,phase in ((61,''),(60,'drop'),(1,'drop'),(.1,'drop'),(0,'fireworks'),(-89.9,'fireworks'),(-90,'')):
            self.assertEqual(newyear_phase(w,GOAL-timedelta(seconds=offset),TZ),phase)
        self.assertEqual(newyear_phase(dict(w,newYearAnimation=False),GOAL,TZ),'')
        self.assertEqual(newyear_phase(dict(w,countdownPreset='christmas'),GOAL,TZ),'')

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
