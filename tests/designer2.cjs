const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {execFileSync}=require('node:child_process');
(async()=>{
 const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),args:['--no-sandbox']}),context=await browser.newContext({viewport:{width:1560,height:1080}}),page=await context.newPage(),errors=[];
 page.on('pageerror',e=>errors.push(e.message));page.on('dialog',d=>d.accept());
 const api='http://127.0.0.1:9801/plugin.php?plugin=clock-plugin-fpp&page=clock-api.php&nopage=1';
 async function call(action,extra={}){const r=await context.request.post(api,{data:{action,...extra}}),v=await r.json();assert.equal(v.ok,true,v.error);return v.data;}
 const fixture=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',`import json
from clock.config import default_config,validate,widget
print(json.dumps(validate(dict(default_config(),enabled=False,model='LED Panels',brightness=100,timezone='UTC',animationFPS=20,widgets=[widget('clock',0,0,64,64,id='clockface',style='diagonal',clockShowDate=True),widget('shape',68,2,28,28,id='shape',shape='star',color='#ff00ff'),widget('text',64,32,64,32,id='train',text='MERRY',textMotion='trainToward',textDepth=2)]))))`],{encoding:'utf8'}));
 async function ready(){await page.waitForFunction(()=>document.getElementById('tc-dimensions').textContent.includes('128 × 64'));await page.locator('#tc-preview-wrap').scrollIntoViewIfNeeded();await page.waitForFunction(()=>window.TurtleRenderer&&window.TurtleCelebrations);}
 async function save(){const response=page.waitForResponse(r=>r.url().includes('clock-api.php')&&r.request().method()==='POST'&&r.request().postDataJSON()?.action==='save');await page.locator('#tc-save').click();const v=await(await response).json();assert.equal(v.ok,true,v.error);}
 try{
  await context.request.post('http://127.0.0.1:9800/fixture/fpp',{data:{status:{status:0,status_name:'idle',current_sequence:''}}});await call('save',{config:fixture});await page.addInitScript(()=>localStorage.setItem('tc-stacked','true'));
    await page.goto('http://127.0.0.1:9801/plugin.php?plugin=clock-plugin-fpp&page=editor.php');await ready();
  await page.locator('#tc-add-widgets').evaluate(el=>el.open=true);
  await page.locator('#tc-layers [data-sort-id="clockface"] .tc-layer-select').click();
  const browserFonts=page.locator('.tc-font-browser').first();
  await browserFonts.locator('summary').click();
  await browserFonts.locator('input').fill('compact');
  await browserFonts.locator('canvas').waitFor();
  assert.equal(await browserFonts.locator('select').inputValue(),'compact');
  assert.ok(await browserFonts.locator('canvas').evaluate(c=>c.getContext('2d').getImageData(0,0,c.width,c.height).data.some((v,i)=>!(i%4)&&v>150)));
  await browserFonts.locator('button').first().click();
  assert.equal(await browserFonts.locator('button').first().getAttribute('aria-pressed'),'true');
  await browserFonts.locator('button').last().click();
  assert.equal(await page.locator('[data-prop="font"]').first().inputValue(),'compact');
  assert.equal(await page.locator('[data-prop="style"]').inputValue(),'diagonal');await page.locator('[data-prop="font"]').first().selectOption('sans');await page.locator('[data-prop="fontStyle"]').first().selectOption('italic');await save();assert.equal((await call('get')).config.widgets[0].font,'sansItalic');
  await page.route(/page=font\.php&font=monoItalic&/,route=>route.fulfill({status:503,body:'unavailable'}),{times:1});
  const familySelect=page.locator('[data-prop="font"]').first();
  await page.locator('#tc-preview-wrap').scrollIntoViewIfNeeded();
  await familySelect.selectOption('mono');
  await page.locator('#tc-font-retry').waitFor();
  await page.locator('#tc-font-retry').click();
  await page.waitForFunction(()=>[...document.fonts].some(f=>f.family==='TC-monoItalic'&&f.status==='loaded'));
  await page.locator('#tc-font-retry').waitFor({state:'hidden'});
  await familySelect.selectOption('sans');
  const glyphs=await page.evaluate(async()=>{
    await TurtleRenderer.loadFonts({widgets:[{font:'serif'}]});
    return ['Café','Test ج','A'+String.fromCodePoint(0x10ffff)].map(t=>TurtleRenderer.safeText(t,'@serifCrisp'));
  });
  assert.deepEqual(glyphs,[['Café','@serifCrisp'],['Test ج','@sansCrisp'],['A?','@serifCrisp']]);
  assert.ok(await page.evaluate(()=>performance.getEntriesByType('resource').some(r=>r.name.includes('font=serif&rev=')&&!r.name.endsWith('rev='))));
  await page.locator('[data-prop="textMetrics"]').selectOption('natural');
  await page.locator('[data-prop="effectFit"]').selectOption('clip');await save();
  const typography=(await call('get')).config.widgets[0];
  assert.equal(typography.textMetrics,'natural');assert.equal(typography.effectFit,'clip');
  await page.locator('#tc-layers [data-sort-id="train"] .tc-layer-select').click();
  await page.getByText('Text layout and wrapping',{exact:true}).first().click();
  await page.locator('[data-prop="letterSpacing"]').first().fill('1');
  await page.locator('[data-prop="wordSpacing"]').first().fill('3');
  await page.locator('[data-prop="textWidth"]').first().fill('105');
  await save();
  const savedType=(await call('get')).config.widgets.find(w=>w.id==='train');
  assert.deepEqual([savedType.letterSpacing,savedType.wordSpacing,savedType.textWidth],[1,3,105]);
  await page.locator('[data-prop="textMotion"]').selectOption('path');
  await page.getByRole('button',{name:'Enter from left and hold at center'}).click();
  assert.equal(await page.locator('[data-prop="pictureMotion"]').inputValue(),'vector');
  assert.equal(await page.locator('[data-prop="travelRepeat"]').inputValue(),'once');
  await save();
  const path=(await call('get')).config.widgets.find(w=>w.id==='train');
  assert.equal(path.artX,-64);
  await page.locator('[data-prop="textMotion"]').selectOption('trainToward');await save();
  const heights=await page.evaluate(()=>{
    const item={id:'radio',type:'ticker',font:'pixel',color:'#ffffff',dimColor:'#000000',x:0,y:0,w:128,h:16,text:'Radio',speed:12,direction:'left',textEffect:'outline',outlineSize:2};
    const measured=[];
    for(const effectFit of ['inside','clip']){
      const metrics={id:item.id};
      TurtleRenderer.draw(document.createElement('canvas'),{width:128,height:16,brightness:100,background:'#000000',widgets:[{...item,effectFit}]},Date.now(),{},'UTC',{},1,15,metrics);
      measured.push([metrics.height,metrics.insets]);
    }
    return measured;
  });
  assert.deepEqual(heights,[[12,4],[16,0]]);
  const parityCases=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',`import json
