"""Match the real FPP 10.5 calculation, including DST and solar offsets."""
import json
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime,timezone
from pathlib import Path

from clock.config import validate,default_config,zone
from clock.solar import Solar,anchors,calculate
from clock.fpp import FPP


@unittest.skipUnless(shutil.which('g++'),'C++ reference compiler required; CI provides it')
class SchedulerSolarReference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.tmp.cleanup)
        cls.executable=str(Path(cls.tmp.name)/'solar')
        root=Path(__file__).parent/'fpp_solar'
        subprocess.run(['g++','-std=c++17','-O2',str(root/'SunRise.cpp'),str(root/'oracle.cpp'),'-o',cls.executable],check=True,capture_output=True)

    def test_matches_fpp_for_seasons_dst_equator_southern_and_polar_locations(self):
        cases=[(33.99,-83.57,'America/New_York',day) for day in ('2026-12-12','2027-03-14','2027-11-07','2027-06-21')]
        cases += [(0,0,'UTC','2027-03-21'),(-33.86,151.2,'Australia/Sydney','2026-12-12'),
                  (69.65,18.96,'Europe/Oslo','2026-12-21'),(69.65,18.96,'Europe/Oslo','2027-06-21')]
        for lat,lon,tz,day in cases:
            noon=int(datetime.fromisoformat(day).replace(hour=12,tzinfo=zone(tz)).timestamp())
            for civil in (False,True):
                with self.subTest(location=(lat,lon),day=day,civil=civil):
                    ref=json.loads(subprocess.check_output([self.executable,str(lat),str(lon),str(noon),str(int(civil))],text=True))
                    rise,setting=calculate(lat,lon,noon,civil)
                    self.assertEqual(rise is not None,ref['hasRise'])
                    self.assertEqual(setting is not None,ref['hasSet'])
                    if rise is not None:self.assertLessEqual(abs(rise-ref['rise']),1)
                    if setting is not None:self.assertLessEqual(abs(setting-ref['set']),1)


class SolarBehavior(unittest.TestCase):
    def setUp(self):
        self.at=datetime(2026,12,12,17,tzinfo=timezone.utc).timestamp()
        self.solar=Solar(None,lambda:self.at);self.solar.timezone='America/New_York'
        self.solar.coordinates=(33.99,-83.57);self.solar.fetched=self.at
        self.settings=validate(default_config())['dayNight']

    def test_uses_fpp_location_and_reports_dawn_dusk_with_offsets(self):
        s=self.solar.snapshot(self.settings)
        self.assertEqual(s['phase'],'day');self.assertLess(s['events']['Dawn'],s['events']['SunRise'])
        self.assertGreater(s['events']['Dusk'],s['events']['SunSet'])
        changed=self.solar.snapshot(dict(self.settings,dayOffset=15,nightOffset=-20))
        self.assertEqual(changed['events']['day'],s['events']['day']+900)
        self.assertEqual(changed['events']['night'],s['events']['night']-1200)
        self.at=s['events']['night'];self.assertEqual(self.solar.snapshot(self.settings)['phase'],'night')

    def test_fixed_time_mode_needs_no_location_or_network_and_handles_midnight(self):
        self.solar.coordinates=None
        settings=dict(self.settings,dayStart='time',nightStart='time',dayTime='07:00',nightTime='19:00')
        for hour,phase in ((0,'night'),(6,'night'),(7,'day'),(18,'day'),(19,'night')):
            self.at=datetime(2026,12,12,hour,tzinfo=zone('America/New_York')).timestamp()
            self.assertEqual(self.solar.snapshot(settings)['phase'],phase)
        self.assertFalse(self.solar.refresh(settings,True))

    def test_no_location_does_not_guess_and_stale_coordinates_expire(self):
        self.solar.coordinates=None;self.assertIsNone(self.solar.snapshot(self.settings)['phase'])
        self.solar.coordinates=(33.99,-83.57);self.solar.fetched=self.at-86401
        self.assertIsNone(self.solar.snapshot(self.settings)['phase'])

    def test_polar_fallback_matches_fpp_eight_am_and_eight_pm(self):
        events,fallback=anchors('2026-12-21',69.65,18.96,'Europe/Oslo')
        self.assertTrue(fallback)
        self.assertEqual(datetime.fromtimestamp(events['SunRise'],zone('Europe/Oslo')).hour,8)
        self.assertEqual(datetime.fromtimestamp(events['SunSet'],zone('Europe/Oslo')).hour,20)

    def test_location_reader_requests_only_fpp_coordinate_settings(self):
        fpp=FPP();paths=[]
        def request(path):paths.append(path);return {'value':'33.99' if path.endswith('Latitude') else '-83.57'}
        fpp.request=request
        self.assertEqual(fpp.solar_settings(),(33.99,-83.57))
        self.assertEqual(paths,['/api/settings/Latitude','/api/settings/Longitude'])
        for value in ('','N33',float('inf'),True,999):
            fpp.request=lambda path:{'value':value}
            with self.assertRaises((ValueError,TypeError)):fpp.solar_settings()


if __name__=='__main__':unittest.main()
