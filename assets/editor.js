(() => {
  'use strict';
  const API='plugin.php?plugin=clock-plugin-fpp&page=clock-api.php&nopage=1';
  const $=id=>document.getElementById('tc-'+id),clone=v=>JSON.parse(JSON.stringify(v));
  const sceneFields=['widgets','brightness','background','backgroundImage','backgroundFit','backgroundOpacity'];
  const labels={clock:'Clock / time',date:'Date',weekday:'Day of week',weekdays:'Weekday strip',temperature:'Temperature',weather:'Weather text',icon:'Weather icon',humidity:'Humidity',wind:'Wind speed',countdown:'Countdown',text:'Custom text',line:'Divider',rectangle:'Border',ticker:'Scrolling ticker',tune:'Tune To station',image:'Image',marquee:'Marquee border'};
  const fonts={sansBold:'Sans serif · Bold',sansItalic:'Sans serif · Italic',sansBoldItalic:'Sans serif · Bold italic',monoBold:'Monospace · Bold',serifBold:'Serif · Bold',serifItalic:'Serif · Italic',pixel7x10bold:'Pixel bold 7 × 10',pixel12x15bold:'Pixel bold 12 × 15',pixel:'Pixel 5 × 7',compact:'Compact 3 × 5',bold:'Bold pixel 7 × 9',dots:'Dot matrix',seven:'Seven segment · beveled',sevenSolid:'Seven segment · joined',sans:'Sans serif',mono:'Monospace',serif:'Serif',pixel8x8:'Pixel 8 × 8',pixel8x12:'Pixel 8 × 12',pixel8x16:'Pixel narrow 8 × 16',pixel10x16:'Pixel 10 × 16',pixel12x20:'Pixel 12 × 20',pixel16x24:'Pixel 16 × 24',pixel16x24bold:'Pixel bold 16 × 24',pixel24x32:'Pixel 24 × 32',pixel24x32bold:'Pixel bold 24 × 32'};
  let workspace=null;
  let config,selected='',catalog={models:[],sequences:[],playlists:[]},live={},offset=0,systemZone='UTC',dirty=false,undo=[],redo=[],timer=null,pollTimer=null,disposed=false,pollBusy=false,previewGeneration=0,fontKey='',imageKey='',emojiKey='',timerRate=0,animationOffset=0,teamCatalog={};
  function element(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;}
  function message(text,error=false){$('message').textContent=text;$('message').className='alert py-2 '+(error?'alert-danger':'alert-secondary');}
  async function api(action,data={}){
    const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),22000);
    try{
      const r=await fetch(API,{method:action==='get'?'GET':'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},...(action==='get'?{}:{body:JSON.stringify({action,...data})}),signal:controller.signal});
      const result=await r.json();if(!r.ok||!result.ok)throw new Error(result.error||'Clock request failed.');return result.data;
    }catch(e){if(e.name==='AbortError')throw new Error('Clock service timed out. Check the plugin log.');throw e;}
    finally{clearTimeout(timeout);}
  }
  async function action(fn){try{await fn();}catch(e){message(e.message,true);}}
  function stopFollowing(){$('follow-scenes').checked=false;}
  function sceneCurrent(){return config?.scenes.find(s=>s.id===config.selectedScene);}
  function storeScene(){const scene=sceneCurrent();if(scene)for(const key of sceneFields)scene[key]=config[key];}
  function bindScene(){const scene=sceneCurrent();if(scene)for(const key of sceneFields)config[key]=scene[key];}
  function useConfig(next){config=next;bindScene();if(!config.widgets.some(w=>w.id===selected))selected='';}
  function changed(){stopFollowing();storeScene();dirty=true;$('unsaved').hidden=false;updateDimensions();schedulePreview();draw();}
  function checkpoint(){if(!config)return;stopFollowing();storeScene();undo.push(clone(config));if(undo.length>40)undo.shift();redo=[];historyButtons();}
  function historyButtons(){$('undo').disabled=!undo.length;$('redo').disabled=!redo.length;}
  let previewStart=performance.now()/1000,previewHold=null;
  function previewTiming(){
    const playing=$('follow-scenes').checked&&!dirty?playingScene():null;
    if(playing){const elapsed=playing.elapsed??(playing.remaining!=null?playing.duration-playing.remaining:0);return {elapsed,duration:playing.remaining!=null?playing.duration:null};}
    const duration=sceneCurrent()?.duration||15;return {elapsed:previewHold??((performance.now()/1000-previewStart)%duration),duration};
  }
  function replayPreview(){stopFollowing();previewHold=null;previewStart=performance.now()/1000;draw();}
  function now(){return Date.now()+offset;}
  function tz(){return config.timezone==='system'?systemZone:config.timezone;}
  function updateDimensions(){workspace?.refresh();$('dimensions').textContent=config.width+' × '+config.height+' pixels';$('brightness-value').textContent=config.brightness+'%';}
  function current(){return config?.widgets.find(w=>w.id===selected);}
  function ordered(items,id,before){const item=items.find(a=>a.id===id);if(!item||before===id)return items;const next=items.filter(a=>a!==item),at=before?next.findIndex(a=>a.id===before):next.length;next.splice(at<0?next.length:at,0,item);return next;}
  function sceneTabs(){
    const list=$('scene-tabs');list.replaceChildren();
    for(const scene of config.scenes){
      const row=element('div','tc-scene-tab'+(scene.id===config.selectedScene?' active':'')+(!scene.enabled?' disabled':''));row.dataset.sortId=scene.id;
      const grip=element('button','btn tc-grip','⠿');grip.type='button';grip.setAttribute('aria-label','Reorder scene '+scene.name);grip.addEventListener('pointerdown',stopFollowing);
      const pick=element('button','btn tc-scene-pick',scene.name);pick.type='button';pick.dataset.scene=scene.id;pick.setAttribute('role','tab');pick.setAttribute('aria-selected',String(scene.id===config.selectedScene));pick.title=scene.name+' · '+scene.duration+' seconds';pick.addEventListener('click',()=>selectScene(scene.id));
      pick.addEventListener('keydown',e=>{if(!['ArrowLeft','ArrowRight'].includes(e.key))return;e.preventDefault();e.stopPropagation();const i=config.scenes.indexOf(scene),next=config.scenes[(i+(e.key==='ArrowRight'?1:config.scenes.length-1))%config.scenes.length];selectScene(next.id);$('scene-tabs').querySelector('[data-scene="'+next.id+'"]').focus();});
      row.append(grip,pick);list.append(row);window.TurtleSort(grip,row,list,'tabs',(id,before)=>{checkpoint();config.scenes=ordered(config.scenes,id,before);changed();sceneTabs();});
    }
    $('add-scene').disabled=config.scenes.length>=16;$('duplicate-scene').disabled=config.scenes.length>=16;$('delete-scene').disabled=config.scenes.length<=1;
    sceneStatus();
  }
  function sceneControls(){const scene=sceneCurrent();if(!scene)return;for(const key of ['name','duration'])$('scene-'+key).value=scene[key];for(const key of ['enabled','day','night'])$('scene-'+key).checked=scene[key];}
  function selectScene(id,following=false,redraw=true){
    if(!config.scenes.some(s=>s.id===id))return;if(!following)stopFollowing();storeScene();config.selectedScene=id;bindScene();selected='';fontKey=imageKey=emojiKey='';if(!following){previewStart=performance.now()/1000;previewHold=null;}
    settings();sceneTabs();layers();properties();bounds();schedulePreview();if(redraw)draw();
  }
  function addScene(duplicate=false){
    if(config.scenes.length>=16)throw new Error('Use up to 16 scenes.');
    if(duplicate&&config.scenes.reduce((n,s)=>n+s.widgets.length,0)+config.widgets.length>320)throw new Error('Use up to 320 widgets across all scenes.');checkpoint();
    const scene=duplicate?clone(sceneCurrent()):{name:'Scene '+(config.scenes.length+1),enabled:true,duration:15,day:true,night:true,widgets:[],brightness:config.brightness,background:'#000000',backgroundImage:'',backgroundFit:'cover',backgroundOpacity:100};
    scene.id='scene_'+Date.now().toString(36)+'_'+Math.random().toString(36).slice(2,6);
    if(duplicate){scene.name+=' copy';scene.widgets.forEach(w=>{w.id=newWidget(w.type).id;w.trigger=false;});}
    config.scenes.splice(config.scenes.indexOf(sceneCurrent())+1,0,scene);selectScene(scene.id);changed();
    if(duplicate)message('Scene duplicated. Countdown playback actions in the copy are off until you enable them.');
  }
  function deleteScene(){if(config.scenes.length<=1)return;checkpoint();const id=config.selectedScene,index=config.scenes.findIndex(s=>s.id===id);config.scenes.splice(index,1);if(config.singleScene===id)config.singleScene=config.scenes[0].id;config.selectedScene=config.scenes[Math.min(index,config.scenes.length-1)].id;bindScene();selected='';changed();settings();sceneTabs();layers();properties();bounds();}
  function playingScene(){
    const scene=live.scene;if(!scene?.id)return null;const pool=scene.pool||[];let id=scene.id,remaining=scene.remaining;
    if(scene.mode==='cycle'&&remaining!=null&&live.status?.state==='running'&&pool.length){let elapsed=Math.max(0,now()/1000-live.serverTime);if(elapsed>=remaining){elapsed-=remaining;const total=pool.reduce((n,s)=>n+s.duration,0);elapsed%=total;let i=pool.findIndex(s=>s.id===id);do{i=(i+1)%pool.length;remaining=pool[i].duration;if(elapsed<remaining){id=pool[i].id;remaining-=elapsed;break;}elapsed-=remaining;}while(true);}else remaining-=elapsed;}
    const current=config.scenes.find(s=>s.id===id);const elapsed=scene.id===id?(scene.elapsed||0)+(live.status?.state==='running'?Math.max(0,now()/1000-live.serverTime):0):(current?.duration||scene.duration)-remaining;return {...scene,id,remaining,elapsed,name:current?.name||scene.name,duration:current?.duration||scene.duration};
  }
  function sceneStatus(){if(!config)return;const playing=playingScene();for(const row of $('scene-tabs').children)row.classList.toggle('playing',!!(config.enabled&&playing&&row.dataset.sortId===playing.id));$('scene-status').textContent=!config.enabled?'Clock is off.':playing?('On panels: '+playing.name+' · '+(playing.mode==='single'?'holding scene':(playing.phase?playing.phase+' cycle':'scene cycle'))+(playing.remaining!=null?' · '+Math.ceil(playing.remaining)+' seconds remaining':'')+(live.status?.state!=='running'?' · '+(live.status?.state||'starting'):'')):(live.status?.message||'Waiting for an enabled scene.');}
  function solarStatus(){const s=live.solar;if(!s){$('solar-status').textContent='Solar times load from FPP when day/night playback starts.';return;}const format=value=>new Intl.DateTimeFormat('en-US',{timeZone:s.timezone,hour:'numeric',minute:'2-digit'}).format(value*1000);$('solar-status').textContent=(s.phase?'Current period: '+s.phase+'. ':'')+(s.events?.day?'Day '+format(s.events.day)+' · Night '+format(s.events.night)+' · '+s.timezone+'. ':'')+(s.error||'');}
  function draw(){
    if(!config||!$('show-preview').checked||document.hidden||disposed)return;
    try{
      if($('follow-scenes').checked&&!dirty){const playing=playingScene();if(playing?.id&&playing.id!==config.selectedScene)selectScene(playing.id,true,false);}
      const nextFonts=config.widgets.flatMap(w=>[w.font,w.countdownLabelFont]).join(',');
      if(fontKey!==nextFonts){fontKey=nextFonts;window.TurtleRenderer.loadFonts(config).then(draw).catch(()=>message('Could not load an installed font. Pixel fonts remain available.',true));}
      const weather=$('sample').checked?{temp:72,humidity:61,wind:4,code:2,isDay:true,units:config.weather.units}:live.weather||{};
      const nextImages=[config.backgroundImage,...config.widgets.map(w=>w.image||'')].join(',');
      if(imageKey!==nextImages){imageKey=nextImages;window.TurtleRenderer.loadImages(config,live.images||[]).then(()=>{schedulePreview();draw();}).catch(e=>message(e.message,true));}
      const nextEmoji=window.TurtleRenderer.parts(now(),tz()).month+'|'+JSON.stringify(config.widgets.map(w=>['text','label','station','band','doneText','countdownIcon','countdownTitle','countdownIconMode','countdownPreset','countdownStyle'].map(key=>w[key]||'')));
      if(emojiKey!==nextEmoji){emojiKey=nextEmoji;window.TurtleRenderer.loadEmoji(config,now(),tz()).then(draw).catch(e=>message(e.message,true));}
      const timing=previewTiming();window.TurtleRenderer.draw($('canvas'),config,now(),weather,tz(),live.sports||{},timing.elapsed,timing.duration);bounds();
      $('preview-time').max=sceneCurrent()?.duration||15;$('preview-time').value=Math.min(+$('preview-time').max,timing.elapsed);$('preview-seconds').textContent=timing.elapsed.toFixed(1)+' s';
      sceneStatus();
      $('preview-caption').textContent=($('sample').checked?'Sample weather · ':'Live preview · ')+config.width+' × '+config.height+' · Drag to move; drag the corner to resize.'+(previewHold!=null?' · Preview paused. Replay to resume.':'');
    }catch(e){message('Preview: '+e.message,true);}
  }
  function schedulePreview(){
    if(!config||!$('show-preview').checked||document.hidden||disposed){clearInterval(timer);timer=null;timerRate=0;return;}
    const moving=window.TurtleRenderer.isMoving(config,live.images||[]),rate=moving?(config.animationFPS||2):1;
    if(timer&&timerRate===rate)return;clearInterval(timer);timerRate=rate;timer=setInterval(draw,1000/rate);
  }
  async function previewToggle(){
    const mine=++previewGeneration,on=$('show-preview').checked;localStorage.setItem('tc-show-preview',String(on));
    clearInterval(timer);timer=null;$('preview-wrap').hidden=!on;$('preview-off').hidden=on;$('output-preview').disabled=!on;
    if(!on){$('actual-wrap').hidden=true;$('actual').removeAttribute('src');return;}
    await window.TurtleRenderer.load();if(mine!==previewGeneration||disposed||document.hidden)return;
    draw();schedulePreview();
  }
  function scaleLayout(width,height){
    const sx=width/config.width,sy=height/config.height;
    storeScene();for(const scene of config.scenes)scaleWidgets(scene.widgets,sx,sy,width,height);
    config.width=width;config.height=height;bindScene();
  }
  function scaleWidgets(widgets,sx,sy,width,height){widgets.forEach(w=>{w.x=Math.min(width-1,Math.max(0,Math.round(w.x*sx)));w.y=Math.min(height-1,Math.max(0,Math.round(w.y*sy)));w.w=Math.max(1,Math.min(width-w.x,Math.round(w.w*sx)));w.h=Math.max(1,Math.min(height-w.y,Math.round(w.h*sy)));if(w.fontSize)w.fontSize=Math.max(1,Math.round(w.fontSize*sy));});}
  function settings(){
    for(const [id,key] of [['timezone','timezone'],['brightness','brightness'],['background','background'],['background-fit','backgroundFit'],['background-opacity','backgroundOpacity'],['animation-fps','animationFPS'],['return-delay','returnDelay']])$(id).value=config[key];
    imageOptions($('background-image'),config.backgroundImage);$('pause').checked=config.pauseDuringPlayback;$('weather-enabled').checked=config.weather.enabled;$('units').value=config.weather.units;
    $('latitude').value=config.weather.latitude??'';$('longitude').value=config.weather.longitude??'';$('location-label').value=config.weather.label;
    $('model').replaceChildren();for(const m of catalog.models){const o=element('option','',m.name+' · '+m.width+' × '+m.height+(m.panel?' · panels':''));o.value=m.name;$('model').append(o);}
    if(config.model&&!catalog.models.some(m=>m.name===config.model)){const o=element('option','',config.model+' (unavailable)');o.value=config.model;$('model').append(o);}
    $('model').value=config.model;updateDimensions();
    $('day-night').checked=config.dayNight.enabled;$('solar-settings').hidden=!config.dayNight.enabled;
    for(const period of ['day','night']){for(const [suffix,key] of [['start','Start'],['time','Time'],['offset','Offset']])$(period+'-'+suffix).value=config.dayNight[period+key];$(period+'-time-wrap').hidden=config.dayNight[period+'Start']!=='time';}
    sceneControls();solarStatus();
  }
  async function detect(){
    catalog=await api('discover');
    const warnings=catalog.warnings||[];
    if(!catalog.models.length)warnings.push('No overlay models found. In FPP Pixel Overlay Models, enable “Create Overlays Automatically From Outputs,” save, and restart FPP if requested.');
    $('detect-warning').textContent=warnings.join(' ');$('detect-warning').hidden=!warnings.length;
    if(!config.model&&catalog.models.length){const m=catalog.models.find(x=>x.panel)||catalog.models.find(x=>x.name==='LED Panels')||catalog.models[0];config.model=m.name;scaleLayout(m.width,m.height);changed();}
    else {const m=catalog.models.find(x=>x.name===config.model);if(m&&(m.width!==config.width||m.height!==config.height)){checkpoint();scaleLayout(m.width,m.height);changed();}}
    settings();sceneTabs();layers();properties();draw();
  }
  function newWidget(type,x=0,y=0){
    const sizes={clock:[76,36],date:[38,10],weekday:[60,9],weekdays:[19,62],temperature:[30,12],weather:[60,9],icon:[16,16],humidity:[25,10],wind:[32,10],countdown:[100,32],text:[70,10],line:[60,1],rectangle:[40,24],ticker:[config.width,9],tune:[100,40],image:[40,32],marquee:[config.width,config.height]};
    const size=sizes[type]||[30,10];return {id:'w_'+Date.now().toString(36)+'_'+Math.random().toString(36).slice(2,7),type,name:labels[type],x,y,w:Math.min(size[0],config.width-x),h:Math.min(size[1],config.height-y),font:['clock','countdown'].includes(type)?'seven':'pixel',fontSize:0,color:'#42a5ff',accent:'#ffcf4a',dimColor:'#17283d',background:'',align:'center',text:type==='text'?'YOUR TEXT':type==='ticker'?'WELCOME TO FINCH LANDING · TUNE TO 89.3 FM':'',style:'digital',hour24:false,seconds:false,format:type==='countdown'?'days':'MM/DD',target:'',doneText:'00:00:00',trigger:false,sequence:'',actionType:'sequence',busyPolicy:'skip',locked:false,weekdayMode:type==='weekdays'?'all':'current',weekdayFormat:type==='weekdays'?'short':'long',label:'TUNE TO',station:'89.3',band:'FM',tuneLayout:'stacked',source:'custom',leagues:['nfl'],teams:{nfl:[],nba:[],nhl:[]},speed:type==='marquee'?8:10,direction:'left',gap:24,image:'',fit:'contain',opacity:100,marqueeStyle:'chase',palette:['#ff3b4e','#ffe55c','#42a5ff'],bulbSize:2,bulbGap:1,thickness:1,countdownPreset:'custom',countdownStyle:'card',countdownDays:'calendar',countdownTitle:'COUNTDOWN',countdownIconMode:'event',countdownIcon:'',countdownLabelFont:'pixel',repeatYearly:false,fontRendering:'crisp',textSizing:type==='text'?'native':'fit',textDepth:0,depthColor:'#6b1820',depthDirection:'downright',textMotion:'none',motionPeriod:3,motionAmount:3,motionSpeed:10,motionGap:24,inTransition:'none',outTransition:'none',inSeconds:1,outSeconds:1,startDelay:0,displaySeconds:0,transitionEase:'smooth',textEffect:'none',outlineColor:'#000000',outlineSize:1,shadowColor:'#000000',shadowX:1,shadowY:1};
  }
  function addWidget(type,x=0,y=0){if(config.scenes.reduce((n,s)=>n+s.widgets.length,0)>=320){message('Use up to 320 widgets across all scenes.',true);return;}if(config.widgets.length>=40){message('A layout supports up to 40 widgets.',true);return;}if(['ticker','marquee'].includes(type)&&config.widgets.filter(w=>w.type==='ticker'||(w.type==='marquee'&&w.marqueeStyle!=='solid')).length>=4){message('Use up to four moving widgets per layout.',true);return;}checkpoint();const w=newWidget(type,x,y);config.widgets.push(w);selected=w.id;changed();layers();properties();bounds();}
  function palette(){for(const [kind,title] of Object.entries(labels)){const b=element('button','btn btn-outline-secondary',title);b.type='button';b.draggable=true;b.dataset.type=kind;b.addEventListener('click',()=>addWidget(kind));b.addEventListener('dragstart',e=>e.dataTransfer.setData('text/plain',kind));$('palette').append(b);}}
  function bounds(){
    const wrap=$('bounds'),ids=config.widgets.map(w=>w.id).join(',');
    if(wrap.dataset.ids!==ids){wrap.replaceChildren();config.widgets.forEach(w=>{const box=element('div','tc-widget'),handle=element('span','tc-handle');box.dataset.id=w.id;box.setAttribute('role','button');box.tabIndex=0;box.append(handle);box.addEventListener('pointerdown',pointerDown);box.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();select(w.id);}});wrap.append(box);});wrap.dataset.ids=ids;}
    for(const box of wrap.children){const w=config.widgets.find(a=>a.id===box.dataset.id),frame=['marquee','rectangle'].includes(w.type);box.className='tc-widget'+(selected===w.id?' selected':'')+(w.locked?' locked':'')+(frame?' tc-frame':'');if(frame&&!box.querySelector('.tc-edge'))for(const side of ['top','bottom','left','right'])box.append(element('span','tc-edge '+side));if(!frame)box.querySelectorAll('.tc-edge').forEach(e=>e.remove());box.style.left=100*w.x/config.width+'%';box.style.top=100*w.y/config.height+'%';box.style.width=100*w.w/config.width+'%';box.style.height=100*w.h/config.height+'%';box.title=w.name+' · '+w.w+' × '+w.h;box.setAttribute('aria-label',box.title);}
    wrap.classList.toggle('tc-grid',$('grid').checked);wrap.style.backgroundSize=(100/config.width)+'% '+(100/config.height)+'%';
  }
  function select(id){const changedWidget=selected!==id;selected=id;bounds();layers();properties();if(changedWidget)$('inspector').scrollTop=0;const row=$('layers').querySelector('[data-sort-id="'+id+'"]');if(row){const pane=$('layers').scrollHeight>$('layers').clientHeight+1?$('layers'):$('library'),r=row.getBoundingClientRect(),p=pane.getBoundingClientRect();if(r.bottom>p.bottom-8)pane.scrollTop+=r.bottom-p.bottom+8;else if(r.top<p.top+8)pane.scrollTop-=p.top+8-r.top;}}
  function pointerDown(e){
    if(e.button!==0)return;e.preventDefault();stopFollowing();const box=e.currentTarget;select(box.dataset.id);const w=current();if(!w||w.locked)return;
    checkpoint();const start={x:e.clientX,y:e.clientY,widget:clone(w)},resize=e.target.classList.contains('tc-handle'),rect=$('stage').getBoundingClientRect();
    box.setPointerCapture(e.pointerId);
    function move(ev){
      const dx=Math.round((ev.clientX-start.x)*config.width/rect.width),dy=Math.round((ev.clientY-start.y)*config.height/rect.height);
      if(resize){w.w=Math.max(1,Math.min(config.width-w.x,start.widget.w+dx));w.h=Math.max(1,Math.min(config.height-w.y,start.widget.h+dy));}
      else {w.x=Math.max(0,Math.min(config.width-w.w,start.widget.x+dx));w.y=Math.max(0,Math.min(config.height-w.h,start.widget.y+dy));}
      changed();bounds();for(const key of ['x','y','w','h']){const input=$('properties').querySelector('[data-prop="'+key+'"]');if(input)input.value=w[key];}
    }
    function end(){box.removeEventListener('pointermove',move);box.removeEventListener('pointerup',end);box.removeEventListener('pointercancel',end);layers();}
    box.addEventListener('pointermove',move);box.addEventListener('pointerup',end);box.addEventListener('pointercancel',end);
  }
  function layers(){
    $('layer-count').textContent=String(config.widgets.length);
    $('layers').replaceChildren();config.widgets.forEach(w=>{const row=element('div','tc-layer'),pick=element('button','btn tc-layer-select '+(w.id===selected?'btn-primary':'btn-outline-secondary'),w.name+(w.locked?' 🔒':'')),grip=element('button','btn tc-grip','⠿');row.dataset.sortId=w.id;grip.type='button';grip.setAttribute('aria-label','Reorder widget '+w.name);grip.addEventListener('pointerdown',stopFollowing);pick.type='button';pick.title=w.name;pick.setAttribute('aria-pressed',String(w.id===selected));pick.addEventListener('click',()=>{stopFollowing();select(w.id);});row.append(grip,pick);$('layers').append(row);
      window.TurtleSort(grip,row,$('layers'),'vertical',(id,before)=>{checkpoint();config.widgets=ordered(config.widgets,id,before);changed();layers();bounds();});
    });
  }
  function field(grid,w,key,title,type='text',options=null,wide=false){
    const label=element('label',wide?'tc-wide':''),input=element(options?'select':'input',options?'form-select':'form-control');label.append(document.createTextNode(title));
    if(options)for(const [value,name] of Object.entries(options)){const o=element('option','',name);o.value=value;input.append(o);}
    else input.type=type;
    if(key==='text')input.maxLength=w.type==='ticker'?6000:500;
    input.dataset.prop=key;input.value=w[key]??'';
    const limits={fontSize:[0,2048],x:[0,config.width-1],y:[0,config.height-1],w:[1,config.width],h:[1,config.height],speed:[1,40],gap:[4,256],opacity:[0,100],bulbSize:[1,16],bulbGap:[0,16],thickness:[1,8],outlineSize:[1,4],textDepth:[0,8],motionAmount:[1,8],motionPeriod:[.5,60],motionSpeed:[1,80],motionGap:[0,256],inSeconds:[0,120],outSeconds:[0,120],startDelay:[0,86400],displaySeconds:[0,86400],shadowX:[-8,8],shadowY:[-8,8]};
    if(type==='number'){input.min=(limits[key]||[1,2048])[0];input.max=(limits[key]||[1,2048])[1];input.step=['motionPeriod','inSeconds','outSeconds','startDelay','displaySeconds'].includes(key)?.1:1;}
    if(key==='target'&&w.target){try{const p=window.TurtleRenderer.parts(window.TurtleRenderer.targetMillis(w.target,tz()),tz());input.value=p.year+'-'+String(p.month).padStart(2,'0')+'-'+String(p.day).padStart(2,'0')+'T'+String(p.hour).padStart(2,'0')+':'+String(p.minute).padStart(2,'0')+':'+String(p.second).padStart(2,'0');}catch(_){}}
    if(key==='target')input.step=1;
    input.addEventListener('focus',checkpoint,{once:true});
    input.addEventListener('input',()=>{
      if(type==='number'){if(input.value===''||!Number.isFinite(input.valueAsNumber))return;w[key]=['motionPeriod','inSeconds','outSeconds','startDelay','displaySeconds'].includes(key)?input.valueAsNumber:Math.round(input.valueAsNumber);if(limits[key])w[key]=Math.max(limits[key][0],Math.min(limits[key][1],w[key]));
        w.x=Math.max(0,Math.min(config.width-1,w.x));w.y=Math.max(0,Math.min(config.height-1,w.y));w.w=Math.max(1,Math.min(config.width-w.x,w.w));w.h=Math.max(1,Math.min(config.height-w.y,w.h));
      }else w[key]=input.value;
      changed();bounds();if(key==='name')layers();
    });
    label.append(input);grid.append(label);return input;
  }
  function check(container,w,key,title,rebuild=false){const label=element('label','tc-check'),input=element('input','form-check-input');input.type='checkbox';input.dataset.prop=key;input.checked=!!w[key];input.addEventListener('change',()=>{checkpoint();w[key]=input.checked;changed();if(rebuild)properties();bounds();});label.append(input,document.createTextNode(title));container.append(label);return input;}
  function imageOptions(select,value){
    select.replaceChildren();const none=element('option','', 'None · use background color');none.value='';select.append(none);
    for(const im of live.images||[]){const o=element('option','',im.name+' · '+im.width+' × '+im.height+(im.animation?' · GIF · '+im.animation.frames+' frames':''));o.value=im.id;select.append(o);}
    if(value&&!(live.images||[]).some(im=>im.id===value)){const o=element('option','', 'Missing uploaded image');o.value=value;select.append(o);}select.value=value||'';
  }
  function imageLibrary(){
    const wrap=$('images');wrap.replaceChildren();
    for(const im of live.images||[]){
      const row=element('div','tc-asset');row.append(element('span','small',im.name+' · '+im.width+' × '+im.height+(im.animation?' · GIF · '+im.animation.frames+' frames':'')));
      for(const [title,fn] of [['Use as background',()=>{checkpoint();config.backgroundImage=im.id;changed();settings();}],['Add image widget',()=>{addWidget('image');current().image=im.id;changed();properties();}],['Delete image',async()=>{
        storeScene();if(config.scenes.some(s=>s.backgroundImage===im.id||s.widgets.some(w=>w.image===im.id)))throw new Error('Remove this image from every scene and save before deleting it.');
        live.images=await api('delete_image',{id:im.id});imageLibrary();settings();properties();
      }]]){const b=element('button','btn btn-sm btn-outline-secondary',title);b.type='button';b.addEventListener('click',()=>action(fn));row.append(b);}wrap.append(row);
    }
    if(!(live.images||[]).length)wrap.append(element('p','small text-body-secondary','No images uploaded yet.'));
  }
  function encodeBytes(bytes){let binary='';for(let i=0;i<bytes.length;i+=32768)binary+=String.fromCharCode(...bytes.subarray(i,i+32768));return btoa(binary);}
  async function uploadBytes(bytes,name,animation=null,rendering=$('gif-rendering').value){
    let token='';
    try{
      const upload=await api('begin_image',{size:bytes.length,name,width:config.width,height:config.height,animation,rendering});token=upload.token;
      for(let offset=0;offset<bytes.length;offset+=upload.chunkBytes){$('upload-status').textContent='Uploading '+Math.round(offset/bytes.length*100)+'%…';await api('image_part',{token,offset,data:encodeBytes(bytes.subarray(offset,offset+upload.chunkBytes))});}
      $('upload-status').textContent='Preparing animation for the panel…';let state=await api('finish_image',{token}),start=Date.now();
      while(state.state!=='done'){
        if(state.state==='error')throw new Error(state.error||'Could not prepare that animation.');
        if(disposed||Date.now()-start>120000)throw new Error('Image preparation timed out. Try a smaller GIF.');
        await new Promise(resolve=>setTimeout(resolve,600));state=await api('image_upload',{token});
      }return state.result;
    }catch(e){if(token)await api('cancel_image',{token}).catch(()=>{});throw e;}
  }
  async function uploadImage(){
    const input=$('upload'),file=input.files[0];if(!file)return;input.disabled=true;
    try{
      const gif=file.type==='image/gif'||/\.gif$/i.test(file.name);
      if(!gif&&!['image/png','image/jpeg','image/webp'].includes(file.type))throw new Error('Choose a PNG, JPEG, WebP or GIF image.');
      if(file.size>(gif?8:20)*1024*1024)throw new Error(gif?'Choose a GIF smaller than 8 MB.':'Choose an image smaller than 20 MB.');
      let im;
      if(gif)im=await uploadBytes(new Uint8Array(await file.arrayBuffer()),file.name);
      else{
        $('upload-status').textContent='Resizing in your browser…';
        const bitmap=await createImageBitmap(file);const factor=Math.min(1,1024/bitmap.width,1024/bitmap.height,Math.sqrt(65536/(bitmap.width*bitmap.height)));
        const c=document.createElement('canvas');c.width=Math.max(1,Math.floor(bitmap.width*factor));c.height=Math.max(1,Math.floor(bitmap.height*factor));c.getContext('2d').drawImage(bitmap,0,0,c.width,c.height);bitmap.close();
        const data=c.toDataURL('image/png').split(',')[1];if(data.length>470000)throw new Error('Image is still too large. Try a smaller or simpler image.');
        $('upload-status').textContent='Uploading '+c.width+' × '+c.height+'…';im=await api('upload_image',{data,name:file.name});
      }
      live.images=[...(live.images||[]).filter(i=>i.id!==im.id),im];if(current()?.type==='image'){checkpoint();current().image=im.id;changed();}
      imageLibrary();settings();properties();draw();schedulePreview();
      $('upload-status').textContent='Uploaded '+im.name+(im.animation?' · animated GIF · '+im.animation.frames+' prepared frames'+(im.trimmed?' · capped clip':''):'')+'. Choose it as a background or image widget.';
    }finally{input.value='';input.disabled=false;if(/^(Uploading|Resizing|Preparing)/.test($('upload-status').textContent))$('upload-status').textContent='';}
  }
  async function exportLayout(){
    storeScene();const exported=clone(config),ids=[...new Set(config.scenes.flatMap(s=>[s.backgroundImage,...s.widgets.map(w=>w.image||'')]).filter(Boolean))];
    exported.assets=[];for(const id of ids)exported.assets.push(await api('export_image',{id}));
    const url=URL.createObjectURL(new Blob([JSON.stringify(exported,null,2)+'\n'],{type:'application/json'})),a=element('a');a.href=url;a.download='Turtle_Clock_Layout.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  async function importLayout(){
    const input=$('import'),file=input.files[0];if(!file)return;
    try{
      if(file.size>32*1024*1024)throw new Error('Layout file is too large.');const raw=JSON.parse(await file.text()),assets=raw.assets||[];
      if(!Array.isArray(assets)||assets.length>24)throw new Error('Invalid image bundle.');delete raw.assets;
      const next=await api('validate',{config:raw}),map={};
      for(const im of assets){const uploaded=im.animation?await uploadBytes(Uint8Array.from(atob(im.data),ch=>ch.charCodeAt(0)),im.name,im.animation,im.rendering||'smooth'):await api('upload_image',{data:im.data,name:im.name});map[im.id]=uploaded.id;live.images=[...(live.images||[]).filter(i=>i.id!==uploaded.id),uploaded];}
      for(const scene of next.scenes){scene.backgroundImage=map[scene.backgroundImage]||scene.backgroundImage;scene.widgets.forEach(w=>{if(w.image)w.image=map[w.image]||w.image;});}
      checkpoint();useConfig(next);config.enabled=false;selected='';changed();settings();sceneTabs();imageLibrary();layers();properties();bounds();message('Scenes and images imported into the editor. Save to apply them.');
    }finally{input.value='';}
  }
  function sportsControls(w,wrap){
    const box=element('div','tc-sports');wrap.append(box);box.append(element('p','small text-body-secondary mt-2','Choose leagues, then pick teams. No team picks means all teams in that league.'));
    for(const league of ['nfl','nba','nhl']){
      const label=element('label','tc-check'),enable=element('input','form-check-input');enable.type='checkbox';enable.checked=w.leagues.includes(league);enable.dataset.league=league;label.append(enable,document.createTextNode(league.toUpperCase()));box.append(label);
      enable.addEventListener('change',()=>{checkpoint();if(enable.checked)w.leagues.push(league);else if(w.leagues.length>1)w.leagues=w.leagues.filter(k=>k!==league);else{enable.checked=true;return;}changed();properties();});
      if(!enable.checked)continue;
      const teams=teamCatalog[league];
      if(!teams){const load=element('button','btn btn-sm btn-outline-secondary','Load '+league.toUpperCase()+' teams');load.type='button';load.dataset.loadTeams=league;load.addEventListener('click',()=>action(async()=>{load.disabled=true;try{teamCatalog[league]=await api('teams',{league});if(current()?.id===w.id)properties();}finally{load.disabled=false;}}));box.append(load);}
      else{
        const all=element('button','btn btn-sm btn-outline-secondary','All '+league.toUpperCase()+' teams');all.type='button';all.addEventListener('click',()=>{checkpoint();w.teams[league]=[];changed();properties();});box.append(all);
        const list=element('div','tc-team-list');list.setAttribute('aria-label',league.toUpperCase()+' teams');box.append(list);
        for(const team of teams){const l=element('label','tc-check small'),input=element('input','form-check-input');input.type='checkbox';input.dataset.team=team.id;input.dataset.teamLeague=league;input.checked=(w.teams[league]||[]).includes(team.id);l.append(input,document.createTextNode(team.name));list.append(l);input.addEventListener('change',()=>{checkpoint();w.teams[league]=input.checked?[...(w.teams[league]||[]),team.id]:(w.teams[league]||[]).filter(id=>id!==team.id);changed();});}
      }
    }
    const refresh=element('button','btn btn-outline-secondary mt-2','Refresh ESPN scores');refresh.type='button';refresh.addEventListener('click',()=>action(async()=>{const result=await api('sports',{config});live.sports=result.scores;draw();message(result.requested?'ESPN refresh requested. Scores will appear shortly.':'Showing cached ESPN data; requests are limited to once every two minutes per league.');}));box.append(refresh);
  }
  function emojiHelp(wrap){wrap.append(element('p','small text-body-secondary mt-2','Emoji work here (Windows: Win + .), including ⛄ ☃️ 🎄 🌲 ❄️. They keep their own colors. A ticker height of 12 pixels or more shows more detail.'));}
  function properties(){
    const wrap=$('properties');wrap.replaceChildren();const w=current();if(!w){wrap.append(element('p','text-body-secondary','Select a widget from the preview or layer list.'));return;}
    const grid=element('div','tc-prop-grid');wrap.append(grid);field(grid,w,'name','Widget name','text',null,true);
    for(const [key,title] of [['x','X pixel'],['y','Y pixel'],['w','Width'],['h','Height']])field(grid,w,key,title,'number');
    const hasText=!['image','marquee','rectangle','line','icon'].includes(w.type)&&!(w.type==='clock'&&w.style==='analog');
    const allDays=['weekday','weekdays'].includes(w.type)&&w.weekdayMode==='all';
    if(hasText){
      field(grid,w,'font','Font style','text',fonts,true).addEventListener('change',properties);field(grid,w,'fontSize',w.type==='ticker'?'Text height (0 = fit; ticker max 512)':w.type==='countdown'?'Number height (0 = fit)':'Text height (0 = fit)','number',null,true);
      if(['sans','mono','serif','sansBold','sansItalic','sansBoldItalic','monoBold','serifBold','serifItalic'].includes(w.font))field(grid,w,'fontRendering','Font rendering','text',{crisp:'Crisp pixels',smooth:'Smooth edges'},true);
      field(grid,w,'textSizing','Text sizing','text',{fit:'Fit inside box',height:'Exact pixel height · clip overflow',native:'Native font size · clip overflow'},true);
      const fontNote=element('p','small text-body-secondary tc-wide','Exact pixel height keeps the chosen size even when the box is smaller. Native font size uses the bitmap’s real grid height; scalable fonts use the chosen height, or 12 pixels. Fit inside box can shrink long labels. Overflow is clipped. Tickers use the box height in Fit mode and keep their chosen size in Exact or Native mode. Crisp pixels remove gray edge pixels; very small crisp text uses a readable pixel grid.');fontNote.id='tc-font-sizing-help';grid.append(fontNote);
      field(grid,w,'align','Text alignment','text',{left:'Left',center:'Center',right:'Right'},true);
    }
    if(!['image','marquee'].includes(w.type))field(grid,w,'color',allDays?'Today’s weekday color':w.type==='countdown'?'Number / time color':w.type==='tune'?'Station / frequency color':w.type==='icon'?'Cloud / weather color':['line','rectangle'].includes(w.type)?'Border / line color':w.type==='clock'&&w.style==='analog'?'Clock hands color':'Text color','color');
    if(w.type==='icon')field(grid,w,'accent','Sun / moon / rain color','color');
    if(w.type==='tune')field(grid,w,'accent','TUNE TO label color','color');
    if(w.type==='countdown'&&w.countdownStyle!=='plain')field(grid,w,'accent','Title / caption color','color');
    if(allDays)field(grid,w,'dimColor','Other weekdays color','color');
    else if(w.type==='clock'&&w.style==='analog')field(grid,w,'dimColor','Dial / markers color','color');
    else if(w.type==='clock'&&w.style==='flip')field(grid,w,'dimColor','Flip card color','color');
    else if(['seven','sevenSolid'].includes(w.font)&&hasText&&!['weekday','weekdays','weather'].includes(w.type))field(grid,w,'dimColor','Unlit digit segments','color');
    if(hasText){
      field(grid,w,'textDepth','3D text depth (0 = flat)','number').addEventListener('change',properties);
      if(w.textDepth){field(grid,w,'depthColor','3D side color','color');field(grid,w,'depthDirection','3D direction','text',{downright:'Down / right',downleft:'Down / left',upright:'Up / right',upleft:'Up / left'},true);}
      field(grid,w,'textMotion','Text animation','text',{none:'None',scrollLeft:'Scroll left',scrollRight:'Scroll right',scrollUp:'Scroll up',scrollDown:'Scroll down',pop:'3D pop / grow',float:'Float',tilt:'Tilt / rock',flipHorizontal:'3D horizontal flip',flipVertical:'3D vertical flip',spin:'Spin / rotate'},true).addEventListener('change',properties);
      if(w.textMotion?.startsWith('scroll')){field(grid,w,'motionSpeed','Scroll speed (pixels / second)','number');field(grid,w,'motionGap','Scroll gap (pixels)','number');}
      else if(w.textMotion&&w.textMotion!=='none'){field(grid,w,'motionPeriod','Animation cycle (seconds)','number');if(['pop','float','tilt'].includes(w.textMotion))field(grid,w,'motionAmount','Animation amount','number');}
      grid.append(element('p','small text-body-secondary tc-wide','For a one-time 3D grow-and-hold entrance, choose In transition → 3D fly / grow below. Scrolling and rotation loop while this widget is displayed.'));
      const effect=field(grid,w,'textEffect','Text outline / shadow','text',{none:'None',outline:'Outline',shadow:'Shadow',both:'Outline + shadow'},true);effect.addEventListener('change',properties);
      if(['outline','both'].includes(w.textEffect)){field(grid,w,'outlineColor','Outline color','color');field(grid,w,'outlineSize','Outline width (pixels)','number');}
      if(['shadow','both'].includes(w.textEffect)){field(grid,w,'shadowColor','Shadow color','color');field(grid,w,'shadowX','Shadow X (pixels)','number');field(grid,w,'shadowY','Shadow Y (pixels)','number');}
      if(w.textEffect&&w.textEffect!=='none')wrap.append(element('p','small text-body-secondary','Depth, outline and shadow use space inside the widget. Exact and Native sizes stay fixed; overflow is clipped.'));
    }
    const transitions=element('details','tc-wide border rounded p-2 mt-2');transitions.open=window.TurtleEffects.configured(w);transitions.append(element('summary','fw-semibold','Widget transitions'));
    const transitionGrid=element('div','tc-prop-grid mt-2');transitions.append(transitionGrid);grid.append(transitions);
    for(const side of ['in','out']){
      field(transitionGrid,w,side+'Transition',side==='in'?'In transition':'Out transition','text',window.TurtleEffects.labels(side),true).addEventListener('change',()=>{replayPreview();properties();});
      if((w[side+'Transition']||'none')!=='none')field(transitionGrid,w,side+'Seconds',side==='in'?'In time (seconds)':'Out time (seconds)','number');
    }
    field(transitionGrid,w,'startDelay','Start delay (seconds)','number');field(transitionGrid,w,'displaySeconds','Display time (0 = until scene ends)','number');
    field(transitionGrid,w,'transitionEase','Transition pacing','text',{smooth:'Smooth',linear:'Linear'},true);
    transitionGrid.append(element('p','small text-body-secondary tc-wide','Applies only to this widget, including its background. None keeps weather and other widgets steady. Display time includes In and Out; 0 follows the scene. A held scene stays visible after its entrance unless Display time is set. Short scenes shorten overlapping transitions. Show playback interrupts immediately.'));
    const transparent=element('label','tc-check tc-wide'),transparentInput=element('input','form-check-input');transparentInput.type='checkbox';transparentInput.checked=!w.background;transparent.append(transparentInput,document.createTextNode('Transparent widget background'));grid.append(transparent);
    transparentInput.addEventListener('change',()=>{checkpoint();w.background=transparentInput.checked?'':'#000000';changed();properties();});
    if(w.background)field(grid,w,'background','Widget background','color');
    if(['weekday','weekdays'].includes(w.type)){
      field(grid,w,'weekdayMode','Weekday display','text',{current:'Today only',all:'All seven days'},true).addEventListener('change',properties);
      field(grid,w,'weekdayFormat','Weekday name','text',{long:'Full name · Friday',short:'Abbreviated · FRI'},true);
    }
    if(w.type==='tune'){
      field(grid,w,'label','Label','text',null,true);field(grid,w,'station','Station / frequency','text',null,true);field(grid,w,'band','Band / suffix','text',null,true);
      field(grid,w,'tuneLayout','Tune To layout','text',{stacked:'Label above station',inline:'One line'},true);
    }
    if(w.type==='image'){
      const choices=Object.fromEntries([['','Choose an image…'],...(live.images||[]).map(im=>[im.id,im.name+' · '+im.width+' × '+im.height+(im.animation?' · GIF · '+im.animation.frames+' frames':'')])]);
      field(grid,w,'image','Uploaded image','text',choices,true);field(grid,w,'fit','Image fit','text',{contain:'Fit inside',cover:'Fill / crop',stretch:'Stretch'},true);field(grid,w,'opacity','Image opacity (%)','number',null,true);
      const upload=element('button','btn btn-outline-secondary mt-2','Upload an image');upload.type='button';upload.addEventListener('click',()=>$('upload').click());wrap.append(upload);
    }
    if(w.type==='ticker'){
      const source=field(grid,w,'source','Ticker source','text',{custom:'Custom text / show information',espn:'ESPN scores'},true);source.addEventListener('change',properties);
      field(grid,w,'text',w.source==='espn'?'Custom message before scores (optional)':'Scrolling text / template','text',null,true);
      field(grid,w,'speed','Speed (pixels / second)','number');field(grid,w,'direction','Direction','text',{left:'Scroll left',right:'Scroll right'});field(grid,w,'gap','Gap between repeats (pixels)','number',null,true);emojiHelp(wrap);
      if(w.source==='espn')sportsControls(w,wrap);
    }
    if(w.type==='marquee'){
      field(grid,w,'marqueeStyle','Marquee style','text',{chase:'Chasing bulbs',blink:'Blinking bulbs',solid:'Solid multicolor frame'},true);
      field(grid,w,'speed','Steps / second','number');field(grid,w,'thickness','Border thickness','number');field(grid,w,'bulbSize','Bulb length','number');field(grid,w,'bulbGap','Space between bulbs','number');
      const colors=element('div','tc-wide');colors.append(element('span','', 'Marquee colors'));const row=element('div','tc-palette-colors');colors.append(row);grid.append(colors);
      w.palette.forEach((color,i)=>{const input=element('input','form-control form-control-color');input.type='color';input.value=color;input.setAttribute('aria-label','Marquee color '+(i+1));input.addEventListener('focus',checkpoint,{once:true});input.addEventListener('input',()=>{w.palette[i]=input.value;changed();});row.append(input);});
      for(const [title,fn,disabled] of [['Add color',()=>w.palette.push('#ffffff'),w.palette.length>=6],['Remove last color',()=>w.palette.pop(),w.palette.length<=1]]){const b=element('button','btn btn-sm btn-outline-secondary me-1',title);b.type='button';b.disabled=disabled;b.addEventListener('click',()=>{checkpoint();fn();changed();properties();});colors.append(b);}
    }
    if(w.type==='text'){field(grid,w,'text','Text / template','text',null,true);emojiHelp(wrap);}
    if(w.type==='clock'){field(grid,w,'style','Clock style','text',{digital:'Digital (chosen font)',flip:'Flip clock',analog:'Analog dial'},true).addEventListener('change',properties);if(w.style!=='analog')check(wrap,w,'hour24','24-hour clock');check(wrap,w,'seconds','Show seconds (one frame per second)');}
    if(w.type==='date')field(grid,w,'format','Date format','text',{'MM/DD':'12/25','DD/MM':'25/12','YYYY-MM-DD':'2026-12-25','MON DD':'DEC 25'},true);
    if(w.type==='countdown'){
      const oldPreset=w.countdownPreset||'custom';
      const presetChoice=field(grid,w,'countdownPreset','Holiday / event','text',{custom:'Custom date',christmas:'Christmas · December 25',newyear:'New Year · January 1',halloween:'Halloween · October 31'},true);
      presetChoice.addEventListener('change',()=>action(async()=>{
        if(presetChoice.value==='custom'){w.repeatYearly=false;changed();properties();return;}
        const preset=presetChoice.value;presetChoice.disabled=true;
        try{const values=await api('countdown_preset',{preset,timezone:config.timezone});if(!config.widgets.includes(w))return;Object.assign(w,values);if(w.trigger)w.repeatYearly=false;
          if(!w.locked){w.h=Math.min(config.height-w.y,Math.max(w.h,32));w.w=Math.min(config.width-w.x,Math.max(w.w,100));}
          changed();layers();properties();bounds();
        }catch(e){w.countdownPreset=oldPreset;properties();throw e;}finally{presetChoice.disabled=false;}
      }));
      const style=field(grid,w,'countdownStyle','Countdown appearance','text',{plain:'Classic timer',card:'Holiday card · icon, title and large number',badge:'Compact badge · icon and two lines'},true);style.addEventListener('change',properties);
      if(w.countdownStyle!=='plain'){
        field(grid,w,'countdownTitle','Event title','text',null,true);
        const mode=field(grid,w,'countdownIconMode','Icon','text',{event:'Holiday / event icon',month:'Current month’s icon',custom:'Custom emoji',none:'No icon'},true);mode.addEventListener('change',properties);
        if(w.countdownIconMode==='custom')field(grid,w,'countdownIcon','Icon / emoji (Windows: Win + .)','text',null,true);
        field(grid,w,'countdownLabelFont','Title / caption font','text',fonts,true);
        wrap.append(element('p','small text-body-secondary mt-2','Holiday cards work best around 100 × 32 pixels or larger. Compact badge fits a shorter box. Drag to resize everything together.'));
      }
      if(w.countdownPreset!=='custom'){
        if(w.trigger)w.repeatYearly=false;
        const repeat=check(wrap,w,'repeatYearly','Repeat every year (display only)',true);repeat.disabled=w.trigger;
      }
      if(w.repeatYearly&&!w.trigger){const stamp=window.TurtleRenderer.countdownTarget(w,now(),tz());wrap.append(element('p','small text-body-secondary','Automatic target: '+new Intl.DateTimeFormat('en-US',{timeZone:tz(),dateStyle:'medium',timeStyle:'short'}).format(stamp)+' · '+tz()));}
      if(!w.repeatYearly||w.trigger||w.countdownPreset==='custom')field(grid,w,'target','Target date/time · '+tz(),'datetime-local',null,true);
      const countdownFormat=field(grid,w,'format','Countdown value','text',{dhms:'Days + HH:MM:SS',hms:'Total HH:MM:SS',days:'Days only (card supplies the label)',compact:'Compact'},true);countdownFormat.addEventListener('change',properties);
      if(w.format==='days')field(grid,w,'countdownDays','Count days by','text',{calendar:'Calendar dates · Dec 12 to Dec 25 = 13',duration:'Complete 24-hour periods'},true);
      field(grid,w,'doneText','Text at zero','text',null,true);check(wrap,w,'trigger','Run a sequence / playlist at zero',true);
      if(w.trigger){
        wrap.append(element('p','small text-body-secondary mt-2','Playback uses the fixed target date and runs once. Yearly display rollover is disabled while the action is enabled.'));
        const g=element('div','tc-prop-grid');wrap.append(g);const kind=field(g,w,'actionType','Play','text',{sequence:'Sequence (.fseq)',playlist:'Playlist (music/video)'},true);kind.addEventListener('change',()=>{w.sequence='';properties();});
        const entries=Object.fromEntries([['','Choose…'],...(w.actionType==='playlist'?catalog.playlists:catalog.sequences).map(name=>[name,name])]);field(g,w,'sequence','Selection','text',entries,true);
        field(g,w,'busyPolicy','If FPP is busy','text',{skip:'Skip · preserve playback',replace:'Replace current playback'},true);
        wrap.append(element('p','small text-warning mt-2','Save to arm once. Keep the clock on. Changing the date or action arms a new event.'));
      }
    }
    check(wrap,w,'locked','Lock position and size');
    const buttons=element('div','tc-actions mt-3');
    for(const [title,fn] of [['Duplicate',()=>{if(config.widgets.length>=40)throw new Error('A layout supports up to 40 widgets.');if((w.type==='ticker'||(w.type==='marquee'&&w.marqueeStyle!=='solid'))&&config.widgets.filter(a=>a.type==='ticker'||(a.type==='marquee'&&a.marqueeStyle!=='solid')).length>=4)throw new Error('Use up to four moving widgets per layout.');checkpoint();const copy=clone(w);copy.id=newWidget(w.type).id;copy.name+=' copy';copy.x=Math.min(config.width-copy.w,copy.x+2);copy.y=Math.min(config.height-copy.h,copy.y+2);copy.trigger=false;config.widgets.push(copy);selected=copy.id;}],['Delete',()=>{checkpoint();config.widgets=config.widgets.filter(a=>a.id!==w.id);selected='';}]]){const b=element('button','btn btn-outline-secondary',title);b.type='button';b.addEventListener('click',()=>action(()=>{fn();changed();layers();properties();bounds();}));buttons.append(b);}wrap.append(buttons);
  }
  async function preset(kind){
    const holiday={countdown:'christmas','countdown-newyear':'newyear','countdown-halloween':'halloween'}[kind];
    const holidayValues=holiday?await api('countdown_preset',{preset:holiday,timezone:config.timezone}):null;
    checkpoint();const width=config.width,height=config.height;config.width=128;config.height=64;config.widgets=[];
    function put(type,x,y,w,h,extra={}){const a={...newWidget(type,x,y),x,y,w,h,...extra};config.widgets.push(a);}
    if(kind==='bank'){
      put('weekdays',1,1,19,62);put('clock',21,7,76,43,{font:'seven'});put('temperature',99,2,28,12);put('icon',104,16,18,15);put('line',99,33,28,1);put('date',99,37,28,12);put('text',23,54,73,8,{text:'FINCH LANDING'});
    }else if(kind==='modern'){
      put('text',2,1,124,8,{text:'{weekday}',color:'#ffcf4a'});put('clock',4,14,87,32,{font:'pixel'});put('icon',101,12,20,20);put('temperature',94,37,32,12);put('date',3,53,83,8,{format:'MON DD'});put('humidity',96,54,29,8);
    }else if(kind==='flip'){
      put('clock',3,3,122,43,{style:'flip',font:'mono',color:'#ffffff',dimColor:'#173149'});put('text',4,53,85,8,{text:'{weekday} {ampm}'});put('temperature',93,52,32,9);
    }else if(kind==='analog'){
      put('clock',1,1,62,62,{style:'analog',seconds:true,color:'#ffffff'});put('weekday',67,5,58,9);put('date',66,21,60,10,{format:'MON DD'});put('icon',71,39,19,19);put('temperature',91,40,35,15);
    }else if(holiday){
      put('countdown',2,2,124,47,holidayValues);put('clock',4,53,52,9,{font:'pixel'});put('date',72,53,52,9,{format:'MON DD'});
    }
    scaleWidgets(config.widgets,width/128,height/64,width,height);config.width=width;config.height=height;selected=config.widgets[0]?.id||'';changed();layers();properties();bounds();
  }
  function updateLive(data){
    live=data;offset=data.serverTime*1000-Date.now();animationOffset=(data.animationTime||0)-performance.now()/1000;systemZone=data.systemTimezone||'UTC';
    $('events').replaceChildren();const events=Object.entries(data.events||{});
    if(!events.length)$('events').append(element('p','small text-body-secondary','No sequence triggers are armed.'));
    for(const [id,event] of events){const scene=config.scenes.find(s=>s.widgets.some(w=>w.id===id)),w=scene?.widgets.find(w=>w.id===id);$('events').append(element('div','tc-event',(scene?scene.name+' / ':'')+(w?.name||id)+' · '+event.state+(scene&&!scene.enabled?' (scene disabled)':'')+' · '+event.message));}
    const s=data.status;message((dirty?'Unsaved changes. ':'')+(s.error||s.message)+(s.weatherError?' '+s.weatherError:'')+(s.sportsError?' '+s.sportsError:''),s.state==='error');
    sceneStatus();solarStatus();
  }
  async function save(){storeScene();const result=await api('save',{config});useConfig(result.config);dirty=false;$('unsaved').hidden=true;updateLive(result);settings();sceneTabs();imageLibrary();properties();draw();return result;}
  async function poll(){
    clearTimeout(pollTimer);if(disposed||document.hidden||pollBusy)return;pollBusy=true;
    try{const data=await api('live');if(config)config.enabled=data.config.enabled;updateLive(data);imageLibrary();draw();}catch(e){message(e.message,true);}finally{pollBusy=false;if(!disposed&&!document.hidden)pollTimer=setTimeout(poll,8000);}
  }
  function wire(){
    $('add-widgets').addEventListener('toggle',()=>{localStorage.setItem('tc-add-widgets-open',String($('add-widgets').open));workspace?.refresh();});
    $('save').addEventListener('click',()=>action(save));$('start').addEventListener('click',()=>action(async()=>{await save();const data=await api('start');config.enabled=true;updateLive(data);clearTimeout(pollTimer);pollTimer=setTimeout(poll,1200);}));
    $('stop').addEventListener('click',()=>action(async()=>{const data=await api('stop');config.enabled=false;updateLive(data);}));
    $('add-scene').addEventListener('click',()=>action(()=>addScene()));$('duplicate-scene').addEventListener('click',()=>action(()=>addScene(true)));$('delete-scene').addEventListener('click',deleteScene);
    for(const key of ['name','duration','enabled','day','night']){$('scene-'+key).addEventListener('focus',checkpoint);$('scene-'+key).addEventListener('input',()=>{const scene=sceneCurrent();let value=['enabled','day','night'].includes(key)?$('scene-'+key).checked:key==='duration'?Number($('scene-'+key).value):$('scene-'+key).value;if(key==='duration'&&(!Number.isFinite(value)||$('scene-'+key).value===''))return;if(key==='duration')value=Math.max(1,Math.min(86400,Math.round(value)));scene[key]=value;changed();if(key==='name'||key==='enabled')sceneTabs();});}
    for(const [id,mode] of [['play-scene','play_scene'],['play-scenes','play_scenes']])$(id).addEventListener('click',()=>action(async()=>{await save();const data=await api(mode,mode==='play_scene'?{id:config.selectedScene}:{});useConfig(data.config);$('follow-scenes').checked=true;updateLive(data);draw();clearTimeout(pollTimer);pollTimer=setTimeout(poll,1200);}));
    $('follow-scenes').addEventListener('change',()=>{if(dirty&&$('follow-scenes').checked){$('follow-scenes').checked=false;message('Save your edits before following scene playback.');}draw();});
    $('day-night').addEventListener('focus',checkpoint);$('day-night').addEventListener('change',()=>{config.dayNight.enabled=$('day-night').checked;changed();settings();});
    for(const period of ['day','night'])for(const [suffix,key] of [['start','Start'],['time','Time'],['offset','Offset']]){const input=$(period+'-'+suffix);input.addEventListener('focus',checkpoint);input.addEventListener('input',()=>{config.dayNight[period+key]=suffix==='offset'?Number(input.value):input.value;changed();if(suffix==='start')$(period+'-time-wrap').hidden=input.value!=='time';});}
    $('refresh-solar').addEventListener('click',()=>action(async()=>{await save();updateLive(await api('solar'));message('FPP solar time refresh requested. Times will appear shortly.');clearTimeout(pollTimer);pollTimer=setTimeout(poll,1200);}));
    $('detect').addEventListener('click',()=>action(detect));$('show-preview').addEventListener('change',()=>action(previewToggle));$('grid').addEventListener('change',bounds);$('sample').addEventListener('change',draw);
    $('model').addEventListener('change',()=>{checkpoint();const m=catalog.models.find(x=>x.name===$('model').value);if(m){config.model=m.name;scaleLayout(m.width,m.height);changed();properties();bounds();}});
    for(const [id,key,checkbox] of [['timezone','timezone'],['brightness','brightness'],['background','background'],['pause','pauseDuringPlayback',true],['background-image','backgroundImage'],['background-fit','backgroundFit'],['background-opacity','backgroundOpacity'],['animation-fps','animationFPS'],['return-delay','returnDelay']]){
      $(id).addEventListener('focus',checkpoint);$(id).addEventListener('input',()=>{config[key]=checkbox?$(id).checked:['brightness','background-opacity','animation-fps','return-delay'].includes(id)?Number($(id).value):$(id).value;changed();if(id==='timezone')properties();});
    }
    for(const [id,key] of [['weather-enabled','enabled'],['units','units'],['latitude','latitude'],['longitude','longitude'],['location-label','label']]){
      $(id).addEventListener('focus',checkpoint);$(id).addEventListener('input',()=>{config.weather[key]=id==='weather-enabled'?$(id).checked:['latitude','longitude'].includes(id)?($(id).value===''?null:Number($(id).value)):$(id).value;changed();});
    }
    $('search').addEventListener('click',()=>action(async()=>{const results=await api('search',{query:$('city').value});$('locations').replaceChildren();if(!results.length)$('locations').textContent='No matches. Try a nearby city or enter coordinates.';for(const place of results){const b=element('button','btn btn-outline-secondary m-1',place.label);b.type='button';b.addEventListener('click',()=>{checkpoint();Object.assign(config.weather,place);changed();settings();$('locations').replaceChildren();});$('locations').append(b);}}));
    $('refresh-weather').addEventListener('click',()=>action(async()=>{await save();await api('weather');message('Weather refresh requested for the saved location.');}));
    $('apply-preset').addEventListener('click',()=>action(()=>preset($('preset').value)));
    $('undo').addEventListener('click',()=>{if(!undo.length)return;storeScene();redo.push(clone(config));useConfig(undo.pop());selected='';changed();settings();sceneTabs();layers();properties();bounds();historyButtons();});
    $('redo').addEventListener('click',()=>{if(!redo.length)return;storeScene();undo.push(clone(config));useConfig(redo.pop());selected='';changed();settings();sceneTabs();layers();properties();bounds();historyButtons();});
    $('replay-preview').addEventListener('click',replayPreview);$('preview-time').addEventListener('input',()=>{stopFollowing();previewHold=+$('preview-time').value;draw();});
    $('output-preview').addEventListener('click',()=>action(async()=>{if(!$('show-preview').checked)return;const generation=previewGeneration;const timing=previewTiming();const r=await api('preview',{config,sceneTime:timing.elapsed,finite:timing.duration!=null});if(!$('show-preview').checked||generation!==previewGeneration)return;$('actual').src='data:image/png;base64,'+r.png;$('actual-wrap').hidden=false;$('actual-wrap').scrollIntoView({block:'start'});}));
    $('actual-close').addEventListener('click',()=>{$('actual-wrap').hidden=true;$('actual').removeAttribute('src');$('workspace').scrollIntoView({block:'start'});});
    $('export').addEventListener('click',()=>action(exportLayout));
    $('import').addEventListener('change',()=>action(importLayout));
    $('upload').addEventListener('change',()=>action(uploadImage));
    $('stage').addEventListener('dragover',e=>e.preventDefault());$('stage').addEventListener('drop',e=>{e.preventDefault();const type=e.dataTransfer.getData('text/plain');if(!labels[type])return;const r=$('stage').getBoundingClientRect();addWidget(type,Math.max(0,Math.min(config.width-1,Math.floor((e.clientX-r.left)*config.width/r.width))),Math.max(0,Math.min(config.height-1,Math.floor((e.clientY-r.top)*config.height/r.height))));});
    $('stage').addEventListener('pointerdown',e=>{if(!e.altKey)return;const r=$('stage').getBoundingClientRect(),x=(e.clientX-r.left)*config.width/r.width,y=(e.clientY-r.top)*config.height/r.height,hits=config.widgets.filter(w=>x>=w.x&&x<w.x+w.w&&y>=w.y&&y<w.y+w.h).reverse();if(!hits.length)return;e.preventDefault();e.stopPropagation();stopFollowing();const i=hits.findIndex(w=>w.id===selected);select(hits[(i+1)%hits.length].id);},true);
    document.addEventListener('keydown',e=>{if(['INPUT','SELECT','TEXTAREA'].includes(document.activeElement.tagName))return;const w=current();if(!w||w.locked||!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))return;e.preventDefault();checkpoint();const n=e.shiftKey?10:1;w.x=Math.max(0,Math.min(config.width-w.w,w.x+(e.key==='ArrowRight'?n:e.key==='ArrowLeft'?-n:0)));w.y=Math.max(0,Math.min(config.height-w.h,w.y+(e.key==='ArrowDown'?n:e.key==='ArrowUp'?-n:0)));changed();properties();bounds();});
    window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue='';}});
    document.addEventListener('visibilitychange',()=>{clearTimeout(pollTimer);clearInterval(timer);timer=null;if(!document.hidden){action(previewToggle);poll();}});
    window.addEventListener('pagehide',()=>{workspace?.destroy();workspace=null;disposed=true;previewGeneration++;clearInterval(timer);clearTimeout(pollTimer);});
    window.addEventListener('pageshow',e=>{if(e.persisted){disposed=false;workspace=window.TurtleWorkspace(document.getElementById('turtle-clock'));action(previewToggle);poll();}});
  }
  async function init(){
    $('add-widgets').open=localStorage.getItem('tc-add-widgets-open')==='true';workspace=window.TurtleWorkspace(document.getElementById('turtle-clock'));
    $('show-preview').checked=localStorage.getItem('tc-show-preview')!=='false';
    try{const initial=await api('get');useConfig(initial.config);updateLive(initial);palette();wire();settings();sceneTabs();imageLibrary();layers();properties();await previewToggle();await detect();pollTimer=setTimeout(poll,8000);}
    catch(e){message(e.message,true);for(const id of ['save','start','stop'])$(id).disabled=true;}
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