from clock.config import default_config,validate,widget
cases=[]
cases.append(('lines',validate(dict(default_config(),brightness=100,timezone='UTC',widgets=[widget('text',0,0,128,64,text='Time {hour}:{minute}'+chr(10)+'Hello world',textMetrics='natural',textPadding=3,textOffsetX=2,verticalAlign='top',wrapText=True,lineGap=2,maxFont=11)]))))
for face in ('digital','flip','stacked','dots','ring'):
 cases.append(('sections '+face,validate(dict(default_config(),brightness=100,timezone='UTC',widgets=[widget('clock',0,0,128,64,style=face,clockShowDate=True,clockShowAmPm=True,seconds=True,textStyles={'hour':dict(color='#74ffa3',text='{VALUE}'),'separator':dict(text='.'),'date':dict(text='{month2}/{day2}')})]))))
for width,height in ((64,32),(128,64)):
 for i,position in enumerate(('inline','topRight','bottomRight','right','topLeft','bottomLeft','left','free')):
  face=widget('clock',2,4,width-4,height//2-1,clockShowAmPm=True,clockAmPmPosition=position,clockAmPmX=width-17,clockAmPmY=height-10,
              clockShowDate=bool(i%2),clockDatePosition='top',clockDateFormat='%b %d %%',clockShowWeather=bool(i%2),clockWeatherPosition='left',
              textStyles={'ampm':dict(font='pixel',color='#55ff88',partWidth=14,partHeight=8)},font='pixel',textEffect='both')
  cases.append(('period '+position+' '+str(width),validate(dict(default_config(),width=width,height=height,brightness=100,timezone='UTC',widgets=[face]))))
