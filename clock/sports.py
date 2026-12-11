"""Optional ESPN scoreboards, cached per league, independent of team filters."""
import copy
import json
import logging
import threading
import time
from datetime import datetime
from urllib.request import Request, urlopen

from .config import LEAGUES, atomic_json, read_json, zone


def espn_widgets(config):
    return [w for w in config['widgets'] if w['type'] == 'ticker' and w.get('source') == 'espn']


def get_json(base, league, resource):
    url = base.rstrip('/') + '/' + LEAGUES[league] + '/' + resource
    request = Request(url, headers={'User-Agent': 'TurtleClock/1.1 (FPP personal scoreboard)'})
    with urlopen(request, timeout=8) as response:
        raw = response.read(1048577)
    if len(raw) > 1048576:
        raise ValueError('ESPN response is too large.')
    result = json.loads(raw)
    if not isinstance(result, dict):
        raise ValueError('Invalid ESPN response.')
    return result


def teams_from(data):
    result = {}
    for sport in data.get('sports', []):
        for league in sport.get('leagues', []):
            for item in league.get('teams', []):
                team = item.get('team', {})
                ident = str(team.get('id', ''))
                if ident.isdigit() and len(ident) <= 8:
                    result[ident] = dict(id=ident, name=str(team.get('displayName', ident))[:100],
                                        abbreviation=str(team.get('abbreviation', ident))[:12])
    if not result:
        raise ValueError('ESPN did not return a team list.')
    return sorted(result.values(), key=lambda t: t['name'])


def games_from(data):
    if not isinstance(data.get('events'), list):
        raise ValueError('ESPN did not return a scoreboard.')
    result = []
    for event in data['events'][:100]:
        competitions = event.get('competitions', [])
        if not competitions:
            continue
        competition = competitions[0]
        sides = competition.get('competitors', [])
        home = next((t for t in sides if t.get('homeAway') == 'home'), None)
        away = next((t for t in sides if t.get('homeAway') == 'away'), None)
        if home is None or away is None:
            continue
        def side(item):
            team = item.get('team', {})
            return dict(id=str(team.get('id', ''))[:8], abbreviation=str(team.get('abbreviation', '?'))[:12],
                        score=str(item.get('score', '0'))[:8])
        status = competition.get('status', event.get('status', {})).get('type', {})
        result.append(dict(id=str(event.get('id', ''))[:40], date=str(event.get('date', ''))[:40],
                           home=side(home), away=side(away), state=status.get('state', 'pre'),
                           detail=str(status.get('shortDetail', status.get('description', '')))[:80]))
    return result


class Sports:
    def __init__(self, path, now=time.time, fetch=None, base='https://site.api.espn.com/apis/site/v2/sports'):
        self.path, self.now = path, now
        self.fetch = fetch or (lambda league, resource: get_json(base, league, resource))
        self.cache = read_json(path, {})
        self.lock = threading.RLock()
        self.busy = False
        self.next_check = {}
        self.errors = {}

    def team_list(self, league):
        if league not in LEAGUES:
            raise ValueError('Choose NFL, NBA or NHL.')
        with self.lock:
            cache = self.cache.get(league, {}).get('teams', {})
            if cache and self.now()-cache.get('at', 0) < 7*86400:
                return copy.deepcopy(cache['value'])
        try:
            value = teams_from(self.fetch(league, 'teams'))
            with self.lock:
                self.cache.setdefault(league, {})['teams'] = dict(at=self.now(), value=value)
                atomic_json(self.path, self.cache)
            return value
        except Exception:
            if cache:
                return copy.deepcopy(cache['value'])
            raise ValueError('ESPN team list is unavailable. Try again later.') from None

    def current(self):
        with self.lock:
            now = self.now()
            return {league: copy.deepcopy(entry['scores']['value']) for league, entry in self.cache.items()
                    if 'scores' in entry and now-entry['scores'].get('at', 0) <= 600}

    def refresh(self, config, force=False):
        leagues = list(dict.fromkeys(k for w in espn_widgets(config) for k in w['leagues']))
        with self.lock:
            if self.busy or not leagues or (not force and not config['enabled']):
                return False
            now = self.now()
            due = [k for k in leagues if now >= self.next_check.get(k, self.cache.get(k, {}).get('scores', {}).get('at', 0)+120)]
            if not due:
                return False
            self.busy = True
            for k in due:
                self.next_check[k] = now+120
        def work():
            try:
                for league in due:
                    try:
                        value = games_from(self.fetch(league, 'scoreboard'))
                        with self.lock:
                            self.cache.setdefault(league, {})['scores'] = dict(at=self.now(), value=value)
                            self.errors.pop(league, None)
                            atomic_json(self.path, self.cache)
                    except Exception as exc:
                        with self.lock:
                            self.errors[league] = league.upper()+' scores unavailable; old scores expire after ten minutes.'
                        logging.warning('ESPN %s: %s', league, type(exc).__name__)
            finally:
                with self.lock:
                    self.busy = False
        threading.Thread(target=work, name='clock-espn', daemon=True).start()
        return True

    def error(self):
        with self.lock:
            return ' '.join(self.errors.values())


def ticker_text(w, scores, tz):
    entries = []
    for league in w.get('leagues', ['nfl']):
        label = league.upper()
        if league not in scores:
            entries.append(label+' · ESPN UNAVAILABLE')
            continue
        selected = set(w.get('teams', {}).get(league, []))
        games = [g for g in scores[league] if not selected or g['home']['id'] in selected or g['away']['id'] in selected]
        if not games:
            entries.append(label+' · NO GAMES IN CURRENT SCOREBOARD'+(' FOR SELECTED TEAMS' if selected else ''))
        for game in games[:40]:
            away, home = game['away'], game['home']
            if game['state'] == 'pre':
                when = game['detail']
                try:
                    date = datetime.fromisoformat(game['date'].replace('Z', '+00:00')).astimezone(zone(tz))
                    when = date.strftime('%a %m/%d %I:%M%p').replace(' 0', ' ')
                except ValueError:
                    pass
                entries.append(f"{label} {away['abbreviation']} @ {home['abbreviation']} · {when}")
            else:
                entries.append(f"{label} {away['abbreviation']} {away['score']} - {home['abbreviation']} {home['score']} · {game['detail']}")
    if w.get('text'):
        entries.insert(0, w['text'])
    # Fixed upper bound also limits the cached raster strip.
    return '   |   '.join(entries)[:1800]
