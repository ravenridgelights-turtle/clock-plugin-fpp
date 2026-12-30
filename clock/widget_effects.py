"""Per-widget scene transitions, with bounded masks and native pixel transforms."""
from .layout import EPSILON
import math
from functools import lru_cache
from PIL import Image,ImageChops

KINDS=('none','fade','slideLeft','slideRight','slideUp','slideDown','wipeLeft','wipeRight','wipeUp','wipeDown','zoom','fly','flipHorizontal','flipVertical','spin','blinds','dissolve','iris','clock')


def configured(w):
    return bool(w.get('startDelay',0) or w.get('displaySeconds',0) or any(w.get(side+'Transition','none')!='none' and w.get(side+'Seconds',1)>0 for side in ('in','out')))


def timing(w,elapsed,duration=None):
    """stage, visibility and effect. The optional display window includes fades."""
    if not configured(w):return 2,1.,'none'
    start=w.get('startDelay',0);hold=w.get('displaySeconds',0)
    end=start+hold if hold else duration
    if duration is not None:end=min(end,duration) if end is not None else duration
    if end is not None and end<=start:return 4,0.,'none'
    incoming=w.get('inSeconds',1) if w.get('inTransition','none')!='none' else 0
    outgoing=w.get('outSeconds',1) if w.get('outTransition','none')!='none' and end is not None else 0
    if end is not None and incoming+outgoing>end-start:
        factor=(end-start)/(incoming+outgoing);incoming*=factor;outgoing*=factor
    if elapsed<start:return 0,0.,'none'
    if end is not None and elapsed>=end:return 4,0.,'none'
    if incoming and elapsed<start+incoming:
        stage,q,kind=1,(elapsed-start)/incoming,w['inTransition']
    elif outgoing and elapsed>=end-outgoing:
        stage,q,kind=3,(end-elapsed)/outgoing,w['outTransition']
    else:return 2,1.,'none'
    if w.get('transitionEase','smooth')=='smooth':q=q*q*(3-2*q)
    return stage,max(0,min(1,q)),kind


def one_shot(w):
    return w.get('layerAnimate',False) and not w.get('layerLoop',True)


def layer_finished(w,elapsed):
    start=w.get('startDelay',0) if w.get('layerKeys') else 0
    return elapsed>=start+w.get('layerSeconds',5)


def stages(config,elapsed,duration=None):
    # Keep the last pose due for one render, even when nothing else is moving.
    return tuple((timing(w,elapsed,duration)[0],one_shot(w) and layer_finished(w,elapsed))
                 for w in config['widgets'] if configured(w) or one_shot(w))


def moving(config,elapsed,duration=None):
    return any(timing(w,elapsed,duration)[0] in (1,3) for w in config['widgets'] if configured(w))


def next_change(config,elapsed,duration=None):
    candidates=[]
    for w in config['widgets']:
        if not configured(w):continue
        start=w.get('startDelay',0);end=start+w.get('displaySeconds',0) if w.get('displaySeconds',0) else duration
        if duration is not None:end=min(end,duration) if end is not None else duration
        if end is not None and end<=start:continue
        incoming=w.get('inSeconds',1) if w.get('inTransition','none')!='none' else 0
        outgoing=w.get('outSeconds',1) if end is not None and w.get('outTransition','none')!='none' else 0
        if end is not None and incoming+outgoing>end-start:
            factor=(end-start)/(incoming+outgoing);incoming*=factor;outgoing*=factor
        candidates.extend(value-elapsed for value in (start,start+incoming,end-outgoing if end is not None else None,end) if value is not None and value>elapsed+1e-6)
    return min(candidates) if candidates else None


