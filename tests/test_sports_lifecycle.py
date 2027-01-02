"""Multi-day sports automation: independent deadlines, schedules and final expiry."""
import copy
import json
import threading
from unittest.mock import patch
import tempfile
import time
import unittest
from datetime import datetime,timezone
from pathlib import Path
from clock.config import default_config,validate,widget
from clock.live_scenes import create,expire
from clock.sports import Sports,scoreboard_game,summary_from
from clock.service import Clock
from test_sports import game,wire


def stamp(text):return datetime.fromisoformat(text.replace('Z','+00:00')).timestamp()


def setup_config(widgets=None,enabled=True,leagues=('nfl',)):
    return validate(dict(default_config(),enabled=enabled,timezone='America/New_York',model='LED Panels',widgets=widgets or [],liveScenes=dict(enabled=True,leagues=list(leagues))))


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.now=[stamp('2026-12-14T12:00:00Z')];self.calls=[]
    def service(self,fetch):return Sports(Path(self.tmp.name)/'scores.json',now=lambda:self.now[0],fetch=fetch)
    def wait(self,sports):
        end=time.monotonic()+3
        while sports.busy and time.monotonic()<end:time.sleep(.002)
        self.assertFalse(sports.busy)
    def test_slow_details_yield_to_scores_and_all_games_still_get_details(self):
        boards=[widget('scoreboard',0,0,128,64,id='board'+str(i),scoreboardLeague='nfl',scoreboardGame=str(i)) for i in range(8)]
        c=setup_config(boards)
        start=self.now[0];polls=[];details=[]
        def fetch(league,resource):
            if resource=='scoreboard':
                polls.append(self.now[0]-start)
                return dict(events=[wire(game(str(i))) for i in range(8)])
            ident=resource.split('=')[1]
            details.append(ident);self.now[0]+=8
            return dict(header=wire(game(ident)))
        s=self.service(fetch)
        for _ in range(85):
            s.refresh(c);self.wait(s)
            self.now[0]+=1
            if self.now[0]-start>=85:break
        self.assertGreaterEqual(len(polls),5)
        self.assertTrue(all(15<=b-a<=18 for a,b in zip(polls,polls[1:])),polls)
        self.assertEqual(set(details),set(map(str,range(8))))
        self.now[0]+=95
        self.assertTrue(all(g['stale'] for g in s.current()['nfl']))

    def test_five_slow_leagues_leave_room_for_play_details(self):
        leagues=('nfl','ncaaf','nba','nhl','mlb')
        games=[(leagues[i%5],str(i)) for i in range(8)]
        boards=[widget('scoreboard',0,0,128,64,id='board'+ident,scoreboardLeague=k,scoreboardGame=ident) for k,ident in games]
        c=setup_config(boards,leagues=leagues)
        start=self.now[0];details=set();polls={league:[] for league in leagues}
        def fetch(league,resource):
            if resource=='scoreboard':
                polls[league].append(self.now[0]-start)
                self.now[0]+=4
                return dict(events=[wire(game(ident)) for k,ident in games if k==league])
            ident=resource.split('=')[1]
            details.add((league,ident));self.now[0]+=8
            return dict(header=wire(game(ident)))
        s=self.service(fetch)
        while self.now[0]-start<240:
            s.refresh(c);self.wait(s)
            self.now[0]+=1
            scores=s.current()
            self.assertFalse(any(g.get('stale') for k in leagues for g in scores[k]))
        self.assertEqual(details,set(games))
        for times in polls.values():
            self.assertGreaterEqual(len(times),6)
            self.assertLess(max(b-a for a,b in zip(times,times[1:])),60)

    def test_slow_sd_write_does_not_block_live_score_reads(self):
        s=self.service(lambda *args:None);s._remember('nfl',game(),self.now[0])
        started=threading.Event();release=threading.Event();read=threading.Event()
        def write(*args,**kw):started.set();release.wait(3)
        with patch('clock.sports.atomic_json',side_effect=write):
            thread=threading.Thread(target=s.save_cache,args=(True,));thread.start()
            try:
                self.assertTrue(started.wait(1))
                reader=threading.Thread(target=lambda:(s.current(),read.set()));reader.start()
                self.assertTrue(read.wait(1))
            finally:release.set();thread.join()

    def test_football_progress_measures_matching_responses_not_time_since_request(self):
        data=wire(game('match'))
        detail=data['competitions'][0]['situation']=dict(lastPlay=dict(id='1'))
        def fetch(league,path):
            if path!='scoreboard':return dict(header=data)
            if failure[0]:raise TimeoutError('test')
            return dict(events=[data])
        failure=[False]
        s=self.service(fetch);c=setup_config()
        def poll(seconds):
            self.now[0]+=seconds
            self.assertTrue(s.refresh(c));self.wait(s)
            return s.polling()['unchangedSeconds'].get('nfl',{}).get('match')
        self.assertEqual(poll(0),0)
        self.assertEqual(poll(16),16)
        self.assertEqual(poll(16),32)
        failure[0]=True
        self.assertEqual(poll(16),32)
        failure[0]=False
        detail['lastPlay']['id']='2'
        self.assertEqual(poll(16),0)
        self.assertEqual(poll(16),16)
        data['status']['displayClock']='04:19'
        self.assertEqual(poll(16),0)
        data['status']['type'].update(state='post',completed=True)
        self.assertIsNone(poll(16))

    def test_live_poll_returns_only_missing_automatic_scenes(self):
        root=Path(self.tmp.name);clk=Clock(root/'data',root/'run',now=lambda:self.now[0])
        games=[game(str(i)) for i in range(24)]
        clk.config,_=create(setup_config(),{'nfl':games},{'nfl':self.now[0]},self.now[0])
        for g in games:clk.sports._remember('nfl',g,self.now[0])
        full=clk.dispatch(dict(action='live'))
        ids=[s['id'] for s in full['autoScenes']]
        self.assertEqual(len(ids),24)
        self.assertTrue(all(w['scoreboardOutdoor'] is False for scene in full['autoScenes'] for w in scene['widgets'] if w['type']=='scoreboard'))
        diff=clk.dispatch(dict(action='live',knownAuto=ids[:-1]))
        self.assertEqual(diff['autoScenes'],full['autoScenes'][-1:])
        self.assertEqual(diff['sports'],full['sports'])
        self.assertLess(len(json.dumps(diff)),len(json.dumps(full))//3)
        self.assertEqual(clk.dispatch(dict(action='live',sportsBusyOnly=True)),{'sportsBusy':False})
    def test_busy_nfl_does_not_postpone_nhl_discovery_and_new_game_appears_without_refresh(self):
        values={'nfl':[game('football')],'nhl':[]}
        def fetch(league,resource):self.calls.append((league,resource));return dict(events=[wire(g) for g in values[league]])
        s=self.service(fetch);c=setup_config(leagues=('nfl','nhl'));s.refresh(c);self.wait(s)
        deadline=s.next_check['nhl'];self.assertEqual(deadline,self.now[0]+300)
        for _ in range(19):self.now[0]+=15;s.refresh(c);self.wait(s);self.assertEqual(s.next_check['nhl'],deadline)
        self.assertEqual(self.calls.count(('nhl','scoreboard')),1)
        values['nhl']=[game('today_hockey','pre',date='2026-12-14T19:00:00Z')];self.now[0]=deadline;s.refresh(c);self.wait(s)
        updated,report=create(c,s.current(),s.updated(),self.now[0],s.final_times())
        self.assertIn('nhl',[x['autoGame']['league'] for x in updated['scenes'] if x.get('autoGame')]);self.assertEqual(self.calls.count(('nhl','scoreboard')),2)
    def test_daily_rollover_forces_new_day_fetch_even_with_a_future_deadline(self):
        calls=[];s=self.service(lambda league,resource:calls.append(resource) or dict(events=[]));c=setup_config()
        s.refresh(c);self.wait(s);self.now[0]+=86400;s.next_check['nfl']=self.now[0]+21600
        self.assertTrue(s.refresh(c));self.wait(s);self.assertEqual(calls,['scoreboard','scoreboard'])
    def test_rollover_failure_retries_after_two_minutes_instead_of_every_second(self):
        calls=[]
        def fail(league,resource):calls.append(resource);raise TimeoutError('offline')
        s=self.service(fail);c=setup_config();s.refresh(c);self.wait(s)
        for _ in range(119):self.now[0]+=1;self.assertFalse(s.refresh(c))
        self.assertEqual(len(calls),1);self.now[0]+=1;self.assertTrue(s.refresh(c));self.wait(s);self.assertEqual(len(calls),2)
    def test_todays_steelers_scene_uses_local_day_not_utc_day(self):
        c=setup_config();self.now[0]=stamp('2026-12-14T20:00:00Z')
        g=game('monday','pre',date='2026-12-15T01:15:00Z');g['away']['abbreviation']='PIT';g['home']['abbreviation']='JAX'
        future=game('nextweek','pre',date='2026-12-20T18:00:00Z')
        new,report=create(c,{'nfl':[g,future]},{'nfl':self.now[0]},self.now[0]);self.assertEqual(report['scheduled'],1)
        self.assertEqual(new['scenes'][-1]['widgets'][0]['scoreboardGame'],'monday')
        again,_=create(new,{'nfl':[dict(g,state='in')]},{'nfl':self.now[0]},self.now[0]);self.assertEqual(len(again['scenes']),2)
    def test_final_finish_time_survives_calendar_refresh_and_restart(self):
        finish=stamp('2026-12-13T21:02:42Z');g=game('finished','post',home=27,away=13)
        def fetch(league,resource):
            if resource.startswith('summary'):return dict(header=wire(g),meta=dict(lastPlayWallClock='2026-12-13T21:02:42Z'),scoringPlays=[])
            return dict(events=[wire(g)])
        s=self.service(fetch);self.now[0]=finish+100
        w=widget('scoreboard',0,0,128,64,scoreboardLeague='nfl',scoreboardGame='finished');c=setup_config([w]);s.refresh(c);self.wait(s)
        self.assertEqual(s.final_times()['nfl:finished'],finish)
        s.fetch=lambda league,resource:dict(events=[]);self.now[0]=finish+80000;s.refresh(c,True);self.wait(s)
        self.assertEqual(s.current(c)['nfl'][0]['away']['score'],'13');self.assertEqual(s.final_times()['nfl:finished'],finish)
        restarted=Sports(s.path,now=lambda:self.now[0]);self.assertEqual(restarted.final_times()['nfl:finished'],finish)
    def test_stale_next_event_falls_back_to_schedule_and_permanent_team_moves_on(self):
        finish=stamp('2026-12-13T21:02:42Z');self.now[0]=finish+86000;old=game('old','post',away=13,home=27);next_game=game('next','pre',date='2026-12-20T18:00:00Z')
        def fetch(league,resource):
            self.calls.append(resource)
            if resource=='scoreboard':return dict(events=[wire(old)])
            if resource.startswith('summary'):return dict(header=wire(old),meta=dict(lastPlayWallClock='2026-12-13T21:02:42Z'),scoringPlays=[])
            if resource.endswith('/schedule'):return dict(events=[wire(next_game)])
            return dict(team=dict(nextEvent=[wire(old)]))
        s=self.service(fetch);c=setup_config([widget('scoreboard',0,0,128,64,scoreboardLeague='nfl',scoreboardTeam='1')]);s.refresh(c);self.wait(s)
        w=c['widgets'][0];self.assertEqual(scoreboard_game(w,s.current(c),self.now[0])['id'],'old');self.assertIn('teams/1/schedule',self.calls)
        self.now[0]=finish+86400;self.assertEqual(scoreboard_game(w,s.current(c),self.now[0])['id'],'next');self.assertEqual(w['scoreboardGame'],'')
        self.now[0]=stamp('2026-12-20T17:59:00Z');s.next_check['nfl']=self.now[0]
        def live_fetch(league,resource):
            value=wire(dict(next_game,state='in'))
            return dict(header=value,scoringPlays=[]) if resource.startswith('summary') else dict(events=[value])
        s.fetch=live_fetch;s.refresh(c);self.wait(s)
        self.assertEqual(scoreboard_game(w,s.current(c),self.now[0])['state'],'in')
    def test_permanent_team_survives_empty_schedule_restart_and_new_season(self):
        from clock.render import render
        profile=dict(id='59',displayName='Georgia Tech Yellow Jackets',shortDisplayName='Georgia Tech',abbreviation='GT')
        old=game('last','post',home=17,away=7)
        old['away'].update(profile)
        future=game('opener','pre',date='2027-09-04T17:00:00Z')
        future['away'].update(profile)
        schedule=[]
        def fetch(league,resource):
            self.calls.append(resource)
            if resource=='scoreboard':return dict(events=[])
            if resource=='teams/59':return dict(team=dict(profile,nextEvent=[wire(old)]))
            if resource=='teams/59/schedule':return dict(events=list(schedule))
            raise AssertionError(resource)
        w=widget('scoreboard',0,0,128,64,scoreboardLeague='ncaaf',scoreboardTeam='59')
        c=setup_config([w],leagues=('ncaaf',))
        c['liveScenes']['enabled']=False
        s=self.service(fetch)
        s.refresh(c);self.wait(s)
        self.assertIsNone(scoreboard_game(w,s.current(c),self.now[0]))
        self.assertEqual(s.current(c)['_teams']['ncaaf']['59']['abbreviation'],'GT')
        self.assertNotEqual(render(c,self.now[0],scores=s.current(c)).tobytes(),render(c,self.now[0],scores={}).tobytes())
        s.save_cache(True)
        self.now[0]=stamp('2027-06-01T12:00:00Z')
        s=self.service(fetch)
        self.assertEqual(s.current(c)['_teams']['ncaaf']['59']['name'],profile['displayName'])
        s.refresh(c);self.wait(s)
        schedule.append(wire(future))
        self.now[0]+=21600
        s.refresh(c);self.wait(s)
        self.assertEqual(scoreboard_game(w,s.current(c),self.now[0])['id'],'opener')
        after,report=expire(c,{'ncaaf:last':stamp('2026-12-13T21:00:00Z')},self.now[0])
        self.assertFalse(report['changed'])
        self.assertEqual(after['scenes'][0]['widgets'][0]['scoreboardTeam'],'59')
        self.assertEqual(self.calls.count('teams/59/schedule'),3)

    def test_pregame_waits_then_checks_every_fifteen_seconds_near_kickoff(self):
        kickoff=stamp('2026-12-14T19:00:00Z');g=game('scheduled','pre',date='2026-12-14T19:00:00Z')
        def fetch(league,resource):return dict(header=wire(g),scoringPlays=[]) if resource.startswith('summary') else dict(events=[wire(g)])
        s=self.service(fetch);c=setup_config([widget('scoreboard',0,0,128,64,scoreboardGame='scheduled')]);s.refresh(c);self.wait(s)
        self.assertEqual(s.next_check['nfl'],self.now[0]+900)
        # A known future game does not produce frequent individual summary calls.
        self.now[0]+=15;self.assertFalse(s.refresh(c))
        self.now[0]=kickoff-60;s.refresh(c);self.wait(s);self.assertEqual(s.next_check['nfl'],self.now[0]+15)
        self.now[0]=kickoff;s.refresh(c);self.wait(s);self.assertEqual(s.next_check['nfl'],self.now[0]+15)
    def test_explicit_historical_pin_remains_available_in_stopped_clock_editor(self):
        self.now[0]=stamp('2026-12-16T12:00:00Z');old=game('old_final','post',away=13,home=27)
        def fetch(league,resource):
            self.calls.append(resource)
            if resource.startswith('summary'):return dict(header=wire(old),meta=dict(lastPlayWallClock='2026-12-13T21:02:42Z'),scoringPlays=[])
            return dict(events=[])
        s=self.service(fetch);c=setup_config([widget('scoreboard',0,0,128,64,scoreboardGame='old_final')],enabled=False)
        self.assertFalse(s.refresh(c));self.assertEqual(self.calls,[])
        self.assertTrue(s.refresh(c,preview=True));self.wait(s)
        self.assertEqual(scoreboard_game(c['widgets'][0],s.current(c),self.now[0])['home']['score'],'27')
        restarted=Sports(s.path,now=lambda:self.now[0]);self.assertEqual(scoreboard_game(c['widgets'][0],restarted.current(c),self.now[0])['id'],'old_final')
    def test_automatic_expiry_preserves_user_scene_and_rebinds_selected_view(self):
        now=stamp('2026-12-14T20:00:00Z');c=setup_config();c,_=create(c,{'nfl':[game('managed')]},{'nfl':now},now)
        managed=c['scenes'][-1];c['selectedScene']=managed['id']
        for key in ('widgets','brightness','background','backgroundImage','backgroundFit','backgroundOpacity'):c[key]=managed[key]
        finals={'nfl:managed':now-86400};cleaned,report=expire(c,finals,now)
        self.assertEqual(len(report['removed']),1);self.assertEqual(len(cleaned['scenes']),1);self.assertNotEqual(cleaned['selectedScene'],managed['id']);self.assertFalse(cleaned['widgets'])
        kept=copy.deepcopy(c);kept['scenes'][-1].pop('autoGame');cleaned,_=expire(kept,finals,now);self.assertEqual(len(cleaned['scenes']),2)
        partial,_=expire(c,{'nfl:managed':now-86399},now);self.assertEqual(len(partial['scenes']),2)
        alone=copy.deepcopy(c);alone['scenes']=[alone['scenes'][-1]];alone['singleScene']=alone['selectedScene'];cleaned,_=expire(alone,finals,now)
        self.assertEqual(cleaned['widgets'][0]['type'],'clock');self.assertEqual(cleaned['scenes'][0]['id'],'scene_live_waiting')
        # An editor that was open at expiry cannot resurrect the managed scene on Save.
        self.now[0]=now;s=self.service(lambda league,resource:dict(events=[]));s.cache={'nfl':dict(finalTimes={'managed':dict(at=now-86400,verified=True,official=True)},history={})}
        clock=Clock(Path(self.tmp.name)/'data',Path(self.tmp.name)/'run',sports=s,now=lambda:now)
        clock.configure(c);self.assertEqual(len(clock.config['scenes']),1);self.assertNotEqual(clock.config['selectedScene'],managed['id'])
    def test_user_team_conversion_and_stream_delay_are_preserved(self):
        now=stamp('2026-12-14T20:00:00Z');c=setup_config();c,_=create(c,{'nfl':[game('managed')]},{'nfl':now},now)
        scene=c['scenes'][-1];scene['widgets'][0].update(scoreboardStreaming=True,scoreboardDelay=60)
        clean,_=expire(c,{'nfl:managed':now-86400},now);self.assertEqual(len(clean['scenes']),2)
        clean,_=expire(c,{'nfl:managed':now-86460},now);self.assertEqual(len(clean['scenes']),1)
        scene['widgets'][0].update(scoreboardTeam='23',scoreboardGame='');clean,_=expire(c,{'nfl:managed':now-86460},now)
        self.assertEqual(len(clean['scenes']),2);self.assertNotIn('autoGame',clean['scenes'][-1])
    def test_more_than_sixteen_managed_scenes_do_not_block_today(self):
        c=setup_config();games=[game('g'+str(i)) for i in range(65)];new,report=create(c,{'nfl':games},{'nfl':self.now[0]},self.now[0])
        self.assertEqual(len(new['scenes']),65);self.assertEqual(len(report['added']),64);self.assertEqual(report['limited'],1)
        self.assertLess(len(str(new).encode()),448*1024)
