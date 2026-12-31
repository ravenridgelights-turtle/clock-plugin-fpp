(() => {
 'use strict';
 const titles={score:'SCORE!',touchdown:'TOUCHDOWN!',fieldGoal:'FIELD GOAL',extraPoint:'EXTRA POINT',safety:'SAFETY',goal:'GOAL!',run:'RUN SCORED',homeRun:'HOME RUN!',twoPointer:'BASKET!',threePointer:'THREE POINTS!',freeThrow:'FREE THROW',win:'WINNER!'},demos=new Map();
 function surface(w,h){const c=document.createElement('canvas');c.width=w;c.height=h;return c;}
 function preview(w,kind,team,league,elapsed){demos.set(w.id,{kind,team:team||{id:'',abbreviation:'TEAM',name:'Your team',color:w.accent},league:league||w.scoreboardLeague,sceneStart:elapsed,duration:kind==='win'?(w.celebrationWinSeconds||10):(w.celebrationSeconds||7)});}
 function event(w,scores,elapsed){if(scores._comparison)return scores._celebrations?.[w.id];const e=demos.get(w.id);if(e){if(elapsed>=e.sceneStart&&elapsed-e.sceneStart<e.duration)return e;demos.delete(w.id);}return scores._celebrations?.[w.id];}
 function layout(w,width,height,title,kind){
  const pad=Math.max(1,Math.floor(height/64)),inner=Math.max(1,width-2*pad),minimum=Math.min(Math.max(7,Math.floor(height*7/47)),Math.max(1,Math.floor((height-4*pad)/3)));
  if(height<18||width<18)return {captions:[{text:title,box:[0,0,width,height],scroll:kind==='touchdown'}],art:null,team:null,minimum};
  const font=window.TurtleRenderer.textFont({...w,font:w.celebrationFont||'pixel'}),wanted=w.celebrationFontSize||0,measure=t=>window.TurtleRenderer.plainMeasure(t,font,Math.min(wanted||minimum,Math.max(1,Math.floor(height/3))))[0],words=title.trim().split(/\s+/);let lines=[title];
  if(kind!=='touchdown'&&words.length>1&&measure(title)>inner){let best=Infinity,cut=1;for(let i=1;i<words.length;i++){const size=Math.max(measure(words.slice(0,i).join(' ')),measure(words.slice(i).join(' ')));if(size<best){best=size;cut=i;}}lines=[words.slice(0,cut).join(' '),words.slice(cut).join(' ')];}
  const header=Math.min(Math.max(1,Math.floor(height*2/5)),Math.max(Math.floor(height*28/100),(wanted||minimum)*lines.length+pad*(lines.length+1))),captions=[],available=Math.max(1,header-pad*(lines.length-1));
  lines.forEach((text,i)=>{const top=pad+Math.floor(available*i/lines.length)+pad*i,bottom=pad+Math.floor(available*(i+1)/lines.length)+pad*i,hh=Math.max(1,bottom-top);captions.push({text,box:[pad,top,inner,hh],scroll:kind==='touchdown'||window.TurtleRenderer.plainMeasure(text,font,Math.min(minimum,hh))[0]>inner});});
  const label=Math.min(Math.max(minimum,Math.floor(height*16/100)),Math.max(1,Math.floor(height/4))),team=[pad,height-pad-label,inner,label],top=pad+header+pad,bottom=team[1]-pad;
  return {captions,art:[pad,top,inner,Math.max(1,bottom-top)],team,minimum};
 }
 function paint(tile,w,e,age,helpers){
  const {paintText,geometry,logo,drawWidget}=helpers,g=geometry(w,tile.width,tile.height),full=w.celebrationArea==='full',x=full?0:g.side,y=0,width=Math.max(1,full?tile.width:tile.width-2*g.side),height=Math.max(1,full?tile.height:g.body),c=surface(width,height);let ink=c,d=c.getContext('2d');d.imageSmoothingEnabled=false;d.fillStyle='#081425';d.fillRect(0,0,width,height);
  const kind=e.kind,team=e.team,duration=e.duration||7,palette=w.celebrationPalette?.length?w.celebrationPalette:[team.color||'#ffcf4a','#ffffff','#42a5ff','#ff3b4e'],title=w.celebrationLabels?.[kind]||titles[kind]||'SCORE!',u=a=>Math.round(a*ink.width/128),v=a=>Math.round(a*ink.height/64);
  function line(coords,color='#ffffff',thick=1){d.strokeStyle=color;d.lineWidth=Math.max(1,v(thick));d.beginPath();coords.forEach(([a,b],i)=>i?d.lineTo(u(a),v(b)):d.moveTo(u(a),v(b)));d.stroke();}
  function ellipse(r,color){d.fillStyle=color;d.beginPath();d.ellipse((u(r[0])+u(r[2]))/2,(v(r[1])+v(r[3]))/2,Math.max(.5,(u(r[2])-u(r[0]))/2),Math.max(.5,(v(r[3])-v(r[1]))/2),0,0,Math.PI*2);d.fill();}
  function rect(r,color){d.fillStyle=color;d.fillRect(u(r[0]),v(r[1]),u(r[2])-u(r[0])+1,v(r[3])-v(r[1])+1);}
  function clear(box){d.fillStyle='#081425';d.fillRect(...box);}
  function text(value,box,scroll=false,zoom=1,minimum=1){const [left,top,ww,hh]=box,a=surface(Math.max(1,ww),Math.max(1,hh)),size=Math.min(hh,w.celebrationFontSize||(kind==='touchdown'||!scroll?hh:minimum));paintText(a,value,{...w,font:w.celebrationFont||'pixel',fontSize:size,color:w.celebrationColor||'#ffffff',align:'center',visible:true,_partText:'',textMotion:scroll?'scrollLeft':'none',motionSpeed:w.celebrationSpeed||20,motionGap:12,textDepth:0,textEffect:'none',textSizing:scroll?'height':'fit',_elapsed:age});const nw=Math.max(1,Math.round(a.width*zoom)),nh=Math.max(1,Math.round(a.height*zoom));d.drawImage(a,left+Math.floor((a.width-nw)/2),top+Math.floor((a.height-nh)/2),nw,nh);}
  const custom=w.celebrationCustom;
  if(w.celebrationStyle==='custom'&&custom?.widgets?.length){for(const source of custom.widgets){const item={...source,x:Math.round(source.x*width/custom.width),y:Math.round(source.y*height/custom.height),w:Math.max(1,Math.round(source.w*width/custom.width)),h:Math.max(1,Math.round(source.h*height/custom.height))};for(const key of ['text','textTemplate','label','station'])if(item[key])item[key]=item[key].replaceAll('{team}',team.abbreviation||'').replaceAll('{teamName}',team.name||'').replaceAll('{event}',title).replaceAll('{points}',team.score||'');if(item.celebrationTeamLogo){const symbol=surface(item.w,item.h);if(!logo(symbol.getContext('2d'),e.league,team.id,0,0,item.w,item.h))paintText(symbol,team.abbreviation||'',{...item,font:'pixel',fontSize:0,textSizing:'fit'});TurtleLayers.place(d,TurtleEffects.apply(TurtleLayers.apply(symbol,item,age),item,age,duration),item);}else drawWidget(d,item,width,height,age,duration);}tile.getContext('2d').drawImage(c,x,y);return;}
  const planned=layout(w,width,height,title,kind);
  for(let i=0;i<(['touchdown','win','homeRun'].includes(kind)?30:12);i++){const cx=(i*37+Math.floor(age*13)*(i%3+1))%128,cy=(i*19+Math.floor(age*(9+i%5)))%68-4;rect([cx,cy,cx+1+i%2,cy+1],palette[i%palette.length]);}
  const kick=['fieldGoal','extraPoint'].includes(kind),sport=e.league,graphic=Boolean(planned.art)&&age<duration*.58&&(kick||['mlb','nhl','nba'].includes(sport)||kind==='win');
  if(planned.art){
   const [ax,ay,aw,ah]=planned.art,art=surface(aw,ah);ink=art;d=art.getContext('2d');d.imageSmoothingEnabled=false;
   if(graphic){
    if(kick){rect([0,45,128,64],'#105c2e');for(let i=0;i<5;i++)line([[i*32,45],[i*32-24,64]],'#cbdecf');line([[91,8],[91,35],[119,35],[119,8]],'#ffdf50',2);line([[105,35],[105,50]],'#ffdf50',2);ellipse([17,27,25,35],palette[0]);line([[21,35],[21,47],[15,58]],palette[1],2);const k=Math.min(1,age/(duration*.4));line([[21,47],[28+k*9,53-k*15]],palette[1],2);line([[21,38],[31,42]],palette[1],2);const ball=Math.min(1,Math.max(0,(age/duration-.12)/.4)),bx=34+ball*73,by=48-75*ball+38*ball*ball;ellipse([bx-2,by-1,bx+2,by+1],'#bf7739');}
    else if(kind==='win'){rect([47,12,81,35],'#ffcf4a');ellipse([45,5,83,24],'#ffe468');line([[47,13],[36,13],[39,31],[53,35]],'#ffcf4a',3);line([[81,13],[92,13],[89,31],[75,35]],'#ffcf4a',3);rect([61,30,67,43],'#ffcf4a');rect([49,43,79,47],'#ffcf4a');}
    else if(sport==='nhl'){rect([0,31,128,64],'#dcecf5');line([[96,17],[121,23],[121,48],[96,45],[96,17]],'#fb334c',2);for(let i=0;i<4;i++)line([[97+i*6,19+i],[97+i*6,46+Math.floor(i/2)]],'#9aaab5');const t=Math.min(1,age/(duration*.48));ellipse([12+91*t,49-13*t,21+91*t,52-13*t],'#141923');}
    else if(sport==='mlb'){d.fillStyle='#a67645';d.beginPath();[[64,22],[107,49],[64,61],[21,49]].forEach(([a,b],i)=>i?d.lineTo(u(a),v(b)):d.moveTo(u(a),v(b)));d.fill();line([[64,24],[105,49],[64,60],[23,49],[64,24]]);const t=Math.min(1,age/(duration*.5)),bx=20+95*t,by=55-130*t+95*t*t;ellipse([bx-3,by-3,bx+3,by+3],'#ffffff');line([[12,58],[35,32]],'#d9a355',3);}
    else if(sport==='nba'){line([[101,4],[101,24]],'#dcecf5',2);line([[90,25],[115,25]],'#ff7033',2);line([[91,27],[98,43],[108,43],[115,27]],'#dcecf5');const t=Math.min(1,age/(duration*.5)),bx=15+88*t,by=49-111*t+90*t*t;ellipse([bx-5,by-5,bx+5,by+5],'#f28a2e');line([[bx-5,by],[bx+5,by]],'#723d20');}
   }else{const size=Math.max(1,Math.min(aw,ah));logo(d,e.league,team.id,Math.floor((aw-size)/2),Math.floor((ah-size)/2),size,size);}
   ink=c;d=c.getContext('2d');d.drawImage(art,ax,ay);clear(planned.team);text(team.abbreviation||'',planned.team);
  }
  for(const caption of planned.captions){clear(caption.box);const zoom=kick&&!graphic?Math.min(1,.25+Math.max(0,age-duration*.58)*1.5):1;text(caption.text,caption.box,caption.scroll,zoom,planned.minimum);}
  if(height>=18){d.fillStyle='#539bbd';d.fillRect(0,height-1,Math.max(0,Math.floor(width*(1-age/duration))),1);}
  tile.getContext('2d').drawImage(c,x,y);
 }
 function currentDemos(config,elapsed){
  const result={};
  for(const w of config.widgets){
   const e=demos.get(w.id);
   if(w.type==='scoreboard'&&e&&elapsed>=e.sceneStart&&elapsed-e.sceneStart<e.duration)
    result[w.id]={kind:e.kind,sceneStart:e.sceneStart};
  }
  return result;
 }
 window.TurtleCelebrations={titles,preview,event,paint,layout,demos:currentDemos,active:()=>demos.size>0,clear:()=>demos.clear()};
})();
