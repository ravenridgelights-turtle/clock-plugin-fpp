"""New Year timer and native-resolution, clock-driven celebration."""
import unittest
import tempfile
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo
from clock.config import default_config, validate, widget
from clock.countdown import describe, newyear_phase, preset_values
from clock.render import render, prepare, compose
from clock.team_logos import TeamLogos
from sports_fixtures import seed_logos

TZ='America/New_York'
GOAL=datetime(2027,1,1,tzinfo=ZoneInfo(TZ))

def build(width=128,height=64,**overrides):
    data=preset_values('newyear',(GOAL-timedelta(days=1)).timestamp(),TZ)
    data.update(countdownIconMode='none')
    data.update(overrides)
    c=default_config()
    c.update(width=width,height=height,timezone=TZ,brightness=100,
             widgets=[widget('countdown',0,0,width,height,**data)])
    return validate(c)

class NewYear(unittest.TestCase):
    def test_logo_choice_is_scoped_to_league_and_saved_without_remote_url(self):
        for league in ('nfl','ncaaf','nba','nhl','mlb'):
            c=build(newYearLeague=league,newYearTeam='23',newYearTeamName='Fixture Team',newYearLogo='https://invalid.example/')
            w=validate(c)['widgets'][0]
            self.assertEqual((w['newYearLeague'],w['newYearTeam'],w['newYearTeamName']),(league,'23','Fixture Team'))
            self.assertNotIn('newYearLogo',w)
        for bad in [dict(newYearLeague='bad'),dict(newYearLeague='nfl',newYearTeam='../1'),
                    dict(newYearLeague='nba',newYearTeam='１２'),dict(newYearLeague='nba',newYearTeam='123456789')]:
            with self.assertRaises(ValueError):build(**bad)
        self.assertEqual(build(newYearTeam='23')['widgets'][0]['newYearTeam'],'')

    def test_cached_team_moves_on_tower_without_covering_time(self):
        # Match the blue stripe, including minor filtering on 7px marks.
        def stripe(im):
            return [y for y in range(im.height) for x in range(im.width)
                    if all(abs(a-b)<=4 for a,b in zip(im.getpixel((x,y)),(40,100,255)))]
        with tempfile.TemporaryDirectory() as folder:
            seed_logos(Path(folder));logos=TeamLogos(folder)
            for width,height in ((32,16),(64,32),(128,53),(128,64),(256,128),(32,64)):
                with self.subTest(size=(width,height)):
                    options=dict(countdownIconMode='event')
                    classic=build(width,height,**options)
                    team=build(width,height,**options,newYearLeague='nfl',newYearTeam='23',newYearLogoFireworks=False)
                    at=lambda seconds:(GOAL-timedelta(seconds=seconds)).timestamp()
                    day=render(team,at(7200),logos=logos)
                    self.assertTrue(stripe(day))
                    self.assertEqual(stripe(day),stripe(render(team,at(180),logos=logos)))
                    plan=prepare(team,at(60),logos=logos)
                    positions=[]
                    for remaining in (60,30,1):
                        frame=compose(plan,wall_timestamp=at(remaining))
                        ys=stripe(frame);self.assertTrue(ys)
                        positions.append(sum(ys)/len(ys))
                        x,y=(max(9,width*42//100)+1,0) if width>=height*1.25 else (0,max(7,height*58//100))
                        region=(x,y,width,height)
                        self.assertEqual(frame.crop(region).tobytes(),render(classic,at(remaining)).crop(region).tobytes())
                    self.assertLess(positions[0],positions[1]);self.assertLess(positions[1],positions[2])
                    self.assertEqual(render(team,at(0),logos=logos).tobytes(),render(classic,at(0)).tobytes())

    def test_launch_flash_and_rising_spark_for_both_styles(self):
        from PIL import Image,ImageDraw
        from clock.newyear import launch
        def rocket(t):
            frame=Image.new('RGB',(128,64))
            launch(ImageDraw.Draw(frame),128,64,16,7,t,(255,204,75))
            return frame
        flash=rocket(0)
        self.assertEqual(flash.getpixel((16,63)),(255,255,233))
        self.assertEqual(flash.getbbox(),(12,59,21,64))
        self.assertEqual(rocket(.3).getpixel((16,63)),(0,0,0))
        self.assertLess(rocket(.56).getbbox()[1],rocket(.3).getbbox()[1])
        with tempfile.TemporaryDirectory() as folder:
            seed_logos(Path(folder));logos=TeamLogos(folder)
            classic=build();team=build(newYearLeague='nfl',newYearTeam='23')
            for c,x in ((classic,13),(team,10)):
                im=render(c,GOAL.timestamp(),logos=logos)
                self.assertEqual(im.getpixel((x,63)),(255,255,233))
                self.assertNotEqual(render(c,GOAL.timestamp()+.34,logos=logos).getpixel((x,63)),(255,255,233))
            for c,x in ((classic,6),(team,13)):
                im=render(c,GOAL.timestamp()-60,logos=logos)
                self.assertEqual(im.getpixel((x,63)),(255,255,233))

    def test_logo_sparks_form_and_fall_clear_of_text(self):
        with tempfile.TemporaryDirectory() as folder:
            seed_logos(Path(folder));logos=TeamLogos(folder)
            for width,height in ((64,32),(128,53),(128,64),(256,128),(32,64)):
                with self.subTest(size=(width,height)):
                    team=build(width,height,newYearLeague='nfl',newYearTeam='23',countdownIconMode='event')
                    simple=build(width,height,newYearLeague='nfl',newYearTeam='23',countdownIconMode='event',newYearLogoFireworks=False)
                    def frame(c,t):return render(c,GOAL.timestamp()+t,logos=logos)
                    wide=width>=height*1.25
                    area=(0,0,min(height,width*42//100) if wide else width,height if wide else height//2)
                    def stripe(t):
                        img=frame(team,t).crop(area)
                        return sum(n for n,color in img.getcolors(img.width*img.height) if color==(40,100,255))
                    self.assertEqual(stripe(.28),0)
                    self.assertGreater(stripe(1.9),stripe(.8))
                    self.assertGreater(stripe(1.9),stripe(3.8))
                    self.assertEqual(frame(team,-3600).tobytes(),frame(simple,-3600).tobytes())
                    self.assertEqual(frame(team,90).tobytes(),frame(simple,90).tobytes())
                    for age in (0,.28,2,29,42,59.9):
                        x,y=(max(9,width*42//100)+1,0) if wide else (0,max(7,height*58//100))
                        box=(x,y,width,height)
                        self.assertEqual(frame(team,age-60).crop(box).tobytes(),frame(simple,age-60).crop(box).tobytes())

    def test_unavailable_team_preserves_the_crystal_and_icon_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            logos=TeamLogos(folder)
            for icon in ('event','none'):
                c=build(countdownIconMode=icon,newYearLeague='ncaaf',newYearTeam='59')
                for seconds in (3600,60,13):
                    at=(GOAL-timedelta(seconds=seconds)).timestamp()
                    self.assertEqual(render(c,at,logos=logos).tobytes(),render(build(countdownIconMode=icon),at).tobytes())
            seed_logos(Path(folder));logos=TeamLogos(folder)
            at=(GOAL-timedelta(hours=2)).timestamp()
            self.assertEqual(render(c,at,logos=logos).tobytes(),render(build(),at).tobytes())

    def test_existing_days_preset_switches_to_hours(self):
        w=build()['widgets'][0]
        for offset,value in ((86400,'24H 0M'),(43200,'12H 0M'),(19500,'5H 25M'),(3900,'1H 5M'),(3661,'1H 1M'),(3600,'1H 0M'),(3599.9,'59M'),(1500,'25M'),(61,'1M'),(59,'59S'),(9,'9S'),(1,'1S'),(.1,'1S')):
            now=GOAL-timedelta(seconds=offset)
            self.assertEqual(describe(w,now,TZ)['value'],value)
        self.assertEqual(describe(w,GOAL-timedelta(days=2),TZ)['format'],'days')

    def test_daytime_icon_is_static_and_has_no_fireworks(self):
        for width,height in ((32,16),(64,32),(96,48),(128,64),(256,128),(32,64)):
            c=build(width,height,countdownIconMode='event')
            w=c['widgets'][0]
            data=describe(w,GOAL-timedelta(hours=5),TZ)
            self.assertTrue(data['tower'])
            self.assertEqual(data['icon'],'')
            self.assertFalse(describe(dict(w,countdownIconMode='none'),GOAL-timedelta(hours=5),TZ)['tower'])
            with patch('clock.newyear.bursts',side_effect=AssertionError('no fireworks during daytime')):
                a=render(c,(GOAL-timedelta(hours=5)).timestamp())
                b=render(c,(GOAL-timedelta(minutes=25)).timestamp())
            region=min(height-2,(width-2)//3)+1
            self.assertEqual(a.crop((0,0,region,height)).tobytes(),b.crop((0,0,region,height)).tobytes())
            self.assertNotEqual(a.tobytes(),b.tobytes())

    def test_exact_local_midnight_boundaries_and_opt_out(self):
        w=build()['widgets'][0]
        for offset,phase in ((61,''),(60,'drop'),(1,'drop'),(.1,'drop'),(0,'fireworks'),(-89.9,'fireworks'),(-90,'')):
            self.assertEqual(newyear_phase(w,GOAL-timedelta(seconds=offset),TZ),phase)
        self.assertEqual(newyear_phase(dict(w,newYearAnimation=False),GOAL,TZ),'')
        self.assertEqual(newyear_phase(dict(w,countdownPreset='christmas'),GOAL,TZ),'')

    def test_countdown_title_row_grows_to_fixed_height(self):
        # User's countdown occupies 128 x 53 below a separate weather line.
        from clock.render import paint_text
        c=build(128,53,countdownIconMode='event',
                textStyles={'title':{'font':'pixel','fontSize':14,'textSizing':'height','color':'#ffffff','visible':True}})
        at=(GOAL-timedelta(hours=5,minutes=29)).timestamp()
        with patch('clock.render.paint_text',wraps=paint_text) as draw:
            render(c,at)
        title=next(call.args[0] for call in draw.call_args_list if call.args[1]=='NEW YEAR')
        value=next(call.args[0] for call in draw.call_args_list if call.args[1]=='5H 29M')
        self.assertEqual(title.size,(82,14))
        self.assertEqual(value.size,(82,36))

        c['widgets'][0]['textStyles']['title']['partHeight']=18
        with patch('clock.render.paint_text',wraps=paint_text) as draw:
            render(c,at)
        title=next(call.args[0] for call in draw.call_args_list if call.args[1]=='NEW YEAR')
        self.assertEqual(title.size,(82,18))

    def test_final_seconds_are_not_zero_padded(self):
        from clock.newyear import label
        c=build()
        with patch('clock.newyear.label',wraps=label) as draw:
            render(c,(GOAL-timedelta(seconds=9)).timestamp())
        labels=[call.args[2] for call in draw.call_args_list]
        self.assertIn('9',labels)
        self.assertNotIn('09',labels)

    def test_native_sizes_and_continuous_wall_clock(self):
        for width,height in ((16,8),(32,16),(64,32),(96,48),(128,64),(256,128),(32,64)):
            with self.subTest(size=(width,height)):
                c=build(width,height)
                frames=[render(c,(GOAL-timedelta(seconds=s)).timestamp()) for s in (3600,60,30,1,0,-3,-9,-90)]
                self.assertTrue(all(f.size==(width,height) and f.getbbox() for f in frames))
                self.assertNotEqual(frames[1].tobytes(),frames[2].tobytes())
                self.assertNotEqual(frames[4].tobytes(),frames[5].tobytes())
                plan=prepare(c,(GOAL-timedelta(seconds=60)).timestamp())
                self.assertTrue(any(isinstance(layer,dict) for layer in plan['layers']))
                a=compose(plan,wall_timestamp=(GOAL-timedelta(seconds=60)).timestamp())
                b=compose(plan,wall_timestamp=(GOAL-timedelta(seconds=30)).timestamp())
                self.assertNotEqual(a.tobytes(),b.tobytes())
