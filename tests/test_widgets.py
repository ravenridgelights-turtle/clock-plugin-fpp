"""Images, cached sports, pixel fonts and bounded animation behavior."""
import base64
import copy
import io
import tempfile
import time
import unittest
from unittest.mock import patch
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image
from clock.config import FONTS, animated, default_config, validate, widget
from clock.images import Images
from clock.render import GLYPHS, DIGITS, compose, content, prepare, render, text_image, ticker_strip, ticker_layout
from clock.service import Clock
from clock.sports import Sports, games_from, ticker_text
from test_clock import FakeFPP


def image_data(size=(16, 8), color=(30, 70, 110, 255)):
    f = io.BytesIO()
    Image.new('RGBA', size, color).save(f, 'PNG')
    return base64.b64encode(f.getvalue()).decode()


def scoreboard():
    return dict(events=[dict(id='1', date='2026-12-11T22:00:00Z', status=dict(type=dict(state='in', shortDetail='Q2 04:20')),
        competitions=[dict(competitors=[dict(homeAway='away', team=dict(id='1', abbreviation='ATL'), score='14'),
                                        dict(homeAway='home', team=dict(id='23', abbreviation='PIT'), score='21')])])])


class WidgetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.images = Images(self.root/'images')

    def test_old_layouts_get_defaults_and_all_new_widgets_validate(self):
        c = default_config()
        for k in ('backgroundImage', 'backgroundFit', 'backgroundOpacity', 'animationFPS'):
            c.pop(k)
        c = validate(c)
        self.assertEqual(c['animationFPS'], 2)
        self.assertEqual(c['widgets'][0]['weekdayMode'], 'all')
        c['widgets'] = [widget(kind, 0, 0, 128, 64, id=kind) for kind in ('ticker', 'tune', 'image', 'marquee')]
        c = validate(c)
        self.assertEqual(c['widgets'][1]['station'], '89.3')
        render(c, 1796940000)

    def test_today_only_full_and_short_weekdays(self):
        now = datetime(2026, 12, 11, tzinfo=timezone.utc)
        for kind in ('weekday', 'weekdays'):
            self.assertEqual(content(dict(type=kind, weekdayFormat='short'), now, {}, 'UTC'), 'FRI')
            self.assertEqual(content(dict(type=kind, weekdayFormat='long'), now, {}, 'UTC'), 'FRIDAY')
        c = default_config()
        c['widgets'] = [widget('weekdays', 0, 0, 90, 9, weekdayMode='current', weekdayFormat='short')]
        short = render(validate(c), now.timestamp())
        c['widgets'][0]['type'] = 'weekday'
        self.assertEqual(short.tobytes(), render(validate(c), now.timestamp()).tobytes())

    def test_pixel_font_height_can_scale_for_large_panels(self):
        c = default_config()
        c.update(width=1024, height=256)
        c['widgets'] = [widget('text', 0, 0, 1024, 256, text='TURTLE', font='pixel24x32', fontSize=1024)]
        c = validate(c)
        self.assertEqual(c['widgets'][0]['fontSize'], 1024)
        self.assertIsNotNone(render(c).getbbox())
        self.assertGreaterEqual(len(FONTS),26)

    def test_bold_characters_keep_separation_and_open_counters(self):
        im = text_image('00', 'bold', (255,255,255), (0,0,0))
        self.assertEqual(im.size, (15, 9))
        self.assertTrue(all(im.getpixel((7,y))[3] == 0 for y in range(9)), 'One blank column between bold digits')
        self.assertEqual(im.getpixel((3,3))[3], 0, 'Bold zero needs an open counter')

    def test_inactive_segments_never_erase_active_pixels(self):
        blue, dark = (30,90,255), (10,10,10)
        for font, masks in [('seven', 'segments'), ('sevenSolid', 'solidSegments')]:
            for digit, active in DIGITS.items():
                im = text_image(digit, font, blue, dark)
                for key in active:
                    for y,row in enumerate(GLYPHS[masks][key]):
                        for x,bit in enumerate(row):
                            if bit == '1':
                                self.assertEqual(im.getpixel((x,y))[:3], blue, (font,digit,x,y))

    def test_images_normalized_and_preserved_across_service_reload(self):
        im = self.images.upload(image_data(), 'Background.png')
        self.assertEqual((im['width'], im['height']), (16,8))
        restored = Images(self.root/'images')
        self.assertEqual(restored.list(), [im])
        self.assertEqual(restored.fitted(im['id'], 128, 64, 'cover', 100).size, (128,64))
        exported = restored.export(im['id'])
        self.assertEqual(restored.upload(exported['data'])['id'], im['id'])

    def test_images_reject_oversized_invalid_or_path_inputs(self):
        for encoded in ('invalid@@@', image_data((512,512))):
            with self.assertRaises(ValueError): self.images.upload(encoded)
        with self.assertRaises(ValueError): self.images.export('../../config/settings')
        with self.assertRaises(ValueError): validate(dict(default_config(), backgroundImage='/tmp/file.png'))

    def test_saved_images_cannot_be_deleted_until_unused(self):
        im = self.images.upload(image_data())
        c = dict(default_config(), backgroundImage=im['id'])
        with self.assertRaisesRegex(ValueError, 'saved layout'): self.images.remove(im['id'], c)
        c['backgroundImage'] = ''
        self.images.remove(im['id'], c)
        self.assertEqual(self.images.list(), [])

    def test_background_and_image_widget_fit_and_opacity(self):
        im = self.images.upload(image_data(color=(200,0,0,255)))
        c = dict(default_config(), background='#0000ff', brightness=100, backgroundImage=im['id'], backgroundFit='contain', widgets=[])
        frame = render(validate(c), images=self.images)
        self.assertEqual(frame.getpixel((64,32)), (200,0,0))
        c['widgets'] = [widget('image', 0, 0, 10, 10, image=im['id'], fit='stretch', opacity=50)]
        c['backgroundImage'] = ''
        frame = render(validate(c), images=self.images)
        self.assertEqual(frame.getpixel((4,4)), (100,0,127))

    def test_layer_order_survives_static_cache_around_ticker(self):
        c = dict(default_config(), background='#000000', brightness=100)
        c['widgets'] = [widget('ticker', 0, 0, 128, 12, text='WELCOME'),
                        widget('line', 0, 0, 128, 12, color='#ff0000')]
        plan = prepare(validate(c), 1796940000)
        for elapsed in (0,.2,1,20):
            im = compose(plan, elapsed)
            self.assertEqual(im.getpixel((30,5)), (255,0,0), 'Later static widget must cover moving text')
        c['widgets'].reverse()
        self.assertNotEqual(render(validate(c), 1796940000).tobytes(), compose(plan).tobytes())

    def test_save_waits_for_model_check_before_resuming_animation(self):
        fpp = FakeFPP()
        clock = Clock(self.root/'data',self.root/'run',fpp)
        c = dict(default_config(),enabled=True,model='LED Panels',widgets=[widget('ticker',0,0,128,12,text='HELLO')])
        clock.configure(c);clock.tick();count=len(fpp.frames)
        clock.configure(dict(c,widgets=[widget('ticker',0,0,128,12,text='NEW TEXT')]))
        clock.animate()
        self.assertEqual(len(fpp.frames),count, 'New layout waits for the next control/model check')
        clock.tick()
        self.assertIsNotNone(clock.render_plan)

    def test_tickers_scroll_and_strips_have_bounded_pixel_area(self):
        c = dict(default_config(), widgets=[widget('ticker',0,0,128,12,text='WELCOME TO FINCH LANDING')])
        c = validate(c)
        self.assertNotEqual(render(c, animation_time=0).tobytes(), render(c, animation_time=.8).tobytes())
        for font in FONTS:
            strip = ticker_strip('SPORTS '*500, font, 2048, 2048, '#ffffff', '#111111')
            self.assertLessEqual(strip.width*strip.height, 262144)

    def test_large_font_ticker_keeps_the_end_of_long_messages_in_bounded_chunks(self):
        text=('WELCOME TO FINCH LANDING · '*150)+'LAST SCORE NHL PIT 3 - NYR 2 FINAL'
        for font in FONTS:
            chunks,total,height=ticker_layout(text,font,128,128)
            self.assertEqual(''.join(chunk[0] for chunk in chunks),text,font)
            self.assertGreater(total,128)
            self.assertTrue(all(width*height<=262144 for _,_,width in chunks),font)
            last=ticker_strip(chunks[-1][0],font,128,128,'#ffffff','#111111')
            self.assertIsNotNone(last.getbbox(),font)

    def test_marquee_custom_colors_and_moving_widget_limit(self):
        c = dict(default_config(), widgets=[widget('marquee',0,0,128,64,palette=['#ff0000','#00ff00'])])
        c = validate(c)
        self.assertNotEqual(render(c, animation_time=0).tobytes(), render(c, animation_time=.4).tobytes())
        self.assertEqual(render(c).getpixel((64,32)), (0,0,0), 'Border interior stays transparent')
        c['widgets'] *= 5
        for i,w in enumerate(copy.deepcopy(c['widgets'])): c['widgets'][i]=dict(w,id='w'+str(i))
        with self.assertRaisesRegex(ValueError, 'four moving'): validate(c)

    def test_animation_is_capped_without_extra_playback_polls_and_stops_on_pause(self):
        fpp = FakeFPP()
        calls = []
        fpp.status = lambda: calls.append(1) or fpp.current
        clock_time = [1000.0]
        monotonic = [10.0]
        clock = Clock(self.root/'data',self.root/'run',fpp,now=lambda:clock_time[0],monotonic=lambda:monotonic[0])
        c = dict(default_config(),enabled=True,model='LED Panels',animationFPS=5,
                 widgets=[widget('ticker',0,0,128,12,text='FINCH LANDING WELCOME')])
        clock.configure(c);clock.tick()
        for i in range(1,20):
            monotonic[0] = 10+i*.05
            clock.animate()
        self.assertLessEqual(len(fpp.frames), 5)
        self.assertGreater(len(fpp.frames), 1)
        self.assertEqual(len(calls), 1)
        fpp.current = dict(status=1, status_name='playing');clock_time[0] += 1
        clock.tick();count = len(fpp.frames)
        monotonic[0] += 1;clock.animate()
        self.assertEqual(len(fpp.frames), count)
        self.assertEqual(clock.state['state'], 'paused')


    def test_loop_paces_from_render_time_after_slow_initial_model_read(self):
        fpp = FakeFPP();elapsed=[0.0];sent=[];polls=[]
        original_model,original_frame=fpp.model,fpp.frame
        def model(name):
            if not sent: elapsed[0]+=.08
            return original_model(name)
        def frame(name,im):
            sent.append(elapsed[0]);original_frame(name,im)
        fpp.model=model;fpp.frame=frame;fpp.status=lambda:polls.append(elapsed[0]) or fpp.current
        clock=Clock(self.root/'data',self.root/'run',fpp,now=lambda:1000+elapsed[0],monotonic=lambda:elapsed[0])
        clock.configure(dict(default_config(),enabled=True,model='LED Panels',animationFPS=2,
                             widgets=[widget('ticker',0,0,128,12,text='FINCH LANDING')]))
        def pause(seconds):
            elapsed[0]+=seconds
            if elapsed[0]>=1.7: clock.running=False
        with patch('clock.service.time.sleep',side_effect=pause): clock.loop()
        self.assertEqual(len(sent),4,sent)
        self.assertTrue(all(.49<=b-a<=.51 for a,b in zip(sent,sent[1:])),sent)
        self.assertEqual(len(polls),2)


class SportsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.calls=[];self.now=[1000];self.bad=False
        self.service = Sports(Path(self.tmp.name)/'sports.json',now=lambda:self.now[0],fetch=self.fetch)

    def fetch(self, league, resource):
        self.calls.append((league,resource))
        if self.bad: raise TimeoutError('Fixture outage')
        if resource == 'teams': return dict(sports=[dict(leagues=[dict(teams=[dict(team=dict(id='23',displayName='Pittsburgh',abbreviation='PIT'))])])])
        return scoreboard()

    def wait(self):
        end=time.monotonic()+2
        while self.service.busy and time.monotonic()<end: time.sleep(.005)
        self.assertFalse(self.service.busy)

    def config(self, enabled=True):
        return validate(dict(default_config(),enabled=enabled,widgets=[widget('ticker',0,0,128,10,source='espn',leagues=['nfl','nhl'],teams={'nfl':['23']})]))

    def test_shared_league_cache_filters_teams_locally(self):
        c=self.config();c['widgets'].append(dict(c['widgets'][0],id='second'))
        self.assertTrue(self.service.refresh(c));self.wait()
        self.assertCountEqual(self.calls,[('nfl','scoreboard'),('nhl','scoreboard')])
        self.assertFalse(self.service.refresh(c,True))
        text=ticker_text(c['widgets'][0],self.service.current(),'UTC')
        self.assertIn('ATL 14 - PIT 21',text)
        c['widgets'][0]['teams']['nfl']=['999']
        self.assertIn('FOR SELECTED TEAMS',ticker_text(c['widgets'][0],self.service.current(),'UTC'))
        self.assertEqual(len(self.calls),2)

    def test_disabled_clock_has_no_automatic_requests(self):
        self.assertFalse(self.service.refresh(self.config(False)));self.assertEqual(self.calls,[])
        self.assertTrue(self.service.refresh(self.config(False),True));self.wait()

    def test_outage_expires_old_scores_and_invalid_leagues_never_fetch(self):
        c=self.config();self.service.refresh(c);self.wait()
        self.bad=True;self.now[0]+=121;self.service.refresh(c);self.wait()
        self.assertIn('nfl',self.service.current());self.assertIn('unavailable',self.service.error())
        self.now[0]+=600
        self.assertEqual(self.service.current(),{})
        self.assertIn('ESPN UNAVAILABLE',ticker_text(c['widgets'][0],{},'UTC'))
        with self.assertRaises(ValueError): self.service.team_list('http://anything')
        with self.assertRaises(ValueError): games_from({})

    def test_team_list_cached_for_a_week(self):
        first=self.service.team_list('nfl');second=self.service.team_list('nfl')
        self.assertEqual(first,second);self.assertEqual(self.calls,[('nfl','teams')])
        self.now[0]+=8*86400;self.service.team_list('nfl')
        self.assertEqual(len(self.calls),2)

    def test_pregame_times_use_selected_timezone(self):
        games=games_from(scoreboard());games[0]['state']='pre'
        w=self.config()['widgets'][0]
        self.assertIn('5:00PM',ticker_text(w,{'nfl':games,'nhl':[]},'America/New_York'))


if __name__=='__main__': unittest.main()
