"""Bounded, visual-only football play data. No score or sequence actions."""
import re

from .game_info import obj, short, strings, field_position

LEAGUES=('nfl','ncaaf')
SAMPLES=('kickoff','kickReturn','fieldGoal','rush')
DURATION=6


def enabled(w):
    return (w.get('type')=='scoreboard' and w.get('scoreboardLeague') in LEAGUES
            and w.get('scoreboardLayout')=='adaptive' and w.get('scoreboardInfo','auto')=='auto'
            and w.get('scoreboardDetails',True) and not w.get('scoreboardLivePeriods')
            and w.get('scoreboardReplay',True) and w.get('w',0)>=96 and w.get('h',0)>=48
            and not any(s.get('text') or s.get('visible') is False for s in
                        (w.get('scoreboardText',{}).get(k,{}) for k in ('start','matchup','meta'))))


def halftime(game):
    return (game.get('state')=='in' and not game.get('stale')
            and bool(re.search(r'\b(?:HALF[ -]?TIME|HT)\b',game.get('detail',''),re.I)))


def team_code(game,team):
    ident=str(obj(team).get('id','') if isinstance(team,dict) else team)
    for k in ('away','home'):
        side=game[k]
        code=side['abbreviation'].upper()
        if ident and ident.upper() in (side['id'],code) and re.fullmatch('[A-Z0-9]{1,8}',code):return code
    return ''


def receiver(game,sources,opening=None):
    # Never use possession at the end of Q2 as an indication of the next receiver.
    if not halftime(game):return
    for source in sources:
        for key in ('secondHalfReceiver','secondHalfReceivingTeam','receiveSecondHalfTeamId'):
            code=team_code(game,source.get(key,''))
            if code:
                game.update(receiver=code,projected=False)
                return
        for key in ('text','description','detail','shortDetail'):
            match=re.search(r'\b([A-Z0-9]{2,8}) (?:TO |WILL )?RECEIVE[S]? (?:THE )?(?:2ND|SECOND)[ -]HALF KICK',short(source.get(key),240).upper())
            if match and (code:=team_code(game,match[1])):
                game.update(receiver=code,projected=False)
                return
    if game.get('receiver') or not opening:return
    # Some feeds provide only the opening kick. Show a projection only for a
    # verified ordinary Q1 kickoff with two distinct, recognized teams.
    play=obj(opening)
    text=short(play.get('text'),240).upper()
    if (obj(play.get('period')).get('number')!=1 or obj(play.get('clock')).get('displayValue')!='15:00'
        or short(obj(play.get('type')).get('text')).upper()!='KICKOFF'
        or re.search(r'ON[ -]?SIDE|PENALTY|NO PLAY|RECOVER',text)):return
    kick,receive=[team_code(game,obj(play.get(k)).get('team')) for k in ('start','end')]
    if kick and receive and kick!=receive:game.update(receiver=kick,projected=True)


def position(game,spot):
    return field_position(dict(game,info=dict(yard=spot)))


