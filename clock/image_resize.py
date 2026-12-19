"""One-time GIF preparation for sparse bright detail on small LED panels."""
from PIL import Image,ImageFilter

# Work in linear light while reducing pixels: averaging encoded RGB directly
# makes thin fireworks/light trails too dark. Eight-bit linear planes keep
# conversion bounded and use Pillow's native premultiplied-alpha resampler.
LINEAR=[round((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4)*255) for v in range(256)]
ENCODE=[round((v/255*12.92 if v/255<=.0031308 else 1.055*(v/255)**(1/2.4)-.055)*255) for v in range(256)]
TO_LINEAR=LINEAR*3+list(range(256))
TO_RGB=ENCODE*3+list(range(256))


def composite_visible(target, source, x, y):
    """Limit Pillow's temporary composite to pixels inside the widget."""
    left=max(0,-x);top=max(0,-y)
    right=min(source.width,target.width-x);bottom=min(source.height,target.height-y)
    if left<right and top<bottom:
        target.alpha_composite(source,(x+left,y+top),(left,top,right,bottom))


def gif_resize(frame,size,rendering='panel'):
    if frame.size==size:return frame
    if rendering!='led':return fit_image(frame,*size,'stretch')
    if max(frame.width/size[0],frame.height/size[1])>=2:
        # Retain a minimum visible trail before large reductions. Clear hidden
        # transparent RGB first so an unused GIF palette color cannot bleed in.
        if frame.getchannel('A').getextrema()[0]<255:frame=frame.convert('RGBa').convert('RGBA')
        frame=frame.filter(ImageFilter.MaxFilter(3))
    return frame.point(TO_LINEAR).resize(size,Image.Resampling.LANCZOS).point(TO_RGB)


def fit_image(im,width,height,fit='contain'):
    """Filter reductions, keep hard pixel edges on enlargement, clip to a box."""
    import math
    sw,sh=im.size
    if fit=='stretch':dw,dh=width,height
    else:
        scale=(max if fit=='cover' else min)(width/sw,height/sh)
        dw=max(1,math.floor(sw*scale+.5));dh=max(1,math.floor(sh*scale+.5))
    dx=(width-dw)//2;dy=(height-dh)//2
    ow,oh=min(width,dw),min(height,dh)
    left=max(0,-dx)*sw/dw;top=max(0,-dy)*sh/dh
    if (ow,oh)==(sw,sh) and left==top==0:resized=im.copy()
    else:
        # One premultiply/unpremultiply cycle for both separable passes avoids
        # transparent palette colors bleeding into an image's visible edges.
        resized=im.convert('RGBa')
        if ow!=sw or left:
            if dw>=sw:resized=resized.transform((ow,sh),Image.Transform.AFFINE,(sw/dw,0,left+1e-7,0,1,0),Image.Resampling.NEAREST)
            else:resized=resized.resize((ow,sh),Image.Resampling.BILINEAR,box=(left,0,left+ow*sw/dw,sh))
        if oh!=sh or top:
            if dh>=sh:resized=resized.transform((ow,oh),Image.Transform.AFFINE,(1,0,0,0,sh/dh,top+1e-7),Image.Resampling.NEAREST)
            else:resized=resized.resize((ow,oh),Image.Resampling.BILINEAR,box=(0,top,ow,top+oh*sh/dh))
        resized=resized.convert('RGBA')
    tile=Image.new('RGBA',(width,height));tile.alpha_composite(resized,(max(0,dx),max(0,dy)))
    return tile
