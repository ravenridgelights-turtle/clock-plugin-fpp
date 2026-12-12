"""FPP scheduler solar anchors, using FPP's location and system time zone.

Solar mathematics adapted from FalconChristmas/fpp v10.5 src/SunRise.cpp.
Copyright 2007 Stephen R. Schmitt; subsequent work Copyright 2020 Cyrus Rahman.
You may use or modify this source code in any way you find useful, provided
that you agree that the author(s) have no warranty, obligations or liability.
You must determine the suitability of this source code for your use.
Redistributions of this source code must retain this copyright notice.
"""
import math
import struct
import threading
from datetime import datetime, timedelta, timezone
from functools import lru_cache

from .config import system_zone, zone


def _position(day):
    century=day/36525+1
    l=2*math.pi*((.779072+.00273790931*day)%1)
    g=2*math.pi*((.993126+.00273777850*day)%1)
    v=.39785*math.sin(l)-.01000*math.sin(l-g)+.00333*math.sin(l+g)-.00021*century*math.sin(l)
    u=1-.03349*math.cos(g)-.00014*math.cos(2*l)+.00008*math.cos(l)
    w=-.00010-.04129*math.sin(2*l)+.03211*math.sin(g)+.00104*math.sin(2*l-g)-.00035*math.sin(2*l+g)-.00008*century*math.sin(g)
    s=w/math.sqrt(u-v*v)
    ra=l+math.atan(s/math.sqrt(1-s*s))
    s=v/math.sqrt(u)
    return ra,math.atan(s/math.sqrt(1-s*s))


def _interpolate(a,b,c,p):
    first=b-a;second=c-b-first
    return a+p*(2*first+second*(2*p-1))


def calculate(latitude,longitude,noon,civil=False):
    """The scheduler's three-point, 24-hour SunRise search, queried at noon."""
    offset=noon/86400+2440587.5-2451545-.5
    points=[list(_position(offset+i*.5)) for i in range(3)]
    for i in (1,2):
        if points[i][0]<=points[i-1][0]: points[i][0]+=2*math.pi
    sidereal=(15*(6.697374558+.06570982441908*offset+math.remainder(offset,1)*24+12+.000026*(offset/36525)**2)+longitude)/360
    sidereal=(sidereal%1)*2*math.pi
    k1=15*math.pi/180*1.0027379
    sine=math.sin(math.radians(latitude));cosine=math.cos(math.radians(latitude))
    horizon=math.cos(math.radians(96 if civil else 90.833))
    previous=points[0];rise=None;setting=None
    for k in range(24):
        # FPP uses a float interpolation fraction, with double calculations.
        p=struct.unpack('f',struct.pack('f',(k+1)/24))[0]
        current=[_interpolate(points[0][i],points[1][i],points[2][i],p) for i in (0,1)]
        ha0=sidereal-previous[0]+k*k1;ha2=sidereal-current[0]+(k+1)*k1
        mid=(previous[1]+current[1])/2
        def altitude(dec,ha): return sine*math.sin(dec)+cosine*math.cos(dec)*math.cos(ha)-horizon
        v0=altitude(previous[1],ha0);v2=altitude(current[1],ha2)
        if (v0<0)!=(v2<0):
            v1=altitude(mid,(ha0+ha2)/2)
            a=2*v2-4*v1+2*v0;b=4*v1-3*v0-v2;discriminant=b*b-4*a*v0
            if discriminant>=0:
                if abs(a)<1e-15: fraction=-v0/b if b else -1
                else:
                    root=math.sqrt(discriminant);fraction=(-b+root)/(2*a)
                    if not 0<=fraction<=1: fraction=(-b-root)/(2*a)
                if 0<=fraction<=1:
                    event=int(noon+(k+fraction-12)*3600)
                    if v0<0<v2: rise=event
                    if v0>0>v2: setting=event
        previous=current
    return rise,setting


@lru_cache(maxsize=32)
def anchors(day,latitude,longitude,tz):
    local=datetime.fromisoformat(day).replace(hour=12,tzinfo=zone(tz))
    official=calculate(latitude,longitude,local.timestamp())
    civil=calculate(latitude,longitude,local.timestamp(),True)
    events={};fallback=False
    for key,event in zip(('SunRise','SunSet','Dawn','Dusk'),(*official,*civil)):
        rising=key in ('SunRise','Dawn')
        if event is None or datetime.fromtimestamp(event,zone(tz)).date()!=local.date():
            # Same conventional fallback as FPP's ScheduleEntry::GetTimeFromSun.
            event=int(local.replace(hour=8 if rising else 20).timestamp());fallback=True
        events[key]=event
    return events,fallback


class Solar:
    def __init__(self,fpp,now):
        self.fpp,self.now=fpp,now
        self.lock=threading.RLock();self.coordinates=None;self.fetched=0;self.next_read=0
        self.busy=False;self.error='';self.timezone=system_zone()

    def refresh(self,settings,enabled,force=False):
        needs=settings['dayStart']!='time' or settings['nightStart']!='time'
        with self.lock:
            if self.busy or (not force and (not enabled or not needs or self.now()<self.next_read)): return False
            self.busy=True;self.next_read=self.now()+300
        def work():
            try:
                latitude,longitude=self.fpp.solar_settings()
                with self.lock:
                    self.coordinates=(latitude,longitude);self.fetched=self.now();self.error='';self.timezone=system_zone()
            except Exception:
                with self.lock:
                    self.error='FPP location unavailable. Set Latitude and Longitude in FPP Settings, then refresh solar times.'
                    self.next_read=self.now()+30
            finally:
                with self.lock:self.busy=False
        threading.Thread(target=work,name='clock-solar',daemon=True).start()
        return True

    def snapshot(self,settings,now=None):
        now=self.now() if now is None else now
        with self.lock:
            coords=self.coordinates if now-self.fetched<=86400 else None
            error=self.error;tz=self.timezone
        local=datetime.fromtimestamp(now,timezone.utc).astimezone(zone(tz))
        needs=settings['dayStart']!='time' or settings['nightStart']!='time'
        if not needs:error=''
        result=dict(phase=None,timezone=tz,events={},error=error,fetchedAt=self.fetched,
                    latitude=coords[0] if coords else None,longitude=coords[1] if coords else None)
        if needs and coords is None:
            result['error']=error or 'Waiting for FPP Latitude/Longitude to calculate dawn and dusk.'
            return result
        timeline=[];fallback=False
        for delta in (-1,0,1):
            day=local.date()+timedelta(days=delta)
            events,polar=anchors(day.isoformat(),*coords,tz) if needs else ({},False)
            fallback|=polar
            if delta==0: result['events']=dict(events)
            for period in ('day','night'):
                key=settings[period+'Start']
                if key=='time':
                    hour,minute=map(int,settings[period+'Time'].split(':'))
                    event=datetime(day.year,day.month,day.day,hour,minute,tzinfo=zone(tz)).timestamp()
                else: event=events[key]
                event+=settings[period+'Offset']*60
                timeline.append((event,period))
                if delta==0:result['events'][period]=event
        previous=[item for item in timeline if item[0]<=now]
        result['phase']=max(previous)[1] if previous else None
        if fallback and not result['error']:result['error']='No solar event on this date; using FPP’s 08:00/20:00 polar fallback.'
        if error and coords:result['error']='Using the last FPP location. '+error
        return result
