"""Bounded, visual-only football play data. No score or sequence actions."""
import re
import textwrap

from .game_info import obj, short, strings, field_position

LEAGUES=('nfl','ncaaf')
SAMPLES=('kickoff','kickReturn','fieldGoal','rush','pass','puntReturn','penalty','playPenalty','interception','touchdown')
DURATION=6
PLAY_LEAD=4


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


def named_team(game,text):
    """Require a unique team match. Possession alone does not identify a timeout caller."""
    text=' '+re.sub('[^A-Z0-9]+',' ',text.upper()).strip()+' '
    found=set()
    for key in ('away','home'):
        team=game[key]
        words=re.sub('[^A-Z0-9]+',' ',team.get('name','').upper()).split()
        names=[team['abbreviation'].upper(),team.get('shortName','').upper()]
        if words:names.extend((' '.join(words),' '.join(words[:-1]),words[-1],words[0]))
        if any(name and ' '+name+' ' in text for name in names):found.add(team['abbreviation'].upper())
    return found.pop() if len(found)==1 else ''


def receiver(game,sources,opening=None):
    # Never infer a receiver from possession at the end of Q2.
    if not halftime(game):return
    for source in sources:
        for key in ('secondHalfReceiver','secondHalfReceivingTeam','receiveSecondHalfTeamId'):
            value=source.get(key)
            code=team_code(game,value) or named_team(game,short(value))
            if code:
                game.update(receiver=code,projected=False)
                return
        for key in ('text','description','detail','shortDetail','headline'):
            text=short(source.get(key),240).upper()
            if re.search(r'\bRECEIV(?:E[SD]?|ING)\b.{0,20}\b(?:2ND|SECOND)[ -]HALF\b|\b(?:2ND|SECOND)[ -]HALF.{0,18}\bRECEIV',text):
                if code:=named_team(game,text):
                    game.update(receiver=code,projected=False)
                    return
    if game.get('receiver') or not opening:return
    # The opening play's timestamp may be the end of the return.
    play=obj(opening)
    text=short(play.get('text'),240).upper()
    if (obj(play.get('period')).get('number')!=1
        or not re.fullmatch(r'15:00|14:[0-5]\d',short(obj(play.get('clock')).get('displayValue')))
        or short(obj(play.get('type')).get('text')).upper() not in ('KICKOFF','KICKOFF RETURN')
        or re.search(r'ON[ -]?SIDE|PENALTY|NO PLAY|RECOVER',text)):return
    kick,receive=[team_code(game,obj(play.get(k)).get('team')) for k in ('start','end')]
    if kick and receive and kick!=receive:game.update(receiver=kick,projected=True)


def position(game,spot):
    spot=short(spot,18).upper()
    if spot=='50':return 50
    # College descriptions can use KEN34 while the scoreboard uses UK 34.
    match=re.fullmatch(r'([A-Z][A-Z0-9]{0,7}?)\s*(\d{1,2})',spot)
    if not match:return
    code=team_code(game,match[1])
    if not code and len(match[1])==3:
        aliases=[game[k]['abbreviation'] for k in ('away','home')
                 if game[k].get('name','').upper().startswith(match[1])]
        if len(aliases)==1:code=aliases[0]
    if code:return field_position(dict(game,info=dict(yard=code+' '+match[2])))


def spot_name(game,point):
    if point is None:return ''
    if point==50:return '50'
    return game['away' if point<50 else 'home']['abbreviation'].upper()+' '+str(min(point,100-point))


def checked(point):
    return point if 0<=point<=100 else None


