const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
(async()=>{
 const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),args:['--no-sandbox']}),context=await browser.newContext({viewport:{width:1560,height:1080}}),page=await context.newPage(),errors=[];
 page.on('pageerror',e=>errors.push(e.message));page.on('dialog',d=>d.accept());
 const api='http://127.0.0.1:9801/plugin.php?plugin=clock-plugin-fpp&page=clock-api.php&nopage=1';
 async function call(action,extra={}){const r=await context.request.post(api,{data:{action,...extra}}),v=await r.json();assert.equal(v.ok,true,v.error);return v.data;}
 async function ready(){await page.waitForFunction(()=>document.getElementById('tc-dimensions').textContent.includes('128 × 64'));await page.locator('#tc-preview-wrap').scrollIntoViewIfNeeded();await page.evaluate(()=>TurtleRenderer.load());}
 const cases=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',`import sys,json,io,base64
sys.path.insert(0,'tests')
from test_sports import game
from clock.config import default_config,validate,widget
from clock.render import render
from clock.scoreboard import geometry
from clock.celebrations import layout,TITLES
out=[];g=game();timestamp=1797292817
for width,height in ((128,64),(384,192)):
 for kind,title in TITLES.items():
  for age in (.5,6.7):
   w=widget('scoreboard',0,0,width,height,id='board',scoreboardGame=g['id'],font='pixel',color='#ffffff',celebrationFont='pixel',celebrationFontSize=0)
   c=validate(dict(default_config(),width=width,height=height,enabled=False,model='LED Panels',brightness=100,timezone='UTC',widgets=[w]));w=c['widgets'][0]
   league={'goal':'nhl','run':'mlb','homeRun':'mlb','twoPointer':'nba','threePointer':'nba','freeThrow':'nba'}.get(kind,'nfl');w['scoreboardLeague']=league
   e=dict(kind=kind,team=g['away'],league=league,sceneStart=0,duration=10 if kind=='win' else 7);scores={league:[g],'_celebrations':{'board':e}}
   image=render(c,timestamp,scores=scores,animation_time=age);stream=io.BytesIO();image.save(stream,format='PNG');geom=geometry(w,width,height);plan=layout(w,width-2*geom['side'],geom['body'],title,kind)
   out.append(dict(name=kind,config=c,scores=scores,event=e,age=age,plan=plan,side=geom['side'],timestamp=timestamp,png=base64.b64encode(stream.getvalue()).decode()))
