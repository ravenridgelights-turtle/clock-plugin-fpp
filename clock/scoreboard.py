"""Readable scoreboard sections with independent typography and bounded cells."""
import re
from datetime import datetime
from PIL import Image,ImageDraw
from .sports import scoreboard_game
from .config import zone
from .game_info import footer,period_name,ticking_game,field_position

PARTS=('team','status','start','matchup','meta')


def text_style(w,part):
    if part in ('away','home') and part not in w.get('scoreboardText',{}):part='team'
    styles=w.get('scoreboardText',{})
    parent={'winner':'status','awayTimeouts':'timeouts','homeTimeouts':'timeouts'}.get(part)
    style=dict(font='pixel',fontSize=0,color='#dce3ec',align='center',visible=True,fontRendering='crisp')
    if parent:style.update(styles.get(parent,{}))
    if part=='down' and w.get('scoreboardLayout')=='adaptive':style['color']='#ff525c'
    return style | styles.get(part,{})


def custom_footer(w):
    styles=w.get('scoreboardText',{})
    return any(styles.get(k,{}).get('text') or styles.get(k,{}).get('visible') is False for k in ('start','matchup','meta'))


def game_strip(w,game,width,height):
    if not game or w.get('scoreboardLayout')!='adaptive' or w.get('scoreboardInfo','auto')!='auto':
        return ''
    if width<96 or height<48 or not w.get('scoreboardDetails',True):return ''
    # An explicitly customized legacy footer keeps its original cells.
    if custom_footer(w):return ''
    live=game['state']=='in'
    if live and w['scoreboardLeague'] in ('nfl','ncaaf') and not w.get('scoreboardLivePeriods'):
        return 'drive'
    if (w.get('scoreboardPeriods',True) if game['state']=='post' else live and w.get('scoreboardLivePeriods')):
        if any(game[k].get('lines') for k in ('away','home')):return 'table'
    return 'result' if game['state']=='post' else ''


