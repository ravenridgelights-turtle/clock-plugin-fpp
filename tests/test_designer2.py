"""Clock faces, birthday dates, perspective motion, layer color and team identity."""
import copy
import tempfile
import unittest
from datetime import datetime,timezone
from pathlib import Path
from PIL import Image,ImageChops
from clock.config import default_config,validate,widget
from clock.render import render,paint_widget
from clock.birthdays import upcoming
from clock.layers import apply,blend
from clock.sports import Sports,team_profile
from clock.scenes import ScenePlayer

class Designer2Tests(unittest.TestCase):
 def config(self,widgets,**extras):return validate(dict(default_config(),brightness=100,widgets=widgets,**extras))
 def test_every_new_clock_face_scales_and_changes_with_time(self):
  for style in ('stacked','diagonal','words','dots','ring'):
   for width,height in ((128,64),(512,256)):
    c=self.config([widget('clock',0,0,width,height,style=style,clockShowDate=True,clockShowWeather=True)],width=width,height=height)
    a=render(c,1797292800,weather={'temp':44});b=render(c,1797292860,weather={'temp':44});self.assertIsNotNone(ImageChops.difference(a,b).getbbox(),style)
 def test_birthday_calendar_handles_timezone_year_rollover_age_and_leap_day(self):
  c=self.config([],timezone='America/New_York',birthdays=[dict(id='one',name='Alex',date='12-14',year=1960),dict(id='leap',name='Sam',date='02-29',year=None)])
  at=datetime(2026,12,15,2,tzinfo=timezone.utc).timestamp();people=upcoming(c,at);self.assertEqual((people[0]['name'],people[0]['age']),('Alex',66));self.assertFalse(upcoming(c,at+86400))
  feb=datetime(2027,2,28,17,tzinfo=timezone.utc).timestamp();self.assertEqual(upcoming(c,feb)[0]['name'],'Sam')
  nxt=upcoming(c,at+86400,366);self.assertEqual(nxt[-1]['age'],67)
 def test_birthday_only_scenes_use_calendar_without_manual_switches(self):
  c=self.config([],birthdays=[dict(id='one',name='Alex',date='12-14')]);c['scenes'][0]['birthdayOnly']=True
  player=ScenePlayer();at=datetime(2026,12,14,12,tzinfo=timezone.utc).timestamp();self.assertEqual(player.choose(dict(c,_wallTime=at),0),c['selectedScene']);self.assertIsNone(player.choose(dict(c,_wallTime=at+86400),1))
 def test_each_part_can_have_its_own_text_font_color_and_size(self):
  c=self.config([widget('birthday',0,0,128,64,textStyles={'title':dict(font='monoBold',color='#00ff00',fontSize=8,text='CELEBRATE {value}'),'value':dict(font='pixel',color='#ff0000',fontSize=12)})],birthdays=[dict(id='one',name='Alex',date='12-14')]);at=datetime(2026,12,14,12,tzinfo=timezone.utc).timestamp();im=render(c,at);self.assertIn((255,0,0),im.getdata());self.assertIn((0,255,0),im.getdata())
 def test_train_has_projected_motion_and_approach_recede_are_distinct(self):
  for motion in ('trainToward','trainAway','approach','recede'):
   c=self.config([widget('text',0,0,128,64,text='MERRY CHRISTMAS',textMotion=motion,textDepth=2,motionAmount=7)]);a=render(c,animation_time=.5);b=render(c,animation_time=1.5);self.assertIsNotNone(ImageChops.difference(a,b).getbbox(),motion)
 def test_blend_uses_actual_backdrop_and_color_settings_remain_bounded(self):
  back=Image.new('RGBA',(8,8),'#202040');tile=Image.new('RGBA',(8,8),'#808040');blend(back,tile,(0,0),'screen');self.assertEqual(back.getpixel((0,0)),(144,144,112,255))
  w=dict(w=8,h=8,layerOpacity=50,layerBrightness=200,layerContrast=50,layerHue=120,layerSaturation=150);out=apply(tile,w,0);self.assertEqual(out.size,tile.size);self.assertEqual(out.getpixel((0,0))[3],128)
 def test_static_blend_and_animated_shape_keep_layer_order(self):
  c=self.config([widget('shape',0,0,32,32,shape='square',color='#ff0000'),widget('shape',0,0,32,32,id='circle',shape='circle',color='#0000ff',blendMode='add',layerAnimate=True,layerScale=20,layerScaleEnd=100)])
  a=render(c,animation_time=0);b=render(c,animation_time=2.5);self.assertIsNotNone(ImageChops.difference(a,b).getbbox());self.assertEqual(b.getpixel((16,16)),(255,0,255))
 def test_selected_team_survives_an_empty_schedule_as_an_identity_card(self):
  from clock.scoreboard import paint
  from clock.fonts import catalog
  profile=team_profile(dict(id='59',displayName='Georgia Tech Yellow Jackets',shortDisplayName='Georgia Tech',abbreviation='GT',color='B3A369'))
  c=self.config([widget('scoreboard',0,0,128,64,scoreboardLeague='ncaaf',scoreboardTeam='59')]);im=render(c,1797292800,scores={'ncaaf':[],'_teams':{'ncaaf':{'59':profile}}});generic=render(c,1797292800,scores={'ncaaf':[]});self.assertNotEqual(im.tobytes(),generic.tobytes())
  with tempfile.TemporaryDirectory() as tmp:
   s=Sports(Path(tmp)/'scores.json');s.cache={'ncaaf':{'teams':{'at':s.now(),'value':[profile]}}};self.assertEqual(s.current(c)['_teams']['ncaaf']['59']['name'],profile['name'])
