"""Exhaustive offline sizing and raster checks. No FPP, uploads or network calls."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from clock import render as r
from clock.config import widget
from clock.fonts import catalog


def check(face):
    w=widget('clock',0,0,124,31,font=face,fontRendering='crisp',textMetrics='natural',textSizing='height')
    font=r.text_font(w)
    empty=[]
    for height in range(1,2049):
        w['fontSize']=height
        assert r.text_height(w,31)==height
        assert r.text_height(w,18,512)==min(512,height)
        assert r.text_height(dict(w,textSizing='fit'),31)==min(31,height)
        # Use a full clock at small sizes, a single digit at large sizes.
        # Large lines can be thousands of columns wide on a 128-pixel display.
        text='4:32 PM' if height<=64 else '8'
        width=r.plain_measure(text,font,height)[0]
        assert 0<width<100*height,(face,height,width)
        im=r.plain_raster(text,font,height,'#ffcf4a','#000000',min(width,256),clip=True)
        assert im.height==height,(face,height,im.size)
        if height>=5 and not im.getbbox():
            # A wide glyph can start outside the viewport. Verify the whole character.
            if width>256 and r.plain_raster(text,font,height,'#ffcf4a','#000000',width).getbbox():
                continue
            empty.append(height)
    return face,empty



def check_ticker(face):
    """Rasterize strips and exercise moving viewports separately from text fit."""
    w=widget('ticker',0,0,124,18,font=face,fontRendering='crisp',textMetrics='natural',
             textSizing='height',direction='left',gap=24,speed=42,color='#ffffff',dimColor='#000000')
    font=r.text_font(w)
    failures=[]
    for h in range(1,513):
        sample='4:32 PM' if h<=64 else '8'
        chunks,width,used=r.ticker_layout(sample,font,h,h)
        assert used==h and width and chunks,(face,h)
        strip=r.ticker_strip(sample,font,h,h,w['color'],w['dimColor'],sample)
        assert strip.height==h and strip.width*strip.height<=262144
        if h>=5 and not strip.getbbox():failures.append(('empty',h))
        if 5<=h<=64:
            am,pm=[r.ticker_strip(value,font,h,h,w['color'],w['dimColor']) for value in ('AM','PM')]
            if not am.getbbox() or not pm.getbbox() or (am.size==pm.size and am.tobytes()==pm.tobytes()):
                failures.append(('AM/PM',h))
    for width,h in ((32,5),(60,9),(90,13),(124,18),(248,36)):
        for mode in ('none','scrollLeft','scrollRight'):
            w.update(w=width,h=h,fontSize=h,textMotion=mode,textEffect='both',outlineSize=2,shadowX=3)
            frames=[]
            for elapsed in (0,.25,.5,1.25,2.5,4.0):
                tile=r.Image.new('RGBA',(width,h))
                r.paint_ticker(tile,w,'JOIN US 4:32 PM  89.3 FM 🎄  HELLO  10:08 AM',elapsed)
                if tile.getchannel('R').getbbox():frames.append(tile.tobytes())
            if len(set(frames))<2:failures.append(('motion',width,h,mode))
    return face,failures


def check_digits(face):
    """Check that a lit string doesn't hide a missing colon or an indistinguishable digit."""
    failures=[]
    for mode in ('crisp','smooth'):
        for metrics in ('legacy','natural'):
            style=widget('clock',0,0,124,31,font=face,fontRendering=mode,textMetrics=metrics)
            font=r.text_font(style)
            for h in (*range(5,33),40,48,56,64):
                samples={}
                for ch in '0123456789:APM':
                    glyph=r.plain_raster(ch,font,h,'#ffffff','#000000',512)
                    ink=glyph.getchannel('R' if face in ('seven','sevenSolid') else 'A')
                    if not ink.getbbox():failures.append((mode,metrics,h,ch,'missing'))
                    key=(ink.size,ink.tobytes())
                    if key in samples:failures.append((mode,metrics,h,ch,samples[key]))
                    samples[key]=ch
    return face,failures


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers',type=int,default=2)
    audit=parser.add_mutually_exclusive_group()
    audit.add_argument('--digits',action='store_true',help='Compare clock characters in both metrics and rendering modes')
    audit.add_argument('--ticker',action='store_true',help='Check ticker strips, AM/PM and scrolling viewports')
    args=parser.parse_args()
    faces=sorted({key for family in catalog() for key in family['styles'].values()})
    start=time.monotonic()
    failures=[]
    test=check_digits if args.digits else check_ticker if args.ticker else check
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i,(name,empty) in enumerate(pool.map(test,faces),1):
            if empty:failures.append((name,empty))
            print(f'{i}/{len(faces)} {name} {len(empty)} failures, {time.monotonic()-start:.1f}s',flush=True)
    if args.digits:
        print(f'{len(faces)*4*32*14} character checks')
    elif args.ticker:
        print(f'{len(faces)*512} strip sizes, {len(faces)*60} AM/PM pairs and {len(faces)*90} moving frames')
    else:
        print(f'{len(faces)*2048} raster checks and {len(faces)*512} ticker size checks')
    if failures:raise SystemExit(str(failures))


if __name__=='__main__':
    main()
