"""Keep playback data cheap and read-only until the relevant scene is on air."""
import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from clock.live_scenes import create, expire
from clock.service import Clock
from clock.sports import Sports
from clock.sports_delay import SportsDelay
from test_sports import config, game
from test_sports_lifecycle import setup_config


class PlaybackTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        self.at=1800000000
        self.sports=Sports(root/'cache',now=lambda:self.at)
        self.game=game()
        self.sports._remember('nfl',self.game,self.at)
        entry=self.sports.cache['nfl']
        entry['scores']=dict(at=self.at,ids=['game'])
        self.report=dict(at=self.at,value=dict(game=self.game,events=[dict(id=str(i)) for i in range(200)]))
        entry['details']={'game':self.report}
        self.clock=Clock(root/'data',root/'run',now=lambda:self.at,sports=self.sports)
        self.clock.config=config(celebrationEnabled=True)
        self.widget=self.clock.config['widgets'][0]

    def test_internal_reports_are_shared_until_replaced_public_data_is_independent(self):
        c=self.clock
        old,reports=c.delayed_sports()
        self.assertIs(reports['nfl:game'],self.report)
        self.assertIs(old['nfl'][0],self.sports.cache['nfl']['history']['game'])
        self.sports.current()['nfl'][0]['away']['score']='99'
        self.sports.details()['nfl:game']['value']['events'].clear()
        c.snapshot(False)['sports']['nfl'][0]['away']['score']='98'
        self.sports._remember('nfl',game(away='6'),self.at+1)
        self.assertEqual(len(self.report['value']['events']),200)
        self.assertEqual(old['nfl'][0]['away']['score'],'0')
        self.assertEqual(c.delayed_sports()[0]['nfl'][0]['away']['score'],'6')

    def test_only_visible_output_can_start_a_queued_win(self):
        c=self.clock
        ident=self.widget['id']
        c.celebrations.queue[ident]=[dict(kind='win',at=self.at,team=self.game['away'])]
        c.frame_sources(c.config,playing=False)
        c.snapshot(False)
        c.frame_sources(dict(c.config,widgets=[dict(self.widget,startDelay=5)]))
        self.assertFalse(c.celebrations.active)
        self.at+=2
        event=c.frame_sources(c.config)[1]['_celebrations'][ident]
        self.assertEqual(event['started'],self.at)
        self.assertFalse(c.celebrations.queue[ident])
        c.snapshot(False)['sports']['_celebrations'][ident]['team']['id']='altered'
        self.assertEqual(c.celebrations.active[ident]['team']['id'],'1')

    def test_automatic_cleanup_never_mutates_the_live_layout(self):
        c=setup_config()
        created,_=create(c,{'nfl':[self.game]},{'nfl':self.at},self.at,shared=True)
        old=copy.deepcopy(created)
        marked,report=expire(created,{'nfl:game':self.at},self.at,shared=True)
        self.assertTrue(report['changed'])
        self.assertEqual(created,old)
        self.assertEqual(marked['scenes'][-1]['autoGame']['finalAt'],self.at)
        public,_=expire(created,{},self.at)
        public['scenes'][-1]['widgets'][0]['name']='changed'
        self.assertEqual(created,old)

    def test_background_creation_does_not_scan_media_catalogs(self):
        c=self.clock
        c.config=setup_config()
        with patch.object(c.images,'list',side_effect=AssertionError),patch.object(c.video,'files',side_effect=AssertionError):
            c.sync_live_scenes()
        self.assertEqual(c.config['scenes'][-1]['autoGame']['id'],'game')

    def test_delayed_events_are_copied_once_and_repeated_updates_keep_the_first_deadline(self):
        buffer=SportsDelay()
        c=config(scoreboardStreaming=True,scoreboardDelay=30)
        ident=c['widgets'][0]['id']
        def snapshot(offset):
            return buffer.view(c,dict(nfl=[self.game]),{'nfl:game':self.report},self.at+offset)
        snapshot(0)
        self.game['away']['score']='6'
        self.report['value']['events'].append(dict(id='200'))
        snapshot(1)
        self.report['at']+=8
        snapshot(8)
        self.assertEqual(len(buffer.states[ident]['queue']),1)
        self.game['away']['score']='7'
        before=snapshot(15)[0]
        self.assertEqual(before['_delayed'][ident]['nfl'][0]['away']['score'],'0')
        visible,details=snapshot(31)
        self.assertEqual(visible['_delayed'][ident]['nfl'][0]['away']['score'],'6')
        self.assertEqual(len(details['_widgets'][ident]['value']['events']),64)
        self.assertEqual(snapshot(45)[0]['_delayed'][ident]['nfl'][0]['away']['score'],'7')
