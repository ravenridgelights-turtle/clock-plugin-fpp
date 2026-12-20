const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {execFileSync}=require('node:child_process');

(async()=>{
  const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),args:['--no-sandbox']});
  const context=await browser.newContext({viewport:{width:1560,height:1080}}),page=await context.newPage(),errors=[];
  page.on('pageerror',e=>errors.push(e.message));page.on('dialog',d=>d.accept());
  const root=path.join(__dirname,'..'),api='http://127.0.0.1:9801/plugin.php?plugin=clock-plugin-fpp&page=clock-api.php&nopage=1';
  async function call(action,extra={}){const r=await context.request.post(api,{data:{action,...extra}}),v=await r.json();assert.equal(v.ok,true,v.error);return v.data;}
  async function until(fn,timeout=8000){const end=Date.now()+timeout;while(Date.now()<end){if(await fn())return;await new Promise(r=>setTimeout(r,100));}throw new Error('Widget-transition condition timed out');}
  const fixture=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',`
import json
from clock.config import default_config,validate,widget
c=validate(dict(default_config(),enabled=False,model='LED Panels',brightness=100,timezone='UTC',animationFPS=2,widgets=[widget('text',2,2,90,32,id='title',text='MERRY',font='pixel',fontSize=14,textDepth=2,color='#ffe3a1'),widget('text',97,2,29,12,id='weather',text='37F',color='#ffffff')]))
print(json.dumps(c))
`],{cwd:root,encoding:'utf8'}));
  try{
    await call('stop');await call('save',{config:fixture});
    await page.addInitScript(()=>localStorage.setItem('tc-stacked','true'));
    await page.goto('http://127.0.0.1:9801/plugin.php?plugin=clock-plugin-fpp&page=editor.php');
    await page.waitForFunction(()=>document.getElementById('tc-dimensions').textContent.includes('128 × 64'));
    await page.locator('#tc-layers [data-sort-id="title"] .tc-layer-select').click();
    // Test all transition types in both directions on odd pixel dimensions.
    const kinds=await page.evaluate(()=>Object.keys(TurtleEffects.labels('in')).filter(n=>n!=='none')),cases=[];
    const configFor=values=>({...fixture,background:'#130818',widgets:[{...fixture.widgets[0],...values,x:2,y:2,w:61,h:31},{...fixture.widgets[1]}]});
    for(const kind of kinds)for(const side of ['in','out'])for(const progress of [.25,.5,.75]){
      const elapsed=side==='in'?2*progress:8-2*progress;
      cases.push({label:side+'/'+kind+'/'+progress,elapsed,duration:8,config:configFor({[side+'Transition']:kind,[side+'Seconds']:2,textSizing:'height',fontSize:14,background:'#111a20',transitionEase:'linear'})});
    }
    for(const motion of ['scrollLeft','scrollRight','scrollUp','scrollDown','flipHorizontal','flipVertical','spin'])for(const elapsed of [0,.5,1,2.5])for(const emoji of [false,true]){
      // Canvas stores premultiplied RGBA emoji edges. Two depth layers can
      // accumulate up to four channel levels of rounding versus Pillow. Keep
      // the stricter two-level check for all glyph geometry and transitions.
      cases.push({label:'3D text motion '+motion+'/'+elapsed+(emoji?' / color emoji':''),tolerance:emoji?4:2,elapsed,duration:8,config:configFor({text:emoji?'MERRY 🎄 89.3':'MERRY 89.3',textMotion:motion,motionPeriod:4,motionSpeed:16,motionGap:12,depthColor:'#bb1744',textSizing:'height',fontSize:14,background:''})});
    }
    for(const elapsed of [0,.5,1,2,3,4,5,6,8])cases.push({label:'independent delayed fade '+elapsed,elapsed,duration:8,config:configFor({startDelay:2,displaySeconds:4,inTransition:'fade',inSeconds:1,outTransition:'fade',outSeconds:1})});
    const expected=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',`
import io,base64,json,sys
from clock.config import validate
from clock.render import render
result=[]
for row in json.load(sys.stdin):
 out=io.BytesIO();render(validate(row['config']),1797080400,animation_time=row['elapsed'],scene_duration=row['duration']).save(out,'PNG');result.append(base64.b64encode(out.getvalue()).decode())