print(json.dumps(out))`],{encoding:'utf8',maxBuffer:8*1024*1024}));
 try{
  const initial=structuredClone(cases[0].config);initial.width=128;initial.height=64;initial.widgets[0].w=128;initial.widgets[0].h=64;initial.widgets[0].scoreboardGame='fixture_nfl';initial.scenes[0].widgets=initial.widgets;
  await call('stop');await call('save',{config:initial});await call('sports',{league:'nfl',config:initial});await page.addInitScript(()=>localStorage.setItem('tc-stacked','true'));
    await page.goto('http://127.0.0.1:9801/plugin.php?plugin=clock-plugin-fpp&page=editor.php');await ready();
  const samples=structuredClone(initial);
  const board=samples.widgets[0];
  Object.assign(board,{scoreboardInfo:'auto',scoreboardLayout:'adaptive',scoreboardLeague:'nfl',scoreboardDetails:true,scoreboardReplay:true});
  samples.scenes[0].widgets=samples.widgets;
  for(const state of ['fieldGoal','kickoff','kickReturn','rush','pass','puntReturn','penalty','playPenalty','interception','touchdown','timeout','gameWeather','half']){
    const data=await call('preview',{samplesOnly:true,config:samples,timestamp:1797188400,sampleSports:{state}});
    const tracks=await page.evaluate(({c,sports})=>{
      const canvas=document.createElement('canvas');
      const duration=sports._replays?.[c.widgets[0].id]?.duration||6;
      return [1,2.9,5,duration+0.1].map(elapsed=>{
        TurtleRenderer.draw(canvas,c,1797188400000,{},'UTC',sports,elapsed);
        const {data}=canvas.getContext('2d').getImageData(0,0,128,64),ball=[];
        for(let i=0;i<data.length;i+=4)if(data[i]===255&&data[i+1]===124&&data[i+2]===44)ball.push(i/4%128);
        return ball.length?Math.min(...ball):-1;
      });
    },{c:samples,sports:data.sports});
    if(['half','timeout','gameWeather'].includes(state))assert.deepEqual(tracks,[-1,-1,-1,-1]);
    else{
      assert(tracks.slice(0,3).every(x=>x>=0),state+' field visible '+tracks);
      assert.equal(tracks[3],-1);
      if(['kickReturn','puntReturn'].includes(state))assert(tracks[0]<tracks[1]&&tracks[1]>tracks[2]);
      if(state==='interception')assert(tracks[2]>tracks[0]);
      if(state==='penalty')assert(tracks[0]>tracks[2]);
    }
  }
  const timing=await page.evaluate(c=>{
    const w=c.widgets[0],canvas=document.createElement('canvas');
    w.scoreboardOutdoor=true;
    const g={id:w.scoreboardGame,state:'in',date:'2026-12-30',period:4,clock:'8:59',detail:'Q4',
      away:{id:'1',abbreviation:'PSU',score:'17'},home:{id:'5',abbreviation:'UK',score:'20'},info:{city:'Nashville',down:'1ST & 10'}};
    const weather={id:g.id,date:g.date,state:'in',info:{weatherSource:'city',tempF:40,weather:'CLEAR'}};
    const scores={nfl:[g],_venue:{[w.id]:weather}};
    return [1,7,8,9].map(age=>{
      TurtleRenderer.draw(canvas,c,1797188400000,{},'UTC',scores,age,10);
      return Array.from(canvas.getContext('2d').getImageData(0,48,1,1).data).slice(0,3);
    });
  },samples);
  assert.deepEqual(timing,[[28,44,66],[16,45,64],[16,45,64],[16,45,64]]);
  const waiting=await page.evaluate(()=>{
    const w={scoreboardLeague:'ncaaf',scoreboardTeam:'59',scoreboardCard:'club',scoreboardOfflineText:'TRY LATER'};
    const team={name:'Georgia Tech',record:'7-5',recordAt:1797699600};
    const g={id:'later',state:'pre',date:'2026-12-22T01:00:00Z',home:{id:'59'},away:{id:'5'}};
    const scores={ncaaf:[{...g,id:'old',withdrawn:true,date:'2026-12-19T12:00:00Z'},g]};
    return [TurtleRenderer.teamRows(w,team,'UTC'),TurtleRenderer.teamRows(w,{...team,scheduleUnavailable:true},'UTC'),
            TurtleRenderer.scoreboardGame(w,scores).id,TurtleRenderer.scoreboardGame({...w,scoreboardGame:'old'},scores).id];
  });
  assert.deepEqual(waiting,[['7-5  12/19/26','Schedule not announced'],['7-5  12/19/26','TRY LATER'],'later','old']);
  const special=await page.evaluate(cfg=>{
    const w={...cfg.widgets[0],scoreboardLayout:'adaptive'},game={state:'in',detail:'Q3',away:{id:'1',abbreviation:'ATL',lines:[7,null,0]},home:{id:'2',abbreviation:'CLE',lines:[7,null,0]},info:{possession:'1',awayTimeouts:2,homeTimeouts:0,down:'3rd & 6',yard:'CLE 35'}};
    return [TurtleRenderer.scoreFooter(w,game,0,'KICKOFF'),TurtleRenderer.scoreFooter({...w,scoreboardInfo:'periods'},game,0,'KICKOFF').meta,TurtleRenderer.scoreLabelPlan('Schedule not announced',w,'status',124,7,'',5).text];
  },initial);
  assert.deepEqual(special,[{start:'ATL BALL',matchup:'TO 2 - 0',meta:'3rd & 6 CLE 35'},'Q1 7-7 Q3 0-0','Schedule not announced']);
  const venues=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',
    "import sys,json;sys.path.insert(0,'tests');from test_venue_time import cases;print(json.dumps(list(cases())))"],{encoding:'utf8'}));
  const times=await page.evaluate(rows=>rows.map(([w,g,t])=>TurtleRenderer.scoreFooter(w,g,t*1000,'03/08 7:30A')),venues);
  assert.deepEqual(times,venues.map(v=>v[3]),'venue time, DST, feed weather and missing data must match native output');
  const rows=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',
    "import sys,json;sys.path.insert(0,'tests');from test_sports_rows import cases,row;print(json.dumps([[w,g,t,row(w,g,t)] for w,g,t in cases()]))"],{encoding:'utf8'}));
  const rendered=await page.evaluate(samples=>samples.map(([w,g,t])=>TurtleRenderer.scoreFooter(w,g,t*1000,'KICKOFF').meta),rows);
  assert.deepEqual(rendered,rows.map(r=>r[3]),'live, scheduled and final rows must match the panel in every league');
  for(const row of cases){
   const result=await page.evaluate(async row=>{
    await TurtleRenderer.loadFonts(row.config);TurtleCelebrations.clear();const c=document.createElement('canvas');TurtleRenderer.draw(c,row.config,row.timestamp*1000,{},'UTC',row.scores,row.age,15);
    const image=await new Promise((resolve,reject)=>{const i=new Image();i.onload=()=>resolve(i);i.onerror=reject;i.src='data:image/png;base64,'+row.png;}),native=document.createElement('canvas');native.width=c.width;native.height=c.height;native.getContext('2d').drawImage(image,0,0);
    const a=c.getContext('2d').getImageData(0,0,c.width,c.height).data,b=native.getContext('2d').getImageData(0,0,c.width,c.height).data;let bad=0,total=0;
    for(const {box} of row.plan.captions){const [x,y,w,h]=box;for(let yy=y;yy<y+h;yy++)for(let xx=x;xx<x+w;xx++){const i=(yy*c.width+xx+row.side)*4;total++;if(a[i]!==b[i]||a[i+1]!==b[i+1]||a[i+2]!==b[i+2])bad++;}}
    const labels=[],tile=document.createElement('canvas');tile.width=c.width;tile.height=c.height;TurtleCelebrations.paint(tile,row.config.widgets[0],row.event,row.age,{paintText:(c,text,style)=>labels.push({text,height:c.height,fontSize:style.fontSize}),geometry:TurtleRenderer.scoreboardGeometry,logo:()=>false,drawWidget:()=>{}});
    const plan=TurtleCelebrations.layout(row.config.widgets[0],c.width-2*row.side,TurtleRenderer.scoreboardGeometry(row.config.widgets[0],c.width,c.height).body,TurtleCelebrations.titles[row.name],row.name);
    return {bad,total,labels,plan};
   },row);
   assert.deepEqual(result.plan,row.plan,row.name+' layout parity');assert.equal(result.bad,0,row.name+' caption pixels must match panel output at '+row.age+'s');const labels=result.labels.filter(v=>v.text!==row.event.team.abbreviation);assert.equal(labels.map(v=>v.text).join(' '),row.plan.captions.map(v=>v.text).join(' '),row.name+' must paint its title once');assert(result.labels.every(v=>v.fontSize<=v.height));
  }
  await page.locator('#tc-layers [data-sort-id="board"] .tc-layer-select').click();
  await page.evaluate(()=>{const draw=TurtleRenderer.draw;TurtleRenderer.draw=(canvas,config,...args)=>{window.scoreboardTestConfig=structuredClone(config);return draw(canvas,config,...args);};});
  await page.locator('[data-prop="scoreboardDetails"]').uncheck();await page.waitForFunction(()=>window.scoreboardTestConfig?.widgets[0].scoreboardDetails===false);assert.equal(await page.evaluate(()=>TurtleRenderer.scoreboardGeometry(scoreboardTestConfig.widgets[0],128,64).body),64);
  await page.locator('[data-prop="scoreboardDetails"]').check();await page.waitForFunction(()=>window.scoreboardTestConfig?.widgets[0].scoreboardDetails===true);assert(await page.evaluate(()=>TurtleRenderer.scoreboardGeometry(scoreboardTestConfig.widgets[0],128,64).body)<64);
  await page.locator('[data-prop="scoreboardLayout"]').selectOption('adaptive');
  await page.locator('[data-prop="scoreboardInfo"]').selectOption('rotate');
  await page.locator('[data-prop="scoreboardPageSeconds"]').fill('6');
  await page.getByLabel('Add information row',{exact:true}).selectOption('message');
  await page.getByRole('button',{name:'Move up Custom message',exact:true}).click();
  await page.locator('[data-prop="scoreboardMessage"]').fill('{awayTeam} vs {homeTeam}');
  await page.waitForFunction(()=>window.scoreboardTestConfig?.widgets[0].scoreboardMessage==='{awayTeam} vs {homeTeam}');
  const rotated=await page.evaluate(()=>window.scoreboardTestConfig.widgets[0]);
  assert.equal(rotated.scoreboardPageSeconds,6);
  assert.deepEqual(rotated.scoreboardPages.in.slice(-2),['message','assists']);
  await page.getByLabel('Edit rows for',{exact:true}).selectOption('post');
  await page.getByRole('button',{name:'Remove Attendance',exact:true}).click();
  assert.equal(await page.getByRole('button',{name:'Remove Attendance',exact:true}).count(),0);
  const lower={...initial.widgets[0],id:'lower',name:'Lower scoreboard'},upper={...initial.widgets[0],id:'upper',name:'Upper scoreboard',scoreboardDetails:false};initial.widgets=[lower,upper];initial.scenes[0].widgets=initial.widgets;await call('save',{config:initial});await page.reload();await ready();await page.locator('#tc-layers [data-sort-id="upper"] .tc-layer-select').click();await page.locator('[data-scoreboard-overlap]').waitFor();await page.getByRole('button',{name:'Select overlapping scoreboard'}).click();assert.equal(await page.locator('[data-prop="name"]').inputValue(),'Lower scoreboard');await page.getByRole('button',{name:'Delete',exact:true}).click();await page.locator('#tc-layers [data-sort-id="upper"] .tc-layer-select').click();assert.equal(await page.locator('[data-scoreboard-overlap]').count(),0);assert.equal(await page.locator('[data-prop="scoreboardDetails"]').isChecked(),false);
  assert.deepEqual(errors,[]);console.log('PASS scoreboard visuals: every sport and win caption, both phases and panel sizes, exact browser/panel caption parity, footer toggles and overlapping-scoreboard guidance');
 }finally{await call('stop').catch(()=>{});await browser.close();}
})().catch(e=>{console.error(e);process.exit(1);});
