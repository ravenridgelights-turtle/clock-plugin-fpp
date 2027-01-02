const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {execFileSync}=require('node:child_process');
(async()=>{
  const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),args:['--no-sandbox']});
  const context=await browser.newContext({viewport:{width:1560,height:980}}),page=await context.newPage(),errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('dialog',d=>d.accept());
  const root=path.join(__dirname,'..'),api='http://127.0.0.1:9801/plugin.php?plugin=clock-plugin-fpp&page=clock-api.php&nopage=1';
  async function call(action,extra={}){const r=await context.request.post(api,{data:{action,...extra}}),v=await r.json();assert.equal(v.ok,true,v.error);return v.data;}
  const c=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',`import json
from clock.config import default_config,validate
c=default_config();c.update(enabled=False,model='LED Panels',widgets=[],brightness=100)
print(json.dumps(validate(c)))`],{cwd:root,encoding:'utf8'}));
  async function saveUI(){const pending=page.waitForResponse(r=>r.url().includes('page=clock-api.php')&&r.request().method()==='POST'&&r.request().postDataJSON()?.action==='save');await page.locator('#tc-save').click();const response=await pending;assert.equal((await response.json()).ok,true);await page.waitForFunction(()=>document.getElementById('tc-unsaved').hidden);}
  async function until(fn,timeout=25000){const end=Date.now()+timeout;while(Date.now()<end){if(await fn())return;await new Promise(r=>setTimeout(r,200));}throw new Error('Live scenes did not update');}
  async function ready(){await page.waitForFunction(()=>document.getElementById('tc-dimensions').textContent.includes('128 × 64'));}
  try{
    await call('stop');await call('save',{config:c});await page.addInitScript(()=>localStorage.setItem('tc-stacked','true'));
    await page.goto('http://127.0.0.1:9801/plugin.php?page=editor.php');await ready();await page.locator('#tc-show-preview').check();
    await page.locator('#tc-add-widgets').evaluate(el=>el.open=true);
    await page.locator('[data-type="ticker"]').click();await page.locator('[data-prop="source"]').selectOption('espn');
    // Selecting ESPN loads scoreboard data without Start or Refresh.
    await page.locator('[data-game="fixture_nfl"]').waitFor();assert.equal((await call('get')).config.enabled,false);
    assert.match(await page.locator('[data-sports-status]').first().textContent(),/ESPN checked/);
    const progress=(await call('live')).sportsPolling.unchangedSeconds;
    assert(Number.isInteger(progress.nfl.fixture_nfl));
    await page.locator('[data-team-league="nfl"]').first().waitFor();await page.locator('[data-team="1"][data-team-league="nfl"]').check();
    await page.locator('[data-prop="sportsLogos"]').check();await page.locator('[data-prop="sportsNames"]').selectOption('name');await page.locator('[data-prop="includeLive"]').check();await page.locator('[data-game="other_nfl"]').check();
    for(const league of ['ncaaf','mlb']){await page.locator('[data-league="'+league+'"]').check();await page.locator('[data-team-league="'+league+'"]').first().waitFor();}
    await saveUI();await page.waitForFunction(()=>!document.getElementById('tc-message').textContent.includes('Unsaved changes'));
    let saved=(await call('get')).config,ticker=saved.widgets[0];assert.equal(ticker.includeLive,true);assert.equal(ticker.sportsLogos,true);assert.equal(ticker.sportsNames,'name');assert.deepEqual(ticker.selectedGames.nfl,['other_nfl']);assert.deepEqual(ticker.teams.nfl,['1']);
    assert(ticker.leagues.includes('mlb'));assert(ticker.leagues.includes('ncaaf'));
    const teamSearch=page.getByPlaceholder('Search College football teams');
    for(const query of ['GT','GA Tech','Georiga Tech','Gorgia Tech','yellow jackets']){
      await teamSearch.fill(query);assert.equal(await page.locator('[data-team-league="ncaaf"][data-team="59"]').count(),1);
    }
    // A separate scoreboard has team/game choices and per-sport actions.
    await page.locator('[data-type="scoreboard"]').click();
    await page.locator('[data-prop="scoreboardLeague"]').selectOption('ncaaf');
    const find=page.getByRole('searchbox',{name:'Find a team',exact:true});
    await find.waitFor();
    const choices=page.locator('.tc-team-results button');
    assert.equal(await choices.count(),24);
    await page.locator('.tc-team-nav button').filter({hasText:'Next'}).click();
    assert.match(await choices.first().textContent(),/Test College/);
    await find.fill('Gorgia Tech');assert.equal(await choices.count(),1);
    await find.press('ArrowDown');assert.equal(await choices.first().evaluate(e=>e===document.activeElement),true);
    await choices.first().press('Escape');assert.equal(await find.evaluate(e=>e===document.activeElement),true);
    await find.press('Enter');
    const card=page.locator('.tc-followed-team');
    await card.scrollIntoViewIfNeeded();
    const badge=card.locator('.tc-team-badge canvas');
    await badge.waitFor();
    // Check both the shared full-size image and the stripe painted on the thumbnail.
    assert.deepEqual(await badge.evaluate(async canvas=>{
      const version=canvas.parentElement.dataset.version;
      const image=await TurtleRenderer.teamImage('ncaaf','59',version,()=>true);
      const stripe=canvas.getContext('2d').getImageData(14,14,1,1).data;
      return [image.naturalWidth,canvas.width,canvas.height,...stripe];
    }),[128,28,28,40,100,255,255]);
    assert.match(await card.textContent(),/Georgia Tech/);
    assert.equal(await page.locator('[data-prop="scoreboardTeam"]').inputValue(),'59');
    await page.getByRole('button',{name:'Toggle favorite for Georgia Tech Yellow Jackets'}).click();
    assert.match(await page.locator('[data-prop="scoreboardTeam"] option:checked').textContent(),/★ Georgia Tech/);
    await saveUI();
    assert.equal((await call('get')).config.widgets.find(w=>w.type==='scoreboard').scoreboardProfile.name,'Georgia Tech Yellow Jackets');
    await page.locator('[data-prop="scoreboardLeague"]').selectOption('nfl');
    await page.locator('[data-prop="scoreboardTeam"]').selectOption('1');
    await page.locator('[data-prop="scoreboardGame"] option[value="fixture_nfl"]').waitFor({state:'attached'});
    await page.locator('[data-prop="scoreboardGame"]').selectOption('fixture_nfl');
    const venue=page.locator('#tc-venue-options');
    await venue.locator('summary').click();
    assert.equal(await page.locator('[data-prop="scoreboardOutdoor"]').isChecked(),false);
    await venue.locator('[data-prop="scoreboardStartZone"]').selectOption('both');
    await venue.locator('[data-prop="scoreboardVenueClock"]').selectOption('24');
    await venue.locator('[data-prop="scoreboardVenueFormat"]').fill('LOCAL {time}');
    await page.locator('[data-prop="scoreboardWeatherFormat"]').fill('TEMP {temp}');
    const textPanel=page.locator('#tc-scoreboard-text');
    await textPanel.locator('[data-prop="scoreboardTextPart"]').selectOption('team');
    await textPanel.locator('[data-prop="font"]').selectOption('pixel');await textPanel.locator('[data-prop="fontStyle"]').selectOption('pixel8x8');await textPanel.locator('[data-prop="fontSize"]').fill('8');await textPanel.locator('[data-prop="color"]').fill('#ff00ff');
    await textPanel.locator('[data-prop="scoreboardTextPart"]').selectOption('status');await textPanel.locator('[data-prop="font"]').selectOption('mono');await textPanel.locator('[data-prop="fontStyle"]').selectOption('bold');await textPanel.locator('[data-prop="fontSize"]').fill('10');await textPanel.locator('[data-prop="color"]').fill('#00ffff');
    await page.waitForFunction(()=>[...document.fonts].some(f=>f.family==='TC-monoBold'&&f.status==='loaded'));
    await textPanel.locator('[data-prop="scoreboardTextPart"]').selectOption('meta');await textPanel.locator('[data-prop="visible"]').uncheck();

    await page.locator('[data-prop="scoreboardStreaming"]').check();await page.locator('[data-prop="scoreboardDelay"]').fill('45');
    const actions=page.locator('.tc-sports > details');await actions.locator('summary').click();
    await page.locator('[data-score-event="touchdown"] [data-prop="sequence"]').selectOption('Test Sequence');
    await page.locator('[data-score-event="win"] [data-prop="actionType"]').selectOption('playlist');
    await page.locator('[data-score-event="win"] [data-prop="sequence"]').selectOption('Christmas Show');
    await page.locator('[data-prop="scoreboardActions"]').check();await saveUI();
    await page.waitForTimeout(300);saved=(await call('get')).config;const board=saved.widgets.find(w=>w.type==='scoreboard');
    assert.equal(board.scoreboardStartZone,'both');assert.equal(board.scoreboardVenueClock,'24');
    assert.equal(board.scoreboardOutdoor,false);
    assert.equal(board.scoreboardVenueFormat,'LOCAL {time}');assert.equal(board.scoreboardWeatherFormat,'TEMP {temp}');
    assert.equal(board.scoreboardText.team.font,'pixel8x8');assert.equal(board.scoreboardText.team.fontSize,8);assert.equal(board.scoreboardText.team.color,'#ff00ff');assert.equal(board.scoreboardText.status.font,'monoBold');assert.equal(board.scoreboardText.meta.visible,false);assert.equal(Object.hasOwn(board.scoreboardText.team,'x'),false);assert.equal(board.scoreboardActions,true);assert.equal(board.scoreboardStreaming,true);assert.equal(board.scoreboardDelay,45);assert.equal(board.scoreActions.touchdown.sequence,'Test Sequence');assert.equal(board.scoreActions.win.actionType,'playlist');
    await page.reload();await ready();await page.locator('#tc-layers [data-sort-id="'+board.id+'"] .tc-layer-select').click();assert.equal(await page.locator('[data-prop="scoreboardDelay"]').inputValue(),'45');await page.locator('#tc-scoreboard-text [data-prop="scoreboardTextPart"]').selectOption('team');assert.equal(await page.locator('#tc-scoreboard-text [data-prop="fontSize"]').inputValue(),'8');
    // New board remains opt-in after duplication.
    await page.getByRole('button',{name:'Duplicate',exact:true}).click();assert.equal(await page.locator('[data-prop="scoreboardActions"]').isChecked(),false);
    await page.locator('#tc-live-scenes-settings').evaluate(el=>el.open=true);
    await page.locator('#tc-live-scenes-duration').fill('22');await page.locator('#tc-create-live-scenes').click();
    await until(async()=>await page.locator('#tc-scene-tabs [data-scene]').count()===2);await saveUI();
    let automatic=(await call('get')).config.scenes.filter(s=>s.autoGame);assert.equal(automatic.length,1);assert.equal(automatic[0].widgets[0].scoreboardGame,'other_nfl');assert.equal(automatic[0].duration,22);assert.equal(automatic[0].widgets[0].scoreboardActions,false);
    await page.locator('#tc-create-live-scenes').click();await page.waitForFunction(()=>document.getElementById('tc-create-live-scenes').disabled===false);assert.equal(await page.locator('#tc-scene-tabs [data-scene]').count(),2);
    await page.locator('#tc-scene-tabs [data-scene="'+automatic[0].id+'"]').click();await page.locator('#tc-scene-enabled').uncheck();
    const scheduled=new Date().toISOString();await context.request.post('http://127.0.0.1:9800/fixture/sports',{data:{nba:{fixture_nba:{state:'pre',date:scheduled}}}});
    await page.locator('[data-live-scene-league="nba"]').check();await page.locator('#tc-live-scenes-enabled').check();await saveUI();await call('start');
    await until(async()=>((await call('get')).config.scenes.filter(s=>s.autoGame).length===3));
    const updated=(await call('get')).config;assert.equal(updated.scenes.find(s=>s.id===automatic[0].id).enabled,false);assert.equal(updated.scenes.filter(s=>s.autoGame?.league==='nba').length,2);
    const today=updated.scenes.find(s=>s.autoGame?.id==='fixture_nba');assert(today,'Scheduled game appears before it goes live');assert.equal((await call('live')).sports.nba.find(g=>g.id==='fixture_nba').state,'pre');
    await until(async()=>await page.locator('#tc-scene-tabs [data-scene]').count()===4);
    // No Refresh click: a game changes while a different scene is selected.
    await context.request.post('http://127.0.0.1:9800/fixture/sports',{data:{nba:{fixture_nba:{state:'in',date:scheduled,homeScore:28,clock:'03:10'}}}});
    await until(async()=>{const g=(await call('live')).sports.nba?.find(g=>g.id==='fixture_nba');return g?.state==='in'&&g.home.score==='28'&&g.clock==='03:10';},45000);
    // The selected, unsaved expired scene stays reviewable until Save, then cannot be resurrected.
    await page.locator('#tc-scene-tabs [data-scene="'+automatic[0].id+'"]').click();await page.locator('#tc-scene-name').fill('Edited automatic game');
    const finished=new Date(Date.now()-86410000).toISOString(),started=new Date(Date.now()-97210000).toISOString();
    await context.request.post('http://127.0.0.1:9800/fixture/sports',{data:{nfl:{other_nfl:{state:'post',date:started,finished}}}});
    await until(async()=>!(await call('get')).config.scenes.some(s=>s.id===automatic[0].id),50000);
    await page.waitForFunction(()=>document.getElementById('tc-live-scenes-status').textContent.includes('This edited game scene has expired.'),{},{timeout:20000});
    await saveUI();assert.equal(await page.locator('#tc-scene-tabs [data-scene="'+automatic[0].id+'"]').count(),0);
    assert((await call('get')).config.scenes.some(s=>s.id===updated.scenes[0].id),'User-created scene survives final cleanup');
    assert.equal(await page.locator('#tc-layers [data-sort-id="'+automatic[0].widgets[0].id+'"]').count(),0,'Expired layer is removed after Save');
    // Turning an automatically created board into a favorite-team board makes it permanent.
    await page.locator('#tc-scene-tabs [data-scene="'+today.id+'"]').click();await page.locator('#tc-layers .tc-layer-select').click();
    await page.locator('[data-prop="scoreboardTeam"] option[value="23"]').waitFor({state:'attached'});
    await page.locator('[data-prop="scoreboardTeam"]').selectOption('23');assert.equal(await page.locator('[data-prop="scoreboardGame"]').inputValue(),'');
    assert.equal(await page.locator('#tc-scene-keep').isChecked(),true);assert.equal(await page.locator('#tc-scene-keep').isDisabled(),true);await saveUI();
    assert.equal((await call('get')).config.scenes.find(s=>s.id===today.id).autoGame,undefined);
    // League removal is immediate in the editor and survives old player polling data.
    const nbaAuto=(await call('get')).config.scenes.find(s=>s.autoGame?.league==='nba');
    await page.locator('#tc-scene-tabs [data-scene="'+nbaAuto.id+'"]').click();
    await page.locator('[data-live-scene-league="nba"]').uncheck();
    assert.equal(await page.locator('#tc-scene-tabs [data-scene="'+nbaAuto.id+'"]').count(),0);
    assert.equal(await page.locator('#tc-scene-tabs [data-scene="'+today.id+'"]').count(),1,'Permanent NBA scene survives');
    assert((await call('get')).config.scenes.some(s=>s.id===nbaAuto.id),'Panel changes wait for Save');
    const polled=page.waitForResponse(r=>r.url().includes('page=clock-api.php')&&r.request().method()==='POST'&&r.request().postDataJSON()?.action==='live');
    await polled;await page.waitForTimeout(100);assert.equal(await page.locator('#tc-scene-tabs [data-scene="'+nbaAuto.id+'"]').count(),0,'A stale poll must not restore an unchecked league');
    await saveUI();assert.equal((await call('get')).config.scenes.some(s=>s.autoGame?.league==='nba'),false);
    // Rechecking searches this league and restores scenes without the Create button.
    const searched=page.waitForRequest(r=>r.url().includes('page=clock-api.php')&&r.method()==='POST'&&r.postDataJSON()?.action==='sports'&&r.postDataJSON()?.league==='nba');
    await page.locator('[data-live-scene-league="nba"]').check();await searched;
    await until(async()=>await page.locator('#tc-scene-tabs [data-scene="'+nbaAuto.id+'"]').count()===1);
    await until(async()=>!await page.locator('#tc-create-live-scenes').isDisabled());await saveUI();
    // Explicit Create also restores a game that the user manually deleted.
    await page.locator('#tc-scene-tabs [data-scene="'+nbaAuto.id+'"]').click();await page.locator('#tc-delete-scene').click();
    await page.locator('#tc-create-live-scenes').click();await until(async()=>await page.locator('#tc-scene-tabs [data-scene="'+nbaAuto.id+'"]').count()===1);await until(async()=>!await page.locator('#tc-create-live-scenes').isDisabled());await saveUI();
    assert(!(await call('get')).config.liveScenes.ignored.includes('nba:'+nbaAuto.autoGame.id));
    await page.locator('[data-live-scene-league="nfl"]').uncheck();await page.locator('[data-live-scene-league="nba"]').uncheck();
    assert.equal(await page.locator('#tc-create-live-scenes').isDisabled(),true);await saveUI();
    const none=(await call('get')).config;assert.deepEqual(none.liveScenes.leagues,[]);assert.equal(none.scenes.some(s=>s.autoGame),false);assert(none.scenes.some(s=>s.id===today.id));
    // A search finishing after its league was unchecked cannot resurrect it.
    await page.route('**/*page=clock-api.php*',async route=>{const req=route.request();if(req.method()==='POST'&&req.postDataJSON()?.action==='sports'&&req.postDataJSON()?.league==='nhl'){const response=await route.fetch();await new Promise(r=>setTimeout(r,1000));await route.fulfill({response});}else await route.continue();});
    await page.locator('[data-live-scene-league="nhl"]').check();await page.locator('[data-live-scene-league="nhl"]').uncheck();await page.waitForTimeout(1800);
    assert.equal(await page.locator('#tc-scene-tabs [data-scene]').count(),none.scenes.length);await page.unroute('**/*page=clock-api.php*');await saveUI();
    await call('stop');
    const cases=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',`import json,io,base64