def parse_play(game,raw):
    play=obj(raw)
    ident=short(str(play.get('id') or ''),64)
    kind=short(obj(play.get('type')).get('text'),48).upper()
    text=short(play.get('text'),400).upper().split('ORIGINAL PLAY')[0]
    if not ident or not (kind or text) or game.get('state')!='in' or halftime(game):return
    desc=kind+' '+text
    penalty='PENALTY' in desc
    if re.search(r'END (?:OF |QUARTER)|TIME[ -]?OUT|COIN TOSS',kind if penalty else desc):return
    if 'NULLIFIED' in desc and not penalty:return
    if 'NO PLAY' in desc and not penalty:return
    begin,end=[obj(play.get(k)) for k in ('start','end')]
    kicker=team_code(game,begin.get('team'))
    fin=team_code(game,end.get('team')) or team_code(game,game.get('info',{}).get('possession'))
    first=short(begin.get('possessionText'),16)
    last=short(end.get('possessionText'),16) or game.get('info',{}).get('yard','')
    start,stop=position(game,first),position(game,last)
    # Validate the coordinate orientation against a named spot in this play.
    # On some feeds the numerical yard line counts down from the home end.
    for row,point in ((end,stop),(begin,start)):
        number=row.get('yardLine')
        if type(number) is not int or point in (None,50) or number not in (point,100-point):continue
        def mapped(row):
            value=row.get('yardLine')
            if type(value) is int:return checked(value if point==number else 100-value)
        if start is None:start=mapped(begin)
        if stop is None:stop=mapped(end)
        break
    away=game['away']['abbreviation'].upper()
    direction=1 if kicker==away else -1
    landing=None
    label=extra=''
    arc=False
    flags={}
    field_goal='FIELD GOAL' in desc
    kickoff='KICKOFF' in kind or bool(re.search(r'\b(?:KICKS |KICKOFF |KICKS OFF )',text))
    punt='PUNT' in kind or bool(re.search(r'\bPUNTS? \d+',text))
    interception='INTERCEPT' in desc and 'INCOMPLET' not in kind
    td='TOUCHDOWN' in kind or play.get('scoreValue')==6 or bool(re.search(r'\b(?:TD|TOUCHDOWN)\b',text) and 'OVERTURNED' not in text)
    gain=play.get('statYardage')
    if type(gain) is not int or not -100<=gain<=110:gain=None
    named=[]
    for pre,spot in re.findall(r'\b(FROM|TO|AT) (?:THE )?([A-Z][A-Z0-9]{0,7}?\s*\d{1,2}|50)\b',text):
        point=position(game,spot)
        if point is not None:named.append((pre,point))
    if penalty:
        # ESPN may put both the snap and its enforcement in one play, or
        # send the penalty as another drive entry. Never use the enforced
        # end position as the catch/run position for the original snap.
        prefix,sep,foul=text.partition('PENALTY')
        if not sep:foul=text
        extra_fouls=[]
        if 'PENALTY' in foul:
            foul,*extra_fouls=foul.split('PENALTY')
            extra_fouls=extra_fouls[:2]  # bounded caption time, no guessed intermediate yard lines

        no_play=bool(re.search(r'NO[ -]PLAY|NULLIFIED',desc))
        declined=bool(re.search(r'\bDECLINED\b',foul))
        offset=bool(re.search(r'\bOFFSET(?:TING)?\b',foul))
        yards=re.search(r'\b(\d{1,2})[ -]*(?:YDS?|YARDS?)\b',foul) or re.search(r'\b(\d{1,2})[ -]*(?:YDS?|YARDS?) PENALTY',kind+' '+text)
        reason=next((v for v in (
            'ROUGHING THE PASSER','ROUGHING THE KICKER','DEFENSIVE PASS INTERFERENCE',
            'OFFENSIVE PASS INTERFERENCE','PASS INTERFERENCE','FALSE START','OFFSIDE',
            'NEUTRAL ZONE INFRACTION','ENCROACHMENT','DEFENSIVE HOLDING','OFFENSIVE HOLDING',
            'HOLDING','DELAY OF GAME','FACEMASK','FACE MASK','ILLEGAL BLOCK',
            'ILLEGAL SHIFT','ILLEGAL CONTACT','ILLEGAL FORMATION','ILLEGAL MOTION',
            'ILLEGAL SUBSTITUTION','ILLEGAL USE OF HANDS','ILLEGAL PROCEDURE','ILLEGAL FORWARD PASS',
            'CHOP BLOCK','BLOCK IN THE BACK','KICK CATCH INTERFERENCE','RUNNING INTO THE KICKER',
            'UNSPORTSMANLIKE CONDUCT','UNSPORTSMANLIKE','PERSONAL FOUL','TARGETING',
            'HORSE COLLAR','UNNECESSARY ROUGHNESS','INTENTIONAL GROUNDING','ROUGHING',
            'INELIGIBLE RECEIVER','TOO MANY MEN','CLIPPING','TRIPPING','ILLEGAL')
            if v in foul),'')
        # The abbreviation immediately after PENALTY [ON] is preferred.
        side=team_code(game,re.split(r'[ ,.-]',foul.strip().removeprefix('ON '))[0])
        if not side:side=named_team(game,foul.split(' FROM ')[0].split(' TO ')[0].split(' ENFORCED ')[0])
        enforcement_start=None
        for pre,where in re.findall(r'\b(FROM|TO|ENFORCED AT) (?:THE )?([A-Z][A-Z0-9]{0,7}?\s*\d{1,2}|50)\b',foul):
            point=position(game,where)
            if point is None:continue
            if pre in ('FROM','ENFORCED AT'):enforcement_start=point
            if pre=='TO':stop=point
        prior=None
        prefix=prefix.strip(' .,-;')
        if prefix and not no_play and not offset:
            snap_kind=kind if 'PENALTY' not in kind else next((v for pattern,v in (
                (r'INTERCEPT','Interception'),(r'PUNT','Punt'),(r'KICKOFF|KICKS OFF','Kickoff'),
                (r'FIELD GOAL','Field Goal'),(r'INCOMPLETE','Pass Incompletion'),
                (r'PASS|COMPLETE','Pass Reception'),(r'SACK','Sack'),(r'RUSH|RUN|RAN','Rush'))
                if re.search(pattern,prefix)),'')
            # A stated gain or spot in the snap text is independent of the
            # penalty. statYardage/end in the combined record may be net.
            gain_match=re.search(r'\b(?:FOR|GAIN OF|LOSS OF)\s+(-?\d{1,3})[ -]+(?:YD|YARD)',prefix)
            snap_gain=int(gain_match[1]) if gain_match else None
            if snap_gain is None and (m:=re.search(r'\b(-?\d{1,3})[ -]+(?:YD|YARD)[S]? (?:PASS|RUN|RUSH)',prefix)):snap_gain=int(m[1])
            if gain_match and 'LOSS OF' in gain_match[0]:snap_gain=-abs(snap_gain)
            snap_end=None
            points=[position(game,v) for v in re.findall(r'\b(?:TO|AT) (?:THE )?([A-Z][A-Z0-9]{0,7}?\s*\d{1,2}|50)\b',prefix)]
            if points and points[-1] is not None:snap_end=points[-1]
            elif enforcement_start is not None:snap_end=enforcement_start
            elif snap_gain is not None and kicker and start is not None:snap_end=checked(start+direction*snap_gain)
            elif declined:snap_end=stop
            if snap_kind and re.search(r'PASS|COMPLETE|RUSH|RUN|RAN|SACK|INTERCEPT|PUNT|KICK|FIELD GOAL',prefix):
                clean_game=dict(game,info=dict(game.get('info',{}),yard=''))
                actual=dict(play,id=ident+':snap',type=dict(text=snap_kind),text=prefix,
                            start=dict(begin,possessionText=spot_name(game,start)),
                            end=dict(end,possessionText=spot_name(game,snap_end),yardLine=None),
                            statYardage=snap_gain,scoreValue=None,scoringPlay=False)
                prior=parse_play(clean_game,actual)
                if prior and prior['start'] is None:prior['start']=start
        if enforcement_start is not None:start=enforcement_start
        elif prior:
            # No invented flag spot if the actual snap endpoint is unknown.
            start=prior['end']
        elif prefix and not no_play:
            start=None
        if declined or offset:start=stop
        label='PENALTY'+(' '+yards[1]+' YD' if yards else '')
        extra=' '.join(filter(None,(side,reason or 'PENALTY')))
        flags.update(penalty=True,noPlay=no_play,penaltyTeam=side,penaltyReason=reason,penaltyStatus='DECLINED' if declined else 'OFFSETTING' if offset else 'NO PLAY' if no_play else '')
        if re.search(r'\bHALF (?:THE )?DISTANCE\b',foul):flags['penaltyExtra']='HALF DISTANCE'
        elif re.search(r'\bAUTOMATIC FIRST DOWN\b',foul):flags['penaltyExtra']='AUTO FIRST DOWN'
        if extra_fouls:
            # The final authoritative spot is all we know when multiple calls
            # share a record. Show each reported flag; do not animate a net
            # movement as if it was a single enforcement.
            start=None
            stop=position(game,last)
            if stop is None:stop=field_position(game)
            additional=[]
            for i,part in enumerate(extra_fouls):
                empty=dict(game,info=dict(game.get('info',{}),yard='',possession=''))
                other=parse_play(empty,dict(id=ident+':flag'+str(i),type=dict(text='Penalty'),text='PENALTY '+part))
                if other:additional.extend(penalty_pages(other))
            if additional:flags['additionalFlags']=additional
        if prior:flags['prior']=prior
    elif interception or kickoff or field_goal or punt:
        arc=True
        name=re.split(r'\b(?:KICKS?|KICKOFF|PUNTS?|FIELD GOAL|MISSES|MAKES|GOOD|\d+\s*(?:-|YD|YARD))',text,1)[0].strip(' .,-')
        name=name.split()[-1][:12] if name and re.fullmatch(r"[A-Z .'-]+",name) else ''
        match=re.search(r'\b(\d{1,3})[ -]*(?:YDS?|YARDS?)\b',text.split('RETURN')[0])
        yards=int(match[1]) if match and int(match[1])<=110 and not interception else None
        for pre,point in named:
            if pre=='FROM':start=point
            elif landing is None:landing=point
            else:stop=point
        if punt and start is None:
            drive=obj(play.get('drive'))
            if short(drive.get('result')).upper()=='PUNT':start=position(game,obj(drive.get('end')).get('text'))
        if field_goal:
            miss=re.search(r'MISS|BLOCK|NO GOOD|FAILED',desc)
            good=not miss and ('GOOD' in desc or play.get('scoreValue')==3 or play.get('scoringPlay') is True)
            label='FG MISSED' if miss else 'FG GOOD' if good else 'FIELD GOAL'
            kicker=kicker or team_code(game,play.get('team'))
            if kicker and (good or miss):
                landing=100 if kicker==away else 0
                if start is None and yards and 17<=yards<=80:start=abs(landing-(yards-17))
                stop=landing
            extra=' '.join(v for v in (name,str(yards)+' YD' if yards else '') if v)
        else:
            tb=bool(re.search(r'TOUCH[ -]?BACK',desc))
            ret=re.search(r'(?:\bRETURNS?(?:ED)?(?: BY .*?)? (?:FOR )?|\bTO [A-Z0-9]+ \d+ FOR )(-?\d{1,3})[ -]+(?:YD|YARD)',text)
            distance=int(ret[1]) if ret and -100<=int(ret[1])<=110 else None
            if distance is None and ('RETURN' in kind or interception) and gain is not None:distance=gain
            if fin and td:stop=100 if fin==away else 0
            if tb and landing is None and kicker:landing=100 if kicker==away else 0
            if landing is None and start is not None and yards and kicker:landing=checked(start+direction*yards)
            if distance is not None and stop is not None and fin and not tb:
                point=checked(stop+(-distance if fin==away else distance))
                if landing is None or (landing==stop and distance and len(named)==1):landing=point
            if start is None and landing is not None and yards and kicker:start=checked(landing-direction*yards)
            if tb:stop=landing
            if stop is None and distance is not None and landing is not None and fin:
                stop=checked(landing+(distance if fin==away else -distance))
            returned='RETURN '+str(distance)+' YD' if distance is not None else ''
            if punt or interception:
                label='INTERCEPTION' if interception else 'PUNT'+(' '+str(yards)+' YD' if yards else '')
                if tb:label='INT TOUCHBACK' if interception else 'PUNT TOUCHBACK'
                extra=('PICK AT ' if interception else 'TO ')+spot_name(game,landing) if landing is not None else ''
                if returned:flags['finish']=returned
                if interception and fin:flags['badge']=fin
            else:
                label='TOUCHBACK' if tb else returned or 'KICKOFF'
                extra=' '.join(v for v in (name or kicker,str(yards)+' YD' if yards else '') if v)
                if landing is not None and 0<landing<100:extra=(extra+' TO '+spot_name(game,landing)).strip()
            if td:flags['finish']='TOUCHDOWN'
    else:
        label=next((tag for token,tag in [('SACK','SACK'),('INCOMPLET','INCOMPLETE'),('FUMBLE','FUMBLE'),
            ('PASS','PASS'),('RUSH','RUN'),('RUN','RUN'),('KNEEL','KNEEL'),('TOUCHDOWN','TOUCHDOWN')] if token in kind),'')
        if not label:return
        if td and label!='INCOMPLETE':
            scorer=fin if label=='FUMBLE' else kicker or fin or team_code(game,play.get('team'))
            if scorer:stop=100 if scorer==away else 0
            flags['badge']=scorer
            extra=label+(' '+str(gain)+' YD' if gain is not None else '')
            label='TOUCHDOWN'
        elif label=='INCOMPLETE':
            extra='OVERTURNED' if 'OVERTURNED' in text else 'INCOMPLETE'
        elif gain is not None:label+=' '+str(gain)+' YD'
        if start is None:start=next((point for pre,point in named if pre=='FROM'),None)
        if stop is None:stop=next((point for pre,point in reversed(named) if pre=='TO'),None)
        if gain is not None and kicker and (kicker==fin or td) and 'FUMBLE' not in kind:
            if start is None and stop is not None:start=checked(stop-direction*gain)
            if stop is None and start is not None:stop=checked(start+direction*gain)
        arc='PASS' in kind
    spot=spot_name(game,stop) if not field_goal and stop not in (0,100) else ''
    if not extra:extra='BALL '+spot if spot else ''
    return dict(id=ident,title=label,detail=extra[:48],spot=spot,start=start,landing=landing,end=stop,arc=arc,**flags)


