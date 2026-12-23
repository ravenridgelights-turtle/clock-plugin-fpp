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
# The X11 output does not auto-create overlay definitions. Supply an exact
# channel-range match, just as an FPP user would in Pixel Overlay Models.
(config / 'model-overlays.json').write_text(json.dumps({
    'autoCreate': True,
    'models': [{'Name': 'CI Matrix', 'Type': 'Channel', 'StartChannel': 1,
                'ChannelCount': n, 'ChannelCountPerNode': 3,
                'StringCount': h, 'StrandsPerString': 1,
                'Orientation': 'H', 'StartCorner': 'TL'}]}))
(config / 'co-other.json').write_text(json.dumps({'channelOutputs': [{
    'enabled': 1, 'type': 'X11Matrix', 'description': 'CI Matrix output',
    'title': 'ShellGlow CI Matrix', 'startChannel': 1, 'channelCount': n,
    'width': w, 'height': h, 'scale': 2}]}))
# Uncompressed FSEQ v1.0: a short solid blue sequence. No real show files.
frames = 160
header = struct.pack('<4sHBBHIIBBHHBBH', b'PSEQ', 28, 0, 1, 28, n, frames,
                     50, 0, 0, 0, 1, 2, 0)
assert len(header) == 28
(media / 'sequences' / 'shellglow-ci-blue.fseq').write_bytes(
    header + bytes((0, 0, 255)) * (w * h * frames))
