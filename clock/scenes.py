"""Only one scene renders; durations count visible monotonic time."""


def available(scene,config):
    # Only consult snapshots already collected by the service. No file or
    # network reads, polling or changes to score command subscriptions.
    mode=scene.get('availability')
    if mode=='weather':return config.get('_weather',{}).get('temp') is not None
    if mode in ('game','live'):
        from .sports import scoreboard_game
        for w in scene['widgets']:
            if w.get('hidden') or w['type']!='scoreboard':continue
            game=scoreboard_game(w,config.get('_scores',{}),config.get('_wallTime'))
            if game and not game.get('withdrawn') and (mode!='live' or game['state']=='in'):return True
        return False
    return True


class ScenePlayer:
    def __init__(self):
        self.current=None;self.remaining=0;self.elapsed=0;self.last_at=None;self.signature=None
        self.pool=[];self.phase=None;self.mode='single';self.error=''

    def reset(self):
        self.signature=None;self.last_at=None

    def choose(self,config,at,solar=None,visible=False):
        mode=config.get('playMode','single');automatic=mode=='cycle' and config['dayNight']['enabled']
        phase=(solar or {}).get('phase') if automatic else None
        from .birthdays import upcoming
        import time
        active=bool(upcoming(config,config.get('_wallTime',time.time()))) if any(s.get('birthdayOnly') for s in config['scenes']) else False
        scenes=[s for s in config['scenes'] if not s.get('birthdayOnly') or active]
        if mode=='single':pool=[s for s in scenes if s['id']==config['singleScene'] and s['enabled']]
        else:
            eligible=[s for s in scenes if s['enabled'] and (not automatic or (phase and s[phase]))]
            pool=[s for s in eligible if s.get('availability')!='fallback' and available(s,config)]
            if not pool:pool=[s for s in eligible if s.get('availability')=='fallback']
        self.error=''
        if not pool:
            self.error=((solar or {}).get('error') or 'Waiting for FPP solar times.') if automatic and not phase else (
                'No enabled '+str(phase)+' scenes. Enable a scene for this period.' if automatic else 'No enabled scene is selected for playback.')
        signature=(mode,config['singleScene'] if mode=='single' else '',automatic,phase,tuple((s['id'],s['duration']) for s in pool))
        self.pool=pool;self.phase=phase;self.mode=mode
        if signature!=self.signature or self.current not in [s['id'] for s in pool]:
            self.current=pool[0]['id'] if pool else None
            self.remaining=pool[0]['duration'] if pool else 0
            self.last_at=None;self.elapsed=0;self.signature=signature
        return self.advance(at,visible)

    def advance(self,at,visible=False):
        pool=self.pool;mode=self.mode
        if self.last_at is not None:self.elapsed+=max(0,at-self.last_at)
        if mode=='cycle' and len(pool)>1 and self.last_at is not None:
            self.remaining-=max(0,at-self.last_at)
            if self.remaining<=0:
                # A delayed process can skip whole rotations without an
                # unbounded loop or compressing every missed scene to a frame.
                total=sum(s['duration'] for s in pool)
                debt=(-self.remaining)%total
                index=next(i for i,s in enumerate(pool) if s['id']==self.current)
                while True:
                    index=(index+1)%len(pool);duration=pool[index]['duration']
                    if debt<duration:
                        self.current=pool[index]['id'];self.remaining=duration-debt;self.elapsed=debt;break
                    debt-=duration
        self.last_at=at if visible and pool else None
        return self.current

    def timing(self,at):
        scene=next((s for s in self.pool if s['id']==self.current),None)
        elapsed=self.elapsed+(max(0,at-self.last_at) if self.last_at is not None else 0)
        return elapsed,scene['duration'] if scene and self.mode=='cycle' and len(self.pool)>1 else None

    def snapshot(self,at):
        scene=next((s for s in self.pool if s['id']==self.current),None)
        remaining=None
        if scene and self.mode=='cycle' and len(self.pool)>1:remaining=max(0,self.remaining-(max(0,at-self.last_at) if self.last_at is not None else 0))
        elapsed=self.elapsed+(max(0,at-self.last_at) if self.last_at is not None else 0)
        return dict(elapsed=elapsed,id=self.current,name=scene['name'] if scene else '',mode=self.mode,phase=self.phase,
                    remaining=remaining,duration=scene['duration'] if scene else None,error=self.error,
                    pool=[dict(id=s['id'],name=s['name'],duration=s['duration']) for s in self.pool])