def timeout(game,raw,status=''):
    if halftime(game) or game.get('info',{}).get('clockRunning') is True:return False
    text=short(obj(raw.get('type')).get('text'))+' '+short(raw.get('text'),140)
    signal=r'\bTIME[ -]?OUT\b'
    if not re.search(signal,status,re.I):
        if not re.search(signal,text,re.I):return False
        clock=short(obj(raw.get('clock')).get('displayValue'))
        if not clock and (m:=re.search(r'(?:CLOCK|AT)\s+(\d{1,2}:\d\d)',text,re.I)):clock=m[1]
        if clock and game.get('clock') and clock.lstrip('0')!=game['clock'].lstrip('0'):return False
    team=named_team(game,status+' '+text)
    game['timeout']=(team+' TIMEOUT').strip()
    game.pop('play',None)
    return True


def add_situation(game,competition):
    situation=obj(competition.get('situation'))
    raw=obj(situation.get('lastPlay'))
    status=obj(obj(competition.get('status')).get('type'))
    if halftime(game):
        receiver(game,[situation,competition,status,raw]+[obj(n) for n in strings(competition.get('notes'))[:6]])
        return
    if raw.get('id'):game['lastPlayId']=short(str(raw['id']),64)
    if timeout(game,raw,' '.join(short(status.get(k),90) for k in ('description','detail','shortDetail'))):return
    if play:=parse_play(game,raw):game['play']=play


