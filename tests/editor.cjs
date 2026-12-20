const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');

(async()=>{
  const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),args:['--no-sandbox']});
  const context=await browser.newContext({viewport:{width:1560,height:1080}});
  const page=await context.newPage(),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.on('dialog',d=>d.accept());
  page.on('response',async r=>{if(r.url().includes('page=clock-api.php')&&!r.ok())console.log('CLOCK_API_ERROR',r.status(),await r.text());});
  const api='http://127.0.0.1:9801/plugin.php?plugin=clock-plugin-fpp&page=clock-api.php&nopage=1';
  const call=async(action,extra={})=>{const r=await context.request.post(api,{data:{action,...extra}});const result=await r.json();assert.equal(result.ok,true,result.error);return result.data;};
  const fpp=async()=>await (await context.request.get('http://127.0.0.1:9800/fixture/fpp')).json();
  async function startClock(){
    const started=page.waitForResponse(r=>r.url().includes('page=clock-api.php')&&r.request().method()==='POST'&&r.request().postDataJSON()?.action==='start');
    await page.locator('#tc-start').click();await started;
  }
  async function until(fn,timeout=8000){const end=Date.now()+timeout;while(Date.now()<end){if(await fn())return;await new Promise(r=>setTimeout(r,100));}throw new Error('Condition timed out');}
  try{
    // These routes live outside the clock. FPP must still serve them after it
    // auto-includes the plugin's reserved api.php without a local $settings.
    for(const route of ['/api/files/Sequences','/api/files/Logs','/api/settings/mode','/api/plugin']){
      const response=await context.request.get('http://127.0.0.1:9801'+route);
      assert.equal(response.status(),200,'Core API must remain available: '+route);
      await response.json();
    }
    await page.addInitScript(()=>localStorage.setItem('tc-stacked','true'));
    await page.goto('http://127.0.0.1:9801/plugin.php?plugin=clock-plugin-fpp&page=editor.php');
    await page.waitForFunction(()=>document.getElementById('tc-dimensions').textContent.includes('128 × 64'));
    await page.locator('#tc-add-widgets > summary').click();
    const detected=await call('discover');
    assert.deepEqual(detected.warnings,[],'Panel-only FPP must not produce an Other Outputs 404 warning');
    assert.equal(detected.panels[0].width,128);assert.equal(detected.panels[0].height,64);
    assert.equal(detected.models[0].panel.channelCount,24576,'Panel settings must match the live overlay');
    await page.locator('#tc-model').selectOption('LED Panels');
    assert.equal(await page.locator('#tc-return-delay').inputValue(),'10','Old/new layouts default to a ten-second return delay');
    await page.locator('#tc-return-delay').fill('2');
    await page.locator('#tc-sample').check();
    await page.locator('.tc-widget[data-id="clock"]').click();
    assert.ok(await page.locator('[data-prop="font"] option').count()>=8);assert.equal(await page.locator('[data-prop="font"] option').allTextContents().then(a=>new Set(a).size),await page.locator('[data-prop="font"] option').count());
    const selected=page.locator('.tc-widget[data-id="clock"]');
    // Selecting a widget can change the inspector and move the workspace.
    // Center the actual target before sending raw viewport coordinates.
    await page.locator('#tc-workspace').evaluate(el=>el.scrollIntoView({block:'start',behavior:'instant'}));
    await page.waitForFunction(()=>document.getElementById('tc-canvas').getBoundingClientRect().width>=320);
    await selected.hover();
    const before=await selected.boundingBox();
    await page.mouse.move(before.x+before.width/2,before.y+before.height/2);
    await page.mouse.down();await page.mouse.move(before.x+before.width/2+20,before.y+before.height/2+12,{steps:5});await page.mouse.up();
    assert.ok(Number(await page.locator('[data-prop="x"]').inputValue())>21,
      JSON.stringify({before,after:await selected.boundingBox(),errors,hit:await selected.evaluate(el=>{
        const r=el.getBoundingClientRect();return document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)?.className;
      })}));
    await selected.locator('.tc-handle').scrollIntoViewIfNeeded();
    const h=await selected.locator('.tc-handle').boundingBox();
    const oldWidth=Number(await page.locator('[data-prop="w"]').inputValue());
    await page.mouse.move(h.x+h.width/2,h.y+h.height/2);await page.mouse.down();await page.mouse.move(h.x+h.width/2-35,h.y+h.height/2-10,{steps:5});await page.mouse.up();
    assert.ok(Number(await page.locator('[data-prop="w"]').inputValue())<oldWidth);
    await page.locator('[data-prop="font"]').selectOption('sans');
    await page.locator('[data-prop="fontSize"]').fill('15');
    await page.locator('[data-prop="color"]').fill('#ff6600');
    await page.locator('#tc-save').click();
    await until(async()=>!(await page.locator('#tc-unsaved').isVisible()));
    let saved=await call('get');const clock=saved.config.widgets.find(w=>w.id==='clock');
    assert.equal(saved.config.returnDelay,2,'Return delay is saved through the real PHP/socket bridge');
    assert.equal(clock.font,'sans');assert.equal(clock.fontSize,15);assert.equal(clock.color,'#ff6600');
    await page.locator('#tc-output-preview').click();
    await page.locator('#tc-actual-wrap').waitFor({state:'visible'});
    assert.match(await page.locator('#tc-actual').getAttribute('src'),/^data:image\/png;base64,/);
    await page.evaluate(()=>{const draw=TurtleRenderer.draw;window.drawCount=0;TurtleRenderer.draw=(...args)=>{window.drawCount++;return draw(...args);};});
    await page.locator('#tc-show-preview').uncheck();
    const count=await page.evaluate(()=>window.drawCount);await page.waitForTimeout(1300);
    assert.equal(await page.evaluate(()=>window.drawCount),count,'Preview rendering must stop when unchecked');
    assert.equal(await page.locator('#tc-output-preview').isDisabled(),true);
    await page.locator('#tc-show-preview').check();
    // Every pixel font uses the same bitmap masks in the browser and daemon.
    saved=await call('get');
    for(const font of ['pixel','compact','bold','dots','seven','sevenSolid','pixel8x8','pixel8x12','pixel8x16','pixel10x16','pixel12x20','pixel16x24','pixel16x24bold','pixel24x32','pixel24x32bold']){
      const c={...saved.config,brightness:100,background:'#000000',backgroundImage:'',widgets:[{...saved.config.widgets[1],id:'font_comparison',type:'text',font,text:'12:31',x:23,y:1,w:75,h:49,fontSize:0,color:'#42a5ff',dimColor:'#17283d',background:''}]};
      const native=await call('preview',{config:c});
      const mismatch=await page.evaluate(async({c,png})=>{
        const native=await new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);im.onerror=reject;im.src='data:image/png;base64,'+png;});
        const expected=document.createElement('canvas');expected.width=c.width;expected.height=c.height;expected.getContext('2d').drawImage(native,0,0);
        const actual=document.createElement('canvas');TurtleRenderer.draw(actual,c,Date.now(),{},'UTC');
        const a=actual.getContext('2d').getImageData(0,0,c.width,c.height).data,b=expected.getContext('2d').getImageData(0,0,c.width,c.height).data;
        let mismatch=0;for(let i=0;i<a.length;i+=4)if(Math.abs(a[i]-b[i])>1||Math.abs(a[i+1]-b[i+1])>1||Math.abs(a[i+2]-b[i+2])>1)mismatch++;return mismatch;
      },{c,png:native.png});
      assert.equal(mismatch,0,'Pixel preview and real renderer must agree for '+font);
    }
    // The same local color artwork must appear in preview and native frames,
    // independent of the selected text font or Windows' installed emoji font.
    const emojiConfig={...saved.config,brightness:100,background:'#000000',backgroundImage:'',widgets:[{...saved.config.widgets[1],id:'emoji_compare',type:'text',text:'☃️🎄',x:0,y:0,w:128,h:32,fontSize:0,font:'pixel',color:'#0000ff'}]};
    for(const font of ['pixel','compact','bold','dots','seven','sevenSolid','pixel8x8','pixel8x12','pixel8x16','pixel10x16','pixel12x20','pixel16x24','pixel16x24bold','pixel24x32','pixel24x32bold','sans','mono','serif']){
      emojiConfig.widgets[0].font=font;
      await page.evaluate(async c=>{await TurtleRenderer.loadEmoji(c);},emojiConfig);
      const native=await call('preview',{config:emojiConfig});
      const mismatch=await page.evaluate(async({c,png})=>{
        const im=await new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);im.onerror=reject;im.src='data:image/png;base64,'+png;});
        const expected=document.createElement('canvas');expected.width=c.width;expected.height=c.height;expected.getContext('2d').drawImage(im,0,0);
        const actual=document.createElement('canvas');TurtleRenderer.draw(actual,c,Date.now(),{},'UTC');
        const a=actual.getContext('2d').getImageData(0,0,c.width,c.height).data,b=expected.getContext('2d').getImageData(0,0,c.width,c.height).data;
        let mismatch=0;for(let i=0;i<a.length;i+=4)if(Math.abs(a[i]-b[i])>2||Math.abs(a[i+1]-b[i+1])>2||Math.abs(a[i+2]-b[i+2])>2)mismatch++;return mismatch;
      },{c:emojiConfig,png:native.png});
      assert.equal(mismatch,0,'Snowman/tree color artwork must match the native renderer: '+font);
    }
    // Fixed timestamps cover calendar days, local midnight, holiday greetings,
    // annual rollover and all monthly icons with exact native/browser pixels.
    const holidayCases=[];
    for(const [preset,date] of [['christmas','2026-12-25'],['newyear','2027-01-01'],['halloween','2026-10-31']]){
      const values=await call('countdown_preset',{preset,timezone:'America/New_York'});
      for(const style of ['card','badge'])for(const font of ['pixel','seven'])for(const done of [false,true]){
        const timestamp=Date.parse(date+'T17:00:00Z')-(done?0:13*86400000);
        const w={...saved.config.widgets[1],...values,id:'holiday_compare',type:'countdown',x:2,y:2,w:124,h:47,font,fontSize:0,countdownStyle:style};
        holidayCases.push({label:preset+'/'+style+'/'+font+'/'+done,timestamp,config:{...saved.config,brightness:100,timezone:'America/New_York',background:'#000000',backgroundImage:'',widgets:[w]}});
      }
    }
    const base=structuredClone(holidayCases[0]);
    for(let month=1;month<=12;month++){
      const c=structuredClone(base.config);c.widgets[0].countdownIconMode='month';
      holidayCases.push({label:'monthly icon '+month,timestamp:Date.parse('2026-'+String(month).padStart(2,'0')+'-01T04:59:59Z'),config:c});
    }
    for(const [label,changes,timestamp] of [
      ['new year rollover',{},'2027-01-02T05:00:00Z'],
      ['calendar DST',{countdownPreset:'custom',repeatYearly:false,target:'2027-03-15T04:00:00Z'},'2027-03-14T04:30:00Z'],
      ['fixed seconds',{repeatYearly:false,target:'2026-12-25T17:00:01Z',format:'hms'},'2026-12-25T17:00:00Z'],
      ['custom icon',{countdownIconMode:'custom',countdownIcon:'☃️'},'2026-12-12T17:00:00Z'],
      ['no icon',{countdownIconMode:'none'},'2026-12-12T17:00:00Z'],
      ['no target',{countdownPreset:'custom',repeatYearly:false,target:''},'2026-12-12T17:00:00Z'],
      ['empty greeting',{repeatYearly:false,target:'2026-12-25T17:00:00Z',doneText:''},'2026-12-25T17:00:00Z'],
      ['tiny box',{w:8,h:8},'2026-12-12T17:00:00Z'],
    ]){
      const c=structuredClone(base.config);Object.assign(c.widgets[0],changes);holidayCases.push({label,timestamp:Date.parse(timestamp),config:c});
    }
    const large=structuredClone(base);large.label='large panel';large.config.width=512;large.config.height=128;Object.assign(large.config.widgets[0],{x:0,y:0,w:512,h:128});holidayCases.push(large);
    for(const font of ['pixel','compact','bold','dots','seven','sevenSolid','pixel8x8','pixel8x12','pixel8x16','pixel10x16','pixel12x20','pixel16x24','pixel16x24bold','pixel24x32','pixel24x32bold','pixel7x10bold','pixel12x15bold']){
      for(const height of [7,21,32])for(const type of ['text','ticker']){
        const c={...saved.config,timezone:'America/New_York',width:256,height:64,brightness:100,background:'#000000',backgroundImage:'',widgets:[{...saved.config.widgets[1],id:'font_sizing_compare',type,font,fontSize:0,x:2,y:2,w:250,h:height,text:type==='ticker'?'JOIN US AT TURTLE PLATES 89.3 FM':'HINO08',color:'#00c4d2',background:'',dimColor:'#17283d',gap:24,direction:'left',speed:10}]};
        holidayCases.push({label:'font '+font+'/'+height+'/'+type,timestamp:Date.parse('2026-12-12T17:00:00Z'),elapsed:2.3,config:c});
      }
      const c={...saved.config,timezone:'America/New_York',width:256,height:128,brightness:100,background:'#000000',backgroundImage:'',widgets:[{...saved.config.widgets[1],id:'font_chunk_compare',type:'ticker',font,fontSize:128,x:0,y:0,w:256,h:128,text:('Happy holidays! JOIN US III gyp 89.3 FM ').repeat(80)+'THE END',color:'#00c4d2',background:'',dimColor:'#17283d',gap:24,direction:'left',speed:10}]};
      holidayCases.push({label:'long descenders '+font,timestamp:Date.parse('2026-12-12T17:00:00Z'),elapsed:730.5,config:c});
    }
    for(const effect of ['outline','shadow','both'])for(const type of ['text','ticker','tune','clock']){
      const c={...saved.config,timezone:'UTC',brightness:100,background:'#201010',backgroundImage:'',widgets:[{...saved.config.widgets[1],id:'effects',type,x:1,y:1,w:126,h:48,font:type==='clock'?'sevenSolid':'pixel',text:'HI 🎄 89.3 FM',station:'89.3',label:'TUNE TO',band:'FM',fontSize:12,textEffect:effect,outlineSize:1,outlineColor:'#ff0000',shadowColor:'#0000ff',shadowX:3,shadowY:2,textSizing:'height',color:'#00ffff',dimColor:'#17283d',gap:24,direction:'left',speed:10}]};
      holidayCases.push({label:'text effects '+effect+'/'+type,timestamp:Date.parse('2026-12-12T17:00:00Z'),elapsed:2.3,config:c});
    }
    for(const font of ['sans','mono','serif'])for(const type of ['text','ticker']){
      const c={...saved.config,timezone:'UTC',brightness:100,background:'#000000',backgroundImage:'',widgets:[{...saved.config.widgets[1],id:'tiny_crisp',type,x:0,y:0,w:128,h:7,font,text:'CHRISTMAS 89.3 FM',fontSize:7,fontRendering:'crisp',textSizing:'height',color:'#00ffff',gap:24,direction:'left',speed:10}]};
      holidayCases.push({label:'tiny crisp '+font+'/'+type,timestamp:Date.parse('2026-12-12T17:00:00Z'),elapsed:2.3,config:c});
    }
    for(const font of ['pixel7x10bold','pixel12x15bold','pixel24x32bold'])for(const sizing of ['height','native'])for(const type of ['text','ticker']){
      const c={...saved.config,timezone:'UTC',brightness:100,background:'#201010',backgroundImage:'',widgets:[{...saved.config.widgets[1],id:'native_size',type,x:1,y:1,w:126,h:13,font,text:'HINO 08 CHRISTMAS',fontSize:32,textSizing:sizing,color:'#00ffff',dimColor:'#17283d',gap:24,direction:'left',speed:10}]};
      holidayCases.push({label:'native / clip '+font+'/'+sizing+'/'+type,timestamp:Date.parse('2026-12-12T17:00:00Z'),elapsed:2.3,config:c});
    }
    for(const direction of ['downright','downleft','upright','upleft'])for(const motion of ['none','pop','float','tilt'])for(const elapsed of [0,.75,1.5]){
      const c={...saved.config,timezone:'UTC',brightness:100,background:'#201010',backgroundImage:'',widgets:[{...saved.config.widgets[1],id:'depth_motion',type:'text',x:1,y:1,w:126,h:48,font:'pixel',text:'MERRY',fontSize:14,textSizing:'height',color:'#00ffff',textDepth:4,depthColor:'#ff4422',depthDirection:direction,textMotion:motion,motionAmount:4,motionPeriod:3,textEffect:'both',outlineSize:1,outlineColor:'#ff0000',shadowColor:'#0000ff',shadowX:2,shadowY:1}]};
      holidayCases.push({label:'3D / motion '+direction+'/'+motion+'/'+elapsed,timestamp:Date.parse('2026-12-12T17:00:00Z'),elapsed,config:c});
    }
    const holidayExpected=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',`
