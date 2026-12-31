"""Combined or successive ESPN penalty records, with no live feed required."""
import copy
import unittest
from unittest.mock import patch
from PIL import Image
from clock import football
from clock.sports import summary_from
from clock.render import render
from test_sports import game,wire,config

AT=1797188400

def record(ident,kind,text,start,end,score=0,clock='04:20',team='5',gain=None):
    return dict(id=str(ident),type=dict(text=kind),text=text,
                start=dict(team=dict(id=team),possessionText=start),
                end=dict(team=dict(id=team),possessionText=end),statYardage=gain,
                period=dict(number=2),clock=dict(displayValue=clock),
                homeScore=score,awayScore=score)

def snapshot(raw,history=None):
    g=game()
    header=wire(g)
    header['competitions'][0]['situation']=dict(lastPlay=raw,possessionText=raw['end']['possessionText'])
    return summary_from('nfl',dict(header=header,drives=dict(current=dict(plays=history or [raw]))))['game']

def pass_play(ident=11):
    return record(ident,'Pass Reception','A. Player pass complete to ATL34 for 9 yards','ATL 43','ATL 34',gain=9)

def penalty(ident=12,detail='PENALTY ATL Roughing the Passer, 15 yards from ATL34 to ATL19'):
    return record(ident,'Penalty',detail,'ATL 34','ATL 19')

def board():
    return config(scoreboardLayout='adaptive',scoreboardInfo='auto')

