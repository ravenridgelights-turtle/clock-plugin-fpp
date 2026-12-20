"""Live selection, schedule-aware shared fetching and claimed sports actions."""
import copy
import io
import tempfile
import time
import unittest
from datetime import datetime,timezone
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from clock.config import default_config,validate,widget,SPORT_EVENTS
from clock.sports import Sports,games_from,summary_from,ticker_text,selected_games,scoreboard_game,event_kind
from clock.score_events import ScoreEvents
from clock.team_logos import TeamLogos
from clock.render import render


def game(ident='game',state='in',away='0',home='0',date='2026-12-13T18:00:00Z'):
    return dict(id=ident,date=date,state=state,completed=state=='post',detail='FINAL' if state=='post' else 'Q2 04:20',clock='04:20',period=2,
        away=dict(id='1',name='Atlanta Falcons',abbreviation='ATL',score=str(away),color='#a71930',logo='',winner=False),
        home=dict(id='5',name='Cleveland Browns',abbreviation='CLE',score=str(home),color='#311d00',logo='',winner=state=='post' and int(home)>int(away)))


def wire(g):
    return dict(id=g['id'],date=g['date'],status=dict(displayClock=g['clock'],period=g['period'],type=dict(state=g['state'],completed=g['completed'],shortDetail=g['detail'])),competitions=[dict(competitors=[dict(homeAway=side,team=g[side],score=g[side]['score'],winner=g[side]['winner']) for side in ('home','away')])])


def config(league='nfl',**kw):
    kw.setdefault('celebrationEnabled',False)
    return validate(dict(default_config(),enabled=True,model='LED Panels',brightness=100,widgets=[widget('scoreboard',0,0,128,64,scoreboardLeague=league,scoreboardTeam='1',**kw)]))


class SelectionTests(unittest.TestCase):
    def test_live_favorites_and_explicit_games_are_a_union(self):
        games=[game('favorite'),game('other'),game('final','post')]
        games[1]['away']['id']='8';games[2]['away']['id']='8'
        w=dict(teams={'nfl':['1']},includeLive=True,selectedGames={'nfl':['final']})
        self.assertEqual([g['id'] for g in selected_games(w,'nfl',games)],['favorite','other','final'])
        w['selectedGames']={};self.assertEqual(len(selected_games(w,'nfl',games)),2)
        w['teams']={};games[0]['state']='pre';self.assertEqual([g['id'] for g in selected_games(w,'nfl',games)],['other'])
        self.assertIn('NO LIVE GAMES',ticker_text(dict(w,leagues=['nfl']),{'nfl':[]},'UTC'))

    def test_all_five_leagues_and_validation(self):
        for league,events in SPORT_EVENTS.items():
            c=config(league);self.assertEqual(c['widgets'][0]['scoreboardLeague'],league)
            self.assertEqual(set(c['widgets'][0]['scoreActions']),set(events))
        with self.assertRaises(ValueError):config(scoreboardActions=True)
        with self.assertRaises(ValueError):config(scoreActions={'score':dict(sequence='../bad')})
        with self.assertRaises(ValueError):config(scoreboardGame='x?url=bad')
        c=validate(dict(default_config(),widgets=[widget('ticker',0,0,128,10,source='espn',includeLive=True,leagues=['mlb','ncaaf'],selectedGames={'mlb':['one','one']})]))
        self.assertEqual(c['widgets'][0]['selectedGames']['mlb'],['one'])

    def test_game_selection_live_then_final_then_next(self):
        at=datetime(2026,12,13,19,tzinfo=timezone.utc).timestamp();w=config()['widgets'][0]
        g=game();future=game('next','pre',date='2026-12-20T18:00:00Z')
        self.assertEqual(scoreboard_game(w,{'nfl':[future,g]},at)['id'],'game')
        g['state']='post';self.assertEqual(scoreboard_game(w,{'nfl':[future,g]},at)['id'],'game')
        self.assertEqual(scoreboard_game(w,{'nfl':[future,g]},at+86400)['id'],'next')
        self.assertIsNone(scoreboard_game(dict(w,scoreboardGame='gone'),{'nfl':[g]},at))

    def test_real_shapes_for_football_hockey_basketball_baseball(self):
        shapes=[('nfl',dict(scoringType=dict(name='touchdown')),'touchdown'),('nfl',dict(type=dict(text='Field Goal Good')),'fieldGoal'),('nhl',dict(type=dict(text='Goal')),'goal'),('nba',dict(scoreValue=3),'threePointer'),('nba',dict(type=dict(text='Free Throw')),'freeThrow'),('mlb',dict(type=dict(text='Play Result'),alternativeType=dict(text='Home Run',type='home-run')),'homeRun')]
        for league,play,expected in shapes:
            self.assertEqual(event_kind(league,play),expected)
            data=summary_from(league,dict(header=wire(game()),plays=[dict(play,id='event',scoringPlay=True,homeScore=0,awayScore=3,team=dict(id='1'))]))
            self.assertEqual(data['events'][0]['kind'],expected)
        parsed=games_from(dict(events=[wire(game(home=17))]))[0]
        self.assertEqual((parsed['away']['abbreviation'],parsed['home']['score'],parsed['clock']),('ATL','17','04:20'))

    def test_scoreboard_renders_small_and_large_with_missing_logos(self):
        for size in [(128,64),(512,256),(32,16)]:
            c=config();c['width'],c['height']=size;c['widgets'][0].update(w=size[0],h=size[1],scoreboardNames='name')
            for state in ('pre','in','post'):
                result=render(c,1797188400,scores={'nfl':[game(state=state,home=17)]})
                self.assertEqual(result.size,size);self.assertIsNotNone(result.getbbox())
        self.assertIsNotNone(render(config(),1797188400).getbbox())


class PollingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.now=[1797188400.0];self.calls=[];self.games=[game()];self.outage=False
        def fetch(league,resource):
            self.calls.append((league,resource))
            if self.outage:raise TimeoutError('Fixture TLS timeout')
            if resource.startswith('summary?'):return dict(header=wire(self.games[0]),scoringPlays=[])
            if resource.startswith('teams/'):return dict(team=dict(nextEvent=[wire(game('next','pre',date='2026-12-20T18:00:00Z'))]))
            return dict(events=[wire(g) for g in self.games])
        self.sports=Sports(Path(self.tmp.name)/'sports.json',now=lambda:self.now[0],fetch=fetch)
    def wait(self):
        end=time.monotonic()+3
        while self.sports.busy and time.monotonic()<end:time.sleep(.002)
        self.assertFalse(self.sports.busy)
    def test_stale_rows_and_recovery(self):
        from clock.scoreboard import display_status
        c=config()
        self.sports.refresh(c);self.wait()
        self.now[0]+=90
        self.assertFalse(self.sports.current()['nfl'][0].get('stale'))
        self.now[0]+=1
        scores=self.sports.current(shared=True)
        self.assertEqual(display_status(scores['nfl'][0],'nfl'),'STALE')
        self.assertIn('STALE',ticker_text({},scores,'UTC'))
        self.assertNotIn('stale',self.sports.cache['nfl']['history']['game'])
        self.sports.refresh(c);self.wait()
        self.assertNotIn('stale',self.sports.current()['nfl'][0])
        self.now[0]+=601
        self.assertNotIn('game',[g['id'] for g in self.sports.current().get('nfl',[])])

    def test_live_scenes_and_details_15_seconds_final_stops_and_next_date(self):
        c=config(scoreboardActions=True,scoreActions={'touchdown':dict(sequence='TD')})
        self.sports.refresh(c);self.wait();self.assertEqual(len(self.calls),2)
        self.now[0]+=14;self.assertFalse(self.sports.refresh(c))
        self.now[0]+=1;self.sports.refresh(c);self.wait();self.assertEqual(len(self.calls),4)
        self.now[0]+=15;self.games[0].update(state='post',completed=True)
        self.sports.refresh(c);self.wait();count=len(self.calls)
        self.assertEqual(self.sports.polling()['games']['nfl:game'],0)
        self.now[0]+=31;self.sports.refresh(c);self.wait()
        self.assertIn(('nfl','teams/1'),self.calls)
        count=len(self.calls);self.now[0]+=120;self.assertFalse(self.sports.refresh(c));self.assertEqual(len(self.calls),count)
        self.assertGreater(self.sports.polling()['leagues']['nfl'],self.now[0]+300)
        self.assertIn('next',[g['id'] for g in self.sports.current()['nfl']])
    def test_upcoming_waits_until_kickoff_and_failed_requests_retry(self):
        self.games=[game(state='pre',date='2026-12-13T22:00:00Z')];c=config()
        self.sports.refresh(c);self.wait();self.assertAlmostEqual(self.sports.next_check['nfl'],1797199140)
        self.now[0]+=3600;self.assertFalse(self.sports.refresh(c))
        self.now[0]=self.sports.next_check['nfl'];self.outage=True;self.sports.refresh(c);self.wait()
        self.assertEqual(self.sports.next_check['nfl'],self.now[0]+120);self.assertIn('TLS timeout',self.sports.error())
    def test_shared_requests_and_no_polling_when_disabled(self):
        c=config();c['enabled']=False;self.assertFalse(self.sports.refresh(c));self.assertEqual(self.calls,[])
        self.assertTrue(self.sports.refresh(c,True));self.wait();self.assertEqual(self.calls,[('nfl','scoreboard')])
        c['enabled']=True;c['widgets'].append(dict(c['widgets'][0],id='another'));self.assertFalse(self.sports.refresh(c));self.now[0]+=30;self.sports.refresh(c);self.wait();self.assertEqual(len(self.calls),2)


class ActionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/'events.json';self.events=ScoreEvents(self.path);self.sent=[];self.g=game();self.now=1000
        self.c=config(scoreboardActions=True,scoreActions={k:dict(sequence=k) for k in SPORT_EVENTS['nfl']})
        self.plays=[]
    def run_tick(self,busy=False,detail=True,play=None):
        report={'nfl:game':dict(at=self.now,value=dict(game=copy.deepcopy(self.g),events=copy.deepcopy(self.plays)))} if detail else {}
        result=self.events.process(self.c,{'nfl':[copy.deepcopy(self.g)]},report,self.now,busy,play or self.sent.append);self.now+=15;return result
    def score(self,ident='TD',kind='touchdown',total=7):
        self.g['away']['score']=str(total);self.plays.append(dict(id=ident,kind=kind,team='1',homeScore='0',awayScore=str(total)))
    def test_baseline_then_specific_score_once_and_restart_no_replay(self):
        self.score('old');self.run_tick();self.assertEqual(self.sent,[])
        self.score('new',total=14);self.run_tick();self.run_tick();self.assertEqual([a['sequence'] for a in self.sent],['touchdown'])
        self.events=ScoreEvents(self.path);self.run_tick();self.assertEqual(len(self.sent),1)
        self.g['state']='post';self.g['away']['winner']=True;self.run_tick();self.run_tick();self.assertEqual([a['sequence'] for a in self.sent],['touchdown','win'])
    def test_busy_skip_consumes_queue_waits_replace_is_explicit(self):
        for policy in ('skip','queue','replace'):
            self.events=ScoreEvents(self.path);self.sent=[];self.plays=[];self.g=game();self.c['widgets'][0]['scoreboardBusyPolicy']=policy
            self.run_tick();self.score();self.run_tick(True)
            self.assertEqual(len(self.sent),1 if policy=='replace' else 0)
            self.run_tick(False);self.assertEqual(len(self.sent),0 if policy=='skip' else 1)
            self.run_tick();self.assertLessEqual(len(self.sent),1)
    def test_uncertain_playback_is_claimed_before_call_and_never_retried(self):
        self.run_tick();self.score()
        def broken(action):
            self.assertIn('TD',self.path.read_text());self.sent.append(action);raise TimeoutError('Response lost')
        self.run_tick(play=broken);self.run_tick();self.assertEqual(len(self.sent),1);self.assertEqual(self.events.snapshot()['scoreboard']['state'],'error')
    def test_queue_expires_and_first_details_only_baseline(self):
        self.run_tick(detail=False);self.score();self.run_tick();self.assertFalse(self.sent)
        self.c['widgets'][0]['scoreboardBusyPolicy']='queue';self.run_tick();self.score('new',total=14);self.run_tick(True);self.now+=61;self.run_tick();self.assertFalse(self.sent)
    def test_heartbeat_does_not_write_every_second_and_generic_never_guesses_td(self):
        self.run_tick(detail=False)
        with patch.object(self.events,'save',wraps=self.events.save) as save:
            self.now-=14;self.run_tick(detail=False);self.now-=14;self.run_tick(detail=False);self.assertLessEqual(save.call_count,1)
        self.g['away']['score']='6';self.run_tick(detail=False);self.assertEqual(self.sent[0]['sequence'],'score')
        self.plays=[dict(id='late',team='1',kind='touchdown',homeScore='0',awayScore='6')];self.run_tick();self.run_tick();self.assertEqual(len(self.sent),1)
    def test_sport_specific_home_run_goal_three_pointer(self):
        for league,kind in [('mlb','homeRun'),('nhl','goal'),('nba','threePointer')]:
            c=config(league,scoreboardActions=True,scoreActions={kind:dict(actionType='playlist',sequence='Celebrate')});ev=ScoreEvents(self.path);g=game();at=1000
            ev.process(c,{league:[g]},{},at,False,self.sent.append);g['away']['score']='3'
            ev.process(c,{league:[g]},{league+':game':dict(at=1015,value=dict(game=g,events=[]))},1015,False,self.sent.append)
            ev.process(c,{league:[g]},{league+':game':dict(at=1030,value=dict(game=g,events=[dict(id=kind,kind=kind,team='1',homeScore='0',awayScore='3')]))},1030,False,self.sent.append)
            self.assertEqual(self.sent[-1]['actionType'],'playlist')


