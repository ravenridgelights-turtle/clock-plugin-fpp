"""Normalized local images and bounded, predecoded GIF animation sheets."""
import base64
import binascii
import bisect
import hashlib
import io
import json
import math
import os
import re
import secrets
import threading
import time
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageOps, UnidentifiedImageError
from . import storage
from .config import atomic_json, image_id, read_json, scene_widgets, animated, number, choice

from .image_resize import gif_resize,fit_image

MAX_PIXELS = 65536
MAX_BYTES = 350000
MAX_UPLOAD = 8*1024*1024
MAX_SOURCE_PIXELS = 2097152
MAX_DECODE_PIXELS = 64*1024*1024
MAX_SOURCE_FRAMES = 500
MAX_FRAMES = 100
MAX_DURATION = 20000
MAX_SHEET_PIXELS = 1048576
MAX_SHEET_BYTES = 1300000


def grid(count, width):
    columns=max(1,min(count,math.ceil(math.sqrt(count)),2048//width))
    return columns,math.ceil(count/columns)


def animation_info(value, size):
    if not isinstance(value,dict):raise ValueError('Invalid animation bundle.')
    width=number(value.get('width'),1,1024,'Animation width',True)
    height=number(value.get('height'),1,1024,'Animation height',True)
    frames=number(value.get('frames'),2,MAX_FRAMES,'Animation frames',True)
    columns=number(value.get('columns'),1,frames,'Animation columns',True)
    durations=value.get('durations')
    if not isinstance(durations,list) or len(durations)!=frames:raise ValueError('Invalid animation timing.')
    durations=[number(d,20,MAX_DURATION,'Frame duration',True) for d in durations]
    if sum(durations)>MAX_DURATION or width*height>MAX_PIXELS or size!=(columns*width,math.ceil(frames/columns)*height) or size[0]*size[1]>MAX_SHEET_PIXELS:
        raise ValueError('Animation exceeds the prepared image limits.')
    return dict(width=width,height=height,frames=frames,columns=columns,durations=durations)


class Images:
    def __init__(self, root, uploads=None):
        self.reserve=storage.DEFAULT_RESERVE
        self.suspended=False
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True)
        self.pending=Path(uploads) if uploads else self.root/'pending'
        self.pending.mkdir(parents=True,exist_ok=True)
        for path in self.pending.glob('*.part'):path.unlink(missing_ok=True)
        self.lock=threading.RLock();self.index=read_json(self.root/'index.json',{});self.job=None

    def list(self,config=None):
        # The menu is a shortcut. The paginated library exposes the whole collection.
        with self.lock:
            ids=self.index
            if config is not None:
                used={s.get('backgroundImage') for s in config.get('scenes',[config])}
                for w in scene_widgets(config):
                    used.update((w.get('image'),w.get('fallbackImage')))
                    used.update(a.get('fallbackImage') for a in w.get('celebrationCustom',{}).get('widgets',[]))
                    used.update(a.get('image') for a in w.get('celebrationCustom',{}).get('widgets',[]))
                ids=dict.fromkeys(list(self.index)[-96:]+sorted(i for i in used if i and i in self.index))
            return [dict(id=k,**self.index[k]) for k in ids if (self.root/(k+'.png')).is_file()]

    def is_animated(self,ident):
        return bool(self.index.get(ident,{}).get('animation'))

    def moving(self,config):
        return self.is_animated(config.get('backgroundImage')) or any(animated(w) or (w['type']=='image' and self.is_animated(w.get('image'))) for w in config['widgets'] if not w.get('hidden'))

    def validate_layout(self,config):
        for scene in config.get('scenes',[config]):
            count=int(self.is_animated(scene.get('backgroundImage')))+sum(animated(w) or (w['type']=='image' and self.is_animated(w.get('image'))) for w in scene['widgets'] if not w.get('hidden'))
            if count>4:raise ValueError('Use up to four moving widgets per scene, including animated GIF backgrounds, GIF widgets, animated text, tickers and marquees.')

    def upload(self,encoded,name='Image',animation=None,rendering='smooth'):
        if not isinstance(encoded,str) or len(encoded)>470000:raise ValueError('Image is too large. Use the editor uploader.')
        try:raw=base64.b64decode(encoded,validate=True)
        except (binascii.Error,ValueError) as exc:raise ValueError('Could not read that image.') from exc
        if len(raw)>MAX_BYTES:raise ValueError('Image must be smaller than 350 KB. Use the GIF uploader for animations.')
        png,info=self._normalize(raw,256,256,animation,rendering=rendering)
        return self._store(png,info,name)

    def _normalize(self,raw,width,height,animation=None,cancel=lambda:False,rendering='panel',fps=5):
        rendering=choice(rendering,('panel','led','smooth'),'GIF rendering')
        try:
            with Image.open(io.BytesIO(raw)) as source:
                if animation is not None:
                    if source.format!='PNG':raise ValueError('An animation bundle must contain a prepared PNG sheet.')
                    anim=animation_info(animation,source.size)
                    source.load();clean=source.copy();clean.info.clear()
                    stream=io.BytesIO();options={}
                    if source.mode=='P' and 'transparency' in source.info:options['transparency']=source.info['transparency']
                    clean.save(stream,'PNG',**options)
                    png=stream.getvalue()
                    if len(png)>MAX_SHEET_BYTES:raise ValueError('Prepared animation is too large.')
                    return png,dict(width=anim['width'],height=anim['height'],animation=anim,format='GIF',rendering=rendering)
                if source.format=='GIF':return self._gif(source,width,height,cancel,rendering,fps)
                if source.format not in ('PNG','JPEG','WEBP'):raise ValueError('Choose a PNG, JPEG, WebP or GIF image.')
                if source.width*source.height>MAX_PIXELS or max(source.size)>1024:
                    raise ValueError('Image is too large. Use the editor uploader to resize it first.')
                im=ImageOps.exif_transpose(source).convert('RGBA');stream=io.BytesIO();im.save(stream,'PNG')
                return stream.getvalue(),dict(width=im.width,height=im.height)
        except (UnidentifiedImageError,OSError,Image.DecompressionBombError,EOFError) as exc:
            raise ValueError('Could not read that image. Choose a complete, valid image file.') from exc

    def _gif(self,source,width,height,cancel,rendering,fps=5):
        if source.width*source.height>MAX_SOURCE_PIXELS or max(source.size)>2048:
            raise ValueError('Use a GIF up to 2048 pixels per side and 2,097,152 total pixels. A panel-sized GIF works best.')
        deadline=time.monotonic()+60
        # n_frames scans GIF block metadata without decoding every frame. Plan
        # one working size up front; never repeatedly shrink earlier frames.
        estimated=max(1,min(MAX_FRAMES,source.n_frames))
        if rendering=='smooth' or (source.width<=width and source.height<=height):
            factor=min(1,max(width/source.width,height/source.height),1024/source.width,1024/source.height,math.sqrt(MAX_PIXELS/(source.width*source.height)))
            size=(max(1,int(source.width*factor)),max(1,int(source.height*factor)))
        else:
            # Scale-to-fit panel pixels, as in an xLights model render. A
            # square source must retain the panel's full horizontal detail,
            # rather than becoming 64x64 before it is widened to 128x64.
            factor=min(1,1024/width,1024/height,math.sqrt(MAX_PIXELS/(width*height)))
            size=(max(1,int(width*factor)),max(1,int(height*factor)))
        while True:
            columns,rows=grid(estimated,size[0]);pixels=columns*rows*size[0]*size[1]
            if pixels<=MAX_SHEET_PIXELS:break
            scale=math.sqrt(MAX_SHEET_PIXELS/pixels)*.99
            size=(max(1,int(size[0]*scale)),max(1,int(size[1]*scale)))
        frames=[];starts=[];at=0;next_at=0;trimmed=False;decoded=0;last=None
        for index in range(MAX_SOURCE_FRAMES):
            if self.suspended:
                paused=time.monotonic()
                while self.suspended and not cancel():time.sleep(.1)
                deadline+=time.monotonic()-paused
            if cancel():raise ValueError('Image upload cancelled.')
            if time.monotonic()>deadline:raise ValueError('GIF preparation took too long. Use a smaller GIF.')
            if decoded+source.width*source.height>MAX_DECODE_PIXELS:trimmed=True;break
            try:source.seek(index)
            except EOFError:break
            if source.width*source.height>MAX_SOURCE_PIXELS or max(source.size)>2048:raise ValueError('A GIF frame exceeds the source size limit.')
            decoded+=source.width*source.height
            duration=max(20,min(MAX_DURATION,int(source.info.get('duration',100) or 100)))
            # Pillow composites local palettes, transparency and disposal before
            # convert(). Decode once here; playback reads only the prepared PNG.
            if at>=next_at or not frames:
                frame=gif_resize(source.convert('RGBA'),size,rendering)
                frames.append(frame);starts.append(at);next_at=at+1000/fps
            # Keep the final state for a very short multi-frame GIF, instead
            # of turning every sub-200ms animation into a static first frame.
            if len(frames)==1 and index>0:
                last=gif_resize(source.convert('RGBA'),size,rendering)
            at+=duration
            if at>=MAX_DURATION or len(frames)>=MAX_FRAMES:
                at=min(at,MAX_DURATION);trimmed=True;break
        else:trimmed=True
        if not frames:raise ValueError('The GIF contains no readable frames.')
        if len(frames)==1 and last is not None:
            frames.append(last);starts=[0,200];at=max(400,at)
        if len(frames)>1 and at-starts[-1]<20:
            frames.pop();starts.pop()
        if len(frames)==1:
            stream=io.BytesIO();frames[0].save(stream,'PNG')
            return stream.getvalue(),dict(width=frames[0].width,height=frames[0].height,format='GIF',rendering=rendering)
        durations=[max(20,b-a) for a,b in zip(starts,starts[1:]+[at])]
        columns,rows=grid(len(frames),size[0])
        opaque=all(frame.getchannel('A').getextrema()[0]==255 for frame in frames)
        sheet=Image.new('RGB' if opaque else 'RGBA',(columns*size[0],rows*size[1]))
        for i,frame in enumerate(frames):sheet.paste(frame,((i%columns)*size[0],(i//columns)*size[1]))
        # Preserve filtered edge colors. Quantizing every animation back to one
        # 256-color palette erases faint trails even when its source GIF was
        # already indexed. Use a palette only to satisfy the encoded-size cap.
        stream=io.BytesIO();sheet.save(stream,'PNG');png=stream.getvalue()
        if len(png)>MAX_SHEET_BYTES:
            sheet=sheet.quantize(colors=256,method=Image.Quantize.MEDIANCUT if opaque else Image.Quantize.FASTOCTREE)
            stream=io.BytesIO();sheet.save(stream,'PNG');png=stream.getvalue()
        if len(png)>MAX_SHEET_BYTES:raise ValueError('Prepared GIF is too large. Use a smaller GIF.')
        anim=animation_info(dict(width=size[0],height=size[1],frames=len(frames),columns=columns,durations=durations),sheet.size)
        return png,dict(width=size[0],height=size[1],format='GIF',animation=anim,trimmed=trimmed,rendering=rendering)

    def _thumbnail(self,ident,png,info):
        # Existing tiny stills already fit the card. Larger images and filmstrips
        # get a single first frame during upload, never during playback.
        if not info.get('animation') and max(info['width'],info['height'])<=192:return
        target=self.root/(ident+'.thumb.png')
        if target.exists():return
        temp=target.with_suffix('.tmp')
        try:
            with Image.open(io.BytesIO(png)) as source:
                if source.width*source.height>MAX_SHEET_PIXELS:return
                frame=source.crop((0,0,info['width'],info['height']))
                frame.thumbnail((192,192),Image.Resampling.LANCZOS)
                output=io.BytesIO();frame.save(output,'PNG')
            data=output.getvalue()
            storage.require_space(self.root,len(data)+4096,self.reserve)
            temp.write_bytes(data);os.chmod(temp,0o660);os.replace(temp,target)
        except (ValueError,OSError):
            # Optional preview failure cannot invalidate an uploaded image.
            pass
        finally:temp.unlink(missing_ok=True)

    def _store(self,png,info,name):
        signature=png+(json.dumps(info['animation'],sort_keys=True).encode() if info.get('animation') else b'')
        ident=hashlib.sha256(signature).hexdigest()[:32]
        with self.lock:
            # Reserve room for atomic metadata replacement and the normalized file.
            index_path=self.root/'index.json'
            overhead=(index_path.stat().st_size if index_path.exists() else 0)+16384
            storage.require_space(self.root,len(png)+overhead,self.reserve)
            path=self.root/(ident+'.png')
            created=not path.exists()
            if created:
                temp=self.root/(ident+'.tmp')
                try:temp.write_bytes(png);os.chmod(temp,0o660);os.replace(temp,path)
                finally:temp.unlink(missing_ok=True)
            label=re.sub(r'[\x00-\x1f]','',str(name))[:80] or 'Image'
            updated=dict(self.index)
            # Re-importing the same pixels must preserve a user-assigned title and folder.
            previous=updated.get(ident,{})
            updated[ident]=dict(info,name=previous.get('name',label))
            for key in ('folder','favorite'):
                if key in previous:updated[ident][key]=previous[key]
            try:atomic_json(index_path,updated)
            except Exception:
                if created:path.unlink(missing_ok=True)
                raise
            self.index=updated
            self._thumbnail(ident,png,info)
            return dict(id=ident,**self.index[ident],**({'duplicate':True} if not created else {}))

    def begin(self,name,size,width=256,height=256,animation=None,rendering='panel',fps=5):
        fps=choice(fps,(2,5,10,20),'GIF preparation frame rate')
        rendering=choice(rendering,('panel','led','smooth'),'GIF rendering')
        size=number(size,1,MAX_UPLOAD,'GIF upload size',True)
        width=number(width,1,2048,'Image width',True);height=number(height,1,2048,'Image height',True)
        with self.lock:
            if self.job and self.job['state'] in ('uploading','processing'):
                if self.job['state']=='processing' or time.monotonic()-self.job['touched']<300:raise ValueError('An image upload is already in progress.')
                self.job['path'].unlink(missing_ok=True)
            storage.check_staging(self.pending,self.root,size,self.reserve)
            token=secrets.token_hex(16);path=self.pending/(token+'.part');path.touch(mode=0o600)
            self.job=dict(token=token,path=path,state='uploading',received=0,size=size,width=width,height=height,name=str(name)[:80],animation=animation,rendering=rendering,fps=fps,touched=time.monotonic(),cancel=False)
            return dict(token=token,chunkBytes=196608)

    def _job(self,token):
        if not self.job or token!=self.job['token']:raise ValueError('Image upload not found. Start the upload again.')
        return self.job

    def part(self,token,offset,data):
        if not isinstance(data,str) or len(data)>262144:raise ValueError('Image chunk is too large.')
        try:raw=base64.b64decode(data,validate=True)
        except (binascii.Error,ValueError) as exc:raise ValueError('Invalid image chunk.') from exc
        with self.lock:
            job=self._job(token)
            if job['state']!='uploading' or isinstance(offset,bool) or offset!=job['received'] or not raw or offset+len(raw)>job['size']:
                raise ValueError('Unexpected image chunk. Start the upload again.')
            try:
                storage.check_staging(self.pending,self.root,job['size']-offset,self.reserve)
                with job['path'].open('ab') as stream:stream.write(raw)
            except (ValueError,OSError):
                job['path'].unlink(missing_ok=True);job['state']='error';job['error']='Insufficient storage during upload.'
                raise
            job['received']+=len(raw);job['touched']=time.monotonic()
            return dict(received=job['received'],size=job['size'])

    def finish(self,token):
        with self.lock:
            job=self._job(token)
            if job['state']!='uploading' or job['received']!=job['size']:raise ValueError('Image upload is incomplete.')
            job['state']='processing'
        def work():
            try:
                raw=job['path'].read_bytes()
                png,info=self._normalize(raw,job['width'],job['height'],job['animation'],lambda:job['cancel'],job['rendering'],job.get('fps',5))
                if job['cancel']:raise ValueError('Image upload cancelled.')
                result=self._store(png,info,job['name'])
                with self.lock:job.update(state='done',result=result)
            except Exception as exc:
                with self.lock:job.update(state='error',error=str(exc)[:250])
            finally:job['path'].unlink(missing_ok=True)
        threading.Thread(target=work,name='clock-image-upload',daemon=True).start()
        return self.upload_status(token)

    def upload_status(self,token):
        with self.lock:
            job=self._job(token)
            return {k:job[k] for k in ('token','state','received','size','result','error') if k in job}

    def cancel(self,token):
        with self.lock:
            job=self._job(token);job['cancel']=True
            if job['state']=='uploading':job['state']='error';job['error']='Image upload cancelled.';job['path'].unlink(missing_ok=True)
            return dict(cancelled=True)

    def export(self,ident):
        image_id(ident)
        with self.lock:
            if ident not in self.index:raise ValueError('Image not found.')
            return dict(**self.index[ident],id=ident,data=base64.b64encode((self.root/(ident+'.png')).read_bytes()).decode())

    def remove(self,ident,config):
        image_id(ident)
        if config.get('backgroundImage')==ident or any(s.get('backgroundImage')==ident for s in config.get('scenes',[])) or any(ident in (w.get('image'),w.get('fallbackImage')) or any(ident in (a.get('image'),a.get('fallbackImage')) for a in w.get('celebrationCustom',{}).get('widgets',[])) for w in scene_widgets(config)):
            raise ValueError('That image is used in the saved layout. Remove it from the layout and save first.')
        with self.lock:
            updated=dict(self.index);updated.pop(ident,None);atomic_json(self.root/'index.json',updated);self.index=updated
            (self.root/(ident+'.thumb.png')).unlink(missing_ok=True)
            (self.root/(ident+'.png')).unlink(missing_ok=True);self._sheet.cache_clear();self._prepared.cache_clear();self._fitted.cache_clear();self._timeline.cache_clear()

    @lru_cache(maxsize=4)
    def _sheet(self,ident):
        with Image.open(self.root/(ident+'.png')) as source:
            if source.width*source.height>MAX_SHEET_PIXELS:raise ValueError('Image exceeds the decoded memory limit.')
            return source.convert('RGBA')

    @lru_cache(maxsize=16)
    def _timeline(self,ident,fps):
        durations=[max(1000/fps,d) for d in self.index[ident]['animation']['durations']]
        ends=[];total=0
        for duration in durations:total+=duration;ends.append(total)
        return ends,total

    def frame_index(self,ident,elapsed=0,fps=5):
        if not self.is_animated(ident):return 0
        ends,total=self._timeline(ident,max(1,min(20,fps)))
        return min(len(ends)-1,bisect.bisect_right(ends,(max(0,elapsed)*1000+1e-6)%total))

    def fitted(self,ident,width,height,fit='contain',opacity=100,elapsed=0,fps=5,crop=(0,0,0,0)):
        image_id(ident)
        if not ident:return None
        try:return self._fitted(ident,width,height,fit,opacity,self.frame_index(ident,elapsed,fps),tuple(crop))
        except (OSError,ValueError,KeyError):return None

    def prepared_size(self,ident,elapsed,fps,crop):
        image_id(ident)
        return self._prepared(ident,self.frame_index(ident,elapsed,fps),crop).size

    @lru_cache(maxsize=4)
    def _prepared(self,ident,frame,crop):
        # Key before filtering and fitting, keeping the original source immutable.
        im=self._cropped(ident,frame,crop[:4])
        trim,threshold=crop[4:]
        if threshold>=0:
            r,g,b,a=im.split()
            peak=ImageChops.lighter(ImageChops.lighter(r,g),b)
            im.putalpha(ImageChops.multiply(a,peak.point([255 if i>threshold else 0 for i in range(256)])))
        if trim:
            bounds=im.getchannel('A').getbbox()
            if bounds:im=im.crop(bounds)
        return im

    def _cropped(self,ident,frame,crop):
        source=self._sheet(ident);anim=self.index.get(ident,{}).get('animation')
        if anim:
            x=(frame%anim['columns'])*anim['width'];y=(frame//anim['columns'])*anim['height']
            im=source.crop((x,y,x+anim['width'],y+anim['height']))
        else:im=source.copy()
        if any(crop):
            left,top,right,bottom=crop;im=im.crop((int(im.width*left/100),int(im.height*top/100),max(int(im.width*left/100)+1,im.width-int(im.width*right/100)),max(int(im.height*top/100)+1,im.height-int(im.height*bottom/100))))
        return im

    @lru_cache(maxsize=16)
    def _fitted(self,ident,width,height,fit,opacity,frame,crop=(0,0,0,0)):
        im=self._prepared(ident,frame,crop).copy() if len(crop)>4 else self._cropped(ident,frame,crop)
        im=fit_image(im,width,height,fit)
        if opacity<100:im.putalpha(im.getchannel('A').point([round(i*opacity/100) for i in range(256)]))
        return im
