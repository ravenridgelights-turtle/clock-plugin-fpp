"""Private, content-addressed outline faces. Only OTS output reaches FreeType."""
import base64
import hashlib
import os
from pathlib import Path
import re
import secrets
import subprocess
import tempfile
import threading
import time

from PIL import ImageFont
from . import fonts
from .storage import require_space, MIB

LIMIT=4*MIB
MAX_FACES=24
CHUNK=196608


def sanitize(source,target):
    try:
        result=subprocess.run(['/usr/bin/ots-sanitize',str(source),str(target)],stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=8,check=False)
    except FileNotFoundError as exc:
        raise ValueError('Font import needs opentype-sanitizer. Update the plugin dependencies in FPP.') from exc
    except (OSError,subprocess.TimeoutExpired) as exc:
        raise ValueError('Font validation could not finish.') from exc
    if result.returncode or not target.is_file() or not 0<target.stat().st_size<=LIMIT:
        raise ValueError('The font failed OpenType validation or exceeds 4 MiB.')


def describe(path):
    try:
        face=ImageFont.truetype(str(path),24)
        family,style=face.getname()
        if fonts.usable(face):
            label=' '.join((family+' '+style).split())[:85]
            if label:return label
    except (OSError,ValueError,RuntimeError):pass
    raise ValueError('Choose a text font with Latin letters, numbers and punctuation.')


def register(path,label):
    key='os_'+path.stem[:12]
    if key in fonts.FONT_FILES and fonts.FONT_FILES[key]!=str(path):
        raise ValueError('Font identifier is already in use.')
    name=f'{label} · {path.stem[:6]}'
    fonts.FONT_FILES[key]=fonts.FONT_FILES[key+'Crisp']=str(path)
    fonts.FACE_INFO[key]=(name,'regular')
    fonts.FAMILIES[name]=dict(id=key,name=name,source='Uploaded font',styles=dict(regular=key))
    fonts.FONTS.add(key)
    return key


class UserFonts:
    def __init__(self,data):
        self.root=Path(data)/'fonts'
        self.lock=threading.Lock()
        self.pending=None
        if not self.root.is_dir() or self.root.is_symlink():return
        for file in self.root.glob('.incoming-*'):
            if file.is_file() and not file.is_symlink():file.unlink(missing_ok=True)
        for path in self.files()[:MAX_FACES]:
            try:
                if path.stat().st_size<=LIMIT and hashlib.sha256(path.read_bytes()).hexdigest()==path.stem:
                    register(path,describe(path))
            except (OSError,ValueError):continue

    def files(self):
        return sorted(p for p in self.root.iterdir() if re.fullmatch('[a-f0-9]{64}[.](ttf|otf)',p.name)
                      and not p.is_symlink() and p.is_file())

    def upload(self,request,reserve,blocked):
        if blocked():raise ValueError('Font uploads pause during playback.')
        size,offset=request.get('size'),request.get('offset')
        if type(size)!=int or not 12<=size<=LIMIT or type(offset)!=int or not 0<=offset<size:
            raise ValueError('Upload a TTF or OTF file up to 4 MiB.')
        try:chunk=base64.b64decode(request.get('data'),validate=True)
        except (TypeError,ValueError) as exc:raise ValueError('Invalid font upload.') from exc
        if len(chunk)!=min(size-offset,CHUNK):raise ValueError('Invalid font block size.')
        with self.lock:
            if self.root.is_symlink():raise ValueError('Invalid font directory.')
            self.root.mkdir(exist_ok=True)
            if offset==0:
                if chunk[:4] not in (b'\x00\x01\x00\x00',b'OTTO'):raise ValueError('Select a single TTF or OTF face.')
                require_space(self.root,size+LIMIT,reserve)
                if self.pending:self.pending[1].unlink(missing_ok=True)
                with tempfile.NamedTemporaryFile(dir=self.root,prefix='.incoming-',delete=False) as f:
                    self.pending=(secrets.token_hex(16),Path(f.name),size,time.monotonic())
            elif not self.pending or request.get('token')!=self.pending[0]:
                raise ValueError('Restart this upload. Another file was selected.')
            token,path,total,start=self.pending
            if (time.monotonic()-start>120 or size!=total or path.is_symlink() or
                    not path.is_file() or path.stat().st_size!=offset):
                raise ValueError('Restart the expired or incomplete font upload.')
            with path.open('ab') as stream:stream.write(chunk)
            if offset+len(chunk)<size:return dict(token=token)
            self.pending=None
            try:
                with tempfile.TemporaryDirectory(dir=self.root) as tmp:
                    clean=Path(tmp)/'output'
                    if blocked():raise ValueError('Font uploads pause during playback.')
                    sanitize(path,clean)
                    raw=clean.read_bytes()
                    suffix='.otf' if raw.startswith(b'OTTO') else '.ttf'
                    final=self.root/(hashlib.sha256(raw).hexdigest()+suffix)
                    if final.is_symlink():raise ValueError('Invalid font destination.')
                    if not final.exists() and len(self.files())>=MAX_FACES:
                        raise ValueError('The controller already has 24 uploaded fonts.')
                    label=describe(clean)
                    if blocked():raise ValueError('Font uploads pause during playback.')
                    os.chmod(clean,0o640)
                    os.replace(clean,final)
                    return dict(font=register(final,label))
            finally:path.unlink(missing_ok=True)