from clock.config import default_config,validate,widget
from clock.render import render
from clock.team_logos import TeamLogos
import tempfile
import sys
sys.path.insert(0,"tests")
from test_sports import game
from sports_fixtures import seed_logos
from pathlib import Path
folder=tempfile.TemporaryDirectory();seed_logos(Path(folder.name)/'logos');logos=TeamLogos(Path(folder.name)/'logos')
result=[]
for league in ('nfl','ncaaf','nba','nhl','mlb'):
 for phase in ('pre','in','post'):
  c=validate(dict(default_config(),brightness=100,timezone='America/New_York',widgets=[widget('scoreboard',0,0,128,64,scoreboardLeague=league,scoreboardTeam='1',scoreboardLogos=True,color='#ffffff')]))
  scores={league:[game(state=phase,home=17)]};out=io.BytesIO();render(c,1797188400,scores=scores,logos=logos).save(out,'PNG')
  result.append(dict(config=c,scores=scores,timestamp=1797188400000,png=base64.b64encode(out.getvalue()).decode(),label=league+'/'+phase))
for size in ((128,64),(512,256)):
 for hidden in (False,True):
  c=validate(dict(default_config(),width=size[0],height=size[1],brightness=100,timezone='America/New_York',widgets=[widget('scoreboard',0,0,*size,scoreboardText={'team':dict(font='pixel8x8',color='#ff00ff'),'status':dict(font='pixel',fontSize=8 if size[0]==128 else 28,color='#00ffff'),'meta':dict(visible=not hidden),'start':dict(visible=not hidden)})]))
  scores={'nfl':[game(home=17)]};out=io.BytesIO();render(c,1797188400,scores=scores,logos=logos).save(out,'PNG');result.append(dict(config=c,scores=scores,timestamp=1797188400000,png=base64.b64encode(out.getvalue()).decode(),label='score-text/'+str(size)+'/'+str(hidden)))
