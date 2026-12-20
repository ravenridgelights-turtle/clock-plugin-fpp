"""Published season evidence only. No old game result may reappear on a waiting board."""
from datetime import datetime,timezone
import unittest
from clock.game_info import footer
from clock.preview import sample_scores
from clock.sports import games_from,season_summary,scoreboard_game
from clock.scoreboard import team_rows
from test_sports import game,wire,config


class Season(unittest.TestCase):
    def setUp(self):
        self.c=config(scoreboardCard='season',scoreboardLayout='adaptive')
        self.w=self.c['widgets'][0]
        self.at=datetime(2026,12,20,tzinfo=timezone.utc)

    def test_never_infer_complete_season_or_opener(self):
        for phase in ('Preseason','Regular Season','Postseason','Off-season'):
            raw=dict(season=dict(year=2026,type=dict(name=phase)))
            profile=season_summary(raw,[],'1',self.at.timestamp())
            self.assertNotIn('seasonComplete',profile)
            self.assertNotIn('opener',profile)
            self.assertEqual(team_rows(self.w,profile,'UTC')[0],'2026 '+phase.replace('-','').upper())
        self.assertEqual(season_summary({},[],'1',0),{})
        p=season_summary(dict(season=dict(year=2026,completed=True)),[],'1',0)
        self.assertEqual(team_rows(self.w,p,'UTC')[0],'2026 COMPLETE')
        self.assertEqual(team_rows(self.w,{},'UTC')[0],'NEXT GAME')

    def test_season_summary_and_return_to_opener(self):
        last=wire(game('old','post',20,10))
        new=wire(game('new','pre',date='2027-09-12T21:00:00Z'))
        games=games_from(dict(events=[new,last]))
        at=self.at.timestamp()
        p=season_summary({},games,'1',at)
        self.assertEqual(p['lastGame']['result'],'ATL 20 CLE 10')
        self.assertNotIn('opener',p)
        new['competitions'][0]['competitors'][0]['team']['displayName']='Cleveland Browns'
        new.update(isSeasonOpener=True,season=dict(year=2027))
        games=games_from(dict(events=[new,last]))
        p=season_summary({},games,'1',at)
        self.assertEqual(p['opener'],dict(date=new['date'],opponent='Cleveland Browns',id='new'))
        self.assertEqual(scoreboard_game(self.w,{'nfl':games},at)['id'],'new')
        self.assertEqual(footer(dict(self.w,scoreboardInfo='season'),games[0],self.at,'','')['meta'],'2027 OPENER')
        state=sample_scores(self.c,dict(state='offseason'),at)
        self.assertEqual(team_rows(self.w,state['_teams']['nfl']['1'],'UTC')[0],'2026 OFFSEASON')
        self.assertIsNone(scoreboard_game(self.w,{'nfl':[games[1]]},at))
        self.assertEqual(team_rows(self.w,dict(p,season=2026,seasonType='OFFSEASON'),'UTC')[0],'2026 OFFSEASON')

    def test_actual_start_requires_explicit_timestamp(self):
        item=wire(game())
        for value,expected in [('2026-12-13T14:15:00-05:00','START 19:15'),('invalid','NFL LIVE'),('2026-12-13','NFL LIVE')]:
            item['actualStartDate']=value
            g=games_from(dict(events=[item]))[0]
            self.assertEqual(footer(dict(self.w,scoreboardInfo='actualStart'),g,self.at,'','')['meta'],expected)