json.dump(result,sys.stdout)
`],{input:JSON.stringify(cases),cwd:root,encoding:'utf8',maxBuffer:4*1024*1024}));
    for(let i=0;i<cases.length;i++){
      const result=await page.evaluate(async({test,png})=>{
        await TurtleRenderer.loadEmoji(test.config,1797080400000,'UTC');
        const im=await new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);im.onerror=reject;im.src='data:image/png;base64,'+png;});
        const actual=document.createElement('canvas');TurtleRenderer.draw(actual,test.config,1797080400000,{},'UTC',{},test.elapsed,test.duration);
        const native=document.createElement('canvas');native.width=128;native.height=64;native.getContext('2d').drawImage(im,0,0);
        const a=actual.getContext('2d').getImageData(0,0,128,64).data,b=native.getContext('2d').getImageData(0,0,128,64).data,tolerance=test.tolerance??2;let count=0;const differences=[];
        for(let j=0;j<a.length;j+=4)if(Math.abs(a[j]-b[j])>tolerance||Math.abs(a[j+1]-b[j+1])>tolerance||Math.abs(a[j+2]-b[j+2])>tolerance){count++;if(differences.length<12)differences.push([j/4%128,Math.floor(j/4/128),Array.from(a.slice(j,j+4)),Array.from(b.slice(j,j+4))]);}
        return {count,differences,...(count?{actual:actual.toDataURL(),native:native.toDataURL()}: {})};
      },{test:cases[i],png:expected[i]});
      if(result.count){console.log('TRANSITION_PIXEL_MISMATCH '+JSON.stringify({label:cases[i].label,count:result.count,differences:result.differences}));for(const key of ['actual','native'])fs.writeFileSync(path.join(root,'docs/panel-designer-transition-'+key+'.png'),Buffer.from(result[key].split(',')[1],'base64'));}
      assert.equal(result.count,0,'Preview/native pixels: '+cases[i].label);
    }
    // Change and persist every new control through the real PHP/socket bridge.
    await page.locator('#tc-properties summary').filter({hasText:'Widget transitions'}).click();
    await page.locator('[data-prop="inTransition"]').selectOption('fly');
    await page.locator('[data-prop="inSeconds"]').fill('2.5');
    await page.locator('[data-prop="outTransition"]').selectOption('fade');
    await page.locator('[data-prop="outSeconds"]').fill('1.5');
    await page.locator('[data-prop="startDelay"]').fill('0.5');
    await page.locator('[data-prop="displaySeconds"]').fill('7.5');
    await page.locator('[data-prop="textMotion"]').selectOption('scrollLeft');
    await page.locator('[data-prop="motionSpeed"]').fill('15');await page.locator('[data-prop="motionGap"]').fill('8');
    await page.locator('#tc-save').click();await until(async()=>!(await page.locator('#tc-unsaved').isVisible()));
    let data=await call('get'),title=data.config.widgets.find(w=>w.id==='title'),weather=data.config.widgets.find(w=>w.id==='weather');
    assert.equal(title.inTransition,'fly');assert.equal(title.inSeconds,2.5);assert.equal(title.outTransition,'fade');assert.equal(title.outSeconds,1.5);assert.equal(title.startDelay,.5);assert.equal(title.displaySeconds,7.5);assert.equal(title.textMotion,'scrollLeft');assert.equal(title.motionSpeed,15);assert.equal(title.motionGap,8);
    assert.equal(weather.inTransition,'none');assert.equal(weather.outTransition,'none');
    // Scrubbing and replaying are local; they never change panel playback.
    await page.locator('#tc-preview-time').fill('3.5');assert.equal(await page.locator('#tc-preview-seconds').textContent(),'3.5 s');
    assert.equal((await call('get')).config.enabled,false);
    await page.locator('#tc-output-preview').click();await until(()=>page.locator('#tc-actual-wrap').isVisible());
    await page.locator('#tc-replay-preview').click();assert.ok(parseFloat(await page.locator('#tc-preview-seconds').textContent())<1);
    await page.locator('#tc-show-preview').uncheck();const off=await page.locator('#tc-canvas').evaluate(c=>c.toDataURL());await page.waitForTimeout(800);assert.equal(await page.locator('#tc-canvas').evaluate(c=>c.toDataURL()),off);
    await page.locator('#tc-show-preview').check();
    await page.locator('#tc-play-scene').click();await until(async()=>(await call('get')).status.state==='running');
    data=await call('get');assert.ok(data.scene.elapsed<2);await page.waitForTimeout(800);const elapsed=(await call('get')).scene.elapsed;assert.ok(elapsed>data.scene.elapsed);
    await call('stop');
    await page.reload();await page.waitForFunction(()=>document.getElementById('tc-dimensions').textContent.includes('128 × 64'));
    await page.locator('#tc-layers [data-sort-id="title"] .tc-layer-select').click();assert.equal(await page.locator('[data-prop="inTransition"]').inputValue(),'fly');assert.equal(await page.locator('[data-prop="inSeconds"]').inputValue(),'2.5');
    assert.deepEqual(errors,[]);
    console.log('PASS: four-direction 3D text scroll, horizontal/vertical flips and spin; all 18 In/Out transition choices match native pixels; per-widget timing/steady weather, saved settings, scene-age preview scrub/replay, preview-off and held scene playback.');
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1);});
