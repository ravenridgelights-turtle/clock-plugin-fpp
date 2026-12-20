const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');

(async()=>{
  const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),args:['--no-sandbox']});
  const context=await browser.newContext({viewport:{width:1540,height:1240},timezoneId:'America/Los_Angeles'});
  const page=await context.newPage(),errors=[],requests=[];
  const api='http://127.0.0.1:9801/plugin.php?plugin=clock-plugin-fpp&page=clock-api.php&nopage=1';
  const input=id=>page.locator('#tc-'+id);
  const payload=req=>req.method()==='POST'&&req.url().includes('clock-api.php')?req.postDataJSON():{};
  const result=()=>page.waitForResponse(r=>payload(r.request()).action==='preview');
  async function call(action,extra={}){
    const r=await context.request.post(api,{data:{action,...extra}}),v=await r.json();
    assert.equal(v.ok,true,v.error);return v.data;
  }
  const fixture=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',[
    'import json','from clock.config import default_config,validate,widget',
    "print(json.dumps(validate(dict(default_config(),enabled=False,model='LED Panels',brightness=100,timezone='America/New_York',",
    "birthdays=[dict(id='b',name='Test',date='05-11')],widgets=[",
    "widget('scoreboard',0,0,128,48,id='game',scoreboardLeague='nfl',scoreboardTeam='22',scoreboardLogos=False),",
    "widget('temperature',0,48,48,16,id='temp'),widget('clock',48,48,80,16,id='clock')]))))"
  ].join('\n')],{encoding:'utf8'}));
  page.on('pageerror',e=>errors.push(e.message));
  page.on('request',req=>{const p=payload(req);if(p.action)requests.push(p);});
  try{
    await context.request.post('http://127.0.0.1:9800/fixture/fpp',{data:{status:{status:0,status_name:'idle',current_sequence:''}}});
    const before=(await call('save',{config:fixture})).config;
    await page.addInitScript(()=>localStorage.setItem('tc-stacked','true'));
    await page.goto('http://127.0.0.1:9801/plugin.php?plugin=clock-plugin-fpp&page=editor.php');
    await page.waitForFunction(()=>document.getElementById('tc-dimensions').textContent.includes('128 × 64'));
    await input('preview-wrap').scrollIntoViewIfNeeded();
    await page.waitForFunction(()=>document.getElementById('tc-preview-caption').textContent.includes('128 × 64'));
    await input('sim').locator('summary').click();
    await input('sim-date').selectOption('custom');
    await input('sim-local').fill('2026-12-25T12:00');
    await input('sim-weather').selectOption('73');await input('sim-temp').fill('28');
    await input('sim-game').selectOption('live');await input('sim-period').fill('3');
    await input('sim-away').fill('21');
    const response=result();
    await input('sim-apply').click();
    const sample=await (await response).json();assert(sample.ok,sample.error);
    assert.equal(sample.data.weather.temp,28);
    assert.equal(sample.data.timestamp,Date.parse('2026-12-25T17:00Z')/1000);
    assert.equal(sample.data.sports.nfl[0].period,3);
    assert.equal(sample.data.sports.nfl[0].away.score,'21');
    await page.waitForFunction(()=>document.getElementById('tc-preview-caption').textContent.includes('Frozen'));
    await input('preview-time').evaluate(el=>{el.value='1.2';el.dispatchEvent(new Event('input'));});
    const comparison=result();
    await input('output-preview').dblclick();
    const measured=await(await comparison).json();assert(measured.ok,measured.error);
    assert.equal(measured.data.timestamp,sample.data.timestamp);
    assert.deepEqual(measured.data.weather,sample.data.weather);
    assert.deepEqual(measured.data.sports,sample.data.sports);
    await input('actual-wrap').waitFor({state:'visible'});
    assert.match(await input('actual-info').textContent(),/1\.20 s/);
    await input('actual').evaluate(image=>image.decode());
    assert.equal(await input('actual').evaluate(image=>image.naturalWidth),128);
    assert.equal(await input('estimate').evaluate(c=>c.getContext('2d').getImageData(0,0,c.width,c.height).data.some((v,i)=>i%4!==3&&v>0)),true);
    await input('actual-wrap').screenshot({path:'docs/panel-designer-comparison.png'});
    await input('actual-close').click();
    await input('preview-wrap').scrollIntoViewIfNeeded();
    await input('sim-clear').click();
    assert.equal(await input('sim-status').textContent(),'');
    assert.deepEqual((await call('get')).config,before);
    assert.equal(requests.filter(p=>p.action==='preview').length,2);
    assert(!requests.some(p=>['save','start','play_scene','play_scenes'].includes(p.action)));
    let release;
    const gate=new Promise(resolve=>release=resolve);
    await page.route('**/plugin.php?**',async route=>{
      if(payload(route.request()).compare)await gate;
      await route.continue();
    });
    const delayed=page.waitForRequest(req=>payload(req).compare===true);
    await input('output-preview').click();await delayed;
    const stale=result();await input('show-preview').uncheck();release();
    await stale;await page.waitForTimeout(250);
    assert.equal(await input('actual-wrap').isVisible(),false);
    const copy=structuredClone(before);
    copy.scenes[0].widgets[0].font='os_111111111111';
    copy.scenes[0].widgets[0].fontFamily='Missing family';
    copy.scenes[0].widgets[0].fontStyle='italic';
    copy.scenes[0].widgets[1].newerField=true;
    await input('import').setInputFiles({name:'merge.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(copy))});
    await input('import-review').waitFor({state:'visible'});
    assert.match(await input('import-issues').textContent(),/Missing family/);
    assert.match(await input('import-issues').textContent(),/newerField/);
    assert.match(await input('import-issues').textContent(),/saved scene/);
    await input('import-issues').locator('select').selectOption('compact');
    await input('import-merge').click();
    await page.waitForFunction(()=>document.querySelectorAll('#tc-scene-tabs [role="tab"]').length===2);
    assert.deepEqual((await call('get')).config,before,'Merging should leave the saved layout untouched');
    await input('save').click();
    await input('unsaved').waitFor({state:'hidden'});
    const merged=(await call('get')).config;
    assert.equal(merged.scenes.length,2);assert.equal(merged.birthdays.length,1);
    assert.equal(merged.scenes[1].widgets[0].font,'compact');
    assert.notEqual(merged.scenes[0].widgets[0].id,merged.scenes[1].widgets[0].id);
    assert.equal(merged.scenes[0].widgets[0].font,before.widgets[0].font);
    assert.deepEqual(errors,[]);
    console.log('PASS explicit preview: frozen panel time, shared test inputs, one comparison and discarded hidden response');
  }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
