"""Offline tests for opt-in venue weather, isolated from local weather and actions."""
import unittest
import time
from unittest.mock import patch
from clock.game_info import coordinates,venue_weather
from clock.venue_weather import VenueWeather,fetch,targets
from clock.render import render
from clock.sports import game_time
from test_sports import config,game


class Outdoor(unittest.TestCase):
    def setUp(self):
        self.c=config(scoreboardOutdoor=True,scoreboardWeatherIcon=True,scoreboardInfo='weather',scoreboardLayout='adaptive')
        self.w=self.c['widgets'][0]
        self.g=game()
        self.now=game_time(self.g)
        self.point=coordinates(dict(geo=dict(latitude=40.7,longitude=-74.0)))
        self.g['info']=self.point.copy()
        self.scores={'nfl':[self.g]}
        self.blocked=False
        self.weather=VenueWeather(lambda:self.now,lambda:self.blocked)
        self.row=dict(temperature_2m=60.5,weather_code=3,relative_humidity_2m=55,
                      precipitation=1.1,wind_speed_10m=11.5,is_day=1)
        self.calls=[]
        self.weather.fetch=lambda key:self.calls.append(key) or dict(tempF=61,weatherCode=3,weather='CLOUDY')

    def refresh(self):
        self.weather.refresh(self.c,self.scores)
        end=time.monotonic()+2
        while self.weather.busy and time.monotonic()<end:time.sleep(.001)
        self.assertFalse(self.weather.busy)

    def test_requests_use_venue_and_hourly_forecast(self):
        with patch('clock.weather.get_json',return_value={'current':self.row}) as get:
            info=fetch((40.7,-74,0))
            self.assertIn('latitude=40.7',get.call_args.args[0])
            self.assertIn('current=',get.call_args.args[0])
            w=dict(self.w,scoreboardWeatherFormat='{temp} {condition} {wind} {rain} {humidity}')
            self.assertEqual(venue_weather(w,dict(info,indoor=True),'in'),'OUTSIDE 61F CLOUDY 12MPH 1.1MM 55%')
        self.g['state']='pre'
        self.now-=7200
        key=next(targets(self.c,self.scores,self.now))[2]
        self.assertEqual(key,(40.7,-74,game_time(self.g)))
        hourly={k:[v] for k,v in dict(self.row,time=key[2],precipitation_probability=65).items()}
        with patch('clock.weather.get_json',return_value=dict(hourly=hourly)):
            info=fetch(key)
            self.assertEqual(venue_weather(dict(w,scoreboardWeatherFormat='{chance}'),info,'pre'),'FCST 65%')

    def test_no_action_on_unavailable_paused_hidden_off_or_final(self):
        for bad in [(0,0),(91,2),(4,181),(None,None),('1','2')]:
            self.assertFalse(coordinates(dict(latitude=bad[0],longitude=bad[1])))
        for flag,value in [('hidden',True),('scoreboardOutdoor',False),('scoreboardHideWeather',True),('scoreboardDetails',False)]:
            self.assertFalse(list(targets(dict(widgets=[dict(self.w,**{flag:value})]),self.scores,self.now)))
        self.blocked=True;self.refresh();self.blocked=False
        self.g['state']='post';self.refresh()
        self.g['state']='in';self.g['info']={};self.refresh()
        self.assertEqual(self.calls,[])

    def test_cached_and_expired_readings_and_icon(self):
        self.refresh()
        self.now+=599;self.refresh()
        self.assertEqual(len(self.calls),1)
        s=self.weather.view(self.c,self.scores)
        self.assertNotIn('_venue',self.scores)
        self.assertNotIn('tempF',self.g['info'])
        a=render(self.c,self.now,scores=s)
        self.w['scoreboardWeatherIcon']=False
        self.assertNotEqual(a.tobytes(),render(self.c,self.now,scores=s).tobytes())
        self.now+=1
        def offline(key):
            self.calls.append(key)
            raise OSError()
        self.weather.fetch=offline;self.refresh()
        self.assertTrue(self.weather.view(self.c,self.scores)['_venue'][self.w['id']]['info']['weatherStale'])
        self.now+=179;self.refresh();self.assertEqual(len(self.calls),2)
        self.now+=1021
        self.assertIs(self.weather.view(self.c,self.scores),self.scores)
