"""Small optional text masks, applied to the visible widget, never the panel."""
from PIL import Image,ImageFilter,ImageChops


def paint(im,w,draw):
    mode=w.get('textEffect','none')
    if mode=='none':draw(im);return
    outline=mode in ('outline','both');shadow=mode in ('shadow','both')
    radius=w.get('outlineSize',1) if outline else 0
    dx=w.get('shadowX',1) if shadow else 0;dy=w.get('shadowY',1) if shadow else 0
    left=max(radius,-dx);right=max(radius,dx);top=max(radius,-dy);bottom=max(radius,dy)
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
    if shadow:
        color=Image.new('RGBA',im.size,w.get('shadowColor','#000000'));color.putalpha(alpha)
        im.alpha_composite(color,(dx,dy))
    if outline:
        color=Image.new('RGBA',im.size,w.get('outlineColor','#000000'))
        color.putalpha(alpha.filter(ImageFilter.MaxFilter(2*radius+1)))
        im.alpha_composite(color)
    im.alpha_composite(layer)
