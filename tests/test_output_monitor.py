import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from clock.service import Clock


class OutputMonitor(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.c=Clock(Path(tmp.name)/'data',Path(tmp.name)/'run')

    def test_measurement_reads_only_existing_counters_and_scene_name(self):
        c=self.c
        c.scene_player.pool=[dict(id='a',name='On panel',widgets=[{'videoUrl':'private'}])]
        c.scene_player.current='a'
        c.config.update(animationFPS=20)
        c.state['state']='running'
        c.pacer.observe(.002,.003)
        with (patch.object(c,'snapshot',side_effect=AssertionError),
              patch.object(c.fpp,'request',side_effect=AssertionError),
              patch.object(c,'visual_scores',side_effect=AssertionError),
              patch.object(c,'current_weather',side_effect=AssertionError)):
            sample=c.dispatch({'action':'measure_output'})
        self.assertEqual(sample['scene'],'On panel')
        self.assertEqual(sample['performance']['targetFPS'],20)
        self.assertNotIn('private',json.dumps(sample))
        for state in ('paused','stopped','error'):
            c.state['state']=state
            with patch.object(c,'output_metrics',side_effect=AssertionError):
                self.assertEqual(c.dispatch({'action':'measure_output'})['performance'],{})

    def test_pause_counters_report_unexpected_frames_and_reset_rate_history(self):
        c=self.c
        c.set_state('running','test')
        c.pacer.observe(.001,.001)
        c.set_state('paused','test')
        self.assertFalse(c.pacer.sent)
        c.state['frames']+=2
        c.set_state('paused','still paused')
        c.diagnostics.resume(c.monotonic(),c.state['frames'],c.monotonic()-10)
        self.assertEqual(c.output_metrics()['framesWhilePaused'],2)

    def test_light_live_report_preserves_scene_status_and_skips_visual_dependencies(self):
        c=self.c
        with (patch.object(c.logos,'available',side_effect=AssertionError),
              patch.object(c,'current_weather',side_effect=AssertionError),
              patch.object(c,'visual_scores',side_effect=AssertionError)):
            data=c.dispatch({'action':'live','skipVisual':True})
        self.assertTrue(data['skipVisual'])
        for key in ('gameFinalTimes','autoScenes','liveScenes','performance','scene','status','events'):
            self.assertIn(key,data)
        self.assertFalse(c.dispatch({'action':'live'})['skipVisual'])
