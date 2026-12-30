// Clock controls in the same FPP web fixture as the rest of the editor tests.
const {chromium}=require('playwright');
const {execFileSync}=require('node:child_process');
const assert=require('node:assert/strict');
(async()=>{
  const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1500,height:960}}),errors=[];
  page.on('pageerror',e=>{errors.push(e.message);console.error(e.stack);});page.setDefaultTimeout(8000);
  const api='http://127.0.0.1:9801/plugin.php?plugin=clock-plugin-fpp&page=clock-api.php&nopage=1';
  const $=id=>page.locator('#tc-'+id),studio=key=>page.locator('[data-studio="'+key+'"]');
  const prop=(name,section='props-content')=>$(section).locator('[data-prop="'+name+'"]');
  const tab=name=>$('property-tabs').locator('[data-tab="'+name+'"]').click();
  async function call(action,extra={}){
    const v=await (await page.request.post(api,{data:{action,...extra}})).json();assert(v.ok,v.error);return v.data;
  }
  const config=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',[
    'import json','from clock.config import default_config,validate,widget',
    "w=widget('clock',4,14,124,31,id='clockface',font='serif',textEffect='both',textDepth=2,shadowX=5)",
    "print(json.dumps(validate(dict(default_config(),enabled=False,model='LED Panels',brightness=100,widgets=[w]))))"
  ].join('\n')],{encoding:'utf8'}));
  const period=$('periods').locator('button');
  async function save(){
    await $('save').click();await $('unsaved').waitFor({state:'hidden'});return (await call('get')).config.widgets[0];
  }
  const original=(await call('get')).config;
  try{
    const response=await page.request.get(api.replace('clock-api.php','font.php')+'&font=serif');
    assert.equal(response.status(),200);
    assert.match(response.headers()['x-turtle-small-grid'],/^[0-9,]*;[0-9,]*$/);
    await call('stop');await call('save',{config});
    await page.goto('http://127.0.0.1:9801/plugin.php?page=editor.php');
    await $('canvas').scrollIntoViewIfNeeded();
    await page.waitForFunction(()=>document.querySelector('#tc-preview-caption').textContent.includes('128 × 64'));
    await $('stacked').check();assert(await $('property-tabs').isHidden());assert.match(await $('view-mode').textContent(),/Tabs off/);
    await $('stacked').uncheck();
    await page.locator('.tc-widget[data-id="clockface"]').click();
    await tab('content');
    await $('props-content').locator('.tc-date-info').click();
    assert.match(await $('props-content').locator('.tc-date-legend').textContent(),/%a short weekday/);
    await prop('clockDateFormat').fill('%Y %% %b %d');
    await prop('clockShowDate').check();await prop('clockDatePosition').selectOption('top');
    await prop('clockShowWeather').check();await prop('clockWeatherPosition').selectOption('left');
    await prop('clockShowAmPm').check();await period.waitFor();
    assert.equal(await prop('clockAmPmPosition').inputValue(),'inline');
    await period.click();
    assert.equal(await prop('part','text-sections').inputValue(),'ampm');
    await prop('fontSize','text-sections').fill('8');
    await $('studio-open').click();await studio('fontSize').waitFor();
    assert.equal(await studio('fontSize').inputValue(),'8');
    await studio('clockAmPmPosition').selectOption('bottomRight');
    await $('studio').getByText('Cancel',{exact:true}).click();
    assert.equal(await prop('clockAmPmPosition','text-sections').inputValue(),'inline');
    await $('studio-open').click();
    await studio('clockAmPmPosition').selectOption('topRight');
    await studio('partWidth').fill('16');await studio('partHeight').fill('10');
    await $('studio').getByText('Apply',{exact:true}).click();
    await period.scrollIntoViewIfNeeded();
    const a=await period.boundingBox(),p=await $('canvas').boundingBox();
    await page.mouse.move(a.x+a.width/2,a.y+a.height/2);await page.mouse.down();
    await page.mouse.move(p.x+p.width*.13,p.y+p.height*.86,{steps:8});await page.mouse.up();
    await prop('clockAmPmX','text-sections').waitFor();
    const saved=await save();
    assert.equal(saved.clockAmPmPosition,'free');
    assert.equal(saved.clockDatePosition,'top');assert.equal(saved.clockWeatherPosition,'left');
    assert.equal(saved.textStyles.ampm.fontSize,8);
    assert.deepEqual([saved.textStyles.ampm.partWidth,saved.textStyles.ampm.partHeight],[16,10]);
    assert.deepEqual([saved.x,saved.y,saved.w,saved.h],[4,14,124,31]);
    assert(saved.clockAmPmY>44&&saved.clockAmPmY+saved.textStyles.ampm.partHeight<=64);
    // The editor suspends preview rendering when Save scrolls the canvas offscreen.
    await page.reload();
    await page.waitForFunction(()=>document.querySelector('#tc-dimensions').textContent.includes('128 × 64'));
    await $('canvas').scrollIntoViewIfNeeded();
    await period.waitFor();await period.click();
    assert.equal(await $('context-part').textContent(),'AM / PM');
    assert.equal(await prop('partWidth','text-sections').inputValue(),'16');
    await $('studio-open').click();
    await page.waitForFunction(()=>document.querySelector('.tc-studio-readout')?.textContent.includes('16 × 10'));
    await $('studio').getByText('Cancel',{exact:true}).click();
    await $('layers').locator('.tc-layer-select').first().click();
    await $('layers').getByRole('button',{name:'Edit AM / PM',exact:true}).click();
    assert.equal(await $('context-part').textContent(),'AM / PM');
    assert.equal(await prop('fontSize','text-sections').inputValue(),'8');
    await tab('content');await prop('clockShowAmPm').uncheck();assert.equal(await period.count(),0);
    await prop('clockShowAmPm').check();await period.waitFor();assert.equal(await period.count(),1);
    await prop('clockAmPmPosition').selectOption('inline');
    assert.equal((await save()).clockAmPmPosition,'inline');
    assert.deepEqual(errors,[]);
    console.log('PASS clock parts, date codes, caption positions, drag, independent type, persistence and studio cancel/apply');
  }catch(error){
    console.error('Selection',await $('context-part').textContent(),await page.locator('.tc-studio-readout').allTextContents(),await page.locator('.tc-studio-error').allTextContents());
    console.error('Clock preview',await $('message').textContent(),await $('preview-caption').textContent(),errors);
    throw error;
  }finally{
    try{await call('save',{config:original});}finally{await browser.close();}
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
