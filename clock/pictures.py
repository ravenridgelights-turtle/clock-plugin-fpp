"""Place prepared frames in a viewport. Travel never changes the GIF clock."""
import math
from PIL import Image
from .image_resize import composite_visible

MODES=('still','left','right','up','down','upLeft','upRight','downLeft','downRight',
       'vector','bounce','wiggle','peekUp','peekDown','peekLeft','peekRight','peek90','peek180','peek270',
       'zoomIn','zoomOut','rotate','tileLeft','tileRight','tileUp','tileDown','wave')
FIELDS={'artWidth':(0,1024,0),'artHeight':(0,1024,0),'artX':(-2048,2048,0),'artY':(-2048,2048,0),
        'artEndX':(-2048,2048,0),'artEndY':(-2048,2048,0),'travelSpeed':(1,500,30),
        'travelSeconds':(.1,3600,5),'startHold':(0,300,0),'endHold':(0,300,0),
        'artGap':(0,1024,0),'gifSpeed':(1,500,100),'artScale':(1,400,100),'artEndScale':(1,400,100),
        'artAngle':(-360,360,0),'artEndAngle':(-720,720,0)}
OPTIONS={'pictureMotion':MODES,'travelRepeat':('loop','once','pingpong'),'travelTiming':('speed','duration'),
         'travelEase':('linear','smooth'),'artAlign':('center','left','right'),'artVertical':('middle','top','bottom')}


def validate(raw,out):
    from .config import choice,number
    for key,(lo,hi,default) in FIELDS.items():
        if key in raw:
            out[key]=number(raw[key],lo,hi,key,key not in ('travelSeconds','startHold','endHold'))
    for key,options in OPTIONS.items():
        if key in raw:out[key]=choice(raw[key],options,key)
    for key in ('gifLoop','artNative','travelReverse'):
        if key in raw:out[key]=bool(raw[key])