import base64,io,json,sys
from datetime import datetime,timezone
from clock.config import validate,zone
from clock.countdown import describe
from clock.render import render
results=[]
for case in json.load(sys.stdin):
    c=validate(case['config']); stamp=case['timestamp']/1000
    data=None
    if c['widgets'][0]['type']=='countdown':
        data=describe(c['widgets'][0],datetime.fromtimestamp(stamp,timezone.utc).astimezone(zone(c['timezone'])),c['timezone'])
        data['target']=data['target'].timestamp()*1000 if data['target'] else None
    out=io.BytesIO();render(c,stamp,animation_time=case.get('elapsed',0)).save(out,'PNG')
    results.append(dict(data=data,png=base64.b64encode(out.getvalue()).decode()))
json.dump(results,sys.stdout)
`],{input:JSON.stringify(holidayCases),encoding:'utf8',cwd:path.join(__dirname,'..'),maxBuffer:4*1024*1024}));
    for(let i=0;i<holidayCases.length;i++){
      const test=holidayCases[i],expected=holidayExpected[i];
      const result=await page.evaluate(async({test,expected})=>{
        const c=test.config;await TurtleRenderer.loadEmoji(c,test.timestamp,c.timezone);
        const data=c.widgets[0].type==='countdown'?TurtleRenderer.countdownData(c.widgets[0],TurtleRenderer.parts(test.timestamp,c.timezone),test.timestamp,c.timezone):null;if(data&&!Number.isFinite(data.target))data.target=null;
        const im=await new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);im.onerror=reject;im.src='data:image/png;base64,'+expected.png;});
        const native=document.createElement('canvas');native.width=c.width;native.height=c.height;native.getContext('2d').drawImage(im,0,0);
        const actual=document.createElement('canvas');TurtleRenderer.draw(actual,c,test.timestamp,{},c.timezone,{},test.elapsed||0);
        const a=actual.getContext('2d').getImageData(0,0,c.width,c.height).data,b=native.getContext('2d').getImageData(0,0,c.width,c.height).data;
        let pixels=0;const differences=[];for(let j=0;j<a.length;j+=4)if(Math.abs(a[j]-b[j])>2||Math.abs(a[j+1]-b[j+1])>2||Math.abs(a[j+2]-b[j+2])>2){pixels++;if(differences.length<12)differences.push([j/4%c.width,Math.floor(j/4/c.width),Array.from(a.slice(j,j+4)),Array.from(b.slice(j,j+4))]);}return {data,pixels,...(pixels?{differences,actualPNG:actual.toDataURL(),nativePNG:native.toDataURL()}: {})};
      },{test,expected});
      if(result.pixels){console.log('PIXEL_MISMATCH '+JSON.stringify({label:test.label,pixels:result.pixels,differences:result.differences}));fs.writeFileSync(path.join(__dirname,'../docs/panel-designer-font-mismatch-web.png'),Buffer.from(result.actualPNG.split(',')[1],'base64'));fs.writeFileSync(path.join(__dirname,'../docs/panel-designer-font-mismatch-native.png'),Buffer.from(result.nativePNG.split(',')[1],'base64'));}
      assert.deepEqual(result.data,expected.data,'Rendered dates/content: '+test.label);
      assert.equal(result.pixels,0,'Preview matches native panel frame: '+test.label);
    }
    await page.locator('[data-type="countdown"]').click();
    for(const preset of ['christmas','newyear','halloween']){
      await page.locator('[data-prop="countdownPreset"]').selectOption(preset);
      await until(async()=>(await page.locator('[data-prop="countdownTitle"]').inputValue())==={christmas:'CHRISTMAS',newyear:'NEW YEAR',halloween:'HALLOWEEN'}[preset]);
      assert.equal(await page.locator('[data-prop="countdownStyle"]').inputValue(),'card');
      assert.equal(await page.locator('[data-prop="repeatYearly"]').isChecked(),true);
      assert.equal(await page.locator('[data-prop="target"]').count(),0);
    }
    await page.locator('[data-prop="countdownIconMode"]').selectOption('custom');
    await page.locator('[data-prop="countdownIcon"]').fill('☃️');
    await page.locator('#tc-save').click();await until(async()=>!(await page.locator('#tc-unsaved').isVisible()));
    let holidaySaved=(await call('get')).config.widgets.find(w=>w.type==='countdown');
    assert.equal(holidaySaved.countdownPreset,'halloween');assert.equal(holidaySaved.countdownIcon,'☃️');assert.equal(holidaySaved.repeatYearly,true);
    await page.locator('[data-prop="trigger"]').check();
    assert.equal(await page.locator('[data-prop="repeatYearly"]').isDisabled(),true);
    assert.equal(await page.locator('[data-prop="repeatYearly"]').isChecked(),false);
    assert.equal(await page.locator('[data-prop="target"]').count(),1,'Sequence actions always expose a fixed date/time');
    await page.locator('[data-prop="trigger"]').uncheck();
    await page.getByRole('button',{name:'Delete',exact:true}).click();
    await page.locator('[data-type="weekdays"]').click();
    await page.locator('[data-prop="weekdayMode"]').selectOption('current');await page.locator('[data-prop="weekdayFormat"]').selectOption('long');
    await page.locator('[data-type="tune"]').click();
    await page.locator('[data-prop="station"]').fill('89.3');await page.locator('[data-prop="label"]').fill('TUNE TO');
    await page.locator('[data-type="image"]').click();
    await page.locator('#tc-upload').setInputFiles(path.join(__dirname,'../icon.png'));
    await until(async()=>Number(await page.locator('[data-prop="image"]').inputValue().then(v=>v.length))===32);
    const imageId=await page.locator('[data-prop="image"]').inputValue();
    await page.locator('#tc-background-image').selectOption(imageId);
    await page.locator('[data-prop="opacity"]').fill('45');
    const served=await context.request.get('http://127.0.0.1:9801/plugin.php?page=image.php&image='+imageId);assert.equal(served.status(),200);assert.match(served.headers()['content-type'],/image\/png/);
    // A 256-square noise image exercises the larger upload-only JSON bridge limit.
    const noise=await page.evaluate(()=>{const c=document.createElement('canvas');c.width=c.height=256;const d=c.getContext('2d'),data=d.createImageData(256,256);let seed=7;for(let i=0;i<data.data.length;i+=4){for(let j=0;j<3;j++){seed=(seed*1664525+1013904223)>>>0;data.data[i+j]=seed>>>24;}data.data[i+3]=255;}d.putImageData(data,0,0);return c.toDataURL('image/png').split(',')[1];});
    assert.ok(noise.length>131072);await call('upload_image',{data:noise,name:'Bridge limit fixture'});
    await page.locator('[data-type="marquee"]').click();
    await page.locator('[aria-label="Marquee color 1"]').fill('#00ff66');await page.locator('[data-prop="thickness"]').fill('2');
    await page.locator('[data-type="ticker"]').click();
    const emojiMessage='TUNE TO 89.3 FM ⛄ ☃️ 🎄 🌲 👩🏽‍💻 🇺🇸';
    await page.locator('[data-prop="text"]').fill(emojiMessage);
    await page.locator('#tc-save').click();await until(async()=>!(await page.locator('#tc-unsaved').isVisible()));
    assert.equal((await call('get')).config.widgets.find(w=>w.type==='ticker').text,emojiMessage,'Windows Unicode emoji survive the PHP/socket/save round trip');
    const longMessage=emojiMessage+(' JOIN US AT FINCH LANDING 89.3 FM').repeat(35);
    assert.ok(longMessage.length>500);assert.equal(await page.locator('[data-prop="text"]').getAttribute('maxlength'),'6000');
    await page.locator('[data-prop="text"]').fill(longMessage);await page.locator('#tc-save').click();await until(async()=>!(await page.locator('#tc-unsaved').isVisible()));
    assert.equal((await call('get')).config.widgets.find(w=>w.type==='ticker').text,longMessage,'Long ticker text must not be cut at the old 500-character save limit');
    await page.locator('[data-prop="text"]').fill(emojiMessage);
    await page.locator('[data-prop="source"]').selectOption('espn');
    await page.locator('[data-team-league="nfl"]').first().waitFor();
    await page.locator('[data-team="23"][data-team-league="nfl"]').check();
    await page.locator('[data-league="nba"]').check();await page.locator('[data-team-league="nba"]').first().waitFor();
    await page.locator('[data-team="1"][data-team-league="nba"]').check();
    await page.locator('[data-league="nhl"]').check();await page.locator('[data-team-league="nhl"]').first().waitFor();
    await page.locator('[data-team="23"][data-team-league="nhl"]').check();
    await page.getByRole('button',{name:'Refresh ESPN scores',exact:true}).click();
    await until(async()=>Object.keys((await call('get')).sports).length===3);
    await page.locator('#tc-save').click();await until(async()=>!(await page.locator('#tc-unsaved').isVisible()));
    const expanded=await call('get');assert.equal(expanded.config.backgroundImage,imageId);
    assert.equal(expanded.config.widgets.find(w=>w.type==='tune').station,'89.3');
    assert.deepEqual(expanded.config.widgets.find(w=>w.type==='ticker').teams,{nfl:['23'],nba:['1'],nhl:['23'],ncaaf:[],mlb:[]});
    assert.equal(expanded.config.widgets.find(w=>w.type==='marquee').palette[0],'#00ff66');
    const downloadPromise=page.waitForEvent('download');await page.locator('#tc-export').click();const download=await downloadPromise;
    const exported=path.join(__dirname,'../docs/widget-roundtrip.json');fs.mkdirSync(path.dirname(exported),{recursive:true});await download.saveAs(exported);
    assert.equal(JSON.parse(fs.readFileSync(exported,'utf8')).assets.length,1,'Layout export includes referenced image');
    await page.locator('#tc-import').setInputFiles(exported);
    await page.locator('#tc-import-review').waitFor({state:'visible'});
    assert.equal(await page.locator('#tc-import').inputValue(),'');
    assert.equal(await page.locator('#tc-import').isDisabled(),true);
    await page.locator('#tc-import-cancel').click();
    await page.locator('#tc-import-review').waitFor({state:'hidden'});
    // A hidden dialog can still be waiting for its asynchronous close event.
    await page.locator('#tc-import:enabled').waitFor({state:'attached'});
    assert.equal(await page.locator('#tc-unsaved').isVisible(),false);
    await page.locator('#tc-import').setInputFiles(exported);
    await page.locator('#tc-import-review').waitFor({state:'visible'});
    assert.match(await page.locator('#tc-import-summary').textContent(),/widgets/);
    await page.locator('#tc-import-replace').click();await until(async()=>(await page.locator('#tc-message').textContent()).includes('imported'));
    await page.locator('#tc-show-preview').uncheck();const offCount=await page.evaluate(()=>window.drawCount);await page.waitForTimeout(1300);assert.equal(await page.evaluate(()=>window.drawCount),offCount,'Animated preview stops too');
    await page.locator('#tc-show-preview').check();
    await page.locator('#tc-animation-fps').selectOption('5');
    await startClock();await until(async()=>(await call('get')).status.state==='running');
    const rateStart=await fpp();await page.waitForTimeout(1100);const rateEnd=await fpp();assert.ok(rateEnd.frames-rateStart.frames<=6,'Animation capped at 5 fps');
    assert.ok(rateEnd.frames-rateStart.frames>1,'Ticker produces moving panel frames');
    const statusPolls=rateEnd.paths.filter(p=>p[1]==='/api/fppd/status').length-rateStart.paths.filter(p=>p[1]==='/api/fppd/status').length;assert.ok(statusPolls<=2,'Animation never polls playback at frame rate');
    await call('stop');
    // Return to the original static bank layout for ownership/countdown checks.
    await page.locator('#tc-background-image').selectOption('');
    await page.locator('#tc-templates > summary').click();
    await page.locator('#tc-preset').selectOption('countdown-halloween');await page.locator('#tc-apply-preset').click();
    await until(async()=>await page.locator('[data-prop="countdownTitle"]').count()>0&&(await page.locator('[data-prop="countdownTitle"]').inputValue())==='HALLOWEEN');
    await page.locator('#tc-save').click();await until(async()=>!(await page.locator('#tc-unsaved').isVisible()));
    const starter=(await call('get')).config;assert.equal(starter.widgets.length,3);assert.equal(starter.widgets[0].countdownPreset,'halloween');assert.equal(starter.widgets[0].repeatYearly,true);
    await page.locator('#tc-preset').selectOption('bank');await page.locator('#tc-apply-preset').click();
    await startClock();
    await until(async()=>(await fpp()).frames>0&&(await call('get')).status.state==='running');
    const statusPage=await context.newPage();await statusPage.goto('http://127.0.0.1:9801/index.php');
    await statusPage.locator('#tc-status').waitFor({state:'visible'});
    assert.match(await statusPage.locator('#tc-status').textContent(),/LED Panels/);
    const remotePage=await context.newPage();await remotePage.goto('http://127.0.0.1:9801/index.php?mode=remote');
    await remotePage.locator('#tc-status').waitFor({state:'visible'});
    assert.equal(await remotePage.locator('#playerModeInfo').isVisible(),false,'Real FPP keeps a hidden Player panel in Remote mode');
    assert.equal(await remotePage.locator('#remoteModeInfo').isVisible(),true);
    assert.equal(await remotePage.locator('#playerModeInfo #tc-status').count(),0,'Status card must not be inside a hidden mode');
    assert.match(await remotePage.locator('#tc-status').textContent(),/running/);
    await remotePage.getByRole('button',{name:'Stop clock',exact:true}).click();
    await until(async()=>!(await call('get')).config.enabled);await call('start');await until(async()=>(await call('get')).status.state==='running');
    await remotePage.close();

    const song=async name=>context.request.post('http://127.0.0.1:9800/fixture/fpp',{data:{status:{mode:8,status:1,status_name:'playing',current_sequence:name,sequence_filename:name}}});
    const idle=async()=>context.request.post('http://127.0.0.1:9800/fixture/fpp',{data:{status:{mode:8,status:0,status_name:'idle',current_sequence:'',sequence_filename:''}}});
    await song('Show.fseq');
    await until(async()=>(await call('get')).status.message.startsWith('FPP is playing'));
    assert.equal((await fpp()).model.isActive,0,'Playback must release the panel overlay');
    const beforeGap=(await fpp()).frames;
    await idle();await until(async()=>(await call('get')).status.message.startsWith('Playback ended'));
    await page.waitForTimeout(500);
    assert.equal((await fpp()).frames,beforeGap,'No clock frame in a short gap between songs');
    await song('Next Song.fseq');await until(async()=>(await call('get')).status.message.startsWith('FPP is playing'));
    await idle();await until(async()=>(await call('get')).status.message.startsWith('Playback ended'));
    await page.waitForTimeout(500);
    assert.equal((await fpp()).frames,beforeGap,'Next song restarts the delay');
    await until(async()=>(await call('get')).status.state==='running');
    saved=await call('get');
    const countdown={...saved.config.widgets[0],id:'integration_countdown',type:'countdown',name:'Integration countdown',
      x:0,y:0,w:128,h:16,target:new Date(Date.now()+3000).toISOString(),trigger:true,sequence:'Test Sequence',
      actionType:'sequence',busyPolicy:'skip',format:'hms',doneText:'GO'};
    await call('save',{config:{...saved.config,widgets:[...saved.config.widgets,countdown]}});
    await until(async()=>(await fpp()).commands.length===1);
    const command=(await fpp()).commands[0];assert.equal(command.command,'Start Playlist');assert.equal(command.args[0],'Test Sequence.fseq');
    await page.waitForTimeout(1200);assert.equal((await fpp()).commands.length,1);
    await call('save',{config:{...saved.config,enabled:false}});
    await call('stop');
    // Scene editing is separate from panel playback; old designs become Scene 1.
    await idle();
    await page.reload();await page.waitForSelector('#tc-scene-tabs [role="tab"]');
    assert.equal(await page.locator('#tc-scene-tabs [role="tab"]').count(),1);
    await page.locator('#tc-scene-name').fill('Day clock');
    await page.locator('#tc-scene-duration').fill('1');
    await page.locator('#tc-duplicate-scene').click();
    await page.locator('#tc-scene-name').fill('Show info');
    await page.locator('#tc-scene-duration').fill('3');
    await page.locator('#tc-save').click();await until(async()=>!(await page.locator('#tc-unsaved').isVisible()));
    let scenes=(await call('get')).config.scenes;
    assert.equal(scenes.length,2);assert.deepEqual(scenes.map(s=>s.duration),[1,3]);
    assert.equal(new Set(scenes.flatMap(s=>s.widgets.map(w=>w.id))).size,scenes.reduce((n,s)=>n+s.widgets.length,0),'Copies have independent widget IDs');
    // Grip dragging reorders widgets; keyboard is an accessible alternative.
    const layerIds=await page.locator('#tc-layers .tc-layer').evaluateAll(rows=>rows.map(r=>r.dataset.sortId));
    await page.locator('#tc-layers .tc-layer').first().locator('.tc-grip').scrollIntoViewIfNeeded();
    const drag=await page.locator('#tc-layers .tc-layer').first().locator('.tc-grip').boundingBox();
    const destination=await page.locator('#tc-layers .tc-layer').nth(2).boundingBox();
    await page.mouse.move(drag.x+drag.width/2,drag.y+drag.height/2);await page.mouse.down();await page.mouse.move(destination.x+30,destination.y+destination.height-1,{steps:6});await page.mouse.up();
    assert.equal(await page.locator('#tc-layers .tc-layer').nth(2).getAttribute('data-sort-id'),layerIds[0]);
    // A selected full-panel marquee cannot intercept an interior clock click.
    await page.locator('[data-type="marquee"]').click();
    const innerId=scenes[1].widgets.find(w=>w.type==='clock').id;
    const inside=await page.locator('.tc-widget[data-id="'+innerId+'"]').boundingBox();
    await page.mouse.click(inside.x+inside.width/2,inside.y+inside.height/2);
    assert.equal(await page.locator('.tc-widget.selected').getAttribute('data-id'),innerId);
    await page.locator('[data-prop="font"]').selectOption('sans');
    assert.equal(await page.locator('[data-prop="fontRendering"]').inputValue(),'crisp');
    await page.locator('[data-prop="textSizing"]').selectOption('height');
    await page.locator('[data-prop="fontSize"]').fill('14');
    await page.locator('[data-prop="textEffect"]').selectOption('both');
    assert.equal(await page.locator('[data-prop="accent"]').count(),0,'Only useful colors appear for a plain clock');
    assert.equal(await page.locator('[data-prop="dimColor"]').count(),0,'No unused dial color on a sans digital clock');
    await page.locator('[data-prop="outlineColor"]').fill('#ff0000');await page.locator('[data-prop="shadowColor"]').fill('#0000ff');
    await page.locator('#tc-save').click();await until(async()=>!(await page.locator('#tc-unsaved').isVisible()));
    const controls=(await call('get')).config.widgets.find(w=>w.id===innerId);
    assert.equal(controls.textSizing,'height');assert.equal(controls.textEffect,'both');assert.equal(controls.outlineColor,'#ff0000');
    await page.locator('[data-prop="textDepth"]').fill('3');await page.locator('[data-prop="textDepth"]').blur();
    await page.locator('[data-prop="depthColor"]').fill('#8844aa');await page.locator('[data-prop="depthDirection"]').selectOption('upleft');
    await page.locator('[data-prop="textMotion"]').selectOption('pop');await page.locator('[data-prop="motionPeriod"]').fill('4.5');
    await page.locator('#tc-save').click();await until(async()=>!(await page.locator('#tc-unsaved').isVisible()));
    const motionControl=(await call('get')).config.widgets.find(w=>w.id===innerId);
    assert.equal(motionControl.textDepth,3);assert.equal(motionControl.depthColor,'#8844aa');assert.equal(motionControl.depthDirection,'upleft');assert.equal(motionControl.textMotion,'pop');assert.equal(motionControl.motionPeriod,4.5);
    assert.equal(await page.evaluate(c=>TurtleRenderer.isMoving(c),{backgroundImage:'',widgets:[motionControl]}),true);
    await page.locator('[data-prop="textMotion"]').selectOption('none');
    // Real local regular/bold/italic faces keep visible pixel heights.
    const fontResult=await page.evaluate(async()=>{
      const results=[];for(const font of ['sans','mono','serif','sansBold','sansItalic','sansBoldItalic','monoBold','serifBold','serifItalic'])for(const mode of ['crisp','smooth']){
        const w={id:'sample',type:'text',text:'CHRISTMAS',font,fontRendering:mode,textSizing:'height',fontSize:14,x:0,y:0,w:300,h:24,color:'#ffffff',dimColor:'#000000',background:'',align:'left'};
        const c={width:300,height:24,brightness:100,background:'#000000',widgets:[w]};await TurtleRenderer.loadFonts(c);
        const canvas=document.createElement('canvas');TurtleRenderer.draw(canvas,c,Date.now(),{},'UTC');const data=canvas.getContext('2d').getImageData(0,0,300,24).data;let low=24,high=-1,gray=false;
        for(let y=0;y<24;y++)for(let x=0;x<300;x++){const value=data[(y*300+x)*4];if(value){low=Math.min(low,y);high=Math.max(high,y);}if(value>0&&value<255)gray=true;}
        results.push({font,mode,height:high-low+1,gray});
      }return results;
    });
    for(const result of fontResult){assert.equal(result.height,14,JSON.stringify(result));assert.equal(result.gray,result.mode==='smooth',JSON.stringify(result));}
    await page.locator('#tc-play-scene').click();await until(async()=>(await call('get')).status.state==='running');
    const hold=(await call('get')).scene.id;await page.waitForTimeout(3200);assert.equal((await call('get')).scene.id,hold,'Play scene holds beyond its cycle duration');
    await page.locator('#tc-scene-tabs [role="tab"]').first().click();assert.equal((await call('get')).scene.id,hold,'Editing a tab does not change panel playback');
    // Day/night permits several checked scenes. Fixed times avoid test geography.
    await page.locator('#tc-day-night').check();await page.locator('#tc-day-start').selectOption('time');await page.locator('#tc-night-start').selectOption('time');
    const server=await call('get');const hour=await page.evaluate(s=>TurtleRenderer.parts(s.serverTime*1000,s.systemTimezone).hour,server);
    await page.locator('#tc-day-time').fill(String((hour+22)%24).padStart(2,'0')+':00');await page.locator('#tc-night-time').fill(String((hour+12)%24).padStart(2,'0')+':00');
    await page.locator('#tc-play-scenes').click();await until(async()=>{const d=await call('get');return d.status.state==='running'&&d.scene.mode==='cycle';});
    assert.equal((await call('get')).scene.phase,'day');assert.equal((await call('get')).scene.pool.length,2);
    const first=(await call('get')).scene.id;await until(async()=>(await call('get')).scene.id!==first,6000);
    const second=(await call('get')).scene.id;await until(async()=>(await call('get')).scene.id!==second,6000);
    await page.locator('#tc-stop').click();await until(async()=>!(await call('get')).config.enabled);await page.locator('#tc-follow-scenes').uncheck();
    await page.locator('#tc-add-scene').click();assert.equal(await page.locator('#tc-scene-tabs [role="tab"]').count(),3);
    await page.locator('#tc-delete-scene').click();assert.equal(await page.locator('#tc-scene-tabs [role="tab"]').count(),2);
    // Reorder scene tabs with their grip, then save through the real bridge.
    const tabGrip=page.locator('#tc-scene-tabs .tc-grip').last();await tabGrip.focus();await page.keyboard.press('ArrowLeft');
    await page.locator('#tc-save').click();await until(async()=>!(await page.locator('#tc-unsaved').isVisible()));
    assert.deepEqual((await call('get')).config.scenes.map(s=>s.name),['Show info','Day clock']);
    await page.reload();await page.waitForFunction(()=>document.getElementById('tc-dimensions').textContent.includes('128 × 64'));
    await page.locator('#tc-sample').check();
    fs.mkdirSync(path.join(__dirname,'../docs'),{recursive:true});
    await page.screenshot({path:path.join(__dirname,'../docs/panel-designer.png'),fullPage:true});
    for(const width of [390,320]){
      await page.setViewportSize({width,height:1000});
      await page.evaluate(()=>document.documentElement.dataset.bsTheme='light');
      await page.waitForTimeout(150);
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),true,'No horizontal scroll at '+width+'px');
    }
    await page.screenshot({path:path.join(__dirname,'../docs/panel-designer-mobile.png'),fullPage:true});
    await call('stop');
    assert.deepEqual(errors,[],'Browser runtime errors');
    console.log('PASS: detect, drag, resize, 26 fonts, pixel mask parity, Unicode snowman/tree color parity and saved emoji, Christmas/New Year/Halloween cards and badges, exact holiday/date/icon parity and annual rollover, Tune To, images/import/export, weekday options, ESPN teams, capped animation, colors, saved settings, renderer preview, preview off, live output, Player/Remote status cards and Stop control, playback pause/delayed return across MultiSync song gaps, one-shot command, scene migration/duplication/deletion/duration/order, manual hold and day/night cycles, drag layers, marquee pass-through, text outline/shadow parity, crisp/smooth fonts and independent sizing, 390/320px light theme.');
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1);});