cases.append(('band',validate(dict(default_config(),brightness=100,timezone='UTC',widgets=[widget('tune',0,0,128,64,tuneLayout='stacked',textStyles={'band':dict(text='{BAND}',color='#3456fa')})]))))
cases.append(('parts',validate(dict(default_config(),brightness=100,timezone='UTC',widgets=[widget('clock',0,0,128,64,style='flip',clockLeadingZero=True,seconds=True,textStyles={'hour':dict(font='pixel',text='MM',color='#ff0000'),'second':dict(visible=False)})]))))
for kind in ('text','ticker'):
 cases.append(('natural '+kind,validate(dict(default_config(),brightness=100,timezone='UTC',widgets=[widget(kind,0,0,128,24,font='pixel8x12',text='Hi 89 gyp!',textMetrics='natural',effectFit='clip',textEffect='both',outlineSize=2)]))))
for kind in ('text','ticker'):
 cases.append(('spacing '+kind,validate(dict(default_config(),brightness=100,timezone='UTC',widgets=[widget(kind,0,0,128,24,font='pixel',text='JOSÉ  89.3',textMetrics='natural',integerScale=True,letterSpacing=2,wordSpacing=3,textWidth=115)]))))
cases.append(('small bitmap',validate(dict(default_config(),brightness=100,timezone='UTC',widgets=[widget('text',0,0,64,8,font='pixel24x32',text='THANK YOU',textMetrics='natural',integerScale=True)]))))
for shape in ['cross','open']:
 cases.append(('edge '+shape,validate(dict(default_config(),brightness=100,timezone='UTC',widgets=[widget('tune',0,0,128,64,tuneLayout='stacked',label='B8OO',textStyles={'label':dict(font='pixel',fontSize=14,textEffect='both',shadowX=-3,shadowY=1,outlineShape=shape,outlineColor='#328fdd',outlineSize=3,shadowColor='#00aa55')})]))))
for kind,settings in [
 ('weekdays',dict(weekStart=6,weekDirection='row',weekGap=2,weekdayShortNames='Mo|Tu|We|Th|Fr|Sa|Su')),
 ('date',dict(monthNames='|||||||||||Winter',textTemplate='{weekdayShort} {monthName} {day2}')),
 ('text',dict(text='{hour24}.{minute}.{second} {location} {temp}',locationLabel='HOME',weatherFallback='N/A')),
 ('birthday',dict(birthdayFormat='{name} {age} in {days}')),
 ('tune',dict(tuneLayout='inline',textTemplate='{band} {station} {hour24}')),
 ('countdown',dict(countdownStyle='card',format='hms',hmsCaption='TIME LEFT',target='2026-12-16T00:00:00Z',timeSeparator='.',countdownIconMode='none')),
 ('countdown',dict(countdownStyle='badge',format='days',manyDays='NIGHTS',target='2026-12-25T00:00:00Z',countdownIconMode='none')),
 ('clock',dict(style='digital',clockShowDate=True,clockDateFormat='%a %B %d',monthNames='|||||||||||Winter',timeSeparator='.'))]:
 cases.append(('labels '+kind,validate(dict(default_config(),brightness=100,timezone='UTC',birthdays=[dict(id='a',name='ALEX',year=2000,date='12-15')],widgets=[widget(kind,0,0,128,64,**settings)]))))
for mode,flow in [('downRight','block'),('vector','words'),('wiggle','vertical'),('zoomIn','block'),('tileLeft','block')]:
 cases.append(('text path '+mode,validate(dict(default_config(),brightness=100,timezone='UTC',widgets=[widget('text',0,0,128,64,text='GO TEAM' if flow!='vertical' else 'HI',textMotion='path',textFlow=flow,pictureMotion=mode,artWidth=56,artHeight=32,travelSeconds=2.5,travelTiming='duration',artGap=4)]))))
