"""Configure ONLY an isolated FPP Docker test instance, before its daemon starts.

Do not run on a controller. The marker belongs to the CI container launcher.
"""
import json
import os
from pathlib import Path
import struct

if os.environ.get('SHELLGLOW_TEST_CONTAINER') != '1' or not Path('/.dockerenv').exists():
    raise SystemExit('This test configures a disposable FPP container only.')

media = Path('/home/fpp/media')
config = media / 'config'
config.mkdir(parents=True, exist_ok=True)
(media / 'sequences').mkdir(exist_ok=True)
(media / 'logs').mkdir(exist_ok=True)
w, h, n = 128, 64, 128 * 64 * 3
# The HTTP Virtual Display renders a layout map, not a matrix model.
# FBMatrix creates its own channel overlay; Virtual Display independently
# observes those real output channels. The stock development image has no
# physical framebuffer backend, so do not claim that HDMI scanout is tested.
(config / 'model-overlays.json').write_text(json.dumps({
    'autoCreate': True,
    # These independent RGB overlays reuse channels one at a time while the sequence is idle.
    'models': [{'Name': f'CI {a}x{b}', 'Type': 'Channel', 'StartChannel': 1,
                'ChannelCount': a*b*3, 'ChannelCountPerNode': 3, 'StringCount': b,
                'StrandsPerString': 1, 'Orientation': 'H', 'StartCorner': 'TL'}
               for a,b in [(64,32),(96,48),(128,32),(256,32)]] +
              [{'Name': 'CI Matrix', 'Type': 'Channel', 'StartChannel': 1,
                'ChannelCount': n, 'ChannelCountPerNode': 3,
                'StringCount': h, 'StrandsPerString': 1,
                'Orientation': 'H', 'StartCorner': 'TL'},
               {'Name': 'CI Framebuffer', 'Type': 'FB', 'Device': 'X11',
                'Width': w, 'Height': h, 'PixelSize': 1}]}))
(config / 'co-other.json').write_text(json.dumps({'channelOutputs': [{
    'enabled': 1, 'type': 'HTTPVirtualDisplay', 'description': 'CI Matrix output',
    'startChannel': 1, 'channelCount': n,
    'port': 32328, 'updateInterval': 25},
    {'enabled': 1, 'type': 'FBMatrix', 'description': 'CI Virtual Matrix',
     'modelName': 'CI Framebuffer', 'startChannel': 1, 'channelCount': n,
     'invert': 0, 'flipHorizontal': 0}]}))
(config / 'virtualdisplaymap').write_text(f'{w},{h}\n' + ''.join(
    f'{x},{h-1-y},{(y*w+x)*3},3,RGB\n' for y in range(h) for x in range(w)))
# Uncompressed FSEQ v1.0: a short solid blue sequence. No real show files.
frames = 160
header = struct.pack('<4sHBBHIIBBHHBBH', b'PSEQ', 28, 0, 1, 28, n, frames,
                     50, 0, 0, 0, 1, 2, 0)
assert len(header) == 28
(media / 'sequences' / 'shellglow-ci-blue.fseq').write_bytes(
    header + bytes((0, 0, 255)) * (w * h * frames))
