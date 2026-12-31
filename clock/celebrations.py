"""Original procedural sports celebrations and bounded, non-replaying visuals."""
import copy
import math
from PIL import Image,ImageDraw
from .sports import scoreboard_game
from .score_events import points
from .football import Replays

TITLES=dict(score='SCORE!',touchdown='TOUCHDOWN!',fieldGoal='FIELD GOAL',extraPoint='EXTRA POINT',safety='SAFETY',goal='GOAL!',run='RUN SCORED',homeRun='HOME RUN!',twoPointer='BASKET!',threePointer='THREE POINTS!',freeThrow='FREE THROW',win='WINNER!')


class Celebrations:
    def __init__(self):self.records={};self.queue={};self.active={};self.replays=Replays()
    def reset(self):self.records.clear();self.queue.clear();self.active.clear();self.replays.reset()
    def process(self,config,scores,details,now):
        self.replays.observe(config,scores,now)
        wanted={w['id']:w for w in config['widgets'] if w['type']=='scoreboard' and w.get('celebrationEnabled',True)}
        for ident in list(self.records):
            if ident not in wanted:self.records.pop(ident,None);self.queue.pop(ident,None);self.active.pop(ident,None)
        for ident,w in wanted.items():
            game=scoreboard_game(w,scores,now)
            if not game:continue
            report=details.get('_widgets',{}).get(ident,details.get(w['scoreboardLeague']+':'+game['id'],{}));fresh=bool(report and now-report.get('at',0)<=90)
            events=report.get('value',{}).get('events',[]) if fresh else []
            if fresh and report.get('value',{}).get('game') and report.get('at',0)>=game.get('observedAt',0):game=report['value']['game']
            if game['state']!='pre' and any(game[k].get('score')=='?' for k in ('away','home')):continue
            sig=(game['id'],w.get('scoreboardTeam'),w.get('celebrationTeam','both'),w.get('scoreboardStreaming'),w.get('scoreboardDelay'));old=self.records.get(ident)
            state=dict(sig=sig,scores={t['id']:points(t) for t in (game['home'],game['away'])},phase=game['state'],seen=[e['id'] for e in events][-512:],detail=fresh,at=now)
            self.records[ident]=state
            if not old or old['sig']!=sig or now-old['at']>180:continue
            target=w.get('celebrationTeam','both');teams={t['id']:t for t in (game['home'],game['away'])};selected={w.get('scoreboardTeam')} if target=='follow' else {game[target]['id']} if target in ('home','away') else set(teams)
            new=[e for e in events if e['id'] not in old['seen']] if old['detail'] else [];state['seen']=list(dict.fromkeys(old['seen']+state['seen']))[-512:];state['detail']=old['detail'] or fresh
            changes=[];handled=set();claims=dict(old.get('claims',old['scores']));state['claims']=claims
            for e in new:
                if e['team'] in selected:
                    cumulative=points(dict(score=e.get('homeScore' if e['team']==game['home']['id'] else 'awayScore',0)));handled.add(e['team'])
                    if cumulative and cumulative<=claims.get(e['team'],0):continue
                    changes.append((e['kind'],e['team']));claims[e['team']]=max(claims.get(e['team'],0),cumulative)
            for team in selected-handled:
                if state['scores'].get(team,0)>max(old['scores'].get(team,0),claims.get(team,0)) and not (fresh and not old['detail']):
                    kind={'nhl':'goal','mlb':'run'}.get(w['scoreboardLeague'],'score')
                    play=game.get('play',{})
                    if (w['scoreboardLeague'] in ('nfl','ncaaf') and (play.get('title')=='TOUCHDOWN' or play.get('finish')=='TOUCHDOWN')
                            and state['scores'][team]-old['scores'].get(team,0) in (6,7,8)):
                        kind='touchdown'
                    changes.append((kind,team))
                    claims[team]=state['scores'][team]
            if game['state']=='post' and old['phase']!='post':
                winners=[t for t in selected if state['scores'].get(t,0)>max((v for k,v in state['scores'].items() if k!=t),default=0)]
                if winners and w.get('celebrationWin',True):changes.append(('win',winners[0]))
            queue=self.queue.setdefault(ident,[])
            for kind,team in changes:
                if team in teams:queue.append(dict(kind=kind,team=copy.deepcopy(teams[team]),at=now,game=game['id'],league=w['scoreboardLeague']))
            self.queue[ident]=queue[-3:]
    def view(self,config,scores,now,elapsed):
        result=dict(scores);result['_celebrations']={}
        for w in config['widgets']:
            if w['type']!='scoreboard' or not w.get('celebrationEnabled',True):continue
            if len(result['_celebrations'])>=4:break
            ident=w['id'];queue=[e for e in self.queue.get(ident,[]) if now-e['at']<=60];self.queue[ident]=queue
            active=self.active.get(ident)
            if active and (now-active['started']>=active['duration'] or elapsed<active['sceneStart']):self.active.pop(ident,None);active=None
            if not active and queue:
                active=queue.pop(0);active.update(started=now,sceneStart=elapsed,duration=w.get('celebrationWinSeconds',10) if active['kind']=='win' else w.get('celebrationSeconds',7));self.active[ident]=active
            if active:result['_celebrations'][ident]=copy.deepcopy(active)
        if not result['_celebrations']:result.pop('_celebrations')
        return self.replays.visible(config,result,now,elapsed)


