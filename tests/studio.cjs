const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const fs=require('node:fs');
(async()=>{
  const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1440,height:970}}),errors=[];
  page.on('pageerror',e=>{errors.push(e.message);console.error(e.stack);});page.setDefaultTimeout(7000);
  const api='http://127.0.0.1:9801/plugin.php?plugin=clock-plugin-fpp&page=clock-api.php&nopage=1';
  const $=id=>page.locator('#tc-'+id),studio=key=>page.locator('[data-studio="'+key+'"]');
  async function call(action,extra={}){const v=await (await page.request.post(api,{data:{action,...extra}})).json();assert(v.ok,v.error);return v.data;}
  const config=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',[
    'import json','from clock.config import default_config,validate,widget',
    "a=widget('weekdays',96,3,26,10,id='day',weekdayMode='current',weekdayFormat='short',font='pixel24x32',textEffect='both')",
    "b=widget('weekday',91,2,28,12,id='other',weekdayMode='current',weekdayFormat='short',font='sansBold',color='#00ff00')",
    "c=widget('countdown',0,15,128,49,id='holiday',countdownPreset='christmas',countdownStyle='card',format='days',countdownTitle='CHRISTMAS',target='2032-12-25T00:00:00Z')",
    "d=widget('scoreboard',0,0,128,64,id='board',scoreboardLayout='adaptive',scoreboardLeague='nfl')",
    "print(json.dumps(validate(dict(default_config(),enabled=False,model='LED Panels',brightness=100,widgets=[a,c],scenes=[dict(id='a'),dict(id='b',widgets=[b]),dict(id='c',widgets=[d])]))))"
  ].join('\n')],{encoding:'utf8'}));
  async function pick(id,x,y){
    const box=page.locator('.tc-widget[data-id="'+id+'"]');
    await box.scrollIntoViewIfNeeded();const rect=await box.boundingBox();
    await page.mouse.click(rect.x+x*rect.width,rect.y+y*rect.height);
  }
  async function save(){
    await $('save').click();await $('unsaved').waitFor({state:'hidden'});
    return (await call('get')).config;
  }
  try{
    await call('stop');await call('save',{config});
    await page.goto('http://127.0.0.1:9801/plugin.php?page=editor.php');
    await $('canvas').scrollIntoViewIfNeeded();
    await page.waitForFunction(()=>document.querySelector('#tc-preview-caption').textContent.includes('128 × 64'));
    await pick('day',.5,.5);await $('studio-open').click();
    await page.locator('.tc-days canvas').first().waitFor();
    await studio('w').fill('27');await studio('font').selectOption('pixel');
    await page.getByText(/Match across scenes/).click();
    await page.getByLabel('All matching layers').check();
    await page.getByText('Fit all 7 days at one height').click();
    const height=Number(await studio('fontSize').inputValue());assert(height>0&&height<=8);
    await $('studio').screenshot({path:'docs/panel-designer-studio.png'});
    const snapshot=await page.evaluate(()=>{
      const canvas=document.createElement('canvas');canvas.width=5;canvas.height=2;
      const ink=canvas.getContext('2d');ink.fillStyle='#ab3456';ink.fillRect(1,0,3,1);
      return TurtleStudio.svg(canvas,[1,0,4,2]);
    });
    assert.match(snapshot,/viewBox="0 0 4 2"/);assert.match(snapshot,/#ab3456/);
    assert.match(snapshot,/M0 0h3v1H0Z/);assert.doesNotMatch(snapshot,/<text|<script/);
    await $('studio').locator('.tc-primary').click();
    await $('undo').click();
    await pick('day',.5,.5);
    assert.equal(await page.locator('[data-prop=w]').inputValue(),'26');
    await $('redo').click();
    const stored=await save(),other=stored.scenes[1].widgets[0];
    assert.equal(stored.widgets[0].w,27);assert.equal(other.w,28);assert.equal(other.x,91);
    assert.equal(other.font,'pixel');assert.equal(other.fontSize,height);assert.equal(other.textSizing,'height');assert.equal(other.color,'#00ff00');
    await pick('day',.5,.5);await $('studio-open').click();
    await studio('fontSize').fill('24');await page.keyboard.press('Escape');
    assert.equal(await page.locator('[data-prop="fontSize"]').first().inputValue(),String(height));
    await $('scale-text').evaluate(node=>{node.checked=true;});
    const handle=page.locator('.tc-widget[data-id="day"] .tc-handle');
    await handle.scrollIntoViewIfNeeded();
    const tip=await handle.boundingBox(),day=await page.locator('.tc-widget[data-id="day"]').boundingBox();
    await page.mouse.move(tip.x+tip.width/2,tip.y+tip.height/2);
    await page.mouse.down();await page.mouse.move(tip.x+tip.width/2,tip.y+tip.height/2+day.height/2,{steps:4});await page.mouse.up();
    const larger=Number(await page.locator('[data-prop=h]').inputValue());
    assert.ok(larger>10);
    assert.equal(Number(await page.locator('[data-prop=fontSize]').first().inputValue()),Math.round(height*larger/10));
    await $('undo').click();await pick('day',.5,.5);
    if(fs.existsSync('/usr/bin/ots-sanitize')){
      await $('studio-open').click();
      await $('studio').locator('input[type=file]').setInputFiles('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf');
      await page.waitForFunction(()=>document.querySelector('[data-studio=font]').value.startsWith('os_'));
      await page.waitForFunction(()=>document.querySelector('.tc-studio-readout').textContent.includes('px'));
      assert.equal(await page.locator('.tc-studio-error').innerText(),'');
      await $('studio').locator('.tc-primary').click();
      assert.match((await save()).widgets[0].font,/^os_/);
    }
    for(const [x,y,part] of [[.61,.11,'title'],[.62,.43,'value'],[.69,.9,'caption'],[.15,.5,'icon']]){
      await pick('holiday',x,y);
      assert.equal(await $('text-sections').locator('[data-prop=part]').inputValue(),part);
      assert(await $('highlight').isVisible());
    }
    await pick('holiday',.61,.11);await $('studio-open').click();
    await $('studio').getByRole('button',{name:'Cancel'}).click();
    await $('property-tabs').locator('[data-tab=type]').click();assert.equal(await $('highlight').isVisible(),false);
    await $('property-tabs').locator('[data-tab=parts]').click();await $('highlight').waitFor();
    await $('studio-open').click();
    await studio('fontSize').fill('6');
    await page.waitForFunction(()=>document.querySelector('.tc-studio-readout').innerText.endsWith('Fixed · 6 px'));
    await studio('text').fill('LIGHTS');await $('studio').locator('.tc-primary').click();
    assert.equal((await save()).widgets[1].textStyles.title.text,'LIGHTS');
    await page.locator('[data-scene="c"]').click();await pick('board',.52,.3);
    await $('show-stats').click();await $('game-stats').waitFor();
    await $('game-stats').getByLabel('Timeouts by team').uncheck();
    await $('game-stats').getByLabel('Table of quarters').last().uncheck();
    const board=(await save()).widgets[0];
    assert.equal(board.scoreboardTimeouts,false);assert.equal(board.scoreboardPeriods,false);
    const periodCells=await page.evaluate(board=>{
      const canvas=document.createElement('canvas'),metrics={id:board.id,cells:new Map(),part:'periods'};
      const w={...board,scoreboardGame:'end',scoreboardPeriods:true,scoreboardLogos:false};
      const away={id:'1',abbreviation:'ATL',score:'10',lines:[7,3,0,0]};
      const home={id:'2',abbreviation:'CLE',score:'14',lines:[0,7,7,0],winner:true};
      const g={id:'end',date:new Date().toISOString(),state:'post',detail:'Final',period:4,away,home,info:{}};
      TurtleRenderer.draw(canvas,{width:128,height:64,widgets:[w],brightness:100,background:'#000'},Date.now(),{},'UTC',{nfl:[g]},1,null,metrics);
      return metrics.cells.get(w.id).filter(c=>c.part==='periods').map(c=>[c.text,c.height]);
    },board);
    assert.deepEqual(periodCells,[['Q1',7],['Q2',7],['Q3',7],['Q4',7]]);
    assert.deepEqual(errors,[]);
    console.log('PASS Text studio cross-scene matching, cancel, countdown click targets and adaptive game controls');
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
