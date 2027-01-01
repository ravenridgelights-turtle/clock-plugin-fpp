// Interactive checks over the real PHP bridge. All configuration here is synthetic.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
(async()=>{
  const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1580,height:1120}}),errors=[],requests=[];
  page.on('pageerror',e=>{errors.push(e.message);console.error(e.stack);});
  page.setDefaultTimeout(9000);
  const api='http://127.0.0.1:9801/plugin.php?plugin=clock-plugin-fpp&page=clock-api.php&nopage=1';
  const $=id=>page.locator('#tc-'+id),layer=id=>page.locator('.tc-widget[data-id="'+id+'"]');
  const payload=req=>req.method()==='POST'&&req.url().includes('clock-api.php')?req.postDataJSON():{};
  page.on('request',req=>{const p=payload(req);if(p.action)requests.push(p.action);});
  async function call(action,extra={}){
    const v=await (await page.request.post(api,{data:{action,...extra}})).json();assert(v.ok,v.error);return v.data;
  }
  const [config,football]=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',`
import json
from clock.config import default_config,validate,widget
def layout(widgets):
    return validate(dict(default_config(),enabled=False,model='LED Panels',brightness=100,widgets=widgets))
w=[widget('text',x,y,16,10,id=k,text=k.upper(),name=k.upper()) for k,x,y in [('red',8,8),('blue',31,29),('gold',88,43)]]
w.append(widget('line',0,61,128,2,id='fixed',locked=True))
b=widget('scoreboard',0,0,128,64,id='football',scoreboardLayout='adaptive',scoreboardLeague='ncaaf',scoreboardTopClock=True)
print(json.dumps([layout(w),layout([b])]))
`],{encoding:'utf8'}));
  async function load(c){
    await call('stop');await call('save',{config:c});
    await page.goto('http://127.0.0.1:9801/plugin.php?page=editor.php');
    await $('canvas').scrollIntoViewIfNeeded();
    await page.waitForFunction(()=>document.getElementById('tc-preview-caption').textContent.includes('128 × 64'));
  }
  async function save(){
    await $('save').click();await $('unsaved').waitFor({state:'hidden'});
    return (await call('get')).config.widgets;
  }
  async function scrub(seconds){
    await $('preview-time').evaluate((el,n)=>{el.value=n;el.dispatchEvent(new Event('input',{bubbles:true}));},seconds);
    return $('canvas').evaluate(c=>{
      const a=c.getContext('2d').getImageData(0,0,128,64).data;
      for(let i=0;i<a.length;i+=4)if(a[i]===255&&a[i+1]===124&&a[i+2]===44)return true;
      return false;
    });
  }
  async function rotationPixels(){
    // Compare every degree against the service, using opaque unique source
    // pixels so sampling a neighboring pixel is visible even within a letter.
    const layouts=[[128,64,13,27,100,9],[64,32,1,0,60,6],[128,64,0,0,128,64],[96,48,4,42,89,1],
      [64,32,30,17,4,3],[57,31,32,6,25,23],[128,64,55,21,32,24],[256,128,109,60,143,57]];
    const expected=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',`
from PIL import Image
from clock.layers import place
import json,sys,zlib
results=[]
for width,height,x,y,w,h in json.load(sys.stdin):
    tile=Image.frombytes('RGBA',(w,h),bytes(255 if i%4==3 else (i*29+93)%256 for i in range(w*h*4)))
    for angle in range(-180,181):
        image=Image.new('RGBA',(width,height))
        place(image,tile,dict(x=x,y=y,widgetAngle=angle))
        results.append(zlib.crc32(image.tobytes()))
