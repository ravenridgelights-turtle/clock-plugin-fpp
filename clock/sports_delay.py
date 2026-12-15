"""Bounded per-scoreboard streaming delay; network fetches remain shared."""
import copy
import json
from .sports import scoreboard_game


class SportsDelay:
    def __init__(self):self.states={}
    def reset(self):self.states.clear()
    def view(self,config,scores,details,now):
        result=dict(scores);result['_delayed']={};reports=dict(details);reports['_widgets']={}
        for w in config['widgets']:
            if w['type']!='scoreboard':continue
            league=w['scoreboardLeague'];game=scoreboard_game(w,scores,now)
            report=details.get(league+':'+game['id'],{}) if game else {}
            # A score and its scoring play must come from the same snapshot.
            # League scores can arrive before the corresponding detail request.
            if w.get('scoreboardActions') and report and now-report.get('at',0)<=90 and report.get('value',{}).get('game'):
                official=report['value']['game']
                if game['state']!=official['state'] or any(game[side]['score']!=official[side]['score'] for side in ('home','away')):game=official
                result['_delayed'][w['id']]={league:[game]}
            if not w.get('scoreboardStreaming') or not w.get('scoreboardDelay',0):continue
            seconds=w['scoreboardDelay']
            signature=(league,w.get('scoreboardTeam'),w.get('scoreboardGame'),seconds)
            state=self.states.get(w['id'])
            if state is None or state['signature']!=signature or now<state['now']:
                state=dict(signature=signature,shown=None,queue=[],key=None,now=now);self.states[w['id']]=state
                while len(self.states)>8:self.states.pop(next(k for k in self.states if k!=w['id']))
            payload=dict(game=game,events=report.get('value',{}).get('events',[])[-64:])
            key=json.dumps(payload,sort_keys=True)
            if state['key']!=key:
                entry=dict(when=now+seconds,payload=copy.deepcopy(payload),reportAt=report.get('at',0))
                if state['key'] is None:entry['when']=now;state['shown']=entry
                else:state['queue'].append(entry)
                state['key']=key
            elif report:
                # Refresh freshness, without moving a queued change's release time.
                target=state['queue'][-1] if state['queue'] else state['shown']
                if target:target['reportAt']=report.get('at',0)
            state['now']=now
            while state['queue'] and state['queue'][0]['when']<=now:state['shown']=state['queue'].pop(0)
            state['queue']=state['queue'][-84:]
            shown=state['shown'];visible=copy.deepcopy(shown['payload']['game']) if shown else None
            if visible and visible.get('finalAt'):visible['finalAt']+=seconds
            result['_delayed'][w['id']]={league:[visible] if visible else []}
            if visible and shown.get('reportAt'):
                reports['_widgets'][w['id']]=dict(at=min(now,shown['reportAt']+seconds),value=dict(game=visible,events=shown['payload']['events']))
            else:reports['_widgets'][w['id']]={}
        if not result['_delayed']:result.pop('_delayed')
        if not reports['_widgets']:reports.pop('_widgets')
        return result,reports
