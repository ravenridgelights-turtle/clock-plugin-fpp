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
         ('pixel24x32bold', 24, 32, True), ('pixel12x16bold', 12, 16, True), ('pixel7x10bold',7,10,True), ('pixel12x15bold',12,15,True)]


def build_mini(glyphs):
    # All seven strokes fit on a 5 by 9 grid. Use the same alphabet and
    # punctuation as Classic pixel, with one row of padding either side.
    digits = ['abcdef', 'bc', 'abdeg', 'abcdg', 'bcfg', 'acdfg', 'acdefg', 'abc', 'abcdefg', 'abcdfg']
    cells = {}
    for ch, rows in glyphs['pixel'].items():
        blank = '0' * len(rows[0])
        cells[ch] = [blank, *rows, blank]
    mask = (' aaa ', 'f   b', 'f   b', 'f   b', ' ggg ', 'e   c', 'e   c', 'e   c', ' ddd ')
    for ch, active in zip('0123456789-', [*digits, 'g']):
        cells[ch] = [''.join('1' if k in active else '0' for k in row) for row in mask]
    cells[':'] = list('001000100')
    cells['.'] = list('000000001')
    glyphs['miniSeven'] = cells
    glyphs['metrics']['miniSeven'] = dict(w=5, h=9, uppercase=True)


def add_symbols(glyphs):
    """Punctuation for small panels, including game matchups and weather age."""
    rows={
        '"':('101 101 101 000 000 000 000','101 101 000 000 000'),
        '#':('01010 01010 11111 01010 11111 01010 01010','01010 11111 01010 11111 01010'),
        '$':('00100 01111 10100 01110 00101 11110 00100','010 111 110 011 111'),
        '*':('00000 10101 01110 11111 01110 10101 00000','000 101 010 101 000'),
        ';':('00 00 01 00 00 01 10','00 01 00 01 10'),
        '<':('0000 0001 0010 0100 0010 0001 0000','001 010 100 010 001'),
        '>':('0000 1000 0100 0010 0100 1000 0000','100 010 001 010 100'),
        '@':('01110 10001 10111 10101 10111 10000 01111','01110 10001 10111 10000 01110'),
        '[':('111 100 100 100 100 100 111','11 10 10 10 11'),
        '\\':('10000 10000 01000 00100 00010 00001 00001','100 100 010 001 001'),
        ']':('111 001 001 001 001 001 111','11 01 01 01 11'),
        '^':('00100 01010 10001 00000 00000 00000 00000','010 101 000 000 000'),
        chr(96):('10 01 00 00 00 00 00','10 01 00 00 00'),
        '{':('011 010 010 100 010 010 011','011 010 100 010 011'),
        '|':('1 1 1 1 1 1 1','1 1 1 1 1'),
        '}':('110 010 010 001 010 010 110','110 010 001 010 110'),
        '~':('00000 00000 01001 10110 00000 00000 00000','0000 0101 1010 0000 0000'),
    }
    glyphs['compact']['=']='000 111 000 111 000'.split()
    for char,(classic,compact) in rows.items():
        glyphs['pixel'][char]=classic.split()
        glyphs['compact'][char]=compact.split()