def parse_play(game,raw):
    play=obj(raw)
    ident=short(str(play.get('id') or ''),64)
    kind=short(obj(play.get('type')).get('text'),48).upper()
    text=short(play.get('text'),260).upper()
    if not ident or not (kind or text) or game.get('state')!='in' or halftime(game):return
    if re.search(r'NO PLAY|NULLIFIED|END (?:OF |QUARTER)|TIMEOUT|PENALTY|COIN TOSS',kind+' '+text):return
    begin,end=[obj(play.get(k)) for k in ('start','end')]
    kicker=team_code(game,begin.get('team'))
    fin=team_code(game,end.get('team'))
    first=short(begin.get('possessionText'),16).upper()
    last=short(end.get('possessionText'),16).upper() or game.get('info',{}).get('yard','').upper()
    start=position(game,first)
    stop=position(game,last)
    landing=None
    label=extra=''
    arc=False
    field_goal='FIELD GOAL' in kind or 'FIELD GOAL' in text
    kickoff='KICKOFF' in kind or bool(re.search(r'\b(?:KICKS |KICKOFF |KICKS OFF )',text))
    punt='PUNT' in kind
    if kickoff or field_goal or punt:
        arc=True
        name=re.split(r'\b(?:KICKS?|KICKOFF|PUNTS?|FIELD GOAL|MISSES|MAKES|GOOD|\d+\s*(?:-|YD|YARD))',text,1)[0].strip(' .,-')
        name=name.split()[-1][:12] if name and re.fullmatch(r"[A-Z .'-]+",name) else ''
        match=re.search(r'\b(\d{1,3})[ -]*(?:YDS?|YARDS?)\b',text)
        yards=int(match[1]) if match and int(match[1])<=110 else None
        spots=re.findall(r'\b(FROM|TO|AT) (?:THE )?([A-Z0-9]{1,8})\s*(\d{1,2})\b',text)
        for pre,code,number in spots:
            point=position(game,code+' '+number)
            if point is None:continue
            if pre=='FROM':start=point
            elif landing is None:landing=point
            else:stop=point;last=code+' '+number
        # Use named spots or the measured kick distance, never a side-less yard line.
        if kickoff and landing is None and start is not None and yards and kicker:
            target=start+(yards if kicker==game['away']['abbreviation'].upper() else -yards)
            if 0<=target<=100:landing=target
        if field_goal:
            miss=re.search(r'MISS|BLOCK|NO GOOD|FAILED',kind+' '+text)
            good=not miss and ('GOOD' in kind+' '+text or play.get('scoreValue')==3 or play.get('scoringPlay') is True)
            label='FG MISSED' if miss else 'FG GOOD' if good else 'FIELD GOAL'
            kicker=kicker or team_code(game,play.get('team'))
            if kicker and (good or miss):
                landing=100 if kicker==game['away']['abbreviation'].upper() else 0
                if start is None and yards and 17<=yards<=80:start=abs(landing-(yards-17))
                stop=landing
            extra=' '.join(v for v in (name,str(yards)+' YD' if yards else '') if v)
        else:
            tb=bool(re.search(r'TOUCH[ -]?BACK',kind+' '+text))
            # A touchback placement and a kick's landing spot are different.
            if tb and landing is None and kicker:
                landing=100 if kicker==game['away']['abbreviation'].upper() else 0
            ret=re.search(r'(?:RETURN(?:ED)?(?: BY .*?)? |TO [A-Z0-9]+ \d+ )FOR (\d+) (?:YD|YARD)',text)
            label='TOUCHBACK' if tb else 'RETURN '+ret[1]+' YD' if ret else 'PUNT' if punt else 'KICKOFF'
            if ret and landing is None and stop is not None and fin and not tb:
                point=stop+(-int(ret[1]) if fin==game['away']['abbreviation'].upper() else int(ret[1]))
                if 0<=point<=100:landing=point
            if 'TOUCHDOWN' in text:label='RETURN TD'
            extra=' '.join(v for v in (name or kicker,str(yards)+' YD' if yards else '') if v)
            if start is None and landing is not None and yards and kicker and kickoff:
                origin=landing+(-yards if kicker==game['away']['abbreviation'].upper() else yards)
                if 0<=origin<=100:start=origin
            if tb:stop=landing
    else:
        label=next((tag for token,tag in [('SACK','SACK'),('INTERCEPT','INT'),('INCOMPLETE','INCOMPLETE'),('PASS','PASS'),
            ('RUSH','RUN'),('RUN','RUN'),('KNEEL','KNEEL'),('FUMBLE','FUMBLE')] if token in kind),'')
        if not label:return
        gain=play.get('statYardage')
        if type(gain) is int and -100<=gain<=110:
            label+=' '+str(gain)+' YD'
            if start is None and stop is not None and kicker and kicker==fin and label.split()[0] not in ('INT','FUMBLE'):
                origin=stop+(-gain if kicker==game['away']['abbreviation'].upper() else gain)
                if 0<=origin<=100:start=origin
        if 'TOUCHDOWN' in text:
            label='TOUCHDOWN'
            if kicker and kicker==fin and stop is None and type(gain) is int and 0<=gain<=100:
                stop=100 if kicker==game['away']['abbreviation'].upper() else 0
                start=abs(stop-gain)
        arc='PASS' in kind
    # Keep a play with a missing spot informative without inventing a trajectory.
    spot=last if position(game,last) is not None and not field_goal else ''
    if not extra:extra='BALL '+spot if spot else ''
    if not field_goal and landing is not None and 0<landing<100:
        side='away' if landing<=50 else 'home'
        spot_label=game[side]['abbreviation'].upper()+' '+str(min(landing,100-landing))
        extra=(extra+' TO '+spot_label).strip()
    return dict(id=ident,title=label,detail=extra[:30],spot=spot,start=start,landing=landing,end=stop,arc=arc)


