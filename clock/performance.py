"""Bounded frame pacing and asynchronous read-only FPP status/model checks."""
import copy
import threading
import time
from collections import deque


class FramePacer:
 def __init__(self,now=time.monotonic):self.now=now;self.cpu=0;self.wall=0;self.frames=deque(maxlen=80)
 def observe(self,cpu,wall):
  self.cpu=cpu if not self.frames else self.cpu*.85+cpu*.15;self.wall=wall if not self.frames else self.wall*.85+wall*.15;self.frames.append(self.now())
 def interval(self,target):return max(1/target,self.cpu/.12,self.wall*1.05)
 def snapshot(self,target):
  recent=[t for t in self.frames if self.now()-t<=5];rate=(len(recent)-1)/(recent[-1]-recent[0]) if len(recent)>1 and recent[-1]>recent[0] else 0
  return dict(targetFPS=target,renderFPS=round(rate,1),frameMilliseconds=round(self.wall*1000,1),effectiveLimit=round(1/self.interval(target),1))


class PlayerIO:
 """One worker, no polling while stopped; animation never waits on a status GET."""
 def __init__(self,fpp,now=time.monotonic,wake=None):
  self.fpp=fpp;self.now=now;self.wake=wake or threading.Event();self.lock=threading.RLock();self.busy=False;self.status=None;self.status_at=0;self.model=None;self.model_at=0;self.name='';self.next_check=0;self.error=''
 def refresh(self,enabled,name):
  with self.lock:
   if not enabled or self.busy or self.now()<self.next_check and name==self.name:return False
   self.busy=True;self.next_check=self.now()+1
   need_model=name and (name!=self.name or self.model is None or self.now()-self.model_at>=2)
  def work():
   try:
    status=self.fpp.status()
    with self.lock:self.status=copy.deepcopy(status);self.status_at=self.now();self.error=''
    self.wake.set()
    if need_model:
     model=self.fpp.model(name)
     with self.lock:self.model=model;self.name=name;self.model_at=self.now()
   except Exception as exc:
    with self.lock:self.error=str(exc)
   finally:
    with self.lock:self.busy=False
    self.wake.set()
  threading.Thread(target=work,name='clock-player-read',daemon=True).start();return True
 def snapshot(self,name):
  with self.lock:
   if self.status is None or self.now()-self.status_at>2.5:raise RuntimeError(self.error or 'Waiting for a fresh FPP playback status.')
   model=copy.deepcopy(self.model) if name==self.name and self.now()-self.model_at<=4 else None
   return copy.deepcopy(self.status),model
