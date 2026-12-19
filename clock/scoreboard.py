"""Readable scoreboard sections with independent typography and bounded cells."""
from datetime import datetime
from PIL import Image,ImageDraw
from .sports import scoreboard_game
from .config import zone
from .game_info import footer,period_name

PARTS=('team','status','start','matchup','meta')


def text_style(w,part):
    return dict(font='pixel',fontSize=0,color='#dce3ec',align='center',visible=True,fontRendering='crisp') | w.get('scoreboardText',{}).get(part,{})


def geometry(w,width,height):
    pad=max(1,height//64);base=max(7,height*7//64)
    styles={k:text_style(w,k) for k in PARTS}
    wanted=lambda key:styles[key]['fontSize'] or base
    footer_rows=[]
    if w.get('scoreboardDetails',True) and w.get('scoreboardLayout')!='compact' and height>=40:
        top=[k for k in ('start','matchup') if styles[k]['visible']]
        if top:footer_rows.append((top,max(wanted(k) for k in top)))
        if styles['meta']['visible']:footer_rows.append((['meta'],wanted('meta')))
    footer={};foot=0
    if footer_rows:
        available=max(len(footer_rows),height//2-1-pad*(len(footer_rows)+1));total=sum(h for _,h in footer_rows)
        heights=[min(h,max(1,h*available//total)) for _,h in footer_rows]
        foot=1+pad*(len(footer_rows)+1)+sum(heights);y=height-foot+1+pad
        for (keys,_),hh in zip(footer_rows,heights):
            for i,key in enumerate(keys):
                x=width*i//len(keys)+pad;right=width*(i+1)//len(keys)-pad
                footer[key]=(x,y,max(1,right-x),hh)
            y+=hh+pad
    body=height-foot;side=max(1,width*27//100);middle=width-2*side
    team_h=min(wanted('team'),max(1,body//3)) if styles['team']['visible'] and height>=24 else 0
    status_h=min(wanted('status'),max(1,body//3)) if styles['status']['visible'] and height>=32 else 0
    return dict(pad=pad,body=body,side=side,footer=footer,teamH=team_h,statusH=status_h,
                logo=max(1,min(side-2*pad,body-team_h-4*pad)),
                score=(side+pad,3*pad,max(1,middle-2*pad),max(1,body-5*pad-status_h)),
                status=(side+pad,body-pad-status_h,max(1,middle-2*pad),status_h))


def label_plan(text,w,part,width,height,fallback='',minimum_size=7):
    from .render import plain_measure,text_font
    style=text_style(w,part);size=min(style['fontSize'] or height,height)
    if not style['fontSize']:
        minimum=min(minimum_size,height)
        while size>minimum and plain_measure(text,text_font(style),size)[0]>width:
            measured=plain_measure(text,text_font(style),size)[0]
            size=max(minimum,min(size-1,size*width//measured))
        if fallback and plain_measure(text,text_font(style),size)[0]>width:text=fallback
        if plain_measure(text,text_font(style),size)[0]>width:
            shortened=text
            while shortened and plain_measure(shortened+'..',text_font(style),size)[0]>width:shortened=shortened[:-1]
            text=(shortened+'..') if shortened else ''
    return dict(text=text,style={**w,**style,'fontSize':max(1,size),'textSizing':'height','textDepth':0,'textMotion':'none','textEffect':'none'})


def team_rows(w,team,timezone):
    title=w.get('scoreboardWaitingTitle','NEXT GAME')
    message=w.get('scoreboardWaitingText','Schedule not announced')
    if w.get('scoreboardCard')=='club' and team.get('record') and team.get('recordAt') and not (w.get('scoreboardStreaming') and w.get('scoreboardDelay')):
        try:
            stamp=datetime.fromtimestamp(team['recordAt'],zone(timezone))
            title=team['record']+'  '+stamp.strftime('%m/%d/%y')
        except (ValueError,TypeError,OverflowError,OSError):pass
    if team.get('scheduleUnavailable'):message=w.get('scoreboardOfflineText') or 'Schedule unavailable'
    return title,message


def paint(tile,w,scores,now,timezone,logos=None):
    from .render import paint_text
    width,height=tile.size;g=geometry(w,width,height);d=ImageDraw.Draw(tile)
    game=scoreboard_game(w,scores,now.timestamp())
    def label(text,rect,part,fallback=''):
        x,y,ww,hh=rect
        if ww<1 or hh<1 or not text_style(w,part)['visible']:return
        text=text_style(w,part).get('text','').replace('{value}',text) or text
        planned=label_plan(text,w,part,ww,hh,fallback,5 if not game or part=='start' else 7);target=Image.new('RGBA',(ww,hh))
        paint_text(target,planned['text'],planned['style']);tile.alpha_composite(target,(x,y))
    if not game:
        cached=scores.get('_teams',{}).get(w.get('scoreboardLeague'),{}).get(w.get('scoreboardTeam')) or {}
        team={**w.get('scoreboardProfile',{}),**cached}
        custom=w.get('scoreboardTeamLabel','')
        if w.get('scoreboardTeam') and (team.get('name') or team.get('shortName') or custom or team.get('abbreviation')):
            team.setdefault('id',w['scoreboardTeam'])
            pad=max(1,height//32);card=w.get('scoreboardCard','next')
            identity=card=='identity' or height<32
            banner=card=='banner' and width>=2*height
            if card=='club':
                mid=width//2
                d.rectangle((0,0,mid-1,pad-1),fill=team.get('color') or '#303947')
                d.rectangle((mid,0,width-1,pad-1),fill=team.get('alternateColor') or w.get('accent','#ffcf4a'))
            size=max(1,min(width//2,height*3//8 if not identity else height//2))
            if banner:size=max(1,min(height-2*pad,width//3))
            x=pad if banner else (width-size)//2
            y=(height-size)//2 if banner else pad
            logo=logos.fitted(w['scoreboardLeague'],team['id'],size,size) if logos and w.get('scoreboardLogos',True) else None
            if logo is not None:tile.alpha_composite(logo,(x,y))
            else:label(team.get('abbreviation','') or w['scoreboardLeague'].upper(),(x if banner else pad,y,size if banner else width-2*pad,size),'team')
            gap=max(1,height//48)
            top=pad if banner else pad+size+gap
            left=size+2*pad if banner else pad
            avail=width-left-pad
            row=max(1,(height-top-3*pad-gap)//(2 if identity else 4))
            name=custom or team.get('shortName') or team.get('name') or team['abbreviation'];words=name.split();cut=(len(words)+1)//2
            names=[' '.join(words[:cut]),' '.join(words[cut:])] if len(name)>18 and len(words)>1 else [name]
            for i,value in enumerate(names):label(value,(left,top+i*(row+gap),avail,row if len(names)>1 else 2*row+gap),'team')
            if not identity:
                title,message=team_rows(w,team,timezone)
                label(title,(left,top+2*row+gap+pad,avail,row),'meta')
                label(message,(left,top+3*row+gap+2*pad,avail,row),'status')
            return
        label(w.get('scoreboardLeague','nfl').upper(),(0,0,width,max(1,height//3)),'meta')
        label('NO CURRENT GAME' if w.get('scoreboardLeague','nfl') in scores else 'ESPN UNAVAILABLE',(1,height//3,width-2,max(1,height//3)),'status')
        return
    pad,body,side=g['pad'],g['body'],g['side']
    for team,x in ((game['away'],0),(game['home'],width-side)):
        d.rectangle((x,0,x+side-1,body-1),fill='#141923')
        d.rectangle((x,0,x+side-1,pad-1),fill=w.get('accent','#ffcf4a') if team['id']==w.get('scoreboardTeam') else team.get('color','#303947'))
        logo=logos.fitted(w['scoreboardLeague'],team['id'],g['logo'],g['logo']) if logos and w.get('scoreboardLogos',True) else None
        if logo is not None:tile.alpha_composite(logo,(x+(side-g['logo'])//2,3*pad))
        else:label(team['abbreviation'],(x+pad,3*pad,max(1,side-2*pad),max(1,body-g['teamH']-5*pad)),'team')
        label(team['name'] if w.get('scoreboardNames')=='name' else team['abbreviation'],(x+pad,body-pad-g['teamH'],max(1,side-2*pad),g['teamH']),'team',team['abbreviation'])
    x,y,ww,hh=g['score'];score=Image.new('RGBA',(ww,hh))
    paint_text(score,'VS' if game['state']=='pre' else game['away']['score']+' - '+game['home']['score'],w)
    tile.alpha_composite(score,(x,y))
    label(display_status(game,w['scoreboardLeague']),g['status'],'status')
    if g['footer']:
        d.line((0,body,width-1,body),fill='#38404b')
        try:
            date=datetime.fromisoformat(game['date'].replace('Z','+00:00')).astimezone(zone(timezone))
            start=f"{date.month:02d}/{date.day:02d} {date.hour%12 or 12}:{date.minute:02d}"+('A' if date.hour<12 else 'P')
        except (ValueError,TypeError):start='START TBD'
        values=footer(w,game,now,start,display_status(game,w['scoreboardLeague']))
        for part,rect in g['footer'].items():label(values[part],rect,part)


def game_status(game):
    if game['state']=='post':return 'FINAL'
    detail=game.get('detail','');clock=game.get('clock','')
    stopped=any(word in detail.upper() for word in ('HALFTIME','INTERMISSION','END','DELAY','SUSPEND','POSTPON','CANCEL'))
    if game['state']=='in' and clock and clock not in detail and not stopped:return (detail+' '+clock).strip()
    return detail or ('LIVE' if game['state']=='in' else 'UPCOMING')


def display_status(game,league):
    detail=game_status(game);stopped=any(word in detail.upper() for word in ('HALFTIME','INTERMISSION','END','DELAY','SUSPEND','POSTPON','CANCEL'))
    if game['state']=='pre':return detail if stopped else 'UPCOMING'
    if league=='mlb':return game.get('detail') or ('FINAL' if game['state']=='post' else 'LIVE')
    period=game.get('period',0)
    prefix=period_name(game,league,period)
    if game['state']=='post' and (prefix.startswith('OT') or prefix=='SO'):return 'FINAL/'+prefix
    if game['state']=='in' and not stopped and prefix:
        if prefix=='SO':return prefix
        if game.get('clock'):return prefix+' '+game['clock']
    return detail
