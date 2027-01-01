"""Optional outdoor readings. Keep venue lookups off the score and playback threads."""
import math
import re
import threading
import unicodedata
from urllib.parse import urlencode
from . import weather
from .game_info import coordinates, short, strings, obj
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


# Open-Meteo reports full admin names. ESPN often sends postal abbreviations.
REGIONS={
    'US':dict(zip('AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY PR'.split(),
        'Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|District of Columbia|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming|Puerto Rico'.split('|'))),
    'AU':dict(zip('ACT NSW NT QLD SA TAS VIC WA'.split(),
        'Australian Capital Territory|New South Wales|Northern Territory|Queensland|South Australia|Tasmania|Victoria|Western Australia'.split('|'))),
    'CA':dict(zip('AB BC MB NB NL NS NT NU ON PE QC SK YT'.split(),
        'Alberta|British Columbia|Manitoba|New Brunswick|Newfoundland and Labrador|Nova Scotia|Northwest Territories|Nunavut|Ontario|Prince Edward Island|Quebec|Saskatchewan|Yukon'.split('|')))
}


def normalized(value):
    words=unicodedata.normalize('NFKD',short(value,80)).casefold()
    return re.sub('[^a-z0-9]','',re.sub(r'\bst\.? ', 'saint ',words))


def location(info):
    if 'venueLat' in info and 'venueLon' in info:
        point=coordinates(dict(latitude=info['venueLat'],longitude=info['venueLon']))
        if point:return point['venueLat'],point['venueLon']
    city=short(info.get('city'))
    region=short(info.get('venueRegion')).upper()
    country=short(info.get('venueCountry')).upper()
    country={'USA':'US','UNITED STATES':'US','UNITED STATES OF AMERICA':'US',
             'CAN':'CA','CANADA':'CA','UK':'GB','UNITED KINGDOM':'GB','MEX':'MX','MEXICO':'MX',
             'AUSTRALIA':'AU','AUS':'AU','ENGLAND':'GB','GERMANY':'DE','GER':'DE','DEU':'DE','BRAZIL':'BR',
             'BRA':'BR','SPAIN':'ES','ESP':'ES','FRANCE':'FR','FRA':'FR','IRELAND':'IE','IRL':'IE'}.get(country,country)
    if not country:
        matches=[code for code in ('US','CA') if region in REGIONS[code]]
        if len(matches)==1:country=matches[0]
    if not (len(normalized(city))>=2 and re.fullmatch('[A-Z]{2}',country)):return
    region=REGIONS.get(country,{}).get(region,region)
    postal=short(info.get('venueZip'),12)
    if not region and not postal and country in REGIONS:return
    # A text key is resolved only by the worker, never by a frame or API reader.
    return (city,region,country,postal),None


def resolve(address):
    city,region,country,postal=address
    query=urlencode(dict(name=city,count=10,language='en',format='json',countryCode=country))
    data=weather.get_json('https://geocoding-api.open-meteo.com/v1/search?'+query)
    matches=set()
    exact=set()
    for raw in strings(obj(data).get('results'))[:10]:
        row=obj(raw)
        if (row.get('country_code')!=country or normalized(row.get('name'))!=normalized(city)
                or (region and normalized(row.get('admin1'))!=normalized(region))
                or not short(row.get('feature_code','PPL')).startswith('PPL')):continue
        point=coordinates(row)
        if not point:continue
        xy=(point['venueLat'],point['venueLon'])
        if postal and postal in strings(row.get('postcodes')):exact.add(xy)
        if region or (not postal and row.get('feature_code')=='PPLC'):matches.add(xy)
    choices=exact or matches
    if len(choices)!=1:raise ValueError('No unambiguous venue city.')
    return choices.pop()


def enabled(w):
    return (w['type']=='scoreboard' and w.get('scoreboardOutdoor') is True and not w.get('hidden')
            and not w.get('scoreboardHideWeather') and w.get('scoreboardDetails',True)
            and w.get('scoreboardLayout') not in ('classic','compact') and w.get('h',40)>=40)


def targets(view,scores,now):
    for w in view['widgets']:
        if not enabled(w):continue
        game=scoreboard_game(w,scores,now)
        if not game or game['state']=='post' or game.get('withdrawn') or game.get('stale'):continue
        mode=w.get('scoreboardInfo','auto')
        if mode=='rotate':
            from .game_info import DEFAULT_PAGES
            if 'weather' not in w.get('scoreboardPages',{}).get(game['state'],DEFAULT_PAGES.get(game['state'],[])):continue
        elif mode=='auto':
            if w.get('scoreboardLayout')!='adaptive' and game['state']=='in':continue
        elif mode!='weather' and '{weather}' not in w.get('scoreboardMessage','').lower():continue
        info=game.get('info',{})
        point=location(info)
        if not point:continue
        hour=0
        if game['state']=='pre':
            start=game_time(game)
            if not now<=start<now+7*86400:continue
            hour=int((start+1800)//3600)*3600
        yield w,game,(*point,hour)


class VenueWeather:
    def __init__(self,now,blocked):
        self.now=now
        self.blocked=blocked
        self.cache={}
        self.retry={}
        self.places={}
        self.busy=False
        self.pending=None
        self.guard=threading.Lock()
        self.next_request=0
        self.fetch=fetch

    def settings_changed(self,widgets):
        # A city lookup can be in flight during Save. Stop before requesting
        # the forecast if the user turned off or removed that scoreboard.
        with self.guard:
            if self.pending and not any(w['id']==self.pending and enabled(w) for w in widgets):
                self.pending=None

    def refresh(self,view,scores):
        now=self.now()
        if self.busy or self.blocked() or now<self.next_request:return
        for w,_,key in targets(view,scores,now):
            if now<self.retry.get(key,0):continue
            with self.guard:
                if self.busy or self.blocked() or now<self.next_request:return
                self.pending=w['id']
                self.busy=True
                self.next_request=now+30
            self.retry[key]=now+180
            if len(self.retry)>96:self.retry.pop(min(self.retry,key=self.retry.get))
            def work():
                try:
                    if self.blocked() or not self.pending:return
                    lat,lon,hour=key
                    by_city=lon is None
                    if by_city:
                        if lat not in self.places:
                            self.places[lat]=resolve(lat)
                            if len(self.places)>96:self.places.pop(next(iter(self.places)))
                        lat,lon=self.places[lat]
                        if self.blocked() or not self.pending:return
                    result=dict(self.fetch((lat,lon,hour)),weatherSource='city' if by_city else 'stadium')
                    if self.blocked() or not self.pending:return
                    self.cache[key]=(self.now(),result)
                    if len(self.cache)>64:self.cache.pop(min(self.cache,key=lambda k:self.cache[k][0]))
                    self.retry[key]=self.now()+(3600 if key[2] else 600)
                except (OSError,KeyError,ValueError,TypeError,IndexError,AttributeError):
                    pass  # Retain a dated reading briefly, then fall back to the game feed.
                finally:
                    with self.guard:
                        self.pending=None
                        self.busy=False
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
                    info=dict(info,weatherAt=int(stamp),weatherStale=now-stamp>=ttl))
        return dict(scores,_venue=readings) if readings else scores