def layout(w,width,height,title,kind):
    """Reserve distinct caption, illustration and team-label bands in pixels."""
    from .render import plain_measure,text_font
    pad=max(1,height//64);inner=max(1,width-2*pad)
    minimum=min(max(7,height*7//47),max(1,(height-4*pad)//3))
    if height<18 or width<18:
        return dict(captions=[dict(text=title,box=(0,0,width,height),scroll=kind=='touchdown')],art=None,team=None,minimum=minimum)
    font=text_font(dict(w,font=w.get('celebrationFont','pixel')));wanted=w.get('celebrationFontSize',0)
    measure=lambda text:plain_measure(text,font,min(wanted or minimum,max(1,height//3)))[0]
    words=title.split();lines=[title]
    if kind!='touchdown' and len(words)>1 and measure(title)>inner:
        split=min(range(1,len(words)),key=lambda i:max(measure(' '.join(words[:i])),measure(' '.join(words[i:]))))
        lines=[' '.join(words[:split]),' '.join(words[split:])]
    header=min(max(1,height*2//5),max(height*28//100,(wanted or minimum)*len(lines)+pad*(len(lines)+1)))
    captions=[];available=max(1,header-pad*(len(lines)-1))
    for i,value in enumerate(lines):
        top=pad+available*i//len(lines)+pad*i;bottom=pad+available*(i+1)//len(lines)+pad*i
        hh=max(1,bottom-top);scroll=kind=='touchdown' or plain_measure(value,font,min(minimum,hh))[0]>inner
        captions.append(dict(text=value,box=(pad,top,inner,hh),scroll=scroll))
    label=min(max(minimum,height*16//100),max(1,height//4))
    team=(pad,height-pad-label,inner,label);top=pad+header+pad;bottom=team[1]-pad
    return dict(captions=captions,art=(pad,top,inner,max(1,bottom-top)),team=team,minimum=minimum)


def paint(tile,w,event,age,logos=None,images=None,config=None,now=None):
    """One readable headline; all moving art stays below its reserved band."""
    from .render import paint_text,paint_widget
    from .scoreboard import geometry
    g=geometry(w,*tile.size,w.get('_game'));full=w.get('celebrationArea','center')=='full';x=0 if full else g['side'];y=0;width=tile.width if full else tile.width-2*g['side'];height=tile.height if full else g['body'];width=max(1,width);height=max(1,height)
    area=Image.new('RGBA',(width,height),'#081425');kind=event['kind'];team=event['team'];duration=event.get('duration',7);palette=w.get('celebrationPalette') or [team.get('color','#ffcf4a'),'#ffffff','#42a5ff','#ff3b4e'];title=w.get('celebrationLabels',{}).get(kind) or TITLES.get(kind,'SCORE!')
    def primitives(surface):
        d=ImageDraw.Draw(surface);u=lambda a:round(a*surface.width/128);v=lambda a:round(a*surface.height/64)
        def line(coords,color='#ffffff',thick=1):d.line([(u(a),v(b)) for a,b in coords],fill=color,width=max(1,v(thick)))
        def ellipse(rect,color):d.ellipse((u(rect[0]),v(rect[1]),u(rect[2]),v(rect[3])),fill=color)
        def rect(box,color):d.rectangle((u(box[0]),v(box[1]),u(box[2]),v(box[3])),fill=color)
        def polygon(coords,color):d.polygon([(u(a),v(b)) for a,b in coords],fill=color)
        return line,ellipse,rect,polygon
    def text(value,box,scroll=False,zoom=1,minimum=1):
        left,top,ww,hh=box;target=Image.new('RGBA',(max(1,ww),max(1,hh)))
        size=min(hh,w.get('celebrationFontSize') or (hh if kind=='touchdown' or not scroll else minimum))
        style=dict(w,font=w.get('celebrationFont','pixel'),fontSize=size,color=w.get('celebrationColor','#ffffff'),align='center',visible=True,_partText='',textMotion='scrollLeft' if scroll else 'none',motionSpeed=w.get('celebrationSpeed',20),motionGap=12,textDepth=0,textEffect='none',textSizing='height' if scroll else 'fit',_elapsed=age)
        paint_text(target,value,style)
        if zoom!=1:
            scaled=target.resize((max(1,round(target.width*zoom)),max(1,round(target.height*zoom))),Image.Resampling.NEAREST);left+=(target.width-scaled.width)//2;top+=(target.height-scaled.height)//2;target=scaled
        area.alpha_composite(target,(left,top))
    custom=w.get('celebrationCustom')
    if w.get('celebrationStyle')=='custom' and custom and custom.get('widgets'):
        sx=width/custom['width'];sy=height/custom['height'];local=dict(config or {},width=width,height=height)
        for source in custom['widgets']:
            item=copy.deepcopy(source);item.update(x=round(item['x']*sx),y=round(item['y']*sy),w=max(1,round(item['w']*sx)),h=max(1,round(item['h']*sy)))
            for field in ('text','textTemplate','label','station'):
                if field in item:item[field]=item[field].replace('{team}',team.get('abbreviation','')).replace('{teamName}',team.get('name','')).replace('{event}',title).replace('{points}',str(team.get('score','')))
            if item.get('celebrationTeamLogo'):
                from .layers import apply as layer_apply,place
                from .widget_effects import apply as transition
                logo=logos.fitted(event['league'],team['id'],item['w'],item['h']) if logos else None
                if logo is None:
                    logo=Image.new('RGBA',(item['w'],item['h']));paint_text(logo,team.get('abbreviation',''),dict(item,font='pixel',fontSize=0,textSizing='fit'))
                place(area,transition(layer_apply(logo,item,age),item,age,duration),item)
            elif now is not None:
                part=paint_widget(local,item,now,{}, {},images,age,age,duration,logos)
                from .layers import place
                place(area,part,item)
        tile.alpha_composite(area,(x,y));return
    planned=layout(w,width,height,title,kind);line,ellipse,rect,polygon=primitives(area)
    for i in range(30 if kind in ('touchdown','win','homeRun') else 12):
        cx=(i*37+math.floor(age*13)*(i%3+1))%128;cy=(i*19+math.floor(age*(9+i%5)))%68-4;rect((cx,cy,cx+1+(i%2),cy+1),palette[i%len(palette)])
    kick=kind in ('fieldGoal','extraPoint');sport=event.get('league','');graphic=bool(planned['art']) and age<duration*.58 and (kick or sport in ('mlb','nhl','nba') or kind=='win')
    if planned['art']:
        ax,ay,aw,ah=planned['art'];art=Image.new('RGBA',(aw,ah));line,ellipse,rect,polygon=primitives(art)
        if graphic:
            if kick:
                rect((0,45,128,64),'#105c2e')
                for i in range(5):line([(i*32,45),(i*32-24,64)],'#cbdecf')
                line([(91,8),(91,35),(119,35),(119,8)],'#ffdf50',2);line([(105,35),(105,50)],'#ffdf50',2)
                ellipse((17,27,25,35),palette[0]);line([(21,35),(21,47),(15,58)],palette[1],2);k=min(1,age/(duration*.4));line([(21,47),(28+k*9,53-k*15)],palette[1],2);line([(21,38),(31,42)],palette[1],2)
                ball=min(1,max(0,(age/duration-.12)/.40));bx=34+ball*73;by=48-75*ball+38*ball*ball;ellipse((bx-2,by-1,bx+2,by+1),'#bf7739')
            elif kind=='win':
                rect((47,12,81,35),'#ffcf4a');ellipse((45,5,83,24),'#ffe468');line([(47,13),(36,13),(39,31),(53,35)],'#ffcf4a',3);line([(81,13),(92,13),(89,31),(75,35)],'#ffcf4a',3);rect((61,30,67,43),'#ffcf4a');rect((49,43,79,47),'#ffcf4a')
            elif sport=='nhl':
                rect((0,31,128,64),'#dcecf5');line([(96,17),(121,23),(121,48),(96,45),(96,17)],'#fb334c',2)
                for i in range(4):line([(97+i*6,19+i),(97+i*6,46+i//2)],'#9aaab5')
                puck=min(1,age/(duration*.48));ellipse((12+91*puck,49-13*puck,21+91*puck,52-13*puck),'#141923')
            elif sport=='mlb':
                polygon([(64,22),(107,49),(64,61),(21,49)],'#a67645');line([(64,24),(105,49),(64,60),(23,49),(64,24)],'#ffffff');t=min(1,age/(duration*.5));bx=20+95*t;by=55-130*t+95*t*t;ellipse((bx-3,by-3,bx+3,by+3),'#ffffff');line([(12,58),(35,32)],'#d9a355',3)
            elif sport=='nba':
                line([(101,4),(101,24)],'#dcecf5',2);line([(90,25),(115,25)],'#ff7033',2);line([(91,27),(98,43),(108,43),(115,27)],'#dcecf5');t=min(1,age/(duration*.5));bx=15+88*t;by=49-111*t+90*t*t;ellipse((bx-5,by-5,bx+5,by+5),'#f28a2e');line([(bx-5,by),(bx+5,by)],'#723d20')
        else:
            size=max(1,min(aw,ah));logo=logos.fitted(event['league'],team['id'],size,size) if logos else None
            if logo is not None:art.alpha_composite(logo,((aw-size)//2,(ah-size)//2))
        area.alpha_composite(art,(ax,ay))
        label=planned['team']
        # The fallback abbreviation is the team identity, so draw it once.
        if label:
            lx,ly,lw,lh=label;area.paste('#081425',(lx,ly,lx+lw,ly+lh));text(team.get('abbreviation',''),label)
    # Clear confetti from text bands, then paint each caption exactly once.
    for caption in planned['captions']:
        cx,cy,cw,ch=caption['box'];area.paste('#081425',(cx,cy,cx+cw,cy+ch))
        zoom=min(1,.25+max(0,age-duration*.58)*1.5) if kick and not graphic else 1
        text(caption['text'],caption['box'],caption['scroll'],zoom,planned['minimum'])
    if height>=18:
        area.paste('#539bbd',(0,height-1,max(0,int(width*(1-age/duration))),height))
    tile.alpha_composite(area,(x,y))
