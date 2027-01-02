"""Short offline examples modeled on the compact and full college game feeds."""
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError
from PIL import Image
from clock import football
from clock.celebrations import Celebrations
from clock.game_info import ticking_game,venue_weather
from clock.preview import sample_scores
from clock.render import render
from clock.scoreboard import weather_page,paint
from clock.service import Clock
from clock.sports import games_from,summary_from,Sports
from clock.venue_weather import VenueWeather,location,resolve
from test_frame_output import LocalFPP
from test_sports import config,game,wire
from datetime import datetime,timezone

STAMP=1797188400
VENUE=dict(id='3810',fullName='Nissan Stadium',address=dict(city='Nashville',state='TN',country='USA',zipCode='37213'))
CITY=dict(name='Nashville',admin1='Tennessee',latitude=36.16589,longitude=-86.78444,country_code='US',
          feature_code='PPLA',postcodes=['37213'])


def college(**kw):
    g=game(away=17,home=20)
    g['away'].update(name='Penn State Nittany Lions',abbreviation='PSU')
    g['home'].update(name='Kentucky Wildcats',abbreviation='UK')
    g.update(period=4,clock='8:59',detail='8:59 - 4th')
    g.update(kw)
    return g


def feed(kind,text,first,last,stat,home=False,ident='42',**more):
    e=wire(college())
    begin,end=('5','1') if home else ('1','5')
    if kind in ('Rush','Penalty','Pass Reception','Pass Incompletion','Passing Touchdown'):end=begin
    raw=dict(type=dict(text=kind),text=text,id=ident,statYardage=stat,
             start=dict(team=dict(id=begin),yardLine=first),end=dict(team=dict(id=end),yardLine=last))
    raw.update(more)
    e['competitions'][0].update(venue=VENUE,situation=dict(lastPlay=raw,homeTimeouts=2,
        awayTimeouts=0,possession=end,possessionText=football.spot_name(college(),100-last)))
    return games_from(dict(events=[e]),'ncaaf')[0]


def board(**kw):
    return config('ncaaf',scoreboardLayout='adaptive',scoreboardInfo='auto',**kw)


def wait(worker):
    end=time.monotonic()+3
    while worker.busy and time.monotonic()<end:time.sleep(.001)
    assert not worker.busy