def add_summary(game,data):
    if game.get('state')!='in':return
    drives=obj(data.get('drives'))
    history=strings(drives.get('previous'))
    current=obj(drives.get('current'))
    if halftime(game):
        first=strings(obj(history[0]).get('plays')) if history else []
        opening=next((obj(p) for p in first[:6] if 'KICKOFF' in short(obj(obj(p).get('type')).get('text')).upper()),None)
        sources=[obj(data.get('situation')),current,data,obj(data.get('gameInfo'))]+[obj(p) for p in first[:6]]
        receiver(game,sources,opening)
        return
    plays=strings(current.get('plays'))
    if history:
        earlier=strings(obj(history[-1]).get('plays'))
        if not plays:plays=earlier
        elif earlier:
            # Across a turnover or drive transition, ESPN may move the
            # penalty into the previous drive. Deduplicate overlapping IDs.
            current_ids={str(obj(p).get('id')) for p in plays}
            plays=[p for p in earlier[-4:] if str(obj(p).get('id')) not in current_ids]+plays

    if game.get('timeout'):return
    raw=obj(plays[-1]) if plays else obj(obj(data.get('situation')).get('lastPlay'))
    if obj(raw.get('period')).get('number',game.get('period'))!=game.get('period'):return
    if any(str(raw.get(k+'Score',game[k]['score']))!=game[k]['score'] for k in ('home','away')):return
    current_id=game.get('lastPlayId')
    prior_raw=obj(plays[-2]) if len(plays)>1 else {}
    parsed=parse_play(game,raw)
    same_clock=short(obj(raw.get('clock')).get('displayValue')).lstrip('0')==game.get('clock','').lstrip('0')
    if current_id and current_id!=str(raw.get('id')):
        if same_clock and timeout(game,raw):pass
        elif not (parsed and parsed.get('penalty') and same_clock and current_id==str(prior_raw.get('id'))):return
    if raw.get('id'):game['lastPlayId']=short(str(raw['id']),64)
    if timeout(game,raw):return
    if parsed:
        # Adjacent real play at the same stoppage, not a fabricated snap.
        # The preceding real play remains separate from NO PLAY enforcement.
        prev_clock=short(obj(prior_raw.get('clock')).get('displayValue')).lstrip('0')
        raw_clock=short(obj(raw.get('clock')).get('displayValue')).lstrip('0')
        if (parsed.get('penalty') and not parsed.get('prior') and prior_raw
                and raw_clock and raw_clock==prev_clock
                and obj(prior_raw.get('period')).get('number',game.get('period'))==game.get('period')):
            previous=parse_play(dict(game,info=dict(game.get('info',{}),yard='',possession='')),prior_raw)
            if previous and not previous.get('penalty') and previous['id']!=parsed['id']:
                parsed['preceding']=previous
                if parsed['start'] is None and parsed.get('penaltyStatus') not in ('DECLINED','OFFSETTING'):parsed['start']=previous['end']
        game['play']=parsed
        # At most four current-period drive entries, with no live end-spot
        # fallback on historical entries. The replay queue only replays entries
        # after a known anchor, not arbitrary old history.
        recent=[]
        historical=dict(game,info=dict(game.get('info',{}),yard='',possession=''))
        for row in plays[-4:-1]:
            row=obj(row)
            if obj(row.get('period')).get('number',game.get('period'))!=game.get('period'):continue
            if event:=parse_play(historical,row):recent.append(event)
        game['recentPlays']=recent+[parsed]


