"""Installed outline fonts, stable IDs and a small family/style chooser."""
import hashlib
import re
import math
import string
from pathlib import Path
from PIL import ImageFont

ROOTS=(Path('/usr/share/fonts'),Path('/usr/local/share/fonts'))
LEGACY={
 'sans':('DejaVu Sans','regular','DejaVuSans.ttf'),'sansBold':('DejaVu Sans','bold','DejaVuSans-Bold.ttf'),
 'sansItalic':('DejaVu Sans','italic','DejaVuSans-Oblique.ttf'),'sansBoldItalic':('DejaVu Sans','boldItalic','DejaVuSans-BoldOblique.ttf'),
 'mono':('DejaVu Sans Mono','regular','DejaVuSansMono.ttf'),'monoBold':('DejaVu Sans Mono','bold','DejaVuSansMono-Bold.ttf'),
 'monoItalic':('DejaVu Sans Mono','italic','DejaVuSansMono-Oblique.ttf'),'monoBoldItalic':('DejaVu Sans Mono','boldItalic','DejaVuSansMono-BoldOblique.ttf'),
 'serif':('DejaVu Serif','regular','DejaVuSerif.ttf'),'serifBold':('DejaVu Serif','bold','DejaVuSerif-Bold.ttf'),
 'serifItalic':('DejaVu Serif','italic','DejaVuSerif-Italic.ttf'),'serifBoldItalic':('DejaVu Serif','boldItalic','DejaVuSerif-BoldItalic.ttf')}
BUILTINS=[('pixel','Classic pixel · 5 × 7'),('compact','Compact pixel · 3 × 5'),('bold','Bold pixel'),('dots','Dot matrix'),('sevenSolid','Seven segment · joined'),('seven','Seven segment · beveled')]
PIXELS=('pixel8x8','pixel8x12','pixel8x16','pixel10x16','pixel12x20','pixel16x24','pixel16x24bold','pixel24x32','pixel24x32bold','pixel7x10bold','pixel12x15bold')
def usable(font):
    """Probe a general-purpose face before it enters either renderer.

    A successful FT_Open_Face and a non-empty bbox for H are insufficient.
    Check dimensions before asking FreeType to allocate a bitmap.
    """
    try:
        size = font.size
        if not all(0 <= n <= 3*size for n in font.getmetrics()):
            return False

        def signature(ch):
            box = font.getbbox(ch, anchor='ls')
            advance = font.getlength(ch)
            if (not math.isfinite(advance) or not 0 <= advance <= 3*size
                    or any(abs(n) > 3*size for n in box)):
                raise ValueError('Unsafe font metrics')
            mask = font.getmask(ch)
            return advance, mask.size, bytes(mask) if mask.getbbox() else b''

        missing = signature(chr(0x10ffff))
        for ch in "HAWIMQgjypaZb" + string.digits + ".,:;!?-+/%()":
            glyph = signature(ch)
            if not glyph[0] or not glyph[2] or glyph == missing:
                return False
        return True
    except (ValueError, OSError, TypeError, OverflowError, RuntimeError):
        return False


FONT_FILES={};FAMILIES={};_seen=set()
for key,(family,style,file) in LEGACY.items():
 path=ROOTS[0]/'truetype/dejavu'/file
 regular={'DejaVu Sans':'sans','DejaVu Sans Mono':'mono','DejaVu Serif':'serif'}[family]
 fallback=ROOTS[0]/'truetype/dejavu'/LEGACY[regular][2]
 FONT_FILES[key]=str(path if path.is_file() else fallback)
 if path.is_file():FAMILIES.setdefault(family,dict(id=regular,name=family,source='Installed OS font',styles={}))['styles'][style]=key;_seen.add(str(path))
for root in ROOTS:
 for path in sorted(root.rglob('*')) if root.exists() else []:
  if len(FONT_FILES)>=108:break
  if path.suffix.lower() not in ('.ttf','.otf') or str(path) in _seen:continue
  try:
   if not path.resolve().is_relative_to(root.resolve()) or path.stat().st_size>8*1024*1024:continue
   font=ImageFont.truetype(str(path),24);family,style=font.getname()
   style=re.sub('[^a-z]','',style.lower());style={'regular':'regular','normal':'regular','book':'regular','roman':'regular','bold':'bold','italic':'italic','oblique':'italic','bolditalic':'boldItalic','boldoblique':'boldItalic'}.get(style)
   if family in ('D050000L','Standard Symbols PS','Symbol','Wingdings') or not style or len(FAMILIES)>=32 and family not in FAMILIES or not usable(font):continue
   key='os_'+hashlib.sha256(str(path.relative_to(root)).encode()).hexdigest()[:12]
   entry=FAMILIES.setdefault(family,dict(id=key,name=family[:100],source='Installed OS font',styles={}))
   if style in entry['styles']:continue
   FONT_FILES[key]=str(path);entry['styles'][style]=key
  except (OSError,ValueError):continue
FONTS={key for key,_ in BUILTINS} | set(PIXELS) | {'miniSeven'} | set(FONT_FILES)
FONT_FILES.update({key+'Crisp':value for key,value in list(FONT_FILES.items())})


def catalog():
 built=[dict(id=key,name=name,source='Built-in pixel font',styles={'regular':key}) for key,name in BUILTINS if key!='seven']
 built[0]['styles'].update({key:key for key in PIXELS if 'bold' not in key})
 built[2]['styles'].update({key:key for key in PIXELS if 'bold' in key})
 built[-1]['styles'].update(beveled='seven',mini='miniSeven')
 installed=[]
 for family in list(FAMILIES.values()):
  revisions={}
  for name in family['styles'].values():
   try:
    stamp=Path(FONT_FILES[name]).stat()
    revisions[name]=f'{stamp.st_size:x}-{stamp.st_mtime_ns:x}'
   except OSError:pass
  installed.append(dict(family,revisions=revisions))
 return built+installed


def normalize(key,family='',style='regular'):
 if isinstance(key,str) and key in FONTS:return key
 if isinstance(key,str) and re.fullmatch(r'os_[a-f0-9]{12}',key):
  entry=next((f for f in FAMILIES.values() if f['id']==family or f['name']==family),None)
  return entry['styles'].get(style if isinstance(style,str) else 'regular',entry['styles'].get('regular',next(iter(entry['styles'].values())))) if entry else 'sans'
 raise ValueError('Choose an installed font or a built-in pixel font.')


def file_for(key):
 path=Path(FONT_FILES.get(key,''))
 if not key or key not in FONT_FILES or key.endswith('Crisp') or not path.is_file():raise ValueError('Font file is unavailable.')
 return str(path.resolve())

FACE_INFO = {key:(family['name'],style) for family in FAMILIES.values()
             for style,key in family['styles'].items()}


def remember_face(raw, output, key='font'):
    """Keep the requested face across saves on a machine missing that face."""
    original = raw.get(key+'Missing', raw.get(key))
    if not isinstance(original, str) or not re.fullmatch(r'os_[a-f0-9]{12}',original):
        original = raw.get(key)
    if not isinstance(original,str):return
    family, style = FACE_INFO.get(original, (str(raw.get(key+'Family',''))[:100], str(raw.get(key+'Style','regular'))[:24]))
    if original in FACE_INFO or isinstance(original,str) and original.startswith('os_'):
        output[key] = normalize(original, family, style)
        output[key+'Family'],output[key+'Style'] = family,style
        if original != output[key]:
            output[key+'Missing'] = original
