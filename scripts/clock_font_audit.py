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


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers',type=int,default=2)
    args=parser.parse_args()
    faces=sorted({key for family in catalog() for key in family['styles'].values()})
    start=time.monotonic()
    failures=[]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i,(name,empty) in enumerate(pool.map(check,faces),1):
            if empty:failures.append((name,empty))
            print(f'{i}/{len(faces)} {name} {len(empty)} empty heights, {time.monotonic()-start:.1f}s',flush=True)
    print(f'{len(faces)*2048} raster checks, {len(faces)*512} ticker size checks, {len(failures)} faces with missing ink.')
    if failures:raise SystemExit(str(failures))


if __name__=='__main__':
    main()
