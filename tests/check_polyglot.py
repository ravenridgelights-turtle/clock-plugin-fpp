"""Optional, run with python3 tests/check_polyglot.py /path/to/GFSPolyglot.otf."""
import hashlib
import sys
from pathlib import Path

from PIL import ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from clock.fonts import usable
from clock.config import default_config, validate, widget
from clock.render import render


def check(path):
    for size in (8, 12, 16, 24, 44, 72):
        face = ImageFont.truetype(str(path), size)
        assert face.getname()[0] == 'GFS Complutum'
        assert face.getmask('ΑΒΓΔ:').getbbox()
        assert not face.getmask('0123456789').getbbox()
        assert not face.getmask('WELCOME').getbbox()
        assert not usable(face), size
    key = 'os_' + hashlib.sha256(b'opentype/complutum/GFSPolyglot.otf').hexdigest()[:12]
    w = widget('text', 0, 0, 128, 32, text='WELCOME', font=key,
               fontFamily='GFS Complutum', fontStyle='regular')
    cfg = validate(dict(default_config(), widgets=[w]))
    for _ in range(2):
        saved = cfg['widgets'][0]
        assert saved['font'] == 'sans' and saved['fontMissing'] == key
        assert saved['fontFamily'] == 'GFS Complutum' and render(cfg).getbbox()
        cfg = validate(cfg)
    print('PASS: blank Latin detected at all six sizes, readable fallback survives two loads')


if __name__ == '__main__':
    check(Path(sys.argv[1]))
