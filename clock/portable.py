"""Export exact unmodified copies of reviewed DejaVu faces only."""
import base64
import hashlib
from pathlib import Path
from .fonts import FONT_FILES, LEGACY

# Debian DejaVu 2.37. Do not grant permission based on a name or metadata.
APPROVED = {
    "sans": "57f73e11f51999432bf7ab22ce55b6f945d5eca1bf824404cfa9ec2e3718c84e",
    "sansBold": "a4c5bc453ca281d90ea079e596da7ae0dfeb5777497c29ec254e76d97ff6f890",
    "sansItalic": "e2f09289f4276309a36b9a93e5a0ac64957ef3eb7158151b243d41f667151ee4",
    "sansBoldItalic": "c35383d5e56add5cc9cdc9f4e4a899f9e540f7c7e49f1901074c2d03af194eff",
    "mono": "54bf827eb99404e8f430c330ad30f063334f637eba0109b6a18d4f566a8e9dd8",
    "monoBold": "0d3c03d1b667192f91223660a3163325cf83132662fe4d9f7d6e596bf7a995c2",
    "monoItalic": "710323dd803666c37988df68e736c233d96efdf5c770c8ee28f4c4f4b84fb32d",
    "monoBoldItalic": "2084995adab143b149258f5944b7f863804796b753014526bd7f7915b1b20770",
    "serif": "8cb29f7db250ebb2551a6ce2c1e0bfd5a0eb520e9e233370db0493e82e1f36f7",
    "serifBold": "aac3f559445d23f0f567a243f91f3f6ad6cb4b5cafa1521a3479fffe0637f0bd",
    "serifItalic": "d843bf414381dd64b89e6c7c954075657b74168521f02b30e11d308558eda1d2",
    "serifBoldItalic": "ed336a3d81f5a2d6a3d12c16dda400b28ba7304792254fc9e96c0d6835fbeab2"
}
NOTICE = Path(__file__).resolve().parents[1]/'assets'/'PIXEL_FONT_LICENSE.txt'


def export_face(key, offset):
    if not isinstance(key, str) or key not in APPROVED or type(offset) != int or offset < 0:
        raise ValueError('Unsupported backup font.')
    path = Path(FONT_FILES[key])
    try:
        if path.name != LEGACY[key][2] or path.is_symlink() or path.stat().st_size > 1048576:
            return None
        data = path.read_bytes()
    except OSError:
        return None
    if hashlib.sha256(data).hexdigest() != APPROVED[key]:
        return None
    if offset >= len(data):
        raise ValueError('Invalid font backup range.')
    block = data[offset:offset+196608]
    return dict(name=path.name, size=len(data), data=base64.b64encode(block).decode(),
                notice=NOTICE.read_text() if offset == 0 else '')
