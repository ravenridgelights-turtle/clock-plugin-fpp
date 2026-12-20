"""Development-only: rasterize the pinned open Noto font into small offline sheets.

Requires Pillow with RAQM and fontTools on the build host, never on FPP.
Pass --source-dir with NotoColorEmoji.ttf, emoji-test.txt, LICENSE (Noto OFL)
and UNICODE_LICENSE.txt. See the metadata's pinned source URLs and hashes.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, features
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
NOTO_COMMIT = '99701e07d3d1fe1bdbcdb14964547f0fd592966f'
CELL, COLUMNS, ROWS = 32, 16, 16


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source-dir', type=Path, required=True)
    args = parser.parse_args()
    source = args.source_dir
    if not features.check('raqm'):
        raise SystemExit('The build host needs Pillow with RAQM for joined emoji.')
    font_path = source/'NotoColorEmoji.ttf'
    font = ImageFont.truetype(str(font_path), 109)
    cmap = TTFont(font_path).getBestCmap()
    reference_width = font.getlength('😀')
    entries, seen = [], set()
    for line in (source/'emoji-test.txt').read_text().splitlines():
        match = re.match(r'^([0-9A-F ]+)\s*;\s*(fully-qualified|component)\s*#\s*\S+\s+E[0-9.]+\s+(.+)$', line)
        if not match:
            continue
        codepoints = [int(c, 16) for c in match[1].split()]
        key = '-'.join(f'{c:x}' for c in codepoints if c not in (0xfe0e, 0xfe0f))
        if key in seen:
            continue
        seen.add(key)
        visible = [c for c in codepoints if c not in (0xfe0e, 0xfe0f, 0x200d) and not 0xe0020 <= c <= 0xe007f]
        if any(c not in cmap for c in visible):
            continue
        text = ''.join(chr(c) for c in codepoints)
        # Unsupported joined sequences expand to multiple glyphs. Omit them
        # rather than squeezing several unrelated pictures into one cell.
        if font.getlength(text) > reference_width*1.5:
            continue
        box = font.getbbox(text)
        im = Image.new('RGBA', (max(1, box[2]-box[0]), max(1, box[3]-box[1])))
        ImageDraw.Draw(im).text((-box[0], -box[1]), text, font=font, embedded_color=True)
        bounds = im.getbbox()
        if not bounds:
            continue
        im = im.crop(bounds)
        im.thumbnail((CELL-2, CELL-2), Image.Resampling.LANCZOS)
        sprite = Image.new('RGBA', (CELL, CELL))
        sprite.alpha_composite(im, ((CELL-im.width)//2, (CELL-im.height)//2))
        entries.append((key, match[3], sprite))
    output = ROOT/'assets/emoji'
    output.mkdir(parents=True, exist_ok=True)
    meta = dict(version=1, unicodeVersion='17.0', cell=CELL, columns=COLUMNS,
                source=dict(font=f'https://github.com/googlefonts/noto-emoji/blob/{NOTO_COMMIT}/2D/fonts/NotoColorEmoji.ttf',
                            fontSha256=digest(font_path), data='https://www.unicode.org/Public/17.0.0/emoji/emoji-test.txt',
                            dataSha256=digest(source/'emoji-test.txt')),
                sheets=[], glyphs={})
    per_sheet = COLUMNS*ROWS
    for start in range(0, len(entries), per_sheet):
        number = len(meta['sheets'])
        sheet = Image.new('RGBA', (CELL*COLUMNS, CELL*ROWS))
        for index, (key, name, sprite) in enumerate(entries[start:start+per_sheet]):
            x, y = (index%COLUMNS)*CELL, (index//COLUMNS)*CELL
            sheet.alpha_composite(sprite, (x,y))
            meta['glyphs'][key] = [number, index, name]
        file = f'emoji-{number:02}.png'
        sheet.save(output/file, optimize=True)
        meta['sheets'].append(dict(file=file, sha256=digest(output/file)))
    meta['count'] = len(meta['glyphs'])
    (output/'index.json').write_text(json.dumps(meta, ensure_ascii=True, separators=(',', ':'))+'\n')
    (output/'NOTO_LICENSE.txt').write_bytes((source/'LICENSE').read_bytes())
    (output/'UNICODE_LICENSE.txt').write_bytes((source/'UNICODE_LICENSE.txt').read_bytes())
    (output/'NOTICE.md').write_text('''# Offline emoji artwork

Rasterized from Google's Noto Color Emoji font under SIL OFL 1.1.
See NOTO_LICENSE.txt for the license and index.json for the font source. Emoji sequence/name metadata is
from Unicode Emoji 17.0; see UNICODE_LICENSE.txt. index.json records the pinned
font commit, source URLs and SHA-256 hashes. The original font is not shipped.

The build host generated these 32-pixel images. FPP only reads the small local
image sheets it needs; it never downloads emoji or runs font shaping/conversion.
The artwork differs from Microsoft's proprietary Windows emoji artwork.
''')
    print(f'{len(entries)} emoji in {len(meta["sheets"])} sheets; {sum(p.stat().st_size for p in output.iterdir())} bytes')
    for key in ('2603','26c4','1f384','1f332'):
        assert key in meta['glyphs'], f'Required holiday emoji missing: {key}'


if __name__ == '__main__': main()
