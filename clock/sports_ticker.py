"""A virtual, bounded ticker strip with locally cached team-logo spans."""
import json
from functools import lru_cache
from .image_resize import composite_visible
from .sports import ticker_parts
from . import text_effects


@lru_cache(maxsize=16)
def layout(parts_json,font,height):
    from .render import ticker_layout
    chunks=[];x=0
    for part in json.loads(parts_json):
        if 'text' in part:
            pieces,total,_=ticker_layout(part['text'],font,height,height)
            chunks.extend(dict(text=value,start=x+start,width=width,reference=part['text']) for value,start,width in pieces);x+=total
        else:chunks.append(dict(part,start=x,width=height+2));x+=height+2
    return chunks,max(1,x)


def paint(tile,w,scores,tz,elapsed,logos):
    from .render import text_font,text_height,ticker_strip,visible_chunks
    parts=json.dumps(ticker_parts(w,scores,tz),ensure_ascii=False)
    style=w
    if w.get('textMotion','').startswith('scroll'):
        style=dict(w,textMotion='none',speed=w.get('motionSpeed',10),gap=w.get('motionGap',24),direction='right' if w['textMotion']=='scrollRight' else 'left')
    def draw(target):
        font=text_font(style);height=text_height(style,target.height,512);chunks,total=layout(parts,font,height)
        period=total+style['gap'];offset=int(max(0,elapsed)*style['speed'])%period
        x=offset-period if style['direction']=='right' else -offset
        while x<target.width:
            for part in visible_chunks(chunks,x,target.width,'start'):
                left=x+part['start']
                if left>=target.width or left+part['width']<=0:continue
                if 'text' in part:strip=ticker_strip(part['text'],font,height,height,style['color'],style['dimColor'],part['reference'])
                else:strip=logos.fitted(part['league'],part['team'],height,height) if logos else None
                if strip is not None:composite_visible(target,strip,left,(target.height-strip.height)//2)
            x+=period
    text_effects.paint(tile,style,draw)
