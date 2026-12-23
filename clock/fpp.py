"""FPP public controls and its local shared overlay buffer. No core config writes."""
import json
import http.client
import math
import time
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request


class FPP:
    def __init__(self, base='http://127.0.0.1',shm_root=None,now=time.monotonic):
        self.base = base.rstrip('/')
        local=urllib.parse.urlsplit(self.base)
        self.local_output=local.scheme=='http' and local.hostname in ('localhost','127.0.0.1','::1') and local.port in (None,80) and local.path in ('','/')
        self.shm_root=Path(shm_root) if shm_root is not None else (Path('/dev/shm') if self.local_output else None)
        self.output_connection=None;self.output_retry=0
        self.now=now;self.writer=None;self.writer_name='';self.writer_retry=0;self.transport='http';self.transport_note='';self.backpressure=0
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

    def close_frame_writer(self):
        if self.writer is not None:self.writer.close();self.writer=None
        if self.output_connection is not None:self.output_connection.close();self.output_connection=None
        self.writer_name=''

    def http_frame(self,name,data):
        path=self.model_path(name)+'/data?fmt=rgb&autoEnable=true&stopEffect=false'
        # Reuse the documented public API connection when mmap is unavailable.
        # Never connect to fppd's internal HTTP port or bypass FPP's proxy.
        if self.local_output and self.now()>=self.output_retry:
            try:
                if self.output_connection is None:self.output_connection=http.client.HTTPConnection('127.0.0.1',80,timeout=.5)
                self.output_connection.request('PUT',path,body=data,headers={'Content-Type':'application/octet-stream','Accept':'application/json'})
                response=self.output_connection.getresponse();body=response.read(65536)
                if response.status!=200 or not response.isclosed():raise ValueError('FPP frame handoff failed.')
                result=json.loads(body)
                if not isinstance(result,dict) or str(result.get('Status',result.get('status',''))).lower().startswith(('error','fail')):raise ValueError('FPP rejected the RGB frame.')
                self.transport='fpp-http';return True
            except (OSError,http.client.HTTPException,ValueError):
                if self.output_connection is not None:self.output_connection.close();self.output_connection=None
                self.output_retry=self.now()+30
        self.request(path,data,'PUT',True);self.transport='http';return True

    def output_status(self):
        if self.writer is not None and self.writer.valid():self.writer.acknowledge()
        return dict(transport=self.transport,transportNote=self.transport_note,bufferWaits=self.backpressure,
                    bufferPending=bool(self.writer and self.writer.pending))

    def frame_ready(self,activate=False):
        if self.writer is None:return True
        # Preserve autoEnable when an owned model was disabled outside the
        # clock. Otherwise FPP cannot consume an already pending shm frame.
        if activate:self.request(self.model_path(self.writer_name)+'/state',{'State':1},'PUT')
        try:
            ready=self.writer.ready()
            if not ready:self.backpressure+=1
            return ready
        except (OSError,ValueError):
            # frame() reopens a replaced buffer or uses the regular API.
            return True

    def frame(self, name, image):
        if self.writer is not None and (name!=self.writer_name or image.size!=self.writer.size):
            self.close_frame_writer();self.writer_retry=0
        if self.shm_root is not None and self.writer is None and self.now()>=self.writer_retry:
            self.writer_retry=self.now()+30
            try:
                from .frame_output import SharedFrame
                self.request(self.model_path(name)+'/mmap',{},'PUT')
                self.writer=SharedFrame(self.shm_root,name,image.size,self.now);self.writer_name=name
                # Enabling once starts FPP's overlay-output loop. Frame writes
                # after this use only the officially shared overlay buffer.
                self.request(self.model_path(name)+'/state',{'State':1},'PUT')
                self.transport='shared-memory';self.transport_note=''
            except (OSError,ValueError,AttributeError,RuntimeError) as exc:
                self.close_frame_writer();self.transport='http';self.transport_note='Local shared buffer unavailable; using the RGB HTTP API. '+str(exc)[:180]
        data=image.tobytes()
        if self.writer is not None:
            try:
                accepted=self.writer.write(data)
                if not accepted:self.backpressure+=1
                return accepted
            except (OSError,ValueError):
                self.close_frame_writer();self.writer_retry=self.now()+1;self.transport='http';self.transport_note='FPP changed the shared buffer; reconnecting.'
        return self.http_frame(name,data)

    def release(self, name):
        self.close_frame_writer()
        self.request(self.model_path(name) + '/clear')
        self.request(self.model_path(name) + '/state', {'State': 0}, 'PUT')

    def play(self, w):
        from .remote import payload,client
        return client(self,w.get('host','')).request('/api/command',payload(w),'POST')

    def output_config(self, routes):
        """Read only public FPP configuration APIs. Missing optional files are normal."""
        for path in routes:
            try:
                data = self.request(path)
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    raise
                continue
            if isinstance(data, dict) and str(data.get('status', '')).startswith('Invalid file '):
                continue
            if not isinstance(data, dict) or not isinstance(data.get('channelOutputs'), list):
                raise RuntimeError('FPP returned invalid output configuration.')
            return data
        return {'channelOutputs': []}

    def panel_outputs(self):
        return self.output_config(('/api/channel/output/channelOutputsJSON',))

    def virtual_outputs(self):
        return self.output_config(('/api/channel/output/co-other',))

    def discover(self):
        # Runtime overlays, not guessed output names, are the only writable targets.
        models = [m for m in self.models() if isinstance(m, dict) and
                  isinstance(m.get('Name'), str) and m['Name']]
        warnings, panels, virtual = [], [], []
        for label, getter, parser, dest in (
                ('Panel', self.panel_outputs, panel_matrices, panels),
                ('Other Outputs', self.virtual_outputs,
                 lambda data: virtual_matrices(data, models, warnings), virtual)):
            try:
                dest.extend(parser(getter()))
            except (OSError, ValueError, TypeError, RuntimeError) as e:
                warnings.append(label + ' settings could not be read: ' + str(e))
        result = []
        for m in models:
            width, height = geometry(m)
            panel = next((p for p in panels if channel_match(p, m)), None)
            vm = next((v for v in virtual if channel_match(v, m) or
                       (m.get('Type') in ('FB','Sub') and m['Name'] == v.get('framebuffer'))), None)
            kind = ('panel' if panel else 'framebuffer' if m.get('Type') == 'FB' else
                    'virtual' if vm else 'overlay')
            issue = model_issue(m)
            result.append(dict(name=m['Name'], width=width, height=height,
                               active=m.get('isActive', 0), effect=m.get('effectName', ''),
                               panel=panel, virtual=vm, kind=kind,
                               available=not issue, reason=issue))
        for output in panels + virtual:
            matches = [m for m in result if m['available'] and
                       (m['panel'] is output or m['virtual'] is output)]
            output['models'] = [m['name'] for m in matches]
            if not matches:
                warnings.append(output['name'] + ': no compatible runtime overlay. '
                                'Enable automatic overlays or create a matching RGB Pixel Overlay Model in FPP.')
        try:
            sequences = self.request('/api/sequence')
        except Exception:
            sequences = []
        try:
            playlists = self.request('/api/playlists')
            if isinstance(playlists, dict):
                playlists = playlists.get('playlists', [])
            playlists = [p if isinstance(p, str) else p.get('name', '') for p in playlists]
        except Exception:
            playlists = []
        return dict(models=result, panels=panels, virtualMatrices=virtual,
                    sequences=sequences, playlists=playlists, warnings=warnings)


