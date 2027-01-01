"""Optional, bounded ESPN team-logo cache. Never fetch a user-supplied URL."""
import hashlib
import io
import logging
import os
import re
import threading
import time
from functools import lru_cache
from pathlib import Path
from urllib.request import Request,build_opener,HTTPRedirectHandler
from .provider_limits import limits
from PIL import Image,ImageOps
from .config import LEAGUES,atomic_json,read_json
from .countdown import logo_team
from .sports import scoreboard_game,selected_games
from .image_resize import fit_image

LOGO_URL=re.compile(r'https://a\.espncdn\.com/i/teamlogos/[A-Za-z0-9_/-]+\.png')


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None


class TeamLogos:
    def __init__(self,root,now=time.time,fetch=None,team_list=None):
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True);self.now=now;self.fetch=fetch or self.download
        self.team_list=team_list
        self.blocked=lambda:False
        self.failures={}
        self.index=read_json(self.root/'index.json',{});self.busy=False;self.next_check={};self.lock=threading.RLock();self.suspended=False
        self.revision=0
        self.present=self._present()
        self.rescan_at=self.now()+60

    @staticmethod
    def download(url):
        with limits.open('logos',build_opener(NoRedirect).open,Request(url,headers={'User-Agent':'TurtleClockFPP/2.8'})) as r:raw=r.read(262145)
        if len(raw)>262144:raise ValueError('Team logo exceeds 256 KiB.')
        return raw

    def _present(self):
        with os.scandir(self.root) as entries:
            return {item.name[:-4] for item in entries if item.name.endswith('.png') and item.is_file()}

    def available(self):
        with self.lock:return {key:value['hash'] for key,value in self.index.items() if key in self.present and re.fullmatch(r'(nfl|nba|nhl|ncaaf|mlb)_[0-9]{1,8}',key)}

    def version(self,league,team):
        with self.lock:return self.index.get(league+'_'+team,{}).get('hash')

    @lru_cache(maxsize=4)
    def _read(self,key,version):
        with Image.open(self.root/(key+'.png')) as im:return im.convert('RGBA')

    def versions(self):
        with self.lock:return {key:value['hash'] for key,value in self.index.items()}

    @lru_cache(maxsize=16)
    def _fit(self,key,version,width,height):return fit_image(self._read(key,version),width,height,'contain')

    def fitted(self,league,team,width,height):
        key=league+'_'+team
        version=self.version(league,team)
        if not version:return None
        try:return self._fit(key,version,width,height)
        except (OSError,ValueError):return None

    def refresh(self,config,scores,force=False):
        if not force and (not config.get('enabled') or self.suspended):return False
        jobs=[];selected=[];picks=[]
        for w in config['widgets']:
            if w.get('hidden'):continue
            if pick:=logo_team(w):picks.append(pick)
            games=[]
            if w['type']=='scoreboard' and w.get('scoreboardLogos',True):
                game=scoreboard_game(w,scores,self.now())
                if game:games.append((w['scoreboardLeague'],game))
                else:
                    team=scores.get('_teams',{}).get(w['scoreboardLeague'],{}).get(w.get('scoreboardTeam'))
                    if team:games.append((w['scoreboardLeague'],dict(home=team,away=team)))
            elif w['type']=='ticker' and w.get('source')=='espn' and w.get('sportsLogos'):
                games.extend((league,g) for league in w['leagues'] for g in selected_games(w,league,scores.get(league,[]))[:40])
            for league,game in games:
                for side in (game['away'],game['home']):
                    priority=(side['id']==w.get('scoreboardTeam') or side['id'] in w.get('teams',{}).get(league,[]))
                    (selected if priority else jobs).append((league,side))
        return self.request(selected+jobs,force,picks)

    def request(self,teams,force=False,picks=()):
        # Editor selections are resolved against the server's own team list.
        # A stopped clock permits preview, but show takeover blocks every lane.
        if self.blocked() or (self.suspended and not force):return False
        jobs={}
        # A saved countdown needs no live game. Resolve a missing/expired
        # logo in the existing worker, never in the rendering thread.
        if self.team_list:
            for league,ident in picks:
                if league in LEAGUES and isinstance(ident,str) and re.fullmatch(r'[0-9]{1,8}',ident):
                    jobs[league+'_'+ident]=None
                if len(jobs)>=256:break
        for league,team in teams:
            ident=team.get('id','');url=team.get('logo','')
            if (league not in LEAGUES or not isinstance(ident,str) or not re.fullmatch(r'[0-9]{1,8}',ident)
                    or not isinstance(url,str) or not LOGO_URL.fullmatch(url)):continue
            key=league+'_'+ident
            if not jobs.get(key):jobs[key]=url
            if len(jobs)>=256:break
        if not jobs:return False
        with self.lock:
            if self.busy:return False
            now=self.now()
            if now>=self.rescan_at:
                self.present=self._present()
                self.rescan_at=now+60
            jobs=[(key,url) for key,url in jobs.items() if now>=self.next_check.get(key,0) and (key not in self.index or now-self.index[key].get('at',0)>7*86400 or key not in self.present)][:8]
            if not jobs:return False
            self.busy=True
        def work():
            catalogs={};changed=False
            try:
                for key,url in jobs:
                    if self.blocked() or (self.suspended and not force):break
                    try:
                        if url is None:
                            league,ident=key.split('_')
                            if league not in catalogs:
                                catalogs[league]={t['id']:t.get('logo','') for t in self.team_list(league)}
                            url=catalogs[league].get(ident,'')
                            if not isinstance(url,str) or not LOGO_URL.fullmatch(url):raise ValueError('No team logo available.')
                            if self.blocked() or (self.suspended and not force):break
                        raw=self.fetch(url)
                        if self.blocked() or (self.suspended and not force):break
                        if len(raw)>262144:raise ValueError('Team logo is too large.')
                        with Image.open(io.BytesIO(raw)) as source:
                            if source.width*source.height>1048576 or max(source.size)>1024 or source.format not in ('PNG','JPEG','WEBP'):raise ValueError('Unsupported team logo.')
                            logo=fit_image(ImageOps.exif_transpose(source).convert('RGBA'),128,128,'contain')
                        stream=io.BytesIO();logo.save(stream,'PNG');data=stream.getvalue()
                        if len(data)>65536:raise ValueError('Prepared logo is too large.')
                        temp=self.root/(key+'.tmp');temp.write_bytes(data);os.chmod(temp,0o660);os.replace(temp,self.root/(key+'.png'))
                        with self.lock:
                            self.next_check.pop(key,None);self.failures.pop(key,None)
                            self.index[key]=dict(at=self.now(),hash=hashlib.sha256(data).hexdigest()[:16])
                            self.present.add(key);self.revision+=1;changed=True
                            while len(self.index)>256:
                                victim=min((k for k in self.index if k not in {j[0] for j in jobs}),key=lambda k:self.index[k].get('at',0))
                                self.index.pop(victim);self.present.discard(victim);(self.root/(victim+'.png')).unlink(missing_ok=True)
                    except Exception:
                        # Defer only attempted downloads. Abbreviations remain usable.
                        with self.lock:
                            attempts=min(7,self.failures.get(key,0)+1)
                            self.failures[key]=attempts
                            self.next_check[key]=self.now()+min(3600,60*2**(attempts-1))
                            if len(self.next_check)>256:
                                victim=min(self.next_check,key=self.next_check.get)
                                self.next_check.pop(victim);self.failures.pop(victim,None)
                # The sole writer publishes each image immediately. Flush the
                # index once per batch without blocking readers on SD card I/O.
                if changed:
                    try:atomic_json(self.root/'index.json',self.index,compact=True)
                    except OSError as exc:logging.warning('Team logo index: %s',exc)
            finally:
                with self.lock:self.busy=False
        threading.Thread(target=work,name='clock-team-logos',daemon=True).start();return True
