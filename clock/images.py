"""Small, normalized local PNG assets; no remote images or user supplied paths."""
import base64
import binascii
import hashlib
import io
import os
import re
import threading
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError
from .config import atomic_json, image_id, read_json, scene_widgets

MAX_PIXELS = 65536
MAX_BYTES = 350000
MAX_IMAGES = 24


class Images:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.index = read_json(self.root/'index.json', {})

    def list(self):
        with self.lock:
            return [dict(id=k, **v) for k, v in self.index.items() if (self.root/(k+'.png')).is_file()]

    def upload(self, encoded, name='Image'):
        if not isinstance(encoded, str) or len(encoded) > 470000:
            raise ValueError('Image is too large. Resize it in the editor before uploading.')
        try:
            raw = base64.b64decode(encoded, validate=True)
            if len(raw) > MAX_BYTES:
                raise ValueError('Image must be smaller than 350 KB.')
            with Image.open(io.BytesIO(raw)) as source:
                if source.format not in ('PNG', 'JPEG', 'WEBP'):
                    raise ValueError('Choose a PNG, JPEG or WebP image.')
                if source.width * source.height > MAX_PIXELS or max(source.size) > 1024:
                    raise ValueError('Image is too large. Use the editor uploader to resize it first.')
                # EXIF is applied, then discarded with all other uploaded metadata.
                im = ImageOps.exif_transpose(source).convert('RGBA')
                stream = io.BytesIO()
                im.save(stream, 'PNG')
                png = stream.getvalue()
        except (binascii.Error, UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
            raise ValueError('Could not read that image.') from exc
        ident = hashlib.sha256(png).hexdigest()[:32]
        with self.lock:
            if ident not in self.index and len(self.index) >= MAX_IMAGES:
                raise ValueError('The image library is full (24 images). Remove an unused image first.')
            path = self.root/(ident+'.png')
            if not path.exists():
                temp = self.root/(ident+'.tmp')
                try:
                    temp.write_bytes(png)
                    os.chmod(temp, 0o660)
                    os.replace(temp, path)
                finally:
                    temp.unlink(missing_ok=True)
            label = re.sub(r'[\x00-\x1f]', '', str(name))[:80] or 'Image'
            self.index[ident] = dict(name=label, width=im.width, height=im.height)
            atomic_json(self.root/'index.json', self.index)
            return dict(id=ident, **self.index[ident])

    def export(self, ident):
        image_id(ident)
        with self.lock:
            if ident not in self.index:
                raise ValueError('Image not found.')
            return dict(**self.index[ident], id=ident,
                        data=base64.b64encode((self.root/(ident+'.png')).read_bytes()).decode())

    def remove(self, ident, config):
        image_id(ident)
        if config.get('backgroundImage') == ident or any(s.get('backgroundImage')==ident for s in config.get('scenes',[])) or any(w.get('image') == ident for w in scene_widgets(config)):
            raise ValueError('That image is used in the saved layout. Remove it from the layout and save first.')
        with self.lock:
            self.index.pop(ident, None)
            atomic_json(self.root/'index.json', self.index)
            (self.root/(ident+'.png')).unlink(missing_ok=True)
            self.fitted.cache_clear()

    @lru_cache(maxsize=16)
    def fitted(self, ident, width, height, fit='contain', opacity=100):
        image_id(ident)
        if not ident:
            return None
        try:
            with Image.open(self.root/(ident+'.png')) as source:
                if source.width*source.height > MAX_PIXELS:
                    return None
                im = source.convert('RGBA')
            if fit == 'stretch':
                im = im.resize((width, height), Image.Resampling.LANCZOS)
            elif fit == 'cover':
                im = ImageOps.fit(im, (width, height), Image.Resampling.LANCZOS)
            else:
                im.thumbnail((width, height), Image.Resampling.LANCZOS)
                tile = Image.new('RGBA', (width, height))
                tile.alpha_composite(im, ((width-im.width)//2, (height-im.height)//2))
                im = tile
            if opacity < 100:
                im.putalpha(im.getchannel('A').point([round(i*opacity/100) for i in range(256)]))
            return im
        except (OSError, ValueError):
            return None
