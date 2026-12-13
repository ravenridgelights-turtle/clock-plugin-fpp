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
  async function ready(){await page.waitForFunction(()=>document.getElementById('tc-dimensions').textContent.includes('128 × 64'));}
  try{
    await call('stop');await call('save',{config:c});await page.goto('http://127.0.0.1:9801/plugin.php?page=editor.php');await ready();
    await page.locator('#tc-add-widgets').evaluate(el=>el.open=true);
    await page.locator('[data-type="ticker"]').click();await page.locator('[data-prop="source"]').selectOption('espn');
    // Selecting ESPN loads scoreboard data without Start or Refresh.
    await page.locator('[data-game="fixture_nfl"]').waitFor();assert.equal((await call('get')).config.enabled,false);
    await page.locator('[data-load-teams="nfl"]').click();await page.locator('[data-team="1"][data-team-league="nfl"]').check();
    await page.locator('[data-prop="sportsLogos"]').check();await page.locator('[data-prop="sportsNames"]').selectOption('name');await page.locator('[data-prop="includeLive"]').check();await page.locator('[data-game="other_nfl"]').check();
    for(const league of ['ncaaf','mlb']){await page.locator('[data-league="'+league+'"]').check();await page.locator('[data-load-teams="'+league+'"]').click();}
    await page.locator('#tc-save').click();await page.waitForFunction(()=>!document.getElementById('tc-message').textContent.includes('Unsaved changes'));
    let saved=(await call('get')).config,ticker=saved.widgets[0];assert.equal(ticker.includeLive,true);assert.equal(ticker.sportsLogos,true);assert.equal(ticker.sportsNames,'name');assert.deepEqual(ticker.selectedGames.nfl,['other_nfl']);assert.deepEqual(ticker.teams.nfl,['1']);
    assert(ticker.leagues.includes('mlb'));assert(ticker.leagues.includes('ncaaf'));
    // A separate scoreboard has team/game choices and per-sport actions.
    await page.locator('[data-type="scoreboard"]').click();await page.locator('[data-prop="scoreboardTeam"]').selectOption('1');
    await page.locator('[data-prop="scoreboardGame"] option[value="fixture_nfl"]').waitFor({state:'attached'});
    await page.locator('[data-prop="scoreboardGame"]').selectOption('fixture_nfl');
    await page.locator('[data-prop="scoreboardStreaming"]').check();await page.locator('[data-prop="scoreboardDelay"]').fill('45');
    const actions=page.locator('.tc-sports > details');await actions.locator('summary').click();
    await page.locator('[data-score-event="touchdown"] [data-prop="sequence"]').selectOption('Test Sequence');
    await page.locator('[data-score-event="win"] [data-prop="actionType"]').selectOption('playlist');
    await page.locator('[data-score-event="win"] [data-prop="sequence"]').selectOption('Christmas Show');
    await page.locator('[data-prop="scoreboardActions"]').check();await page.locator('#tc-save').click();
    await page.waitForTimeout(300);saved=(await call('get')).config;const board=saved.widgets.find(w=>w.type==='scoreboard');
    assert.equal(board.scoreboardActions,true);assert.equal(board.scoreboardStreaming,true);assert.equal(board.scoreboardDelay,45);assert.equal(board.scoreActions.touchdown.sequence,'Test Sequence');assert.equal(board.scoreActions.win.actionType,'playlist');
    await page.reload();await ready();await page.locator('#tc-layers [data-sort-id="'+board.id+'"] .tc-layer-select').click();assert.equal(await page.locator('[data-prop="scoreboardDelay"]').inputValue(),'45');
    // New board remains opt-in after duplication.
    await page.getByRole('button',{name:'Duplicate',exact:true}).click();assert.equal(await page.locator('[data-prop="scoreboardActions"]').isChecked(),false);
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
for league in ('nfl','ncaaf','nba','nhl','mlb'):
 for direction in ('left','right'):
  c=validate(dict(default_config(),brightness=100,timezone='America/New_York',widgets=[widget('ticker',0,10,128,14,source='espn',leagues=[league],sportsLogos=True,sportsNames='name',direction=direction)]))
  scores={league:[game(home=17)]};out=io.BytesIO();render(c,1797188400,scores=scores,logos=logos,animation_time=3.5).save(out,'PNG')
  result.append(dict(config=c,scores=scores,timestamp=1797188400000,elapsed=3.5,png=base64.b64encode(out.getvalue()).decode(),label='ticker/'+league+'/'+direction))
print(json.dumps(result))`],{cwd:root,encoding:'utf8',maxBuffer:3*1024*1024}));
    for(const test of cases){const result=await page.evaluate(async test=>{await TurtleRenderer.load();await TurtleRenderer.loadSportsLogos(test.config,test.scores,(await (await fetch('plugin.php?page=clock-api.php')).json()).data.teamLogos);const native=await new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);im.onerror=reject;im.src='data:image/png;base64,'+test.png;});const c=document.createElement('canvas'),n=document.createElement('canvas');TurtleRenderer.draw(c,test.config,test.timestamp,{},test.config.timezone,test.scores,test.elapsed||0);n.width=c.width;n.height=c.height;n.getContext('2d').drawImage(native,0,0);const a=c.getContext('2d').getImageData(0,0,c.width,c.height).data,b=n.getContext('2d').getImageData(0,0,c.width,c.height).data;let different=0;for(let i=0;i<a.length;i+=4)if(Math.abs(a[i]-b[i])>2||Math.abs(a[i+1]-b[i+1])>2||Math.abs(a[i+2]-b[i+2])>2)different++;return {different,png:c.toDataURL()};},test);if(result.different){fs.writeFileSync(path.join(root,'docs/panel-designer-sports-web.png'),Buffer.from(result.png.split(',')[1],'base64'));fs.writeFileSync(path.join(root,'docs/panel-designer-sports-native.png'),Buffer.from(test.png,'base64'));}assert.equal(result.different,0,'Native/preview scoreboard parity '+test.label);}
    assert.deepEqual(errors,[]);console.log('PASS: ESPN automatically loads with clock off; live/favorite/explicit selection, college football/MLB, scoreboard team/game/actions, streaming delay, saved settings and native/browser parity for five sports.');
  }finally{await call('stop').catch(()=>{});await browser.close();}
})().catch(e=>{console.error(e);process.exit(1);});