def geometry(m):
    try:
        if 'width' in m and 'height' in m:
            return int(m['width']), int(m['height'])
        if m.get('Type') == 'FB':
            scale = max(1, int(m.get('PixelSize', 1)))
            return int(m['Width']) // scale, int(m['Height']) // scale
        # Fallback for older FPP definitions without runtime dimensions.
        node = int(m.get('ChannelCountPerNode', 3))
        count = int(m.get('ChannelCount', 0)) // max(1, node)
        rows = int(m.get('StringCount', 0)) * max(1, int(m.get('StrandsPerString', 1)))
        if rows > 0 and count > 0 and count % rows == 0:
            dims = (count // rows, rows)
            return dims if str(m.get('Orientation', 'H')).upper() in ('H', 'HORIZONTAL') else dims[::-1]
    except (ValueError, TypeError, KeyError, OverflowError):
        pass
    return 0, 0


def model_issue(m):
    """Same limits in discovery and at runtime (also protects imported layouts)."""
    w, h = geometry(m)
    if not (8 <= w <= 2048 and 8 <= h <= 2048 and w*h <= 262144):
        return 'Requires an 8–2048 px canvas, at most 262144 pixels.'
    try:
        if m.get('Type') != 'FB' and int(m.get('ChannelCountPerNode', 3)) != 3:
            return 'Requires a three-channel RGB overlay.'
    except (ValueError, TypeError):
        return 'Invalid RGB overlay format.'
    return ''


def channel_match(output, model):
    if model.get('Type') == 'FB' or output.get('startChannel') is None:
        return False
    try:
        return (int(output['startChannel']) == int(model['StartChannel']) and
                int(output['channelCount']) == int(model['ChannelCount']) and
                int(output['channelCount']) > 0)
    except (ValueError, TypeError, KeyError):
        return False


def enabled_output(p):
    return isinstance(p, dict) and str(p.get('enabled', 0)).lower() in ('1', 'true')


def dimensions(value):
    w, h = str(value).lower().split('x')
    return int(w), int(h)


def panel_matrices(data):
    result = []
    for p in data.get('channelOutputs', []):
        if not enabled_output(p) or p.get('type') not in ('LEDPanelMatrix', 'RGBMatrix', 'BBBMatrix'):
            continue
        try:
            sw, sh = dimensions(p.get('ledPanelsSize', p.get('LEDPanelsSize', '64x32')))
            pw, ph = int(p.get('panelWidth', sw)), int(p.get('panelHeight', sh))
            cols, rows = dimensions(p.get('ledPanelsLayout', '1x1'))
            width, height = pw * cols, ph * rows
            if p.get('panels'):
                edges = []
                for a in p['panels']:
                    rotated = str(a.get('orientation', 'N')).upper() in ('L','R','E','W')
                    edges.append((int(a.get('xOffset', int(a.get('col', 0))*pw)) + (ph if rotated else pw),
                                  int(a.get('yOffset', int(a.get('row', 0))*ph)) + (pw if rotated else ph)))
                width, height = max(x for x,y in edges), max(y for x,y in edges)
            if min(pw, ph, width, height) < 1:
                continue
            result.append(dict(name=p.get('description') or p.get('LEDPanelMatrixName') or 'LED Panels',
                               width=width, height=height, startChannel=int(p.get('startChannel', 1)),
                               channelCount=int(p.get('channelCount', width * height * 3)),
                               panelWidth=pw, panelHeight=ph))
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
            # A malformed output must not hide other configured/runtime models.
            continue
    return result


def virtual_matrices(data, models, warnings):
    result = []
    for p in data.get('channelOutputs', []):
        if not enabled_output(p) or p.get('type') not in ('FBMatrix', 'X11Matrix', 'VirtualMatrix'):
            continue
        name = p.get('description') or ('X11Matrix' if p.get('type') == 'X11Matrix' else 'VirtualMatrix')
        try:
            framebuffer = str(p.get('modelName') or '')
            if not framebuffer and p.get('device') and p.get('type') != 'X11Matrix':
                framebuffer = 'FB - ' + str(p['device']).removeprefix('/dev/')
            linked = next((m for m in models if m['Name'] == framebuffer and m.get('Type') in ('FB','Sub')), None)
            if linked:
                w, h = geometry(linked)
            else:
                scale = max(1, int(p.get('pixelSize', 1))) if p.get('type') != 'X11Matrix' else 1
                w, h = int(p.get('width', 0)) // scale, int(p.get('height', 0)) // scale
            count = w*h*3 if w > 0 and h > 0 else int(p.get('channelCount', 0))
            result.append(dict(name=name, width=w, height=h,
                               startChannel=int(p['startChannel']) if 'startChannel' in p else None,
                               channelCount=count, framebuffer=framebuffer,
                               type=p['type']))
        except (ValueError, TypeError, KeyError, OverflowError):
            warnings.append(str(name) + ': virtual matrix configuration could not be read.')
    return result


def playback_busy(status):
    if not isinstance(status, dict) or 'status' not in status:
        return True
    if status.get('bridging') or status.get('current_sequence') or status.get('sequence_filename'):
        return True
    return str(status.get('status')) != '0' or status.get('status_name', 'idle').lower() not in ('idle', '')
