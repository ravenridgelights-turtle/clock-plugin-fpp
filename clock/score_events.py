"""Opt-in sports actions. Claim before playback; first snapshots only baseline."""
import hashlib
import json
import copy
from .config import atomic_json,read_json
from .sports import scoreboard_game


def points(side):
    try:return max(0,int(float(side.get('score',0))))
    except (ValueError,TypeError):return 0


def signature(w):
    keys=('scoreboardLeague','scoreboardTeam','scoreboardGame','scoreboardActionTeam','scoreboardBusyPolicy','scoreActions','scoreboardStreaming','scoreboardDelay')
    return hashlib.sha256(json.dumps([w.get(k) for k in keys],sort_keys=True).encode()).hexdigest()[:24]


class ScoreEvents:
    def __init__(self,path):
        self.path=path;self.records=read_json(path,{})
        if not isinstance(self.records,dict):self.records={}
        self.ready=set();self.pending=[]

    def reset(self):self.ready.clear();self.pending=[]

    def save(self):
        while len(self.records)>64:self.records.pop(next(iter(self.records)))
        atomic_json(self.path,self.records)

    def snapshot(self):
        return {ident:{k:r[k] for k in ('state','message','at','game','event') if k in r} for ident,r in self.records.items()}

    def process(self,config,scores,details,now,busy,play):
        widgets={w['id']:w for w in config['widgets'] if w['type']=='scoreboard' and w.get('scoreboardActions')}
        self.ready.intersection_update(widgets)
        self.pending=[p for p in self.pending if p['widget'] in widgets and signature(widgets[p['widget']])==p['signature'] and now-p['at']<=60]
        attempted=False
        def deliver(item):
            nonlocal busy,attempted
            w=widgets[item['widget']];record=self.records.setdefault(w['id'],{})
            record.update(event=item['event'],at=now)
            policy=w.get('scoreboardBusyPolicy','skip')
            if attempted or (busy and policy=='queue'):
                if policy!='queue':record.update(state='skipped',message='Another scoring action started in this check; event consumed.');self.save();return
                if len(self.pending)<16:self.pending.append(item);record.update(state='queued',message=item['message']+' · waiting for FPP, up to 60 seconds.')
                else:record.update(state='skipped',message='Scoring queue is full; event consumed.')
                self.save();return
            if busy and policy=='skip':
                record.update(state='skipped',message=item['message']+' · FPP was busy; playback preserved.');self.save();return
            record.update(state='attempted',message=item['message']+' · command submitted; no automatic retry.');self.save()
            attempted=True;busy=busy or not item['action'].get('host')
            try:
                play(dict(item['action'],busyPolicy=policy));record.update(state='fired',message=item['message']+' · FPP accepted playback.')
            except Exception as exc:record.update(state='error',message='Playback outcome unknown; event will not retry: '+str(exc)[:150])
            self.save()
        if self.pending:
            item=self.pending.pop(0);deliver(item)
        for ident,w in widgets.items():
            game=scoreboard_game(w,scores,now)
            if not game:continue
            league=w['scoreboardLeague'];fingerprint=signature(w);report=details.get('_widgets',{}).get(ident,details.get(league+':'+game['id'],{}))
            fresh=bool(report and now-report.get('at',0)<=90)
            events=report.get('value',{}).get('events',[]) if fresh else []
            record=self.records.get(ident,{})
            if fresh and report.get('value',{}).get('game'):game=report['value']['game']
            if game['state']!='pre' and any(game[k].get('score')=='?' for k in ('away','home')):continue
            before=copy.deepcopy(record)
            scores_now={side['id']:points(side) for side in (game['home'],game['away'])}
            baseline=ident not in self.ready or record.get('game')!=game['id'] or record.get('signature')!=fingerprint or now-record.get('seenAt',now)>180
            if baseline:
                record=dict(game=game['id'],signature=fingerprint,seen=[p['id'] for p in events][-512:],scores=scores_now,phase=game['state'],detailReady=fresh,seenAt=now,state='watching',message='Watching new scoring events; existing scores were baselined.',at=now)
                self.records[ident]=record;self.ready.add(ident);self.save();continue
            old_scores=record.get('scores',{});old_phase=record.get('phase');seen=set(record.get('seen',[]));new=[]
            first_details=fresh and not record.get('detailReady')
            if fresh:
                if record.get('detailReady'):new=[p for p in events if p['id'] not in seen]
                record['detailReady']=True
                for event in events:seen.add(event['id'])
                record['seen']=list(dict.fromkeys(record.get('seen',[])+[p['id'] for p in events]))[-512:]
            target=w.get('scoreboardActionTeam','follow')
            selected={w['scoreboardTeam']} if target=='follow' else {game[target]['id']} if target in ('home','away') else {game['home']['id'],game['away']['id']}
            handled=set();candidates=[];claims=record.setdefault('claims',{})
            for event in new:
                if event['team'] not in selected:continue
                handled.add(event['team']);action=w['scoreActions'].get(event['kind'],{})
                if not action.get('sequence') and league=='mlb' and event['kind']=='homeRun':action=w['scoreActions'].get('run',{})
                if not action.get('sequence'):action=w['scoreActions'].get('score',{})
                cumulative=points({'score':event.get('homeScore' if event['team']==game['home']['id'] else 'awayScore',0)})
                if cumulative and cumulative<=claims.get(event['team'],0):continue
                if action.get('sequence'):
                    candidates.append((event['id'],event['kind'],action));claims[event['team']]=max(claims.get(event['team'],0),cumulative)
            fallback={'nhl':'goal','mlb':'run'}.get(league,'score')
            for team in selected:
                if first_details or team in handled or scores_now.get(team,0)<=old_scores.get(team,0):continue
                event_id='points:'+team+':'+str(scores_now[team])
                if event_id in seen:continue
                seen.add(event_id);record['seen'].append(event_id)
                action=w['scoreActions'].get(fallback,{})
                if not action.get('sequence'):action=w['scoreActions'].get('score',{})
                if action.get('sequence'):
                    candidates.append((event_id,fallback,action));claims[team]=max(claims.get(team,0),scores_now[team])
            if game['state']=='post' and old_phase!='post':
                winners=[side['id'] for side in (game['home'],game['away']) if side.get('winner') or points(side)>points(game['away'] if side is game['home'] else game['home'])]
                if selected.intersection(winners):
                    event_id='win:'+game['id'];action=w['scoreActions'].get('win',{})
                    if event_id not in seen:
                        record['seen'].append(event_id)
                        if action.get('sequence'):candidates.append((event_id,'win',action))
            record.update(scores=scores_now,phase=game['state'],seenAt=now)
            record['seen']=record['seen'][-512:]
            # Heartbeats stay in memory; persist scores/IDs before playback or on a minute checkpoint.
            compare=lambda r:{k:v for k,v in r.items() if k not in ('seenAt','persistedAt')}
            if compare(before)!=compare(record) or now-record.get('persistedAt',0)>=60:
                record['persistedAt']=now;self.save()
            # Walk-off scores and the final result can arrive in one response.
            # A configured win must not disappear behind its scoring celebration.
            if w.get('scoreboardBusyPolicy','skip')!='queue' and any(kind=='win' for _,kind,_ in candidates):candidates=[item for item in candidates if item[1]=='win']
            for event_id,kind,action in candidates:
                deliver(dict(widget=ident,signature=fingerprint,at=now,event=event_id,action=action,message=league.upper()+' '+kind+' · '+game['away']['abbreviation']+' vs '+game['home']['abbreviation']))
        return busy
