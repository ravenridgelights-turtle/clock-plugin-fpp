import io
import json
from pathlib import Path
import unittest
from urllib.error import HTTPError
from unittest.mock import Mock

from clock.provider_limits import ProviderLimits

ROOT=Path(__file__).resolve().parents[1]


class ProviderTests(unittest.TestCase):
    def test_retry_after_shared_across_workers_and_isolated_between_services(self):
        for code,header in [(429,'300'),(503,'Thu, 01 Jan 1970 00:05:00 GMT')]:
            now=[0]
            limits=ProviderLimits(lambda:now[0],lambda:0)
            request=Mock(side_effect=HTTPError('test',code,'Busy',{'Retry-After':header},io.BytesIO()))
            with self.assertRaises(HTTPError):limits.open('sports',request,'a')
            now[0]=299
            with self.assertRaisesRegex(OSError,'pause'):limits.open('sports',request,'b')
            request.assert_called_once()
            limits.check('weather')
            now[0]=300
            limits.check('sports')

    def test_weather_has_a_rolling_limit(self):
        t=[0]
        limits=ProviderLimits(lambda:t[0])
        for _ in range(450):limits.check('weather')
        with self.assertRaisesRegex(OSError,'budget'):limits.check('weather')
        t[0]=60
        limits.check('weather')

    def test_asset_inventory_and_notices(self):
        assets=ROOT/'assets'
        meta=json.loads((assets/'emoji/index.json').read_text())
        self.assertEqual({s['file'] for s in meta['sheets']},{p.name for p in (assets/'emoji').glob('*.png')})
        for name,notice in [('PIXEL_FONT_LICENSE.txt','Bitstream'),('emoji/NOTO_LICENSE.txt','Open Font License'),
                            ('emoji/UNICODE_LICENSE.txt','UNICODE LICENSE V3')]:
            self.assertIn(notice,(assets/name).read_text())
        for name in ('tests/fpp_solar/SunRise.cpp','clock/solar.py'):
            source=(ROOT/name).read_text()
            for author in ('Stephen R. Schmitt','Cyrus Rahman'):
                self.assertIn(author,source)
        self.assertFalse([p for p in assets.rglob('*') if p.suffix.lower() in ('.ttf','.otf','.woff','.woff2','.ttc')])