class LogoTests(unittest.TestCase):
    def test_local_bounded_cache_and_untrusted_urls(self):
        with tempfile.TemporaryDirectory() as tmp:
            data=io.BytesIO();Image.new('RGBA',(40,20),(255,50,0,255)).save(data,'PNG');calls=[]
            logos=TeamLogos(tmp,fetch=lambda url:calls.append(url) or data.getvalue());g=game();g['away']['logo']='https://a.espncdn.com/i/teamlogos/nfl/500/atl.png';g['home']['logo']='https://evil.invalid/logo.png'
            logos.refresh(config(),{'nfl':[g]});end=time.monotonic()+3
            while logos.busy and time.monotonic()<end:time.sleep(.002)
            self.assertEqual(len(calls),1);self.assertIn('nfl_1',logos.available());self.assertEqual(logos.fitted('nfl','1',12,12).size,(12,12))
            self.assertFalse(logos.refresh(config(),{'nfl':[g]}));self.assertIn('nfl_1',TeamLogos(tmp).available())

class StreamingTests(unittest.TestCase):
    def test_points_and_actions_release_together_and_undelayed_board_is_immediate(self):
        from clock.sports_delay import SportsDelay
        with tempfile.TemporaryDirectory() as tmp:
            c=config(scoreboardStreaming=True,scoreboardDelay=45,scoreboardActions=True,scoreActions={'touchdown':dict(sequence='Celebrate')});w=c['widgets'][0]
            buffer=SportsDelay();events=ScoreEvents(Path(tmp)/'events.json');sent=[];g=game();plays=[]
            def tick(at):
                report={'nfl:game':dict(at=at,value=dict(game=copy.deepcopy(g),events=copy.deepcopy(plays)))}
                scores,details=buffer.view(c,{'nfl':[copy.deepcopy(g)]},report,at)
                events.process(c,scores,details,at,False,sent.append)
                return scoreboard_game(w,scores,at)
            self.assertEqual(tick(1000)['away']['score'],'0')
            g['away']['score']='7';plays.append(dict(id='TD',team='1',kind='touchdown',homeScore='0',awayScore='7'))
            self.assertEqual(tick(1010)['away']['score'],'0');self.assertEqual(tick(1054)['away']['score'],'0');self.assertFalse(sent)
            self.assertEqual(tick(1055)['away']['score'],'7');self.assertEqual(len(sent),1);tick(1060);self.assertEqual(len(sent),1)
            g.update(state='post',completed=True);g['away']['winner']=True
            self.assertEqual(tick(1070)['state'],'in');self.assertEqual(tick(1115)['state'],'post')
            normal=dict(w,scoreboardStreaming=False);self.assertEqual(scoreboard_game(normal,{'nfl':[g]},1070)['state'],'post')
    def test_buffer_is_bounded_and_changes_rebaseline(self):
        from clock.sports_delay import SportsDelay
        c=config(scoreboardStreaming=True,scoreboardDelay=600);buffer=SportsDelay();g=game()
        for i in range(200):
            g['clock']=str(i);buffer.view(c,{'nfl':[g]},{},1000+i)
        self.assertLessEqual(len(buffer.states['scoreboard']['queue']),84)
        c['widgets'][0]['scoreboardDelay']=0;scores,_=buffer.view(c,{'nfl':[g]},{},1300);self.assertNotIn('_delayed',scores)
        with self.assertRaises(ValueError):config(scoreboardDelay=601)

class GameClockTests(unittest.TestCase):
    def test_off_or_zero_delay_keeps_espn_game_clock(self):
        from clock.sports_delay import SportsDelay
        from clock.scoreboard import game_status
        c=config();self.assertEqual(c['widgets'][0]['scoreboardDelay'],0)
        c['widgets'][0]['scoreboardStreaming']=True;buffer=SportsDelay();g=game();g['detail']='Q2'
        for at,clock in [(1000,'04:20'),(1015,'04:05')]:
            g['clock']=clock;scores,_=buffer.view(c,{'nfl':[copy.deepcopy(g)]},{},at)
            self.assertNotIn('_delayed',scores);self.assertIn(clock,game_status(scoreboard_game(c['widgets'][0],scores,at)))
        g['detail']='Halftime';g['clock']='00:00';self.assertEqual(game_status(g),'Halftime')

