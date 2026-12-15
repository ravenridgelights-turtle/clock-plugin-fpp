"""Bounded widget color, transform and backdrop-aware blending controls."""
import math
from PIL import Image,ImageChops
from .widget_effects import transform

MODES=('normal','add','screen','multiply','difference','lighten','darken','overlay')


def motion(w,elapsed):
 t=min(1,max(0,elapsed)/w.get('layerSeconds',5))
 if w.get('layerLoop',True):t=(max(0,elapsed)/w.get('layerSeconds',5))%1
 if not w.get('layerAnimate'):t=0
 lerp=lambda key,end,default:w.get(key,default)+(w.get(end,w.get(key,default))-w.get(key,default))*t
 return tuple(math.floor(x+.5) for x in (lerp('layerScale','layerScaleEnd',100)*2.56,lerp('layerRotate','layerRotateEnd',0),lerp('layerX','layerXEnd',0)*w['w']/100,lerp('layerY','layerYEnd',0)*w['h']/100))


def apply(im,w,elapsed):
 if w.get('chromaKey'):
  rgb=im.convert('RGB');key=Image.new('RGB',im.size,w.get('chromaColor','#000000'));r,g,b=ImageChops.difference(rgb,key).split();mask=ImageChops.lighter(ImageChops.lighter(r,g),b).point(lambda v:255 if v>w.get('chromaTolerance',0) else 0);im=im.copy();im.putalpha(ImageChops.multiply(im.getchannel('A'),mask))
 if w.get('paletteMode','original')!='original' and w.get('colorPalette'):
  colors=[tuple(int(color[i:i+2],16) for i in (1,3,5)) for color in w['colorPalette']]
  def shade(t):
   at=max(0,min(1,t))*(len(colors)-1);i=min(len(colors)-1,int(at));j=min(len(colors)-1,i+1);return tuple(math.floor(a+(b-a)*(at-i)+.5) for a,b in zip(colors[i],colors[j]))
  if w['paletteMode']=='tint':rgb=ImageChops.multiply(im.convert('RGB'),Image.new('RGB',im.size,colors[0]))
  elif w['paletteMode']=='horizontal':
   strip=Image.new('RGB',(im.width,1));strip.putdata([shade(x/max(1,im.width-1)) for x in range(im.width)]);rgb=ImageChops.multiply(im.convert('RGB').convert('L').convert('RGB'),strip.resize(im.size))
  else:
   rgb=im.convert('RGB').convert('L').convert('RGB').point([shade(v/255)[c] for c in range(3) for v in range(256)])
  rgb.putalpha(im.getchannel('A'));im=rgb
 hue=w.get('layerHue',0);sat=w.get('layerSaturation',100)/100;br=w.get('layerBrightness',100)/100;contrast=w.get('layerContrast',0)/100+1
 if hue or sat!=1 or br!=1 or contrast!=1:
  co=math.cos(hue*math.pi/180);si=math.sin(hue*math.pi/180);grey=(.299,.587,.114)
  rotation=((.299+.701*co+.168*si,.587-.587*co+.330*si,.114-.114*co-.497*si),(.299-.299*co-.328*si,.587+.413*co+.035*si,.114-.114*co+.292*si),(.299-.300*co+1.250*si,.587-.588*co-1.050*si,.114+.886*co-.203*si))
  matrix=[]
  for row in rotation:matrix.extend([(grey[i]*(1-sat)+row[i]*sat)*br*contrast for i in range(3)]+[128*(1-contrast)])
  rgb=im.convert('RGB').convert('RGB',tuple(matrix));rgb.putalpha(im.getchannel('A'));im=rgb
 opacity=w.get('layerOpacity',100)
 if opacity!=100:im=im.copy();im.putalpha(im.getchannel('A').point(lambda v:math.floor(v*opacity/100+.5)))
 scale,angle,dx,dy=motion(w,elapsed)
 if scale!=256 or angle%360 or dx or dy or w.get('layerFlipX') or w.get('layerFlipY'):
  im=transform(im,-scale if w.get('layerFlipX') else scale,-scale if w.get('layerFlipY') else scale,angle=angle,dx=dx,dy=dy)
 return im


def blend(frame,tile,position,mode='normal'):
 if mode=='normal':frame.alpha_composite(tile,position);return
 x,y=position;back=frame.crop((x,y,x+tile.width,y+tile.height)).convert('RGB');front=tile.convert('RGB')
 operation={'add':ImageChops.add,'screen':ImageChops.screen,'multiply':ImageChops.multiply,'difference':ImageChops.difference,'lighten':ImageChops.lighter,'darken':ImageChops.darker,'overlay':ImageChops.overlay}[mode]
 result=operation(back,front);result.putalpha(tile.getchannel('A'));frame.alpha_composite(result,position)
