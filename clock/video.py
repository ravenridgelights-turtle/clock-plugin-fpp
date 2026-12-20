"""One on-demand, single-threaded video decoder with a single latest-frame slot."""
import base64
import copy
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image
from . import storage
from .config import atomic_json,read_json,number,choice
from .image_resize import fit_image

EXTS=('.mp4','.mkv','.webm','.mov','.avi','.m4v','.ts')
MAX_UPLOAD=(1<<33)-1  # 11 octal size digits in a portable ustar header


def url(value):
    value=str(value).strip()
    if not value:return ''
    p=urlsplit(value)
    if len(value)>2048 or p.scheme.lower() not in ('http','https','rtsp','rtsps') or not p.hostname or any(ord(c)<32 for c in value):raise ValueError('Use an HTTP(S) video URL or RTSP stream address.')
    return value


class Video:
    def __init__(self,root,media=None,now=time.monotonic):
        self.reserve=storage.DEFAULT_RESERVE
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True);self.media=Path(media) if media else self.root;self.now=now;self.lock=threading.RLock();self.index=read_json(self.root/'index.json',{});self.job=None
        self.proc=None;self.worker=None;self.generation=0;self.key=None;self.latest=None;self.error='';self.frame_at=0;self.preview_until=0;self.active=False;self.retry_at=0;self.failed_key=None;self.resolved={}
        for p in self.root.glob('*.part'):p.unlink(missing_ok=True)
    def files(self,all_files=False,used=()):
        with self.lock:entries=list(self.index.items())
        return self._files(entries,all_files,used)
    def _files(self,entries,all_files,used):
        result=[]
        for ident,entry in entries:
            path=self.root/(ident+entry['ext'])
            if path.is_file():
                row=dict(id=ident,name=entry['name'],size=entry['size'],source='upload')
                if all_files:
                    try:row.update(modified=int(path.stat().st_mtime),folder=entry.get('folder',''),favorite=entry.get('favorite',False))
                    except OSError:continue
                    for key in ('width','height','duration'):
                        if key in entry:row[key]=entry[key]
                result.append(row)
        if self.media.is_dir():
            for path in sorted(self.media.iterdir()):
                if path.is_symlink() or not path.is_file() or path.suffix.lower() not in EXTS:continue
                try:stat=path.stat()
                except OSError:continue
                row=dict(id='fpp:'+path.name,name=path.name,size=stat.st_size,source='fpp')
                if all_files:row['modified']=int(stat.st_mtime)
                result.append(row)
        return result if all_files else result[:128]+[v for v in result[128:] if v['id'] in used]
    def path(self,ident):
        if ident.startswith('fpp:'):
            name=ident[4:]
            if Path(name).name!=name or '\\' in name or name in ('.','..'):raise ValueError('Choose a video from FPP’s Videos list.')
            p=self.media/name
        elif re.fullmatch('[a-f0-9]{32}',ident or '') and ident in self.index:p=self.root/(ident+self.index[ident]['ext'])
        else:raise ValueError('Choose an uploaded or FPP video.')
        if not p.is_file() or p.is_symlink() or p.suffix.lower() not in EXTS:raise ValueError('That video is unavailable.')
        return str(p)
    def export_part(self,ident,offset):
        # Only locally uploaded media. A shared FPP path or URL is never read here.
        if not isinstance(ident,str) or not re.fullmatch('[a-f0-9]{32}',ident):
            raise ValueError('Select an uploaded video.')
        with self.lock:
            path=Path(self.path(ident))
            item=self.index[ident]
            size=path.stat().st_size
            if not 0<size<=MAX_UPLOAD or type(offset)!=int or not 0<=offset<size:
                raise ValueError('Invalid video backup range.')
            with path.open('rb') as source:
                source.seek(offset)
                data=source.read(min(262144,size-offset))
            return dict(size=size,name=item['name'],ext=item['ext'],data=base64.b64encode(data).decode())

    def begin(self,name,size):
        name=str(name)[:150];size=number(size,1,MAX_UPLOAD,'Video upload size',True);ext=Path(name).suffix.lower()
        if ext not in EXTS:raise ValueError('Choose an MP4, WebM, MKV, MOV, AVI, M4V or TS video.')
        with self.lock:
            if self.job and self.now()-self.job['at']<300:raise ValueError('Finish or cancel the current video upload.')
            storage.require_space(self.root,size+storage.MIB,self.reserve)
            if self.job:Path(self.job['path']).unlink(missing_ok=True)
            token=os.urandom(16).hex();path=self.root/(token+'.part');path.touch();self.job=dict(token=token,path=str(path),name=name,size=size,received=0,ext=ext,at=self.now(),digest=hashlib.sha256())
            return dict(token=token)
    def part(self,token,offset,data):
        with self.lock:
            job=self.job
            if not job or job['token']!=token or self.now()-job['at']>300:raise ValueError('Video upload expired.')
            if offset!=job['received'] or not isinstance(data,str) or len(data)>180000:raise ValueError('Invalid video chunk.')
            try:raw=base64.b64decode(data,validate=True)
            except ValueError:raise ValueError('Invalid video chunk.') from None
            if not raw or offset+len(raw)>job['size']:raise ValueError('Invalid video chunk size.')
            try:
                storage.require_space(self.root,job['size']-offset+storage.MIB,self.reserve)
                with open(job['path'],'ab') as f:f.write(raw)
            except (ValueError,OSError):
                Path(job['path']).unlink(missing_ok=True);self.job=None
                raise
            job['digest'].update(raw)
            job['received']+=len(raw);job['at']=self.now();return dict(received=job['received'])
    def finish(self,token):
        with self.lock:
            job=self.job
            if not job or job['token']!=token or job['received']!=job['size']:raise ValueError('Complete the video upload first.')
            try:
                check=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height:format=duration','-of','json',job['path']],capture_output=True,timeout=8,check=True)
                probe=json.loads(check.stdout)
                stream=probe['streams'][0]
                if stream['width']*stream['height']>2097152:raise ValueError('Use video up to 1920 × 1080. A small panel-sized clip needs much less CPU.')
                ident=job['digest'].hexdigest()[:32]
                known=self.index.get(ident,{})
                ext=known.get('ext',job['ext'])
                dest=self.root/(ident+ext)
                created=not dest.exists()
                if created:os.replace(job['path'],dest)
                else:Path(job['path']).unlink(missing_ok=True)
                updated=dict(self.index)
                details=dict(known,name=known.get('name',job['name']),ext=ext,size=job['size'],width=stream['width'],height=stream['height'])
                try:duration=float(probe.get('format',{}).get('duration',0))
                except (ValueError,TypeError):duration=0
                if 0<duration<1e9:details['duration']=round(duration,3)
                updated[ident]=details
                try:atomic_json(self.root/'index.json',updated)
                except Exception:
                    if created:dest.unlink(missing_ok=True)
                    raise
                self.index=updated
                return dict(id=ident,files=self.files(used=[ident]),duplicate=not created)
            except (OSError,ValueError,KeyError,IndexError,subprocess.SubprocessError) as exc:
                Path(job['path']).unlink(missing_ok=True);raise ValueError('Could not read this video. Check that FFmpeg is installed and use a complete video file.') from exc
            finally:self.job=None
    def cancel(self,token):
        with self.lock:
            if self.job and self.job['token']==token:Path(self.job['path']).unlink(missing_ok=True);self.job=None
        return {}
    def remove(self,ident,config):
        if any(w.get('videoFile')==ident for s in config['scenes'] for w in s['widgets']):raise ValueError('Remove this video from saved scenes before deleting it.')
        with self.lock:
            if ident not in self.index:raise ValueError('Only clips uploaded to Turtle Clock can be deleted here.')
            path=self.path(ident)
            updated=dict(self.index);updated.pop(ident)
            atomic_json(self.root/'index.json',updated);self.index=updated
            Path(path).unlink(missing_ok=True)
            return self.files()
    def source(self,w,generation):
        if w.get('videoSource','file')=='file':return self.path(w.get('videoFile',''))
        source=url(w.get('videoUrl',''));p=urlsplit(source)
        if p.hostname in ('youtube.com','www.youtube.com','m.youtube.com','youtu.be','www.youtu.be'):
            cached=self.resolved.get(source)
            if cached and self.now()-cached[0]<900:return cached[1]
            proc=subprocess.Popen(['yt-dlp','--ignore-config','--no-playlist','--no-warnings','--no-cache-dir','--socket-timeout','5','-f','worst[vcodec!=none][height<=480]/worst[vcodec!=none]','--get-url','--',source],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
            with self.lock:
                if generation!=self.generation:proc.kill();proc.wait();return ''
                self.proc=proc
            try:out,_=proc.communicate(timeout=12)
            except subprocess.TimeoutExpired:proc.kill();proc.communicate();raise ValueError('YouTube resolver timed out. A direct video URL can be used instead.')
            direct=out.decode().splitlines()
            if proc.returncode or not direct:raise ValueError('YouTube could not be resolved by the installed yt-dlp version. Use a direct video URL or update yt-dlp.')
            source=url(direct[0]);self.resolved[w['videoUrl']]=(self.now(),source)
            if len(self.resolved)>16:self.resolved.pop(min(self.resolved,key=lambda k:self.resolved[k][0]))
        return source
    def stop(self):
        with self.lock:
            self.generation+=1;proc=self.proc;self.proc=None;self.key=None;self.latest=None;self.active=False
            if proc and proc.poll() is None:
                try:proc.kill()
                except ProcessLookupError:pass
    def show(self,w,fps,preview=False):
        if preview:self.preview_until=self.now()+3
        if not w:self.stop();return
        width,height=w['w'],w['h'];scale=min(1,(65536/(width*height))**.5);size=(max(1,int(width*scale)),max(1,int(height*scale)));fps=min(20,max(1,fps));key=(w['id'],w.get('videoSource','file'),w.get('videoFile'),w.get('videoUrl'),w.get('videoLoop',True),w.get('videoLive',False),w.get('videoStart',0),w.get('fit','contain'),size,fps)
        with self.lock:
            if key==self.key:return
            if self.worker and self.worker.is_alive():self.stop();return
            if key==self.failed_key and self.now()<self.retry_at:return
            self.stop();self.key=key;generation=self.generation;self.active=True;self.error=''
        def work():
            proc=None
            try:
                source=self.source(w,generation)
                if not source:return
                live=w.get('videoLive',False);args=['ffmpeg','-hide_banner','-loglevel','error','-nostdin','-max_alloc','33554432','-max_pixels','2097152','-threads','1','-filter_threads','1','-filter_complex_threads','1','-probesize','1048576','-analyzeduration','2000000']
                if source.startswith(('rtsp://','rtsps://')):args+=['-rtsp_transport','tcp','-timeout','5000000']
                elif source.startswith(('http://','https://')):args+=['-rw_timeout','5000000']
                if not live:
                    args+=['-re']
                    if w.get('videoLoop',True):args+=['-stream_loop','-1']
                    if w.get('videoStart'):args+=['-ss',str(w['videoStart'])]
                aspect='increase' if w.get('fit')=='cover' else 'decrease';fit=f'scale={size[0]}:{size[1]}:force_original_aspect_ratio={aspect}:flags=bilinear,'+ (f'crop={size[0]}:{size[1]}' if aspect=='increase' else f'pad={size[0]}:{size[1]}:(ow-iw)/2:(oh-ih)/2')
                if w.get('fit')=='stretch':fit=f'scale={size[0]}:{size[1]}:flags=bilinear'
                args+=['-i',source,'-map','0:v:0','-an','-sn','-dn','-vf',f'fps={fps},'+fit,'-threads','1','-pix_fmt','rgb24','-f','rawvideo','pipe:1']
                proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,bufsize=0)
                with self.lock:
                    if generation!=self.generation:proc.kill();return
                    self.proc=proc
                count=size[0]*size[1]*3
                while generation==self.generation:
                    chunks=bytearray()
                    while len(chunks)<count:
                        part=proc.stdout.read(count-len(chunks))
                        if not part:break
                        chunks.extend(part)
                    if len(chunks)!=count:break
                    frame=Image.frombytes('RGB',size,bytes(chunks)).convert('RGBA')
                    with self.lock:
                        if generation!=self.generation:break
                        self.latest=frame;self.frame_at=self.now()
                if generation==self.generation and (proc.poll() not in (None,0) or self.latest is None):raise ValueError('Video source could not be decoded. Check its URL, availability and format.')
            except (OSError,ValueError,subprocess.SubprocessError) as exc:
                with self.lock:
                    if generation==self.generation:self.error=str(exc)[:180] if isinstance(exc,ValueError) else 'Video decoder unavailable. Check FFmpeg / yt-dlp installation.';self.retry_at=self.now()+30;self.failed_key=key;self.key=None
            finally:
                if proc:
                    if proc.poll() is None:proc.kill()
                    proc.wait()
                    if proc.stdout:proc.stdout.close()
                with self.lock:
                    if generation==self.generation:self.active=False;self.proc=None
        self.worker=threading.Thread(target=work,name='clock-video',daemon=True);self.worker.start()
    def frame(self,w):
        with self.lock:frame=self.latest
        return fit_image(frame,w['w'],w['h'],w.get('fit','contain')) if frame is not None else None
    def snapshot(self):
        with self.lock:return dict(active=self.active,error=self.error,frameAt=self.frame_at)
