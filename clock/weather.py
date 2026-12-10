"""Optional Open-Meteo requests, off the rendering thread, at ten-minute intervals."""
import json
import urllib.parse
import urllib.request


def get_json(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'TurtleClockFPP/1.0', 'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=8) as r:
        return json.loads(r.read(1024 * 1024))


def search(text):
    text = str(text).strip()
    if not 2 <= len(text) <= 120:
        raise ValueError('Enter a city or postal code (2–120 characters).')
    data = get_json('https://geocoding-api.open-meteo.com/v1/search?' +
                    urllib.parse.urlencode(dict(name=text, count=8, language='en', format='json')))
    return [dict(label=', '.join(filter(None, [p.get('name'), p.get('admin1'), p.get('country')])),
                 latitude=p['latitude'], longitude=p['longitude']) for p in data.get('results', [])]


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
