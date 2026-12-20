"""Display-only overrides must work without modifying scheduling or raw data."""
import unittest
from datetime import datetime,timezone
from types import SimpleNamespace
from unittest.mock import patch

from clock import render,countdown
from clock.config import default_config,validate,widget
from clock.service import Clock


class LabelTests(unittest.TestCase):
    now=datetime(2026,5,4,17,3,9,tzinfo=timezone.utc)

    def make(self,kind,**settings):
        return validate(dict(default_config(),timezone='UTC',widgets=[widget(kind,0,0,128,64,**settings)]))

    def show(self,kind,weather=None,**settings):
        w=self.make(kind,**settings)['widgets'][0]
        return render.shown_content(w,self.now,weather or {},'UTC')

    def test_cache_age_and_weather_marker(self):
        settings=validate(dict(default_config(),weather=dict(enabled=True,latitude=30,longitude=-80,maxAgeMinutes=30)))['weather']
        observation=dict(temp=45,code=0)
        now=1000
        obj=SimpleNamespace(config=dict(weather=settings),now=lambda:now,
            weather=dict(settings=dict(settings,maxAgeMinutes=60),fetchedAt=100,value=observation))
        self.assertEqual(Clock.current_weather(obj),observation)
        now=1001
        stale=Clock.current_weather(obj)
        self.assertEqual(self.show('temperature',stale),'~45°F')
        self.assertEqual(self.show('weather',stale),'~CLEAR')
        self.assertNotIn('stale',observation)
        now=1901
        self.assertEqual(Clock.current_weather(obj),{})
        now=105
        settings['latitude']=31
        self.assertEqual(Clock.current_weather(obj),{})

    def test_calendar_variables_and_literal_values(self):
        self.assertEqual(self.show('date',format='MON DD',monthShortNames='||||Mai',dateSeparator='*'),'Mai*04')
        self.assertEqual(self.show('date',format='DD/MM',dateSeparator='.'),'04.05')
        self.assertEqual(self.show('weekday',weekdayNames='Monday show',textTemplate='{VALUE} {month2}.{day2}.{year2}'),'Monday show 05.04.26')
        w=dict(weekdayShortNames='Mo',monthNames='||||Mai',clockDateFormat='%a • %B %d')
        self.assertEqual(render.calendar_date(w,self.now),'Mo • Mai 04')
        self.assertEqual(self.show('clock',timeSeparator='.',seconds=True),'5.03.09')
        self.assertEqual(self.show('clock',style='flip',timeSeparator='.',seconds=True),'5:03:09')
        self.assertEqual(self.show('text',text='{hour24} {second}\n{monthShort} {foo} {constructor}'),'17 09\nMay {foo} {constructor}')
        self.assertEqual(self.show('tune',tuneLayout='inline',textTemplate='{band} {station}',band='FM',station='89.3'),'FM 89.3')
        self.assertEqual(self.show('date',locationLabel='{temp}',textTemplate='{location}'),'{temp}')

    def test_weekday_order_color_and_grid(self):
        for direction in ('row','column'):
            c=self.make('weekdays',weekStart=6,weekDirection=direction,weekGap=0,
                        weekdayShortNames='Mo|Tu|We|Th|Fr|Sa|Su',textTemplate='{value}',color='#ff0000',dimColor='#0000ff')
            with patch('clock.render.paint_text') as draw:
                render.render(c,self.now.timestamp())
            self.assertEqual([call.args[1] for call in draw.call_args_list],'Su Mo Tu We Th Fr Sa'.split())
            self.assertEqual([call.args[2]['color'] for call in draw.call_args_list],['#0000ff','#ff0000']+['#0000ff']*5)
            self.assertEqual(draw.call_args_list[0].args[0].size,(18,64) if direction=='row' else (128,9))
        for settings in (dict(weekStart=7),dict(weekGap=-1),dict(weekDirection='other')):
            with self.assertRaises(ValueError):self.make('weekdays',**settings)

    def test_weather_units_and_unavailable(self):
        readings=dict(temp=26.5,humidity=63,wind=1.8,units='celsius')
        self.assertEqual(self.show('text',readings,locationLabel='Hill',text='{location} {tempValue}{tempUnit} {wind} {humidity}',windUnit=' km/h'),'Hill 27°C 2 km/h 63%')
        self.assertEqual(self.show('temperature',weatherFallback='Pending',textTemplate='NOW {value}'),'NOW Pending')
        self.assertEqual(self.show('weather',hideMissing=True,textTemplate='NOW {value}'),'')
        self.assertEqual(self.show('humidity',readings,textTemplate='{value} | {hour24}:{minute}'),'63% | 17:03')

    def test_countdown_phrases_do_not_change_targets(self):
        for n,expected in [(1,'ONE'),(2,'MORE')]:
            w=self.make('countdown',format='days',target=f'2026-05-0{4+n}T17:03:09Z',singleCaption='ONE',manyCaption='MORE',daySuffix='d')['widgets'][0]
            result=countdown.describe(w,self.now,'UTC')
            self.assertEqual(result['unit'],expected)
            self.assertEqual(countdown.plain(w,result),str(n)+'d')
            self.assertEqual(result['target'].timestamp()-self.now.timestamp(),86400*n)
            self.assertEqual(countdown.describe(dict(w,format='hms',timeSeparator='.'),self.now,'UTC')['value'],str(n*24)+'.00.00')
        self.assertEqual(self.show('countdown',missingTarget='PICK DATE'),'PICK DATE')
        c=self.make('countdown',target='2026-01-01T00:00:00Z',textStyles={'completed':dict(text='FINISHED')})
        with patch('clock.render.paint_text') as draw:render.render(c,self.now.timestamp())
        self.assertEqual(draw.call_args.args[2]['_partText'],'FINISHED')

    def test_birthday_and_empty_override(self):
        c=self.make('birthday',birthdayFormat='{name} {age} in {days}',birthdayEmpty='Later',birthdayDays=3,textStyles={'empty':dict(color='#ff0000')})
        with patch('clock.render.paint_text') as draw:render.render(c,self.now.timestamp())
        self.assertEqual(draw.call_args.args[2]['color'],'#ff0000')
        c['birthdays']=[dict(name='Alex',date='05-06',id='p',year=2000)]
        for age,expected in [(True,'Alex 26 in 2'),(False,'Alex  in 2')]:
            c['widgets'][0]['birthdayAge']=age
            with patch('clock.render.paint_text') as draw:render.render(c,self.now.timestamp())
            self.assertEqual(draw.call_args.args[1],expected)

    def test_seconds_refresh_only_when_needed(self):
        for kind,settings,fast in [('text',dict(text='{Second}'),True),('ticker',dict(text='{second}'),True),('text',dict(text='{minute}'),False),('text',dict(text='{second}',hidden=True),False),('date',dict(textTemplate='{SECOND}'),True)]:
            view=self.make(kind,**settings)
            def key(n):return Clock.render_key(SimpleNamespace(),view,'a',self.now.timestamp()+n,{},{})
            self.assertEqual(key(0)!=key(1),fast)
