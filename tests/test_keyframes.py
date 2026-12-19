"""Custom layer paths reuse the cached glyph mask and the normal scene clock."""
import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from clock import render
from clock.config import default_config, validate, widget
from clock.layers import apply, key_style
from clock.service import Clock
from clock.widget_effects import stages
from test_clock import FakeFPP


def setup(**updates):
    values=dict(layerAnimate=True,layerSeconds=4,layerLoop=False,
                layerKeys=[dict(at=0,x=-20,scale=50),dict(at=50,rotate=90,scale=100,tint='#ff0000',opacity=50),
                           dict(at=100,x=20,scale=150,tint='#00ff00',ease='hold')])
    values.update(updates)
    return validate(dict(default_config(),brightness=100,widgets=[
        widget('text',0,0,128,64,text='GO',color='#ffffff',fontSize=14,**values)]))


class KeyframeTests(unittest.TestCase):
    def test_interpolation_starts_at_widget_delay_and_holds_then_settles(self):
        w=setup(startDelay=1,layerOpacity=60)['widgets'][0]
        self.assertEqual(key_style(w,1)['layerX'],-20)
        mid=key_style(w,2)
        self.assertEqual((mid['layerX'],mid['layerScale'],mid['layerRotate']),(-10,75,45))
        self.assertEqual(mid['layerOpacity'],45)
        self.assertEqual(mid['_keyTint'],(255,128,128))
        self.assertEqual(key_style(w,4.99)['layerX'],0)
        self.assertEqual(key_style(w,5)['layerX'],20)
        self.assertEqual(key_style(w,90)['layerX'],20)
        self.assertEqual(key_style(dict(w,layerLoop=True),5)['layerX'],-20)
        base=Image.new('RGBA',(128,64),'#ffffff')
        self.assertEqual(apply(base,w,3).getpixel((64,32)),(255,0,0,77))
        self.assertEqual(base.getpixel((64,32)),(255,255,255,255))
    def test_disabled_keyframes_keep_legacy_static_transform(self):
        c=setup(layerAnimate=False,layerScale=75)
        self.assertEqual(validate(c),c)
        self.assertEqual(render.render(c,animation_time=2).tobytes(),
                         render.render(setup(layerAnimate=False,layerScale=75,layerKeys=[]),animation_time=0).tobytes())
    def test_keyframes_do_not_repaint_the_text(self):
        c=setup()
        with patch('clock.render._paint_widget',wraps=render._paint_widget) as draw:
            plan=render.prepare(c,1798228800,scene_duration=15)
            frames=[render.compose(plan,n/20).tobytes() for n in range(81)]
        self.assertEqual(draw.call_count,1)
        self.assertNotEqual(frames[0],frames[-1])
        self.assertEqual(frames[40],frames[79])
    def test_validation_rejects_invalid_or_unbounded_keyframes(self):
        for entries in [[{}], [dict(at=0),dict(at=1)], [dict(at=1),dict(at=100)],
                        [dict(at=0),dict(at=0),dict(at=100)], [dict(at=0),dict(at=100,tint='red')],
                        [dict(at=0),dict(at=100,ease='other')], [dict(at=0),dict(at=100,opacity=150)],
                        [dict(at=k) for k in range(20)]+[dict(at=100)]]:
            with self.assertRaises(ValueError):setup(layerKeys=entries)
    def test_one_shot_reaches_last_pose_then_stops_scheduling(self):
        with tempfile.TemporaryDirectory() as folder:
            c=Clock(Path(folder)/'data',Path(folder)/'run',FakeFPP())
            for path in [setup(),setup(layerKeys=[])]:
                c.active_config=path
                c.transition_key=stages(path,3.5,15)
                with patch.object(c,'scene_timing',return_value=(3.5,15)):
                    self.assertTrue(c.animation_needed())
                with patch.object(c,'scene_timing',return_value=(4.1,15)):
                    self.assertTrue(c.animation_needed())
                    c.transition_key=stages(path,4.1,15)
                    self.assertFalse(c.animation_needed())
                    view=copy.deepcopy(path)
                    view['widgets'][0]['textMotion']='trainToward'
                    c.active_config=view
                    self.assertTrue(c.animation_needed())
