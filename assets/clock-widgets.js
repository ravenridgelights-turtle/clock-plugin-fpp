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
// Half-open cells in panel pixels. Keep these calculations in sync with clock/clock_faces.py.
function hasPeriod(w){
 if(!w.clockShowAmPm||w.textStyles?.ampm?.visible===false)return false;
 return !['digital','dots','ring'].includes(w.style)||!/\{ampm\}/i.test((w.textStyles?.value?.text||'')+' '+(w.textTemplate||''));
}
function captionStyle(w,key,side=false){
 return part({...w,fontSize:0,textSizing:'fit',minFont:1,maxFont:0,align:'center',
  textPadding:0,textOffsetX:0,textOffsetY:0,verticalAlign:'middle',wrapText:side,
  effectFit:'clip',letterSpacing:0,wordSpacing:0,textWidth:100,integerScale:false},key);
}
function periodSize(w,width,height){
 const s=w.textStyles?.ampm||{},h=Math.min(height,s.partHeight||Math.max(7,Math.floor(w.h*2/5)));
 return [Math.min(width,s.partWidth||Math.max(12,h*2)),h];
}
function* displayLayers(config){
 for(const w of config.widgets){
  yield w;
  if(w.type!=='clock'||w.hidden||w.clockAmPmPosition!=='free'||!hasPeriod(w))continue;
  const [a,b]=periodSize(w,config.width,config.height);
  yield {...w,_period:true,background:'',w:a,h:b,
   x:Math.min(w.clockAmPmX||0,config.width-a),y:Math.min(w.clockAmPmY||0,config.height-b),
   widgetAngle:0,layerRotate:0,layerScale:100,layerFlipX:false,layerFlipY:false,layerAnimate:false,layerX:0,layerY:0};
 }
}
function inlineWidth(w,value,height){
 const s=part(w,'value'),r=TurtleRenderer;
 if(w.style==='dots'&&!w.textStyles?.value)s.font='dots';
 const {left,right,top,bottom}=r.effectInsets(s,height),pad=2*(s.textPadding||0);
 const h=r.textHeight(s,Math.max(1,height-top-bottom-pad)),font=r.textFont(s);
 return left+right+pad+Math.max(...Array.from(new Set([value,r.sizeReference(value,s)]),t=>r.runWidth(t,s,font,h)));
}
function layout(w,date,weather,period,seconds,value=''){
 let width=w.w,height=w.h,x=0,y=0;
 const sides={top:[],bottom:[],left:[],right:[]},cells=[],styles=w.textStyles||{},floor=Math.floor;
 for(const [key,text,edge] of [['date',date,w.clockDatePosition||'bottom'],
    ['weather',weather,w.clockWeatherPosition||'bottom'],['second',seconds,'bottom']]){
   if(text&&styles[key]?.visible!==false)sides[edge].push([key,text]);
 }
 const rows=Number(!!sides.top.length)+Number(!!sides.bottom.length);
 if(rows){
  const band=Math.min(floor((height-1)/rows),Math.max(7,floor(height/4)),Math.max(1,floor((height-5)/rows)));
  for(const edge of ['top','bottom']){
   const group=sides[edge];if(!group.length||!band)continue;
   const weights=group.map(([,text])=>Math.max(3,Array.from(text).length));
   const total=weights.reduce((a,b)=>a+b);let used=0;
   group.forEach(([key,text],i)=>{
     const start=floor(used*width/total);used+=weights[i];
     cells.push([key,text,[start,edge==='top'?y:y+height-band,floor(used*width/total)-start,band],false]);
   });
   if(edge==='top')y+=band;
   height-=band;
  }
 }
 const limit=floor(width/(sides.left.length&&sides.right.length?3:2));
 for(const edge of ['left','right']){
  const group=sides[edge];if(!group.length||!limit)continue;
  const span=Math.min(limit,Math.max(12,Math.max(...group.map(([,text])=>Array.from(text).length))*Math.max(4,Math.min(8,floor(height/3)))));
  group.forEach(([key,text],i)=>{
    const start=floor(i*height/group.length);
    cells.push([key,text,[edge==='left'?x:x+width-span,y+start,span,floor((i+1)*height/group.length)-start],true]);
  });
  if(edge==='left')x+=span;
  width-=span;
 }
 const pos=w.clockAmPmPosition||'inline';
 if(hasPeriod(w)&&pos!=='free'&&width>=2){
  const style=styles.ampm||{};
  let a,h,top;
  if(pos==='inline'){
   h=Math.min(height,style.partHeight||height);
   const digits=w.seconds?8:5,simple=['digital','dots'].includes(w.style)&&!w.textTemplate&&!styles.value?.text;
   const size=Math.min(height,w.fontSize||height),separate=['hour','minute','separator','second'].some(key=>styles[key]);
   const natural=simple&&value&&!separate?inlineWidth(w,value,height):digits*size;
   const want=simple&&!styles.ampm&&value?TurtleRenderer.runWidth(period,w,TurtleRenderer.textFont(w),size):
     style.partWidth||Math.max(10,Math.min(h,style.fontSize||size)*2);
   a=Math.min(width-1,style.partWidth||Math.min(want,Math.max(9,floor(width*2/(digits+1)))));
   if(simple&&width>natural+a+1){
     const spare=width-natural-a-1;
     x+=w.align==='left'?0:w.align==='right'?spare:floor(spare/2);width-=spare;
   }
   top=floor((height-h)/2);
  }else{
   [a,h]=periodSize(w,width-1,height);
   top=pos.startsWith('top')?0:pos.startsWith('bottom')?height-h:floor((height-h)/2);
  }
  const left=pos.toLowerCase().endsWith('left');
  cells.push(['ampm',period,[left?x:x+width-a,y+top,a,h],false]);
  const shift=a+Number(width>a+1);if(left)x+=shift;
  width-=shift;
 }
 return {face:[x,y,width,height],cells};
}
function clock(canvas,w,p,config,weather,timestamp,timezone,paintText,content){
 const period=p.hour<12?'AM':'PM',meter=w._metrics;
 const paint=(target,value,rect,style,free=false)=>{
   const [x,y,a,h]=rect,key=style._section;
   if(style.visible===false||a<1||h<1)return;
   const selected=meter&&(meter.part?meter.part===key:!['date','weather','ampm'].includes(key));
   const measure=selected?meter:{};
   const s=surface(a,h);
   paintText(s,value,{...style,_metrics:measure});
   if(selected)measure.resolved=style._partText?TurtleRenderer.templateText(style,style._partText,p,weather,timestamp,timezone,value):value;
   w._cells?.push({part:key,rect:free?[w.x,w.y,a,h]:target===canvas?rect:[x+ox,y+oy,a,h],text:value,height:measure.height,free});
   target.getContext('2d').drawImage(s,x,y);
 };
 if(w._period){paint(canvas,period,[0,0,w.w,w.h],captionStyle(w,'ampm'),true);return;}
 const temp=w.clockShowWeather?content({...w,_metrics:null,type:'temperature',textTemplate:''},p,weather,timestamp,timezone):'';
 const date=w.clockShowDate?dateText(w.clockDateFormat||'%a %b %d',p,w):'';
 const seconds=w.seconds&&['stacked','diagonal','words'].includes(w.style)?String(p.second).padStart(2,'0'):'';
 const value=['digital','dots','ring'].includes(w.style)?content({...w,_metrics:null},p,weather,timestamp,timezone):'';
 const {face:[ox,oy,width,body],cells}=layout(w,date,temp,period,seconds,value);
 const inline=cells.some(([k])=>k==='ampm')&&(w.clockAmPmPosition||'inline')==='inline';
 const c=width===canvas.width&&body===canvas.height?canvas:surface(width,body),height=body,b=c.getContext('2d');
 const hour=w.hour24?p.hour:p.hour%12||12,hh=w.hour24||w.clockLeadingZero?String(hour).padStart(2,'0'):String(hour),minute=String(p.minute).padStart(2,'0');
 const row=(value,rect,key='value',extra={})=>{
   const style={...part(w,key),...extra};
   if(inline&&key==='value'&&['digital','dots'].includes(w.style))style.align='right';
   paint(c,value,rect,style);
 };
 if(w.style==='stacked'){row(hh,[0,0,width,Math.floor(body/2)],'hour');row(minute,[0,Math.floor(body/2),width,body-Math.floor(body/2)],'minute');}
 else if(w.style==='diagonal'){const pad=Math.max(1,Math.floor(Math.min(width,height)/20));row(hh,[pad,pad,Math.max(1,Math.floor(width*3/5)),Math.max(1,Math.floor(body*3/5))],'hour');row(minute,[Math.floor(width*2/5),Math.floor(body*2/5),Math.max(1,Math.floor(width*3/5)-pad),Math.max(1,Math.floor(body*3/5)-pad)],'minute');b.strokeStyle=w.dimColor||'#17283d';b.lineWidth=Math.max(1,Math.floor(Math.min(width,height)/64));b.beginPath();b.moveTo(Math.floor(width/8),body-1);b.lineTo(Math.floor(width*7/8),0);b.stroke();}
 else if(w.style==='words'){row(words(hour),[0,0,width,Math.floor(body/2)],'hour');row((p.minute<10?'OH ':'')+words(p.minute),[0,Math.floor(body/2),width,body-Math.floor(body/2)],'minute');}
 else if(w.style==='analog'){
   const cx=(c.width-1)/2,cy=(body-1)/2,r=Math.max(1,Math.min(cx,cy)-1);b.strokeStyle=w.dimColor;b.beginPath();b.arc(cx,cy,r,0,Math.PI*2);b.stroke();b.fillStyle=w.color;
   for(let i=0;i<12;i++)b.fillRect(Math.round(cx+Math.sin(i*Math.PI/6)*(r-1)),Math.round(cy-Math.cos(i*Math.PI/6)*(r-1)),1,1);
   const hands=[[p.hour%12+p.minute/60,r*.53,w.color],[p.minute/5+p.second/300,r*.8,w.color]];if(w.seconds)hands.push([p.second/5,r*.9,w.accent]);
   hands.forEach(([v,len,color])=>{b.strokeStyle=color;b.beginPath();b.moveTo(cx,cy);b.lineTo(Math.round(cx+Math.sin(v*Math.PI/6)*len),Math.round(cy-Math.cos(v*Math.PI/6)*len));b.stroke();});
 }else if(w.style==='flip'){
   const ts=content({...w,_metrics:null,textTemplate:''},p,weather,timestamp,timezone).split(':'),cw=Math.max(1,Math.floor((c.width-(ts.length-1)*2)/ts.length));
   ts.forEach((t,i)=>{w._cells?.push({part:['hour','minute','second'][i],rect:[ox+i*(cw+2),oy,cw,body],text:t});const card=surface(cw,body),cc=card.getContext('2d');cc.fillStyle=w.dimColor;cc.fillRect(0,0,cw,body);paintText(card,t,TurtleClockWidgets.part(w,['hour','minute','second'][i]));cc.fillStyle=w.background||config.background;cc.fillRect(0,Math.floor(body/2),cw,1);b.drawImage(card,i*(cw+2),0);});
}
 else if(w.style==='ring'){const cx=width/2,cy=body/2,radius=Math.max(1,Math.min(cx,cy)-1);for(let i=0;i<60;i++){const angle=i*Math.PI/30;b.fillStyle=i<=p.second?w.color:w.dimColor||'#17283d';b.fillRect(Math.floor(cx+Math.sin(angle)*radius),Math.floor(cy-Math.cos(angle)*radius),Math.floor(width/128)+1,Math.floor(body/64)+1); }digits([Math.floor(width/8),Math.floor(body/3),Math.floor(width*3/4),Math.max(1,Math.floor(body/3))]);}
 else digits([0,0,width,body]);
 function digits(rect){
  const draw=(value,box,key)=>row(value,box,key,w.style==='dots'&&!w.textStyles?.[key]?{font:'dots'}:{});
  if(w.textTemplate||!['hour','minute','separator','second'].some(key=>w.textStyles?.[key])){
   draw(value,rect,'value');return;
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
 if(c!==canvas)canvas.getContext('2d').drawImage(c,ox,oy);
 for(const [key,value,rect,side] of cells){
   const setting=captionStyle(w,key,side);
   if(inline&&key==='ampm'&&!w.textStyles?.ampm)setting.align='left';
   paint(canvas,value,rect,setting);
 }
}
const periodPositions={inline:'After the digits',topRight:'Top right',bottomRight:'Bottom right',right:'Middle right',
 topLeft:'Top left',bottomLeft:'Bottom left',left:'Middle left',free:'Anywhere on panel'};
const captionPositions={top:'Above time',bottom:'Below time',left:'Before time',right:'After time'};
const clockKeys=['clockShowAmPm','clockAmPmPosition','clockAmPmX','clockAmPmY','clockShowWeather','clockWeatherPosition','clockShowDate','clockDatePosition','clockDateFormat','clockLeadingZero'];
function dateHelp(el,input,parts,w){
 const button=el('button','tc-date-info','i'),note=el('div','tc-date-legend');
 button.type='button';button.title='Show date format codes and example';button.setAttribute('aria-label',button.title);
 button.setAttribute('aria-expanded','false');note.hidden=true;
 const preview=el('strong');
 const update=()=>preview.textContent=dateText(input.value||'%a %b %d',parts,w);
 input.addEventListener('input',update);update();note.append(preview);
 for(const line of ['%a short weekday · %A full weekday','%b short month · %B full month','%m month number · %d day','%Y four-digit year · %y two-digit year','%I 12-hour time · %H 24-hour time','%M minutes · %S seconds','%p AM or PM · %% percent sign']){
   note.append(el('div','',line));
 }
 button.onclick=()=>{note.hidden=!note.hidden;button.setAttribute('aria-expanded',String(!note.hidden));};
 const parent=input.parentElement;
 parent.classList.add('tc-date-input');parent.after(button,note);
}
window.TurtleClockWidgets={part,birthdays,paintBirthday,clock,dateText,hasPeriod,displayLayers,layout,periodSize,
  captionPositions,periodPositions,clockKeys,dateHelp};})();
