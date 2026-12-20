const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {execFileSync}=require('node:child_process');

(async()=>{
  const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),args:['--no-sandbox']});
  const context=await browser.newContext({viewport:{width:1560,height:1080}}),page=await context.newPage(),errors=[],imageRequests=[];
  page.on('pageerror',e=>errors.push(e.message));page.on('dialog',d=>d.accept());page.on('request',r=>{if(r.url().includes('page=image.php'))imageRequests.push(r.url());});
  const api='http://127.0.0.1:9801/plugin.php?plugin=clock-plugin-fpp&page=clock-api.php&nopage=1';
  const call=async(action,extra={})=>{const r=await context.request.post(api,{data:{action,...extra}}),result=await r.json();assert.equal(result.ok,true,result.error);return result.data;};
  const state=async()=>await(await context.request.get('http://127.0.0.1:9800/fixture/fpp')).json();
  async function until(fn,timeout=12000){const end=Date.now()+timeout;while(Date.now()<end){if(await fn())return;await new Promise(r=>setTimeout(r,100));}throw new Error('GIF condition timed out');}
  const root=path.join(__dirname,'..');
  const fixture=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',`
import base64,json,sys
sys.path.insert(0,'tests')
from test_gif import gif_bytes
from clock.config import default_config,validate
from PIL import Image,ImageDraw
import io
c=validate(dict(default_config(),widgets=[],enabled=False,model='LED Panels',timezone='UTC',brightness=100,animationFPS=2))
photo=Image.new('RGBA',(295,221));photo.putdata([(x%256,y%256,(3*x+7*y)%256,(x+y)%256) for y in range(221) for x in range(295)])
image=io.BytesIO();photo.save(image,'PNG')
print(json.dumps(dict(photo=base64.b64encode(image.getvalue()).decode(),config=c,fireworks=base64.b64encode(gif_bytes((16,8))+b'\\0'*600000).decode(),transparent=base64.b64encode(gif_bytes((16,8),(500,500,500,500),True)).decode())))
`],{encoding:'utf8',cwd:root,maxBuffer:4*1024*1024}));
  const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'turtle-gif-'));
  try{
    await call('stop');await context.request.post('http://127.0.0.1:9800/fixture/fpp',{data:{status:{status:0,status_name:'idle',current_sequence:'',sequence_filename:''}}});
    await call('save',{config:fixture.config});
    await page.addInitScript(()=>localStorage.setItem('tc-stacked','true'));
    await page.goto('http://127.0.0.1:9801/plugin.php?page=editor.php');
    await page.waitForSelector('#tc-scene-tabs [role="tab"]');
    await page.locator('#tc-add-widgets > summary').click();
    assert.match(await page.locator('#tc-upload').getAttribute('accept'),/image\/gif/);
    assert.equal(await page.locator('#tc-gif-rendering').inputValue(),'panel');
    await page.locator('#tc-image-library > summary').click();
    await page.locator('#tc-upload').setInputFiles({name:'New Year Fireworks.GIF',mimeType:'image/gif',buffer:Buffer.from(fixture.fireworks,'base64')});
    await until(async()=>(await page.locator('#tc-upload-status').textContent()).includes('Uploaded New Year Fireworks.GIF'),20000);
    let saved=await call('get');const fireworks=saved.images.find(im=>im.name==='New Year Fireworks.GIF');
    assert.equal(fireworks.rendering,'panel');assert.equal(fireworks.animation.frames,4);assert.equal(await page.locator('#tc-upload').isDisabled(),false);
    await page.locator('#tc-background-image').selectOption(fireworks.id);
    assert.match(await page.locator('#tc-background-image option:checked').textContent(),/GIF/);
    await page.locator('#tc-upload').setInputFiles({name:'Transparent sparks.gif',mimeType:'image/gif',buffer:Buffer.from(fixture.transparent,'base64')});
    await until(async()=>(await page.locator('#tc-upload-status').textContent()).includes('Uploaded Transparent sparks.gif'));
    saved=await call('get');const sparks=saved.images.find(im=>im.name==='Transparent sparks.gif');assert.equal(sparks.animation.frames,4);
    await page.locator('#tc-upload-zone').evaluate((el,b64)=>{
      const dataTransfer=new DataTransfer();
      dataTransfer.items.add(new File([Uint8Array.from(atob(b64),c=>c.charCodeAt(0))],'Still image sample.png',{type:'image/png'}));
      el.dispatchEvent(new DragEvent('dragover',{dataTransfer,cancelable:true}));
      if(!el.classList.contains('border-primary'))throw Error('The media drop target did not highlight');
      el.dispatchEvent(new DragEvent('drop',{dataTransfer,cancelable:true}));
    },fixture.photo);
    await until(async()=>(await page.locator('#tc-upload-status').textContent()).includes('Uploaded Still image sample.png'));
    saved=await call('get');const still=saved.images.find(im=>im.name==='Still image sample.png');assert.ok(still);
    await page.locator('#tc-media-kind').selectOption('gif');
    await page.locator('#tc-media-search').fill('sparks');
    await until(async()=>await page.locator('#tc-images article').count()===1&&await page.locator('#tc-images').textContent().then(t=>t.includes('sparks')));
    await page.getByRole('button',{name:'Preview Transparent sparks.gif',exact:true}).click();
    await page.locator('#tc-media-viewer canvas').waitFor();
    await page.getByRole('button',{name:'Toggle actual pixel size'}).click();
    assert.equal(await page.locator('#tc-media-viewer canvas.tc-native').count(),1);
    await page.getByRole('button',{name:'Close preview',exact:true}).click();
    await page.locator('#tc-media-space progress').waitFor();
    assert.match(await page.locator('#tc-media-space').textContent(),/reserved/);
    assert.equal((await call('live')).images,undefined,'Periodic updates omit image catalogs');
    await page.locator('#tc-image-library > summary').click();
    const served=await context.request.get('http://127.0.0.1:9801/plugin.php?page=image.php&image='+fireworks.id);
    assert.equal(served.status(),200);assert.match(served.headers()['content-type'],/image\/png/,'Prepared frames are served locally as a sanitized PNG sheet');

    // Fixed elapsed times compare identical prepared animation frames in both
    // renderers, including disposal/transparency and later widget layers.
    const assets=await Promise.all([fireworks,sparks,still].map(im=>call('export_image',{id:im.id}))),cases=[];
    for(const fps of [2,5])for(const fit of ['cover','contain','stretch'])for(const elapsed of [0,.2,.5,1,2.1]){
      cases.push({label:'GIF background '+fps+'/'+fit+'/'+elapsed,elapsed,config:{...fixture.config,animationFPS:fps,backgroundImage:fireworks.id,backgroundFit:fit,backgroundOpacity:100,widgets:[]}});
    }
    for(const elapsed of [0,.5,1,1.5])cases.push({label:'transparent GIF and layers '+elapsed,elapsed,config:{...fixture.config,animationFPS:5,background:'#120020',backgroundImage:fireworks.id,backgroundFit:'cover',backgroundOpacity:60,widgets:[{id:'sparks',type:'image',x:8,y:8,w:32,h:16,image:sparks.id,fit:'stretch',opacity:100,background:''},{id:'front',type:'line',x:12,y:12,w:5,h:3,color:'#ffffff',background:''}]}});
    for(const [width,height] of [[40,45],[37,46],[87,46],[128,64],[256,128],[25,75],[100,1],[1,100]])for(const fit of ['contain','cover','stretch'])for(const opacity of [45,100]){
      cases.push({label:'still filter '+width+'x'+height+'/'+fit+'/'+opacity,elapsed:0,config:{...fixture.config,width:256,height:128,background:'#120020',widgets:[{id:'still',type:'image',x:0,y:0,w:width,h:height,image:still.id,fit,opacity,background:''}]}});
    }
    for(const pictureMotion of ['left','downRight','vector','tileRight','bounce','wiggle','peekUp','peek90','peek180','peek270','zoomOut','wave']){
      for(const elapsed of [.25,1.5,3.6])cases.push({label:'picture '+pictureMotion+' '+elapsed,elapsed,config:{...fixture.config,animationFPS:5,background:'#120020',widgets:[{id:'traveler',type:'image',x:0,y:0,w:128,h:64,image:sparks.id,fit:'contain',opacity:100,artWidth:32,travelSeconds:4,travelTiming:'duration',artEndX:24,artEndY:-8,gifSpeed:150,travelRepeat:'pingpong',pictureMotion}]}});
    }
    for(const elapsed of [0,.75,1.5])cases.push({label:'trim and key '+elapsed,elapsed,config:{...fixture.config,animationFPS:5,background:'#120020',widgets:[{id:'keyed',type:'image',x:0,y:0,w:128,h:64,image:sparks.id,fit:'contain',opacity:100,trimTransparent:true,transparentBlack:true,blackThreshold:12,artNative:true}]}});
    const expected=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',`
