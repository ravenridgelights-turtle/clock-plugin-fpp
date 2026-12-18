import base64
from io import BytesIO
import tempfile
import unittest
from PIL import Image
from clock.config import animated,validate,widget,default_config
from clock.images import Images
from clock.pictures import position,MODES
from clock.render import prepare,compose


class Pictures(unittest.TestCase):
    def test_geometry(self):
        w=dict(artWidth=32,pictureMotion='left',travelSpeed=40,travelRepeat='once')
        self.assertEqual([position(w,128,64,16,8,t)[:4] for t in (0,2,4,100)],[(32,16,x,24) for x in (128,48,-32,-32)])
        self.assertEqual(position(dict(w,travelReverse=True),128,64,16,8,1)[2],8)
        self.assertEqual(position(dict(w,travelRepeat='pingpong'),128,64,16,8,6)[2],48)
        self.assertEqual(position(dict(w,startHold=2),128,64,16,8,1)[2],128)
        for mode in MODES:
            a,b,*_=position(dict(w,pictureMotion=mode,artWidth=1024,artHeight=1024,artScale=400),128,64,16,8,2)
            self.assertLessEqual(a*b,65536)

    def test_moving_png_is_not_flattened(self):
        with tempfile.TemporaryDirectory() as tmp:
            images=Images(tmp)
            buf=BytesIO();Image.new('RGBA',(16,8),'red').save(buf,format='PNG')
            ident=images.upload(base64.b64encode(buf.getvalue()).decode())['id']
            for mode in MODES:
                w=widget('image',0,0,128,64,image=ident,pictureMotion=mode,artWidth=32,travelTiming='duration',travelSeconds=4,travelRepeat='once')
                cfg=validate(dict(default_config(),widgets=[w]));plan=prepare(cfg,0,images=images)
                self.assertEqual(animated(cfg['widgets'][0]),mode!='still')
                self.assertIsNotNone(compose(plan,2).getbbox(),mode)
                if mode in ('up','down','left','right','downLeft','upRight'):
                    self.assertIsNone(compose(plan,0).getbbox())
                    self.assertIsNone(compose(plan,4).getbbox())
            with self.assertRaises(ValueError):validate(dict(default_config(),widgets=[dict(w,travelSpeed=0)]))