def position(w,width,height,sw,sh,at):
    mode=w.get('pictureMotion','still')
    mode,turn={'peek90':('peekRight',90),'peek180':('peekDown',180),'peek270':('peekLeft',270)}.get(mode,(mode,0))
    aw,ah=w.get('artWidth',0),w.get('artHeight',0)
    if not aw and not ah:
        aw,ah=(sw,sh) if w.get('artNative') else (width,height)
    elif not ah:ah=aw*sh/sw
    elif not aw:aw=ah*sw/sh
    gap=w.get('artGap',0)
    left='left' in mode.lower()
    up='up' in mode.lower()
    horiz=left or 'right' in mode.lower()
    vert=up or 'down' in mode.lower()
    tiled=mode.startswith('tile')
    distance=math.hypot((aw+(0 if tiled else width)+gap) if horiz else 0,(ah+(0 if tiled else height)+gap) if vert else 0)
    x,y=w.get('artX',0),w.get('artY',0)
    dx,dy=w.get('artEndX',0)-x,w.get('artEndY',0)-y
    if mode=='vector':distance=math.hypot(dx,dy)
    seconds=distance/w.get('travelSpeed',30) if distance and w.get('travelTiming','speed')=='speed' else w.get('travelSeconds',5)
    hold=w.get('startHold',0)
    cycle=seconds+hold+w.get('endHold',0)
    repeat=w.get('travelRepeat','loop')
    phase=max(0,at)
    if repeat=='pingpong':phase=cycle-abs(phase%(cycle*2)-cycle)
    elif repeat!='once':phase%=cycle
    t=0 if mode=='still' else max(0,min(1,(phase-hold)/seconds))
    if w.get('travelReverse') and mode!='still':t=1-t
    if w.get('travelEase')=='smooth':t=t*t*(3-2*t)
    scale=(w.get('artScale',100)*(1-t)+w.get('artEndScale',100)*t)/100
    if mode in ('zoomIn','zoomOut'):scale*=.05+.95*(t if mode=='zoomIn' else 1-t)
    # Bound the 16-entry fitted artwork cache. Preserve the source aspect.
    scale=min(scale,1024/aw,1024/ah,math.sqrt(65536/(aw*ah)))
    rnd=lambda value:math.floor(value+.5)
    a,b=max(1,rnd(aw*scale)),max(1,rnd(ah*scale))
    if a*b>65536:
        if a>=b:a=65536//b
        else:b=65536//a
    cx={'left':0,'right':width-a}.get(w.get('artAlign'),(width-a)//2)
    cy={'top':0,'bottom':height-b}.get(w.get('artVertical'),(height-b)//2)
    angle=turn+w.get('artAngle',0)*(1-t)+w.get('artEndAngle',0)*t+(360*t if mode=='rotate' else 0)
    if mode=='vector':x+=dx*t;y+=dy*t
    elif mode=='bounce':
        cx=(width-a)*(1-abs(2*t-1));cy=(height-b)*abs(math.sin(t*2*math.pi))
    elif mode=='wiggle':x+=math.sin(4*math.pi*t)*width/8
    elif mode.startswith('peek'):
        f=min(1,3*min(t,1-t))
        inset=max(0,math.ceil((b-a)/2)) if turn%180 else 0
        if horiz:cx=cx*f+(width+inset if left else -a-inset)*(1-f)
        if vert:cy=cy*f+(height if up else -b)*(1-f)
    elif tiled:
        if horiz:cx=-(a+gap)*(t if left else 1-t)
        if vert:cy=-(b+gap)*(t if up else 1-t)
    else:
        if horiz:cx=width-(width+a+gap)*t if left else -a+(width+a+gap)*t
        if vert:cy=height-(height+b+gap)*t if up else -b+(height+b+gap)*t
    return a,b,rnd(cx+x),rnd(cy+y),rnd(angle),t


def paint(tile,w,images,elapsed,fps):
    ident=w.get('image')
    info=images.index.get(ident,{})
    meta=info.get('animation') or info
    if not meta:return
    crop=tuple(w.get(k,0) for k in ('cropLeft','cropTop','cropRight','cropBottom'))
    sw,sh=meta['width'],meta['height']
    sw-=sw*crop[0]//100+sw*crop[2]//100
    sh-=sh*crop[1]//100+sh*crop[3]//100
    time=elapsed*w.get('gifSpeed',100)/100
    if info.get('animation') and not w.get('gifLoop',True):
        time=min(time,(images._timeline(ident,fps)[1]-.01)/1000)
    if w.get('trimTransparent') or w.get('transparentBlack'):
        crop+=(w.get('trimTransparent',False),w.get('blackThreshold',0) if w.get('transparentBlack') else -1)
        try:sw,sh=images.prepared_size(ident,time,fps,crop)
        except (OSError,KeyError,ValueError):return
    a,b,x,y,angle,t=position(w,*tile.size,sw,sh,elapsed)
    art=images.fitted(ident,a,b,w['fit'],w['opacity'],time,fps,crop)
    if art is None:return
    place(tile,w,art,(a,b,x,y,angle,t))
    return True


def place(tile,w,art,geometry):
    a,b,x,y,angle,t=geometry
    mode=w.get('pictureMotion','still')
    if angle%360:
        art=art.rotate(-angle,expand=True)
        x+=(a-art.width)//2;y+=(b-art.height)//2
    if mode=='wave':
        for col in range(max(0,-x),min(a,tile.width-x)):
            offset=math.floor(.5+math.sin(2*math.pi*(col/a-t))*b/8)
            tile.alpha_composite(art.crop((col,0,col+1,art.height)),(x+col,y+offset))
    elif mode.startswith('tile'):
        horizontal=mode in ('tileLeft','tileRight')
        step=(a if horizontal else b)+w.get('artGap',0)
        for z in range((x if horizontal else y)%step-step,tile.width if horizontal else tile.height,step):
            composite_visible(tile,art,z if horizontal else x,y if horizontal else z)
    else:composite_visible(tile,art,x,y)
