"""Behavioral checks for FPP contracts, playback ownership and one-shot safety."""
import copy
import json
import tempfile
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path

from clock.config import FONTS, atomic_json, default_config, target_date, validate, widget
from clock.fpp import geometry, panel_matrices, playback_busy
from clock.render import render, content
from clock.service import Clock


class FakeFPP:
    def __init__(self):
        self.current = dict(status=0, status_name='idle')
        self.overlay = dict(Name='LED Panels', width=128, height=64, isActive=0, effectRunning=False)
        self.frames = []
        self.plays = []
        self.releases = []
        self.fail_play = False
        self.fail_status = False

    def model(self, name):
        return copy.deepcopy(self.overlay)

    def status(self):
        if self.fail_status:
            raise RuntimeError('Status unavailable')
        return self.current

    def frame(self, name, im):
        self.overlay['isActive'] = 1
        self.frames.append((name, im.tobytes()))

    def release(self, name):
        self.overlay['isActive'] = 0
        self.releases.append(name)

    def play(self, w):
        self.plays.append(w['sequence'])
        if self.fail_play:
            raise TimeoutError('Response was lost')
        return 'Playlist Starting'


class ClockBehavior(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.fpp = FakeFPP()
        self.timestamp = 1796940000.0
        self.clock = Clock(self.root/'data', self.root/'run', self.fpp, lambda: self.timestamp, monotonic=lambda: self.timestamp)
        c = default_config()
        c.update(model='LED Panels', enabled=True, timezone='America/New_York')
        self.clock.configure(c)

    def countdown(self, after=2, busy='skip'):
        c = copy.deepcopy(self.clock.config)
        c['widgets'] = [widget('countdown', 0, 0, 128, 32, target=datetime.fromtimestamp(self.timestamp+after, timezone.utc).isoformat(),
                               trigger=True, sequence='New Year', busyPolicy=busy)]
        self.clock.configure(c)

    def test_idle_clock_suppresses_unchanged_frames(self):
        self.clock.tick()
        self.timestamp += 1
        self.clock.tick()
        self.assertEqual(len(self.fpp.frames), 1)
        self.assertEqual(len(self.fpp.frames[0][1]), 128*64*3)

    def test_pauses_and_releases_for_sequence_then_resumes(self):
        self.clock.tick()
        self.fpp.current = dict(status=0, status_name='idle', current_sequence='Music.fseq')
        self.clock.tick()
        self.assertEqual(self.clock.state['state'], 'paused')
        self.assertEqual(self.fpp.releases, ['LED Panels'])
        self.fpp.current = dict(status=0, status_name='idle')
        self.timestamp += 3
        self.clock.tick()
        self.assertEqual(self.clock.state['state'], 'paused')
        self.assertEqual(len(self.fpp.frames), 1)
        self.timestamp += 10
        self.clock.tick()
        self.assertEqual(self.clock.state['state'], 'running')
        self.assertEqual(len(self.fpp.frames), 2)

    def test_another_effect_is_never_stopped(self):
        self.clock.tick()
        self.fpp.overlay.update(effectRunning=True)
        self.timestamp += 2
        self.clock.tick()
        self.clock.enabled(False)
        self.assertEqual(self.fpp.releases, [])
        self.assertEqual(len(self.fpp.frames), 1)

    def test_fails_closed_when_playback_status_disappears(self):
        self.clock.tick()
        self.fpp.fail_status = True
        with self.assertRaises(RuntimeError):
            self.clock.tick()
        self.assertEqual(self.fpp.releases, ['LED Panels'])

    def test_trigger_fires_once_across_restart(self):
        self.countdown()
        self.clock.tick()
        self.timestamp += 2
        self.clock.tick()
        self.clock.tick()
        self.assertEqual(self.fpp.plays, ['New Year'])
        restarted = Clock(self.root/'data', self.root/'run', self.fpp, lambda: self.timestamp+1)
        restarted.tick()
        self.assertEqual(self.fpp.plays, ['New Year'])
        self.assertEqual(restarted.events['countdown']['state'], 'fired')

    def test_uncertain_trigger_response_is_never_retried(self):
        self.countdown()
        self.fpp.fail_play = True
        self.timestamp += 2
        self.clock.tick()
        self.timestamp += 2
        self.clock.tick()
        self.assertEqual(self.fpp.plays, ['New Year'])
        self.assertEqual(self.clock.events['countdown']['state'], 'error')

    def test_busy_skip_and_explicit_replace(self):
        self.countdown()
        self.fpp.current = dict(status=1, status_name='playing')
        self.timestamp += 2
        self.clock.tick()
        self.assertEqual(self.fpp.plays, [])
        self.assertEqual(self.clock.events['countdown']['state'], 'skipped')
        self.countdown(busy='replace')
        self.timestamp += 2
        self.clock.tick()
        self.assertEqual(self.fpp.plays, ['New Year'])

    def test_countdown_releases_clock_for_entire_triggered_playback(self):
        self.countdown()
        self.clock.config['pauseDuringPlayback'] = False
        self.clock.tick()
        self.timestamp += 2
        self.clock.tick()
        self.fpp.current = dict(status=1, status_name='playing')
        self.timestamp += 10
        self.clock.tick()
        self.assertEqual(self.clock.state['state'], 'paused')
        self.assertEqual(len(self.fpp.frames), 1)

    def test_missed_target_is_not_replayed_after_stop(self):
        self.countdown()
        self.clock.enabled(False)
        self.timestamp += 4
        self.clock.enabled(True)
        self.clock.tick()
        self.assertEqual(self.fpp.plays, [])
        self.assertEqual(self.clock.events['countdown']['state'], 'missed')

    def test_missed_target_is_not_replayed_after_offline_restart(self):
        self.countdown()
        self.timestamp += 100
        restarted = Clock(self.root/'data', self.root/'run', self.fpp, lambda: self.timestamp)
        restarted.tick()
        self.assertEqual(self.fpp.plays, [])
        self.assertEqual(restarted.events['countdown']['state'], 'missed')

    def test_disabled_service_never_polls_fpp(self):
        self.clock.enabled(False)
        self.fpp.fail_status = True
        self.clock.tick()
        self.assertEqual(self.clock.state['state'], 'stopped')

    def test_resizing_panels_requires_saved_dimensions(self):
        self.fpp.overlay['width'] = 64
        with self.assertRaisesRegex(RuntimeError, 'Display size changed'):
            self.clock.tick()
        self.assertEqual(self.fpp.frames, [])

    def test_unsupported_rgbw_model_never_receives_rgb_frames(self):
        self.fpp.overlay['ChannelCountPerNode'] = 4
        with self.assertRaisesRegex(RuntimeError, 'three-channel RGB'):
            self.clock.tick()
        self.assertEqual(self.fpp.frames, [])


class LayoutAndRendering(unittest.TestCase):
    def test_all_fonts_and_clock_styles_render(self):
        c = default_config()
        for font in FONTS:
            for style in ('digital', 'analog', 'flip'):
                c['widgets'] = [widget('clock', 0, 0, 128, 64, font=font, style=style)]
                im = render(validate(c), 1796940000)
                self.assertEqual(im.size, (128, 64))
                self.assertIsNotNone(im.getbbox(), (font, style))

    def test_every_widget_renders_at_small_panel_size(self):
        c = default_config()
        for kind in ('clock', 'date', 'weekday', 'weekdays', 'temperature', 'weather', 'icon', 'humidity', 'wind', 'countdown', 'text', 'line', 'rectangle'):
            c['widgets'] = [widget(kind, 0, 0, 10, 8, text='Test')]
            render(validate(c), 1796940000, dict(temp=-5, code=75, wind=10, humidity=80, units='celsius'))

    def test_coordinates_and_widget_ids_are_validated(self):
        c = default_config()
        c['widgets'][0]['w'] = 10000
        with self.assertRaises(ValueError): validate(c)
        c = default_config()
        c['widgets'].append(c['widgets'][0])
        with self.assertRaises(ValueError): validate(c)

    def test_black_text_and_transparent_boxes_preserve_layer_colors(self):
        c = default_config()
        c.update(background='#ffff00', brightness=100)
        c['widgets'] = [widget('text', 0, 0, 30, 10, text='A', color='#000000')]
        im = render(validate(c), 1796940000)
        self.assertTrue(any(im.getpixel((x, y)) == (0, 0, 0) for x in range(30) for y in range(10)))
        self.assertEqual(im.getpixel((127, 63)), (255, 255, 0))

    def test_countdown_uses_chosen_zone_and_dst(self):
        dt = target_date('2026-12-25T18:00:00', 'America/New_York')
        self.assertEqual(dt.hour, 18)
        self.assertEqual(dt.utcoffset().total_seconds(), -18000)
        with self.assertRaisesRegex(ValueError, 'does not exist'):
            target_date('2027-03-14T02:30:00', 'America/New_York')
        with self.assertRaisesRegex(ValueError, 'occurs twice'):
            target_date('2027-11-07T01:30:00', 'America/New_York')

    def test_date_and_template_content(self):
        now = target_date('2026-12-10T15:19:00', 'America/New_York')
        self.assertEqual(content(dict(type='clock'), now, {}, 'system'), '3:19')
        self.assertEqual(content(dict(type='text', text='{weekday} {ampm} {temp}'), now, dict(temp=64), 'system'), 'Thursday PM 64°F')

    def test_panel_detection_matches_screenshot(self):
        data = dict(channelOutputs=[dict(type='LEDPanelMatrix', enabled=1, panelWidth=64, panelHeight=32,
                                        ledPanelsLayout='2x2', startChannel=1, channelCount=24576,
                                        panels=[dict(row=r, col=c, orientation='N') for r in range(2) for c in range(2)])])
        panels = panel_matrices(data)
        self.assertEqual((panels[0]['width'], panels[0]['height']), (128, 64))
        self.assertEqual(panels[0]['name'], 'LED Panels')
        self.assertEqual(geometry(dict(width=128, height=64)), (128, 64))

    def test_playback_detection_covers_tests_bridge_and_media(self):
        for s in (None, {}, dict(status=0, bridging=True), dict(status=0, status_name='testing'),
                  dict(status=0, current_sequence='test'), dict(status=0, status_name='playing media')):
            self.assertTrue(playback_busy(s), s)
        self.assertFalse(playback_busy(dict(status=0, status_name='idle')))


if __name__ == '__main__':
    unittest.main()
