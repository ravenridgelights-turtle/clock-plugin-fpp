"""A show must keep the clock hidden across short MultiSync song gaps."""
import copy
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from clock.config import default_config, validate, widget
from clock.service import Clock
from test_clock import FakeFPP


class ReturnDelay(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.wall, self.mono = 1796940000.0, 1000.0
        self.fpp = FakeFPP()
        self.clock = self.make_clock()
        c = default_config()
        c.update(model='LED Panels', enabled=True, widgets=[widget('ticker', 0, 0, 128, 12, text='FINCH LANDING')])
        self.clock.configure(c)
        self.clock.tick()

    def make_clock(self):
        return Clock(self.root/'data', self.root/'run', self.fpp,
                     now=lambda: self.wall, monotonic=lambda: self.mono)

    def advance(self, seconds, tick=True):
        self.wall += seconds
        self.mono += seconds
        if tick:
            self.clock.tick()

    def song(self, name='Song One.fseq'):
        self.fpp.current = dict(mode=8, status=1, status_name='playing', bridging=False,
                                current_sequence=name, sequence_filename=name, playlist=name,
                                media_filename='Song.mp3')
        self.clock.tick()

    def idle(self):
        self.fpp.current = dict(mode=8, status=0, status_name='idle', bridging=False,
                                current_sequence='', sequence_filename='', playlist='', media_filename='')
        self.clock.tick()

    def test_old_layout_defaults_to_ten_seconds_and_invalid_values_are_rejected(self):
        c = default_config()
        c.pop('returnDelay')
        self.assertEqual(validate(c)['returnDelay'], 10)
        for value in (-1, 601, True, float('nan'), float('inf'), '10'):
            with self.assertRaises(ValueError):
                validate(dict(c, returnDelay=value))
        self.assertEqual(validate(dict(c, returnDelay=0))['returnDelay'], 0)

    def test_remote_sequence_releases_overlay_and_waits_full_idle_period(self):
        self.song()
        self.assertEqual(self.fpp.releases, ['LED Panels'])
        self.idle()
        self.assertEqual(self.clock.state['state'], 'paused')
        self.assertIn('10 more seconds idle', self.clock.state['message'])
        self.advance(9)
        self.assertEqual(len(self.fpp.frames), 1)
        self.advance(1)
        self.assertEqual(self.clock.state['state'], 'running')
        self.assertEqual(len(self.fpp.frames), 2)

    def test_next_song_restarts_delay_without_a_frame_between_songs(self):
        self.song(); self.idle(); self.advance(9)
        self.song('Song Two.fseq')
        self.advance(60)
        self.assertEqual(len(self.fpp.frames), 1)
        self.idle(); self.advance(9)
        self.assertEqual(len(self.fpp.frames), 1)
        self.advance(1)
        self.assertEqual(self.clock.state['state'], 'running')
        self.assertEqual(len(self.fpp.frames), 2)

    def test_song_at_the_return_deadline_takes_priority(self):
        self.song(); self.idle(); self.advance(10, tick=False)
        self.song('Next Song.fseq')
        self.assertEqual(self.clock.state['state'], 'paused')
        self.assertEqual(len(self.fpp.frames), 1)

    def test_animation_never_sends_frames_during_the_idle_delay(self):
        self.song(); self.idle()
        for _ in range(40):
            self.advance(.2, tick=False)
            self.clock.animate()
        self.assertEqual(len(self.fpp.frames), 1)
        self.assertEqual(self.fpp.overlay['isActive'], 0)

    def test_zero_delay_returns_immediately(self):
        self.clock.configure(dict(self.clock.config, returnDelay=0))
        self.song(); self.idle()
        self.assertEqual(self.clock.state['state'], 'running')
        self.assertEqual(len(self.fpp.frames), 2)

    def test_wall_clock_corrections_do_not_shorten_the_idle_delay(self):
        self.song(); self.idle()
        self.wall += 86400
        self.mono += 3
        self.clock.tick()
        self.assertEqual(len(self.fpp.frames), 1)
        self.wall -= 2*86400
        self.mono += 6
        self.clock.tick()
        self.assertEqual(len(self.fpp.frames), 1)
        self.advance(1)
        self.assertEqual(self.clock.state['state'], 'running')

    def test_unavailable_fpp_status_cannot_count_as_idle_time(self):
        self.song(); self.idle(); self.advance(5)
        self.fpp.fail_status = True
        with self.assertRaises(RuntimeError): self.clock.tick()
        self.advance(60, tick=False)
        self.fpp.fail_status = False
        self.clock.tick()
        self.assertEqual(len(self.fpp.frames), 1)
        self.advance(9)
        self.assertEqual(len(self.fpp.frames), 1)
        self.advance(1)
        self.assertEqual(self.clock.state['state'], 'running')

    def test_enabled_service_restart_waits_instead_of_flashing_between_songs(self):
        self.song(); self.idle()
        self.clock = self.make_clock()
        self.clock.tick()
        self.assertEqual(len(self.fpp.frames), 1)
        self.advance(10)
        self.assertEqual(self.clock.state['state'], 'running')

    def test_stop_clears_wait_and_manual_start_on_idle_player_is_immediate(self):
        self.song(); self.idle()
        self.clock.enabled(False)
        self.clock.enabled(True)
        self.clock.tick()
        self.assertEqual(self.clock.state['state'], 'running')

    def test_disabling_pause_preserves_the_option_to_display_during_playback(self):
        self.song()
        self.clock.configure(dict(self.clock.config, pauseDuringPlayback=False))
        self.clock.tick()
        self.assertEqual(self.clock.state['state'], 'running')
        self.assertEqual(len(self.fpp.frames), 2)

    def test_saving_another_setting_does_not_restart_the_idle_timer(self):
        self.song(); self.idle(); self.advance(6)
        self.clock.configure(dict(self.clock.config, brightness=55))
        self.advance(4)
        self.assertEqual(self.clock.state['state'], 'running')

    def test_armed_countdown_still_fires_while_the_clock_display_waits(self):
        c = copy.deepcopy(self.clock.config)
        c['widgets'].append(widget('countdown', 0, 15, 128, 20,
            target=datetime.fromtimestamp(self.wall+5, timezone.utc).isoformat(),
            trigger=True, sequence='New Year', busyPolicy='skip'))
        self.clock.configure(c)
        self.song(); self.idle(); self.advance(5)
        self.assertEqual(self.fpp.plays, ['New Year'])
        self.assertEqual(self.clock.events['countdown']['state'], 'fired')
        self.assertEqual(len(self.fpp.frames), 1)


if __name__ == '__main__': unittest.main()