def transform(layer,sx=256,sy=256,shear=0,dx=0,dy=0,angle=0,output=None):
    if (sx,sy,shear,dx,dy,angle)==(256,256,0,0,0,0):return layer
    if not sx or not sy:return Image.new('RGBA',layer.size)
    co=math.floor(256*math.cos(angle*math.pi/180)+.5)/256;si=math.floor(256*math.sin(angle*math.pi/180)+.5)/256
    ax=co*sx/256;bx=(co*shear-si*sy)/256;ay=si*sx/256;by=(si*shear+co*sy)/256
    determinant=ax*by-bx*ay
    a,b,d,e=by/determinant,-bx/determinant,-ay/determinant,ax/determinant
    cx,cy=layer.width/2,layer.height/2
    size,tx,ty=output or (layer.size,cx,cy)
    return layer.transform(size,Image.Transform.AFFINE,(a,b,cx-a*(tx+dx)-b*(ty+dy)+EPSILON,d,e,cy-d*(tx+dx)-e*(ty+dy)+EPSILON),Image.Resampling.NEAREST)


@lru_cache(maxsize=3)
def gradient(kind):
    size=16 if kind=='dissolve' else 64;values=[]
    for y in range(size):
        for x in range(size):
            if kind=='dissolve':value=((x*73+y*151+((x^y)*19))%256)
            elif kind=='iris':value=min(255,math.floor(math.hypot((x+.5)/size-.5,(y+.5)/size-.5)*math.sqrt(2)*255))
            else:value=math.floor(((math.atan2((x+.5)/size-.5,-((y+.5)/size-.5))/(2*math.pi))%1)*255)
            values.append(value)
    return Image.frombytes('L',(size,size),bytes(values))


def apply(tile,w,elapsed,duration=None):
    _,q,kind=timing(w,elapsed,duration)
    if q>=1:return tile
    if q<=0:return Image.new('RGBA',tile.size)
    width,height=tile.size
    if kind.startswith('slide'):
        distance=math.floor((1-q)*(width if kind in ('slideLeft','slideRight') else height)+.5)
        return transform(tile,dx=(-distance if kind=='slideLeft' else distance if kind=='slideRight' else 0),dy=(-distance if kind=='slideUp' else distance if kind=='slideDown' else 0))
    if kind in ('zoom','fly','flipHorizontal','flipVertical','spin'):
        scale=max(1,math.floor(q*256+.5))
        if kind=='zoom':return transform(tile,scale,scale)
        if kind=='fly':return transform(tile,scale,scale,dy=math.floor((1-q)*height/3+.5))
        if kind=='spin':return transform(tile,scale,scale,angle=math.floor((1-q)*-360+.5))
        flip=max(1,math.floor(math.sin(q*math.pi/2)*256+.5));shear=math.floor((1-q)*48+.5)
        return transform(tile,flip if kind=='flipHorizontal' else 256,flip if kind=='flipVertical' else 256,shear)
    if kind=='fade':alpha=tile.getchannel('A').point([math.floor(value*q+.5) for value in range(256)])
    else:
        if kind.startswith('wipe'):
            mask=Image.new('L',tile.size);n=math.floor(q*(width if kind in ('wipeLeft','wipeRight') else height)+.5)
            if kind=='wipeLeft':box=(0,0,n,height)
            elif kind=='wipeRight':box=(width-n,0,width,height)
            elif kind=='wipeUp':box=(0,0,width,n)
            else:box=(0,height-n,width,height)
            mask.paste(255,box)
        elif kind=='blinds':
            mask=Image.new('L',tile.size)
            for index in range(8):
                start=index*width//8;stop=(index+1)*width//8;n=math.floor((stop-start)*q+.5)
                if n:mask.paste(255,(start,0,start+n,height))
        else:
            source=gradient(kind);threshold=math.floor(q*256)
            mask=source.point([255 if v<threshold else 0 for v in range(256)])
            mask=mask.transform(tile.size,Image.Transform.AFFINE,(source.width/width,0,EPSILON,0,source.height/height,EPSILON),Image.Resampling.NEAREST)
        alpha=ImageChops.multiply(tile.getchannel('A'),mask)
    result=tile.copy();result.putalpha(alpha);return result
