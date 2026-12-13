"""A matrix-sized two-team scoreboard, using the same text and image pipeline."""
from datetime import datetime
from PIL import Image,ImageDraw
from .sports import scoreboard_game
from .config import zone


def paint(tile,w,scores,now,timezone,logos=None):
    from .render import paint_text
    width,height=tile.size;d=ImageDraw.Draw(tile)
    game=scoreboard_game(w,scores,now.timestamp())
    def label(text,x,y,ww,hh,large=False,color=None):
        if ww<1 or hh<1:return
        part=Image.new('RGBA',(ww,hh))
        style=dict(w,color=color or w['color'],align='center',textMotion='none') if large else dict(w,font='compact' if hh<=10 else 'pixel',fontSize=5 if hh<=7 else 0,textSizing='fit',textDepth=0,textMotion='none',textEffect='none',color=color or '#dce3ec',align='center')
        paint_text(part,text,style);tile.alpha_composite(part,(x,y))
    if not game:
        label(w.get('scoreboardLeague','nfl').upper(),0,0,width,max(1,height//3))
        label('NO CURRENT GAME' if w.get('scoreboardLeague','nfl') in scores else 'ESPN UNAVAILABLE',1,height//3,width-2,max(1,height//3))
        return
    footer=14 if w.get('scoreboardDetails',True) and height>=40 else 0
    body=height-footer;side=max(1,width*27//100);middle=width-2*side
    label_h=max(5,body//7);logo_size=max(1,min(side-4,body-label_h-6))
    for team,x in ((game['away'],0),(game['home'],width-side)):
        d.rectangle((x,0,x+side-1,body-1),fill='#141923')
        d.rectangle((x,0,x+side-1,1),fill=w.get('accent','#ffcf4a') if team['id']==w.get('scoreboardTeam') else team.get('color','#303947'))
        logo=logos.fitted(w['scoreboardLeague'],team['id'],logo_size,logo_size) if logos and w.get('scoreboardLogos',True) else None
        if logo is not None:tile.alpha_composite(logo,(x+(side-logo_size)//2,3))
        else:label(team['abbreviation'],x+2,4,side-4,max(1,body-label_h-8))
        label(team['name'] if w.get('scoreboardNames')=='name' else team['abbreviation'],x+1,body-label_h-2,side-2,label_h)
    score='VS' if game['state']=='pre' else game['away']['score']+' - '+game['home']['score']
    label(score,side+2,max(2,body//7),middle-4,max(1,body*3//5),True)
    status=game_status(game)
    label(status,side+1,body*3//4,middle-2,max(1,body//5))
    if footer:
        d.line((0,body,width-1,body),fill='#38404b')
        try:
            date=datetime.fromisoformat(game['date'].replace('Z','+00:00')).astimezone(zone(timezone))
            start=f"{date.month:02d}/{date.day:02d} {date.hour%12 or 12}:{date.minute:02d}"+('A' if date.hour<12 else 'P')
        except (ValueError,TypeError):start='START TBD'
        label(start,1,body+2,max(1,width//2-2),5)
        label(game['away']['abbreviation']+' VS '+game['home']['abbreviation'],width//2+1,body+2,max(1,width-width//2-2),5)
        label(w['scoreboardLeague'].upper()+(' LIVE' if game['state']=='in' else ' FINAL' if game['state']=='post' else ' NEXT GAME'),1,body+8,width-2,5)


def game_status(game):
    if game['state']=='post':return 'FINAL'
    detail=game.get('detail','');clock=game.get('clock','')
    stopped=any(word in detail.upper() for word in ('HALFTIME','END','DELAY','SUSPEND','POSTPON'))
    if game['state']=='in' and clock and clock not in detail and not stopped:return (detail+' '+clock).strip()
    return detail or ('LIVE' if game['state']=='in' else 'UPCOMING')
