import base64
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from clock import fonts
from clock.user_fonts import CHUNK,UserFonts
from clock.config import default_config,validate,widget
from clock.render import render


class UploadedFonts(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir=Path(tmp.name)
        self.upload=UserFonts(self.dir)
        self.data=Path(fonts.file_for('sans')).read_bytes()

    def send(self,data):
        result={}
        for offset in range(0,len(data),CHUNK):
            request=dict(size=len(data),offset=offset,token=result.get('token'),
                         data=base64.b64encode(data[offset:offset+CHUNK]).decode())
            result=self.upload.upload(request,0,lambda:False)
        return result['font']

    def test_guards(self):
        with self.assertRaisesRegex(ValueError,'pause'):self.upload.upload({},0,lambda:True)
        for data in (b'bad',b'x'*256,b'OTTO'+b'x'*128):
            with self.assertRaises(ValueError):self.send(data)
        with self.assertRaisesRegex(ValueError,'Restart'):
            self.upload.upload(dict(offset=1,size=13,data='AAAAAAAAAAAAAAAA',token='..'),0,lambda:False)
        self.assertEqual(self.upload.files(),[])

    @unittest.skipUnless(shutil.which('ots-sanitize'),'Requires Debian opentype-sanitizer')
    def test_real_sanitizer(self):
        self.roundtrip()

    def test_registration_and_reload(self):
        with patch('clock.user_fonts.sanitize',shutil.copyfile):
            self.roundtrip()

    def roundtrip(self):
        self.addCleanup(fonts.FONTS.intersection_update,set(fonts.FONTS))
        with patch.dict(fonts.FONT_FILES),patch.dict(fonts.FAMILIES),patch.dict(fonts.FACE_INFO):
            key=self.send(self.data)
            self.assertEqual(key,self.send(self.data))
            self.assertEqual(len(self.upload.files()),1)
            self.assertTrue(Path(fonts.file_for(key)).is_relative_to(self.dir))
            fonts.FONTS.remove(key)
            UserFonts(self.dir)
            self.assertEqual(fonts.normalize(key),key)
            cfg=validate(dict(default_config(),widgets=[widget('text',0,0,62,16,text='SUN',font=key)]))
            self.assertIsNotNone(render(cfg).getbbox())