class CoherentScoreTests(unittest.TestCase):
    def test_armed_score_waits_for_matching_official_detail_snapshot(self):
        from clock.sports_delay import SportsDelay
        c=config(scoreboardActions=True,scoreActions={'touchdown':dict(sequence='TD')});w=c['widgets'][0];buffer=SportsDelay()
        old=game();new=game(away=7);detail={'nfl:game':dict(at=1000,value=dict(game=old,events=[]))}
        scores,_=buffer.view(c,{'nfl':[new]},detail,1005)
        self.assertEqual(scoreboard_game(w,scores,1005)['away']['score'],'0')
        detail['nfl:game']=dict(at=1015,value=dict(game=new,events=[dict(id='TD',team='1',kind='touchdown')]))
        scores,_=buffer.view(c,{'nfl':[new]},detail,1015)
        self.assertEqual(scoreboard_game(w,scores,1015)['away']['score'],'7')

class BackgroundTests(unittest.TestCase):
    def test_other_enabled_scenes_fetch_while_single_scene_is_held(self):
        from clock.service import Clock
        from clock.config import scene_layout
        with tempfile.TemporaryDirectory() as tmp:
            now=[1797188400.0];calls=[]
            sports=Sports(Path(tmp)/'scores.json',now=lambda:now[0],fetch=lambda league,resource:calls.append((league,resource)) or dict(events=[wire(game())]))
            clock=Clock(Path(tmp)/'data',Path(tmp)/'run',sports=sports,now=lambda:now[0])
            c=validate(dict(default_config(),enabled=True,model='LED Panels',widgets=[]))
            other=copy.deepcopy(c['scenes'][0]);other.update(id='sports_scene',name='Sports',widgets=config()['widgets']);c['scenes'].append(other)
            clock.dispatch(dict(action='save',config=c));view=clock.sports_config()
            self.assertEqual(len(view['widgets']),1);self.assertFalse(clock.sports_config(actions=True)['widgets'])
            sports.refresh(view)
            end=time.monotonic()+2
            while sports.busy and time.monotonic()<end:time.sleep(.002)
            self.assertEqual(calls,[('nfl','scoreboard')]);now[0]+=30;sports.refresh(clock.sports_config())
            end=time.monotonic()+2
            while sports.busy and time.monotonic()<end:time.sleep(.002)
            self.assertEqual(len(calls),2)
    def test_php_empty_object_round_trip_is_accepted(self):
        c=validate(dict(default_config(),widgets=[widget('ticker',0,0,128,10,teams=[],selectedGames=[])]))
        self.assertEqual(c['widgets'][0]['selectedGames']['nfl'],[])
        self.assertFalse(config(scoreActions=[])['widgets'][0]['scoreboardActions'])
    def test_ticker_logos_and_full_names_keep_live_selection(self):
        from clock.sports import ticker_parts
        w=validate(dict(default_config(),widgets=[widget('ticker',0,0,128,12,source='espn',sportsLogos=True,sportsNames='name',includeLive=True)]))['widgets'][0]
        parts=ticker_parts(w,{'nfl':[game(home=17)]},'UTC');text=''.join(p.get('text','') for p in parts)
        self.assertIn('Atlanta Falcons 0 - ',text);self.assertIn('Cleveland Browns 17',text)
        self.assertEqual([p['team'] for p in parts if 'team' in p],['1','5'])

class FinalScoringTests(unittest.TestCase):
    def test_walkoff_score_does_not_hide_win_and_home_run_can_use_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=config('mlb',scoreboardActions=True,scoreActions={'run':dict(sequence='Run'),'win':dict(sequence='Win')});ev=ScoreEvents(Path(tmp)/'events.json');g=game();sent=[]
            report=lambda at,events:{'mlb:game':dict(at=at,value=dict(game=copy.deepcopy(g),events=events))}
            ev.process(c,{'mlb':[g]},report(1000,[]),1000,False,sent.append)
            g['away']['score']='1';plays=[dict(id='HR',team='1',kind='homeRun',awayScore='1',homeScore='0')]
            ev.process(c,{'mlb':[g]},report(1015,plays),1015,False,sent.append);self.assertEqual(sent[0]['sequence'],'Run')
            g.update(state='post',completed=True);g['away']['winner']=True;g['away']['score']='2';plays.append(dict(id='walkoff',team='1',kind='run',awayScore='2',homeScore='0'))
            ev.process(c,{'mlb':[g]},report(1030,plays),1030,False,sent.append);self.assertEqual([a['sequence'] for a in sent],['Run','Win'])