def reconcile(game,old,summary,at):
    """Same score, period and clock. Do not carry a timeout into a new snap."""
    current=game.get('lastPlayId')
    previous=old.get('lastPlayId')
    info=game.get('info',{})
    if game.get('timeout'):return
    older=bool(previous and current and previous.isdigit() and current.isdigit() and int(previous)>int(current))
    if info.get('clockRunning') is not True and (not current or previous==current or older):
        # A stopped clock and the same play with one fewer timeout can be
        # reported before the timeout reaches the drive log.
        reduced=[k for k in ('away','home') if k+'Timeouts' in info and
                 old.get('info',{}).get(k+'Timeouts',0)==info[k+'Timeouts']+1]
        if len(reduced)==1 and game.get('clock') and not older and 0<=at-old.get('observedAt',0)<=35:
            game['timeout']=game[reduced[0]]['abbreviation'].upper()+' TIMEOUT'
            game.pop('play',None)
            return
        if old.get('timeout'):
            game['timeout']=old['timeout']
            if previous:game['lastPlayId']=previous
            game.pop('play',None)
            return
    p=game.get('play',{});before=old.get('play',{})
    if current==previous and p and old.get('recentPlays') and not game.get('recentPlays'):
        game['recentPlays']=old['recentPlays'][:-1]+[p]
    if p.get('penalty') and before.get('penalty') and p.get('id')==before.get('id') and p.get('title')==before.get('title'):
        # Summary normally supplies the full text and adjacent play.
        for k in ('preceding','prior'):
            if k in before and k not in p and not (k=='prior' and p.get('noPlay')):p[k]=before[k]
    if older and before.get('penalty') and 0<=at-old.get('observedAt',0)<=15:
        game['play']=before;game['lastPlayId']=previous
        return
    if summary and 0<=at-old.get('observedAt',0)<=8:
        # A summary can arrive just behind the live scoreboard.
        if old.get('play') and (older or (not current and not info.get('lastPlay'))):
            game['play']=old['play']
            if previous:game['lastPlayId']=previous
    # A quarter boundary or administrative event can have an ID without
    # an animatable play. A sparse drive header must not erase that anchor
    # and make the same play look new on the next league poll.
    if summary and previous and not current and not game.get('play') and not game.get('timeout'):
        observed=old.get('situationAt',old.get('observedAt',0))
        same_text=not info.get('lastPlay') or info['lastPlay']==old.get('info',{}).get('lastPlay')
        if same_text and 0<=at-observed<=35:
            game['lastPlayId']=previous
            game['situationAt']=observed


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
            if g.get('timeout'):
                # A quick timeout must not erase a penalty we just received.
                # Finish the yellow-flag pages, then show the timeout banner.
                if not self.active.get(ident,{}).get('play',{}).get('penalty'):
                    self.active.pop(ident,None)
                flags=[e for e in self.pending.get(ident,[]) if e['play'].get('penalty') and 0<=now-e['at']<=30]
                if flags:self.pending[ident]=flags
                else:self.pending.pop(ident,None)
                self.state[ident]=(sig,now,seen)
                continue
            play=g.get('play')
            active=self.active.get(ident)
            if active and now-active['started']>=active['duration']:
                self.active.pop(ident,None);active=None
            queue=[e for e in self.pending.get(ident,[]) if 0<=now-e['at']<=30]
            def put(p,enforcement_only=False):
                # Keep the sequence in order. Bounded backlog favors flags over
                # routine plays if the feed arrives in an unusual burst.
                queue.append(dict(play=p,game=g['id'],at=now,enforcementOnly=enforcement_only))
                if len(queue)>5:
                    drop=next((i for i,e in enumerate(queue) if not e['play'].get('penalty')),0)
                    queue.pop(drop)
            def flag_key(p):return p['id']+':flag'
            def known(p):return flag_key(p) in seen if p.get('penalty') else p['id'] in seen
            def accept(raw):
                nonlocal active
                p=dict(raw)
                previous=p.pop('preceding',None)
                flag=bool(p.get('penalty'))
                already=known(p)
                # A prior actual snap in a recovered compound or adjacent drive
                # event has its own ID. Never repeat a snap already on screen.
                if previous and flag and previous['id'] not in seen and not p.get('prior') and not already:
                    p['prior']=previous
                    seen.append(previous['id'])
                if p.get('prior') and p['prior']['id'] in seen and p['prior']['id']!=p['id']+':snap' and p['prior'] is not previous:
                    p.pop('prior',None)
                same_active=active if active and active['play']['id']==p['id'] else None
                same_pending=next((e for e in queue if e['play']['id']==p['id']),None)
                for event in (same_active,same_pending):
                    if not event:continue
                    original=event['play']
                    if flag and not original.get('penalty'):
                        if event is same_active:
                            # The snap already started; let it finish (unless
                            # explicitly nullified) and queue enforcement once.
                            if not already:
                                follow=dict(p);follow.pop('prior',None)
                                put(follow,True)
                            if p.get('noPlay') or p.get('penaltyStatus')=='OFFSETTING':
                                self.active.pop(ident,None);active=None
                        else:
                            # The snap hasn't started. One combined replay
                            # can show it and the actual penalty in order.
                            if not p.get('prior') and not p.get('noPlay') and p.get('penaltyStatus')!='OFFSETTING':
                                p['prior']=original
                            event['play']=p
                        already=True
                        continue
                    if original.get('penalty') and not flag:continue
                    updated=dict(p)
                    if event.get('enforcementOnly'):updated.pop('prior',None)
                    elif original.get('prior') and not updated.get('prior') and not updated.get('noPlay'):
                        updated['prior']=original['prior']
                    event['play']=updated
                    if event is same_active:event['duration']=duration(updated)
                    already=True
                if not already and not baseline:
                    if flag and p['id'] in seen:
                        # A late correction to a completed snap gets a fresh
                        # flag, not a second playback of the snap itself.
                        p.pop('prior',None)
                    put(p,flag and p['id'] in seen)
                if p['id'] not in seen:seen.append(p['id'])
                if flag and flag_key(p) not in seen:seen.append(flag_key(p))
            if play:
                recent=g.get('recentPlays',[])
                if not baseline and recent and recent[-1]['id']==play['id']:
                    # If the latest normal play already arrived on the compact
                    # feed, a newly recovered intervening flag must still play.
                    anchor=next((i for i,p in enumerate(recent[:-1]) if p['id'] in seen),None)
                    if anchor is not None:
                        for historical in recent[anchor+1:-1]:
                            if not known(historical):accept(historical)
                accept(play)
            elif g.get('lastPlayId'):
                if active and active['play']['id']==g['lastPlayId'] and not active['play'].get('penalty'):
                    self.active.pop(ident,None)
                queue=[e for e in queue if e['play']['id']!=g['lastPlayId'] or e['play'].get('penalty')]
            if queue:self.pending[ident]=queue
            else:self.pending.pop(ident,None)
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
            if current and (now-current['started']>=current['duration'] or elapsed<current['sceneStart'] or current['game']!=g['id']):
                self.active.pop(ident,None)
                current=None
            if ident in scores.get('_celebrations',{}) and w.get('celebrationArea')=='full':continue
            if g.get('timeout') and not (current and current['play'].get('penalty')) and not any(e['play'].get('penalty') for e in self.pending.get(ident,[])):continue
            if not current:
                queue=self.pending.get(ident,[])
                while queue:
                    event=queue.pop(0)
                    if event['game']==g['id'] and 0<=now-event['at']<=30:
                        current=dict(event,started=now,sceneStart=elapsed,duration=duration(event['play']))
                        self.active[ident]=current
                        break
                if not queue:self.pending.pop(ident,None)
            if current:result[ident]=current
        if result:scores['_replays']=result
        return scores


