const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

(async()=>{
  const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),args:['--no-sandbox']});
  const context=await browser.newContext({viewport:{width:1560,height:1080}});
  const page=await context.newPage(),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.on('dialog',d=>d.accept());
  const api='http://127.0.0.1:9801/plugin.php?plugin=clock-plugin-fpp&page=clock-api.php&nopage=1';
  const call=async(action,extra={})=>{const r=await context.request.post(api,{data:{action,...extra}});const result=await r.json();assert.equal(result.ok,true,result.error);return result.data;};
  const fpp=async()=>await (await context.request.get('http://127.0.0.1:9800/fixture/fpp')).json();
  async function until(fn,timeout=8000){const end=Date.now()+timeout;while(Date.now()<end){if(await fn())return;await new Promise(r=>setTimeout(r,100));}throw new Error('Condition timed out');}
  try{
    // These routes live outside the clock. FPP must still serve them after it
    // auto-includes the plugin's reserved api.php without a local $settings.
    for(const route of ['/api/files/Sequences','/api/files/Logs','/api/settings/mode','/api/plugin']){
      const response=await context.request.get('http://127.0.0.1:9801'+route);
      assert.equal(response.status(),200,'Core API must remain available: '+route);
      await response.json();
    }
    await page.goto('http://127.0.0.1:9801/plugin.php?plugin=clock-plugin-fpp&page=editor.php');
    await page.waitForFunction(()=>document.getElementById('tc-dimensions').textContent.includes('128 × 64'));
    const detected=await call('discover');
    assert.deepEqual(detected.warnings,[],'Panel-only FPP must not produce an Other Outputs 404 warning');
    assert.equal(detected.panels[0].width,128);assert.equal(detected.panels[0].height,64);
    assert.equal(detected.models[0].panel.channelCount,24576,'Panel settings must match the live overlay');
    await page.locator('#tc-model').selectOption('LED Panels');
    await page.locator('#tc-sample').check();
    await page.locator('.tc-widget[data-id="clock"]').click();
    assert.equal(await page.locator('[data-prop="font"] option').count(),8);
    const selected=page.locator('.tc-widget[data-id="clock"]');
    const before=await selected.boundingBox();
    await page.mouse.move(before.x+before.width/2,before.y+before.height/2);
    await page.mouse.down();await page.mouse.move(before.x+before.width/2+20,before.y+before.height/2+12,{steps:5});await page.mouse.up();
    assert.ok(Number(await page.locator('[data-prop="x"]').inputValue())>21);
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
    await page.locator('#tc-preset').selectOption('bank');await page.locator('#tc-apply-preset').click();
    await page.locator('#tc-start').click();
    await until(async()=>(await fpp()).frames>0);
    assert.equal((await call('get')).status.state,'running');
    const statusPage=await context.newPage();await statusPage.goto('http://127.0.0.1:9801/index.php');
    await statusPage.locator('#tc-status').waitFor({state:'visible'});
    assert.match(await statusPage.locator('#tc-status').textContent(),/LED Panels/);
    await context.request.post('http://127.0.0.1:9800/fixture/fpp',{data:{status:{status:1,status_name:'playing',current_sequence:'Show.fseq'}}});
    await until(async()=>(await call('get')).status.state==='paused');
    assert.equal((await fpp()).model.isActive,0,'Playback must release the panel overlay');
    await context.request.post('http://127.0.0.1:9800/fixture/fpp',{data:{status:{status:0,status_name:'idle',current_sequence:''}}});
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
    await statusPage.locator('button').filter({hasText:'Stop clock'}).click();
    assert.deepEqual(errors,[],'Browser runtime errors');
    console.log('PASS: detect, drag, resize, eight fonts, colors, saved settings, renderer preview, preview off, live output, status panel, playback pause/resume, one-shot command, 390/320px light theme.');
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1);});
