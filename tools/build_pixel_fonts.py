"""Build bundled monochrome pixel cells from Debian's local DejaVu Mono.

Development tool only; never runs on the FPP player. The output is shared by
Pillow and the browser, so pixel font metrics and glyphs match exactly.
See assets/PIXEL_FONT_LICENSE.txt for the source font license.
"""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT_DIR = Path('/usr/share/fonts/truetype/dejavu')
FACES = [('bold', 7, 9, True), ('pixel8x8', 8, 8, False), ('pixel8x12', 8, 12, False),
         ('pixel8x16', 8, 16, False), ('pixel10x16', 10, 16, False),
         ('pixel12x20', 12, 20, False), ('pixel16x24', 16, 24, False),
         ('pixel16x24bold', 16, 24, True), ('pixel24x32', 24, 32, False),
         ('pixel24x32bold', 24, 32, True)]


def main():
    path = ROOT/'assets/glyphs.json'
    glyphs = json.loads(path.read_text())
    glyphs['metrics'] = dict(pixel=dict(w=5, h=7), compact=dict(w=3, h=5))
    for name, h, w in [('pixel',7,5), ('compact',5,3)]:
        glyphs[name]['·'] = [''.join('1' if y==h//2 and x==w//2 else '0' for x in range(w)) for y in range(h)]
    for key, width, height, bold in FACES:
        filename = FONT_DIR/('DejaVuSansMono-Bold.ttf' if bold else 'DejaVuSansMono.ttf')
        size = height*2
        while size > 1:
            font = ImageFont.truetype(str(filename), size)
            box = font.getbbox('Agj|É°')
            if box[3]-box[1] <= height and font.getlength('M') <= width-1:
                break
            size -= 1
        glyphs[key] = {}
        top = (height-(box[3]-box[1]))//2-box[1]
        for char in ''.join(chr(n) for n in range(32, 127))+'°·–—':
            im = Image.new('L', (width, height))
            draw = ImageDraw.Draw(im)
            draw.text(((width-font.getlength(char))//2, top), char, font=font, fill=255)
            glyphs[key][char] = [''.join('1' if im.getpixel((x, y)) >= 110 else '0' for x in range(width)) for y in range(height)]
        glyphs['metrics'][key] = dict(w=width, h=height)
    # Hand-set clock digits keep counters open at the smallest bold size.
    digits = {
        '0': ['0111110','1100011','1100011','1100011','1100011','1100011','1100011','1100011','0111110'],
        '1': ['0011000','0111000','1111000','0011000','0011000','0011000','0011000','0011000','1111110'],
        '2': ['0111110','1100011','0000011','0000110','0001100','0011000','0110000','1100000','1111111'],
        '3': ['0111110','1100011','0000011','0000011','0011110','0000011','0000011','1100011','0111110'],
        '4': ['0001110','0011110','0110110','1100110','1100110','1111111','0000110','0000110','0000110'],
        '5': ['1111111','1100000','1100000','1111110','0000011','0000011','0000011','1100011','0111110'],
        '6': ['0011110','0110000','1100000','1100000','1111110','1100011','1100011','1100011','0111110'],
        '7': ['1111111','0000011','0000110','0001100','0011000','0011000','0011000','0011000','0011000'],
        '8': ['0111110','1100011','1100011','1100011','0111110','1100011','1100011','1100011','0111110'],
        '9': ['0111110','1100011','1100011','1100011','0111111','0000011','0000011','0000110','0111100'],
        ':': ['000','000','110','110','000','110','110','000','000']}
    glyphs['bold'].update(digits)
    sys.path.insert(0, str(ROOT))
    from clock.render import SEGMENTS
    solid = dict(a=(1,0,8,2), b=(7,1,9,8), c=(7,9,9,16), d=(1,15,8,17), e=(0,9,2,16), f=(0,1,2,8), g=(1,7,8,10))
    for name in ('segments', 'solidSegments'):
        glyphs[name] = {}
        for key in SEGMENTS:
            mask = Image.new('1', (10,18))
            draw = ImageDraw.Draw(mask)
            if name == 'segments': draw.polygon(SEGMENTS[key], fill=1)
            else: draw.rectangle(solid[key], fill=1)
            glyphs[name][key] = [''.join('1' if mask.getpixel((x,y)) else '0' for x in range(10)) for y in range(18)]
    path.write_text(json.dumps(glyphs, separators=(',', ':'))+'\n')


if __name__ == '__main__':
    main()