def add_situation(game,competition):
    situation=obj(competition.get('situation'))
    if not situation and not halftime(game):return
    raw=obj(situation.get('lastPlay'))
    if play:=parse_play(game,raw):game['play']=play
    if halftime(game):
        receiver(game,[situation,competition,obj(obj(competition.get('status')).get('type')),raw]+[obj(n) for n in strings(competition.get('notes'))[:6]])


def add_summary(game,data):
    if game.get('state')!='in':return
    drives=obj(data.get('drives'))
    history=strings(drives.get('previous'))
    current=obj(drives.get('current'))
    if halftime(game):
        first=strings(obj(history[0]).get('plays')) if history else []
        receiver(game,[obj(data.get('situation')),current,data],first[0] if first else None)
        return
    plays=strings(current.get('plays'))
    if not plays and history:plays=strings(obj(history[-1]).get('plays'))
    if game.get('play'):return
    raw=obj(plays[-1]) if plays else obj(obj(data.get('situation')).get('lastPlay'))
    if obj(raw.get('period')).get('number',game.get('period'))!=game.get('period'):return
    if any(str(raw.get(k+'Score',game[k]['score']))!=game[k]['score'] for k in ('home','away')):return
    if play:=parse_play(game,raw):game['play']=play


class Replays:
    """Watch delayed, per-widget games. Playback never runs FPP actions."""
    def __init__(self):
        self.state={}
        self.active={}
        self.pending={}

    def reset(self):
        self.state.clear()
        self.active.clear()
        self.pending.clear()

    def observe(self,config,scores,now):
        from .sports import scoreboard_game
        eligible={w['id']:w for w in config['widgets'] if enabled(w) and not w.get('hidden')}
        for ident in set(self.state)-eligible.keys():self.clear(ident)
        for ident,w in eligible.items():
            g=scoreboard_game(w,scores,now)
            if not g or g['state']=='post' or g.get('stale'):
                self.clear(ident)
                continue
            sig=(w['scoreboardLeague'],g['id'],w.get('scoreboardStreaming'),w.get('scoreboardDelay'))
            old=self.state.get(ident)
            baseline=not old or sig!=old[0] or not 0<=now-old[1]<90
            if baseline:self.clear(ident)
            seen=[] if baseline else old[2]
            if halftime(g) or g['state']=='pre':
                self.active.pop(ident,None)
                self.pending.pop(ident,None)
                self.state[ident]=(sig,now,seen)
                continue
            play=g.get('play')
            if play and play['id'] not in seen:
                seen.append(play['id'])
                if not baseline:
                    self.pending[ident]=dict(play=play,game=g['id'],at=now)
                    self.active.pop(ident,None)
            self.state[ident]=(sig,now,seen[-64:])

    def clear(self,ident):
        for cache in (self.state,self.pending,self.active):cache.pop(ident,None)

    def visible(self,config,scores,now,elapsed):
        from .sports import scoreboard_game
        result={}
        for w in config['widgets']:
            if not enabled(w):continue
            ident=w['id']
            g=scoreboard_game(w,scores,now)
            if not g or g['state']!='in' or g.get('stale') or halftime(g):continue
            current=self.active.get(ident)
            if current and (now-current['started']>=DURATION or elapsed<current['sceneStart'] or current['game']!=g['id']):
                self.active.pop(ident,None)
                current=None
            if ident in scores.get('_celebrations',{}) and w.get('celebrationArea')=='full':continue
            if not current and (event:=self.pending.pop(ident,None)):
                if event['game']==g['id'] and 0<=now-event['at']<=30:
                    current=dict(event,started=now,sceneStart=elapsed,duration=DURATION)
                    self.active[ident]=current
            if current:result[ident]=current
        if result:scores['_replays']=result
        return scores


