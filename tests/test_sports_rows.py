"""Game data, score integrity and panel rotation with synthetic observations."""
import copy
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest

from clock.celebrations import Celebrations
from clock.game_info import footer
from clock.score_events import ScoreEvents
from clock.scoreboard import display_status
from clock.service import Clock
from clock.sports import Sports, games_from, summary_from
from test_sports import config, game, wire


def row(w,g,at=0):
    now=datetime.fromtimestamp(at,timezone.utc)
    return footer(w,g,now,'KICKOFF',display_status(g,w['scoreboardLeague']))['meta']


def cases():
    # Shared with the real browser. Keep coverage for clocks, gaps, extra periods
    # and pregame scores that the provider supplies as zero before play starts.
    base=game(away=0,home=3)
    base['away'].update(lines=[0,0,0,0,0],rank=4,record='2-1')
    base['home'].update(lines=[0,0,0,1,2],rank=25,record='3-0')
    base.update(period=5,info=dict(attendance=52012,scoringSummary='ATL TD|CLE FG',lastScore='Kick good',redZone=True,lastPlay='Pass',downNumber=2,distance=0))
    for league in ('nfl','ncaaf','nba','nhl','mlb'):
        g=copy.deepcopy(base)
        if league=='nhl':
            g.update(detail='Final/SO',state='post')
            for t in ('away','home'):g[t]['shotsOnGoal']=20
        elif league=='mlb':
            g.update(detail='Top 10th',period=10)
            g['info'].update(balls=1,strikes=0,outs=2)
            for t in ('away','home'):g[t]['lines']=[0]*9+[1];g[t].update(hits=1,errors=0)
        elif league=='nba':
            for t in ('away','home'):g[t].update(rebounds=10,assists=0,fieldGoalsMade=9)
        w=dict(scoreboardLayout='adaptive',scoreboardLeague=league,w=128,scoreboardMessage='{awayTeam} {AwayScore}-{homeScore} {homeTeam}')
        for key in ('period','status','clock','rankings','records','scoringSummary','lastScore','lastPlay','attendance','redZone','counts',
                    'shots','hits','rebounds','assists','fieldGoals','message','down','periods'):
            yield dict(w,scoreboardInfo=key),g,0
        for at in range(0,24,4):
            yield dict(w,scoreboardInfo='rotate',scoreboardPages={g['state']:['periods','lastScore','message','venue']}),g,at
        yield dict(w,scoreboardInfo='status'),dict(g,state='in',stale=True),0
        yield dict(w,scoreboardInfo='message'),dict(g,state='pre'),0