import base64,io,json,sys,tempfile
from clock.images import Images
from clock.config import validate
from clock.render import render
request=json.load(sys.stdin);results=[]
with tempfile.TemporaryDirectory() as root:
 images=Images(root)
 for asset in request['assets']:
  result=images.upload(asset['data'],asset['name'],asset.get('animation'))
  assert result['id']==asset['id']
 for case in request['cases']:
  out=io.BytesIO();render(validate(case['config']),1797080400,images=images,animation_time=case['elapsed']).save(out,'PNG')
  results.append(base64.b64encode(out.getvalue()).decode())
json.dump(results,sys.stdout)
`],{encoding:'utf8',input:JSON.stringify({assets,cases}),cwd:root,maxBuffer:4*1024*1024}));
    for(let i=0;i<cases.length;i++){
      const difference=await page.evaluate(async({test,png,assets})=>{
        const c=test.config;await TurtleRenderer.loadImages(c,assets);
        const im=await new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>resolve(im);im.onerror=reject;im.src='data:image/png;base64,'+png;});
        const expected=document.createElement('canvas');expected.width=c.width;expected.height=c.height;expected.getContext('2d').drawImage(im,0,0);
        const actual=document.createElement('canvas');TurtleRenderer.draw(actual,c,1797080400000,{},'UTC',{},test.elapsed);
        const a=actual.getContext('2d').getImageData(0,0,c.width,c.height).data,b=expected.getContext('2d').getImageData(0,0,c.width,c.height).data;let different=0;
        for(let j=0;j<a.length;j+=4)if(Math.abs(a[j]-b[j])>2||Math.abs(a[j+1]-b[j+1])>2||Math.abs(a[j+2]-b[j+2])>2)different++;
        return different;
      },{test:cases[i],png:expected[i],assets});
      assert.equal(difference,0,cases[i].label);
    }
    await page.evaluate(()=>{const original=TurtleRenderer.draw;window.gifDraws=0;TurtleRenderer.draw=(...args)=>{window.gifDraws++;return original(...args);};});
    await page.locator('#tc-start').click();await until(async()=>(await call('get')).status.state==='running');
    const first=await state();await page.waitForTimeout(1600);const last=await state();
    assert.ok(last.frames-first.frames>=2,'GIF-only backgrounds must animate without tickers or marquees');assert.ok(last.frames-first.frames<=4,'GIF playback uses the selected 2 fps cap');
    const statusCalls=last.paths.filter(p=>p[1]==='/api/fppd/status').length-first.paths.filter(p=>p[1]==='/api/fppd/status').length;assert.ok(statusCalls<=2,'GIF animation never polls FPP at frame rate');
    await page.locator('#tc-show-preview').uncheck();const count=await page.evaluate(()=>window.gifDraws),requests=imageRequests.length;
    await page.locator('#tc-background-image').selectOption(sparks.id);await page.waitForTimeout(1200);
    assert.equal(await page.evaluate(()=>window.gifDraws),count,'Preview off stops GIF preview rendering');assert.equal(imageRequests.length,requests,'Preview off prevents new image loads');
    await page.locator('#tc-background-image').selectOption(fireworks.id);
    await page.locator('[data-type="image"]').click();await page.locator('[data-prop="image"]').selectOption(sparks.id);
    await page.locator('[data-prop="w"]').fill('32');await page.locator('[data-prop="h"]').fill('16');
    await page.locator('#tc-save').click();await until(async()=>!(await page.locator('#tc-unsaved').isVisible()));
    const downloadPromise=page.waitForEvent('download');await page.locator('#tc-export').click();const downloaded=await downloadPromise;
    const exported=path.join(tmp,'Animated-scenes.json');await downloaded.saveAs(exported);const bundle=JSON.parse(fs.readFileSync(exported,'utf8'));
    assert.equal(bundle.assets.length,2);assert.ok(bundle.assets.every(asset=>asset.animation.frames===4&&asset.rendering==='panel'),'Export includes animations, preparation mode and timing');
    await page.locator('#tc-import').setInputFiles(exported);
    await page.locator('#tc-import-review').waitFor({state:'visible'});
    assert.match(await page.locator('#tc-import-summary').textContent(),/widgets/);
    await page.locator('#tc-import-replace').click();await until(async()=>(await page.locator('#tc-message').textContent()).includes('imported'),20000);
    await page.locator('#tc-save').click();await until(async()=>!(await page.locator('#tc-unsaved').isVisible()));
    saved=await call('get');assert.equal(saved.config.backgroundImage,fireworks.id);assert.equal(saved.config.widgets[0].image,sparks.id);
    await page.locator('#tc-show-preview').check();await page.reload();await page.waitForSelector('#tc-scene-tabs [role="tab"]');
    assert.match(await page.locator('#tc-background-image option:checked').textContent(),/GIF/);
    await page.locator('#tc-image-library').evaluate(el=>el.open=true);
    await page.locator('#tc-media-search').fill('');
    await page.locator('#tc-media-kind').selectOption('all');
    const photo=page.locator('#tc-images article').filter({hasText:'Still image sample.png'});
    await photo.locator('summary').click();
    await photo.getByLabel('Display name').fill('December photo');
    await photo.getByLabel('Folder',{exact:true}).fill('Holiday');
    await photo.getByLabel('Favorite',{exact:true}).check();
    await photo.getByRole('button',{name:'Save details for Still image sample.png'}).click();
    await page.getByRole('button',{name:'Preview December photo',exact:true}).waitFor();
    await page.locator('#tc-media-folder').selectOption('favorites');
    await until(async()=>await page.locator('#tc-images article').count()===1);
    const kept=(await call('media_page',{folder:'folder:Holiday'})).items[0];
    assert.equal(kept.id,still.id);assert(kept.favorite&&kept.thumbnail);
    await page.locator('#tc-upload').setInputFiles([
      {name:'again.png',mimeType:'image/png',buffer:Buffer.from(fixture.photo,'base64')},
      {name:'invalid.png',mimeType:'image/png',buffer:Buffer.from('failed decode')}
    ]);
    await until(async()=>(await page.locator('#tc-upload-status').textContent()).includes('1 of 2 ready · 1 reused · 1 failed'));
    await page.locator('#tc-media-folder').selectOption('');
    await page.getByRole('button',{name:'Replace New Year Fireworks.GIF in layout',exact:true}).click();
    await page.getByRole('button',{name:'Replace with December photo',exact:true}).click();
    assert.equal(await page.locator('#tc-background-image').inputValue(),still.id);
    assert.equal((await call('get')).config.backgroundImage,fireworks.id);
    await page.locator('#tc-undo').click();
    assert.equal(await page.locator('#tc-background-image').inputValue(),fireworks.id);
    const clipPath=path.join(tmp,'Library clip.mp4');
    execFileSync('ffmpeg',['-v','error','-f','lavfi','-i','color=c=red:s=64x32:r=10','-t','1','-threads','1','-pix_fmt','yuv420p',clipPath]);
    await page.locator('#tc-upload').setInputFiles(clipPath);
    await until(async()=>(await page.locator('#tc-upload-status').textContent()).includes('Uploaded Library clip.mp4'));
    await page.locator('#tc-media-kind').selectOption('video');
    await page.getByRole('button',{name:'Preview Library clip.mp4',exact:true}).click();
    await page.locator('#tc-media-viewer img').waitFor({timeout:12000});
    await page.getByRole('button',{name:'Close preview',exact:true}).click();
    await until(async()=>await page.locator('#tc-media-viewer img').count()===0);
    await page.getByRole('button',{name:'Use Library clip.mp4',exact:true}).click();
    await page.evaluate(()=>{window.showSaveFilePicker=undefined;TurtleTeams.remember('ncaaf','favorites','59');});
    const backup=page.waitForEvent('download');await page.locator('#tc-backup').click();
    const archive=path.join(tmp,'Project.tar');await (await backup).saveAs(archive);
    assert.match(execFileSync('tar',['tf',archive],{encoding:'utf8'}),/videos\/\w+\.mp4/);
    await page.evaluate(()=>localStorage.removeItem('tc-ncaaf-favorites'));
    await page.locator('#tc-import').setInputFiles(archive);
    await page.locator('#tc-import-review').waitFor({state:'visible'});
    await page.locator('#tc-import-favorites').check();
    await page.locator('#tc-import-replace').click();
    await until(async()=>await page.evaluate(()=>TurtleTeams.read('ncaaf','favorites').includes('59')),20000);
    assert(await page.locator('#tc-unsaved').isVisible());
    await call('stop');assert.deepEqual(errors,[],'GIF browser errors');
    console.log('PASS: GIF file picker, panel-pixel preparation, filtered still-image crop/fit/alpha parity, large chunked upload, prepared local frames, native/browser timing and transparency parity, background and widget layering, 2/5 fps playback, lightweight status checks, preview off/no loads, animated export/import and reload.');
  }finally{await browser.close();fs.rmSync(tmp,{recursive:true,force:true});}
})().catch(e=>{console.error(e);process.exit(1);});
