"""FPP's published local overlay-buffer protocol; never map output channels.

FPP 10.5/10.6: width:uint32, height:uint32, flags:uint32, packed RGB.
Bit 0 means a complete frame is ready; FPP clears it after consuming it.
The producer waits for that acknowledgement instead of overwriting a frame
while FPP is copying it. Release/acquire atomics keep the header/data ordered
on ARM. The daemon owns, allocates and unlinks the buffer, not this client.
"""
import ctypes
import mmap
import os
from pathlib import Path
import stat
import struct
import time
from functools import lru_cache

HEADER=struct.Struct('=III')
PREFIX='FPP-Model-Overlay-Buffer-'


@lru_cache(maxsize=1)
def atomics():
    lib=ctypes.CDLL('libatomic.so.1')
    load=getattr(lib,'__atomic_load_4');load.argtypes=(ctypes.c_void_p,ctypes.c_int);load.restype=ctypes.c_uint32
    store=getattr(lib,'__atomic_store_4');store.argtypes=(ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int);store.restype=None
    return lib,load,store


class SharedFrame:
    def __init__(self,root,name,size,now=time.monotonic):
        self.path=Path(root)/(PREFIX+name.replace('/','_'));self.size=tuple(size);self.now=now
        self.mapping=None;self.fd=None;self.flag=None;self.submitted=0;self.consumed=0;self.pending=False;self.pending_at=0
        self.atomic_lib,self.load,self.store=atomics()
        try:
            self.fd=os.open(self.path,os.O_RDWR|os.O_CLOEXEC|os.O_NOFOLLOW)
            info=os.fstat(self.fd);self.identity=(info.st_dev,info.st_ino);self.length=info.st_size
            expected=HEADER.size+self.size[0]*self.size[1]*3
            if not stat.S_ISREG(info.st_mode) or not expected<=self.length<=expected+16:raise ValueError('FPP overlay buffer size does not match the RGB model.')
            self.mapping=mmap.mmap(self.fd,self.length,access=mmap.ACCESS_WRITE)
            width,height,flags=HEADER.unpack_from(self.mapping)
            if (width,height)!=self.size or ((flags>>8)&255) not in (0,3):raise ValueError('FPP overlay buffer format does not match the RGB model.')
            self.flag=ctypes.c_uint32.from_buffer(self.mapping,8);self.pointer=ctypes.addressof(self.flag)
        except Exception:
            self.close();raise
    def flags(self):return self.load(self.pointer,2)  # __ATOMIC_ACQUIRE
    def valid(self):
        if self.mapping is None:return False
        try:
            info=os.stat(self.path,follow_symlinks=False);opened=os.fstat(self.fd)
            width,height,flags=HEADER.unpack_from(self.mapping) if info.st_size==opened.st_size==self.length else (0,0,0)
            return self.identity==(info.st_dev,info.st_ino) and (width,height)==self.size and ((flags>>8)&255) in (0,3)
        except (OSError,ValueError):return False
    def acknowledge(self):
        if self.pending and not self.flags()&1:
            self.pending=False;self.consumed+=1;return True
        return False
    def ready(self):
        if not self.valid():raise ValueError('FPP replaced or resized its overlay buffer.')
        self.acknowledge()
        return not self.flags()&1
    def write(self,data):
        if len(data)!=self.size[0]*self.size[1]*3:raise ValueError('Wrong RGB frame length.')
        if not self.valid():raise ValueError('FPP replaced or resized its overlay buffer.')
        flags=self.flags();self.acknowledge()
        if flags&1:return False
        self.mapping[HEADER.size:HEADER.size+len(data)]=data
        self.store(self.pointer,flags|1,3)  # __ATOMIC_RELEASE; publish only a whole frame
        self.pending=True;self.pending_at=self.now();self.submitted+=1;return True
    def close(self):
        self.flag=None
        if self.mapping is not None:self.mapping.close();self.mapping=None
        if self.fd is not None:os.close(self.fd);self.fd=None
