"""Venue display is based on the game feed, independently of panel weather."""
import unittest
from datetime import datetime,timezone
from clock.config import default_config,validate,widget
from clock.game_info import footer
from clock.scoreboard import label_plan
from test_sports import game


def board(**options):
    return dict(scoreboardLeague='nfl',scoreboardLayout='adaptive',scoreboardInfo='local',**options)


def values(w,g,now):
    return footer(dict(w,w=128),g,now,'03/08 7:30A','UPCOMING')


def cases():
    # Exercise daylight saving transitions, day boundaries and fractional offsets
    # with the actual browser renderer as well as the service.
    for zone in ['America/New_York','America/Chicago','America/Phoenix','America/Los_Angeles',
                 'America/Toronto','Pacific/Honolulu','Asia/Kathmandu','Europe/London','UTC','Bad/Zone',None]:
        for instant in ['2026-03-08T06:59:00','2026-11-01T05:59:00','2026-07-20T01:05:00']:
            now=datetime.fromisoformat(instant).replace(tzinfo=timezone.utc)
            g=game(state='pre',date='2026-03-08T07:30:00Z')
            g['info']=dict(zone=zone,indoor=True,tempF=32,weather='Cloudy',windMph=8,rainMm=3.5,humidity=78,chance=60)
            for opts in [{},dict(scoreboardStartZone='both'),dict(scoreboardStartZone='venue'),
                         dict(scoreboardVenueDate=True,scoreboardVenueClock='ampm'),
                         dict(scoreboardVenueClock='24',scoreboardHideZone=True),
                         dict(scoreboardVenueFormat='HERE {date} {hour24}:{minute} {zone}'),
                         dict(scoreboardInfo='venueStart'),dict(scoreboardInfo='weather',scoreboardCelsius=True),
                         dict(scoreboardInfo='weather',scoreboardWeatherFormat='TEMP {temp}'),
                         dict(scoreboardInfo='weather',scoreboardHideWeather=True),
                         dict(scoreboardInfo='weather',scoreboardWeatherFormat='{rain} {wind} {chance} {humidity}'),
                         dict(scoreboardInfo='message',scoreboardMessage='{venueStart} | {local}')]:
                w={**board(),**opts}
                yield w,g,now.timestamp(),values(w,g,now)


class Venue(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,3,8,6,59,tzinfo=timezone.utc)
        self.game=game(state='pre',date='2026-03-08T07:30:00Z')
        self.game['info']={'zone':'America/New_York'}

    def test_local_and_kickoff_straddle_dst(self):
        self.assertEqual(values(board(),self.game,self.now)['meta'],'1:59A EST')
        both=values(board(scoreboardStartZone='both'),self.game,self.now)
        self.assertEqual(both['start'],'03/08 7:30A')
        self.assertEqual(both['meta'],'AT 03/08 3:30A EDT')
        self.assertEqual(values(board(scoreboardStartZone='venue',scoreboardVenueClock='24'),self.game,self.now)['start'],'03/08 03:30')
        self.assertEqual(values(board(scoreboardVenueClock='ampm',scoreboardVenueDate=True),self.game,self.now)['meta'],'03/08 1:59 AM EST')
        self.game.update(state='in',clock='03:29')
        self.assertEqual(values(dict(board(scoreboardStartZone='both'),scoreboardInfo='clock'),self.game,self.now)['meta'],'03:29')

    def test_missing_zone_never_uses_panel_as_venue(self):
        for zone in (None,'Invalid/City',''):
            self.game['info']={'zone':zone}
            self.assertEqual(values(board(scoreboardStartZone='venue'),self.game,self.now)['start'],'ZONE TBD')
            self.assertEqual(values(board(scoreboardStartZone='both'),self.game,self.now)['meta'],'NFL NEXT GAME')
        self.game['info']={'zone':'America/Chicago'}
        self.game['date']='2026-03-08T07:30:00'
        self.assertEqual(values(board(scoreboardStartZone='venue'),self.game,self.now)['start'],'START TBD')

    def test_indoor_forecast_prefix_and_visibility(self):
        self.game['info'].update(tempF=32,weather='Rain',indoor=True)
        w=dict(board(),scoreboardCelsius=True,scoreboardInfo='weather',scoreboardWeatherFormat='TEMP {temp}')
        self.assertEqual(values(w,self.game,self.now)['meta'],'FCST OUTSIDE TEMP 0C')
        self.assertEqual(values(dict(w,scoreboardHideWeather=True),self.game,self.now)['meta'],'NFL NEXT GAME')
        self.game['state']='in'
        self.assertEqual(values(w,self.game,self.now)['meta'],'OUTSIDE TEMP 0C')

    def test_saved_fields_and_label_sizing(self):
        options=board(scoreboardStartZone='venue',scoreboardVenueClock='24',scoreboardHideZone=True,
                      scoreboardVenueDate=True,scoreboardWeatherFormat='{temp}',scoreboardVenueFormat='{time}')
        raw=dict(default_config(),widgets=[widget('scoreboard',0,0,128,64,**options)])
        w=validate(raw)['widgets'][0]
        for key,value in options.items():self.assertEqual(w[key],value)
        self.assertEqual(label_plan('12/14 8:15 PM',w,'start',62,7,minimum_size=5)['text'],'12/14 8:15 PM')
        raw['widgets'][0]['scoreboardStartZone']='bad'
        with self.assertRaises(ValueError):validate(raw)
