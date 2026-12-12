"""Use FPP's public, Apache-proxied APIs. No core config writes."""
import json
import math
import urllib.error
import urllib.parse
import urllib.request


class FPP:
    def __init__(self, base='http://127.0.0.1'):
        self.base = base.rstrip('/')
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def request(self, path, data=None, method='GET', binary=False):
        headers = {'Accept': 'application/json'}
        if data is not None:
            headers['Content-Type'] = 'application/octet-stream' if binary else 'application/json'
            if not binary:
                data = json.dumps(data).encode()
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=headers)
        with self.opener.open(req, timeout=2) as response:
            body = response.read(4 * 1024 * 1024)
        try:
            result = json.loads(body) if body else {}
        except ValueError:
            result = body.decode('utf-8', 'replace')
        if isinstance(result, dict) and str(result.get('Status', result.get('status', ''))).lower().startswith(('error', 'fail')):
            raise RuntimeError(result.get('Message', str(result)))
        if isinstance(result, str) and result.lower().startswith(('error', 'no command', 'could not', 'no playlist')):
            raise RuntimeError(result[:200])
        return result

    def status(self):
        data = self.request('/api/fppd/status')
        if not isinstance(data, dict) or 'status' not in data or data.get('fppd') == 'not running':
            raise RuntimeError('FPP playback status is unavailable.')
        return data

    def solar_settings(self):
        values=[]
        for key,limit in (('Latitude',90),('Longitude',180)):
            data=self.request('/api/settings/'+key)
            if not isinstance(data,dict) or isinstance(data.get('value'),bool): raise ValueError('FPP location is missing.')
            value=float(data.get('value',''))
            if not math.isfinite(value) or not -limit<=value<=limit: raise ValueError('Invalid FPP location.')
            values.append(value)
        return tuple(values)

    def models(self):
        models = self.request('/api/overlays/models')
        if not isinstance(models, list):
            raise RuntimeError('FPP did not return an overlay model list.')
        return models

    def model(self, name):
        return self.request(self.model_path(name))

    @staticmethod
    def model_path(name):
        return '/api/overlays/model/' + urllib.parse.quote(name, safe='')

    def frame(self, name, image):
        return self.request(self.model_path(name) + '/data?fmt=rgb&autoEnable=true&stopEffect=false',
                            image.tobytes(), 'PUT', True)

    def release(self, name):
        self.request(self.model_path(name) + '/clear')
        self.request(self.model_path(name) + '/state', {'State': 0}, 'PUT')

    def play(self, w):
        name = w['sequence']
        if w['actionType'] == 'sequence' and not name.lower().endswith('.fseq'):
            name += '.fseq'
        return self.request('/api/command', {'command': 'Start Playlist',
                            'args': [name, 'false', 'false', 'false'], 'multisyncCommand': False}, 'POST')

    def panel_outputs(self):
        # FPP 10.5's Panels tab saves channeloutputs.json. "co-other" is the
        # separate Other Outputs tab and may not exist on a panel-only player.
        # The first route resolves FPP's channelOutputsJSON setting; the second
        # is the public config-file API for the same file, never a disk read.
        last_missing = None
        for path in ('/api/channel/output/channelOutputsJSON', '/api/configfile/channeloutputs.json'):
            try:
                data = self.request(path)
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    raise
                last_missing = e
                continue
            if not isinstance(data, dict) or not isinstance(data.get('channelOutputs'), list):
                raise RuntimeError('FPP returned an invalid panel output configuration.')
            return data
        raise last_missing

    def discover(self):
        models = self.models()
        warnings = []
        panels = []
        try:
            outputs = self.panel_outputs()
            panels = panel_matrices(outputs)
        except Exception as e:
            warnings.append('Panel settings could not be read: ' + str(e))
        result = []
        for m in models:
            width, height = geometry(m)
            if width < 1 or height < 1:
                continue
            result.append(dict(name=m['Name'], width=width, height=height,
                               active=m.get('isActive', 0), effect=m.get('effectName', ''),
                               panel=next((p for p in panels if p['startChannel'] == m.get('StartChannel')
                                           and p['channelCount'] == m.get('ChannelCount')), None)))
        sequences = self.request('/api/sequence')
        try:
            playlists = self.request('/api/playlists')
            if isinstance(playlists, dict):
                playlists = playlists.get('playlists', [])
            playlists = [p if isinstance(p, str) else p.get('name', '') for p in playlists]
        except Exception:
            playlists = []
        return dict(models=result, panels=panels, sequences=sequences, playlists=playlists, warnings=warnings)


def geometry(m):
    if m.get('width') and m.get('height'):
        return int(m['width']), int(m['height'])
    # Runtime models normally include width/height; handle configured matrices too.
    count = int(m.get('ChannelCount', 0)) // max(1, int(m.get('ChannelCountPerNode', 3)))
    strings = int(m.get('StringCount', 0))
    strands = int(m.get('StrandsPerString', 1))
    if strings and strands and count % (strings * strands) == 0:
        dims = (count // (strings * strands), strings * strands)
        return dims if str(m.get('Orientation', 'H')).upper() in ('H', 'HORIZONTAL') else dims[::-1]
    return 0, 0


def panel_matrices(data):
    result = []
    for p in data.get('channelOutputs', []):
        if p.get('type') not in ('LEDPanelMatrix', 'RGBMatrix', 'BBBMatrix') or not p.get('enabled', 0):
            continue
        size = str(p.get('ledPanelsSize', p.get('LEDPanelsSize', '64x32'))).split('x')
        pw, ph = int(p.get('panelWidth', size[0])), int(p.get('panelHeight', size[1]))
        layout = str(p.get('ledPanelsLayout', '1x1')).split('x')
        width, height = pw * int(layout[0]), ph * int(layout[1])
        if p.get('panels'):
            width = max(int(a.get('xOffset', int(a.get('col', 0)) * pw)) +
                        (ph if str(a.get('orientation', 'N')).upper() in ('E', 'W') else pw) for a in p['panels'])
            height = max(int(a.get('yOffset', int(a.get('row', 0)) * ph)) +
                         (pw if str(a.get('orientation', 'N')).upper() in ('E', 'W') else ph) for a in p['panels'])
        result.append(dict(name=p.get('LEDPanelMatrixName') or p.get('description') or 'LED Panels',
                           width=width, height=height, startChannel=p.get('startChannel', 1),
                           channelCount=p.get('channelCount', width * height * 3),
                           panelWidth=pw, panelHeight=ph))
    return result


def playback_busy(status):
    if not isinstance(status, dict) or 'status' not in status:
        return True
    if status.get('bridging') or status.get('current_sequence') or status.get('sequence_filename'):
        return True
    return str(status.get('status')) != '0' or status.get('status_name', 'idle').lower() not in ('idle', '')
