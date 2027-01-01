const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {execFileSync}=require('node:child_process');

(async()=>{
  const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),args:['--no-sandbox']});
  const context=await browser.newContext({viewport:{width:1560,height:900}}),page=await context.newPage(),errors=[];
  page.on('pageerror',e=>errors.push(e.message));page.on('dialog',d=>d.accept());
  const root=path.join(__dirname,'..'),api='http://127.0.0.1:9801/plugin.php?plugin=clock-plugin-fpp&page=clock-api.php&nopage=1';
  async function call(action,extra={}){const r=await context.request.post(api,{data:{action,...extra}}),v=await r.json();assert.equal(v.ok,true,v.error);return v.data;}
  const config=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',`
import json
from clock.config import default_config,validate,widget
widgets=[widget('countdown',0,0,128,42,id='holiday',countdownPreset='christmas',countdownStyle='card',repeatYearly=True,countdownTitle='CHRISTMAS')]
widgets.extend(widget('line',i*3%120,48+i%16,8,1,id='layer_'+str(i),name='Long layer name '+str(i)+' for the left sidebar') for i in range(1,40))
print(json.dumps(validate(dict(default_config(),enabled=False,model='LED Panels',brightness=100,widgets=widgets))))
`],{cwd:root,encoding:'utf8'}));
  const ready=()=>page.waitForFunction(()=>document.getElementById('tc-dimensions').textContent.includes('128 × 64'));
  async function align(){
    await page.evaluate(()=>{window.dispatchEvent(new Event('resize'));});await page.waitForTimeout(80);
    await page.evaluate(()=>{const root=document.getElementById('turtle-clock'),space=document.getElementById('tc-workspace'),top=parseFloat(root.style.getPropertyValue('--tc-sticky-top'));window.scrollTo(0,window.scrollY+space.getBoundingClientRect().top-top);});
    await page.waitForTimeout(100);
  }
  try{
    await call('stop');await call('save',{config});
    await page.addInitScript(()=>localStorage.setItem('tc-stacked','true'));
    await page.goto('http://127.0.0.1:9801/plugin.php?plugin=clock-plugin-fpp&page=editor.php');await ready();
    assert.equal(await page.locator('#tc-add-widgets').evaluate(el=>el.open),false);
    assert.equal(await page.locator('#tc-library #tc-layers').count(),1);assert.equal(await page.locator('#tc-layer-count').textContent(),'40');
    // Match the fixed header in the user's FPP screenshots, plus a bottom bar.
    await page.addStyleTag({content:'body>header{position:fixed;inset:0 0 auto;height:72px;z-index:1000;background:var(--bs-body-bg)}.shell-content{padding-top:96px}#fixture-bottom-bar{position:fixed;inset:auto 0 0;height:48px;z-index:1000;background:var(--bs-body-bg)}'});
    await page.evaluate(()=>{const footer=document.createElement('div');footer.id='fixture-bottom-bar';footer.textContent='FPP footer fixture';document.body.append(footer);});
    await align();await page.locator('#tc-layers [data-sort-id="holiday"] .tc-layer-select').click();
    for(const size of [{width:1560,height:900},{width:1280,height:720}]){
      await page.setViewportSize(size);await align();
      const before=await page.locator('#tc-canvas').boundingBox(),body=await page.evaluate(()=>scrollY);
      assert.ok(before.y>=80,'Preview stays below FPP header');assert.ok(before.y+before.height<=size.height-48,'Preview fits above footer');
      const viewportWidth=await page.locator('#tc-viewport').evaluate(el=>el.clientWidth);
      assert.ok(before.width>=viewportWidth*.95,'Fit fills the available center column on a 2:1 display');
      assert.ok(Math.abs(before.width-2*before.height)<2,'Fit preserves the panel proportions');
      assert.equal(await page.locator('#tc-inspector').evaluate(el=>el.scrollHeight>el.clientHeight),true,'Long settings scroll inside their panel');
      await page.locator('#tc-inspector').evaluate(el=>{el.scrollTop=el.scrollHeight;});await page.waitForTimeout(60);
      const inspector=await page.locator('#tc-inspector').boundingBox(),last=await page.locator('#tc-inspector .tc-actions button').last().boundingBox();
      assert.ok(inspector.y+inspector.height<=size.height-48,'Settings avoid fixed footer');assert.ok(last.y>=inspector.y+30,'Last action is visible');assert.ok(last.y+last.height<=inspector.y+inspector.height-45,'Bottom controls have buffer space');
      const after=await page.locator('#tc-canvas').boundingBox();assert.ok(Math.abs(before.y-after.y)<2&&Math.abs(before.height-after.height)<2,'Scrolling settings keeps preview in place');assert.ok(Math.abs(body-await page.evaluate(()=>scrollY))<2,'Settings scroll does not move the page');
      await page.locator('[data-prop="countdownTitle"]').fill('MERRY CHRISTMAS');assert.ok(Math.abs(body-await page.evaluate(()=>scrollY))<2,'Editing deep settings keeps preview on screen');
      await page.locator('#tc-inspector').evaluate(el=>{el.scrollTop=el.scrollHeight;});
    }
    // Scroll until the editor is only partly visible. The handles must
    // stay distinct while its toolbars occupy the visible area.
    await page.locator('#tc-workspace').evaluate(el=>scrollBy(0,el.getBoundingClientRect().top-innerHeight+260));
    await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
    const partial=await page.locator('#tc-canvas').boundingBox();
    assert(partial.width>=180,'Partial viewport keeps usable editing area');
    await align();
    const aligned=await page.locator('#tc-canvas').boundingBox();
    assert.ok(Math.abs(partial.width-aligned.width)<2,'Scrolling through the scene tabs does not shrink the preview');
    await page.locator('#tc-preview-wrap').evaluate(el=>{
      const extra=document.createElement('div');extra.id='fixture-below-panel';extra.style.height='325px';el.append(extra);
    });
    await page.waitForTimeout(100);
    assert.ok(Math.abs((await page.locator('#tc-canvas').boundingBox()).width-aligned.width)<2,'Controls below the preview do not shrink it');
    await page.locator('#fixture-below-panel').evaluate(el=>el.remove());
    // Selecting another layer starts its settings at the top, with names intact.
    await page.locator('#tc-library').evaluate(el=>{el.scrollTop=el.scrollHeight;});
    await page.locator('#tc-layers [data-sort-id="layer_39"] .tc-layer-select').click();
    assert.equal(await page.locator('#tc-inspector').evaluate(el=>el.scrollTop),0);
    assert.match(await page.locator('#tc-layers [data-sort-id="layer_39"] .tc-layer-select').getAttribute('title'),/Long layer name 39/);
    const order=await page.locator('#tc-layers .tc-layer').evaluateAll(rows=>rows.map(r=>r.dataset.sortId));
    await page.locator('#tc-layers [data-sort-id="layer_39"] .tc-grip').focus();assert.equal(order[0],'layer_39');assert.equal(order.at(-1),'holiday');await page.keyboard.press('ArrowDown');
    const changed=await page.locator('#tc-layers .tc-layer').evaluateAll(rows=>rows.map(r=>r.dataset.sortId));assert.notDeepEqual(changed,order);assert.equal(changed[1],'layer_39');
    await page.locator('#tc-layer-search').fill('Long layer name 39');assert.equal(await page.locator('#tc-layers .tc-layer:visible').count(),1);
    await page.locator('#tc-layer-search').fill('');
    const toggle=page.locator('#tc-layers [data-sort-id="layer_39"] [data-toggle="hidden"]');
    await toggle.click();assert.equal(await page.locator('.tc-widget[data-id="layer_39"]').isVisible(),false);
    await toggle.click();assert.equal(await page.locator('.tc-widget[data-id="layer_39"]').isVisible(),true);
    await page.locator('#tc-library').evaluate(el=>{el.scrollTop=el.scrollHeight;});
    const grip=page.locator('#tc-layers .tc-grip').last();await grip.scrollIntoViewIfNeeded();await page.waitForTimeout(80);
    const g=await grip.boundingBox(),pane=await page.locator('#tc-library').boundingBox(),scroll=await page.locator('#tc-library').evaluate(el=>el.scrollTop),body=await page.evaluate(()=>scrollY);
    await page.mouse.move(g.x+g.width/2,g.y+g.height/2);await page.mouse.down();await page.mouse.move(g.x+g.width/2,pane.y+8,{steps:8});await page.waitForTimeout(180);
    assert.ok(await page.locator('#tc-library').evaluate(el=>el.scrollTop)<scroll,'Layer drag auto-scrolls its sidebar');assert.ok(Math.abs(body-await page.evaluate(()=>scrollY))<2,'Layer drag does not scroll the page');await page.mouse.up();
    await page.locator('#tc-save').click();await page.waitForFunction(()=>document.getElementById('tc-unsaved').hidden);
    await page.locator('#tc-add-widgets > summary').click();assert.equal(await page.locator('#tc-palette').isVisible(),true);await page.waitForTimeout(50);
    await page.reload();await ready();assert.equal(await page.locator('#tc-add-widgets').evaluate(el=>el.open),true,'Add menu preference survives reload');
    await page.locator('#tc-add-widgets > summary').click();await page.waitForTimeout(50);
    await page.reload();await ready();assert.equal(await page.locator('#tc-add-widgets').evaluate(el=>el.open),false);
    await align();fs.mkdirSync(path.join(root,'docs'),{recursive:true});await page.screenshot({path:path.join(root,'docs/panel-designer-workspace.png')});
    for(const width of [960,640,390,320]){await page.setViewportSize({width,height:900});await page.waitForTimeout(80);assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),true,'No horizontal overflow at '+width);}
    for(const id of ['layer-panel','preview-tools','inspector','add-widgets']){
      await page.locator('#tc-jump [data-jump="'+id+'"]').click();
      const rect=await page.locator('#tc-'+id).boundingBox();
      assert.ok(rect.y<900&&rect.y>=0,'Jump to '+id+' on a 320 px phone');
    }
    assert(await page.locator('#tc-add-widgets').evaluate(el=>el.open));
    await page.locator('#tc-jump [data-jump="preview-tools"]').click();
    await page.locator('#tc-sim').evaluate(el=>el.open=true);
    await page.locator('#tc-sim-game').selectOption('live');
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'Game inputs fit a narrow screen');
    // Zoom is editor-only. Test timeline edits and visual template persistence against the daemon.
    await page.setViewportSize({width:1560,height:960});
    const small=structuredClone(config);
    small.widgets=small.widgets.slice(0,1);
    small.scenes[0].widgets=small.widgets;
    await call('save',{config:small});await page.reload();await ready();await align();
    const view=page.locator('#tc-viewport'),zoom=page.locator('#tc-zoom');
    const wide=page.locator('#tc-wide-preview'),panel=page.locator('#tc-canvas');
    const normal=await panel.boundingBox();
    await wide.click();await align();
    const enlarged=await panel.boundingBox();
    assert.ok(enlarged.width>normal.width+100,'Wide preview provides extra editing room');
    assert.ok(Math.abs(enlarged.width-2*enlarged.height)<2,'Wide preview preserves aspect ratio');
    assert.deepEqual(await panel.evaluate(el=>[el.width,el.height]),[128,64]);
    assert.ok(await page.locator('.tc-widget[data-id="holiday"]').isVisible(),'The panel is still editable in wide view');
    for(const id of ['tc-library','tc-inspector']){
      const sidebar=await page.locator('#'+id).boundingBox();
      assert.ok(sidebar.y>=enlarged.y+enlarged.height,'Wide view moves the side panels below');
    }
    await page.reload();await ready();await align();
    assert.equal(await wide.getAttribute('aria-pressed'),'true','Wide preview preference survives reload');
    await page.locator('#tc-show-preview').uncheck();
    assert.ok(await wide.isDisabled());
    await page.locator('#tc-show-preview').check();
    assert.equal(await wide.getAttribute('aria-pressed'),'true');
    await wide.click();await align();
    assert.ok(Math.abs((await panel.boundingBox()).width-normal.width)<2,'Restore the original columns');
    assert.equal(await page.locator('#tc-unsaved').isVisible(),false,'Changing preview size does not change the scene');
    for(const factor of [1,2,4,16]){
      await zoom.selectOption('px'+factor);
      const pixels=await page.locator('#tc-canvas').evaluate(el=>el.getBoundingClientRect().width*devicePixelRatio);
      assert.ok(Math.abs(pixels-128*factor)<1,'Pixel zoom matches physical screen pixels');
    }
    await page.locator('#tc-pan').check();
    const box=await view.boundingBox(),startX=await view.evaluate(el=>el.scrollLeft);
    await page.mouse.move(box.x+box.width/2,box.y+box.height/2);
    await page.mouse.down();await page.mouse.move(box.x+box.width/2-60,box.y+box.height/2,{steps:5});await page.mouse.up();
    assert((await view.evaluate(el=>el.scrollLeft))>startX+50);
    assert.equal(await page.locator('#tc-unsaved').isVisible(),false,'Panning edits no widgets');
    await page.locator('#tc-pan').uncheck();
    await page.locator('#tc-grid').check();
    await page.locator('.tc-snap-options').evaluate(el=>el.open=true);
    await page.locator('#tc-outlines').uncheck();
    assert.equal(await page.locator('.tc-widget[data-id="holiday"]').isVisible(),false);
    assert(await page.locator('#tc-bounds').evaluate(el=>el.classList.contains('tc-grid')));
    await page.locator('#tc-outlines').check();await page.locator('#tc-grid').uncheck();
    await page.locator('.tc-snap-options').evaluate(el=>el.open=false);
    // A normal top-level FPP tab can use the browser's native fullscreen.
    if(await page.evaluate(()=>document.fullscreenEnabled)){
      await page.locator('#tc-focus').click();
      await page.waitForFunction(()=>document.fullscreenElement===document.getElementById('tc-preview-wrap'));
      assert.equal(await page.locator('#tc-canvas').evaluate(el=>el.width),128);
      await page.locator('#tc-focus-close').click();
      await page.waitForFunction(()=>!document.fullscreenElement&&document.getElementById('tc-focus-close').hidden);
      assert.equal(await zoom.inputValue(),'px16');
      console.log('PASS native fullscreen preview and zoom restoration');
    }
    // Verify the full-window fallback used when FPP is embedded.
    await page.evaluate(()=>document.getElementById('tc-preview-wrap').requestFullscreen=undefined);
    await page.locator('#tc-focus').click();
    await page.locator('#tc-focus-dialog[open]').waitFor();
    await page.waitForFunction(()=>document.getElementById('tc-canvas').getBoundingClientRect().width>innerWidth*.9);
    assert.equal(await page.locator('#tc-bounds').isVisible(),false);
    await page.keyboard.press('Escape');
    await page.locator('#tc-focus-dialog').waitFor({state:'hidden'});
    assert.equal(await zoom.inputValue(),'px16');
    await page.evaluate(()=>delete document.getElementById('tc-preview-wrap').requestFullscreen);
    await page.locator('#tc-zoom').selectOption('2');
    assert.equal(await page.locator('#tc-viewport').evaluate(el=>el.scrollWidth>el.clientWidth),true);
    assert.equal(await page.locator('#tc-canvas').evaluate(el=>el.width),128);
    await page.locator('#tc-zoom').selectOption('1');
    await page.locator('#tc-timeline > summary').click();
    const track=page.locator('#tc-tracks [data-widget="holiday"]');
    await track.locator('button').click();
    await page.locator('#tc-time-toggle').click();
    assert.equal(await page.locator('#tc-time-toggle').textContent(),'Resume');
    const edge=track.locator('.tc-time-edge.left');await edge.scrollIntoViewIfNeeded();
    const handle=await edge.boundingBox(),lane=await track.locator('.tc-lane').boundingBox();
    await page.mouse.move(handle.x+handle.width/2,handle.y+handle.height/2);await page.mouse.down();
    await page.mouse.move(handle.x+handle.width/2+lane.width/5,handle.y+handle.height/2,{steps:5});await page.mouse.up();
    await page.locator('#tc-save').click();await page.waitForFunction(()=>document.getElementById('tc-unsaved').hidden);
    const timed=(await call('get')).config.widgets[0];
    assert.ok(Math.abs(timed.startDelay-3)<0.2,'Dragging a timeline edge saves the native widget start');
    await page.locator('#tc-templates > summary').click();
    await page.locator('#tc-template-name').fill('Holiday card');
    await page.getByRole('button',{name:'Save widget as a reusable template'}).click();
    await page.waitForFunction(()=>document.getElementById('tc-saved-templates').options.length===1);
    await page.reload();await ready();await page.locator('#tc-templates > summary').click();
    await page.getByRole('button',{name:'Use selected template'}).click();
    await page.waitForFunction(()=>document.getElementById('tc-layer-count').textContent==='2');
    await page.locator('#tc-save').click();await page.waitForFunction(()=>document.getElementById('tc-unsaved').hidden);
    const imported=(await call('get')).config.widgets;
    assert.notEqual(imported[0].id,imported[1].id);
    assert.equal(imported[1].trigger,false);assert.equal(imported[1].startDelay,timed.startDelay);
    await page.getByRole('button',{name:'Save scene as a reusable template'}).click();
    await page.waitForFunction(()=>document.getElementById('tc-saved-templates').options.length===2);
    await page.getByRole('button',{name:'Use selected template'}).click();
    await page.waitForFunction(()=>document.querySelectorAll('#tc-scene-tabs [role="tab"]').length===2);
    await page.locator('#tc-save').click();await page.waitForFunction(()=>document.getElementById('tc-unsaved').hidden);
    assert.equal((await call('get')).config.scenes[1].widgets.length,2);
    // Group the two layers, move them together and paste an independent copy in another scene.
    const selectTools=page.locator('#tc-selection-controls');
    await page.locator('#tc-layers .tc-layer-select').first().click();
    await page.locator('#tc-layers .tc-select-cell input').nth(1).click();
    assert.equal(await page.locator('#tc-multi').isVisible(),true);
    await selectTools.getByRole('button',{name:'Group selected layers',exact:true}).click();
    const persist=async()=>{
      await page.locator('#tc-save').click();await page.waitForFunction(()=>document.getElementById('tc-unsaved').hidden);
      return (await call('get')).config;
    };
    const grouped=(await persist()).widgets;
    assert(grouped[0].groupId&&grouped[0].groupId===grouped[1].groupId);
    await page.locator('#tc-timeline').evaluate(el=>el.open=true);
    const groupLane=page.locator('#tc-tracks [data-group] .tc-lane');
    await groupLane.scrollIntoViewIfNeeded();
    const groupHandle=await groupLane.locator('.tc-time-edge.right').boundingBox(),groupBox=await groupLane.boundingBox();
    await page.mouse.move(groupHandle.x+groupHandle.width/2,groupHandle.y+groupHandle.height/2);
    await page.mouse.down();await page.mouse.move(groupHandle.x-groupBox.width/5,groupHandle.y+groupHandle.height/2,{steps:5});await page.mouse.up();
    const together=(await persist()).widgets;
    assert(together[0].displaySeconds>0&&together[0].displaySeconds===together[1].displaySeconds);
    await page.locator('#tc-timeline').evaluate(el=>el.open=false);
    await selectTools.getByRole('button',{name:'Fold or expand selected group'}).click();
    assert.equal(await page.locator('#tc-layers .tc-layer:visible').count(),1);
    await selectTools.getByRole('button',{name:'Fold or expand selected group'}).click();
    assert.equal(await page.locator('#tc-layers .tc-layer:visible').count(),2);
    await page.locator('#tc-layers .tc-layer-select').first().focus();
    await page.keyboard.press('ArrowDown');
    const moved=(await persist()).widgets;assert.deepEqual(moved.map(w=>w.y),[1,1]);
    await selectTools.getByRole('button',{name:'Copy selected layers',exact:true}).click();
    await page.locator('#tc-add-scene').click();
    await selectTools.getByRole('button',{name:'Paste copied layers',exact:true}).click();
    await page.waitForFunction(()=>document.getElementById('tc-layer-count').textContent==='2');
    const pasted=(await persist()).widgets;
    assert(pasted[0].groupId&&pasted[0].groupId===pasted[1].groupId&&pasted[1].groupId!==moved[0].groupId);
    assert(pasted.every(w=>!w.trigger&&!w.scoreboardActions&&!grouped.some(old=>w.id===old.id)));
    await selectTools.getByRole('button',{name:'Ungroup selected layers',exact:true}).click();
    assert((await persist()).widgets.every(w=>!w.groupId));
    await page.locator('#tc-undo').click();assert((await persist()).widgets.every(w=>w.groupId));
    await page.locator('#tc-redo').click();assert((await persist()).widgets.every(w=>!w.groupId));
    // Template operations are local and must not replace or activate the current scene.
    await page.locator('#tc-templates').evaluate(el=>el.open=true);
    const designs=page.locator('#tc-saved-templates'),preset=page.locator('#tc-preset');
    const command=name=>page.getByRole('button',{name,exact:true}).click();
    await page.locator('#tc-template-name').fill('New label');await command('Rename selected template');
    assert.equal(await designs.locator('option:checked').textContent(),'New label');
    await command('Copy selected template');assert.equal(await designs.locator('option').count(),3);
    const downloading=page.waitForEvent('download');await command('Export selected template');
    const exported=await downloading;await command('Remove selected template');
    assert.equal(await designs.locator('option').count(),2);
    await page.locator('#tc-template-import').setInputFiles({name:'Design.json',mimeType:'application/json',buffer:fs.readFileSync(await exported.path())});
    await page.waitForFunction(()=>document.getElementById('tc-saved-templates').options.length===3);
    await command('Preview selected template');await page.locator('#tc-template-example').waitFor();
    const before=await call('get');
    for(const kind of await preset.locator('option').evaluateAll(rows=>rows.map(r=>r.value))){
      await preset.selectOption(kind);await page.locator('#tc-preview-preset').click();
      await page.locator('#tc-preset-example').waitFor();
      assert.equal(await page.locator('#tc-preset-example').evaluate(el=>el.width),128);
    }
    assert.deepEqual((await call('get')).config,before.config);
    await preset.selectOption('college-football');await page.locator('#tc-preset-mode').selectOption('new');
    await page.locator('#tc-apply-preset').click();await page.waitForFunction(()=>document.getElementById('tc-layer-count').textContent==='1');
    assert.equal((await persist()).widgets[0].scoreboardLeague,'ncaaf');
    await page.locator('#tc-preset-mode').selectOption('merge');await preset.selectOption('analog');
    await page.locator('#tc-apply-preset').click();await page.waitForFunction(()=>document.getElementById('tc-layer-count').textContent==='6');
    const merged=await persist();assert.equal(merged.widgets[0].type,'scoreboard');assert.equal(merged.widgets[1].style,'analog');
    assert.deepEqual(errors,[]);assert.equal((await call('get')).config.enabled,false,'Editor layout changes never start panel output');
    console.log('PASS: collapsible Add widget menu, left layers/long names, nested drag scrolling, fixed FPP header/footer, fitted stationary preview during settings edits, bottom-control buffer, selection reset, menu persistence and responsive widths.');
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1);});