def main():
    path = ROOT/'assets/glyphs.json'
    glyphs = json.loads(path.read_text())
    glyphs['metrics'] = dict(pixel=dict(w=5, h=7), compact=dict(w=3, h=5))
    add_symbols(glyphs)
    for name, h, w in [('pixel',7,5), ('compact',5,3)]:
        glyphs[name]['·'] = [''.join('1' if y==h//2 and x==w//2 else '0' for x in range(w)) for y in range(h)]
    for key, width, height, bold in FACES:
        if key in ('bold', 'pixel8x8'):
            # Tiny TTF rasters collapse counters and diagonals. Start with the
            # deliberately drawn LED alphabet, including letters and numbers.
            glyphs[key] = {}
            for char, rows in glyphs['pixel'].items():
                raw = Image.new('1', (len(rows[0]), len(rows)))
                for y, row in enumerate(rows):
                    for x, bit in enumerate(row):
                        if bit == '1': raw.putpixel((x,y), 1)
                gw = max(1, round(raw.width*width/5))
                raw = raw.resize((gw,height), Image.Resampling.NEAREST)
                glyphs[key][char] = [''.join('1' if raw.getpixel((x,y)) else '0' for x in range(gw)) for y in range(height)]
            glyphs['metrics'][key] = dict(w=width,h=height,cap=height,uppercase=True,family='block')
            for dash in ('–','—'): glyphs[key][dash]=glyphs[key]['-']
            continue
        filename = FONT_DIR/('DejaVuSansMono-Bold.ttf' if bold else 'DejaVuSansMono.ttf')
        size = height
        while True:
            font = ImageFont.truetype(str(filename), size)
            box = font.getbbox('H')
            if box[3]-box[1] >= height:
                break
            size += 1
        glyphs[key] = {}
        top = -box[1]
        cap_top=box[1]
        line_height = height+max(1,height//3)
        bottoms = {}
        for char in ''.join(chr(n) for n in range(32, 127))+'°·–—':
            im = Image.new('L', (max(width*2,size*2),line_height))
            draw = ImageDraw.Draw(im)
            # The degree symbol can extend a row above capital H. Keep the
            # complete ring rather than clipping its top on larger faces.
            y=top+max(0,cap_top-font.getbbox(char)[1]) if char=='°' else top
            draw.text((size//2,y), char, font=font, fill=255)
            if char=='|':
                im=Image.new('L',(max(1,round(height/12)),line_height))
                ImageDraw.Draw(im).rectangle((0,0,im.width-1,height-1),fill=255)
            im = im.point(lambda value:255 if value>=110 else 0)
            box = im.getbbox()
            if box:
                im = im.crop((box[0],0,box[2],line_height))
                if im.width>width: im=im.resize((width,line_height),Image.Resampling.NEAREST)
                bottoms[char]=box[3]
            else:
                im=Image.new('L',(max(2,round(height/3)),line_height))
            glyphs[key][char] = [''.join('1' if im.getpixel((x,y)) else '0' for x in range(im.width)) for y in range(line_height)]
        glyphs['metrics'][key] = dict(w=width,h=line_height,cap=height,bottoms=bottoms,family='bold' if bold else 'regular')
    # Hand-set clock digits keep counters open at the smallest bold size.
    letters = {
        'A':'0011100/0111110/1100011/1100011/1111111/1111111/1100011/1100011/1100011',
        'B':'1111110/1100011/1100011/1100011/1111110/1100011/1100011/1100011/1111110',
        'C':'0111110/1100011/1100000/1100000/1100000/1100000/1100000/1100011/0111110',
        'D':'1111100/1100110/1100011/1100011/1100011/1100011/1100011/1100110/1111100',
        'E':'1111111/1100000/1100000/1100000/1111110/1100000/1100000/1100000/1111111',
        'F':'1111111/1100000/1100000/1100000/1111110/1100000/1100000/1100000/1100000',
        'G':'0111110/1100011/1100000/1100000/1101111/1100011/1100011/1100011/0111110',
        'H':'1100011/1100011/1100011/1100011/1111111/1100011/1100011/1100011/1100011',
        'I':'1111111/0011100/0011100/0011100/0011100/0011100/0011100/0011100/1111111',
        'J':'0011111/0000011/0000011/0000011/0000011/0000011/1100011/1100011/0111110',
        'K':'1100011/1100110/1101100/1111000/1110000/1111000/1101100/1100110/1100011',
        'L':'1100000/1100000/1100000/1100000/1100000/1100000/1100000/1100000/1111111',
        'M':'1100011/1110111/1111111/1101011/1100011/1100011/1100011/1100011/1100011',
        'N':'1100011/1110011/1110011/1111011/1101111/1101111/1100111/1100111/1100011',
        'O':'0111110/1100011/1100011/1100011/1100011/1100011/1100011/1100011/0111110',
        'P':'1111110/1100011/1100011/1100011/1111110/1100000/1100000/1100000/1100000',
        'Q':'0111110/1100011/1100011/1100011/1100011/1101011/1100111/1100110/0111011',
        'R':'1111110/1100011/1100011/1100011/1111110/1101100/1100110/1100011/1100011',
        'S':'0111111/1100000/1100000/1100000/0111110/0000011/0000011/0000011/1111110',
        'T':'1111111/0011100/0011100/0011100/0011100/0011100/0011100/0011100/0011100',
        'U':'1100011/1100011/1100011/1100011/1100011/1100011/1100011/1100011/0111110',
        'V':'1100011/1100011/1100011/1100011/1100011/1100011/0110110/0110110/0011100',
        'W':'1100011/1100011/1100011/1100011/1100011/1101011/1111111/1110111/1100011',
        'X':'1100011/1100011/0110110/0011100/0011100/0011100/0110110/1100011/1100011',
        'Y':'1100011/1100011/0110110/0011100/0011100/0011100/0011100/0011100/0011100',
        'Z':'1111111/0000011/0000110/0001100/0011000/0110000/1100000/1100000/1111111',
    }
    glyphs['bold'].update({key:rows.split('/') for key,rows in letters.items()})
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
    build_mini(glyphs)
    path.write_text(json.dumps(glyphs, separators=(',', ':'))+'\n')


if __name__ == '__main__':
    main()