class SportsRows(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.w=dict(w=128,scoreboardLeague='ncaaf',scoreboardLayout='adaptive')
        self.raw=wire(game(away=3))
        c=self.raw['competitions'][0]
        c.update(attendance=52310,weather=dict(displayValue='54',temperature=51,conditionId='Partly cloudy'),
                 broadcasts=[dict(names=['Local']),dict(market='national',names=['National'])],
                 situation=dict(isRedZone=True,down=3,distance=0,yardLine=5,homeTimeouts=0,awayTimeouts=1,
                                lastPlay=dict(text='Completed pass',scoreValue=0)),
                 format=dict(regulation=dict(periods=4)))
        for i,t in enumerate(c['competitors']):
            t.update(curatedRank=dict(current=99 if i else 4),records=[dict(type='ytd',summary='2-3-0')],
                     statistics=[dict(name='assists',displayValue='0'),dict(name='avgRebounds',displayValue='13.2'),
                                 dict(name='fieldGoalsMade',displayValue='9')])
            t['team']['alternateColor']='00FF22'
        self.g=games_from(dict(events=[self.raw]))[0]

    def test_optional_values_and_real_zero(self):
        self.assertEqual(self.g['away']['alternateColor'],'#00ff22')
        self.assertNotIn('rank',self.g['away'])
        self.assertNotIn('rebounds',self.g['away'])
        self.assertEqual(self.g['info']['yardLine'],5)
        for field,expected in dict(broadcast='National',attendance='ATT 52,310',weather='51F Partly cloudy',
                                   lastPlay='Completed pass',redZone='RED ZONE',records='2-3-0 / 2-3-0',rankings='#4 CLE',
                                   assists='AST 0-0',timeouts='TO 1 - 0',down='3 & 0',fieldGoals='FG 9-9').items():
            self.assertEqual(row(dict(self.w,scoreboardInfo=field),self.g),expected)
        self.assertNotIn('lastScore',self.g['info'])

    def test_recent_scoring_summary_agrees_with_current_totals(self):
        data=dict(header=wire(game(away=6,home=3)),scoringPlays=[
            dict(id='1',team=dict(id='1'),type=dict(text='touchdown'),homeScore=0,awayScore=6),
            dict(id='2',team=dict(id='5'),type=dict(text='field goal'),homeScore=3,awayScore=6)])
        g=summary_from('nfl',data)['game']
        w=dict(w=128,scoreboardInfo='scoringSummary',scoreboardLayout='adaptive',scoreboardLeague='nfl')
        self.assertEqual([row(w,g,at) for at in (0,4,8)],['CLE FG','ATL TD','CLE FG'])
        data['header']=wire(game(away=7,home=3))
        self.assertNotIn('scoringSummary',summary_from('nfl',data)['game'].get('info',{}))
        self.assertEqual(row(dict(w,missingInfo='AWAITING DATA'),game()),'AWAITING DATA')

    def test_summary_preserves_compatible_situation_once_then_expires(self):
        history=Sports(Path(self.tmp.name)/'games.json')
        def remember(g,at,verified=True):
            history._remember('ncaaf',g,at,verified)
            return history.cache['ncaaf']['history']['game']
        summary=summary_from('ncaaf',dict(header=wire(game(away=3)),scoringPlays=[
            dict(id='1',team=dict(id='1'),homeScore=0,awayScore=3,text='Successful kick')]))['game']
        remember(self.g,100,False)
        merged=remember(summary,110)
        self.assertEqual(merged['info']['lastScore'],'Successful kick')
        self.assertEqual(merged['info']['homeTimeouts'],0)
        self.assertEqual(merged['away']['assists'],0)
        self.assertNotIn('lastPlay',remember(summary,136)['info'])
        self.assertEqual(remember(self.g,150,False)['info']['lastScore'],'Successful kick')
        self.assertNotIn('lastPlay',remember(dict(summary,clock='04:10'),155)['info'])
        self.assertNotIn('lastScore',remember(game(away=6),160,False)['info'])
        other=game(away=6);other['home']['id']='33'
        self.assertNotIn('info',remember(other,161))

    def test_templates_do_not_leak_or_reexpand(self):
        w=dict(self.w,scoreboardInfo='message',scoreboardMessage='{awayTeam} {awayScore} - {homeScore} {homeTeam}')
        self.assertEqual(row(w,self.g),'ATL 3 - 0 CLE')
        self.assertEqual(row(w,dict(self.g,state='pre')),'NCAAF NEXT GAME')
        self.g['info']['city']='{awayTeam}'
        self.assertEqual(row(dict(w,scoreboardMessage='{CITY}'),self.g),'{awayTeam}')
        self.assertEqual(row(dict(w,scoreboardMessage='TV {unknown}'),self.g),'NCAAF LIVE')

    def test_rows_page_by_width_and_skip_unavailable(self):
        mlb=[row(w,g,at) for w,g,at in cases() if w['scoreboardLeague']=='mlb' and w['scoreboardInfo']=='rotate']
        self.assertEqual(mlb,['I8 0-0 I9 0-0 I10 1-1','I5 0-0 I6 0-0 I7 0-0','I2 0-0 I3 0-0 I4 0-0','I1 0-0','Kick good','ATL 0-3 CLE'])
        nhl=[row(w,g,at) for w,g,at in cases() if w['scoreboardLeague']=='nhl']
        for expected in ['P3 0-0 OT 0-1 SO 0-2','FINAL/SO','SOG 20-20']:self.assertIn(expected,nhl)
        self.assertEqual(display_status(dict(self.g,period=5),'nfl'),'OT 04:20')
        self.assertEqual(display_status(dict(self.g,period=2,detail='Halftime'),'nba'),'Halftime')
        self.assertEqual(display_status(dict(self.g,detail='Bottom 5th'),'mlb'),'Bottom 5th')

    def test_rotation_validation_and_render_cache(self):
        opts=dict(scoreboardLayout='adaptive',scoreboardInfo='rotate',scoreboardPageSeconds=5)
        cfg=config(**opts,scoreboardPages={'in':['status','periods','status'],'pre':[]})
        w=cfg['widgets'][0]
        self.assertEqual(w['scoreboardPages'],{'in':['status','periods'],'pre':[]})
        self.assertEqual(row(w,dict(self.g,state='pre')),'NFL NEXT GAME')
        clock=Clock.__new__(Clock)
        def key(t):return clock.render_key(cfg,'test',t,{},{})
        self.assertEqual(key(60),key(64))
        self.assertNotEqual(key(64),key(65))
        w['hidden']=True
        self.assertEqual(key(64),key(65))
        for pages in ({'in':['rotate']},{'in':['clock']*9},{'unknown':[]},{'post':'score'}):
            with self.assertRaises(ValueError):config(**opts,scoreboardPages=pages)

    def test_missing_score_never_fakes_a_scoring_event(self):
        cfg=config(celebrationEnabled=True,scoreboardActions=True,scoreActions={'score':dict(sequence='example')})
        actions=ScoreEvents(Path(self.tmp.name)/'actions.json');visuals=Celebrations();calls=[]
        for i,score in enumerate(('3',None,'3','6')):
            self.raw['competitions'][0]['competitors'][1]['score']=score
            game_data=games_from(dict(events=[self.raw]))[0];scores={'nfl':[game_data]}
            if score is None:self.assertEqual(game_data['away']['score'],'?')
            actions.process(cfg,scores,{},100+i,False,calls.append)
            visuals.process(cfg,scores,{},100+i)
            if i<3:
                self.assertFalse(visuals.active or any(visuals.queue.values()))
                self.assertFalse(calls)
        self.assertEqual(len(calls),1)

    def test_stoppages_and_timezones(self):
        for detail in ('Intermission','Delayed','Postponed','Suspended','Canceled'):
            self.assertEqual(display_status(dict(self.g,detail=detail),'nhl'),detail)
        self.g['info'].update(zone='America/New_York',indoor=True)
        w=dict(self.w,scoreboardInfo='local')
        self.assertEqual(row(w,self.g,datetime(2026,7,5,20,tzinfo=timezone.utc).timestamp()),'4:00P EDT')
        self.assertEqual(row(w,self.g,datetime(2026,12,5,20,tzinfo=timezone.utc).timestamp()),'3:00P EST')
        self.assertEqual(row(dict(w,scoreboardInfo='weather'),self.g),'OUTSIDE 51F Partly cloudy')
        self.g['info']['zone']='No/SuchZone'
        self.assertEqual(row(w,self.g),'NCAAF LIVE')