for axis in ('layerFlipX','layerFlipY'):
 cases.append(('mirror '+axis,validate(dict(default_config(),brightness=100,timezone='UTC',widgets=[widget('text',0,0,128,32,text='F P P',font='pixel', **{axis:True})]))))
for kind in ('scoreboard','video','image','temperature','icon'):
 for mode in ('text','hide'):
  cases.append(('unavailable '+kind+mode,validate(dict(default_config(),brightness=100,timezone='UTC',widgets=[widget(kind,0,0,128,32,unavailable=mode,scoreboardGame='fixture-unavailable',background='#332211',fallbackText='OFFLINE',font='pixel')]))))
for face in ('compact','pixel','bold','pixel8x8','miniSeven'):
 cases.append(('panel symbols '+face,validate(dict(default_config(),brightness=100,timezone='UTC',widgets=[widget('text',0,0,128,32,text='~52 @ #7 | 3=3',font=face,textSizing='native')]))))
for face in ('seven','sevenSolid','miniSeven','dots'):
 for size in (7,9,12,18):
  cases.append(('compact '+face+str(size),validate(dict(default_config(),brightness=100,timezone='UTC',widgets=[widget('text',0,0,128,32,text='08:21',font=face,fontSize=size,textSizing='height',textMetrics='natural')]))))
for label in ('88','A LONG AUTOMATIC SCROLL'):
 cases.append(('overflow '+label,validate(dict(default_config(),brightness=100,timezone='UTC',widgets=[widget('text',0,0,128,32,text=label,textMotion='scrollOverflow',font='pixel',fontSize=14,textOpacity=60,color='#ffffff')]))))
for motion in ('trainToward','trainAway','approach','recede'):
 cases.append((motion,validate(dict(default_config(),brightness=100,timezone='UTC',widgets=[widget('text',0,0,128,64,text='MERRY CHRISTMAS',textMotion=motion,textDepth=2,motionAmount=6)]))))
for face in ('stacked','diagonal','words','dots','ring'):
 cases.append((face,validate(dict(default_config(),brightness=100,timezone='UTC',widgets=[widget('clock',0,0,128,64,style=face,clockShowDate=True)]))))
for ease in ['linear','smooth','in','out','hold']:
 keys=[dict(at=0,x=-18,scale=55,tint='#ffffff'),dict(at=60,y=12,scale=85,rotate=35,opacity=72,tint='#33e1a4',ease=ease),dict(at=100)]
 cases.append(('keyframes '+ease,validate(dict(default_config(),brightness=100,timezone='UTC',widgets=[widget('text',0,0,128,64,text='GO',fontSize=22,font='pixel',color='#ffffff',layerKeys=keys,layerAnimate=True,layerSeconds=5,startDelay=.25)]))))
for align in ('top','bottom'):
 cases.append(('clock fit '+align,validate(dict(default_config(),brightness=100,timezone='UTC',widgets=[widget('clock',0,0,64,32,style='digital',hour24=False,seconds=False,font='pixel',textMetrics='natural',verticalAlign=align,timeSeparator='.')]))))
from clock.render import ticker_layout
for direction in ('left','right'):
 text='AV'*420
 pieces,total,_=ticker_layout(text,'@compact',64,64)
 offset=pieces[4][1]-63
 cases.append(('bitmap join '+direction,validate(dict(default_config(),brightness=100,timezone='UTC',widgets=[widget('ticker',0,0,128,64,direction=direction,text=text,font='compact',textMetrics='natural',speed=1,gap=12)])),offset if direction=='left' else total+12-offset))
 cases.append(('long ticker '+direction,validate(dict(default_config(),brightness=100,timezone='UTC',widgets=[widget('ticker',0,0,128,16,direction=direction,text='TUNE TO 89.3 FM '*300,font='pixel',textMetrics='natural',speed=40)]))))
