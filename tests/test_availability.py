"""Optional data-aware cycles and placeholders never require a network call."""
import unittest
from unittest.mock import Mock
from PIL import Image
from clock.config import validate, default_config, widget
from clock.scenes import ScenePlayer
from clock.render import render
from test_scenes import collection
from test_sports import game


class AvailabilityTests(unittest.TestCase):
    def test_shared_scene_capacity(self):
        scenes=[dict(id='scene_'+str(n),name='Scene '+str(n),widgets=[]) for n in range(81)]
        config=dict(default_config(),widgets=[],scenes=scenes[:80],selectedScene='scene_0')
        self.assertEqual(len(validate(config)['scenes']),80)
        with self.assertRaises(ValueError):validate(dict(config,scenes=scenes))

    def test_cycle_fallback_and_explicit_override(self):
        cfg=collection()
        one,two,three,off=cfg['scenes']
        one.update(availability='weather')
        two.update(availability='live',widgets=[widget('scoreboard',0,0,128,64,id='watch',scoreboardTeam='1')])
        three.update(availability='fallback')
        cfg=validate(cfg)
        player=ScenePlayer()
        self.assertEqual(player.choose(cfg,0),'three')
        cfg['_weather']={'temp':0}
        self.assertEqual(player.choose(cfg,1),'one')
        cfg['_weather']={}
        cfg['_scores']={'nfl':[game()], '_delayed':{'watch':{'nfl':[game(state='pre')]}}}
        self.assertEqual(player.choose(cfg,2),'three')
        cfg['scenes'][1]['availability']='game'
        self.assertEqual(player.choose(cfg,3),'two')
        cfg['scenes'][1]['availability']='live'
        del cfg['_scores']['_delayed']
        self.assertEqual(player.choose(cfg,4),'two')
        cfg['scenes'][1]['widgets'][0]['hidden']=True
        self.assertEqual(player.choose(cfg,5),'three')
        cfg['dayNight']['enabled']=True
        self.assertIsNone(player.choose(cfg,6,{'phase':'day'}))
        cfg.update(playMode='single',singleScene='one')
        self.assertEqual(player.choose(cfg,7),'one')

    def test_message_and_hide_even_with_opaque_background(self):
        for kind in ('scoreboard','image','video','temperature','humidity','weather','wind','icon'):
            w=widget(kind,0,0,128,32,unavailable='text',fallbackText='OFFLINE',color='#ffffff')
            def cfg(**options):return validate(dict(default_config(),brightness=100,widgets=[dict(w,**options)]))
            self.assertIsNotNone(render(cfg()).getbbox(),kind)
            self.assertIsNone(render(cfg(unavailable='hide',background='#ffffff')).getbbox(),kind)
            if kind=='temperature':
                self.assertIsNotNone(render(cfg(unavailable='hide'),weather=dict(temp=0)).getbbox())
            if kind=='scoreboard':
                self.assertIsNotNone(render(cfg(unavailable='hide'),scores={'nfl':[game()]}).getbbox())

    def test_image_flips_preserve_transparent_edges(self):
        from clock.layers import apply
        from PIL import ImageOps
        tile=Image.new('RGBA',(17,12))
        tile.putpixel((2,3),(20,50,80,255))
        for key,flip in [('layerFlipX',ImageOps.mirror),('layerFlipY',ImageOps.flip)]:
            actual=apply(tile,dict(w=17,h=12,**{key:True}),0)
            self.assertEqual(actual.tobytes(),flip(tile).tobytes())

    def test_fallback_image_and_validation(self):
        images=Mock()
        images.is_animated.return_value=False
        images.fitted.return_value=Image.new('RGBA',(128,32),'red')
        w=widget('weather',0,0,128,32,unavailable='image',fallbackImage='a'*32)
        raw=dict(default_config(),brightness=100,widgets=[w])
        self.assertEqual(render(validate(raw),images=images).getpixel((1,1)),(255,0,0))
        images.fitted.assert_called_once_with('a'*32,128,32,'contain',100)
        with self.assertRaises(ValueError):
            validate(dict(raw,widgets=[dict(w,fallbackImage='../other')]))