for league in ('nfl','ncaaf','nba','nhl','mlb'):
 for direction in ('left','right'):
  c=validate(dict(default_config(),brightness=100,timezone='America/New_York',widgets=[widget('ticker',0,10,128,14,source='espn',leagues=[league],sportsLogos=True,sportsNames='name',direction=direction)]))
  scores={league:[game(home=17)]};out=io.BytesIO();render(c,1797188400,scores=scores,logos=logos,animation_time=3.5).save(out,'PNG')
  result.append(dict(config=c,scores=scores,timestamp=1797188400000,elapsed=3.5,png=base64.b64encode(out.getvalue()).decode(),label='ticker/'+league+'/'+direction))
for age in (86399,86400,86401):
 for pinned in (False,True):
  now=1797188400;g=game('finished','post',home=27);g['finalAt']=now-age
  c=validate(dict(default_config(),brightness=100,timezone='America/New_York',widgets=[widget('scoreboard',0,0,128,64,scoreboardTeam='1',scoreboardGame='finished' if pinned else '')]))
  scores={'nfl':[g,game('next','pre',date='2026-12-20T18:00:00Z')]};out=io.BytesIO();render(c,now,scores=scores,logos=logos).save(out,'PNG');result.append(dict(config=c,scores=scores,timestamp=now*1000,png=base64.b64encode(out.getvalue()).decode(),label='final-window/'+str(age)+'/'+str(pinned)))