cases.append(('shape-color',validate(dict(default_config(),brightness=100,timezone='UTC',background='#223344',widgets=[widget('shape',0,0,128,64,shape='star',color='#ffffff',colorPalette=['#ff0044','#42a5ff'],paletteMode='horizontal',layerHue=45)]))))
print(json.dumps(cases))`],{encoding:'utf8'}));
  for(const [name,c,time] of parityCases){const timestamp=1797292817,elapsed=time??1.25,native=await call('preview',{config:c,timestamp,sceneTime:elapsed,finite:time==null});const mismatch=await page.evaluate(async({c,timestamp,elapsed,png})=>{await TurtleRenderer.loadFonts(c);const image=await new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);im.onerror=reject;im.src='data:image/png;base64,'+png;}),expected=document.createElement('canvas');expected.width=c.width;expected.height=c.height;expected.getContext('2d').drawImage(image,0,0);const actual=document.createElement('canvas');TurtleRenderer.draw(actual,c,timestamp*1000,{},'UTC',{},elapsed,elapsed>15?null:15);const a=actual.getContext('2d').getImageData(0,0,c.width,c.height).data,b=expected.getContext('2d').getImageData(0,0,c.width,c.height).data;let bad=0,ink=0;for(let i=0;i<a.length;i+=4){if(a[i]+a[i+1]+a[i+2]>0)ink++;if(Math.abs(a[i]-b[i])>3||Math.abs(a[i+1]-b[i+1])>3||Math.abs(a[i+2]-b[i+2])>3)bad++;}return {bad,ink};},{c,timestamp,elapsed,png:native.png});if(name.startsWith('unavailable ')&&name.endsWith('hide'))assert.deepEqual(mismatch,{ink:0,bad:0},name);else assert(mismatch.ink>20,name+' should draw visible content');assert(mismatch.bad<=c.width*c.height*.04,name+' preview/output mismatch: '+JSON.stringify(mismatch));}
  const joined=await page.evaluate(async base=>{
    const canvas=document.createElement('canvas'),report=[];
    for(const font of ['sansItalic','serifItalic']){
      const text='AV'.repeat(800),w={...base.widgets[0],font,fontRendering:'smooth',text};
      const config={...base,widgets:[w]},metrics={id:w.id};
      await TurtleRenderer.loadFonts(config);
      TurtleRenderer.draw(canvas,config,Date.now(),{},'UTC',{},0,null,metrics);
      const b=canvas.getContext('2d');
      let size=metrics.height;
      for(let n=0;n<3;n++){
        b.font=size+'px "TC-'+font+'"';
        const m=b.measureText('HÅÉÁgjpqy_f|0'),span=Math.ceil(m.actualBoundingBoxAscent)+Math.ceil(m.actualBoundingBoxDescent);
        if(span<=metrics.height)break;
        size=Math.max(1,Math.min(size-1,Math.floor(size*metrics.height/span)));
      }
      const m=b.measureText(text);
      const width=Math.ceil(Math.max(m.width,m.actualBoundingBoxRight))+Math.max(0,Math.ceil(m.actualBoundingBoxLeft));
      report.push({font,width,split:metrics.stripWidth,characters:metrics.resolved.length});
    }
    return report;
  },parityCases.find(([name])=>name==='bitmap join left')[1]);
  for(const item of joined)assert(item.characters===1600&&Math.abs(item.width-item.split)<=2,'joined ticker width '+JSON.stringify(item));
  const stable=await page.evaluate(base=>{
    const canvas=document.createElement('canvas'),results=[];
    for(const type of ['clock','temperature'])for(const verticalAlign of ['top','middle','bottom']){
      const w={...base.widgets[0],type,verticalAlign,temperatureUnit:' F'};
      const c={...base,widgets:[w]};
      const heights=[];
      for(const [hour,temp] of [['09:59',2],['10:00',102]]){
        const metrics={id:w.id};
        TurtleRenderer.draw(canvas,c,Date.parse('2026-12-15T'+hour+':00Z'),{temp},'UTC',{},1,15,metrics);
        heights.push(metrics.height);
      }
      results.push(heights);
    }
    return results;
  },parityCases.find(([name])=>name==='clock fit top')[1]);
  for(const [a,b] of stable)assert(a>0&&a===b,'natural size changed as digits changed '+JSON.stringify(stable));
  // Exercise real daemon -> HTTP overlay output at the higher target, not only browser drawing.
  const perf=(await call('get')).config;perf.animationFPS=20;perf.widgets.find(w=>w.id==='train').motionSpeed=40;await call('save',{config:perf});await call('play_scene',{id:perf.selectedScene});let running=false;for(let attempt=0;attempt<80;attempt++){if((await call('status')).status.state==='running'){running=true;break;}await page.waitForTimeout(100);}assert(running,'Explicit Start should become running after a fresh idle status');
  const frameState=async()=>await(await context.request.get('http://127.0.0.1:9800/fixture/fpp')).json(),first=await frameState();await page.waitForTimeout(1250);const last=await frameState(),frames=last.frames-first.frames;assert(frames>=12&&frames<=27,'20 fps target should emit smooth paced frames in the fixture: '+frames);const checks=last.paths.filter(p=>p[1]==='/api/fppd/status').length-first.paths.filter(p=>p[1]==='/api/fppd/status').length;assert(checks<=2,'Playback status must stay near 1 Hz at 20 fps');
  await page.locator('#tc-performance').evaluate(el=>el.open=true);await page.waitForFunction(()=>{try{return JSON.parse(document.getElementById('tc-performance-details').textContent).performance.outputFPS>5;}catch(_){return false;}});const report=JSON.parse(await page.locator('#tc-performance-details').textContent());assert.equal(report.animationTarget,20);assert.equal(report.performance.transport,'http');assert(report.performance.outputFPS>5);assert(report.performance.maxOutputGapMilliseconds>=report.performance.p95OutputGapMilliseconds);assert.match(await page.locator('#tc-performance-summary').textContent(),/Output gaps/);assert(!JSON.stringify(report).includes('videoUrl'));await page.locator('#tc-copy-performance').click();await page.locator('#tc-performance').evaluate(el=>el.open=false);
  await page.locator('#tc-show-preview').uncheck();
  await page.locator('#tc-performance > summary').click();
  await page.locator('#tc-measure-output').click();
  await page.waitForFunction(()=>JSON.parse(document.getElementById('tc-performance-details').textContent).measurements?.length===1);
  const [sample]=JSON.parse(await page.locator('#tc-performance-details').textContent()).measurements;
  assert.equal(sample.previewVisible,false);assert.equal(sample.performance.targetFPS,20);
  await page.evaluate(()=>Object.defineProperty(navigator,'clipboard',{configurable:true,value:{
    writeText:async text=>{window.copiedReport=JSON.parse(text);}
  }})&&true);
  await page.locator('#tc-copy-performance').click();
  const copied=await page.evaluate(()=>window.copiedReport);
  assert.deepEqual(copied.measurements[0],sample);
  assert(!JSON.stringify(copied).includes('videoUrl'));
  await page.evaluate(()=>delete navigator.clipboard);
  assert.equal(await page.locator('#tc-preview-wrap').isVisible(),false);
  await page.locator('#tc-performance > summary').click();
  await page.waitForFunction(()=>document.getElementById('tc-measure-output').textContent==='Measure 30 seconds');
  await page.locator('#tc-show-preview').check();
  await call('stop');await page.reload();await ready();await page.locator('#tc-add-widgets').evaluate(el=>el.open=true);
  await page.locator('#tc-birthday-calendar').evaluate(el=>el.open=true);await page.locator('#tc-birthday-name').fill('Dad');await page.locator('#tc-birthday-date').fill('2026-12-15');await page.locator('#tc-birthday-year').fill('1960');await page.locator('#tc-add-birthday').click();await save();assert.equal((await call('get')).config.birthdays[0].name,'Dad');
  await page.locator('#tc-layers [data-sort-id="shape"] .tc-layer-select').click();await page.locator('#tc-layer-settings').evaluate(el=>el.open=true);await page.locator('[data-prop="blendMode"]').selectOption('screen');await page.locator('[data-prop="layerHue"]').fill('120');await save();assert.equal((await call('get')).config.widgets.find(w=>w.id==='shape').blendMode,'screen');
  await page.locator('#tc-motion-preset').selectOption('pulse');
  await page.getByRole('button',{name:'Apply keyframe preset'}).click();
  await page.getByRole('button',{name:'Insert motion point after selected point'}).click();
  assert.equal(await page.locator('#tc-keyframe option').count(),4);
  await page.locator('[data-keyframe="x"]').fill('21');
  await page.locator('[data-keyframe="ease"]').selectOption('out');
  await page.locator('#tc-timeline').evaluate(el=>el.open=true);
  await page.waitForFunction(()=>document.querySelectorAll('#tc-tracks [data-widget="shape"] .tc-key-tick').length===4);
  await save();
  const keyPath=(await call('get')).config.widgets.find(w=>w.id==='shape').layerKeys;
  assert.equal(keyPath[1].x,21);assert.equal(keyPath[1].at,25);assert.equal(keyPath[1].ease,'out');
  await page.locator('#tc-timeline').evaluate(el=>el.open=false);
  await page.locator('[data-type="scoreboard"]').click();await page.locator('[data-prop="w"]').fill('128');await page.locator('[data-prop="h"]').fill('64');await page.locator('[data-prop="x"]').fill('0');await page.locator('[data-prop="y"]').fill('0');await page.locator('#tc-celebrations').evaluate(el=>el.open=true);await page.locator('[data-preview-celebration="win"]').click();await page.waitForTimeout(150);assert.equal(await page.evaluate(()=>TurtleCelebrations.active()),true);
  await page.locator('#tc-edit-celebration').click();await page.locator('#tc-animation-edit').waitFor();assert.equal(await page.locator('#tc-save').isDisabled(),true);assert.equal(await page.locator('#tc-layers .tc-layer-select').first().getAttribute('title'),'Scoring team logo');await page.locator('#tc-layers [title="Event caption"]').click();await page.locator('[data-prop="text"]').fill('{event} {team}');await page.getByRole('button',{name:'Save animation',exact:true}).click();await save();const board=(await call('get')).config.widgets.find(w=>w.type==='scoreboard');assert.equal(board.celebrationStyle,'custom');assert.equal(board.celebrationCustom.widgets.length,2);assert(board.celebrationCustom.widgets[1].celebrationTeamLogo);
  await page.locator('[data-type="video"]').click();await page.locator('[data-prop="videoSource"]').selectOption('url');await page.locator('[data-prop="videoUrl"]').fill('rtsp://192.0.2.1/live');await page.locator('[data-prop="videoLive"]').check();await page.locator('[data-prop="videoLoop"]').uncheck();await save();const video=(await call('get')).config.widgets.find(w=>w.type==='video');assert.equal(video.videoLive,true);assert.equal(video.videoLoop,false);
  // Preview sleeps if it leaves the viewport, without turning off panel playback.
  await page.evaluate(()=>{const draw=TurtleRenderer.draw;window.tcDraws=0;TurtleRenderer.draw=(...args)=>{window.tcDraws++;return draw(...args);};document.getElementById('tc-preview-wrap').style.display='none';});await page.waitForTimeout(150);const n=await page.evaluate(()=>window.tcDraws);await page.waitForTimeout(700);assert.equal(await page.evaluate(()=>window.tcDraws),n);await page.evaluate(()=>document.getElementById('tc-preview-wrap').style.display='');await page.locator('#tc-preview-wrap').scrollIntoViewIfNeeded();await page.waitForTimeout(200);
  await page.locator('#tc-show-preview').uncheck();assert.equal(await page.locator('#tc-output-preview').isDisabled(),true);await page.waitForTimeout(120);assert.deepEqual(errors,[]);console.log('PASS designer 2.0: fonts, calendar, layers, train, win preview, widget animation canvas, video controls, off-screen sleep and paced 20 fps daemon output');
 }finally{await call('stop').catch(()=>{});await call('video_preview',{stop:true}).catch(()=>{});await browser.close();}
})().catch(e=>{console.error(e);process.exit(1);});
