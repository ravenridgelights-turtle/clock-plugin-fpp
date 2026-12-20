"""Optional Open-Meteo requests, off the rendering thread, at ten-minute intervals."""
from .provider_limits import limits
import json
import urllib.parse
import urllib.request
import math
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def get_json(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'TurtleClockFPP/1.0', 'Accept': 'application/json'})
    with limits.open('weather',urllib.request.urlopen,req) as r:
        return json.loads(r.read(1024 * 1024))


def search(text):
    text = str(text).strip()
    if not 2 <= len(text) <= 120:
        raise ValueError('Enter a city or postal code (2–120 characters).')
    name, _, region = text.partition(',')
    data = get_json('https://geocoding-api.open-meteo.com/v1/search?' +
                    urllib.parse.urlencode(dict(name=name.strip(), count=30 if region else 8, language='en', format='json')))
    places=[]
    for p in data.get('results', []):
        label=', '.join(filter(None, [p.get('name'), p.get('admin1'), p.get('country')]))
        places.append(dict(label=label,city=p.get('name') or '',region=p.get('admin1') or '',latitude=p['latitude'],longitude=p['longitude'],timezone=valid_zone(p.get('timezone'))))
    if region.strip():
        places.sort(key=lambda item: region.strip().casefold() not in item['label'].casefold())
    return places[:12]


def valid_zone(name):
    if isinstance(name,str) and 0<len(name)<=80:
        try:
            return ZoneInfo(name).key
        except (ValueError, ZoneInfoNotFoundError):
            pass
    return ''


def timezone_at(lat,lon):
    for value,limit in ((lat,90),(lon,180)):
        if type(value) not in (float,int) or not -limit<=value<=limit or not math.isfinite(value):
            raise ValueError('Choose a valid point on the map.')
    query=urllib.parse.urlencode(dict(latitude=lat,longitude=lon,timezone='auto',forecast_days=1,current='temperature_2m'))
    name=valid_zone(get_json('https://api.open-meteo.com/v1/forecast?'+query).get('timezone'))
    if not name:raise ValueError('Time zone not found. The clock zone is unchanged.')
    return name


def fetch(settings):
    query = dict(latitude=settings['latitude'], longitude=settings['longitude'],
                 current='temperature_2m,relative_humidity_2m,apparent_temperature,is_day,weather_code,wind_speed_10m',
                 temperature_unit=settings['units'], wind_speed_unit='mph' if settings['units'] == 'fahrenheit' else 'kmh',
                 timezone='UTC', forecast_days=1)
    data = get_json('https://api.open-meteo.com/v1/forecast?' + urllib.parse.urlencode(query))
    current = data['current']
    return dict(temp=current['temperature_2m'], humidity=current['relative_humidity_2m'],
                wind=current['wind_speed_10m'], code=current['weather_code'], isDay=bool(current['is_day']),
                observed=current['time'], units=settings['units'], label=settings['label'])


def condition(code, is_day=True):
    if code == 0:
        return ('CLEAR', 'sun' if is_day else 'moon')
    if code in (1, 2):
        return ('PARTLY CLOUDY', 'partly')
    if code == 3:
        return ('CLOUDY', 'cloud')
    if code in (45, 48):
        return ('FOG', 'fog')
    if code in (71, 73, 75, 77, 85, 86):
        return ('SNOW', 'snow')
    if code in (95, 96, 99):
        return ('STORM', 'storm')
    if code in (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82):
        return ('RAIN', 'rain')
    return ('UNKNOWN', 'unknown')
