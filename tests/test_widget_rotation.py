"""Rotate the whole widget, without trimming artwork to its unrotated bounds."""
import unittest
from PIL import Image, ImageOps
from clock.config import default_config,validate,widget
from clock.layers import place
from clock.render import render


class WidgetRotation(unittest.TestCase):
    def test_quarter_turns_and_mirrors(self):
        tile=Image.new('RGBA',(34,8))
        for y in range(8):
            for x in range(34):tile.putpixel((x,y),(x*7,y*31,173,255))
        for angle in (-90,90,180,270):
            with self.subTest(angle=angle):
                layer=dict(x=12,y=22,widgetAngle=angle)
                frame=Image.new('RGBA',(64,64))
                place(frame,tile,layer)
                expected=tile.rotate(-angle,expand=True)
                x=29-expected.width//2
                y=26-expected.height//2
                self.assertEqual(frame.getbbox(),(x,y,x+expected.width,y+expected.height))
                self.assertEqual(frame.crop(frame.getbbox()).tobytes(),expected.tobytes())
                other=Image.new('RGBA',frame.size)
                place(other,ImageOps.mirror(tile),dict(layer,widgetAngle=-angle))
                self.assertEqual(other.crop(other.getbbox()).tobytes(),ImageOps.mirror(expected).tobytes())

    def test_saved_static_and_moving_layers(self):
        for extra in ({},{'layerAnimate':True,'layerScaleEnd':100},{'blendMode':'add'}):
            w=widget('line',48,30,32,4,color='#00ff00',widgetAngle=90,**extra)
            c=validate(dict(default_config(),brightness=100,widgets=[w]))
            self.assertEqual(validate(c),c)
            frame=render(c,animation_time=1)
            self.assertEqual(frame.getbbox(),(62,16,66,48))
            self.assertIn((128,(0,255,0)),frame.getcolors())

    def test_panel_edge_and_invalid_angle(self):
        w=widget('line',0,0,32,4,color='#00ff00',widgetAngle=90)
        raw=dict(default_config(),brightness=100,widgets=[w])
        self.assertEqual(render(validate(raw)).getbbox(),(14,0,18,18))
        for bad in (-361,361,True,'a'):
            with self.assertRaises(ValueError):validate(dict(raw,widgets=[dict(w,widgetAngle=bad)]))