print(json.dumps(results))
`],{input:JSON.stringify(layouts),encoding:'utf8'}));
    const actual=await page.evaluate(layouts=>{
      const crc=new Uint32Array(256);
      for(let i=0;i<256;i++){
        let v=i;
        for(let b=0;b<8;b++)v=(v>>>1)^((v&1)?0xedb88320:0);
        crc[i]=v;
      }
      const surface=(width,height)=>{
        const canvas=document.createElement('canvas');
        canvas.width=width;canvas.height=height;
        return canvas.getContext('2d',{willReadFrequently:true});
      };
      const results=[];
      for(const [width,height,x,y,w,h] of layouts){
        const tile=surface(w,h),frame=surface(width,height),pixels=tile.createImageData(w,h);
        for(let i=0;i<pixels.data.length;i++)pixels.data[i]=i%4===3?255:(i*29+93)%256;
        tile.putImageData(pixels,0,0);
        for(let angle=-180;angle<=180;angle++){
          frame.clearRect(0,0,width,height);
          TurtleLayers.place(frame,tile.canvas,{x,y,widgetAngle:angle});
          const data=frame.getImageData(0,0,width,height).data;
          let v=-1;
          for(let i=0;i<data.length;i++)v=crc[(v^data[i])&255]^(v>>>8);
          results.push((v^-1)>>>0);
        }
      }
      return results;
    },layouts);
    assert.equal(actual.length,expected.length);
    actual.forEach((v,i)=>assert.equal(v,expected[i],'Rotation '+(i%361-180)+'° on '+layouts[Math.floor(i/361)].join(',')));
    console.log('PASS '+actual.length+' whole-widget rotations at every degree, including narrow boxes and panel edges');
  }
  const original=(await call('get')).config;
  try{
    await load(config);
    await layer('red').click();await layer('blue').click({modifiers:['Shift']});
    assert(await $('space-x').isDisabled());
    await layer('gold').click({modifiers:['Control']});
    assert(await $('angle').isDisabled());
    await $('space-x').click();await $('align-y').click();await $('center-both').click();
    await $('mirror-x').click();
    const arranged=await save();
    assert.deepEqual(arranged.map(w=>w.x),[96,56,16,0]);
    assert.deepEqual(arranged.map(w=>w.y),[27,27,27,61]);
    assert.deepEqual(arranged.map(w=>w.layerFlipX),[true,true,true,false]);
    await $('layers').locator('[data-sort-id="fixed"] .tc-layer-select').click();
    assert(await $('mirror-y').isDisabled());
    await layer('blue').click();
    assert.equal(await layer('blue').locator('.tc-rotate:visible').count(),4);
    await $('preview-wrap').scrollIntoViewIfNeeded();
    await $('preview-wrap').screenshot({path:'docs/panel-designer-arrange.png'});
    const arrow=layer('blue').locator('.tc-turn-nw');
    await arrow.scrollIntoViewIfNeeded();
    const a=await arrow.boundingBox(),r=await layer('blue').boundingBox();
    const x=a.x+a.width/2,y=a.y+a.height/2,cx=r.x+r.width/2,cy=r.y+r.height/2;
    await page.mouse.move(x,y);await page.mouse.down();await page.keyboard.down('Shift');
    await page.mouse.move(cx-(y-cy),cy+(x-cx),{steps:12});
    assert.equal(await $('angle-readout').textContent(),'90°');
    await page.mouse.up();await page.keyboard.up('Shift');
    assert(await $('angle-readout').isHidden());
    assert.equal(await $('angle').inputValue(),'90');
    await $('reset-angle').click();
    assert.equal(await $('angle').inputValue(),'0');
    await $('angle').fill('37');await $('angle').press('Enter');
    assert.equal(await $('angle').inputValue(),'37');
    await $('mirror-y').click();
    assert.equal(await $('angle').inputValue(),'-37');
    await layer('blue').click();
    await page.keyboard.press('Control+c');assert(await $('paste').isEnabled());
    await $('layer-search').focus();
    assert(await $('layer-search').evaluate(el=>el.dispatchEvent(new KeyboardEvent('keydown',{key:'v',ctrlKey:true,bubbles:true,cancelable:true}))));
    assert.equal(await $('layer-count').textContent(),'4');
    await layer('blue').focus();await page.keyboard.press('Control+v');
    await page.waitForFunction(()=>document.getElementById('tc-layer-count').textContent==='5');
    const pasted=await save();
    assert.notEqual(pasted[4].id,pasted[1].id);
    assert.equal(pasted[4].widgetAngle,-37);
    assert.deepEqual([pasted[4].x,pasted[4].y],[58,29]);
    assert(pasted[4].layerFlipY&&pasted[4].layerFlipX);
    console.log('PASS selection, spacing, centering, mirrors, corner rotation, angle entry and Ctrl+C/V');
    await load(football);await layer('football').click();
    const sample=state=>$('play-choices').locator('[data-play="'+state+'"]');
    const wait=state=>page.waitForFunction(s=>document.querySelector('[data-play="'+s+'"]').getAttribute('aria-pressed')==='true',state);
    requests.length=0;
    for(const state of ['kickReturn','fieldGoal','rush','kickoff','pass','puntReturn','penalty','playPenalty','interception','touchdown']){
      const response=page.waitForResponse(r=>payload(r.request()).sampleSports?.state===state);
      await sample(state).click();await wait(state);
      const {sceneStart,duration}=(await (await response).json()).data.sports._replays.football;
      const end=sceneStart+duration;
      assert(await scrub(1),state+' field');
      if(state==='kickReturn')await $('preview-wrap').screenshot({path:'docs/panel-designer-plays.png'});
      // Flags stay on the field through the last caption, after any preceding play.
      if(state==='penalty'||state==='playPenalty'){
        assert(duration>=(state==='playPenalty'?12:8),state+' leaves time for flag details');
        assert(await scrub(end-0.1),state+' stays visible through the last caption');
      }
      assert.equal(await scrub(end),false,state+' restores stats at the end of its replay');
    }
    for(const state of ['timeout','gameWeather']){
      await sample(state).click();await wait(state);
      assert.equal(await scrub(1),false,state+' has no moving ball');
    }
    await sample('half').click();await wait('half');
    assert(await $('play-receiver').isVisible());
    for(const choice of ['likely','unknown','confirmed']){
      const next=page.waitForResponse(r=>payload(r.request()).sampleSports?.receiver===choice);
      await $('play-receiver').selectOption(choice);
      const result=await (await next).json();
      assert(result.ok,result.error);
      const game=result.data.sports._delayed.football.ncaaf[0];
      assert.equal(!!game.receiver,choice!=='unknown');
      assert.equal(!!game.projected,choice==='likely');
      await page.waitForFunction(()=>!document.getElementById('tc-play-status').textContent.includes('Loading'));
    }
    await $('play-clear').click();
    assert(await $('play-clear').isHidden());assert(await $('unsaved').isHidden());
    assert(!requests.some(k=>['save','start','play','stop','command'].includes(k)));
    await rotationPixels();
    assert.deepEqual(errors,[]);
    console.log('PASS editor-only play previews, receiver states and live-data reset');
  }catch(e){
    console.error('Editor status',await $('message').textContent(),await $('play-status').textContent(),await $('arrange-hint').textContent(),errors);
    throw e;
  }finally{
    try{await call('save',{config:original});}finally{await browser.close();}
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