def kickoff_cells(w,game,styles,width,pad,base):
    """Keep the start and channel together. A long network gets its own line."""
    from .render import run_width,text_font
    network=game.get('info',{}).get('broadcast','')
    if not network or w.get('scoreboardStartZone','panel')!='panel':return None
    gap=4*pad
    # Use wide digits so the cells stay put across different dates and times.
    for size in dict.fromkeys((base,max(7,base*3//4),max(7,base//2),7,6,5)):
        a,b=(run_width(text,s,text_font(s),s['fontSize'] or size)
             for s,text in ((styles['start'],'08/28 10:58P'),(styles['meta'],network)))
        left=(width-a-b-gap)//2
        if left>=pad:
            return {'start':(left,a),'meta':(left+a+gap,b)}
    return None


def geometry(w,width,height,game=None):
    pad=max(1,height//64);base=max(7,height*7//64)
    styles={k:text_style(w,k) for k in PARTS}
    wanted=lambda key:styles[key]['fontSize'] or base
    footer_rows=[];kickoff=None
    if w.get('scoreboardDetails',True) and w.get('scoreboardLayout')!='compact' and height>=40:
        if (game and game['state']=='pre' and w.get('scoreboardLayout')=='adaptive'
                and w.get('scoreboardInfo','auto') in ('auto','broadcast') and not custom_footer(w)):
            kickoff=kickoff_cells(w,game,styles,width,pad,base)
            groups=[['start','meta'],['matchup']] if kickoff else [['start'],['meta'],['matchup']]
        else:
            groups=[['start','matchup'],['meta']]
        for group in groups:
            keys=[k for k in group if styles[k]['visible']]
            if keys:footer_rows.append((keys,max(wanted(k) for k in keys)))
    footer={};foot=0
    if footer_rows:
        available=max(len(footer_rows),height//2-1-pad*(len(footer_rows)+1));total=sum(h for _,h in footer_rows)
        heights=[min(h,max(1,h*available//total)) for _,h in footer_rows]
        foot=1+pad*(len(footer_rows)+1)+sum(heights);y=height-foot+1+pad
        for (keys,_),hh in zip(footer_rows,heights):
            for i,key in enumerate(keys):
                x=width*i//len(keys)+pad;right=width*(i+1)//len(keys)-pad
                if kickoff and key in kickoff:x,span=kickoff[key]
                else:span=right-x
                footer[key]=(x,y,max(1,span),hh)
            y+=hh+pad
    ribbon=w.get('scoreboardLayout')=='broadcast' and w.get('scoreboardDetails',True) and height>=54 and width>=104
    strip=game_strip(w,game,width,height)
    if ribbon or strip=='table':foot=1+4*pad+3*base
    if strip=='drive':foot=1+3*pad+2*base
    if strip=='result':foot=1+2*pad+base if w.get('scoreboardWinner',True) and any(game[k].get('winner') for k in ('away','home')) and styles['status']['visible'] and text_style(w,'winner')['visible'] else 0
    if strip:footer={}
    body=height-foot;side=max(1,width*27//100);middle=width-2*side
    team_h=min(wanted('team'),max(1,body//3)) if styles['team']['visible'] and height>=24 else 0
    status_h=min(wanted('status'),max(1,body//3)) if styles['status']['visible'] and height>=32 else 0
    above=w.get('scoreboardTopClock',w.get('scoreboardLayout')=='broadcast')
    return dict(strip=strip,pad=pad,body=body,side=side,footer=footer,teamH=team_h,statusH=status_h,ribbon=ribbon,
                logo=max(1,min(side-2*pad,body-team_h-4*pad)),
                score=(side+pad,3*pad+(status_h if above else 0),max(1,middle-2*pad),max(1,body-5*pad-status_h)),
                status=(side+pad,pad if above else body-pad-status_h,max(1,middle-2*pad),status_h))


def label_plan(text,w,part,width,height,fallback='',minimum_size=7):
    from .render import run_width,text_font
    style=text_style(w,part);size=min(style['fontSize'] or height,height)
    if style.get('textSizing','height')=='height' and not style['fontSize'] and style.get('textMotion') not in ('scrollOverflow','scrollLeft','scrollRight'):
        if part in ('away','home','status') and width<32:minimum_size=5
        minimum=min(minimum_size,height)
        while size>minimum and run_width(text,style,text_font(style),size)>width:
            measured=run_width(text,style,text_font(style),size)
            size=max(minimum,min(size-1,size*width//measured))
        if fallback and run_width(text,style,text_font(style),size)>width:text=fallback
        if run_width(text,style,text_font(style),size)>width:
            shortened=text
            while shortened and run_width(shortened+'..',style,text_font(style),size)>width:shortened=shortened[:-1]
            text=(shortened+'..') if shortened else ''
    return dict(text=text,style={**w,**style,'fontSize':max(1,size),'textSizing':style.get('textSizing','height'),'textDepth':style.get('textDepth',0),'textMotion':style.get('textMotion','none'),'textEffect':style.get('textEffect','none')})


def team_rows(w,team,timezone):
    title=w.get('scoreboardWaitingTitle','NEXT GAME')
    message=w.get('scoreboardWaitingText','Schedule not announced')
    if w.get('scoreboardCard')=='season' and not (w.get('scoreboardStreaming') and w.get('scoreboardDelay')):
        year=str(team.get('season',''))
        if team.get('seasonType'):title=(year+' '+team['seasonType']).strip()
        elif year and team.get('seasonComplete'):title=year+' COMPLETE'
    stat=w.get('scoreboardStat','record')
    at=team.get('recordAt' if stat=='record' else 'profileAt')
    if w.get('scoreboardCard')=='club' and team.get(stat) and at and not (w.get('scoreboardStreaming') and w.get('scoreboardDelay')):
        try:
            stamp=datetime.fromtimestamp(at,zone(timezone))
            prefix={'rank':'#','previousRecord':'PREV ','conferenceRecord':'CONF '}.get(stat,'')
            title=prefix+str(team[stat])+'  '+stamp.strftime('%m/%d/%y')
        except (ValueError,TypeError,OverflowError,OSError):pass
    if team.get('scheduleUnavailable'):message=w.get('scoreboardOfflineText') or 'Schedule unavailable'
    return title,message


def section_text(w,game,template,value):
    if not template:return value
    from .render import expand
    g=game or {}
    data=dict(value=value,league=w['scoreboardLeague'].upper(),clock=g.get('clock',''),
              period=g.get('period') or '',status=display_status(g,w['scoreboardLeague']) if g else '')
    for side in ('away','home'):
        team=g.get(side,{})
        for token,key in [('team','abbreviation'),('name','name'),('record','record'),('score','score')]:
            data[side+token]='' if key=='score' and g.get('state')=='pre' else team.get(key,'')
    if any(k.lower().endswith('score') and data.get(k.lower()) in ('','?',None)
           for k in re.findall(r'\{([a-zA-Z0-9_]+)\}',template)):return value
    return expand(template,data)


def paint(tile,w,scores,now,timezone,logos=None):
    from .render import paint_text,paint_icon
    from .game_info import venue_weather
    width,height=tile.size;d=ImageDraw.Draw(tile)
    game=ticking_game(w,scoreboard_game(w,scores,now.timestamp()),now.timestamp())
    g=geometry(w,width,height,game)
    weather=scores.get('_venue',{}).get(w.get('id'))
    if (game and w.get('scoreboardOutdoor') is True and not w.get('scoreboardHideWeather') and weather and
        all(game.get(k)==weather.get(k) for k in ('id','state','date'))):
        game=dict(game,info={**game.get('info',{}),**weather['info']})
    info=(game or {}).get('info',{})
    def label(text,rect,part,fallback=''):
        x,y,ww,hh=rect
        if ww<1 or hh<1 or not text_style(w,part)['visible']:return
        # A customized possession row gives the two labels independent cells.
        styles=w.get('scoreboardText',{})
        if (part=='start' and game and game['state']=='in' and w.get('scoreboardLayout','classic')!='classic'
                and ('holder' in styles or 'ball' in styles) and not styles.get('start',{}).get('text')):
            team=next((game[k] for k in ('away','home') if game[k]['id'] and game[k]['id']==info.get('possession')),None)
            if team:
                parts=[(key,value) for key,value in [('holder',team['abbreviation']),('ball','BALL')] if text_style(w,key)['visible']]
                for i,(key,value) in enumerate(parts):
                    left=i*ww//len(parts)
                    label(value,(x+left,y,(i+1)*ww//len(parts)-left,hh),key)
                return
        if (w.get('scoreboardWeatherIcon') and 'weatherCode' in info and text and ww>hh*2 and
            text==venue_weather(w,info,game['state'])):
            badge=Image.new('RGBA',(hh,hh))
            paint_icon(badge,w,dict(code=info['weatherCode'],isDay=info.get('weatherDay',True)))
            tile.alpha_composite(badge,(x,y));x+=hh+1;ww-=hh+1
        template=text_style(w,part).get('text','')
        text=section_text(w,game,template,text)
        if template:fallback=''
        small=not game or part=='start' or g['ribbon'] or g['strip'] or (game['state']=='pre' and part in ('meta','matchup'))
        planned=label_plan(text,w,part,ww,hh,fallback,5 if small else 7);target=Image.new('RGBA',(ww,hh))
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
        label('NO CURRENT GAME' if w.get('scoreboardLeague','nfl') in scores else 'ESPN UNAVAILABLE',(1,height//3,width-2,max(1,height//3)),'missing' if 'missing' in w.get('scoreboardText',{}) else 'status')
        return
    pad,body,side=g['pad'],g['body'],g['side']
    for key,x in (('away',0),('home',width-side)):
        team=game[key]
        d.rectangle((x,0,x+side-1,body-1),fill='#141923')
        d.rectangle((x,0,x+side-1,pad-1),fill=w.get('accent','#ffcf4a') if team['id']==w.get('scoreboardTeam') else team.get('color','#303947'))
        logo=logos.fitted(w['scoreboardLeague'],team['id'],g['logo'],g['logo']) if logos and w.get('scoreboardLogos',True) else None
        if logo is not None:tile.alpha_composite(logo,(x+(side-g['logo'])//2,3*pad))
        else:label(team['abbreviation'],(x+pad,3*pad,max(1,side-2*pad),max(1,body-(0 if g['ribbon'] or g['strip'] else g['teamH'])-5*pad)),key)
        if logo is None and (g['ribbon'] or g['strip'] or w.get('scoreboardNames')!='name' or width<96):continue
        label(team['name'] if w.get('scoreboardNames')=='name' else team['abbreviation'],(x+pad,body-pad-g['teamH'],max(1,side-2*pad),g['teamH']),key,team['abbreviation'])
    x,y,ww,hh=g['score'];score=Image.new('RGBA',(ww,hh))
    score_style=w.get('scoreboardText',{}).get('score',{})
    value=w.get('scoreboardVs','VS') if game['state']=='pre' else game['away']['score']+w.get('scoreboardSeparator',' - ')+game['home']['score']
    paint_text(score,section_text(w,game,score_style.get('text'),value),{**w,**score_style})
    tile.alpha_composite(score,(x,y))
    status=display_status(game,w['scoreboardLeague']);key='status'
    if g['strip'] in ('table','result') and game['state']=='post' and w.get('scoreboardWinner',True):
        winner=next((game[k] for k in ('away','home') if game[k].get('winner')),None)
        if winner and text_style(w,'status')['visible'] and text_style(w,'winner')['visible']:status=winner['abbreviation']+' WINS';key='winner'
    if game['state']=='in' and not w.get('scoreboardClock',True) and game.get('clock') and game['clock'] in status:
        status=status.replace(game['clock'],'').strip() or 'LIVE'
    label(status,g['status'],key,{'UPCOMING':'NEXT','HALFTIME':'HALF','INTERMISSION':'INT'}.get(status.upper(),''))
    replay=scores.get('_replays',{}).get(w['id'])
    if g['strip']=='drive' and w.get('scoreboardReplay',True):
        from .football import field
        d.rectangle((0,body,width-1,height-1),fill='#101c31')
        d.line((0,body,width-1,body),fill='#53667d')
        if field(tile,game,g,replay,w.get('_elapsed',0),w,logos):return
    if weather_page(w,game,now.timestamp()) and (g['strip'] or g['footer']):
        unit=max(7,height*7//64)
        d.rectangle((0,body,width-1,height-1),fill='#102d40')
        d.line((0,body,width-1,body),fill='#54afcc')
        place=info.get('city') or info.get('venue') or 'GAME WEATHER'
        label(place.upper(),(pad,body+1+pad,width-2*pad,unit),'matchup')
        label(venue_weather(w,info,game['state']),(pad,height-unit-pad,width-2*pad,unit),'meta')
        return
    if g['strip']:
        paint_strip(tile,w,game,g,label,now)
        return
    if g['ribbon'] and game['state']!='pre':
        broadcast(tile,w,game,g,label,logos,now)
        return
    if g['footer']:
        d.line((0,body,width-1,body),fill='#38404b')
        try:
            date=datetime.fromisoformat(game['date'].replace('Z','+00:00')).astimezone(zone(timezone))
            start=f"{date.month:02d}/{date.day:02d} {date.hour%12 or 12}:{date.minute:02d}"+('A' if date.hour<12 else 'P')
        except (ValueError,TypeError):start='START TBD'
        values=footer(w,game,now,start,display_status(game,w['scoreboardLeague']))
        for part,rect in g['footer'].items():
            key=part
            if game['state']=='in' and w.get('scoreboardLayout')!='classic':
                if part=='matchup' and values[part].startswith('TO '):key='timeouts'
                if part=='meta' and values[part]==footer(dict(w,scoreboardInfo='down'),game,now,start,'')['meta'] and game.get('info',{}).get('down'):key='down'
            label(values[part],rect,key if key in w.get('scoreboardText',{}) else part)


def period_window(game,league,width,unit,seconds):
    count=max(game.get('period') or 0,*(len(game[k].get('lines',[])) for k in ('away','home')))
    if game['state']=='in':count=max(count,{'mlb':9,'nhl':3}.get(league,4))
    count=max(1,min(20,count))
    capacity=max(1,width//(2*unit+2))
    pages=(count+capacity-1)//capacity
    page=(int(seconds)//4)%pages
    start=page*capacity
    return range(start+1,min(count,start+capacity)+1)


def weather_due(timestamp,elapsed=0,duration=None):
    # Repeating 10-second scenes could otherwise miss a fixed wall-clock slot forever.
    if duration and duration<20:return elapsed>=duration-min(4,duration*.3)
    return int(timestamp//4)%5==4


def weather_page(w,game,timestamp):
    from .game_info import venue_weather
    info=game.get('info',{})
    return (w.get('scoreboardLayout')=='adaptive' and w.get('scoreboardInfo','auto')=='auto'
            and (w.get('scoreboardOutdoor') is True or info.get('weatherSource')=='sample')
            and info.get('weatherSource') and not game.get('stale')
            and game['state'] in ('pre','in') and w['h']>=40 and not custom_footer(w)
            and (info['weatherSource']=='sample' or weather_due(timestamp,w.get('_elapsed',0),w.get('_sceneDuration'))) and bool(venue_weather(w,info,game['state'])))


def paint_strip(tile,w,game,g,label,now):
    width,height=tile.size;d=ImageDraw.Draw(tile)
    pad=g['pad'];body=g['body'];side=g['side'];unit=max(7,height*7//64)
    top=body+1+pad;step=unit+pad;info=game.get('info',{})
    if body>=height:return
    d.rectangle((0,body,width-1,height-1),fill='#101c31')
    d.line((0,body,width-1,body),fill='#53667d')
    if g['strip']=='result':
        label(display_status(game,w['scoreboardLeague']),(pad,top,width-2*pad,unit),'meta')
        return
    if g['strip']=='drive':
        for key,x in (('away',0),('home',width-side)):
            team=game[key]
            d.rectangle((x,body+1,x+side-1,height-1),fill='#1c2c42')
            d.rectangle((x,height-pad,x+side-1,height-1),fill=team.get('color') or '#607080')
            if w.get('scoreboardPossession',True) and team.get('id') and team['id']==info.get('possession'):
                cx=x+side//2;cy=top+unit//2;r=unit//2
                d.ellipse((cx-2*r,cy-r,cx+2*r,cy+r),fill='#c66530')
                d.line((cx-r,cy,cx+r,cy),fill='white')
                for i in (-r+1,0,r-1):d.line((cx+i,cy-1,cx+i,cy+1),fill='white')
            if w.get('scoreboardTimeouts',True) and info.get(key+'Timeouts') is not None:
                label('TO '+str(info[key+'Timeouts']),(x+pad,top+step,side-2*pad,unit),key+'Timeouts')
        down=info.get('down','')
        if not down and info.get('downNumber') and 'distance' in info:down=f"{info['downNumber']} & {info['distance']}"
        yard=info.get('yard','')
        if yard and down.endswith(' '+yard):down=down[:-len(yard)].strip()
        span=width-2*(side+pad)
        if w.get('scoreboardDown',True):label(down,(side+pad,top,span,unit),'down')
        if w.get('scoreboardYard',True):label(yard,(side+pad,top+step,span,unit),'yard')
        return
    left=max(side*3//4,unit*3+pad)
    nums=period_window(game,w['scoreboardLeague'],width-left,unit,now.timestamp())
    for row,key in enumerate(('periods','awayPeriods','homePeriods')):
        y=top+row*step
        team=game['away' if row==1 else 'home'] if row else None
        if team:
            d.rectangle((0,y,pad,y+unit-1),fill=team.get('color') or '#607080')
            label(team['abbreviation'],(2*pad,y,left-3*pad,unit),'away' if row==1 else 'home')
        else:label('FIN' if game['state']=='post' else 'LIVE',(pad,y,left-2*pad,unit),'meta')
        for j,num in enumerate(nums):
            x=left+(width-left)*j//len(nums);right=left+(width-left)*(j+1)//len(nums)
            if not row or j%2==0:d.rectangle((x,y,right-1,y+unit-1),fill='#223a55' if not row else '#172a42')
            if team:
                lines=team.get('lines',[])
                value=str(lines[num-1]) if num<=len(lines) and lines[num-1] is not None else '-'
            else:value=period_name(game,w['scoreboardLeague'],num)
            label(value,(x,y,right-x-pad,unit),key)


def broadcast(tile,w,game,g,label,logos,now):
    """Two team rows with period cells, independent of the total score above."""
    from .game_info import possession
    width,height=tile.size
    league=w['scoreboardLeague'];info=game.get('info',{})
    draw=ImageDraw.Draw(tile);pad=g['pad'];body=g['body'];unit=max(7,height*7//64)
    step=unit+pad;top=body+1+pad;split=width*59//100
    draw.rectangle((0,body,width-1,height-1),fill='#101c31')
    draw.line((0,body,width-1,body),fill='#5c7993')
    draw.line((split,body+1,split,height-1),fill='#47607c')
    count={'nhl':3,'mlb':9}.get(league,4)
    n=min(count,max(3,(split-unit-3*pad)//(2*unit)))
    last=max(n,min(20,game.get('period',0) or len(game['away'].get('lines',[]))))
    if league=='mlb':last=max(n,min(last+n//2,max(count,last)))
    left=unit+3*pad
    for r,key in enumerate(('periods','awayPeriods','homePeriods')):
        y=top+r*step
        team=game['away' if r==1 else 'home'] if r else None
        if team:
            draw.rectangle((0,y,left-2*pad-1,y+unit-1),fill=team.get('color') or '#303947')
            logo=logos.fitted(league,team['id'],unit,unit) if logos and w.get('scoreboardLogos',True) else None
            if logo:tile.alpha_composite(logo,(pad,y))
            else:label(team['abbreviation'][:1],(pad,y,unit,unit),'team')
        for j in range(n):
            num=last-n+1+j
            x=left+j*(split-left)//n;right=left+(j+1)*(split-left)//n
            if num==game.get('period') and game['state']=='in':
                draw.rectangle((x,y,right-1,y+unit-1),fill='#215477')
            if not team:value=period_name(game,league,num)
            else:
                lines=team.get('lines',[])
                value=str(lines[num-1]) if num<=len(lines) and lines[num-1] is not None else '-'
            label(value,(x,y,right-x-pad,unit),key)
    x=split+2*pad;span=width-x-pad
    if game['state']=='post':
        values=footer(w,game,now,'','FINAL')
        label(values['start'],(x,top,span,unit),'start')
        label(info.get('broadcast','') or league.upper(),(x,top+step,span,unit),'meta')
        label(info.get('city',''),(x,top+2*step,span,unit),'matchup')
        return
    feature=w.get('scoreboardInfo','auto')
    values=footer(w,game,now,'',display_status(game,league))
    down=info.get('down') or (str(info['downNumber'])+' & '+str(info['distance']) if info.get('downNumber') and 'distance' in info else '')
    label(possession(w,game) or (values['start'] if not info.get('possession') else ''),(x,top,span,unit),'start')
    label(values['meta'] if feature!='auto' else down or info.get('yard') or (values['meta'] if not values['meta'].startswith(('P1 ','Q1 ','I1 ')) else ''),(x,top+step,span,unit),'down')
    y=top+2*step
    pos=field_position(game) if league in ('nfl','ncaaf') and w.get('scoreboardField',True) else None
    if pos is None:
        label(values['matchup'] if values['matchup'].startswith('TO ') else info.get('yard',''),(x,y,span,unit),'timeouts')
    else:
        draw.rectangle((x,y,x+span-1,y+unit-1),fill='#12614e')
        for j in range(1,10):
            px=x+j*(span-1)//10
            draw.line((px,y,px,y+(unit-1 if j==5 else unit//3)),fill='#8dd6aa')
        px=x+pos*(span-1)//100
        draw.line((px,y,px,y+unit-1),fill='#ffda46',width=pad+1)


def game_status(game):
    if game['state']=='post':return 'FINAL'
    detail=game.get('detail','');clock=game.get('clock','')
    stopped=any(word in detail.upper() for word in ('HALFTIME','INTERMISSION','END','DELAY','SUSPEND','POSTPON','CANCEL'))
    if game['state']=='in' and clock and clock not in detail and not stopped:return (detail+' '+clock).strip()
    return detail or ('LIVE' if game['state']=='in' else 'UPCOMING')


def display_status(game,league):
    if game.get('stale') and game['state']=='in':return 'STALE'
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
