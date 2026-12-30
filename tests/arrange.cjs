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
    for(const state of ['kickReturn','fieldGoal','rush','kickoff']){
      await sample(state).click();await wait(state);
      assert(await scrub(1),state+' field');
      if(state==='kickReturn')await $('preview-wrap').screenshot({path:'docs/panel-designer-plays.png'});
      assert.equal(await scrub(7),false,state+' restores stats');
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
    assert.deepEqual(errors,[]);
    console.log('PASS editor-only play previews, receiver states and live-data reset');
  }catch(e){
    console.error('Editor status',await $('message').textContent(),await $('play-status').textContent(),await $('arrange-hint').textContent(),errors);
    throw e;
  }finally{
    try{await call('save',{config:original});}finally{await browser.close();}
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
