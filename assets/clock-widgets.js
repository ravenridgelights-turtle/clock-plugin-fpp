/* Configurable clock faces and local recurring birthdays. */
(()=>{'use strict';const surface=(w,h)=>{const c=document.createElement('canvas');c.width=Math.max(1,w);c.height=Math.max(1,h);return c;},ones=['ZERO','ONE','TWO','THREE','FOUR','FIVE','SIX','SEVEN','EIGHT','NINE','TEN','ELEVEN','TWELVE','THIRTEEN','FOURTEEN','FIFTEEN','SIXTEEN','SEVENTEEN','EIGHTEEN','NINETEEN'],words=n=>n<20?ones[n]:['TWENTY','THIRTY','FORTY','FIFTY'][Math.floor(n/10)-2]+(n%10?' '+ones[n%10]:'');
const part=(w,key)=>({...w,_section:key,...(w.textStyles?.[key]||{}),_partText:w.textStyles?.[key]?.text||'',textMotion:w.textStyles?.[key]?.textMotion??(key==='value'?w.textMotion:'none')});
function birthdays(config,p,days=0,person=''){const today=Date.UTC(p.year,p.month-1,p.day),found=[];for(const entry of config.birthdays||[]){if(person&&person!==entry.id)continue;const [month,date]=entry.date.split('-').map(Number);let year=p.year,day=Math.min(date,new Date(Date.UTC(year,month,0)).getUTCDate()),when=Date.UTC(year,month-1,day);if(when<today){year++;day=Math.min(date,new Date(Date.UTC(year,month,0)).getUTCDate());when=Date.UTC(year,month-1,day);}const distance=Math.round((when-today)/86400000);if(distance<=days)found.push({...entry,when:new Date(when).toISOString().slice(0,10),days:distance,age:entry.year?year-entry.year:null});}return found.sort((a,b)=>a.when.localeCompare(b.when)||a.name.localeCompare(b.name));}
function paintBirthday(c,w,p,config,paintText){
 const people=birthdays(config,p,w.birthdayDays||0,w.birthdayPerson||'').slice(0,3);
 if(!people.length){if(w.birthdayEmpty)w._cells?.push({part:'empty',rect:[0,0,c.width,c.height],text:w.birthdayEmpty});if(w.birthdayEmpty)paintText(c,w.birthdayEmpty,part(w,'empty'));return;}
 const hh=Math.max(1,Math.floor(c.height/(people.length+1))),b=c.getContext('2d');
 const row=(value,y,style)=>{if(style.visible===false)return;w._cells?.push({part:style._section,rect:[0,y,c.width,hh],text:value});const s=surface(c.width,hh);paintText(s,value,style);b.drawImage(s,0,y);};
 row(w.birthdayGreeting??'HAPPY BIRTHDAY',0,part(w,'title'));
 people.forEach((person,i)=>{
   const age=w.birthdayAge!==false&&person.age!=null?person.age:'';
   const value=person.name+(age!==''?' · '+age:'')+(person.days?' · '+person.days+'D':'');
   const line=w.birthdayFormat?TurtleRenderer.expand(w.birthdayFormat,{value,name:person.name,age,date:person.when,days:person.days}):value;
   row(line,(i+1)*hh,part(w,'value'));
 });
}
function dateText(format,p,w={}){
 const day=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'].indexOf(p.weekday);
 const label=TurtleRenderer.calendarName,pad=n=>String(n).padStart(2,'0');
 const values={a:label(w,'weekday',day,true),A:label(w,'weekday',day),b:label(w,'month',p.month-1,true),B:label(w,'month',p.month-1),
               d:pad(p.day),m:pad(p.month),Y:String(p.year),y:String(p.year).slice(-2),H:pad(p.hour),I:pad(p.hour%12||12),M:pad(p.minute),S:pad(p.second),p:p.hour<12?'AM':'PM','%':'%'};
 return format.replace(/%([aAbBdmyYHIMSp%])/g,(_,key)=>values[key]);
}
function clock(c,w,p,config,weather,timestamp,timezone,paintText,content){const width=c.width,height=c.height,b=c.getContext('2d'),dateH=w.clockShowDate?Math.max(1,Math.floor(height/6)):0,weatherH=w.clockShowWeather?Math.max(1,Math.floor(height/6)):0,extraSeconds=w.seconds&&['stacked','diagonal','words'].includes(w.style),
 captionH=w.clockShowAmPm||extraSeconds?Math.max(1,Math.floor(height/6)):0,
 body=Math.max(1,height-dateH-weatherH-captionH),hour=w.hour24?p.hour:p.hour%12||12,hh=w.hour24||w.clockLeadingZero?String(hour).padStart(2,'0'):String(hour),minute=String(p.minute).padStart(2,'0');
 const row=(value,rect,key='value',extra={})=>{const [x,y,ww,h]=rect,style={...part(w,key),...extra};if(style.visible===false)return;w._cells?.push({part:key,rect,text:value});const s=surface(ww,h);paintText(s,value,style);b.drawImage(s,x,y);};
 if(w.style==='stacked'){row(hh,[0,0,width,Math.floor(body/2)],'hour');row(minute,[0,Math.floor(body/2),width,body-Math.floor(body/2)],'minute');}
 else if(w.style==='diagonal'){const pad=Math.max(1,Math.floor(Math.min(width,height)/20));row(hh,[pad,pad,Math.max(1,Math.floor(width*3/5)),Math.max(1,Math.floor(body*3/5))],'hour');row(minute,[Math.floor(width*2/5),Math.floor(body*2/5),Math.max(1,Math.floor(width*3/5)-pad),Math.max(1,Math.floor(body*3/5)-pad)],'minute');b.strokeStyle=w.dimColor||'#17283d';b.lineWidth=Math.max(1,Math.floor(Math.min(width,height)/64));b.beginPath();b.moveTo(Math.floor(width/8),body-1);b.lineTo(Math.floor(width*7/8),0);b.stroke();}
 else if(w.style==='words'){row(words(hour),[0,0,width,Math.floor(body/2)],'hour');row((p.minute<10?'OH ':'')+words(p.minute),[0,Math.floor(body/2),width,body-Math.floor(body/2)],'minute');}
 else if(w.style==='analog'){
   const cx=(c.width-1)/2,cy=(body-1)/2,r=Math.max(1,Math.min(cx,cy)-1);b.strokeStyle=w.dimColor;b.beginPath();b.arc(cx,cy,r,0,Math.PI*2);b.stroke();b.fillStyle=w.color;
   for(let i=0;i<12;i++)b.fillRect(Math.round(cx+Math.sin(i*Math.PI/6)*(r-1)),Math.round(cy-Math.cos(i*Math.PI/6)*(r-1)),1,1);
   const hands=[[p.hour%12+p.minute/60,r*.53,w.color],[p.minute/5+p.second/300,r*.8,w.color]];if(w.seconds)hands.push([p.second/5,r*.9,w.accent]);
   hands.forEach(([v,len,color])=>{b.strokeStyle=color;b.beginPath();b.moveTo(cx,cy);b.lineTo(Math.round(cx+Math.sin(v*Math.PI/6)*len),Math.round(cy-Math.cos(v*Math.PI/6)*len));b.stroke();});
 }else if(w.style==='flip'){
   const ts=content({...w,textTemplate:''},p,weather,timestamp,timezone).split(':'),cw=Math.max(1,Math.floor((c.width-(ts.length-1)*2)/ts.length));
   ts.forEach((t,i)=>{w._cells?.push({part:['hour','minute','second'][i],rect:[i*(cw+2),0,cw,body],text:t});const card=surface(cw,body),cc=card.getContext('2d');cc.fillStyle=w.dimColor;cc.fillRect(0,0,cw,body);paintText(card,t,TurtleClockWidgets.part(w,['hour','minute','second'][i]));cc.fillStyle=w.background||config.background;cc.fillRect(0,Math.floor(body/2),cw,1);b.drawImage(card,i*(cw+2),0);});
}
 else if(w.style==='ring'){const cx=width/2,cy=body/2,radius=Math.max(1,Math.min(cx,cy)-1);for(let i=0;i<60;i++){const angle=i*Math.PI/30;b.fillStyle=i<=p.second?w.color:w.dimColor||'#17283d';b.fillRect(Math.floor(cx+Math.sin(angle)*radius),Math.floor(cy-Math.cos(angle)*radius),Math.floor(width/128)+1,Math.floor(body/64)+1); }digits([Math.floor(width/8),Math.floor(body/3),Math.floor(width*3/4),Math.max(1,Math.floor(body/3))]);}
 else digits([0,0,width,body]);
 function digits(rect){
  const draw=(value,box,key)=>row(value,box,key,w.style==='dots'&&!w.textStyles?.[key]?{font:'dots'}:{});
  if(w.textTemplate||!['hour','minute','separator','second'].some(key=>w.textStyles?.[key])){
   draw(content(w,p,weather,timestamp,timezone),rect,'value');return;
  }
  const [x,y,ww,h]=rect,sep=['separator',w.timeSeparator??':',1];
  const items=[['hour',hh,2],sep,['minute',minute,2]];
  if(w.seconds)items.push(sep,['second',String(p.second).padStart(2,'0'),2]);
  const visible=items.filter(([key])=>w.textStyles?.[key]?.visible!==false);
  const total=visible.reduce((n,item)=>n+item[2],0);
  let units=0;
  for(const [key,value,weight] of visible){
   const left=Math.floor(units*ww/total);units+=weight;
   draw(value,[x+left,y,Math.floor(units*ww/total)-left,h],key);
  }
 }
 const split=extraSeconds&&w.clockShowAmPm?Math.floor(width/2):width,start=extraSeconds?split:0;
 if(extraSeconds)row(String(p.second).padStart(2,'0'),[0,body,split,captionH],'second');
 if(w.clockShowAmPm)row(p.hour<12?'AM':'PM',[start,body,width-start,captionH],'ampm');
 if(dateH)row(dateText(w.clockDateFormat||'%a %b %d',p,w),[0,body+captionH,width,dateH],'date');
 if(weatherH)row(content({...w,type:'temperature',textTemplate:''},p,weather,timestamp,timezone),[0,body+captionH+dateH,width,weatherH],'weather');
}
window.TurtleClockWidgets={part,birthdays,paintBirthday,clock,dateText};})();
