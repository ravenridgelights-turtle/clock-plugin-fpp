"""Physical and virtual discovery with FPP 10.5/10.6 public API fixtures."""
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
    def test_panel_only_player_missing_optional_other_outputs_is_ok(self):
        fpp = PanelOnlyFPP({'/api/channel/output/channelOutputsJSON': PANEL})
        data = fpp.discover()
        self.assertEqual(data['warnings'], [])
        self.assertEqual((data['panels'][0]['width'], data['panels'][0]['height']), (128, 64))
        self.assertEqual(data['models'][0]['panel']['name'], 'PocketScroller')
        self.assertIn('/api/channel/output/co-other', fpp.calls)
        self.assertEqual(data['virtualMatrices'], [])
        self.assertNotIn('/api/configfile/channeloutputs.json', fpp.calls)

    def test_missing_panel_file_preserves_live_overlay_geometry(self):
        data = PanelOnlyFPP({}).discover()
        self.assertEqual(data['warnings'], [])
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

    def test_virtual_matrix_with_named_framebuffer_and_auto_overlay(self):
        other = dict(channelOutputs=[dict(type='FBMatrix', enabled=1,
                     description='Lobby', modelName='HDMI screen', startChannel=40001)])
        fb = dict(Name='HDMI screen', Type='FB', Width=640, Height=320, PixelSize=5,
                  width=128, height=64)
        vm = dict(MODEL, Name='Lobby-1', StartChannel='40001')
        data = PanelOnlyFPP({'/api/channel/output/channelOutputsJSON': PANEL,
                            '/api/channel/output/co-other': other,
                            '/api/overlays/models': [MODEL, fb, vm]}).discover()
        self.assertEqual(data['warnings'], [])
        self.assertEqual([m['kind'] for m in data['models']], ['panel', 'framebuffer', 'virtual'])
        self.assertEqual(data['virtualMatrices'][0]['models'], ['HDMI screen', 'Lobby-1'])
        self.assertTrue(all(m['available'] for m in data['models']))

    def test_legacy_framebuffer_pixel_size_and_disabled_outputs(self):
        other = dict(channelOutputs=[
            dict(type='FBMatrix', enabled='1', description='Sign', device='/dev/fb0',
                 width=640, height=320, pixelSize=5, startChannel=1),
            dict(type='FBMatrix', enabled='0', description='Disabled', startChannel=1)])
        fb = dict(Name='FB - fb0', Type='FB', Width=640, Height=320, PixelSize=5)
        vm = dict(MODEL, Name='Sign')
        data = PanelOnlyFPP({'/api/channel/output/co-other': other,
                            '/api/overlays/models': [fb, vm]}).discover()
        self.assertEqual(data['warnings'], [])
        self.assertEqual(len(data['virtualMatrices']), 1)
        self.assertEqual((data['models'][0]['width'], data['models'][0]['height']), (128,64))
        self.assertEqual(data['models'][1]['kind'], 'virtual')

    def test_rotated_sparse_panels_and_bad_record(self):
        outputs = dict(channelOutputs=[
            dict(type='LEDPanelMatrix', enabled=1, panelWidth='oops'),
            dict(type='BBBMatrix', enabled=1, panelWidth=64, panelHeight=32,
                 startChannel=10, panels=[dict(xOffset=0,yOffset=0,orientation='L'),
                                           dict(xOffset=32,yOffset=0,orientation='R')])])
        m = dict(MODEL, Name='Rotated', width=64, height=64, StartChannel=10, ChannelCount=12288)
        data = PanelOnlyFPP({'/api/channel/output/channelOutputsJSON': outputs,
                            '/api/overlays/models': [m]}).discover()
        self.assertEqual(len(data['panels']), 1)
        self.assertEqual((data['panels'][0]['width'], data['panels'][0]['height']), (64,64))
        self.assertEqual(data['models'][0]['kind'], 'panel')

    def test_x11_and_unmatched_virtual_outputs_do_not_invent_targets(self):
        other = dict(channelOutputs=[
            dict(type='X11Matrix', enabled=1, description='Simulator', width=128, height=64, startChannel=1),
            dict(type='X11Matrix', enabled=1, description='Missing', width=64, height=32, startChannel=50000)])
        data = PanelOnlyFPP({'/api/channel/output/co-other': other}).discover()
        self.assertEqual(data['models'][0]['kind'], 'virtual')
        self.assertEqual(data['virtualMatrices'][1]['models'], [])
        self.assertIn('Missing: no compatible runtime overlay', data['warnings'][0])

    def test_named_framebuffer_submodel_and_rejected_unknown_file(self):
        sub = dict(Name='Screen region', Type='Sub', width=80, height=40)
        other = dict(channelOutputs=[dict(type='FBMatrix', enabled=1,
                     modelName='Screen region', description='Region', startChannel=100)])
        data = PanelOnlyFPP({'/api/channel/output/channelOutputsJSON': {'status':'Invalid file channelOutputsJSON'},
                            '/api/channel/output/co-other': other,
                            '/api/overlays/models': [sub]}).discover()
        self.assertEqual(data['warnings'], [])
        self.assertEqual(data['models'][0]['kind'], 'virtual')
        self.assertEqual(data['virtualMatrices'][0]['channelCount'], 9600)

    def test_invalid_dimensions_formats_and_nonmapping_models(self):
        models = [None, {}, dict(MODEL, Name='RGBW', ChannelCountPerNode=4),
                  dict(MODEL, Name='Too large', width=1000,height=1000),
                  dict(MODEL, Name='Bad', width='bad'), dict(MODEL, Name='Tiny', width=5),
                  dict(MODEL, Name='Custom xLights matrix', Type='Channel')]
        data = PanelOnlyFPP({'/api/overlays/models': models}).discover()
        self.assertEqual([m['available'] for m in data['models']], [False,False,False,False,True])
        self.assertTrue(data['models'][-1]['kind'] == 'overlay')


if __name__ == '__main__':
    unittest.main()
