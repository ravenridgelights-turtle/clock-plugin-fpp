"""Bounded text effects and lightweight depth/motion inside one widget."""
import math
from PIL import Image,ImageFilter,ImageChops
from .widget_effects import transform


def motion(w, elapsed):
    """Quantized transforms shared with the browser; no 3D/video dependency."""
    mode=w.get('textMotion','none');amount=w.get('motionAmount',3)
    phase=max(0,elapsed)*2*math.pi/w.get('motionPeriod',3)
    sine=math.floor(256*math.sin(phase)+.5);cosine=math.floor(256*math.cos(phase)+.5)
    if mode in ('approach','recede'):
        t=(max(0,elapsed)/w.get('motionPeriod',3))%1
        if mode=='recede':t=1-t
        scale=math.floor(256*(.05+3.45*t)+.5);return scale,scale,0,0
    if mode=='pop':
        scale=256-math.floor(amount*16*(256-cosine)/512)
        return scale,scale,0,0
    if mode=='float':return 256,256,0,math.floor(amount*sine/256+.5)
    if mode=='tilt':return 256-math.floor(amount*8*abs(sine)/256),256,math.floor(amount*8*sine/256+.5),0
    return 256,256,0,0


def animate(layer,w,elapsed):
    sx,sy,shear,dy=motion(w,elapsed)
    if (sx,sy,shear,dy)==(256,256,0,0) and w.get('textMotion') not in ('flipHorizontal','flipVertical','spin'):return layer
    phase=max(0,elapsed)*2*math.pi/w.get('motionPeriod',3)
    if w.get('textMotion') in ('flipHorizontal','flipVertical'):
        flip=math.floor(256*math.cos(phase)+.5);flip=(8 if flip>=0 else -8) if abs(flip)<8 else flip
        return transform(layer,flip if w['textMotion']=='flipHorizontal' else 256,flip if w['textMotion']=='flipVertical' else 256)
    if w.get('textMotion')=='spin':return transform(layer,angle=math.floor(phase*180/math.pi+.5)%360)
    return transform(layer,sx,sy,shear,dy=dy)


_TREAT_AS_INK=[int(i>=128) for i in range(256)]


def outside(alpha):
    """Find background connected to any edge. Visit horizontal spans once."""
    width,height=alpha.size
    step=width+2
    mask=Image.new('L',(step,height+2))
    mask.paste(alpha.point(_TREAT_AS_INK),(1,1))
    data=bytearray(mask.tobytes())
    pending=[0]
    while pending:
        point=pending.pop()
        if data[point]:continue
        row=point//step*step
        start=data.rfind(b'\1',row,point)+1 if point>row else row
        start=max(row,start)
        stop=data.find(b'\1',point,row+step)
        if stop<0:stop=row+step
        data[start:stop]=b'\1'*(stop-start)
        for offset in (-step,step):
            left=start+offset
            if left<0 or left>=len(data):continue
            while True:
                here=data.find(b'\0',left,stop+offset)
                if here<0:break
                pending.append(here)
                left=data.find(b'\1',here,stop+offset)
                if left<0:break
    return Image.frombytes('L',mask.size,bytes(data)).crop((1,1,width+1,height+1)).point([0]+[255]*255)


def border(alpha,radius,style):
    if style=='square':return alpha.filter(ImageFilter.MaxFilter(2*radius+1))
    width,height=alpha.size
    result=alpha
    for _ in range(radius):
        previous=result
        for dx,dy in ((-1,0),(1,0),(0,-1),(0,1)):
            result=ImageChops.lighter(result,previous.crop((dx,dy,width+dx,height+dy)))
    return ImageChops.multiply(result,outside(alpha)) if style=='open' else result


