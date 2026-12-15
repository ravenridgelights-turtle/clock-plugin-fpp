"""Original procedural sports celebrations and bounded, non-replaying visuals."""
import copy
import math
from PIL import Image,ImageDraw
from .sports import scoreboard_game
from .score_events import points

TITLES=dict(score='SCORE!',touchdown='TOUCHDOWN!',fieldGoal='FIELD GOAL',extraPoint='EXTRA POINT',safety='SAFETY',goal='GOAL!',run='RUN SCORED',homeRun='HOME RUN!',twoPointer='BASKET!',threePointer='THREE POINTS!',freeThrow='FREE THROW',win='WINNER!')


class Celebrations:
    def __init__(self):self.records={};self.queue={};self.active={}
    def reset(self):self.records.clear();self.queue.clear();self.active.clear()
    def process(self,config,scores,details,now):
        wanted={w['id']:w for w in config['widgets'] if w['type']=='scoreboard' and w.get('celebrationEnabled',True)}
        for ident in list(self.records):
            if ident not in wanted:self.records.pop(ident,None);self.queue.pop(ident,None);self.active.pop(ident,None)
        for ident,w in wanted.items():
            game=scoreboard_game(w,scores,now)
            if not game:continue
            report=details.get('_widgets',{}).get(ident,details.get(w['scoreboardLeague']+':'+game['id'],{}));fresh=bool(report and now-report.get('at',0)<=90)
            events=report.get('value',{}).get('events',[]) if fresh else []
            if fresh and report.get('value',{}).get('game') and report.get('at',0)>=game.get('observedAt',0):game=report['value']['game']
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
                if state['scores'].get(team,0)>max(old['scores'].get(team,0),claims.get(team,0)) and not (fresh and not old['detail']):changes.append(({'nhl':'goal','mlb':'run'}.get(w['scoreboardLeague'],'score'),team));claims[team]=state['scores'].get(team,0)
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
        return result