class CompactFeed(unittest.TestCase):
    def test_sparse_quarter_summary_keeps_non_animated_play_id_without_replaying(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=Sports(Path(tmp)/'cache')
            g=game('401873156',away=24,home=23)
            g.update(period=4,clock='15:00',detail='15:00 - 4th')
            ident='4018731563069'
            s._remember('nfl',dict(g,lastPlayId=ident),STAMP)
            for seconds in (1,16,32):
                s._remember('nfl',g,STAMP+seconds,True)
                row=s.cache['nfl']['history'][g['id']]
                self.assertEqual(row['lastPlayId'],ident)
                self.assertNotIn('play',row)
            s._remember('nfl',g,STAMP+36,True)
            self.assertNotIn('lastPlayId',s.cache['nfl']['history'][g['id']])
            for change in (dict(clock='14:16'),dict(period=5),dict(info=dict(lastPlay='New play'))):
                s._remember('nfl',dict(g,lastPlayId=ident),STAMP+45)
                s._remember('nfl',dict(g,**change),STAMP+46,True)
                self.assertNotIn('lastPlayId',s.cache['nfl']['history'][g['id']])
            s._remember('nfl',dict(g,lastPlayId=ident),STAMP+60)
            s._remember('nfl',dict(g,lastPlayId='4018731563089'),STAMP+61,True)
            self.assertEqual(s.cache['nfl']['history'][g['id']]['lastPlayId'],'4018731563089')

    def test_no_play_only_animates_an_enforced_penalty(self):
        play=feed('Penalty','PENALTY PSU False Start 5 yards from PSU31 to PSU26. NO PLAY',69,74,5)['play']
        self.assertEqual((play['start'],play['end'],play['title'],play['detail']),(31,26,'PENALTY 5 YD','PSU FALSE START'))
        declined=feed('Penalty','PENALTY PSU 5 yards declined',69,69,0)['play']
        self.assertEqual((declined['penaltyStatus'],declined['start'],declined['end']),('DECLINED',31,31))
        offset=feed('Rush','NO PLAY. PENALTY OFFSETTING',69,69,0)['play']
        self.assertEqual(offset['penaltyStatus'],'OFFSETTING')
        self.assertNotIn('prior',offset)

    def test_punt_stops_at_catch_then_returns_the_other_way(self):
        for text in ('A punt 40 yards to the KEN34 B return 14 yards to the KEN48',
                     'A punt 40 yards to the XYZ34 B returns 14 yards to the XYZ48',
                     'A punt 40 yards. Return 14 yards'):
            p=feed('Punt Return',text,74,48,14)['play']
            self.assertEqual((p['start'],p['landing'],p['end']),(26,66,52))
            self.assertEqual([football.caption(p,t) for t in (0,2.5,5)],['PUNT 40 YD','TO UK 34','RETURN 14 YD UK 48'])
        p=feed('Punt','Punt 29 yards to the PSU34',37,66,0,True)['play']
        self.assertEqual((p['start'],p['landing'],p['end']),(63,34,34))

    def test_interception_and_return_preserve_the_intercepting_side(self):
        g=feed('Interception','Pass intercepted by B at PSU40 B return 15 yards to the KEN45',52,45,15,True)
        p=g['play']
        self.assertEqual((p['start'],p['landing'],p['end'],p['badge']),(48,40,55,'PSU'))
        self.assertEqual([football.caption(p,t) for t in (0,2.5,5)],['INTERCEPTION','PICK AT PSU 40','RETURN 15 YD UK 45'])
        c=board()
        w=c['widgets'][0]
        event=dict(play=p,sceneStart=0,duration=6,game=g['id'])
        with patch('clock.render.paint_text') as draw:
            from unittest.mock import Mock
            logos=Mock()
            logos.fitted.return_value=Image.new('RGBA',(7,7),'white')
            tile=Image.new('RGBA',(128,64))
            football.field(tile,g,dict(body=46),event,.1,w,logos)
            logos.fitted.assert_called_once_with('ncaaf','1',7,7)
            self.assertEqual(draw.call_args.args[1],'INTERCEPTION')

    def test_pass_negative_run_touchdown_and_review(self):
        for kind,gain,first,last,title in [('Rush',-3,66,69,'RUN -3 YD'),('Pass Reception',22,69,47,'PASS 22 YD')]:
            p=feed(kind,kind,first,last,gain)['play']
            self.assertEqual((p['start'],p['end'],p['title']),(100-first,100-last,title))
        p=feed('Passing Touchdown','Pass for a TD',46,0,46)['play']
        self.assertEqual((p['start'],p['end'],p['title']),(54,100,'TOUCHDOWN'))
        p=feed('Pass Incompletion','Call overturned. (Original play: PASS for 22 yards, TOUCHDOWN)',69,69,0)['play']
        self.assertEqual((p['title'],p['detail']),('INCOMPLETE','OVERTURNED'))

    def test_same_id_correction_does_not_restart(self):
        c=board()
        key=c['widgets'][0]['id']
        replay=football.Replays()
        replay.observe(c,dict(ncaaf=[college()]),STAMP)
        for i,kind in enumerate(('Pass Reception','Pass Incompletion')):
            g=feed(kind,kind,69,47 if not i else 69,22 if not i else 0)
            scores=dict(ncaaf=[g])
            replay.observe(c,scores,STAMP+1+i)
            active=replay.visible(c,scores,STAMP+1+i,i)['_replays'][key]
            self.assertEqual(active['sceneStart'],0)
            self.assertEqual(active['play']['title'],'INCOMPLETE' if i else 'PASS 22 YD')
        self.assertNotIn('_replays',replay.visible(c,dict(ncaaf=[g]),STAMP+7,6))

    def test_timeout_tracks_clock_and_play_resume_without_guessing_from_possession(self):
        g=feed('Timeout','Timeout Kentucky, clock 08:59',69,69,0)
        self.assertEqual(g['timeout'],'UK TIMEOUT')
        g['observedAt']=STAMP
        self.assertEqual(ticking_game(dict(board()['widgets'][0],scoreboardTicks=True),g,STAMP+9)['clock'],'8:59')
        self.assertNotIn('timeout',feed('Timeout','Timeout Kentucky, clock 09:59',69,69,0))
        self.assertEqual(feed('Timeout','Timeout',69,69,0)['timeout'],'TIMEOUT')
        with tempfile.TemporaryDirectory() as tmp:
            s=Sports(Path(tmp)/'cache')
            s._remember('ncaaf',g,STAMP)
            s._remember('ncaaf',college(),STAMP+65,True)
            self.assertEqual(s.cache['ncaaf']['history']['game']['timeout'],'UK TIMEOUT')
            s._remember('ncaaf',feed('Rush','RUN',69,65,4,ident='43'),STAMP+75)
            self.assertNotIn('timeout',s.cache['ncaaf']['history']['game'])
            s._remember('ncaaf',g,STAMP+90)
            s._remember('ncaaf',college(info=dict(clockRunning=True)),STAMP+95)
            self.assertNotIn('timeout',s.cache['ncaaf']['history']['game'])

    def test_count_only_timeout_clears_on_new_snap(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=Sports(Path(tmp)/'sports')
            for step,n in enumerate((3,2,2)):
                g=feed('Rush','Run',66,69,-3)
                g['info']['homeTimeouts']=n
                s._remember('ncaaf',g,STAMP+step*15)
                saved=s.cache['ncaaf']['history']['game']
                if step:
                    self.assertEqual(saved['timeout'],'UK TIMEOUT')
                    self.assertNotIn('play',saved)
            s._remember('ncaaf',feed('Rush','Run',69,63,6,ident='44'),STAMP+45)
            self.assertNotIn('timeout',s.cache['ncaaf']['history']['game'])

    def test_nfl_penalty_uses_enforced_spot_instead_of_canceled_pass(self):
        p=feed('Penalty','Pass to PSU18. PENALTY on UK-X, Illegal Contact, 5 yards, enforced at PSU31 - No Play.',69,64,5)['play']
        self.assertEqual((p['start'],p['end'],p['detail']),(31,36,'UK ILLEGAL CONTACT'))
        self.assertNotIn('timeout',feed('Timeout','Timeout #1 by UK at 11:44.',69,69,0))

    def test_receiver_projection_and_explicit_name(self):
        g=college(detail='HALFTIME',period=2,clock='0:00')
        opening=dict(type=dict(text='Kickoff'),clock=dict(displayValue='14:56'),period=dict(number=1),
                     start=dict(team=dict(id='1')),end=dict(team=dict(id='5')))
        data=dict(header=wire(g),drives=dict(previous=[dict(plays=[dict(text='Coin toss'),opening])]))
        sample=summary_from('ncaaf',data)['game']
        self.assertEqual((sample['receiver'],sample['projected']),('PSU',True))
        data.update(situation=dict(description='Kentucky will receive the second half kickoff'))
        sample=summary_from('ncaaf',data)['game']
        self.assertEqual((sample['receiver'],sample['projected']),('UK',False))
        football.receiver(g,[],dict(opening,clock=dict(displayValue='11:58')))
        self.assertNotIn('receiver',g)


class WeatherAndDelivery(unittest.TestCase):
    def test_city_region_country_postal_and_ambiguity(self):
        info=summary_from('ncaaf',dict(header=wire(college()),gameInfo=dict(venue=VENUE)))['game']['info']
        self.assertEqual(info['venueId'],'3810')
        address=location(info)[0]
        self.assertEqual(address,('Nashville','Tennessee','US','37213'))
        with patch('clock.weather.get_json',return_value=dict(results=[
                dict(CITY,admin1='Georgia'),dict(CITY,country_code='CA'),CITY])) as request:
            self.assertEqual(resolve(address),(36.16589,-86.78444))
            self.assertIn('countryCode=US',request.call_args.args[0])
        for rows in ([],[dict(CITY,name='Other')],[dict(CITY,admin1='Georgia')],[CITY,dict(CITY,latitude=36.9)]):
            with patch('clock.weather.get_json',return_value=dict(results=rows)):
                with self.assertRaises(ValueError):resolve(address)
        self.assertIsNone(location(dict(city='Nashville')))
        self.assertEqual(location(dict(info,venueLat=36,venueLon=-87)),(36,-87))

    def test_international_neutral_site_and_us_state_without_country(self):
        address=location(dict(city='Melbourne',venueRegion='VIC',venueCountry='Australia'))[0]
        self.assertEqual(address,('Melbourne','Victoria','AU',''))
        row=dict(name='Melbourne',admin1='Victoria',country_code='AU',feature_code='PPLA',latitude=-37.81,longitude=144.96)
        with patch('clock.weather.get_json',return_value=dict(results=[dict(row,admin1='Florida',country_code='US'),row])):
            self.assertEqual(resolve(address),(-37.81,144.96))
        self.assertEqual(location(dict(city='Seattle',venueRegion='WA'))[0][2],'US')

    def test_short_scenes_show_weather_even_when_the_cycle_is_exactly_a_minute(self):
        from clock.scoreboard import weather_due
        self.assertEqual([weather_due(STAMP+i,i%10,10) for i in range(60)],([False]*7+[True]*3)*6)
        c=board(scoreboardOutdoor=True)
        w=c['widgets'][0]
        g=college(info=dict(city='Nashville',down='1ST & 10',yard='PSU 31'))
        row=dict(id=g['id'],date=g['date'],state='in',info=dict(weatherSource='city',weather='CLEAR',tempF=40))
        scores=dict(ncaaf=[g],_venue={w['id']:row})
        def tile(t,s=scores):
            return render(c,STAMP,scores=s,animation_time=t,scene_duration=10).tobytes()
        self.assertEqual(tile(6),tile(6,dict(ncaaf=[g])))
        self.assertNotEqual(tile(7),tile(6))
        for state in ('timeout','penalty','half'):
            s=sample_scores(c,dict(state=state),STAMP)
            game=s['_delayed'][w['id']]['ncaaf'][0]
            if state=='penalty':s['_replays'][w['id']]['sceneStart']=4
            linked=dict(row,date=game['date'],id=game['id'])
            self.assertEqual(tile(8,s),tile(8,dict(s,_venue={w['id']:linked})))

    def test_changed_venue_drops_old_coordinates(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=Sports(Path(tmp)/'cache')
            s._remember('ncaaf',college(info=dict(venueId='1',venueLat=22,venueLon=44)),STAMP)
            s._remember('ncaaf',college(info=dict(venueId='2',city='Nashville')),STAMP+1)
            self.assertNotIn('venueLat',s.cache['ncaaf']['history']['game']['info'])

    def test_default_board_uses_feed_without_city_or_forecast_requests(self):
        service=VenueWeather(lambda:STAMP,lambda:False)
        g=college(info=dict(city='Nashville',venueRegion='TN',tempF=45,weather='RAIN'))
        scores=dict(ncaaf=[g])
        with patch('clock.venue_weather.resolve') as geocode,patch.object(service,'fetch') as fetch:
            for c in (board(),board(scoreboardOutdoor=False),board(scoreboardOutdoor='false')):
                w=c['widgets'][0]
                self.assertIs(w['scoreboardOutdoor'],False)
                self.assertEqual(venue_weather(w,g['info'],'in'),'45F RAIN')
                service.refresh(c,scores)
                wait(service)
                w.pop('scoreboardOutdoor')
                service.refresh(c,scores)
                wait(service)
                self.assertEqual(service.next_request,0)
                g['info'].update(venueLat=36.16,venueLon=-86.78)
            geocode.assert_not_called()
            fetch.assert_not_called()

    def test_turning_off_weather_during_city_lookup_prevents_forecast(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            clk=Clock(root/'data',root/'run',now=lambda:STAMP)
            clk.configure(board(scoreboardOutdoor=True))
            g=college(info=dict(city='Nashville',venueRegion='TN',venueCountry='USA'))
            started=threading.Event()
            release=threading.Event()
            def resolve_city(address):
                started.set()
                release.wait(3)
                return (36.16,-86.78)
            with patch('clock.venue_weather.resolve',side_effect=resolve_city),patch.object(clk.venues,'fetch') as fetch:
                clk.venues.refresh(clk.config,dict(ncaaf=[g]))
                try:
                    self.assertTrue(started.wait(1))
                    clk.configure(board(scoreboardOutdoor=False))
                finally:
                    release.set()
                    wait(clk.venues)
                fetch.assert_not_called()
                self.assertFalse(clk.venues.cache)

    def test_opt_in_weather_pregame_live_and_cache(self):
        c=board(scoreboardOutdoor=True)
        w=c['widgets'][0]
        g=summary_from('ncaaf',dict(header=wire(college()),gameInfo=dict(venue=VENUE)))['game']
        scores=dict(ncaaf=[g])
        from clock.sports import game_time
        now=[game_time(g)-3600]
        service=VenueWeather(lambda:now[0],lambda:False)
        calls=[]
        service.fetch=lambda key:calls.append(key) or dict(tempF=40,weather='CLEAR')
        with patch('clock.weather.get_json',return_value=dict(results=[CITY])) as request:
            for state,advance in [('pre',0),('in',3600),('in',599),('in',1)]:
                now[0]+=advance
                g['state']=state
                service.refresh(c,scores)
                wait(service)
                result=service.view(c,scores)
                info=result['_venue'][w['id']]['info']
                self.assertEqual(info['weatherSource'],'city')
                self.assertEqual(venue_weather(w,info,state),('FCST ' if state=='pre' else '')+'40F CLEAR')
            self.assertEqual(request.call_count,1)
            self.assertEqual([key[2] for key in calls],[game_time(g),0,0])
        with patch('clock.render.paint_text') as draw:
            paint(Image.new('RGBA',(128,64)),w,result,datetime.fromtimestamp(STAMP+16,timezone.utc),'UTC')
            self.assertIn('NASHVILLE',[call.args[1] for call in draw.call_args_list])
            self.assertIn('40F CLEAR',[call.args[1] for call in draw.call_args_list])
        self.assertFalse(weather_page(w,dict(g,info=info),STAMP+15))
        self.assertFalse(weather_page(dict(w,scoreboardOutdoor=False),dict(g,info=info),STAMP+16))
        self.assertNotIn('tempF',g['info'])

    def test_live_tls_timeout_uses_short_backoff_then_recovers(self):
        with tempfile.TemporaryDirectory() as tmp:
            now=[STAMP]
            def fetch(league,resource):
                if now[0] not in (STAMP,STAMP+60):raise URLError(TimeoutError('TLS handshake timed out'))
                return dict(events=[wire(college())])
            s=Sports(Path(tmp)/'sports',now=lambda:now[0],fetch=fetch)
            for sec,backoff in [(0,15),(15,15),(30,30),(60,15)]:
                now[0]=STAMP+sec
                self.assertTrue(s.refresh(board()))
                wait(s)
                self.assertEqual(s.next_check['ncaaf'],now[0]+backoff)
                self.assertEqual(s.current()['ncaaf'][0]['away']['score'],'17')
            self.assertFalse(s.error())

    def test_score_animation_and_first_static_frame_between_fps_deadlines(self):
        c=board(celebrationEnabled=True)
        w=c['widgets'][0]
        g=college()
        frames=Celebrations()
        frames.process(c,dict(ncaaf=[g]),{},STAMP)
        g=feed('Passing Touchdown','Complete for a TD',46,0,46)
        g['away']['score']='23'
        scores=dict(ncaaf=[g])
        frames.process(c,scores,{},STAMP+15)
        active=frames.view(c,scores,STAMP+15,0)
        self.assertEqual(active['_celebrations'][w['id']]['kind'],'touchdown')
        expected=render(c,STAMP,scores=scores).tobytes()
        self.assertEqual(render(c,STAMP,scores=active,animation_time=7).tobytes(),expected)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            fpp=LocalFPP(root)
            self.addCleanup(fpp.close_frame_writer)
            at=[1.]
            clock=Clock(root/'data',root/'run',fpp,monotonic=lambda:at[0],now=lambda:STAMP)
            clock.configure(c)
            with patch.object(clock,'frame_sources',return_value=({},active)) as source:
                clock.tick()
                self.assertNotEqual(clock.frame_bytes,expected)
                fpp.writer.store(fpp.writer.pointer,3<<8,3)
                at[0]+=.001
                self.assertLess(at[0],clock.next_frame_at)
                source.return_value=({},scores)
                clock.output_frame(STAMP)
                self.assertEqual(clock.frame_bytes,expected)
