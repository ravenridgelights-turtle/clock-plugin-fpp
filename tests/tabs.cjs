const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
(async()=>{
  const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1440,height:940}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));page.setDefaultTimeout(7000);
  const api='http://127.0.0.1:9801/plugin.php?plugin=clock-plugin-fpp&page=clock-api.php&nopage=1';
  const field=id=>page.locator('#tc-'+id),tab=(bar,id)=>field(bar+'-tabs').locator('[data-tab="'+id+'"]');
  async function call(action,extra={}){const v=await (await page.request.post(api,{data:{action,...extra}})).json();assert(v.ok,v.error);return v.data;}
  const config=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',[
    'import json','from clock.config import default_config,validate,widget',
    "print(json.dumps(validate(dict(default_config(),enabled=False,model='LED Panels',brightness=100,widgets=[widget('scoreboard',0,0,128,64,id='board',scoreboardLeague='ncaaf',scoreboardLayout='adaptive'),widget('text',0,0,40,10,id='msg')]))))"
  ].join('\n')],{encoding:'utf8'}));
  let tiles=0,paused=false;
  let startNhl,releaseNhl,finishNhl;
  const firstNhl=new Promise(resolve=>startNhl=resolve),holdNhl=new Promise(resolve=>releaseNhl=resolve);
  const sentNhl=new Promise(resolve=>finishNhl=resolve),requests={nhl:0,mlb:0};
  await page.route('https://tile.openstreetmap.org/**',route=>{tiles++;return route.fulfill({contentType:'image/svg+xml',headers:{'access-control-allow-origin':'*'},body:'<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"/>'});});
  await page.route('**/plugin.php?**',async route=>{
    const req=route.request();
    if(!req.url().includes('page=clock-api.php'))return route.continue();
    const a=req.method()==='GET'?'get':req.postDataJSON().action;
    if(a==='teams'&&Object.hasOwn(requests,req.postDataJSON().league)){
      const {league}=req.postDataJSON();
      requests[league]++;
      if(league==='nhl'){startNhl();await holdNhl;}
      await route.fulfill({json:{ok:true,data:[{id:'17',name:league+' team',abbreviation:'AAA',logo:''}]}});
      if(league==='nhl')finishNhl();
      return;
    }
    if(a==='location_zone')return route.fulfill({json:{ok:true,data:'America/Toronto'}});
    if(paused&&(a==='get'||a==='live')){
      const r=await route.fetch(),v=await r.json();
      v.data.config.enabled=true;v.data.status.state='paused';return route.fulfill({json:v});
    }
    return route.continue();
  });
  try{
    await call('stop');await call('save',{config});
    await page.goto('http://127.0.0.1:9801/plugin.php?page=editor.php');
    await tab('library','layers').waitFor();
    const schemes=await page.evaluate(()=>{
      const root=document.documentElement,original=root.dataset.bsTheme;
      const app=document.getElementById('turtle-clock'),prior=app.getAttribute('style');
      const tab=app.querySelector('.tc-tabs button[aria-selected=true]');
      try{
        return ['light','dark'].map(scheme=>{
          root.dataset.bsTheme=scheme;
          app.style.setProperty('--bs-primary-bg-subtle',scheme==='light'?'#e0edff':'#052145');
          app.style.setProperty('--bs-primary-text-emphasis',scheme==='light'?'#052145':'#e0edff');
          const style=getComputedStyle(tab);
          return [getComputedStyle(app).colorScheme,style.color,style.backgroundColor];
        });
      }finally{
        root.dataset.bsTheme=original;
        if(prior===null)app.removeAttribute('style');else app.setAttribute('style',prior);
      }
    });
    assert.deepEqual(schemes,[['light','rgb(5, 33, 69)','rgb(224, 237, 255)'],['dark','rgb(224, 237, 255)','rgb(5, 33, 69)']]);
    const emoji=await page.evaluate(()=>TurtleRenderer.emojiFields({
      type:'birthday',birthdayPerson:'a',scoreboardWeatherFormat:'🌤️',scoreboardVenueFormat:'⌛',
      scoreboardProfile:{name:'🏈'},celebrationLabels:{goal:'🏒'},textTemplate:'🎄',
      textStyles:{value:{text:'🌟'}},scoreboardText:{home:{text:'🎁'}},
      celebrationCustom:{widgets:[{text:'⚾'}]}
    },[{id:'a',name:'🎂'},{id:'b',name:'❌'}]).filter(Boolean));
    assert.deepEqual(emoji.sort(),['🌤️','⌛','🏈','🏒','🎄','🌟','🎁','⚾','🎂'].sort());
    assert.equal(await field('stacked').isChecked(),false);
    await field('collapse-library').click();assert(await field('library').isHidden());
    await field('default-widths').click();assert(await field('library').isVisible());
    await field('browse-scenes').click();
    await field('scene-search').fill('noSuchScene');assert.equal(await field('scene-results').locator('button').count(),0);
    await field('scene-search').fill('');assert.equal(await field('scene-results').locator('button').count(),1);
    await field('close-scenes').click();
    await field('scene-availability').selectOption('game');
    await tab('library','add').click();assert(await field('palette').isVisible());assert(await field('layers').isHidden());
    await page.keyboard.press('ArrowRight');assert(await field('layers').isVisible());
    await tab('library','add').click();
    await field('widget-search').fill('Ticker');
    await field('widget-samples').check();
    await page.locator('[data-type="ticker"]').hover();await field('widget-example').waitFor();
    await page.getByRole('button',{name:'Favorite Scrolling ticker',exact:true}).click();
    await field('widget-search').fill('');
    assert.equal(await page.locator('[data-shortcut="ticker"]').count(),1);
    await tab('library','layers').click();
    await field('layer-previews').check();
    await field('stage').click({button:'right',position:{x:8,y:8},force:true});
    const pickLayer=page.getByRole('dialog',{name:'Choose a layer'});
    assert.equal(await pickLayer.locator('.tc-menu-row').count(),2);
    await pickLayer.locator('.tc-menu-row').last().locator('button').first().click();
    await page.locator('[data-sort-id="board"] .tc-layer-select').click();
    assert(await page.locator('[data-prop="scoreboardLeague"]').isVisible());
    const league=page.locator('[data-prop="scoreboardLeague"]');
    const teams=page.locator('[data-prop="scoreboardTeam"]');
    await league.focus();await league.selectOption('nhl');await firstNhl;
    assert(await league.evaluate(el=>el===document.activeElement),'League selection keeps keyboard focus after rebuild');
    await league.selectOption('mlb');
    await teams.locator('option[value="17"]').waitFor({state:'attached'});
    await league.selectOption('nhl');await league.selectOption('mlb');
    releaseNhl();await sentNhl;
    await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
    assert.equal(await teams.locator('option[value="17"]').innerText(),'mlb team');
    await league.selectOption('nhl');
    await teams.locator('option[value="17"]').waitFor({state:'attached'});
    assert.equal(await teams.locator('option[value="17"]').innerText(),'nhl team');
    assert.deepEqual(requests,{nhl:1,mlb:1});
    await league.selectOption('ncaaf');
    await tab('property','parts').click();assert(await field('scoreboard-text').isVisible());
    await tab('property','board').click();assert(await page.locator('[data-prop="scoreboardLayout"]').isVisible());
    await page.locator('[data-prop="scoreboardLayout"]').selectOption('broadcast');
    assert(await page.locator('[data-prop="scoreboardTicks"]').isChecked());
    await page.locator('[data-sort-id="board"] .tc-layer-parts summary').click();
    await page.locator('[data-sort-id="board"]').getByRole('button',{name:'Edit BALL caption'}).click();
    const parts=field('scoreboard-text');
    assert.equal(await parts.locator('[data-prop="scoreboardTextPart"]').inputValue(),'ball');
    await parts.locator('[data-prop="visible"]').uncheck();
    await parts.locator('[data-prop="scoreboardTextPart"]').selectOption('away');
    await parts.locator('[data-prop="text"]').fill('VIS');
    await field('save').click();await page.waitForFunction(()=>document.getElementById('tc-unsaved').hidden);
    const stored=(await call('get')).config;assert.equal(stored.scenes[0].availability,'game');
    const board=stored.widgets[0];
    assert.equal(board.scoreboardText.ball.visible,false);assert.equal(board.scoreboardText.away.text,'VIS');
    const live=await page.evaluate(()=>{
      const w={scoreboardLeague:'nfl',scoreboardLayout:'broadcast'};
      const g={state:'in',clock:'8:28',observedAt:100,period:2,away:{abbreviation:'ATL'},home:{abbreviation:'CLE'},info:{yard:'CLE 35'}};
      return [TurtleRenderer.tickingGame(w,g,105).clock,TurtleRenderer.tickingGame(w,g,151).clock,TurtleRenderer.fieldPosition(g)];
    });
    assert.deepEqual(live,['8:23','8:13',65]);
    await tab('property','effects').click();
    const rotation=page.locator('[data-prop="layerRotate"]');
    await rotation.fill('35');
    assert.equal(await rotation.locator('xpath=../..').locator('input[type="range"]').inputValue(),'35');
    await page.getByRole('button',{name:'Reset layer transform',exact:true}).click();
    assert.equal(await rotation.inputValue(),'0');
    await tab('property','commands').click();assert(await page.locator('[data-prop="scoreboardActions"]').isVisible());
    await tab('property','scores').click();assert(await field('edit-celebration').isVisible());
    await tab('property','position').click();await page.locator('[data-prop="w"]').first().fill('500');await page.keyboard.press('Tab');
    assert.equal(await page.locator('[data-prop="w"]').first().inputValue(),'128');
    await field('timeline').locator('summary').click();await page.locator('.tc-ruler span').nth(4).waitFor();assert.equal(await page.locator('.tc-ruler span').count(),5);
    await field('performance').locator(':scope > summary').click();assert.match(await field('output-chart').innerText(),/Clock/);
    await tab('data','media').click();assert(await field('media-search').isVisible());
    await tab('data','weather').click();assert(await field('media-search').isHidden());
    await field('location-fpp').click();await page.waitForFunction(()=>document.getElementById('tc-latitude').value==='33.99');
    assert.equal(tiles,0);
    await field('location-map').click();await field('map').click({position:{x:178,y:124}});
    await field('apply-zone').waitFor();assert(tiles>0);await field('apply-zone').click();
    assert.equal(await field('timezone').inputValue(),'America/Toronto');
    await tab('data','clock').click();assert(await field('map').isHidden());
    await page.setViewportSize({width:350,height:800});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
    await page.setViewportSize({width:1440,height:940});
    paused=true;await page.reload();await field('draft').click();
    await page.waitForFunction(()=>document.getElementById('tc-preview-caption').textContent.includes('Browser draft'));
    assert(await field('output-preview').isDisabled());assert(await field('sim-apply').isDisabled());
    await field('draft').click();assert.match(await field('preview-caption').innerText(),/paused/);
    assert.deepEqual(errors,[]);
    console.log('PASS default tabs, timeline scale, FPP and map location, show-safe browser draft');
  }finally{if(errors.length)console.log(errors);await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
