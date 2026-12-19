"""Local yearly birthday calendar; no external calendar or account."""
import calendar
from datetime import datetime,date,timedelta
from .config import zone


def upcoming(config,timestamp,days=0,person=''):
 now=datetime.fromtimestamp(timestamp,zone(config['timezone'])).date();result=[]
 for entry in config.get('birthdays',[]):
  if person and person!=entry['id']:continue
  month,day=map(int,entry['date'].split('-'));year=now.year
  if month==2 and day==29 and not calendar.isleap(year):day=28
  when=date(year,month,day)
  if when<now:
   year+=1;day=min(int(entry['date'].split('-')[1]),calendar.monthrange(year,month)[1]);when=date(year,month,day)
  distance=(when-now).days
  if distance<=days:
   result.append(dict(entry,when=when.isoformat(),days=distance,age=year-entry['year'] if entry.get('year') else None))
 return sorted(result,key=lambda p:(p['when'],p['name'].lower()))


def paint(tile,w,config,now):
 from .render import paint_text,part_style,expand
 people=upcoming(config,now.timestamp(),w.get('birthdayDays',0),w.get('birthdayPerson',''))
 if not people:
  if w.get('birthdayEmpty'):paint_text(tile,w['birthdayEmpty'],part_style(w,'empty'))
  return
 people=people[:3];n=len(people);hh=max(1,tile.height//(n+1));header=w.get('birthdayGreeting','HAPPY BIRTHDAY')
 def row(text,y,height,style):
  from PIL import Image
  target=Image.new('RGBA',(tile.width,max(1,height)));paint_text(target,text,style);tile.alpha_composite(target,(0,y))
 row(header,0,hh,part_style(w,'title'))
 for i,p in enumerate(people):
  suffix=(' · '+str(p['age'])) if w.get('birthdayAge',True) and p['age'] is not None else ''
  if p['days']:suffix+=' · '+str(p['days'])+'D'
  line=p['name']+suffix
  if w.get('birthdayFormat'):
   age=p['age'] if w.get('birthdayAge',True) and p['age'] is not None else ''
   line=expand(w['birthdayFormat'],dict(name=p['name'],age=age,date=p['when'],days=p['days'],value=line))
  row(line,(i+1)*hh,hh,part_style(w,'value'))
