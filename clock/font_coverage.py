"""Compact Unicode coverage for installed single-face OpenType fonts.

Read only the cmap table, once per selected file. Unsupported or malformed maps
leave coverage unknown. FreeType still owns glyph shaping and rasterization.
See https://learn.microsoft.com/en-us/typography/opentype/spec/cmap
"""
from bisect import bisect_right
from functools import lru_cache
from struct import unpack_from, error as StructError

from .fonts import FONT_FILES


def _read_table(path):
    with open(path,'rb') as source:
        count=unpack_from('>H',source.read(12),4)[0]
        for _ in range(min(count,256)):
            tag,_,offset,length=unpack_from('>4sIII',source.read(16))
            if tag==b'cmap' and 4<=length<=512*1024:
                source.seek(offset)
                data=source.read(length)
                if len(data)==length:return data
                break
    raise ValueError('Missing character map')


def _unicode_table(data):
    options=[]
    for i in range(min(64,unpack_from('>H',data,2)[0])):
        platform,encoding,start=unpack_from('>HHI',data,4+8*i)
        if platform!=0 and (platform!=3 or encoding not in (1,10)):continue
        fmt=unpack_from('>H',data,start)[0]
        if fmt in (4,12):options.append((fmt,platform==3,start))
    fmt,_,start=max(options)
    length=unpack_from('>I' if fmt==12 else '>H',data,start+(4 if fmt==12 else 2))[0]
    if not length or start+length>len(data):raise ValueError('Truncated character map')
    return fmt,memoryview(data)[start:start+length]


def _segments(fmt,table):
    last=-1
    if fmt==12:
        count=unpack_from('>I',table,12)[0]
        if count>8192:raise ValueError('Too many Unicode ranges')
        for i in range(count):
            first,end,glyph=unpack_from('>III',table,16+12*i)
            if first<=last or first>end or end>0x10ffff:raise ValueError('Invalid range')
            last=end
            yield first+(glyph==0),end
        return
    def word(pos):return unpack_from('>H',table,pos)[0]
    count=word(6)//2
    if count>8192 or 16+8*count>len(table):raise ValueError('Invalid segment count')
    for i in range(count):
        pos=16+2*i
        first,end=word(pos+2*count),word(pos-2)
        if first<=last or first>end:raise ValueError('Overlapping ranges')
        last=end
        delta=word(pos+4*count)
        pos+=6*count
        offset=word(pos)
        if not offset:
            # Glyph index 0 denotes a missing character, even within a range.
            missing=(-delta)&65535
            if first<=missing<=end:
                yield first,missing-1
                first=missing+1
            yield first,end
        else:
            run=first
            for cp in range(first,end+1):
                glyph=word(pos+offset+2*(cp-first))
                if not glyph or (glyph+delta)&65535==0:
                    yield run,cp-1
                    run=cp+1
            yield run,end


@lru_cache(maxsize=48)
def boundaries(name):
    """Alternating included and excluded codepoints for binary search."""
    try:
        result=[]
        for first,end in _segments(*_unicode_table(_read_table(FONT_FILES[name]))):
            if first>end:continue
            if result and first==result[-1]:result[-1]=end+1
            else:result.extend((first,end+1))
            if len(result)>4096:return ()
        return tuple(result)
    except (OSError,KeyError,ValueError,StructError,OverflowError):
        return ()


def header(name):
    # Gap lengths keep even DejaVu Sans within a small response header.
    points=boundaries(name)
    text='.'.join(format(n-prev,'x') for n,prev in zip(points,(0,)+points))
    return text if len(text)<=3500 else ''


def covers(points,char):
    return not points or bool(bisect_right(points,ord(char))%2)


@lru_cache(maxsize=128)
def safe_text(text,font):
    """Keep an intact run for kerning. Try the installed baseline face before ?."""
    name=font.lstrip('@').removesuffix('Crisp')
    if name not in FONT_FILES:return text,font
    # All admitted OS faces must pass the printable ASCII probe.
    if text.isascii() and text.isprintable():return text,font
    selected=boundaries(name)
    if not selected or all(covers(selected,ch) for ch in text):return text,font
    fallback=boundaries('sans')
    if name!='sans' and fallback and all(covers(fallback,ch) or not covers(selected,ch) for ch in text):
        if any(covers(fallback,ch) and not covers(selected,ch) for ch in text):
            selected=fallback
            font=font.replace(name,'sans')
    return ''.join(ch if covers(selected,ch) else ' ' if ch.isspace() else '?' for ch in text),font
