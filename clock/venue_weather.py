"""Optional outdoor readings. Keep venue lookups off the score and playback threads."""
import math
import threading
from urllib.parse import urlencode
from . import weather
from .sports import scoreboard_game, game_time


def fetch(key):
    lat,lon,hour=key
    fields='temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code,is_day,precipitation'
    query=dict(latitude=lat,longitude=lon,temperature_unit='fahrenheit',wind_speed_unit='mph',
               timezone='UTC',timeformat='unixtime',forecast_days=8 if hour else 1)
    if hour:query['hourly']=fields+',precipitation_probability'
    else:query['current']=fields
    data=weather.get_json('https://api.open-meteo.com/v1/forecast?'+urlencode(query))
    if hour:
        series=data['hourly']
        idx=series['time'].index(hour)
        row={k:v[idx] for k,v in series.items() if isinstance(v,list) and idx<len(v)}
    else:row=data['current']
    out={}
    for field,name,low,high in (('temperature_2m','tempF',-160,160),('relative_humidity_2m','humidity',0,100),
                                ('wind_speed_10m','windMph',0,300),('precipitation_probability','chance',0,100),
                                ('precipitation','rainMm',0,2000),('weather_code','weatherCode',0,99)):
        value=row.get(field)
        if type(value) in (int,float) and low<=value<=high:
            out[name]=round(value,1) if name=='rainMm' else math.floor(value+.5)
    if 'weatherCode' in out:
        out['weatherDay']=bool(row.get('is_day',1))
        out['weather']=weather.condition(out['weatherCode'],out['weatherDay'])[0]
    if 'tempF' not in out:raise ValueError('No outdoor temperature for this time.')
    return out


def targets(view,scores,now):
    for w in view['widgets']:
        if (w['type']!='scoreboard' or not w.get('scoreboardOutdoor') or w.get('hidden') or
            w.get('scoreboardHideWeather') or not w.get('scoreboardDetails',True) or w.get('scoreboardLayout') in ('classic','compact')):
            continue
        game=scoreboard_game(w,scores,now)
        if not game or game['state']=='post' or game.get('withdrawn'):continue
        info=game.get('info',{})
        if 'venueLat' not in info or 'venueLon' not in info:continue
        hour=0
        if game['state']=='pre':
            start=game_time(game)
            if not now<=start<now+7*86400:continue
            hour=int((start+1800)//3600)*3600
        yield w,game,(info['venueLat'],info['venueLon'],hour)


class VenueWeather:
    def __init__(self,now,blocked):
        self.now=now
        self.blocked=blocked
        self.cache={}
        self.retry={}
        self.busy=False
        self.next_request=0
        self.fetch=fetch

    def refresh(self,view,scores):
        now=self.now()
        if self.busy or self.blocked() or now<self.next_request:return
        for _,_,key in targets(view,scores,now):
            if now<self.retry.get(key,0):continue
            self.busy=True
            self.next_request=now+30
            self.retry[key]=now+180
            if len(self.retry)>96:self.retry.pop(min(self.retry,key=self.retry.get))
            def work():
                try:
                    if self.blocked():return
                    result=self.fetch(key)
                    if self.blocked():return
                    self.cache[key]=(self.now(),result)
                    if len(self.cache)>64:self.cache.pop(min(self.cache,key=lambda k:self.cache[k][0]))
                    self.retry[key]=self.now()+(3600 if key[2] else 600)
                except (OSError,KeyError,ValueError,TypeError,IndexError,AttributeError):
                    pass  # Retain a dated reading briefly, then fall back to the game feed.
                finally:self.busy=False
            threading.Thread(target=work,name='clock-venue-weather',daemon=True).start()
            return

    def view(self,view,scores):
        if not self.cache:return scores
        now=self.now()
        readings={}
        for w,game,key in targets(view,scores,now):
            cached=self.cache.get(key)
            if not cached:continue
            stamp,info=cached
            ttl=3600 if key[2] else 600
            if 0<=now-stamp<ttl*3:
                readings[w['id']]=dict(id=game['id'],state=game['state'],date=game.get('date'),
                    info=dict(info,weatherStale=now-stamp>=ttl))
        return dict(scores,_venue=readings) if readings else scores