def paint(tile,w,event,age,logos=None,images=None,config=None,now=None):
    """Draw in the board center by default; logos at the sides remain visible."""
    from .render import paint_text,paint_widget
    from .scoreboard import geometry
    g=geometry(w,*tile.size);full=w.get('celebrationArea','center')=='full';x=0 if full else g['side'];y=0;width=tile.width if full else tile.width-2*g['side'];height=tile.height if full else g['body'];width=max(1,width);height=max(1,height)
    area=Image.new('RGBA',(width,height),'#081425');d=ImageDraw.Draw(area);kind=event['kind'];team=event['team'];duration=event.get('duration',7);progress=max(0,min(1,age/duration));palette=w.get('celebrationPalette') or [team.get('color','#ffcf4a'),'#ffffff','#42a5ff','#ff3b4e'];title=w.get('celebrationLabels',{}).get(kind) or TITLES.get(kind,'SCORE!');u=lambda a:round(a*width/128);v=lambda a:round(a*height/64)
    def line(coords,color='#ffffff',thick=1):d.line([(u(a),v(b)) for a,b in coords],fill=color,width=max(1,v(thick)))
    def ellipse(rect,color):d.ellipse((u(rect[0]),v(rect[1]),u(rect[2]),v(rect[3])),fill=color)
    def rect(box,color):d.rectangle((u(box[0]),v(box[1]),u(box[2]),v(box[3])),fill=color)
    def text(value,box,scroll=False,zoom=1):
        target=Image.new('RGBA',(max(1,u(box[2])),max(1,v(box[3]))));style=dict(w,font=w.get('celebrationFont','pixel'),fontSize=w.get('celebrationFontSize',0),color=w.get('celebrationColor','#ffffff'),textMotion='scrollLeft' if scroll else 'none',motionSpeed=w.get('celebrationSpeed',20),motionGap=12,textDepth=1,depthColor='#152a48',textSizing='fit',_elapsed=age);paint_text(target,value,style)
        left,top=u(box[0]),v(box[1])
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
                from .layers import apply as layer_apply,blend
                from .widget_effects import apply as transition
                logo=logos.fitted(event['league'],team['id'],item['w'],item['h']) if logos else None
                if logo is None:
                    logo=Image.new('RGBA',(item['w'],item['h']));paint_text(logo,team.get('abbreviation',''),dict(item,font='pixel',fontSize=0,textSizing='fit'))
                blend(area,transition(layer_apply(logo,item,age),item,age,duration),(item['x'],item['y']),item.get('blendMode','normal'))
            elif now is not None:
                part=paint_widget(local,item,now,{}, {},images,age,age,duration,logos)
                from .layers import blend
                blend(area,part,(item['x'],item['y']),item.get('blendMode','normal'))
        tile.alpha_composite(area,(x,y));return
    for i in range(30 if kind in ('touchdown','win','homeRun') else 12):
        cx=(i*37+math.floor(age*13)*(i%3+1))%128;cy=(i*19+math.floor(age*(9+i%5)))%68-4;rect((cx,cy,cx+1+(i%2),cy+1),palette[i%len(palette)])
    kick=kind in ('fieldGoal','extraPoint');sport=event.get('league','');graphic=age<duration*.58 and (kick or sport in ('mlb','nhl','nba') or kind=='win')
    if graphic:
        if kick:
            rect((0,45,128,64),'#105c2e')
            for i in range(5):line([(i*32,45),(i*32-24,64)],'#cbdecf')
            line([(91,8),(91,35),(119,35),(119,8)],'#ffdf50',2);line([(105,35),(105,50)],'#ffdf50',2)
            ellipse((17,27,25,35),palette[0]);line([(21,35),(21,47),(15,58)],palette[1],2);k=min(1,age/(duration*.4));line([(21,47),(28+k*9,53-k*15)],palette[1],2);line([(21,38),(31,42)],palette[1],2)
            ball=min(1,max(0,(age/duration-.12)/.40));bx=34+ball*73;by=48-75*ball+38*ball*ball;ellipse((bx-2,by-1,bx+2,by+1),'#bf7739')
            text('KICK!',(0,0,65,13))
        elif kind=='win':
            rect((47,12,81,35),'#ffcf4a');ellipse((45,5,83,24),'#ffe468');line([(47,13),(36,13),(39,31),(53,35)],'#ffcf4a',3);line([(81,13),(92,13),(89,31),(75,35)],'#ffcf4a',3);rect((61,30,67,43),'#ffcf4a');rect((49,43,79,47),'#ffcf4a')
        elif sport=='nhl':
            rect((0,31,128,64),'#dcecf5');line([(96,17),(121,23),(121,48),(96,45),(96,17)],'#fb334c',2)
            for i in range(4):line([(97+i*6,19+i),(97+i*6,46+i//2)],'#9aaab5')
            puck=min(1,age/(duration*.48));ellipse((12+91*puck,49-13*puck,21+91*puck,52-13*puck),'#141923')
        elif sport=='mlb':
            d.polygon([(u(64),v(22)),(u(107),v(49)),(u(64),v(61)),(u(21),v(49))],fill='#a67645');line([(64,24),(105,49),(64,60),(23,49),(64,24)],'#ffffff');t=min(1,age/(duration*.5));bx=20+95*t;by=55-130*t+95*t*t;ellipse((bx-3,by-3,bx+3,by+3),'#ffffff');line([(12,58),(35,32)],'#d9a355',3)
        elif sport=='nba':
            line([(101,4),(101,24)],'#dcecf5',2);line([(90,25),(115,25)],'#ff7033',2);line([(91,27),(98,43),(108,43),(115,27)],'#dcecf5');t=min(1,age/(duration*.5));bx=15+88*t;by=49-111*t+90*t*t;ellipse((bx-5,by-5,bx+5,by+5),'#f28a2e');line([(bx-5,by),(bx+5,by)],'#723d20')
        if kind!='win':text(title,(0,0,88,12))
    else:text(title,(1,3,126,22),kind=='touchdown',min(1,.25+max(0,age-duration*.58)*1.5) if kick else 1)
    if not graphic or kind=='win':
        size=max(1,min(width//2,height*2//5));logo=logos.fitted(event['league'],team['id'],size,size) if logos else None
        if logo is not None:area.alpha_composite(logo,((width-size)//2,height-size-max(1,height//16)))
        elif kind!='win':text(team.get('abbreviation',''),(4,34,120,22))
        if kind=='win':text(title,(2,0,124,12));text(team.get('abbreviation',''),(2,50,124,12))
    tile.alpha_composite(area,(x,y))