def penalty_pages(play):
    pages=[play['title']]
    detail=play.get('detail','')
    if detail and detail not in ('PENALTY',play['title']):
        # 15 glyphs fit the smallest supported 96px football footer.
        detail=detail.replace('ROUGHING THE ','ROUGHING ').replace('DEFENSIVE ','DEF ').replace('OFFENSIVE ','OFF ')
        pages.extend(textwrap.wrap(detail,15,break_long_words=False,break_on_hyphens=False))
    if play.get('penaltyStatus'):pages.append(play['penaltyStatus'])
    if play.get('penaltyExtra'):pages.append(play['penaltyExtra'])
    pages.extend(play.get('additionalFlags',[]))
    if play.get('spot'):pages.append('BALL '+play['spot'])
    return pages


def duration(play):
    return (max(DURATION,2*len(penalty_pages(play))) if play.get('penalty') else DURATION)+(PLAY_LEAD if play.get('prior') else 0)


def stage(play,age):
    if play.get('prior'):
        if age<PLAY_LEAD:return play['prior'],age
        age-=PLAY_LEAD
    return play,age


def caption(play,age):
    if play.get('penalty'):
        pages=penalty_pages(play)
        return pages[min(int(max(0,age)//2),len(pages)-1)]
    if age<1.8:return play['title']
    if age>=3.8 and play.get('finish'):return (play['finish']+' '+play.get('spot','')).strip()
    if age>=4 and play.get('spot'):return play['title']+'  '+play['spot']
    return play.get('detail') or play['title']


def field(tile,game,layout,replay,elapsed,w=None,logos=None):
    """Paint within the existing two-row footer. Positions run away goal to home goal."""
    from PIL import Image, ImageDraw
    from .render import paint_text
    half=halftime(game)
    w=w or {}
    flag_active=bool(replay and replay['game']==game['id'] and replay['play'].get('penalty') and 0<=elapsed-replay['sceneStart']<replay['duration'])
    timeout_title=game.get('timeout') if not flag_active and not game.get('stale') and w.get('scoreboardTimeouts',True) else ''
    if not half and not timeout_title:
        if not replay or replay['game']!=game['id'] or game.get('stale'):return False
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
    def label(value,y,hh,color,badge=''):
        left=pad
        if badge:
            team=next((game[k] for k in ('away','home') if game[k]['abbreviation'].upper()==badge),None)
            logo=logos.fitted(w['scoreboardLeague'],team['id'],hh,hh) if logos and team and w.get('scoreboardLogos',True) else None
            if logo is not None:
                left=max(pad,(width-hh-2*pad-len(value)*6*max(1,hh//7))//2)
                tile.alpha_composite(logo,(left,y))
                left+=hh+2*pad
            else:value=badge+' '+value
        box=Image.new('RGBA',(width-left-pad,hh))
        paint_text(box,value,dict(font='pixel',fontSize=0,textSizing='fit',textEffect='none',
            color=color,dimColor='#000000',align='center',type='text',fontRendering='crisp'))
        tile.alpha_composite(box,(left,y))
    if timeout_title and not half:
        rect(0,top,width,bottom-top+1,'#543410')
        label(timeout_title,top+pad,unit,'#ffe17c')
        counts=[game[k]['abbreviation']+' '+str(game['info'][k+'Timeouts']) for k in ('away','home')
                if k+'Timeouts' in game.get('info',{})]
        label('TO   '+'   '.join(counts) if counts else 'CLOCK STOPPED',height-unit-1,unit,'#ffffff')
        return True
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
    play,phase=stage(replay['play'],age)
    start,land,end=[play.get(k) for k in ('start','landing','end')]
    y=bottom-2*pad
    if play['title'].startswith(('FG ','FIELD GOAL')) and land in (0,100):
        post=x_at(land)
        for dx in (-2*pad,2*pad):rect(post+dx,top,pad,4*pad,'#ffdb4c')
        rect(post-2*pad,top+3*pad,5*pad,pad,'#ffdb4c')
        rect(post,top+3*pad,pad,bottom-top-3*pad+1,'#ffdb4c')
    dest=land if land is not None else end
    if play.get('penalty'):
        # Show a yellow flag even without a reliable yard line. The ball
        # moves only when both enforcement endpoints are known.
        flag=min(width-zone-4*pad,x_at(start)) if start is not None else zone
        rect(max(zone,flag),top+pad,pad,max(1,bottom-top-pad),'#ffdc42')
        rect(max(zone,flag),top+pad,min(4*pad,width-zone-flag),2*pad,'#ffdc42')
    if dest is not None:
        if start is None:start=dest
        def track(a,b,progress,lift,color):
            steps=max(1,abs(x_at(b)-x_at(a)))
            for j in range(int(progress*steps)+1):
                f=j/steps
                x=x_at(a+(b-a)*f)
                row=y-int(4*f*(1-f)*lift+.5)
                if j%(2*pad)==0:rect(x,row,pad,pad,color)
            return x,row
        motion_age=max(0,phase-2) if play.get('penalty') else phase
        x,row=track(start,dest,min(1,motion_age/2.2),max(0,y-top-pad) if play['arc'] and start!=dest else 0,
                    '#ffdc42' if play.get('penalty') else '#d8f995')
        if end is not None and end!=dest and motion_age>=2.2:
            rect(x_at(dest),top+pad,pad,y-top,'#ffffff')
            x,row=track(dest,end,min(1,(motion_age-2.2)/1.6),0,'#7adfff')
        rect(x-pad,row-pad,3*pad,3*pad,'#ff7c2c')
        rect(x-2*pad,row,5*pad,pad,'#ff7c2c')
        rect(x-pad,row,3*pad,pad,'#ffffff')
    label(caption(play,phase),height-unit-1,unit,'#ffdc65' if play.get('penalty') or phase<1.8 else '#ffffff',play.get('badge') if phase<1.8 else '')
    rect(0,height-1,int(width*(1-age/replay['duration'])),1,'#539bbd')
    return True
