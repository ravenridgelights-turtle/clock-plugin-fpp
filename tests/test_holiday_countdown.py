"""Readable holiday cards must agree on dates without repeating playback."""
import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from clock import countdown
from clock.config import FONTS, default_config, event_signature, target_date, validate, widget
from clock.render import content, prepare, render
from clock.service import Clock
from test_clock import FakeFPP

TZ = 'America/New_York'


def local(value, tz=TZ):
    return target_date(value, tz)


def card(preset='christmas', at='2026-12-12T23:59:59', **changes):
    values = countdown.preset_values(preset, local(at).timestamp(), TZ)
    values.update(changes)
    return dict(widget('countdown', 2, 2, 124, 47), **values)


def layout(w):
    return validate(dict(default_config(), timezone=TZ, brightness=100, widgets=[w]))


class HolidayDates(unittest.TestCase):
    def test_presets_choose_next_local_midnight_with_themed_artwork(self):
        for name, target, title, icon in (
            ('christmas', '2026-12-25T00:00:00-05:00', 'CHRISTMAS', '🎄'),
            ('newyear', '2027-01-01T00:00:00-05:00', 'NEW YEAR', '🎆'),
            ('halloween', '2027-10-31T00:00:00-04:00', 'HALLOWEEN', '🎃'),
        ):
            with self.subTest(preset=name):
                values = countdown.preset_values(name, local('2026-12-12T12:00:00').timestamp(), TZ)
                self.assertEqual(values['target'], target)
                self.assertEqual(values['countdownTitle'], title)
                self.assertEqual(values['countdownIcon'], icon)
                self.assertEqual(values['countdownStyle'], 'card')
                self.assertTrue(values['repeatYearly'])
        with self.assertRaises(ValueError):
            countdown.preset_values('unknown', 0, TZ)

    def test_calendar_count_does_not_drop_a_day_in_the_evening(self):
        for stamp in ('2026-12-12T00:00:00', '2026-12-12T12:00:00', '2026-12-12T23:59:59'):
            data = countdown.describe(card(), local(stamp), TZ)
            self.assertEqual((data['value'], data['unit']), ('13', 'DAYS TO GO'))
        data = countdown.describe(card(countdownDays='duration'), local('2026-12-12T23:59:59'), TZ)
        self.assertEqual(data['days'], 12)

    def test_calendar_count_handles_dst_and_target_offset_in_chosen_zone(self):
        w = card(countdownPreset='custom', repeatYearly=False, target='2027-03-15T04:00:00Z')
        now = local('2027-03-13T23:30:00')
        self.assertEqual(countdown.describe(w, now, TZ)['days'], 2)
        self.assertEqual(countdown.describe(dict(w, countdownDays='duration'), now, TZ)['days'], 0)

    def test_holiday_greeting_lasts_today_then_rolls_to_next_year(self):
        for name, eve, today, tomorrow, greeting in (
            ('christmas', '2026-12-24', '2026-12-25', '2026-12-26', 'MERRY CHRISTMAS'),
            ('newyear', '2026-12-31', '2027-01-01', '2027-01-02', 'HAPPY NEW YEAR'),
            ('halloween', '2026-10-30', '2026-10-31', '2026-11-01', 'HAPPY HALLOWEEN'),
        ):
            w = card(name, eve+'T20:00:00')
            data = countdown.describe(w, local(eve+'T23:59:59'), TZ)
            expected = ('1S', '') if name == 'newyear' else ('1', 'DAY TO GO')
            self.assertEqual((data['value'], data['unit']), expected)
            for hour in ('00:00:00', '23:59:59'):
                data = countdown.describe(w, local(today+'T'+hour), TZ)
                self.assertTrue(data['done'])
                self.assertEqual(data['value'], greeting)
            data = countdown.describe(w, local(tomorrow+'T00:00:00'), TZ)
            self.assertFalse(data['done'])
            self.assertGreaterEqual(data['days'], 364)
            self.assertEqual(data['target'].year, int(today[:4])+1)

    def test_fixed_target_preserves_custom_time_and_does_not_roll(self):
        w = card(repeatYearly=False, target='2026-12-25T18:15:10')
        before = countdown.describe(w, local('2026-12-25T18:15:09'), TZ)
        self.assertFalse(before['done'])
        self.assertEqual(countdown.target(w, local('2027-12-26T12:00:00'), TZ), local(w['target']))

    def test_month_custom_event_and_no_icon(self):
        for month, icon in enumerate(countdown.MONTH_ICONS, 1):
            now = local(f'2026-{month:02}-01T12:00:00')
            self.assertEqual(countdown.describe(card(countdownIconMode='month'), now, TZ)['icon'], icon)
        self.assertEqual(countdown.icon(card('halloween'), local('2026-12-01T12:00:00')), '🎃')
        self.assertEqual(countdown.icon(card(countdownIconMode='custom', countdownIcon='☃️'), local('2026-12-01T12:00:00')), '☃️')
        self.assertEqual(countdown.icon(card(countdownIconMode='none'), local('2026-12-01T12:00:00')), '')

    def test_old_layout_stays_classic_with_duration_days(self):
        w = layout(widget('countdown', 0, 0, 128, 16, target='2026-12-25T00:00:00', format='days'))['widgets'][0]
        self.assertEqual(w['countdownStyle'], 'plain')
        self.assertEqual(w['countdownDays'], 'duration')
        self.assertFalse(w['repeatYearly'])
        self.assertEqual(content(w, local('2026-12-11T12:00:00'), {}, TZ), '13D')

    def test_cards_badges_all_fonts_and_tiny_boxes_render(self):
        for font in FONTS:
            for style in ('card', 'badge'):
                w = card(font=font, countdownStyle=style)
                self.assertIsNotNone(render(layout(w), local('2026-12-12T12:00:00').timestamp()).getbbox())
        for width, height in ((1, 1), (8, 8), (10, 10), (26, 12), (124, 47)):
            w = card(w=width, h=height)
            for date in ('2026-12-12', '2026-12-25'):
                self.assertEqual(render(layout(w), local(date+'T12:00:00').timestamp()).size, (128, 64))

    def test_new_fields_are_validated_and_custom_dates_cannot_repeat(self):
        for key, value in (('countdownPreset', 'easter'), ('countdownStyle', 'huge'), ('countdownIconMode', 'remote'),
                           ('countdownDays', 'guess'), ('countdownLabelFont', 'unknown'), ('countdownTitle', 'A\nB'),
                           ('countdownIcon', '\t')):
            with self.subTest(key=key), self.assertRaises(ValueError):
                layout(card(**{key: value}))
        self.assertFalse(layout(card(countdownPreset='custom'))['widgets'][0]['repeatYearly'])


