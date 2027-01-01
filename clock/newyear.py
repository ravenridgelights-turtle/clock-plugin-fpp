"""Native-resolution, wall-clock synchronized New Year's Eve display.

Optional team art comes from the local logo cache. The renderer never
waits for network access, including after a scene switch or player restart.
"""
import math
from functools import lru_cache
from PIL import Image, ImageDraw
from .countdown import remaining, newyear_phase, target, logo_team

PALETTE=((255,204,75),(91,220,255),(255,91,176),(144,118,255),(102,255,185),(255,147,85))

def pixel(v):return int(v+.5)

def blend(a,b,t):return tuple(pixel(x+(y-x)*max(0,min(1,t))) for x,y in zip(a,b))

@lru_cache(maxsize=12)
def sky(width,height):
    im=Image.new('RGBA',(width,height))
    d=ImageDraw.Draw(im)
    for y in range(height):
        t=y/max(1,height-1)
        d.line((0,y,width-1,y),fill=blend((4,7,26),(36,12,60),t))
    # Fixed stars and distant city lights, not a random per-frame texture.
    for i in range(min(55,max(5,width*height//150))):
        x=(i*73+11)%width;y=(i*37+3)%max(1,height*3//4)
        d.point((x,y),fill=(66+i%3*30,77+i%3*29,121+i%3*29))
    return im

def launch(d,width,height,x,y,seconds,hue):
    """Small ignition at the foot of the rocket's actual flight path."""
    r=max(1,min(6,min(width,height)//13))
    ox=max(r,min(width-1-r,pixel(x)))
    if .30*width<ox<.70*width:
        ox=pixel(width*(.19 if ox<width/2 else .81))
    base=height-1
    if seconds<.22:
        heat=1-(seconds/.22)**2
        span=max(1,pixel(r*heat))
        gold=blend((41,17,30),(255,167,42),heat)
        d.line((ox-span,base,ox+span,base),fill=gold)
        d.line((ox,base-span,ox,base),fill=gold)
        if span>=3:
            for k in (-1,1):d.line((ox,base,ox+k*(span-1),base-span+1),fill=gold)
        d.point((ox,base),fill=blend(gold,(255,255,233),heat))
    if seconds<.09:return
    # Lose speed on the way up. Sample this same path for the fading tail.
    u=min(1,(seconds-.09)/.53)
    def point(t):
        t=max(0,t)
        return pixel(ox+(x-ox)*t),pixel(base+(y-base)*t*(1.4-.4*t))
    for i in (3,2,1):
        d.line((*point(u-.055*i),*point(u-.055*(i-1))),fill=blend((18,12,42),hue,1.10-i*.28))
    d.point(point(u),fill=(255,255,233))


def bursts(d,width,height,age,drop=False):
    # Staggered radial bursts with bright heads, tapered glowing trails and
    # a subtle gravity curve. Keep work bounded as panel size increases.
    count=3 if drop else 6
    scale=max(2,min(width,height))
    for i in range(count):
        cycle=age+i*.67
        run=math.floor(cycle/3.1)
        seconds=cycle%3.1
        if seconds>3.1*.88:continue
        x=(.12+((i*37+run*19)%77)/100)*width
        y=(.12+((i*29+run*13)%62)/100)*height
        if not drop and height>=24:
            # Celebrate around the greeting, not behind its opaque text area.
            x=(.1+((i*29+run*11)%81)/100)*width
            y=(.10+.11*((i+run)%3)/2)*height if i<4 else .83*height
            if i>=4:x=(.12 if i==4 else .88)*width
        hue=PALETTE[(i+run)%len(PALETTE)]
        if seconds<.62:
            launch(d,width,height,x,y,seconds,hue)
            continue
        t=.11+.77*(seconds-.62)/(3.1*.88-.62)
        radius=scale*(.20+.14*((i+run)%3)/2)*(0.11+1.15*t)
        if drop:radius*=.58
        fade=math.sqrt(max(0,(.88-t)/.77))*(0.65 if drop else 1)
        rays=12 if scale<32 else 24
        for j in range(rays):
            angle=math.tau*j/rays+run*.23+i*.5
            r=radius*(.74+.26*((j*7+i)%5)/4)
            dx=math.cos(angle)*r;dy=math.sin(angle)*r
            gravity=t*t*scale*.14
            x0=pixel(x+dx*.50);y0=pixel(y+dy*.50+gravity*.7)
            x1=pixel(x+dx);y1=pixel(y+dy+gravity)
            d.line((x0,y0,x1,y1),fill=blend((12,10,31),hue,fade*.75))
            d.point((x1,y1),fill=blend((15,12,34),blend(hue,(255,255,255),.3),fade))

def label(tile,w,text,rect,color,number=False):
    from .render import paint_text
    x,y,ww,hh=rect
    if ww<=0 or hh<=0:return
    art=Image.new('RGBA',(ww,hh))
    style=dict(w,font='seven' if number else 'pixel',fontSize=0,textSizing='fit',fontRendering='crisp',
               color=color,dimColor='#000000',align='center',textEffect='none',textMotion='none',
               textPadding=0,textOffsetX=0,textOffsetY=0,letterSpacing=0,wordSpacing=0,
               textOpacity=100,scale=100)
    paint_text(art,text,style);tile.alpha_composite(art,(x,y))

def ball(d,cx,cy,r,age):
    if r<2:
        d.point((cx,cy),fill=(255,250,197));return
    # A luminous halo and faceted crystal surface, with independent glints.
    for n,c in ((3,(25,31,69)),(2,(55,76,118)),(1,(106,141,180))):
        q=r+n*max(1,r//8)
        d.ellipse((cx-q,cy-q,cx+q,cy+q),fill=c)
    d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=(168,209,244))
    bands=max(3,min(8,r//2+1));rows=bands*2
    for j in range(rows):
        ya=-r+2*r*j/rows;yb=-r+2*r*(j+1)/rows
        mid=(ya+yb)/2
        span=math.sqrt(max(0,r*r-mid*mid))
        cols=max(1,pixel(bands*span/r))
        for i in range(cols):
            xx=-span+2*span*i/cols;xe=-span+2*span*(i+1)/cols
            # Diamonds with cool shadow faces and changing gold/pink glints.
            shade=(i*3+j*5+int(age*5))%9
            color=blend((48,75,139),PALETTE[(i+j)%len(PALETTE)],.35+shade/15)
            if shade>=7:color=blend(color,(255,255,235),.65)
            d.polygon([(pixel(cx+xx),pixel(cy+mid)),(pixel(cx+(xx+xe)/2),pixel(cy+ya)),
                       (pixel(cx+xe),pixel(cy+mid)),(pixel(cx+(xx+xe)/2),pixel(cy+yb))],fill=color)
    q=max(1,r//4)
    d.line((cx-q,cy-r//2,cx+q,cy-r//2),fill=(255,255,244),width=1)
    d.line((cx,cy-r//2-q,cx,cy-r//2+q),fill=(255,255,244),width=1)

@lru_cache(maxsize=8)
def spark_map(size,rgba):
    # One destination per visible logo sample. Limit both CPU and cache
    # size on the player, including for large virtual matrices.
    center=(size-1)/2
    sparks=[]
    for i in range(size*size):
        r,g,b,a=rgba[i*4:i*4+4]
        if a<80:continue
        x,y=i%size,i//size
        seed=(x*37+y*71+x*y*13)%251
        color=(r,g,b)
        if max(color)<65:color=(85,117,166)
        sparks.append((x-center,y-center,seed,color,blend(color,(255,250,207),.58),blend((8,10,32),color,.42)))
    return sparks


def team_burst(tile,w,logos,x,y,side,age,aw,ah):
    team=logo_team(w)
    if not team or not logos or not w.get('newYearLogoFireworks',True) or side<8:return False
    n=min(52,side)
    logo=logos.fitted(*team,n,n)
    if logo is None:return False
    sparks=spark_map(n,logo.tobytes())
    if not sparks:return False
    # A rising shell, then a fan of colored sparks that settles into the
    # mark, twinkles and breaks apart under gravity. Time is wall-clock
    # based, so a skipped frame or a scene switch cannot restart the burst.
    t=age%4;cx=x+(side-1)/2;cy=y+(side-1)/2
    d=ImageDraw.Draw(tile)
    if t<.62:
        launch(d,aw,ah,cx,cy,t,PALETTE[0])
        return True
    flight=min(1,(t-.62)/1.05)
    spread=(1-(1-flight)**2)*(side-1)/(n-1)
    fall=max(0,(t-2.5)/1.5)
    lift=side*.20*flight*(1-flight)
    tick=int(t*10)
    pen=tile.load()
    block=max(1,side//n)
    for dx,dy,seed,color,hot,dim in sparks:
        if fall and seed<fall*251:continue
        px=cx+dx*spread
        py=cy+dy*spread-lift
        if fall:
            px+=side*fall*((seed%17)-8)*.012
            py+=side*fall*fall*(.23+seed*.00085)
        xx,yy=pixel(px),pixel(py)
        if not (x<=xx<x+side and y<=yy<y+side):continue
        glow=(seed+tick*7)%23
        ink=dim if fall>.55 or glow==1 else hot if flight<.32 or glow<4 else color
        if block==1:pen[xx,yy]=(*ink,255)
        else:d.rectangle((xx,yy,min(x+side-1,xx+block-1),min(y+side-1,yy+block-1)),fill=ink)
        if flight<.94 and seed%11==0:
            d.line((pixel(cx+(px-cx)*.72),pixel(cy+(py-cy)*.72),xx,yy),fill=dim)
            pen[xx,yy]=(*hot,255)
    return True


def tower(tile,aw,ah,age,icon=False,w=None,logos=None):
    d=ImageDraw.Draw(tile)
    team=logo_team(w) if w and logos else None
    # Give a team mark more space than the crystal. Leave room for the
    # thin gold rim, travel down the mast and an unobstructed time display.
    radius=min((aw-3)//2,ah*(25 if icon else 23)//100)
    size=2*radius+1
    logo=logos.fitted(*team,size,size) if team and radius>=2 else None
    r=max(1,min(aw//3,ah//5)) if icon else max(2,min(aw//5,ah//6))
    if logo is not None:r=radius
    cx=aw//2;top=r+max(2 if logo is not None else 1,ah//12)
    bottom=max(top,ah-r-max(3 if logo is not None else 2,ah//10))
    cy=pixel(top+(bottom-top)*min(1,max(0,age/60)))
    base=max(1,aw//7);mast=max(1,r//4)
    d.polygon([(cx-mast,top-1),(cx+mast,top-1),(cx+base,ah-2),(cx-base,ah-2)],fill=(30,42,79))
    d.line((cx-mast,top-1,cx-base,ah-2),fill=(86,127,195))
    d.line((cx+mast,top-1,cx+base,ah-2),fill=(189,161,102))
    for y in range(top,ah-1,max(2,ah//9)):
        span=max(1,pixel(mast+(base-mast)*max(0,y-top)/max(1,ah-top)))
        d.line((cx-span,y,cx+span,y),fill=(60,86,133))
    d.rectangle((max(0,cx-base-2),ah-2,min(aw-1,cx+base+2),ah-1),fill=(193,139,62))
    if logo is None:
        ball(d,cx,cy,r,age)
    else:
        if not icon and w.get('newYearLogoFireworks',True):
            # Pick one empty corner for the whole flight. Reserve the
            # entire path of the ball over the next four seconds.
            slot=int(age//4);above=slot>=7
            edge=top+(bottom-top)*(slot if above else slot+1)/15
            free=edge-r-3 if above else ah-edge-r-4
            side=min(aw//2-1,ah*2//5,math.floor(free))
            if side>=8:
                team_burst(tile,w,logos,aw-side-1 if slot%2 else 1,1 if above else ah-side-2,side,age,aw,ah)
        # Composite the badge last so a rising rocket passes behind it.
        for q,color in ((r+1,(255,204,75)),(r,(193,212,236))):
            d.ellipse((cx-q,cy-q,cx+q,cy+q),fill=color)
        tile.alpha_composite(logo,(cx-r,cy-r))

@lru_cache(maxsize=24)
def tower_icon(width,height):
    # Emoji replacement is transparent, static and contains no pyrotechnics.
    im=Image.new('RGBA',(width,height))
    tower(im,width,height,0,icon=True)
    return im


def paint(tile,w,now,tz,logos=None):
    phase=newyear_phase(w,now,tz)
    if not phase:return False
    delta=remaining(w,now,tz);width,height=tile.size
    tile.alpha_composite(sky(width,height))
    d=ImageDraw.Draw(tile)
    if phase=='drop':
        sec=max(1,math.ceil(delta));age=60-delta
        if width<16 or height<10:
            label(tile,w,str(sec),(0,0,width,height),'#ffffff',True);return True
        wide=width>=height*1.25
        aw=max(9,width*42//100) if wide else width
        ah=height if wide else max(7,height*58//100)
        # A lit mast with subtle fireworks behind the descending ball.
        bursts(d,aw,ah,age,True)
        tower(tile,aw,ah,age,w=w,logos=logos)
        x=aw+1 if wide else 0;y=0 if wide else ah
        ww=width-x;hh=height-y
        if ww<2 or hh<2:return True
        # Dark translucent-looking card and a gold progress line; never put
        # fireworks behind the digits, so even smaller panels stay readable.
        d.rectangle((x,y,width-1,height-1),fill=(7,13,32))
        if hh>=20 and ww>=27:
            title_h=max(7,hh//6);bottom_h=max(7,hh//6)
            label(tile,w,'NEW YEAR',(x,y,ww,title_h),'#ffe69a')
            label(tile,w,str(sec),(x+1,y+title_h,ww-2,max(1,hh-title_h-bottom_h-1)),'#ffffff',True)
            label(tile,w,'SECONDS',(x,y+hh-bottom_h,ww,bottom_h-1),'#a8d8ff')
        else:
            label(tile,w,str(sec),(x,y,ww,max(1,hh-1)),'#ffffff',True)
        progress=pixel((ww-1)*max(0,delta)/60)
        if progress:d.line((x,height-1,x+progress,height-1),fill=(255,204,75))
    else:
        age=-delta
        bursts(d,width,height,age)
        if width<24 or height<13:
            label(tile,w,str(target(w,now,tz).astimezone(now.tzinfo).year),(0,0,width,height),'#fff4c7');return True
        # Give a logo its own part of the sky. The greeting remains fully
        # visible through launch, bloom and the falling embers.
        wide=width>=height*1.25
        aw=min(height,width*42//100) if wide else width
        ah=height if wide else height//2
        side=min(aw,ah)-2
        left=offset=0
        if ((wide and width-aw>=27 or not wide and height-ah>=15)
                and team_burst(tile,w,logos,(aw-side)//2,(ah-side)//2,side,age,aw,height)):
            if wide:left=aw
            else:offset=ah
        width-=left;height-=offset
        ribbon=max(12,min(height*54//100,height-2))
        top=offset+(height-ribbon)//2
        inset=max(0,width//18)
        x=left+inset;right=left+width-inset-1
        d.rectangle((x,top,right,top+ribbon-1),fill=(6,11,28))
        d.line((x,top,right,top),fill=(183,132,56))
        d.line((x,top+ribbon-1,right,top+ribbon-1),fill=(183,132,56))
        room=ribbon-2
        if height>=32 and width>=44:
            h1=max(7,room//3)
            label(tile,w,'HAPPY',(x+1,top+1,width-2*inset-2,h1),'#ffe8a1')
            label(tile,w,'NEW YEAR',(x+1,top+1+h1,width-2*inset-2,room-h1),'#ffffff')
        else:
            label(tile,w,'NEW YEAR',(x,top+1,width-2*inset,room),'#ffffff')
        if height>=42:
            yr=str(target(w,now,tz).astimezone(now.tzinfo).year)
            label(tile,w,yr,(left,top+ribbon,width,tile.height-top-ribbon),'#ffda78',True)
    return True
