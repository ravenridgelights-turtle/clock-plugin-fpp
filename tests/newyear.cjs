// Exercise the New Year league and team controls against the PHP bridge.
// The badge is the synthetic striped image in sports_fixtures.py.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
(async()=>{
  const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1560,height:960}}),errors=[];
  page.setDefaultTimeout(12000);
  page.on('pageerror',e=>errors.push(e.message));
  page.on('dialog',d=>d.accept());
  const base='http://127.0.0.1:9801/plugin.php?plugin=clock-plugin-fpp&page=';
  async function call(action,extra={}){
    const reply=await page.request.post(base+'clock-api.php&nopage=1',{data:{action,...extra}});
    const v=await reply.json();assert(v.ok,v.error);return v.data;
  }
  const fixture=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',[
    'import json','from clock.config import default_config,validate,widget',
    "w=widget('countdown',0,0,128,64,id='tower',countdownPreset='newyear',countdownStyle='card',repeatYearly=True)",
    "print(json.dumps(validate(dict(default_config(),enabled=False,model='LED Panels',brightness=100,timezone='America/New_York',widgets=[w]))))"
  ].join('\n')],{encoding:'utf8'}));
  const prop=name=>page.locator('#tc-properties [data-prop="'+name+'"]');
  const choose=async()=>{
    await page.waitForFunction(()=>document.getElementById('tc-dimensions').textContent.includes('128 × 64'));
    await page.locator('#tc-show-preview').check();
    await page.locator('#tc-canvas').scrollIntoViewIfNeeded();
    await page.waitForFunction(()=>document.getElementById('tc-preview-caption').textContent.includes('128 × 64'));
    await page.locator('#tc-library-tabs [data-tab="layers"]').click();
    await page.locator('#tc-layers [data-sort-id="tower"] .tc-layer-select').click();
    await page.locator('#tc-property-tabs [data-tab="content"]').click();
  };
  const save=async()=>{
    await page.locator('#tc-save').click();
    await page.waitForFunction(()=>document.getElementById('tc-unsaved').hidden);
    return (await call('get')).config.widgets[0];
  };
  try{
    await call('stop');await call('save',{config:fixture});
    await page.goto(base+'editor.php');await choose();
    assert.equal(await prop('newYearLeague').inputValue(),'');
    assert.equal(await prop('newYearTeam').count(),0);
    await prop('newYearLeague').selectOption('ncaaf');
    const search=page.getByRole('searchbox',{name:'Find a New Year team'});
    await search.fill('Georgia Tech');
    await page.locator('.tc-team-results [data-choice="59"]').click();
    await page.getByText('Logo ready',{exact:true}).waitFor();
    await page.getByRole('button',{name:'Preview ball drop',exact:true}).click();
    await page.locator('#tc-canvas').scrollIntoViewIfNeeded();
    await page.waitForFunction(()=>{
      const c=document.getElementById('tc-canvas'),p=c.getContext('2d').getImageData(0,0,53,64).data;
      for(let i=0;i<p.length;i+=4)if(p[i]===40&&p[i+1]===100&&p[i+2]===255)return true;
      return false;
    });
    await page.locator('#tc-canvas').screenshot({path:'docs/panel-designer-logo-drop.png'});
    assert(await prop('newYearLogoFireworks').isChecked());
    await page.getByRole('button',{name:'Preview fireworks',exact:true}).click();
    await page.locator('#tc-canvas').scrollIntoViewIfNeeded();
    await page.waitForFunction(()=>{
      const c=document.getElementById('tc-canvas'),p=c.getContext('2d').getImageData(0,0,53,64).data;
      let stripe=0;
      for(let i=0;i<p.length;i+=4)if(p[i]===40&&p[i+1]===100&&p[i+2]===255)stripe++;
      return stripe>360;
    });
    await page.locator('#tc-canvas').screenshot({path:'docs/panel-designer-logo-fireworks.png'});
    await page.getByRole('button',{name:'Back to live countdown',exact:true}).click();
    await prop('newYearLogoFireworks').uncheck();
    const w=await save();
    assert.deepEqual([w.newYearLeague,w.newYearTeam,w.newYearTeamName],['ncaaf','59','Georgia Tech Yellow Jackets']);
    assert(w.newYearAnimation);
    await page.reload();await choose();
    assert.equal(await prop('newYearLogoFireworks').isChecked(),false);
    assert.equal(await page.locator('#tc-properties .tc-followed-team strong').textContent(),'Georgia Tech Yellow Jackets');
    await prop('newYearLeague').selectOption('nfl');
    assert.equal(await prop('newYearTeam').inputValue(),'');
    await prop('newYearTeam').selectOption('23');
    assert.equal(await page.locator('#tc-properties .tc-followed-team strong').textContent(),'Pittsburgh Fixture Team');
    await prop('newYearLeague').selectOption('');
    const cleared=await save();
    assert.deepEqual([cleared.newYearLeague,cleared.newYearTeam,cleared.newYearTeamName],['','','']);
    assert.deepEqual(errors,[]);
    console.log('PASS New Year logo selection, on-canvas drop, saved team, league switch and crystal fallback');
  }catch(e){
    console.error('Editor errors',errors,await page.evaluate(()=>({
      preview:document.getElementById('tc-preview-caption')?.textContent,
      layers:[...document.querySelectorAll('#tc-layers [data-sort-id]')].map(el=>el.dataset.sortId),
      message:document.getElementById('tc-message')?.textContent
    })));
    throw e;
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
