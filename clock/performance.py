"""Bounded frame pacing and asynchronous read-only FPP status/model checks."""
import copy
import threading
import time
from collections import deque


class Resources:
 """Read only this service's cgroup counters, at most once per second."""
 def __init__(self,now=time.monotonic,path=None):
  self.now=now;self.path=path;self.next_read=0;self.previous=None;self.value={}
 def snapshot(self):
  if self.now()<self.next_read:return dict(self.value)
  self.next_read=self.now()+1
  try:
   from pathlib import Path
   if self.path is None:
    entry=next(line.split(':',2)[2] for line in Path('/proc/self/cgroup').read_text().splitlines() if line.startswith('0::'))
    # A cgroup namespace can present / here. Neither path is user supplied.
    candidate=Path('/sys/fs/cgroup')/entry.lstrip('/')
    self.path=candidate if (candidate/'cpu.stat').is_file() else Path('/sys/fs/cgroup')
   path=Path(self.path);stats={k:int(v) for k,v in (line.split() for line in (path/'cpu.stat').read_text().splitlines())}
   quota,period=(path/'cpu.max').read_text().split();limit=None if quota=='max' else int(quota)/int(period)
   value=dict(cpuLimitPercent=round(limit*100,1) if limit is not None else None,cpuThrottledPeriods=stats.get('nr_throttled',0),cpuThrottledPercent=0)
   current=(self.now(),stats.get('throttled_usec',0),stats.get('usage_usec',0))
   if self.previous and current[0]>self.previous[0]:
    span=(current[0]-self.previous[0])*1e6
    value['cpuThrottledPercent']=round(max(0,(current[1]-self.previous[1])/span*100),1)
    value['cpuUsedPercent']=round(max(0,(current[2]-self.previous[2])/span*100),1)
   self.previous=current;self.value=value
  except (OSError,ValueError,StopIteration):pass
  return dict(self.value)


class FramePacer:
 """Pace steady frames, never amortize a scene-load spike into later frames."""
 def __init__(self,now=time.monotonic,budget=.45):
  self.now=now;self.budget=budget;self.cpu=0;self.render_cpu=0;self.wall=0;self.output=0;self.frames=deque(maxlen=120);self.sent=deque(maxlen=120);self.samples=deque(maxlen=12);self.prepare=0;self.prepare_cpu=0;self.backpressure=False;self.resources=Resources(now);self.last_resource={}
 def observe(self,cpu,wall,output=0,accepted=True,changed=True,output_cpu=0):
  self.samples.append((max(0,cpu+output_cpu),max(0,wall),max(0,output),max(0,cpu)))
  def usual(index):
   values=sorted(row[index] for row in self.samples);return values[min(len(values)-1,int((len(values)-1)*.75))]
  self.cpu=usual(0);self.wall=usual(1);self.output=usual(2);self.render_cpu=usual(3);self.frames.append(self.now());self.backpressure=changed and not accepted
  if accepted and changed:self.sent.append(self.now())
 def preparation(self,wall,cpu=0):self.prepare=max(0,wall);self.prepare_cpu=max(0,cpu)
 def refresh_resources(self):
  self.last_resource=self.resources.snapshot();cap=self.last_resource.get('cpuLimitPercent')
  self.budget=min(.45,cap/100*.8) if cap and cap>0 else .45
 def interval(self,target):return max(1/target,self.cpu/max(.01,self.budget),(self.wall+self.output)*1.02)
 def snapshot(self,target):
  now=self.now()
  def recent(items):return [t for t in items if 0<=now-t<=5]
  def gaps(items):
   # Nearest rank, measured across adjacent observations in the same window.
   values=sorted((b-a)*1000 for a,b in zip(items,items[1:]))
   if not values:return 0,0
   return round(values[(95*len(values)-1)//100],1),round(values[-1],1)
  def rate(items):return round((len(items)-1)/(items[-1]-items[0]),1) if len(items)>1 and items[-1]>items[0] else 0
  rendered=recent(self.frames);sent=recent(self.sent);limit=1/self.interval(target)
  render95,renderMax=gaps(rendered);sent95,sentMax=gaps(sent)
  reason='target'
  if self.backpressure:reason='FPP buffer busy'
  elif limit<target*.9:reason='render CPU budget' if self.cpu/max(.01,self.budget)>=(self.wall+self.output)*1.02 else 'frame handoff' if self.output>self.wall else 'render time'
  return dict(targetFPS=target,renderFPS=rate(rendered),outputFPS=rate(sent),frameMilliseconds=round((self.wall+self.output)*1000,2),renderMilliseconds=round(self.wall*1000,2),renderCPUMilliseconds=round(self.render_cpu*1000,2),frameCPUMilliseconds=round(self.cpu*1000,2),sendMilliseconds=round(self.output*1000,2),prepareMilliseconds=round(self.prepare*1000,2),prepareCPUMilliseconds=round(self.prepare_cpu*1000,2),effectiveLimit=round(limit,1),limiting=reason,renderGapSamples=max(0,len(rendered)-1),outputGapSamples=max(0,len(sent)-1),
              p95RenderGapMilliseconds=render95,maxRenderGapMilliseconds=renderMax,
              p95OutputGapMilliseconds=sent95,maxOutputGapMilliseconds=sentMax,cpuBudgetPercent=round(self.budget*100,1),**self.last_resource)


class PlaybackDiagnostics:
    """Passive measurements from existing state changes and accepted frames."""
    def __init__(self):
        self.scene = self.last = self.paused = None
        self.summary = {}

    def state(self, previous, state, now, frames):
        if state != 'running':
            self.scene = self.last = None
        if state == 'paused' and previous == 'running':
            self.paused = (now, frames)
        elif state != 'paused':
            self.paused = None

    def resume(self, now, frames, idle_since):
        # Sample before requesting a new frame. Exclude the initial startup hold.
        if self.paused is not None:
            start, count = self.paused
            self.summary.update(lastPauseSeconds=round(now-start,2),
                                lastIdleSeconds=round(now-idle_since,2),
                                framesWhilePaused=max(0,frames-count))
            self.paused = None

    def accepted(self, scene, now):
        if self.scene and self.scene != scene:
            self.summary.update(sceneSwitches=self.summary.get('sceneSwitches',0)+1,
                                lastSwitchGapMilliseconds=round((now-self.last)*1000,1))
        self.scene, self.last = scene, now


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
 def mark_active(self,name):
  with self.lock:
   if self.name==name and self.model is not None:self.model=dict(self.model,isActive=1)
 def snapshot(self,name):
  with self.lock:
   if self.status is None or self.now()-self.status_at>2.5:raise RuntimeError(self.error or 'Waiting for a fresh FPP playback status.')
   model=copy.deepcopy(self.model) if name==self.name and self.now()-self.model_at<=4 else None
   return copy.deepcopy(self.status),model
