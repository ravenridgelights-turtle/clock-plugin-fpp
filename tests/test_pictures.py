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

    def test_key_then_trim_before_native_geometry_and_animated_offsets(self):
        with tempfile.TemporaryDirectory() as tmp:
            images=Images(tmp)
            def upload(color):
                im=Image.new('RGBA',(8,12),(8,5,1,255))
                im.paste(color,(3,1,5,11))
                im.putpixel((4,9),(10,40,90,128))
                buf=BytesIO();im.save(buf,format='PNG')
                return images.upload(base64.b64encode(buf.getvalue()).decode())['id']
            ident=upload('red')
            key=(0,0,0,0,True,8)
            self.assertEqual(images.prepared_size(ident,0,10,key),(2,10))
            self.assertEqual(images.fitted(ident,2,10,'stretch',100,0,10,key).getpixel((1,8)),(10,40,90,128))
            self.assertEqual(images.prepared_size(ident,0,10,key[:-1]+(7,)),(8,12))
            self.assertIsNone(images.fitted(ident,8,12,crop=key[:-1]+(255,)).getbbox())
            self.assertEqual(images.fitted(ident,8,12).getpixel((0,0)),(8,5,1,255))
            w=widget('image',0,0,128,64,image=ident,artNative=True,trimTransparent=True,transparentBlack=True,
                     blackThreshold=8,travelTiming='duration',travelSeconds=4,travelRepeat='once')
            for angle in (90,180,270):
                cfg=validate(dict(default_config(),widgets=[dict(w,pictureMotion='peek'+str(angle))]))
                plan=prepare(cfg,0,images=images)
                self.assertIsNone(compose(plan,0).getbbox())
                self.assertIsNone(compose(plan,4).getbbox())
                self.assertEqual(compose(plan,2).getbbox(),(59,31,69,33) if angle!=180 else (63,27,65,37))
            with self.assertRaises(ValueError):validate(dict(default_config(),widgets=[dict(w,blackThreshold=256)]))