class Penalties(unittest.TestCase):
    def test_combined_pass_and_penalty_do_not_confuse_the_two_spots(self):
        raw=record(12,'Pass Reception','A. Player pass complete to ATL34 for 9 yards. PENALTY ATL Roughing the Passer 15 yards from ATL34 to ATL19, automatic first down.','ATL 43','ATL 19',gain=24)
        p=snapshot(raw)['play']
        self.assertEqual((p['prior']['title'],p['prior']['start'],p['prior']['end']),('PASS 9 YD',43,34))
        self.assertEqual((p['start'],p['end'],p['spot']),(34,19,'ATL 19'))
        self.assertEqual(football.penalty_pages(p),['PENALTY 15 YD','ATL ROUGHING','PASSER','AUTO FIRST DOWN','BALL ATL 19'])
        self.assertEqual(football.stage(p,1)[0]['title'],'PASS 9 YD')
        self.assertEqual(football.stage(p,5)[0]['title'],'PENALTY 15 YD')
        self.assertEqual(football.duration(p),14)

    def test_no_play_and_unenforced_calls_show_flag_without_fake_movement(self):
        for text,status in [('Pass to ATL20. PENALTY ATL FALSE START 5 yards from ATL43 to ATL48. NO PLAY','NO PLAY'),
                            ('PENALTY ATL Holding 10 yards declined','DECLINED'),
                            ('PENALTY offsetting. No play','OFFSETTING')]:
            raw=record(12,'Penalty',text,'ATL 43','ATL 48')
            p=snapshot(raw)['play']
            self.assertNotIn('prior',p)
            self.assertIn(status,football.penalty_pages(p))
            if status!='NO PLAY':self.assertEqual(p['start'],p['end'])
        raw=record(12,'Penalty','Penalty','', '')
        p=snapshot(raw)['play']
        self.assertEqual((p['start'],p['end']),(None,None))
        with patch('clock.render.paint_text') as draw:
            img=Image.new('RGBA',(128,64))
            football.field(img,game(),{'body':46},{'game':'game','play':p,'sceneStart':0,'duration':6},1)
            self.assertIn((255,220,66,255),set(img.getdata()))
            self.assertEqual(draw.call_args.args[1],'PENALTY')

    def test_multiple_flags_in_one_record_show_both_without_guessing_a_net_path(self):
        raw=record(12,'Pass Reception','Pass complete to ATL34 for 9 yards. PENALTY ATL Holding 10 yards declined. PENALTY ATL Roughing the Passer 15 yards from ATL34 to ATL19','ATL 43','ATL 19')
        p=snapshot(raw)['play']
        self.assertIn('DECLINED',football.penalty_pages(p))
        self.assertIn('PENALTY 15 YD',football.penalty_pages(p))
        self.assertIn('PASSER',football.penalty_pages(p))
        self.assertEqual((p['start'],p['end']), (None,19))
        self.assertEqual(football.penalty_pages(p)[-1],'BALL ATL 19')

    def test_separate_penalty_after_play_keeps_play_first(self):
        c=board();key=c['widgets'][0]['id'];r=football.Replays()
        def tick(g,t):
            scores={'nfl':[g]}
            r.observe(c,scores,AT+t)
            return r.visible(c,scores,AT+t,t).get('_replays',{}).get(key)
        tick(game(),0)
        self.assertEqual(tick(snapshot(pass_play()),1)['play']['title'],'PASS 9 YD')
        self.assertEqual(tick(snapshot(penalty()),2)['play']['title'],'PASS 9 YD')
        a=tick(snapshot(penalty()),7)
        self.assertEqual(a['play']['title'],'PENALTY 15 YD')
        self.assertEqual(a['sceneStart'],7)
        self.assertNotIn('prior',a['play'])
        self.assertIsNone(tick(snapshot(penalty()),7+a['duration']))

    def test_immediate_timeout_does_not_drop_queued_flag(self):
        c=board();key=c['widgets'][0]['id'];r=football.Replays()
        def tick(g,t):
            scores={'nfl':[g]}
            r.observe(c,scores,AT+t)
            return r.visible(c,scores,AT+t,t).get('_replays',{}).get(key)
        tick(game(),0);tick(snapshot(pass_play()),1);tick(snapshot(penalty()),2)
        timeout=dict(game(),timeout='ATL TIMEOUT')
        a=tick(timeout,3)
        self.assertEqual(a['play']['title'],'PENALTY 15 YD')
        self.assertIsNone(tick(timeout,3+a['duration']))

    def test_same_id_flag_after_completed_or_active_snap_is_not_deduplicated(self):
        for arrive in (2,10):
            c=board();key=c['widgets'][0]['id'];r=football.Replays()
            def tick(g,t):
                scores={'nfl':[g]}
                r.observe(c,scores,AT+t)
                return r.visible(c,scores,AT+t,t).get('_replays',{}).get(key)
            tick(game(),0);tick(snapshot(pass_play()),1)
            p=penalty(11)
            tick(snapshot(p),arrive)
            when=max(7,arrive)
            result=tick(snapshot(p),when)
            self.assertEqual(result['play']['title'],'PENALTY 15 YD')
            self.assertIsNone(tick(snapshot(p),when+result['duration']))

    def test_summary_recovers_adjacent_previous_play_and_intervening_penalty(self):
        a=pass_play(10);b=pass_play(11);p=penalty(12)
        g=snapshot(p,[a,b,p])
        self.assertEqual(g['play']['preceding']['id'],'11')
        c=board();key=c['widgets'][0]['id'];r=football.Replays()
        def tick(g,t):
            scores={'nfl':[g]}
            r.observe(c,scores,AT+t)
            return r.visible(c,scores,AT+t,t).get('_replays',{}).get(key)
        tick(snapshot(a),0)
        prior=tick(g,1)
        self.assertEqual(prior['play']['title'],'PASS 9 YD')
        flag=tick(g,7)
        self.assertEqual(flag['play']['title'],'PENALTY 15 YD')
        # A later compact snap with a full drive summary can catch an unseen flag.
        r.reset();tick(snapshot(a),0)
        nxt=pass_play(13)
        late=snapshot(nxt,[a,b,p,nxt])
        tick(late,1)
        self.assertEqual(tick(late,7)['play']['title'],'PENALTY 15 YD')
        self.assertEqual(tick(late,7+football.duration(p:=late['recentPlays'][-2]))['play']['id'],'13')

    def test_full_drive_flag_can_arrive_before_compact_last_play_changes(self):
        snap=pass_play(11);flag=penalty(12)
        g=snapshot(snap,[snap,flag])
        self.assertEqual(g['lastPlayId'],'12')
        self.assertEqual(g['play']['title'],'PENALTY 15 YD')
        self.assertEqual(g['play']['preceding']['id'],'11')

    def test_render_combined_flag_at_real_panel_sizes(self):
        p=snapshot(record(12,'Pass Reception','Pass complete to ATL34 for 9 yards. PENALTY ATL Roughing the Passer 15 yards from ATL34 to ATL19','ATL 43','ATL 19'))['play']
        g=game();g['info']={'yard':'ATL 19','down':'1ST & 10'}
        for w,h in ((96,48),(128,64),(256,128)):
            c=board();widget=c['widgets'][0];widget.update(w=w,h=h);c.update(width=w,height=h)
            scores={'nfl':[g],'_replays':{widget['id']:{'game':'game','play':p,'sceneStart':0,'duration':football.duration(p)}}}
            ims=[render(c,AT,scores=scores,animation_time=t) for t in (1,4.1,6.1,8.1,football.duration(p))]
            self.assertEqual(len(set(im.crop((0,0,w,h//2)).tobytes() for im in ims)),1)
            self.assertEqual(ims[-1].tobytes(),render(c,AT,scores={'nfl':[g]}).tobytes())
            self.assertEqual(len(set(im.tobytes() for im in ims)),len(ims))