def insets(w,height):
    mode=w.get('textEffect','none');depth=w.get('textDepth',0)
    outline=mode in ('outline','both');shadow=mode in ('shadow','both')
    radius=w.get('outlineSize',1) if outline else 0
    dx=w.get('shadowX',1) if shadow else 0;dy=w.get('shadowY',1) if shadow else 0
    direction=w.get('depthDirection','downright')
    ex=-1 if direction.endswith('left') else 1;ey=-1 if direction.startswith('up') else 1
    left=max(radius,-dx,-ex*depth);right=max(radius,dx,ex*depth)
    top=max(radius,-dy,-ey*depth);bottom=max(radius,dy,ey*depth)
    if w.get('textMotion')=='float':top+=w.get('motionAmount',3);bottom+=w.get('motionAmount',3)
    # On very short rows a one-pixel outline can erase half of a 3x5 letter.
    # Keep user-selected effect margins when there is room for readable ink.
    fixed=w.get('fontSize',0) if w.get('textSizing')=='height' else 0
    protected=max(5,fixed if 0<fixed<=height else 0)
    if w.get('effectFit')=='clip' or ('effectFit' not in w and height-top-bottom<protected):
        left=right=top=bottom=0
    return left,right,top,bottom,radius,dx,dy,ex,ey


def paint(im,w,draw):
    opacity=w.get('textOpacity',100)
    if opacity<100:
        if opacity>0:
            layer=Image.new('RGBA',im.size)
            paint(layer,dict(w,textOpacity=100),draw)
            layer.putalpha(layer.getchannel('A').point(lambda a:(a*opacity+50)//100))
            im.alpha_composite(layer)
        return
    mode=w.get('textEffect','none');depth=w.get('textDepth',0);moving=w.get('textMotion','none')!='none'
    if mode=='none' and not depth and not moving:draw(im);return
    left,right,top,bottom,radius,dx,dy,ex,ey=insets(w,im.height)
    outline=mode in ('outline','both');shadow=mode in ('shadow','both')
    if im.width<=left+right or im.height<=top+bottom:
        draw(im);return
    body=Image.new('RGBA',(im.width-left-right,im.height-top-bottom))
    draw(body)
    layer=Image.new('RGBA',im.size);layer.alpha_composite(body,(left,top))
    alpha=layer.getchannel('A')
    if w.get('font') in ('seven','sevenSolid') and w.get('dimColor')!=w.get('color'):
        difference=ImageChops.difference(layer.convert('RGB'),Image.new('RGB',im.size,w.get('dimColor','#17283d')))
        r,g,b=difference.split();visible=ImageChops.lighter(ImageChops.lighter(r,g),b).point(lambda value:255 if value else 0)
        alpha=ImageChops.multiply(alpha,visible)
    output=Image.new('RGBA',im.size) if moving else im
    if shadow:
        color=Image.new('RGBA',im.size,w.get('shadowColor','#000000'));color.putalpha(alpha)
        output.alpha_composite(color,(dx,dy))
    if depth:
        side=tuple(int(w.get('depthColor','#6b1820')[i:i+2],16) for i in (1,3,5))
        for step in range(depth,0,-1):
            factor=1-.3*(step-1)/max(1,depth-1)
            color=Image.new('RGBA',im.size,tuple(math.floor(value*factor+.5) for value in side));color.putalpha(alpha)
            output.alpha_composite(color,(ex*step,ey*step))
    if outline:
        color=Image.new('RGBA',im.size,w.get('outlineColor','#000000'))
        color.putalpha(border(alpha,radius,w.get('outlineShape','square')))
        output.alpha_composite(color)
    output.alpha_composite(layer)
    if moving:im.alpha_composite(animate(output,w,w.get('_elapsed',0)))


def perspective(layer,width,amount=3):
    k=.15+.15*amount;cx=width/2;cy=layer.height/2;d0=1+k*cx/width
    coefficients=((1-cx*k/width)/d0,0,(cx*d0-cx)/d0,-cy*k/width/d0,1/d0,(cy*d0-cy)/d0,-k/width/d0,0)
    return layer.transform((width,layer.height),Image.Transform.PERSPECTIVE,coefficients,Image.Resampling.NEAREST)