print(json.dumps(result))`],{cwd:root,encoding:'utf8',maxBuffer:3*1024*1024}));
    for(const test of cases){const result=await page.evaluate(async test=>{await TurtleRenderer.load();await TurtleRenderer.loadFonts(test.config);await TurtleRenderer.loadSportsLogos(test.config,test.scores,(await (await fetch('plugin.php?page=clock-api.php')).json()).data.teamLogos);const native=await new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);im.onerror=reject;im.src='data:image/png;base64,'+test.png;});const c=document.createElement('canvas'),n=document.createElement('canvas');TurtleRenderer.draw(c,test.config,test.timestamp,{},test.config.timezone,test.scores,test.elapsed||0);n.width=c.width;n.height=c.height;n.getContext('2d').drawImage(native,0,0);const a=c.getContext('2d').getImageData(0,0,c.width,c.height).data,b=n.getContext('2d').getImageData(0,0,c.width,c.height).data;let different=0;for(let i=0;i<a.length;i+=4)if(Math.abs(a[i]-b[i])>2||Math.abs(a[i+1]-b[i+1])>2||Math.abs(a[i+2]-b[i+2])>2)different++;return {different,png:c.toDataURL()};},test);if(result.different){fs.writeFileSync(path.join(root,'docs/panel-designer-sports-web.png'),Buffer.from(result.png.split(',')[1],'base64'));fs.writeFileSync(path.join(root,'docs/panel-designer-sports-native.png'),Buffer.from(test.png,'base64'));}assert.equal(result.different,0,'Native/preview scoreboard parity '+test.label);}
    assert.deepEqual(errors,[]);console.log('PASS: ESPN automatically loads with clock off; live/favorite/explicit selection, college football/MLB, scoreboard team/game/actions, streaming delay, saved styling, today pregame creation, background live score/clock updates without Refresh, 24-hour final cleanup with unsaved edits, permanent team conversion and native/browser parity including final-window boundaries.');
  }finally{await call('stop').catch(()=>{});await browser.close();}
})().catch(e=>{console.error(e);process.exit(1);});
