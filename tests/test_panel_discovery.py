"""Panel-only FPP configuration is distinct from the optional Other Outputs file."""
import copy
import unittest
import urllib.error

from clock.fpp import FPP

PANEL = dict(channelOutputs=[dict(type='LEDPanelMatrix', enabled=1, panelWidth=64, panelHeight=32,
                                 ledPanelsLayout='2x2', startChannel=1, channelCount=24576,
                                 LEDPanelMatrixName='PocketScroller')])
MODEL = dict(Name='LED Panels', width=128, height=64, Type='Channel', StartChannel=1,
             ChannelCount=24576, isActive=0, effectRunning=False)


class PanelOnlyFPP(FPP):
    def __init__(self, responses):
        super().__init__()
        self.responses = {'/api/overlays/models': [MODEL], '/api/sequence': ['Show'],
                          '/api/playlists': ['Christmas'], **responses}
        self.calls = []

    def request(self, path, *args, **kw):
        self.calls.append(path)
        response = self.responses.get(path)
        if response is None:
            raise urllib.error.HTTPError(path, 404, 'Not Found', None, None)
        if isinstance(response, Exception):
            raise response
        return copy.deepcopy(response)


class PanelDiscovery(unittest.TestCase):
    def test_panel_only_player_never_requests_other_outputs(self):
        fpp = PanelOnlyFPP({'/api/channel/output/channelOutputsJSON': PANEL})
        data = fpp.discover()
        self.assertEqual(data['warnings'], [])
        self.assertEqual((data['panels'][0]['width'], data['panels'][0]['height']), (128, 64))
        self.assertEqual(data['models'][0]['panel']['name'], 'PocketScroller')
        self.assertNotIn('/api/channel/output/co-other', fpp.calls)
        self.assertNotIn('/api/configfile/channeloutputs.json', fpp.calls)

    def test_configfile_api_fallback_reads_the_same_panel_file(self):
        fpp = PanelOnlyFPP({'/api/configfile/channeloutputs.json': PANEL})
        data = fpp.discover()
        self.assertEqual(data['warnings'], [])
        self.assertEqual(data['models'][0]['panel']['channelCount'], 24576)
        self.assertIn('/api/configfile/channeloutputs.json', fpp.calls)

    def test_missing_panel_file_preserves_live_overlay_geometry(self):
        data = PanelOnlyFPP({}).discover()
        self.assertEqual(len(data['warnings']), 1)
        self.assertEqual(data['models'][0]['name'], 'LED Panels')
        self.assertEqual((data['models'][0]['width'], data['models'][0]['height']), (128, 64))
        self.assertIsNone(data['models'][0]['panel'])

    def test_permission_errors_are_reported_without_retrying_another_route(self):
        denied = urllib.error.HTTPError('panel', 403, 'Forbidden', None, None)
        fpp = PanelOnlyFPP({'/api/channel/output/channelOutputsJSON': denied})
        data = fpp.discover()
        self.assertIn('403', data['warnings'][0])
        self.assertNotIn('/api/configfile/channeloutputs.json', fpp.calls)

    def test_live_overlay_dimensions_take_precedence_over_panel_metadata(self):
        model = dict(MODEL, width=64, height=128)
        fpp = PanelOnlyFPP({'/api/channel/output/channelOutputsJSON': PANEL,
                            '/api/overlays/models': [model]})
        data = fpp.discover()
        self.assertEqual((data['models'][0]['width'], data['models'][0]['height']), (64, 128))
        self.assertEqual(data['models'][0]['panel']['width'], 128)


if __name__ == '__main__':
    unittest.main()
