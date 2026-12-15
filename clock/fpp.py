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
        # This is the same published route Apache proxies to fppd. Reuse a
        # loopback connection when shm permissions/format prevent mapping;
        # never probe another host or use it for scoring commands.
        if self.local_output and self.now()>=self.output_retry:
            try:
                if self.output_connection is None:self.output_connection=http.client.HTTPConnection('127.0.0.1',32322,timeout=.5)
                self.output_connection.request('PUT',path[len('/api'):],body=data,headers={'Content-Type':'application/octet-stream','Accept':'application/json'})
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