def caption(play,age):
    if age<1.8:return play['title']
    if age>=4 and play.get('spot'):return play['title']+'  '+play['spot']
    return play.get('detail') or play['title']


def field(tile,game,layout,replay,elapsed):
    """Paint within the existing two-row footer. Positions run away goal to home goal."""
    from PIL import Image, ImageDraw
    from .render import paint_text
    half=halftime(game)
    if not half and (not replay or replay['game']!=game['id'] or game.get('stale')):return False
    if not half:
        age=elapsed-replay['sceneStart']
        if not 0<=age<replay['duration']:return False
    width,height=tile.size
    top=layout['body']+1
    unit=max(7,height*7//64)
    bottom=height-unit-2
    pad=max(1,height//64)
    zone=max(4,width//14)
    d=ImageDraw.Draw(tile)
    def rect(x,y,w,h,color):
        if w>0 and h>0:d.rectangle((x,y,x+w-1,y+h-1),fill=color)
    def label(value,y,hh,color):
        box=Image.new('RGBA',(width-2*pad,hh))
        paint_text(box,value,dict(font='pixel',fontSize=0,textSizing='fit',textEffect='none',
            color=color,dimColor='#000000',align='center',type='text',fontRendering='crisp'))
        tile.alpha_composite(box,(pad,y))
    if half:
        rect(0,top,width,bottom-top+1,'#123849')
        who=game.get('receiver','')
        label('2ND HALF KICK',top+pad,unit,'#ffcf4a')
        label((who+' LIKELY RECEIVES' if game.get('projected') else who+' RECEIVES') if who else 'RECEIVER TBD',height-unit-1,unit,'#ffffff')
        return True
    def x_at(v):return zone+int((width-2*zone-1)*v/100+.5)
    for i in range(10):
        x=x_at(i*10)
        rect(x,top,x_at((i+1)*10)-x,bottom-top+1,'#154a32' if i%2 else '#15553c')
        rect(x,top,1,bottom-top+1,'#a5d5bc' if i in (0,5) else '#478c65')
        rect(x_at(i*10+5),bottom-pad,1,pad,'#cae4cf')
    rect(x_at(100),top,1,bottom-top+1,'#a5d5bc')
    for key,x in [('away',0),('home',width-zone)]:rect(x,top,zone,bottom-top+1,game[key].get('color') or '#36496e')
    play=replay['play']
    start,land,end=[play.get(k) for k in ('start','landing','end')]
    y=bottom-2*pad
    if play['title'].startswith(('FG ','FIELD GOAL')) and land in (0,100):
        post=x_at(land)
        for dx in (-2*pad,2*pad):rect(post+dx,top,pad,4*pad,'#ffdb4c')
        rect(post-2*pad,top+3*pad,5*pad,pad,'#ffdb4c')
        rect(post,top+3*pad,pad,bottom-top-3*pad+1,'#ffdb4c')
    dest=land if land is not None else end
    if dest is not None:
        if start is None:start=dest
        def track(a,b,progress,lift):
            steps=max(1,abs(x_at(b)-x_at(a)))
            for j in range(int(progress*steps)+1):
                f=j/steps
                x=x_at(a+(b-a)*f)
                row=y-int(4*f*(1-f)*lift+.5)
                if j%(2*pad)==0:rect(x,row,pad,pad,'#d8f995')
            return x,row
        x,row=track(start,dest,min(1,age/2.2),max(0,y-top-pad) if play['arc'] and start!=dest else 0)
        if end is not None and end!=dest and age>=2.2:
            x,row=track(dest,end,min(1,(age-2.2)/1.5),0)
        rect(x-pad,row-pad,3*pad,3*pad,'#ff7c2c')
        rect(x-2*pad,row,5*pad,pad,'#ff7c2c')
        rect(x-pad,row,3*pad,pad,'#ffffff')
    label(caption(play,age),height-unit-1,unit,'#ffdc65' if age<1.8 else '#ffffff')
    return True
