import unittest
from unittest.mock import patch
from clock import weather


class TestLocation(unittest.TestCase):
    @patch('clock.weather.get_json')
    def test_timezone(self,get):
        for bad in (True,91,-91,float('nan'),None,'400'):
            with self.assertRaises(ValueError):weather.timezone_at(bad,-20)
        get.assert_not_called()
        get.return_value={'timezone':'America/Toronto'}
        self.assertEqual(weather.timezone_at(43.7,-79.4),'America/Toronto')
        self.assertIn('timezone=auto',get.call_args.args[0])
        get.return_value={'timezone':'../invalid'}
        with self.assertRaises(ValueError):weather.timezone_at(43.7,-79.4)

    @patch('clock.weather.get_json')
    def test_place(self,get):
        get.return_value={'results':[dict(name='London',admin1='England',country='UK',latitude=51,longitude=0,timezone='Europe/London')]}
        place=weather.search('London, UK')[0]
        self.assertEqual(place['timezone'],'Europe/London')
        self.assertEqual((place['city'],place['region']),('London','England'))
        self.assertIn('name=London&',get.call_args.args[0])