class HolidayPlayback(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.timestamp = local('2026-12-24T23:59:58').timestamp()
        self.fpp = FakeFPP()
        self.clock = self.make_clock()

    def make_clock(self):
        return Clock(self.root/'data', self.root/'run', self.fpp,
                     now=lambda: self.timestamp, monotonic=lambda: self.timestamp)

    def configure(self, w):
        self.clock.configure(dict(layout(w), enabled=True, model='LED Panels', returnDelay=0))

    def test_yearly_visuals_never_create_or_submit_a_playback_action(self):
        self.configure(card())
        for date in ('2026-12-24T23:59:59', '2026-12-25T00:00:00', '2027-12-25T00:00:00'):
            self.timestamp = local(date).timestamp()
            self.clock.tick()
        self.assertEqual(self.fpp.plays, [])
        self.assertEqual(self.clock.events, {})

    def test_armed_holiday_uses_fixed_date_once_even_when_repeat_requested(self):
        w = card(trigger=True, sequence='Christmas Show', target='2026-12-25T00:00:00')
        self.configure(w)
        self.assertFalse(self.clock.config['widgets'][0]['repeatYearly'])
        self.assertEqual(countdown.target(w, local('2026-12-25T12:00:00'), TZ), local(w['target']))
        self.clock.tick()
        self.timestamp += 2
        self.clock.tick()
        self.assertEqual(self.fpp.plays, ['Christmas Show'])
        original = copy.deepcopy(self.clock.events)
        c = copy.deepcopy(self.clock.config)
        changed = c['widgets'][0]
        changed.update(countdownStyle='badge', countdownTitle='CHRISTMAS LIGHTS', countdownIconMode='month', color='#00ff00')
        self.assertEqual(event_signature(changed), event_signature(self.clock.config['widgets'][0]))
        self.clock.configure(c)
        self.clock = self.make_clock()
        self.clock.tick()
        self.timestamp = local('2027-12-25T00:00:00').timestamp()
        self.clock.tick()
        self.assertEqual(self.fpp.plays, ['Christmas Show'])
        self.assertEqual(self.clock.events, original)

    def test_days_card_reaches_zero_on_the_second_without_per_second_rasterizing(self):
        self.timestamp = local('2026-12-25T12:00:10').timestamp()
        self.configure(card(repeatYearly=False, target='2026-12-25T12:00:15'))
        with patch('clock.service.prepare', wraps=prepare) as builds:
            for offset in range(5):
                self.timestamp = local('2026-12-25T12:00:10').timestamp()+offset
                self.clock.tick()
            self.assertEqual(builds.call_count, 1)
            self.assertEqual(len(self.fpp.frames), 1)
            self.timestamp += 1
            self.clock.tick()
            self.assertEqual(builds.call_count, 2)
            self.assertEqual(len(self.fpp.frames), 2)

    def test_preset_rpc_uses_player_clock_and_requested_timezone(self):
        self.timestamp = local('2026-12-25T00:30:00', 'UTC').timestamp()
        eastern = self.clock.dispatch(dict(action='countdown_preset', preset='christmas', timezone=TZ))
        utc = self.clock.dispatch(dict(action='countdown_preset', preset='christmas', timezone='UTC'))
        self.assertEqual(eastern['target'], '2026-12-25T00:00:00-05:00')
        self.assertEqual(utc['target'], '2027-12-25T00:00:00+00:00')


if __name__ == '__main__':
    unittest.main()
