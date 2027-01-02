(() => {
  'use strict';
  const API='plugin.php?plugin=clock-plugin-fpp&page=clock-api.php&nopage=1';
  const $=id=>document.getElementById('tc-'+id),clone=v=>JSON.parse(JSON.stringify(v));
  const sceneFields=['widgets','brightness','background','backgroundImage','backgroundFit','backgroundOpacity'];
  const labels={clock:'Clock / time',date:'Date',weekday:'Day of week',weekdays:'Weekday strip',temperature:'Temperature',weather:'Weather text',icon:'Weather icon',humidity:'Humidity',wind:'Wind speed',countdown:'Countdown',text:'Custom text',line:'Divider',rectangle:'Border',ticker:'Scrolling ticker',tune:'Tune To station',image:'Image',video:'Video / stream',marquee:'Marquee border',scoreboard:'Sports scoreboard',shape:'Shape',birthday:'Birthday'};
  const fonts={sansBold:'Sans serif · Bold',sansItalic:'Sans serif · Italic',sansBoldItalic:'Sans serif · Bold italic',monoBold:'Monospace · Bold',serifBold:'Serif · Bold',serifItalic:'Serif · Italic',pixel7x10bold:'Pixel bold 7 × 10',pixel12x15bold:'Pixel bold 12 × 15',pixel:'Pixel 5 × 7',compact:'Compact 3 × 5',bold:'Bold pixel 7 × 9',dots:'Dot matrix',seven:'Seven segment · beveled',sevenSolid:'Seven segment · joined',sans:'Sans serif',mono:'Monospace',serif:'Serif',pixel8x8:'Pixel 8 × 8',pixel8x12:'Pixel 8 × 12',pixel8x16:'Pixel narrow 8 × 16',pixel10x16:'Pixel 10 × 16',pixel12x20:'Pixel 12 × 20',pixel16x24:'Pixel 16 × 24',pixel16x24bold:'Pixel bold 16 × 24',pixel24x32:'Pixel 24 × 32',pixel24x32bold:'Pixel bold 24 × 32'};
  let fontCatalog=[],birthdayMonth=null,fontsPending=null;const textSectionChoice=new Map(),propertyPanels=new Map();
  let previewInView=false,previewObserver=null,comparison=null;
  let designer=null,draft=false,timeline=null,workspace=null,viewportTools=null,outputMonitor=null,liveScenesBusy=false,leagueSearchRunning=false;const leagueSearches=new Set();
  let config,selected='',catalog={models:[],sequences:[],playlists:[]},live={},offset=0,systemZone='UTC',dirty=false,undo=[],redo=[],timer=null,pollTimer=null,disposed=false,pollBusy=false,previewGeneration=0,fontKey='',imageKey='',emojiKey='',timerRate=0,animationOffset=0,teamCatalog={};
  function element(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;}
  let importNoticeUntil=0;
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
  function bindScene(){extraLayers.clear();const scene=sceneCurrent();if(scene)for(const key of sceneFields)config[key]=scene[key];}
  function useConfig(next){
    const previous=config?.selectedScene,part=selectedPart(current());
    config=next;bindScene();comparison?.edited();
    const w=current();
    if(!w)selected='';
    if(part&&w&&w.type===focusPart.widget.type&&previous===config.selectedScene)focusPart.widget=w;
    else focusPart=null;
  }
  function changed(){stopFollowing();storeScene();comparison?.edited();timeline?.refresh();dirty=true;$('unsaved').hidden=false;updateDimensions();schedulePreview();draw();}
  function checkpoint(){if(!config)return;stopFollowing();storeScene();undo.push(clone(config));if(undo.length>40)undo.shift();redo=[];historyButtons();}
  function historyButtons(){$('undo').disabled=!undo.length;$('redo').disabled=!redo.length;}
  let previewStart=performance.now()/1000,previewHold=null;
  function previewTiming(){
    const playing=$('follow-scenes').checked&&!dirty?playingScene():null;
    if(playing){const elapsed=playing.elapsed??(playing.remaining!=null?playing.duration-playing.remaining:0);return {elapsed,duration:playing.remaining!=null?playing.duration:null};}
    const duration=sceneCurrent()?.duration||15,age=performance.now()/1000-previewStart;
    // A short scene should still show the entire sample once. It never changes playback.
    if(comparison?.playing())return {elapsed:previewHold??Math.min(age,comparison.playOffset()+comparison.playDuration()+1),duration:null};
    return {elapsed:previewHold??(age%duration),duration};
  }
  function replayPreview(){comparison?.cancel(true);stopFollowing();previewHold=null;previewStart=performance.now()/1000-(comparison?.playOffset()||0);draw();}
  function now(){return Date.now()+offset;}
  function tz(){return config.timezone==='system'?systemZone:config.timezone;}
  function updateDimensions(){viewportTools?.update();workspace?.refresh();$('dimensions').textContent=config.width+' × '+config.height+' pixels';$('brightness-value').textContent=config.brightness+'%';}
  function current(){return config?.widgets.find(w=>w.id===selected);}
  function ordered(items,id,before){const item=items.find(a=>a.id===id);if(!item||before===id)return items;const next=items.filter(a=>a!==item),at=before?next.findIndex(a=>a.id===before):next.length;next.splice(at<0?next.length:at,0,item);return next;}
  function setupSceneBrowser(){
    const dialog=$('scene-browser'),search=$('scene-search'),filter=$('scene-filter'),out=$('scene-results');
    let offset=0;
    function show(){
      const q=search.value.trim().toLowerCase(),mode=filter.value;
      const items=config.scenes.filter(s=>s.name.toLowerCase().includes(q)&&
        (mode==='all'||mode==='personal'&&!s.autoGame||mode==='game'&&s.autoGame||mode==='on'&&s.enabled||mode==='off'&&!s.enabled));
      out.replaceChildren();
      const end=Math.min(items.length,offset+6);
      $('scenes-back').disabled=offset===0;$('scenes-next').disabled=end===items.length;
      $('scenes-count').textContent=end?(offset+1)+'–'+end+' of '+items.length:'No matching scenes';
      for(const s of items.slice(offset,end)){
        const card=element('button','btn btn-outline-secondary'),sample=element('canvas');
        card.type='button';sample.hidden=true;
        card.append(sample,element('strong','d-block',s.name),
          element('small','d-block',(s.enabled?s.duration+' s':'Disabled')+(s.autoGame?' · Auto':'')+(s.id===config.selectedScene?' · Editing':'')));
        card.onclick=()=>{dialog.close();selectScene(s.id);};
        out.append(card);
        if(!previewPaused()&&$('show-preview').checked)void visualSample(s,sample).catch(()=>{sample.hidden=true;});
      }
    }
    $('browse-scenes').onclick=()=>{storeScene();offset=0;search.value='';filter.value='all';dialog.showModal();show();search.focus();};
    $('close-scenes').onclick=()=>dialog.close();dialog.onclose=()=>out.replaceChildren();
    search.oninput=filter.onchange=()=>{offset=0;show();};
    $('scenes-back').onclick=()=>{offset-=6;show();};$('scenes-next').onclick=()=>{offset+=6;show();};
  }
  function sceneTabs(){
    const list=$('scene-tabs');list.replaceChildren();
    for(const scene of config.scenes){
      const row=element('div','tc-scene-tab'+(scene.id===config.selectedScene?' active':'')+(!scene.enabled?' disabled':''));row.dataset.sortId=scene.id;
      const grip=element('button','btn tc-grip','⠿');grip.type='button';grip.setAttribute('aria-label','Reorder scene '+scene.name);grip.addEventListener('pointerdown',stopFollowing);
      const pick=element('button','btn tc-scene-pick',scene.name);pick.type='button';pick.dataset.scene=scene.id;pick.setAttribute('role','tab');pick.setAttribute('aria-selected',String(scene.id===config.selectedScene));pick.title=scene.name+' · '+scene.duration+' seconds';pick.addEventListener('click',()=>selectScene(scene.id));
      pick.title+=' · F2 to rename';
      pick.addEventListener('keydown',e=>{if(e.key==='F2'){e.preventDefault();selectScene(scene.id);$('scene-name').focus();$('scene-name').select();return;}if(!['ArrowLeft','ArrowRight'].includes(e.key))return;e.preventDefault();e.stopPropagation();const i=config.scenes.indexOf(scene),next=config.scenes[(i+(e.key==='ArrowRight'?1:config.scenes.length-1))%config.scenes.length];selectScene(next.id);$('scene-tabs').querySelector('[data-scene="'+next.id+'"]').focus();});
      row.append(grip,pick);list.append(row);window.TurtleSort(grip,row,list,'tabs',(id,before)=>{checkpoint();config.scenes=ordered(config.scenes,id,before);changed();sceneTabs();});
    }
    $('add-scene').disabled=config.scenes.length>=80;$('duplicate-scene').disabled=$('add-scene').disabled;$('delete-scene').disabled=config.scenes.length<=1;
    sceneStatus();
  }
  function sceneControls(){const scene=sceneCurrent();if(!scene)return;$('scene-availability').value=scene.availability||'always';$('scene-keep').checked=!scene.autoGame;$('scene-keep').disabled=!scene.autoGame;for(const key of ['name','duration'])$('scene-'+key).value=scene[key];for(const key of ['enabled','day','night','birthdayOnly'])$('scene-'+key).checked=scene[key];}
  function selectScene(id,following=false,redraw=true){
    if(!config.scenes.some(s=>s.id===id))return;comparison?.reset();if(!following)stopFollowing();storeScene();cells.clear();focusPart=null;config.selectedScene=id;bindScene();selected='';fontKey=imageKey=emojiKey='';if(!following){previewStart=performance.now()/1000;previewHold=null;}
    settings();sceneTabs();layers();properties();bounds();schedulePreview();if(redraw)draw();
  }
  function addScene(duplicate=false){
    if(config.scenes.length>=80)throw new Error('Use up to 80 total scenes.');
    if(duplicate&&config.scenes.reduce((n,s)=>n+s.widgets.length,0)+config.widgets.length>320)throw new Error('Use up to 320 widgets across all scenes.');checkpoint();
    const scene=duplicate?clone(sceneCurrent()):{name:'Scene '+(config.scenes.length+1),enabled:true,duration:15,day:true,night:true,widgets:[],brightness:config.brightness,background:'#000000',backgroundImage:'',backgroundFit:'cover',backgroundOpacity:100};
    scene.id='scene_'+Date.now().toString(36)+'_'+Math.random().toString(36).slice(2,6);
    if(duplicate){delete scene.autoGame;scene.name+=' copy';scene.widgets.forEach(w=>{w.id=newWidget(w.type).id;w.trigger=false;w.scoreboardActions=false;});}
    config.scenes.splice(config.scenes.indexOf(sceneCurrent())+1,0,scene);selectScene(scene.id);changed();
    if(duplicate)message('Scene duplicated. Playback actions in the copy are off until you enable them.');
  }
  function deleteScene(){if(config.scenes.length<=1)return;checkpoint();const id=config.selectedScene,index=config.scenes.findIndex(s=>s.id===id),auto=config.scenes[index].autoGame;if(auto){config.liveScenes.ignored=[...new Set([...config.liveScenes.ignored,auto.league+':'+auto.id])].slice(-128);}config.scenes.splice(index,1);if(config.singleScene===id)config.singleScene=config.scenes[0].id;config.selectedScene=config.scenes[Math.min(index,config.scenes.length-1)].id;bindScene();selected='';changed();settings();sceneTabs();layers();properties();bounds();}
  function playingScene(){
    const scene=live.scene;if(!scene?.id)return null;const pool=scene.pool||[];let id=scene.id,remaining=scene.remaining;
    if(scene.mode==='cycle'&&remaining!=null&&live.status?.state==='running'&&pool.length){let elapsed=Math.max(0,now()/1000-live.serverTime);if(elapsed>=remaining){elapsed-=remaining;const total=pool.reduce((n,s)=>n+s.duration,0);elapsed%=total;let i=pool.findIndex(s=>s.id===id);do{i=(i+1)%pool.length;remaining=pool[i].duration;if(elapsed<remaining){id=pool[i].id;remaining-=elapsed;break;}elapsed-=remaining;}while(true);}else remaining-=elapsed;}
    const current=config.scenes.find(s=>s.id===id);const elapsed=scene.id===id?(scene.elapsed||0)+(live.status?.state==='running'?Math.max(0,now()/1000-live.serverTime):0):(current?.duration||scene.duration)-remaining;return {...scene,id,remaining,elapsed,name:current?.name||scene.name,duration:current?.duration||scene.duration};
  }
  function liveSceneSettings(){
    $('live-scenes-enabled').checked=config.liveScenes.enabled;$('live-scenes-duration').value=config.liveScenes.duration;
    $('create-live-scenes').disabled=liveScenesBusy||!config.liveScenes.leagues.length;
    const list=$('live-scenes-leagues');list.replaceChildren();for(const [key,title] of Object.entries(leagueNames)){const label=element('label','tc-check'),input=element('input','form-check-input');input.type='checkbox';input.checked=config.liveScenes.leagues.includes(key);input.dataset.liveSceneLeague=key;label.append(input,document.createTextNode(title));list.append(label);input.addEventListener('change',()=>{const checked=input.checked;checkpoint();config.liveScenes.leagues=checked?[...config.liveScenes.leagues,key]:config.liveScenes.leagues.filter(k=>k!==key);if(!checked)leagueSearches.delete(key);changed();const removed=mergeLiveScenes(live);$('create-live-scenes').disabled=liveScenesBusy||!config.liveScenes.leagues.length;draw();if(checked){leagueSearches.add(key);void action(searchCheckedLeagues);}else message((removed?'Removed '+removed+' automatic game scene(s). ':'')+'Save to apply league choices to the panels. User-created and permanently kept scenes remain.');});}
  }
  function waitingScene(){return {id:'scene_live_waiting',name:'Clock · waiting for games',enabled:true,duration:15,day:true,night:true,widgets:[{...newWidget('clock'),id:'waiting_clock',w:config.width,h:config.height,font:'sevenSolid',color:'#ffffff'}],brightness:config.brightness,background:'#000000',backgroundImage:'',backgroundFit:'cover',backgroundOpacity:100};}
  function mergeLiveScenes(data){
    if(!config)return 0;storeScene();let added=0,removed=0,held=false;const ignored=new Set(config.liveScenes.ignored),leagues=new Set(config.liveScenes.leagues),at=data.serverTime||Date.now()/1000,finals=data.gameFinalTimes||{};
    config.scenes=config.scenes.filter(scene=>{if(!scene.autoGame)return true;const board=scene.widgets[0],managed=scene.widgets.length===1&&board.type==='scoreboard'&&board.scoreboardLeague===scene.autoGame.league&&board.scoreboardGame===scene.autoGame.id;if(!managed)return true;if(!leagues.has(scene.autoGame.league)){removed++;return false;}const key=scene.autoGame.league+':'+scene.autoGame.id,final=finals[key]||scene.autoGame.finalAt,delay=Math.max(0,...scene.widgets.map(w=>w.scoreboardStreaming?w.scoreboardDelay||0:0));if(final)scene.autoGame.finalAt=final;if(!data.liveScenes?.withdrawn?.includes(key)&&(!final||at<final+delay+86400))return true;if(dirty&&scene.id===config.selectedScene){held=true;return true;}removed++;return false;});
    if(!config.scenes.length){config.scenes.push(data.fallbackScene||waitingScene());added++;}
    for(const scene of data.autoScenes||[]){const key=scene.autoGame.league+':'+scene.autoGame.id;if(!leagues.has(scene.autoGame.league)||config.scenes.some(s=>s.id===scene.id)||ignored.has(key)||config.scenes.length>=80)continue;config.scenes.push(scene);added++;}
    if(!config.scenes.some(s=>s.id===config.selectedScene)){config.selectedScene=(config.scenes.find(s=>s.enabled)||config.scenes[0]).id;bindScene();selected='';settings();layers();properties();bounds();}
    if(!config.scenes.some(s=>s.id===config.singleScene))config.singleScene=config.selectedScene;
    if(added||removed)sceneTabs();
    const report=data.liveScenes||{},next=Object.entries(data.sportsPolling?.leagues||{}).filter(([key])=>config.liveScenes.leagues.includes(key)).map(([,value])=>value).filter(t=>t>at),last=config.liveScenes.leagues.map(k=>data.sportsUpdated?.[k]||0).filter(Boolean),format=t=>new Date(t*1000).toLocaleTimeString([], {hour:'numeric',minute:'2-digit'});
    $('live-scenes-status').textContent=(report.error||'')+(report.added?.length?' Added '+report.added.length+' game scene(s).':'')+(report.removed?.length?' Removed '+report.removed.length+' automatic game scene(s).':'')+(report.limited?' Scene/widget limit reached; '+report.limited+' game(s) could not be added.':'')+(held?' This edited game scene has expired. Keep it permanently to retain your edits; otherwise it is removed on Save.':'')+(liveScenesBusy||data.sportsBusy?' Checking ESPN…':(!leagues.size?' No leagues selected for automatic scenes.':last.length?' Last checked '+format(Math.max(...last))+'.':' Waiting for the first score update.'))+(next.length?' Next scheduled check '+format(Math.min(...next))+'.':'');
    return removed;
  }
  function protectTeamScene(w){
    const scene=sceneCurrent();if(!scene?.autoGame)return;if(w.scoreboardGame===scene.autoGame.id&&w.scoreboardLeague===scene.autoGame.league)return;
    delete scene.autoGame;sceneControls();
  }
  async function searchCheckedLeagues(){
    if(leagueSearchRunning||liveScenesBusy)return;leagueSearchRunning=true;
    try{while(leagueSearches.size&&!disposed){const league=leagueSearches.values().next().value;leagueSearches.delete(league);if(config.liveScenes.leagues.includes(league))await action(()=>createLiveScenes(league));}}
    finally{leagueSearchRunning=false;}
  }
  async function createLiveScenes(league=null){
    if(liveScenesBusy||!config.liveScenes.leagues.length)return;
    const button=$('create-live-scenes');liveScenesBusy=true;button.disabled=true;try{
      storeScene();const source=clone(config);source.liveScenes.enabled=true;const request={config:source,force:true,...(league?{league}:{})};let response=await api('sports',request),requested=response.requested;
      const deadline=Date.now()+50000;while(response.busy&&Date.now()<deadline&&!disposed){if(league&&!config.liveScenes.leagues.includes(league))return;$('live-scenes-status').textContent='Checking '+(league?leagueNames[league]:'today’s scheduled and live games')+'…';await new Promise(resolve=>setTimeout(resolve,1000));const status=await api('live',{sportsBusyOnly:true});response={busy:status.sportsBusy};if(!response.busy&&!requested){response=await api('sports',request);requested=response.requested;}}
      if(disposed||(league&&!config.liveScenes.leagues.includes(league)))return;storeScene();const dismissed=new Set(config.liveScenes.ignored);const result=await api('generate_live_scenes',{config,restoreDismissed:true,...(league?{league}:{})});
      if(result.report.changed){checkpoint();const restored=new Set(result.config.liveScenes.ignored);config.liveScenes.ignored=config.liveScenes.ignored.filter(key=>!dismissed.has(key)||restored.has(key));const finals={...live.gameFinalTimes};for(const scene of result.config.scenes)if(scene.autoGame?.finalAt)finals[scene.autoGame.league+':'+scene.autoGame.id]=scene.autoGame.finalAt;mergeLiveScenes({...live,autoScenes:result.config.scenes.filter(s=>s.autoGame),gameFinalTimes:finals,serverTime:now()/1000,fallbackScene:result.config.scenes.find(s=>s.id==='scene_live_waiting'),liveScenes:result.report});changed();settings();sceneTabs();layers();properties();bounds();draw();}
      const report=result.report,messageText='Created '+report.added.length+' scene(s) from '+report.live+' live game(s) and '+report.scheduled+' scheduled game(s) today.'+(report.limited?' '+report.limited+' could not fit within the scene/widget limits.':'')+(report.stale.length?' Fresh score data is unavailable for '+report.stale.map(k=>leagueNames[k]).join(', ')+'.':'')+(report.added.length?' Save to apply, then choose Play scenes to cycle.':' Existing or dismissed games are skipped.');$('live-scenes-status').textContent=messageText;message(messageText);
    }finally{liveScenesBusy=false;button.disabled=!config.liveScenes.leagues.length;if(!leagueSearchRunning&&leagueSearches.size)void action(searchCheckedLeagues);}
  }
  function sceneStatus(){if(!config)return;const playing=playingScene();for(const row of $('scene-tabs').children)row.classList.toggle('playing',!!(config.enabled&&playing&&row.dataset.sortId===playing.id));$('scene-status').textContent=!config.enabled?'Clock is off.':playing?('On panels: '+playing.name+' · '+(playing.mode==='single'?'holding scene':(playing.phase?playing.phase+' cycle':'scene cycle'))+(playing.remaining!=null?' · '+Math.ceil(playing.remaining)+' seconds remaining':'')+(live.status?.state!=='running'?' · '+(live.status?.state||'starting'):'')):(live.status?.message||'Waiting for an enabled scene.');}
  function solarStatus(){const s=live.solar;if(!s){$('solar-status').textContent='Solar times load from FPP when day/night playback starts.';return;}const format=value=>new Intl.DateTimeFormat('en-US',{timeZone:s.timezone,hour:'numeric',minute:'2-digit'}).format(value*1000);$('solar-status').textContent=(s.phase?'Current period: '+s.phase+'. ':'')+(s.events?.day?'Day '+format(s.events.day)+' · Night '+format(s.events.night)+' · '+s.timezone+'. ':'')+(s.error||'');}
  function previewPaused(){return config?.pauseBackgroundDuringShow&&live.config?.enabled&&live.status?.state==='paused';}
  function showNotice(){
    const paused=previewPaused();
    if(!paused)draft=false;
    $('show-notice').hidden=!paused||!$('show-preview').checked;
    $('draft').textContent=draft?'Stop browser preview':'Preview in browser';
    if(paused&&!draft)$('preview-caption').textContent='Show in progress · preview paused. Use Preview in browser for a local draft.';
    $('output-preview').disabled=!!paused||!$('show-preview').checked;
    $('sim-apply').disabled=!!paused;
    comparison?.updatePlays();
  }
  let newYearPreview=null;
  function visibleLayout(){return config.widgets.some(w=>w.hidden)?{...config,widgets:config.widgets.filter(w=>!w.hidden)}:config;}
  function draw(){
    if(!config||!$('show-preview').checked||!previewInView||(previewPaused()&&!draft)||document.hidden||disposed)return;
    try{
      if($('follow-scenes').checked&&!dirty){const playing=playingScene();if(playing?.id&&playing.id!==config.selectedScene)selectScene(playing.id,true,false);}
      let preview=visibleLayout();const {timestamp,weather,sports}=comparison.inputs(live);
      if(newYearPreview){
        const age=(performance.now()-newYearPreview.started)/1000,stamp=newYearPreview.target+1000*(newYearPreview.offset+age);
        if(stamp>=newYearPreview.target+90000||!preview.widgets.some(w=>w.id===newYearPreview.id)){newYearPreview=null;schedulePreview();}
        else preview={...preview,widgets:preview.widgets.map(w=>w.id===newYearPreview.id?{...w,_newYearPreviewTimestamp:stamp}:w)};
      }
      // A live countdown can enter the final minute while the editor is open.
      if(window.TurtleRenderer.newYearMoving(preview,timestamp,tz())&&timerRate!==(config.animationFPS||2))schedulePreview();

      if(!draft){
      updateVideoPreview();
      const nextFonts=preview.widgets.flatMap(w=>[w.font,w.countdownLabelFont,w.celebrationFont,...(w.celebrationCustom?.widgets||[]).map(a=>a.font),...Object.values(w.scoreboardText||{}).map(style=>style.font),...Object.values(w.textStyles||{}).map(style=>style.font)]).join(',');
      if(fontKey!==nextFonts){
        $('font-retry').hidden=true;
        fontKey=nextFonts;const pending=fontsPending=window.TurtleRenderer.loadFonts(preview);
        pending.then(()=>{if(fontsPending===pending){fontsPending=null;draw();}}).catch(()=>{
          if(fontsPending!==pending)return;
          fontsPending=null;$('font-retry').hidden=false;
          $('font-retry').onclick=()=>{fontKey=null;draw();};
        });
      }
      if(fontsPending||!$('font-retry').hidden)return;
      const nextImages=[config.backgroundImage,...preview.widgets.flatMap(w=>[w.image,w.fallbackImage,...(w.celebrationCustom?.widgets||[]).flatMap(a=>[a.image,a.fallbackImage])])].join(',');
      if(imageKey!==nextImages){imageKey=nextImages;window.TurtleRenderer.loadImages(preview,live.images||[]).then(()=>{schedulePreview();draw();}).catch(e=>message(e.message,true));}
      const nextEmoji=window.TurtleRenderer.parts(timestamp,tz()).month+'|'+JSON.stringify(preview.widgets.map(w=>[...TurtleRenderer.emojiFields(w,preview.birthdays||[]),w.countdownIconMode,w.countdownPreset,w.countdownStyle]));
      if(emojiKey!==nextEmoji){emojiKey=nextEmoji;window.TurtleRenderer.loadEmoji(preview,timestamp,tz()).then(draw).catch(e=>message(e.message,true));}
      const nextLogos=window.TurtleRenderer.sportsLogoKey(preview,sports,live.teamLogos||{});if(logoKey!==nextLogos){logoKey=nextLogos;window.TurtleRenderer.loadSportsLogos(preview,sports,live.teamLogos||{}).then(draw);}
      }
      const timing=previewTiming(),readout=$('text-measurement'),resolved=$('resolved-text'),metrics={id:selected,part:current()?.type==='clock'?selectedPart(current()):'',cells:new Map()};
      TurtleRenderer.substitutions.clear();
      window.TurtleRenderer.draw($('canvas'),preview,timestamp,weather,tz(),sports,timing.elapsed,timing.duration,metrics);cells=metrics.cells;bounds();
      const warning=$('font-substitution');
      if(TurtleRenderer.substitutions.size){
        const msg='Some characters use '+[...TurtleRenderer.substitutions].join(' or ')+'.';
        if(warning.textContent!==msg)warning.textContent=msg;
        warning.hidden=false;
      }else if(!warning.hidden)warning.hidden=true;
      if(resolved){
        const w=current(),automatic=!w?.textTemplate&&!['text','ticker'].includes(w?.type);
        const label=metrics.resolved,shown=label==null?'':label===''?'Hidden · no text':(automatic?'Automatic · ':'Custom · ')+label.slice(0,220)+(label.length>220?'…':'');
        if(resolved.textContent!==shown)resolved.textContent=shown;
      }
      if(readout){
        const main=current(),w=metrics.part?{...main,...main?.textStyles?.[metrics.part]}:main;
        const warning=metrics.insets&&w&&metrics.insets>=w.h/3;
        const small=metrics.height<5,clipped=metrics.clipped;
        const grid=metrics.height&&w?.font?TurtleRenderer.fontForHeight(TurtleRenderer.textFont(w),metrics.height).replace(/^@/,'').replace(/Crisp$/,''):'';
        const alternate=grid&&grid!==w.font?' · Small-size grid '+(grid==='miniSeven'?'Mini 5 × 9':fonts[grid]||grid):'';
        const value=metrics.height?'Preview line height '+metrics.height+' px'+alternate+(w?.fontSize?' · requested '+w.fontSize+' px':'')+
          (small?' · Below 5 px. Enlarge the box or shorten the text.':clipped?' · Text is clipped. Use Fit inside box.':warning?' · Effects need '+metrics.insets+' px. Enlarge the box or clip effects.':''):'';
        if(readout.textContent!==value){readout.textContent=value;readout.classList.toggle('text-warning',!!(warning||small||clipped));}
      }
      timeline?.head();
      $('preview-time').max=Math.max(sceneCurrent()?.duration||15,comparison.playing()?comparison.playOffset()+comparison.playDuration()+1:0);$('preview-time').value=Math.min(+$('preview-time').max,timing.elapsed);$('preview-seconds').textContent=timing.elapsed.toFixed(1)+' s';
      sceneStatus();
      $('preview-caption').textContent=(draft?'Browser draft · cached data · ':comparison.playing()?'Football sample · editor only · ':comparison.active()?'Frozen sample · ':$('sample').checked?'Sample weather · ':'Live preview · ')+config.width+' × '+config.height+' · Drag to move. Squares resize and arrows rotate.'+(previewHold!=null?' · Preview paused. Replay to resume.':'')+(live.performance?' · Output '+(live.performance.outputFPS??live.performance.renderFPS)+' / '+live.performance.targetFPS+' fps target':'');
    }catch(e){message('Preview: '+e.message,true);}
  }
  function performanceReport(){
    const sports={},polling=live.sportsPolling||{};
    for(const [league,at] of Object.entries(live.sportsUpdated||{})){
      const games=[],byId=new Map((live.sports?.[league]||[]).map(g=>[g.id,g]));
      for(const [id,seconds] of Object.entries(polling.unchangedSeconds?.[league]||{})){
        const game=byId.get(id);
        const matchup=game?game.away.abbreviation+' @ '+game.home.abbreviation:id;
        games.push({matchup,unchangedSeconds:seconds});
      }
      sports[league]={ageSeconds:Math.round(live.serverTime-at),
        nextCheckSeconds:Math.round((polling.leagues?.[league]||live.serverTime)-live.serverTime),
        error:polling.errors?.[league]||'',games};
    }
    return {version:live.version,canvas:config?[config.width,config.height]:null,clockState:live.status?.state,
      scene:live.scene?.name,enabledScenes:config?.scenes.filter(s=>s.enabled).length,
      animationTarget:live.performance?.targetFPS??config?.animationFPS,sports,
      performance:live.performance||{},measurements:outputMonitor?.history()||[]};
  }
  function performanceStatus(){
    const output=$('performance-summary'),details=$('performance-details'),p=live.performance;if(!output||!p)return;
    output.textContent='Output '+(p.outputFPS??p.renderFPS)+' fps · Rendering '+p.renderFPS+' fps · Render '+(p.renderMilliseconds??p.frameMilliseconds)+' ms · Send '+(p.sendMilliseconds??0)+' ms · Scene load '+(p.prepareMilliseconds??0)+' ms · '+(p.transport==='shared-memory'?'FPP shared buffer':p.transport==='fpp-http'?'FPP local HTTP':'HTTP output')+(p.cpuLimitPercent!=null?' · CPU limit '+p.cpuLimitPercent+'%':'')+(p.cpuThrottledPercent?' · CPU throttled '+p.cpuThrottledPercent+'%':'');
    if(p.renderGapSamples)output.textContent+=' · Render gaps (95th / longest) '+p.p95RenderGapMilliseconds+' / '+p.maxRenderGapMilliseconds+' ms';
    if(p.outputGapSamples)output.textContent+=' · Output gaps (95th / longest) '+p.p95OutputGapMilliseconds+' / '+p.maxOutputGapMilliseconds+' ms';
    if(p.sceneSwitches)output.textContent+=' · Last scene change '+p.lastSwitchGapMilliseconds+' ms between updates ('+p.sceneSwitches+' switches, includes static holds)';
    if(p.lastPauseSeconds!=null)output.textContent+=' · Last pause through return '+p.lastPauseSeconds+' s (idle '+p.lastIdleSeconds+' s) · '+p.framesWhilePaused+' clock frames during pause';
    const chart=$('output-chart'),target=Number(p.targetFPS||config.animationFPS)||1,budget=1000/target;
    chart.replaceChildren();
    if(live.status?.state!=='running')chart.append(element('strong','','Clock '+(live.status?.state||'idle')+' · waiting for panel output'));
    else{
      const bar=(name,value,limit,unit,caption)=>{
        const row=element('div','tc-chart-row'),cell=element('div'),meter=element('meter');
        meter.max=limit;meter.value=Math.min(limit,value);meter.setAttribute('aria-label',name);
        cell.append(element('div','',value+' '+unit+' · '+caption),meter);
        row.append(element('strong','',name),cell);chart.append(row);
      };
      bar('Updates',p.outputFPS??p.renderFPS??0,target,'fps','goal '+target+' while moving');
      bar('Draw + send',Math.round(((p.renderMilliseconds??p.frameMilliseconds??0)+(p.sendMilliseconds??0))*10)/10,budget,'ms',Math.round(budget)+' ms available per frame');
      if(p.outputGapSamples)bar('Longest gap',p.maxOutputGapMilliseconds,Math.max(budget,p.maxOutputGapMilliseconds),'ms','static scenes can skip updates');
    }
    details.textContent=JSON.stringify(performanceReport(),null,2);
  }
  async function copyPerformance(){
    const value=JSON.stringify(performanceReport(),null,2);let copied=false;
    try{if(navigator.clipboard?.writeText){await navigator.clipboard.writeText(value);copied=true;}}catch(_){}
    if(!copied){const area=element('textarea');area.value=value;area.style.position='fixed';area.style.top='0';document.body.append(area);area.select();try{copied=document.execCommand('copy');}finally{area.remove();}}
    message(copied?'Performance details copied.':'Select the text under Output performance to copy it.');
  }
  function schedulePreview(){
    if(!config||!$('show-preview').checked||!previewInView||(previewPaused()&&!draft)||document.hidden||disposed){clearInterval(timer);timer=null;timerRate=0;return;}
    const moving=!!newYearPreview||window.TurtleRenderer.newYearMoving(visibleLayout(),now(),tz())||window.TurtleRenderer.isMoving(visibleLayout(),live.images||[])||config.widgets.some(w=>live.sports?._celebrations?.[w.id]||live.sports?._replays?.[w.id])||comparison?.replay?.(),rate=moving?(config.animationFPS||2):1;
    if(timer&&timerRate===rate)return;clearInterval(timer);timerRate=rate;timer=setInterval(draw,1000/rate);
  }
  async function previewToggle(returning=false){
    if(!$('show-preview').checked){
      comparison?.clearPlay();stopVideoPreview();
      if($('text-measurement'))$('text-measurement').textContent='';
    }
    if(!returning)comparison?.cancel(!$('show-preview').checked);
    const mine=++previewGeneration,on=$('show-preview').checked;localStorage.setItem('tc-show-preview',String(on));
    clearInterval(timer);timer=null;$('preview-wrap').hidden=!on;$('preview-off').hidden=on;$('output-preview').disabled=!on;
    $('focus').disabled=!on;showNotice();
    if(!on){cells.clear();viewportTools?.close();$('actual-wrap').hidden=true;$('actual').removeAttribute('src');return;}
    if(!previewInView||(previewPaused()&&!draft)||document.hidden)return;
    if(!draft&&live.skipVisual&&!pollBusy)void poll();
    await window.TurtleRenderer.load();if(mine!==previewGeneration||disposed||document.hidden||!previewInView)return;
    draw();schedulePreview();
  }
  function observePreview(){
    previewObserver?.disconnect();previewObserver=new IntersectionObserver(entries=>{const entry=entries[entries.length-1],visible=entry.isIntersecting&&entry.intersectionRatio>=.01;if(visible===previewInView)return;previewInView=visible;if(visible)void action(()=>previewToggle(true));else{comparison?.cancel();stopVideoPreview();clearInterval(timer);timer=null;timerRate=0;}},{threshold:[0,.01]});previewObserver.observe($('preview-wrap'));
  }
  function scaleLayout(width,height){
    storeScene();
    for(const scene of config.scenes)TurtleResolution.scale(scene.widgets,config.width,config.height,width,height,$('resize-mode').value);
    config.width=width;config.height=height;bindScene();
  }
  function settings(){
    $('reserve').value=config.storageReserveMiB||128;
    for(const [id,key] of [['timezone','timezone'],['brightness','brightness'],['background','background'],['background-fit','backgroundFit'],['background-opacity','backgroundOpacity'],['animation-fps','animationFPS'],['return-delay','returnDelay'],['preload-seconds','preloadSeconds']])$(id).value=config[key];
    imageOptions($('background-image'),config.backgroundImage);$('pause').checked=config.pauseDuringPlayback;$('pause-background').checked=config.pauseBackgroundDuringShow;$('weather-enabled').checked=config.weather.enabled;$('units').value=config.weather.units;
    $('weather-age').value=config.weather.maxAgeMinutes??60;
    $('latitude').value=config.weather.latitude??'';$('longitude').value=config.weather.longitude??'';$('location-label').value=config.weather.label;
    $('model').replaceChildren();for(const m of catalog.models){const kind={panel:'LED panels',virtual:'Virtual matrix',framebuffer:'Framebuffer',overlay:'Pixel overlay'}[m.kind]||(m.panel?'LED panels':'Pixel overlay');const o=element('option','',m.name+' · '+m.width+' × '+m.height+' · '+kind+(m.available===false?' (unsupported)':''));o.value=m.name;o.disabled=m.available===false;o.title=m.reason||'';$('model').append(o);}
    if(config.model&&!catalog.models.some(m=>m.name===config.model)){const o=element('option','',config.model+' (unavailable)');o.value=config.model;$('model').append(o);}
    $('model').value=config.model;updateDimensions();
    $('day-night').checked=config.dayNight.enabled;$('solar-settings').hidden=!config.dayNight.enabled;
    for(const period of ['day','night']){for(const [suffix,key] of [['start','Start'],['time','Time'],['offset','Offset']])$(period+'-'+suffix).value=config.dayNight[period+key];$(period+'-time-wrap').hidden=config.dayNight[period+'Start']!=='time';}
    sceneControls();solarStatus();liveSceneSettings();birthdayCalendar();
  }
  async function detect(){
    catalog=await api('discover');
    const warnings=[...(catalog.warnings||[])],available=catalog.models.filter(m=>m.available!==false);
    if(!available.length)warnings.push('No overlay models found. In FPP Pixel Overlay Models, enable “Create Overlays Automatically From Outputs,” save, and restart FPP if requested.');
    if(config.model&&!available.some(m=>m.name===config.model))warnings.push('Saved model '+config.model+' is unavailable or unsupported. Choose a compatible display; your scenes are unchanged.');
    $('detect-warning').textContent=warnings.join(' ');$('detect-warning').hidden=!warnings.length;
    if(!config.model&&available.length){const m=available.find(x=>x.panel)||available.find(x=>x.kind==='virtual')||available.find(x=>x.name==='LED Panels')||available[0];config.model=m.name;scaleLayout(m.width,m.height);changed();}
    else {const m=available.find(x=>x.name===config.model);if(m&&(m.width!==config.width||m.height!==config.height)){checkpoint();scaleLayout(m.width,m.height);changed();}}
    settings();sceneTabs();layers();properties();draw();
  }
  function newWidget(type,x=0,y=0){
    const sizes={clock:[76,36],date:[38,10],weekday:[60,9],weekdays:[19,62],temperature:[30,12],weather:[60,9],icon:[16,16],humidity:[25,10],wind:[32,10],countdown:[100,32],text:[70,10],line:[60,1],rectangle:[40,24],ticker:[config.width,9],tune:[100,40],image:[40,32],marquee:[config.width,config.height],scoreboard:[config.width,config.height],birthday:[config.width,32]};
    const size=sizes[type]||(type==='shape'?[24,24]:[30,10]);return {id:'w_'+Date.now().toString(36)+'_'+Math.random().toString(36).slice(2,7),type,name:labels[type],x,y,w:Math.min(size[0],config.width-x),h:Math.min(size[1],config.height-y),
      ...TurtleWidgetLibrary.defaults(type)};
  }
  function addWidget(type,x=0,y=0){if(customSession&&(!['text','shape','image','marquee','line','rectangle','clock','tune','ticker'].includes(type)||config.widgets.length>=8)){message('Use up to eight animation widgets: text, shapes, pictures, clock and borders.',true);return;}if(config.scenes.reduce((n,s)=>n+s.widgets.length,0)>=320){message('Use up to 320 widgets across all scenes.',true);return;}if(type==='video'&&config.widgets.some(w=>w.type==='video')){message('Use one video widget per scene.',true);return;}if(config.widgets.length>=40){message('A layout supports up to 40 widgets.',true);return;}if(['ticker','marquee'].includes(type)&&config.widgets.filter(w=>w.type==='ticker'||(w.type==='marquee'&&w.marqueeStyle!=='solid')).length>=4){message('Use up to four moving widgets per layout.',true);return;}checkpoint();const w=newWidget(type,x,y);config.widgets.push(w);extraLayers.clear();selected=w.id;widgetLibrary?.recent(type);changed();layers();properties();bounds();}
  let widgetLibrary;
  async function visualSample(visual,canvas){
    const token=canvas.dataset.request=String(1+Number(canvas.dataset.request||0));
    canvas.hidden=true;
    if(document.hidden||!canvas.isConnected||disposed)return;
    await TurtleRenderer.load();
    if(token!==canvas.dataset.request||document.hidden||!canvas.isConnected||disposed)return;
    const sample={...config,background:'#0a1220',backgroundImage:'',brightness:100,...visual};
    const weather={temp:72,humidity:65,wind:7,units:'fahrenheit',isDay:true,code:0};
    TurtleRenderer.draw(canvas,sample,now(),weather,tz(),live.sports||{},1,15);
    canvas.hidden=false;
  }
  function palette(){
    widgetLibrary=TurtleWidgetLibrary.start({$,element,labels,add:addWidget,
      allowed:kind=>!customSession||['text','shape','image','marquee','line','rectangle','clock','tune','ticker'].includes(kind),
      preview:(type,c)=>action(async()=>{
        const w=newWidget(type);
        if(type==='image')w.image=live.images?.[0]?.id||'';
        if(type==='birthday')w.birthdayPreview=true;
        await visualSample({widgets:[w],width:w.w,height:w.h},c);
      })});
    $('layer-previews').onchange=layers;
    $('layer-search').oninput=filterLayers;
  }

  const layout=TurtleLayoutTools,extraLayers=new Set(),foldedGroups=new Set();
  let layerClipboard=null,pasteCount=0,pasting=false;
  function copySelection(){
    if(!selection().length||customSession)return;
    layerClipboard={...captureTemplate(false),from:config.selectedScene};pasteCount=0;
    selectionPanel();
    message('Copied '+layerClipboard.visual.widgets.length+' layer(s). Paste here or switch scenes. Commands are cleared on paste.');
  }
  async function pasteSelection(){
    if(!layerClipboard||customSession||pasting)return;
    pasting=true;
    try{await insertTemplate(clone(layerClipboard));}
    finally{pasting=false;selectionPanel();}
  }
  const canTurn=w=>w&&!w.locked;
  function arrange(op,axis){
    const items=selection();
    if(!items.length||items.some(w=>w.locked))return;
    const next=clone(items);
    try{layout.arrange(next,config,op,axis,$('space-panel').checked);}
    catch(e){$('arrange-hint').textContent=e.message;return;}
    if(JSON.stringify(items)===JSON.stringify(next))return;
    checkpoint();
    items.forEach((w,i)=>Object.assign(w,next[i]));
    changed();layers();properties();bounds();
  }
  function setAngle(value){
    const w=current();
    if(!canTurn(w)||selection().length!==1||!Number.isFinite(value)){refreshArrange();return;}
    const angle=Math.round(value)%360;
    if(angle===(w.widgetAngle||0)){refreshArrange();return;}
    checkpoint();w.widgetAngle=angle;
    changed();layers();properties();bounds();
  }
  function icon(d,quarter=0){
    const node=tag=>document.createElementNS('http://www.w3.org/2000/svg',tag);
    const svg=node('svg'),path=node('path');
    svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');
    path.setAttribute('d',d);
    if(quarter)path.setAttribute('transform','rotate('+quarter*90+' 12 12)');
    svg.append(path);return svg;
  }
  function setupArrange(){
    const bar=$('arrange-icons');
    const button=(id,title,path,fn,turn=0,gap=false)=>{
      const b=tool(bar,title,'',fn);
      b.id='tc-'+id;b.className=gap?'tc-tool-break':'';
      b.append(icon(path,turn));
      b.onmouseenter=b.onfocus=()=>{$('arrange-hint').textContent=title;};
      b.onmouseleave=b.onblur=arrangeHint;
    };
    const reflect='M12 2v3m0 4v6m0 4v3M2 19h7V5zM22 19h-7V5z';
    const align='M12 2v3m0 5v4m0 5v3M5 5h14v5H5zM8 14h8v5H8z';
    const gaps='M2 4v16M22 4v16M9 6h6v12H9zM4 12h3m10 0h3';
    button('mirror-x','Mirror left to right',reflect,()=>arrange('mirror','x'));
    button('mirror-y','Mirror top to bottom',reflect,()=>arrange('mirror','y'),1);
    button('center-both','Center selection on panel','M12 2v6m0 8v6M2 12h6m8 0h6M4 12a8 8 0 1 0 16 0a8 8 0 1 0-16 0M11 12h2',()=>arrange('center'),0,true);
    for(const [i,axis] of ['x','y'].entries()){
      button('center-'+axis,'Center '+(i?'vertically':'horizontally')+' on panel','M12 2v5m0 10v5M6 7h12v10H6zM1 12h2m18 0h2',()=>arrange('center',axis),i);
    }
    for(const [i,axis] of ['x','y'].entries()){
      button('align-'+axis,'Align centers in a '+(i?'row':'column'),align,()=>arrange('align',axis),i,!i);
      button('space-'+axis,'Distribute '+(i?'vertically':'horizontally')+' with equal gaps',gaps,()=>arrange('space',axis),i);
    }
    button('copy','Copy widgets (Ctrl+C)','M8 8h13v13H8zM4 15H2V2h13v2',copySelection,0,true);
    button('paste','Paste widgets (Ctrl+V)','M8 4H4v17h16V4h-4M8 2h8v5H8zM8 12h8m-8 4h5',pasteSelection);
    button('reset-angle','Reset rotation to 0°','M3 10a9 9 0 1 1 2 8M3 4v6h6M12 8v5l3 2',()=>setAngle(0),0,true);
    const label=element('label','tc-angle'),input=element('input');
    input.type='number';input.step=1;input.id='tc-angle';input.setAttribute('aria-label','Rotation in degrees');
    input.title='Type a rotation in degrees and press Enter';
    input.onchange=()=>setAngle(input.valueAsNumber);
    input.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();input.blur();}};
    label.append(input,'°');bar.append(label);
    $('space-panel').onchange=selectionPanel;
  }
  function arrangeHint(){
    const items=selection(),w=items[0],count=layout.unitCount(items);
    const hint=!items.length?'Select a widget to arrange it. Shift-click to add more.':
      items.some(w=>w.locked)?'Unlock the selected layers to arrange them.':
      count>1?($('space-panel').checked?'Equal gaps include the panel edges.':count===2?'Add a third item or choose Space across panel.':'Equal gaps keep the outer items in place.'):
      items.length>1?'This group moves as one. Ungroup to space its members.':
      w.widgetAngle?'Drag an arrow to rotate around the center. Only pixels inside the panel light up.':
      'Shift-click to add widgets. Drag a corner arrow to rotate. Hold Shift for 15° steps.';
    $('arrange-hint').textContent=hint;
  }
  function refreshArrange(){
    if(!$('angle'))return;
    const items=selection(),blocks=layout.unitCount(items),locked=!items.length||items.some(w=>w.locked);
    const turn=items.length===1&&canTurn(items[0]);
    $('arrange').hidden=false;
    $('space-choice').hidden=blocks<2;
    for(const id of ['mirror-x','mirror-y','center-both','center-x','center-y'])$(id).disabled=locked;
    for(const axis of ['x','y']){
      $('align-'+axis).disabled=locked||blocks<2;
      $('space-'+axis).disabled=locked||blocks<($('space-panel').checked?2:3);
    }
    $('copy').disabled=!items.length||!!customSession;
    $('paste').disabled=!layerClipboard||!!customSession||pasting;
    $('angle').disabled=$('reset-angle').disabled=!turn;
    $('angle').value=turn?(items[0].widgetAngle||0):'';
    arrangeHint();
  }
  function selection(){
    if(!selected)return [];
    return layout.members(config.widgets,new Set([selected,...extraLayers]));
  }
  function selectMany(items,primary){
    extraLayers.clear();
    for(const w of items)if(w.id!==primary)extraLayers.add(w.id);
    select(primary||'',true);
  }
  function toggleMember(id){
    const set=selection(),group=layout.members(config.widgets,new Set([id]));
    const add=!set.some(w=>w.id===id),next=add?[...set,...group]:set.filter(w=>!group.includes(w));
    selectMany(next,add?id:next[0]?.id);
  }
  function selectionPanel(){
    const items=selection(),group=items[0]?.groupId,common=group&&items.every(w=>w.groupId===group)?group:null;
    const bar=$('selection-controls'),locked=items.some(w=>w.locked);
    bar.replaceChildren();
    $('selection-caption').textContent=items.length>1?items.length+' selected'+(common?' · grouped':'')+(locked?' · locked':''):'Select, group and copy';
    tool(bar,'Select all layers','All',()=>selectMany(config.widgets,current()?.id||config.widgets[0]?.id),!config.widgets.length);
    tool(bar,'Clear layer selection','Clear',()=>select(''),!items.length);
    tool(bar,'Group selected layers','Group',()=>{
      checkpoint();const id=newWidget('text').id;
      for(const w of items)w.groupId=id;
      changed();select(selected);
    },items.length<2||common);
    tool(bar,'Ungroup selected layers','Ungroup',()=>{
      checkpoint();for(const w of items){foldedGroups.delete(w.groupId);delete w.groupId;}
      changed();selectMany(items,selected);
    },!items.some(w=>w.groupId));
    if(common)tool(bar,'Fold or expand selected group',foldedGroups.has(common)?'Expand':'Fold',()=>{
      if(foldedGroups.has(common))foldedGroups.delete(common);else foldedGroups.add(common);
      layers();
    });
    tool(bar,'Copy selected layers','Copy',copySelection,!items.length||!!customSession);
    tool(bar,'Paste copied layers','Paste',pasteSelection,!layerClipboard||!!customSession||pasting);
    for(const [axis,label] of [['x','Horizontal'],['y','Vertical']]){
      tool(bar,'Equal '+label.toLowerCase()+' gaps',label+' gaps',()=>arrange('space',axis),
        layout.unitCount(items)<($('space-panel').checked?2:3)||locked);
    }
    refreshArrange();
  }
  function canvasOptions(){
    return {step:Math.max(1,Math.min(128,Math.round(+$('snap-step').value||1))),snap:$('snap-objects').checked,
            aspect:$('ratio').checked,center:$('around-center').checked};
  }
  function showGuides(guides={}){
    for(const [axis,limit] of [['x',config.width],['y',config.height]]){
      const line=$('guide-'+axis);
      line.hidden=guides[axis]==null;
      if(!line.hidden)line.style[axis==='x'?'left':'top']=100*guides[axis]/limit+'%';
    }
  }
  function selectionBounds(){
    const items=selection(),rect=layout.box(items),multi=$('multi'),status=$('selection-position');
    const caption=rect?items.length+' layer'+(items.length>1?'s':'')+' · X '+rect.x+'  Y '+rect.y+' · '+rect.w+' × '+rect.h+' px':'';
    if(status.textContent!==caption)status.textContent=caption;
    multi.hidden=items.length<2;
    $('bounds').classList.toggle('tc-multiple',!multi.hidden);
    if(multi.hidden)return;
    if(!multi.childElementCount){
      for(const edge of ['nw','n','ne','e','se','s','sw','w']){
        const handle=element('span',edge==='se'?'tc-handle':'tc-resize '+edge);handle.dataset.edge=edge;multi.append(handle);
      }
      multi.addEventListener('pointerdown',pointerDown);
    }
    multi.classList.toggle('locked',items.some(w=>w.locked));
    Object.assign(multi.style,{left:100*rect.x/config.width+'%',top:100*rect.y/config.height+'%',width:100*rect.w/config.width+'%',height:100*rect.h/config.height+'%'});
  }
  let cells=new Map(),focusPart=null;
  function selectedPart(w){
    return w&&focusPart?.widget===w?focusPart.part:'';
  }
  function partAt(id,event,box){
    const w=current();
    if(!w||w.id!==id||!box||!cells.has(id)||w.widgetAngle||w.layerAnimate||w.layerRotate||w.layerFlipX||w.layerFlipY||
        w.layerX||w.layerY||(w.layerScale||100)!==100)return;
    const r=box.getBoundingClientRect(),x=(event.clientX-r.left)*w.w/r.width,y=(event.clientY-r.top)*w.h/r.height;
    const list=cells.get(id);
    let hit=list.findLast(({free,rect:[l,t,a,b]})=>!free&&x>=l&&x<l+a&&y>=t&&y<t+b);
    if(hit)return hit;
    if(list.layout){
      const {side,body}=list.layout;
      if(y>=body)return {part:'stats',rect:[0,body,w.w,w.h-body]};
      if(x<side||x>=w.w-side)return {part:x<side?'away':'home',rect:[x<side?0:w.w-side,0,side,body]};
    }
  }
  function showStats(w){
    focusPart={widget:w,part:'stats'};
    const box=$('game-stats')||$('properties').querySelector('[data-prop="scoreboardInfo"],[data-prop="scoreboardLayout"]');
    if(box){designer.reveal(box);box.scrollIntoView({block:'nearest'});}
    contextBar();
  }
  function pointPart(hit){
    if(!hit){if(focusPart){focusPart=null;contextBar();}return;}
    const w=current();
    if(w.type==='clock'&&hit.part==='value'&&!w.textStyles?.value){focusPart=null;designer.reveal($('props-typography'));contextBar();return;}
    if(['possession','stats'].includes(hit.part))return showStats(w);
    if(hit.part==='logo'){
      const input=$('properties').querySelector('[data-prop="scoreboardLogos"]');
      focusPart={widget:w,part:'logo',hit};
      if(input){designer.reveal(input);input.focus({preventScroll:true});input.scrollIntoView({block:'nearest'});}
      contextBar();return;
    }
    choosePart(w,hit.part,hit);
  }
  function editContent(id,event){
    const hit=event&&partAt(id,event,event.currentTarget);
    if(hit){pointPart(hit);return;}
    select(id);
    const input=$('properties').querySelector('[data-prop="text"],[data-prop="textTemplate"],[data-prop="label"],[data-prop="birthdayGreeting"],[data-prop="countdownTitle"]');
    if(!input)return;
    designer?.reveal(input);
    for(let node=input.parentElement;node&&node!==$('properties');node=node.parentElement)if(node.tagName==='DETAILS')node.open=true;
    input.focus();input.select();
  }
  function contextBar(){
    comparison?.updatePlays();
    const w=current(),bar=$('context'),highlight=$('highlight'),part=selectedPart(w),title=$('editing');
    const set=(node,text)=>{if(node.textContent!==text)node.textContent=text;};
    const one=!!w&&selection().length===1;
    bar.hidden=!one;highlight.hidden=true;
    if(!one){set(title,w?'Multiple layers':'Widget settings');return;}
    const board=w.type==='scoreboard',labelsForPart=board?scoreTextSections:sectionNames(w);
    const name=part==='stats'?'Game stats':part==='logo'?'Team logos':labelsForPart?.[part]||labels[w.type];
    set(title,(part?w.name+' / ':'')+(part?name:w.name||name));
    set($('context-layer'),w.name);set($('context-part'),name);
    const list=cells.get(w.id),hit=focusPart?.hit;
    const cell=part==='stats'&&list?.layout&&list.layout.body<w.h?{rect:[0,list.layout.body,w.w,w.h-list.layout.body]}:list?.filter(item=>item.part===part).sort((a,b)=>hit?Math.abs(a.rect[0]-hit.rect[0])+Math.abs(a.rect[1]-hit.rect[1])-Math.abs(b.rect[0]-hit.rect[0])-Math.abs(b.rect[1]-hit.rect[1]):0)[0];
    if(cell&&!cell.free&&!w.widgetAngle&&!w.layerAnimate&&!w.layerRotate&&!w.layerFlipX&&!w.layerFlipY&&!w.layerX&&!w.layerY&&(w.layerScale||100)===100){
      const [x,y,a,b]=cell.rect;
      Object.assign(highlight.style,{left:100*(w.x+x)/config.width+'%',top:100*(w.y+y)/config.height+'%',width:100*a/config.width+'%',height:100*b/config.height+'%'});
      highlight.hidden=false;
    }
    set($('box-edit'),cell&&part==='ampm'?cell.rect.slice(2).join(' × ')+' px':w.w+' × '+w.h+' px');
    const studio=$('studio-open');
    studio.hidden=['stats','icon','logo'].includes(part)||['video','image','marquee','rectangle','line','icon','shape'].includes(w.type)||w.type==='clock'&&w.style==='analog'&&!part;
    $('show-stats').hidden=!board;
    const style=part?(board?w.scoreboardText:w.textStyles)?.[part]:w;
    const fixed=(style?.textSizing||w.textSizing)==='height'&&style?.fontSize;
    set(studio,(fixed?style.fontSize+' px · ':'')+'Text studio');
  }
  $('box-edit').onclick=()=>{
    if(selectedPart(current())==='ampm'){choosePart(current(),'ampm');$('text-sections')?.querySelector('[data-prop=partWidth]')?.focus();return;}
    const input=$('properties').querySelector('[data-prop="w"]');
    if(input){focusPart=null;contextBar();designer.reveal(input);input.focus();input.select();}
  };
  $('show-stats').onclick=()=>showStats(current());
  $('studio-open').onclick=()=>{
    const w=current(),part=selectedPart(w);
    if(!w)return;
    storeScene();stopFollowing();
    TurtleStudio.open({w,config,part,hit:part&&focusPart?.hit,element,faceNames:fonts,fonts:fontCatalog,upload:uploadFont,
      inputs:comparison.inputs(live),tz:tz(),canLoad:()=>!previewPaused()&&!document.hidden&&!disposed,
      commit(fn){
        if(current()!==w)throw Error('Select the widget again before applying.');
        checkpoint();fn();changed();layers();properties();bounds();
        if(part&&(w.type!=='clock'||sectionNames(w)?.[part]))choosePart(w,part);
        else if(part){focusPart=null;contextBar();}
      }});
  };
  function bounds(){
    const wrap=$('bounds'),ids=config.widgets.map(w=>w.id).join(','),all=selection();
    if(wrap.dataset.ids!==ids){wrap.replaceChildren();config.widgets.forEach(w=>{const box=element('div','tc-widget'),handle=element('span','tc-handle');box.dataset.id=w.id;box.setAttribute('role','button');box.tabIndex=0;handle.dataset.edge='se';box.append(handle);
      for(const [turn,corner] of ['nw','ne','se','sw'].entries()){
        const spin=element('span','tc-rotate tc-turn-'+corner);
        spin.title='Drag to rotate. Hold Shift for 15° steps.';spin.dataset.edge='rotate';
        spin.append(icon('M5 18A13 13 0 0 1 18 5M2 14l3 5 4-4M14 2l5 3-4 4',turn));
        box.append(spin);
      }
      for(const edge of ['nw','n','ne','e','s','sw','w']){const h=element('span','tc-resize '+edge);h.dataset.edge=edge;box.append(h);}
      box.addEventListener('dblclick',e=>editContent(w.id,e));box.addEventListener('pointerdown',pointerDown);box.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();select(w.id);}});wrap.append(box);});wrap.dataset.ids=ids;}
    for(const box of wrap.children){const w=config.widgets.find(a=>a.id===box.dataset.id),frame=['marquee','rectangle'].includes(w.type);box.hidden=!!w.hidden;
      box.style.transform=w.widgetAngle?'rotate('+w.widgetAngle+'deg)':'';
      box.className='tc-widget'+(selected===w.id&&all.length===1&&canTurn(w)?' tc-can-rotate':'')+(selected===w.id?' selected':all.includes(w)?' tc-member':'')+(w.locked?' locked':'')+(frame?' tc-frame':'');if(frame&&!box.querySelector('.tc-edge'))for(const side of ['top','bottom','left','right'])box.append(element('span','tc-edge '+side));if(!frame)box.querySelectorAll('.tc-edge').forEach(e=>e.remove());box.style.left=100*w.x/config.width+'%';box.style.top=100*w.y/config.height+'%';box.style.width=100*w.w/config.width+'%';box.style.height=100*w.h/config.height+'%';box.title=w.name+' · '+w.w+' × '+w.h;box.setAttribute('aria-label',box.title);}
    periodHandles();contextBar();selectionBounds();wrap.classList.toggle('tc-grid',$('grid').checked);wrap.style.backgroundSize=(100/config.width)+'% '+(100/config.height)+'%';
  }
  function select(id,retain=false){if(!retain)extraLayers.clear();const changedWidget=selected!==id;if(changedWidget&&focusPart?.widget.id!==id)focusPart=null;selected=id;bounds();layers();properties();if(changedWidget)$('inspector').scrollTop=0;const row=$('layers').querySelector('[data-sort-id="'+id+'"]');if(row){const pane=$('layers').scrollHeight>$('layers').clientHeight+1?$('layers'):$('library'),r=row.getBoundingClientRect(),p=pane.getBoundingClientRect();if(r.bottom>p.bottom-8)pane.scrollTop+=r.bottom-p.bottom+8;else if(r.top<p.top+8)pane.scrollTop-=p.top+8-r.top;}}
  function pointerDown(e){
    if(e.button!==0)return;
    e.preventDefault();stopFollowing();
    const node=e.currentTarget,edge=e.target.dataset.edge,id=node.dataset.id;
    if(id){
      node.focus({preventScroll:true});
      if(!window.getSelection()?.isCollapsed)window.getSelection()?.removeAllRanges();
    }
    if(id&&!edge&&(e.shiftKey||e.ctrlKey||e.metaKey)){toggleMember(id);return;}
    if(id) {
      const retained=selection();
      if(retained.length>1&&retained.some(w=>w.id===id))selectMany(retained,id);
      else select(id);
    }
    const items=selection();
    if(!items.length)return;
    if(items.some(w=>w.locked)){
      if(!edge&&items.length===1)pointPart(partAt(id,e,node));
      return;
    }
    const source=items.map(({x,y,w,h})=>({x,y,w,h})),origin=layout.box(source),rect=$('stage').getBoundingClientRect();
    const options={...canvasOptions(),neighbors:config.widgets.filter(w=>!items.includes(w)&&!w.hidden)};
    if(edge&&e.shiftKey)options.aspect=true;
    const rotating=edge==='rotate',box=node.getBoundingClientRect();
    const fixed=items.map(w=>[w,...Object.values(w.textStyles||{}),...Object.values(w.scoreboardText||{})]
      .filter(s=>s.fontSize&&(s.textSizing||w.textSizing)==='height').map(s=>[s,s.fontSize]));
    const angle=event=>Math.atan2(event.clientY-box.top-box.height/2,event.clientX-box.left-box.width/2)*180/Math.PI;
    let previous=angle(e),rotation=items[0].widgetAngle||0;
    let dragging=false;
    node.setPointerCapture(e.pointerId);
    function move(ev){
      const dx=Math.round((ev.clientX-e.clientX)*config.width/rect.width),dy=Math.round((ev.clientY-e.clientY)*config.height/rect.height);
      if(!dragging&&(rotating?Math.hypot(ev.clientX-e.clientX,ev.clientY-e.clientY)<2:!dx&&!dy))return;
      if(!dragging){checkpoint();dragging=true;}
      if(rotating){
        const next=angle(ev),step=ev.shiftKey?15:1;
        rotation+=((next-previous+540)%360)-180;previous=next;
        const value=Math.round(rotation/step)*step%360,readout=$('angle-readout');
        items[0].widgetAngle=value;$('angle').value=value;
        readout.hidden=false;readout.textContent=value+'°';
        changed();bounds();
        return;
      }
      if(edge){
        layout.fit(items,source,layout.resizeTurned(origin,config,edge,dx,dy,options,items.length===1&&items[0].widgetAngle));
        if($('scale-text').checked)items.forEach((item,i)=>{
          for(const [style,initial] of fixed[i])style.fontSize=Math.max(1,Math.min(item.type==='ticker'?512:2048,Math.round(initial*item.h/source[i].h)));
        });
      }
      else{
        const next=layout.move(source,config,dx,dy,options);
        layout.fit(items,source,next.rect);showGuides(next.guides);
      }
      changed();bounds();
      for(const key of ['x','y','w','h']){
        const input=$('properties').querySelector('[data-prop="'+key+'"]');if(input)input.value=current()[key];
      }
    }
    function end(up){
      if(rotating)$('angle-readout').hidden=true;
      if(!dragging&&up.type==='pointerup'&&!edge&&items.length===1)pointPart(partAt(id,up,node));
      for(const event of ['pointerup','pointercancel','lostpointercapture'])node.removeEventListener(event,end);
      node.removeEventListener('pointermove',move);showGuides();if(dragging){layers();if(edge&&$('scale-text').checked)properties();}
    }
    node.addEventListener('pointermove',move);
    for(const event of ['pointerup','pointercancel','lostpointercapture'])node.addEventListener(event,end);
  }
  function filterLayers(){
    const q=$('layer-search').value.trim().toLowerCase();
    const seen=new Set();
    for(const row of $('layers').children){
      const group=row.dataset.groupId;
      row.hidden=q?!row.dataset.search.includes(q):!!(group&&foldedGroups.has(group)&&seen.has(group));
      if(group)seen.add(group);
    }
  }
  function tool(container,title,text,fn,disabled=false){
    const b=element('button','btn btn-sm btn-outline-secondary',text);
    b.type='button';b.title=title;b.setAttribute('aria-label',title);b.disabled=disabled;
    b.onclick=()=>action(fn);container.append(b);return b;
  }
  function layerMenu(items){
    if(!items.length)return;
    const menu=element('dialog','tc-layer-menu border rounded shadow');
    menu.setAttribute('aria-label','Choose a layer');
    menu.append(element('strong','',items.length>1?'Choose a layer · front first':'Layer controls'));
    const choose=(w,edit=false)=>{
      menu.close();stopFollowing();designer.library('layers');select(w.id);
      if(edit){
        const name=$('properties').querySelector('[data-prop="name"]');
        if(name){designer.reveal(name);name.closest('details').open=true;name.focus();name.select();}
      }
    };
    for(const w of items){
      const row=element('div','tc-menu-row');
      tool(row,'Select '+w.name,w.name+(w.locked?' · Locked':''),()=>choose(w));
      tool(row,'Rename '+w.name,'Rename',()=>choose(w,true));
      tool(row,(w.locked?'Unlock ':'Lock ')+w.name,w.locked?'Unlock':'Lock',()=>{
        menu.close();checkpoint();w.locked=!w.locked;changed();bounds();layers();properties();
      });
      menu.append(row);
    }
    tool(menu,'Close layer menu','Close',()=>menu.close());
    menu.onclose=()=>menu.remove();
    $('preview-wrap').append(menu);menu.showModal();
  }
  function layers(){
    timeline?.refresh();
    const list=$('layers'),order=$('order'),front=[...config.widgets].reverse(),index=front.findIndex(w=>w.id===selected);
    const chosen=selection();selectionPanel();$('layer-count').textContent=String(front.length);list.replaceChildren();order.replaceChildren();
    // The list is front-first. Keep the saved scene and both compositors back-first.
    function reorder(id,before){
      if(id===before)return;
      const moving=chosen.some(w=>w.id===id)?chosen:layout.members(front,new Set([id]));
      const result=layout.reorder(front,moving,before);if(result===front)return;
      checkpoint();config.widgets=result.reverse();changed();layers();bounds();
      $('layers').querySelector('[data-sort-id="'+id+'"] .tc-grip')?.focus({preventScroll:true});
    }
    const others=front.filter(w=>!chosen.includes(w));
    const first=front.findIndex(w=>chosen.includes(w));
    const last=front.length-1-front.slice().reverse().findIndex(w=>chosen.includes(w));
    const above=front[first-1],below=front[last+1];
    for(const [name,icon,dest,enabled] of [
      ['Move to front','⤒',others[0],above],['Move forward','↑',above,above],
      ['Move backward','↓',others[others.indexOf(below)+1],below],['Move to back','⤓',null,below]
    ])tool(order,name,icon,()=>reorder(selected,dest?.id),index<0||!enabled);
    front.forEach((w,i)=>{
      const row=element('div','tc-layer'),grip=element('button','btn tc-grip',String(i+1));
      row.dataset.sortId=w.id;row.dataset.search=(w.name+' '+labels[w.type]+' '+(w.text||'')).toLowerCase();
      grip.type='button';grip.title='Drag to reorder · '+(i+1)+' of '+front.length;grip.setAttribute('aria-label','Reorder widget '+w.name);
      const cell=element('div','tc-select-cell'),mark=element('input','form-check-input');
      mark.type='checkbox';mark.checked=chosen.includes(w);mark.setAttribute('aria-label','Include '+w.name+' in selection');
      mark.onchange=()=>{stopFollowing();toggleMember(w.id);if(selection().length>1)$('selection-caption').parentElement.open=true;};
      if(w.groupId)row.dataset.groupId=w.groupId;
      row.classList.toggle('tc-in-selection',mark.checked);
      grip.addEventListener('pointerdown',stopFollowing);cell.append(grip,mark);row.append(cell);
      const pick=tool(row,w.name,w.name,()=>{stopFollowing();select(w.id);});
      pick.onclick=e=>{stopFollowing();focusPart=null;if(e.shiftKey||e.ctrlKey||e.metaKey)toggleMember(w.id);else select(w.id);};
      pick.className='btn tc-layer-select '+(w.id===selected?'btn-primary':'btn-outline-secondary');
      pick.setAttribute('aria-pressed',String(w.id===selected));
      pick.append(element('small','',labels[w.type]+(w.groupId?' · '+(foldedGroups.has(w.groupId)?'Folded':'Group')+' '+(front.findIndex(m=>m.groupId===w.groupId)+1):'')+(w.hidden?' · Hidden':'')+(w.locked?' · Locked':'')));
      pick.prepend(TurtleWidgetLibrary.icon(element,w.type));
      if(w.x===0&&w.y===0&&w.w===config.width&&w.h===config.height){
        pick.append(element('small','',i===front.length-1?'Full panel · back':'Full panel'));
      }
      if($('layer-previews').checked){
        if(w.type==='image'&&w.image&&!previewPaused()&&!document.hidden){
          const thumb=element('img','tc-layer-thumb');
          thumb.alt='';thumb.loading='lazy';thumb.src=TurtleRenderer.imageURL(w.image)+'&thumb=1';
          thumb.onerror=()=>thumb.remove();pick.append(thumb);
        }
        const content=w.textTemplate||(['text','ticker'].includes(w.type)?w.text:'');
        if(content)pick.append(element('small','',content.slice(0,64)+(content.length>64?'…':'')));
      }
      pick.oncontextmenu=e=>{e.preventDefault();layerMenu([w]);};
      const switches=element('div','tc-layer-switches');row.append(switches);
      for(const [key,name,icon] of [['hidden',w.hidden?'Show':'Hide',w.hidden?'○':'●'],['locked',w.locked?'Unlock':'Lock',w.locked?'🔒':'🔓']]){
        const b=tool(switches,name+' '+w.name,icon,()=>{checkpoint();w[key]=!w[key];changed();bounds();layers();if(selected===w.id)properties();});
        b.setAttribute('aria-pressed',String(!!w[key]));b.dataset.toggle=key;
      }
      if(w.type==='scoreboard'||sectionNames(w)){
        const detail=element('details','tc-layer-parts small'),name=element('summary','','Text parts');
        detail.open=expandedParts.has(w.id);detail.append(name);
        detail.ontoggle=()=>{if(detail.isConnected){if(detail.open)expandedParts.add(w.id);else expandedParts.delete(w.id);}};
        for(const [part,title] of Object.entries(w.type==='scoreboard'?scoreTextSections:sectionNames(w))){
          tool(detail,'Edit '+title,title,()=>choosePart(w,part));
        }
        row.append(detail);
      }
      list.append(row);window.TurtleSort(grip,row,list,'vertical',reorder);
    });
    filterLayers();
  }
  function isOSFont(font){return /^os_/.test(font||'')||fontCatalog.some(f=>f.source==='Installed OS font'&&Object.values(f.styles).includes(font));}
  // Draw only the requested sample. Browsing a family list never loads the whole catalog.
  const fontShelf='tc-font-shelf-v1';
  function readShelf(){
    try{
      const {favorites,recent}=JSON.parse(localStorage.getItem(fontShelf));
      if([favorites,recent].every(a=>Array.isArray(a)&&a.every(k=>typeof k==='string')))return {favorites,recent};
    }catch(_){}
    return {favorites:[],recent:[]};
  }
  function saveShelf(value){try{localStorage.setItem(fontShelf,JSON.stringify(value));}catch(_){}}
  function fontBrowser(grid,items,current,style,choose){
    const box=element('details','tc-wide tc-font-browser');
    const query=element('input','form-control'),list=element('select','form-select');
    query.type='search';query.placeholder='Find a font';query.setAttribute('aria-label','Find a font family');
    list.size=5;list.setAttribute('aria-label','Browse matching fonts');
    const canvas=element('canvas','tc-font-demo'),note=element('div','small text-body-secondary'),buttons=element('div','tc-actions');
    canvas.width=176;canvas.height=30;canvas.hidden=true;
    box.append(element('summary','small fw-semibold','Find fonts and preview'),query,list,canvas,note,buttons);grid.append(box);
    const favorite=tool(buttons,'Toggle favorite font','Favorite',()=>{
      const shelf=readShelf(),key=list.value;
      shelf.favorites=shelf.favorites.includes(key)?shelf.favorites.filter(k=>k!==key):[key,...shelf.favorites];
      saveShelf(shelf);options(key);
    });
    const face=f=>f.styles[style]||f.styles.regular||Object.values(f.styles)[0];
    const apply=tool(buttons,'Apply previewed font','Use font',()=>{checkpoint();choose(face(items.find(f=>f.id===list.value)));});
    let generation=0;
    async function sample(){
      const token=++generation,entry=items.find(f=>f.id===list.value);
      favorite.disabled=apply.disabled=!entry;canvas.hidden=true;
      if(!entry){note.textContent='No matching families';return;}
      const saved=readShelf().favorites.includes(entry.id);
      favorite.textContent=saved?'★ Favorite':'☆ Favorite';favorite.setAttribute('aria-pressed',String(saved));
      const active=()=>token===generation&&box.open&&box.isConnected&&!document.hidden&&!disposed&&!previewPaused()&&$('show-preview').checked&&previewInView;
      note.textContent='Turn on the visible panel preview for a sample.';
      if(!active())return;
      const font=face(entry),w={type:'text',x:0,y:0,w:canvas.width,h:canvas.height,color:'#ecf6ff',font,fontSize:24,text:'Aa Gyp 12:34',textMetrics:'natural',textSizing:'fit',align:'center'};
      note.textContent='Loading sample…';
      try{
        await TurtleRenderer.load();
        if(!active())return;
        await TurtleRenderer.loadFonts({widgets:[w]});
        if(!active())return;
        TurtleRenderer.draw(canvas,{width:w.w,height:w.h,background:'#0c1623',brightness:100,widgets:[w]},Date.now()/1000,{},'UTC');
        canvas.hidden=false;note.textContent=entry.name+' · '+entry.source;
      }catch(_){if(active())note.textContent='Sample unavailable on this browser.';}
    }
    function options(preferred){
      const shelf=readShelf(),search=query.value.trim().toLowerCase();
      const order=[...new Set([...shelf.favorites,...shelf.recent,...items.map(f=>f.id)])];
      const choices=order.map(k=>items.find(f=>f.id===k)).filter(f=>f&&(f.name+' '+f.source).toLowerCase().includes(search));
      list.replaceChildren(...choices.map(f=>new Option((shelf.favorites.includes(f.id)?'★ ':shelf.recent.includes(f.id)?'Recent · ':'')+f.name,f.id)));
      list.selectedIndex=Math.max(0,choices.findIndex(f=>f.id===preferred));sample();
    }
    box.ontoggle=()=>{if(box.open)options(current.id);else ++generation;};
    query.oninput=()=>options(list.value);list.onchange=sample;
  }
  async function uploadFont(file){
    if(!file||!/[.](otf|ttf)$/i.test(file.name)||!file.size||file.size>4194304)throw Error('Choose a TTF or OTF up to 4 MiB.');
    let result={};
    for(let offset=0;offset<file.size;offset+=196608){
      if(previewPaused())throw Error('Font uploads pause during playback.');
      const bytes=new Uint8Array(await file.slice(offset,offset+196608).arrayBuffer());
      let raw='';
      for(let i=0;i<bytes.length;i+=8192)raw+=String.fromCharCode(...bytes.subarray(i,i+8192));
      result=await api('font_upload',{data:btoa(raw),offset,size:file.size,token:result.token});
    }
    fontCatalog=await api('font_catalog');TurtleRenderer.fontVersions(fontCatalog);
    properties();return {catalog:fontCatalog,font:result.font};
  }
  function fontControls(grid,w,key='font',title='Font family'){
    const family=fontCatalog.find(f=>Object.values(f.styles).includes(w[key]))||{id:w[key],name:fonts[w[key]]||w[key],source:'Saved pixel font',styles:{regular:w[key]}},items=fontCatalog.some(f=>f.id===family.id)?fontCatalog:[...fontCatalog,family],style=Object.keys(family.styles).find(k=>family.styles[k]===w[key])||'regular';
    if(w[key+'Missing']){
      const warning=element('div','tc-wide alert alert-warning p-2','Missing '+(w[key+'Family']||w[key+'Missing'])+' · showing '+family.name+'. Choose a replacement or restore the original font on FPP.');
      const accept=element('button','btn btn-sm btn-outline-secondary','Keep '+family.name);accept.type='button';
      accept.onclick=()=>{checkpoint();delete w[key+'Missing'];changed();properties();};warning.append(accept);grid.append(warning);
    }
    function choose(id){
      w[key]=id;delete w[key+'Missing'];
      const next=items.find(f=>Object.values(f.styles).includes(id));
      const shelf=readShelf();
      shelf.recent=[next.id,...shelf.recent.filter(id=>id!==next.id)].slice(0,5);saveShelf(shelf);
      w[key+'Family']=next.name;w[key+'Style']=Object.keys(next.styles).find(k=>next.styles[k]===id);
      changed();properties();
    }
    const view={font:family.id,fontStyle:style},labels={regular:'Regular',bold:'Bold',italic:'Italic',boldItalic:'Bold italic',beveled:'Beveled',mini:'Mini · 5 × 9'};
    const pick=field(grid,view,'font',title,'text',Object.fromEntries(items.map(f=>[f.id,f.name+' · '+(f.source==='Uploaded font'?'uploaded':f.source==='Installed OS font'?'OS font':'pixel')])),true);pick.dataset.prop=key;
    pick.addEventListener('change',()=>{const next=items.find(f=>f.id===view.font);choose(next.styles[style]||next.styles.regular||Object.values(next.styles)[0]);});
    if(Object.keys(family.styles).length>1){const face=field(grid,view,'fontStyle',family.source==='Installed OS font'?'Font style':'Pixel design / native grid','text',Object.fromEntries(Object.keys(family.styles).map(k=>[k,labels[k]||fonts[k]||k])),true);face.dataset.fontFor=key;face.addEventListener('change',()=>{choose(family.styles[view.fontStyle]);});}
    fontBrowser(grid,items,family,style,choose);
  }
  function field(grid,w,key,title,type='text',options=null,wide=false){
    const multiline=!options&&(key==='textTemplate'||key==='text'&&w.type!=='ticker');
    const label=element('label',wide?'tc-wide':''),input=element(options?'select':multiline?'textarea':'input',options?'form-select':'form-control');label.append(document.createTextNode(title));
    if(options)for(const [value,name] of Object.entries(options)){const o=element('option','',name);o.value=value;input.append(o);}
    else if(multiline){input.rows=3;input.maxLength=500;}else input.type=type;
    if(key==='scoreboardMessage')input.maxLength=100;
    if(key==='scoreboardVs')input.maxLength=32;
    if(key==='scoreboardSeparator')input.maxLength=12;
    if(key==='text')input.maxLength=w.type==='ticker'?6000:w.type?500:200;
    input.dataset.prop=key;input.value=w[key]??'';
    const numeric=()=>TurtleWidgetLibrary.bounds(key,w,config);
    const syncBounds=()=>{
      const {low,high,decimal}=numeric();
      input.min=low;input.max=high;input.step=decimal?'any':1;
    };
    if(type==='number'){syncBounds();input.addEventListener('focus',syncBounds);}
    if(key==='target'&&w.target){try{const p=window.TurtleRenderer.parts(window.TurtleRenderer.targetMillis(w.target,tz()),tz());input.value=p.year+'-'+String(p.month).padStart(2,'0')+'-'+String(p.day).padStart(2,'0')+'T'+String(p.hour).padStart(2,'0')+':'+String(p.minute).padStart(2,'0')+':'+String(p.second).padStart(2,'0');}catch(_){}}
    if(key==='target')input.step=1;
    input.addEventListener('focus',checkpoint,{once:true});
    input.addEventListener('input',()=>{
      if(type==='number'){
        if(input.value===''||!Number.isFinite(input.valueAsNumber))return;
        const {low,high,decimal}=numeric();
        w[key]=Math.max(low,Math.min(high,decimal?input.valueAsNumber:Math.round(input.valueAsNumber)));
      }else w[key]=key==='weekStart'?Number(input.value):input.value;
      changed();bounds();if(key==='name')layers();
    });
    if(type==='number')input.addEventListener('change',()=>{input.value=w[key]??'';syncBounds();});
    label.append(input);grid.append(label);
    const defaults=TurtleWidgetLibrary.resets;
    if(type==='number'&&Object.hasOwn(defaults,key)){
      const row=element('span','tc-adjust'),slider=element('input','form-range'),reset=element('button','btn btn-sm btn-outline-secondary','↺');
      slider.type='range';slider.min=input.min;slider.max=input.max;slider.step=input.step;
      slider.setAttribute('aria-label',title+' slider');
      const sync=()=>{slider.value=input.value||defaults[key];slider.disabled=input.disabled;};
      sync();input.addEventListener('input',sync);
      slider.onfocus=()=>checkpoint();
      slider.oninput=()=>{input.value=slider.value;input.dispatchEvent(new Event('input',{bubbles:true}));};
      reset.type='button';reset.title='Reset '+title+' to '+defaults[key];reset.setAttribute('aria-label',reset.title);
      reset.onclick=()=>{if(!input.disabled){checkpoint();slider.value=defaults[key];slider.oninput();}};
      const pair=element('div',label.className);
      label.replaceWith(pair);row.append(slider,reset);pair.append(label,row);
    }
    if(key==='scoreboardMessage'||key==='birthdayFormat'||key==='textTemplate'||key==='text'&&['text','ticker'].includes(w.type)){
      const variables=key==='scoreboardMessage'?['league','awayTeam','awayScore','homeTeam','homeScore','awayRecord','homeRecord','awayRank','homeRank',...Object.keys(gameRows).filter(key=>key!=='message')]:
        key==='birthdayFormat'?['name','age','days','date','value']:
        ['time','hour','hour24','minute','second','ampm','date','weekday','weekdayShort','monthName','monthShort','month','month2','day','day2','year','year2',
         'temp','weather','wind','humidity','tempValue','tempUnit','windValue','windUnit','humidityValue','humidityUnit','location'];
      if(w.type==='tune')variables.unshift('label','station','band');
      if(key==='textTemplate')variables.unshift('value');
      const menu=element('select','form-select tc-wide'),hint=element('small','tc-wide text-warning');
      menu.setAttribute('aria-label','Insert variable');menu.append(new Option('Insert variable…',''));
      for(const name of variables)menu.append(new Option('{'+name+'}',name));
      const validate=()=>{const unknown=[...input.value.matchAll(/\{(\w+)\}/g)].filter(m=>!variables.some(name=>name.toLowerCase()===m[1].toLowerCase()));hint.hidden=!unknown.length;hint.textContent=unknown.length?'Unknown variable '+unknown[0][0]:'';};
      menu.onchange=()=>{if(!menu.value)return;const token='{'+menu.value+'}';menu.value='';if(input.value.length+token.length-(input.selectionEnd-input.selectionStart)>input.maxLength)return;input.focus();input.setRangeText(token,input.selectionStart,input.selectionEnd,'end');input.dispatchEvent(new Event('input',{bubbles:true}));};
      grid.append(menu,hint);input.addEventListener('input',validate);validate();
      if(!['birthdayFormat','scoreboardMessage'].includes(key)){
        const preview=element('output','small tc-wide text-body-secondary');
        preview.id='tc-resolved-text';preview.style.whiteSpace='pre-wrap';preview.style.overflowWrap='anywhere';
        grid.append(preview);
      }
    }
    return input;
  }
  function check(container,w,key,title,rebuild=false){const label=element('label','tc-check'),input=element('input','form-check-input');input.type='checkbox';input.dataset.prop=key;input.checked=!!w[key];input.addEventListener('change',()=>{checkpoint();w[key]=input.checked;changed();if(rebuild)properties();bounds();});label.append(input,document.createTextNode(title));container.append(label);return input;}
  function imageOptions(select,value){
    select.replaceChildren();const none=element('option','', 'None · use background color');none.value='';select.append(none);
    for(const im of live.images||[]){const o=element('option','',im.name+' · '+im.width+' × '+im.height+(im.animation?' · GIF · '+im.animation.frames+' frames':''));o.value=im.id;select.append(o);}
    if(value&&!(live.images||[]).some(im=>im.id===value)){const o=element('option','', 'Missing uploaded image');o.value=value;select.append(o);}select.value=value||'';
  }
  let mediaBrowser;
  function imageLibrary(){mediaBrowser?.refresh();}
  function mediaUses(file){
    storeScene();
    const scenes=[];
    for(const s of config.scenes){
      const names=s.backgroundImage===file.id?['Background']:[];
      for(const w of s.widgets){
        if(file.kind==='video'?w.videoFile===file.id:(w.image===file.id||w.fallbackImage===file.id))names.push(w.name||labels[w.type]);
        for(const item of w.celebrationCustom?.widgets||[])if(item.image===file.id||item.fallbackImage===file.id)names.push((w.name||labels[w.type])+' / '+(item.name||'Celebration'));
      }
      if(names.length)scenes.push(s.name+' — '+names.join(', '));
    }
    return scenes;
  }
  function useMedia(file,background){
    const video=file.kind==='video',type=video?'video':'image',key=video?'videos':'images';
    live[key]=[...(live[key]||[]).filter(x=>x.id!==file.id),file];
    if(background){checkpoint();config.backgroundImage=file.id;}
    else{
      if(current()?.type!==type){
        const before=current();addWidget(type);if(current()===before||current()?.type!==type)return;
      }else checkpoint();
      if(video){Object.assign(current(),{videoFile:file.id,videoSource:'file',videoLive:false});}
      else{current().image=file.id;current().celebrationTeamLogo=false;}
    }
    imageKey='';changed();settings();properties();draw();$('workspace').scrollIntoView({block:'start'});
  }
  function replaceMedia(old,next){
    if(old.id===next.id||((old.kind==='video')!==(next.kind==='video')))return false;
    const where=mediaUses(old);
    if(!where.length)throw new Error('This layout no longer uses '+old.name+'.');
    if(!confirm('Replace '+old.name+' with '+next.name+' in '+where.length+' scene(s)? Review the layout and save to apply. The old file will stay in the library.'))return false;
    checkpoint();
    const video=old.kind==='video',key=video?'videos':'images';
    live[key]=[...(live[key]||[]).filter(item=>item.id!==next.id),next];
    for(const scene of config.scenes){
      if(!video&&scene.backgroundImage===old.id)scene.backgroundImage=next.id;
      for(const w of scene.widgets){
        if(video){if(w.videoFile===old.id)w.videoFile=next.id;continue;}
        if(w.image===old.id)w.image=next.id;
        if(w.fallbackImage===old.id)w.fallbackImage=next.id;
        for(const child of w.celebrationCustom?.widgets||[]){
          if(child.image===old.id)child.image=next.id;
          if(child.fallbackImage===old.id)child.fallbackImage=next.id;
        }
      }
    }
    bindScene();imageKey='';changed();settings();properties();bounds();draw();
    message('Replaced media in '+where.length+' scene(s). Save to apply or Undo to restore the earlier choice.');
    return true;
  }
  async function updateMedia(file,changes){
    const result=await api('edit_media',{kind:file.kind,id:file.id,...changes});
    Object.assign(file,result);
    const item=(file.kind==='video'?live.videos:live.images)?.find(a=>a.id===file.id);
    if(item)Object.assign(item,result);
    if(changes.name){settings();properties();}
  }
  async function removeMedia(file){
    if(mediaUses(file).length)throw new Error('Remove this file from the layout and save before deleting it.');
    const video=file.kind==='video';
    await api(video?'delete_video':'delete_image',{id:file.id});
    const key=video?'videos':'images';live[key]=live[key].filter(item=>item.id!==file.id);
    settings();properties();imageKey='';draw();
  }
  function encodeBytes(bytes){let binary='';for(let i=0;i<bytes.length;i+=32768)binary+=String.fromCharCode(...bytes.subarray(i,i+32768));return btoa(binary);}
  async function uploadBytes(bytes,name,animation=null,rendering=$('gif-rendering').value,progress=()=>{}){
    let token='';
    try{
      const size=bytes.size??bytes.length;
      const upload=await api('begin_image',{size,name,width:config.width,height:config.height,animation,rendering,fps:Math.max(5,config.animationFPS)||2});token=upload.token;
      for(let offset=0;offset<size;offset+=upload.chunkBytes){
        if(disposed)throw new Error('Image upload cancelled.');
        const end=Math.min(size,offset+upload.chunkBytes);
        const chunk=bytes instanceof Blob?new Uint8Array(await bytes.slice(offset,end).arrayBuffer()):bytes.subarray(offset,end);
        $('upload-status').textContent='Uploading '+Math.round(offset/size*100)+'%…';
        await api('image_part',{token,offset,data:encodeBytes(chunk)});progress(95*end/size);
      }
      $('upload-status').textContent='Preparing animation for the panel…';let state=await api('finish_image',{token}),start=Date.now();
      while(state.state!=='done'){
        if(state.state==='error')throw new Error(state.error||'Could not prepare that animation.');
        if(disposed||Date.now()-start>120000)throw new Error('Image preparation timed out. Try a smaller GIF.');
        await new Promise(resolve=>setTimeout(resolve,600));state=await api('image_upload',{token});
      }return state.result;
    }catch(e){if(token)await api('cancel_image',{token}).catch(()=>{});throw e;}
  }
  async function uploadPicture(file,progress){
      const gif=file.type==='image/gif'||/\.gif$/i.test(file.name);
      if(!gif&&!['image/png','image/jpeg','image/webp'].includes(file.type))throw new Error('Choose a PNG, JPEG, WebP or GIF image.');
      if(file.size>(gif?8:20)*1024*1024)throw new Error(gif?'Choose a GIF smaller than 8 MB.':'Choose an image smaller than 20 MB.');
      let im;
      if(gif)im=await uploadBytes(file,file.name,null,$('gif-rendering').value,progress);
      else{
        $('upload-status').textContent='Resizing in your browser…';
        progress(15);const bitmap=await createImageBitmap(file);const factor=Math.min(1,1024/bitmap.width,1024/bitmap.height,Math.sqrt(65536/(bitmap.width*bitmap.height)));
        const c=document.createElement('canvas');c.width=Math.max(1,Math.floor(bitmap.width*factor));c.height=Math.max(1,Math.floor(bitmap.height*factor));c.getContext('2d').drawImage(bitmap,0,0,c.width,c.height);bitmap.close();
        const data=c.toDataURL('image/png').split(',')[1];if(data.length>470000)throw new Error('Image is still too large. Try a smaller or simpler image.');
        $('upload-status').textContent='Uploading '+c.width+' × '+c.height+'…';progress(60);im=await api('upload_image',{data,name:file.name});
      }
      live.images=[...(live.images||[]).filter(i=>i.id!==im.id),im];
      return {...im,kind:im.animation?'gif':'image'};
  }
  async function uploadClip(file,progress){
    if(file.size>TurtleBackup.maxClip)throw Error('Video exceeds the project archive format. Use a shared FPP video.');
    const {token}=await api('begin_video',{name:file.name,size:file.size});
    try{
      for(let offset=0;offset<file.size;offset+=98304){
        if(disposed||previewPaused())throw new Error('Video upload cancelled on page exit or show start.');
        const chunk=new Uint8Array(await file.slice(offset,offset+98304).arrayBuffer());
        await api('video_part',{token,offset,data:encodeBytes(chunk)});
        progress(95*(offset+chunk.length)/file.size);
      }
      const result=await api('finish_video',{token});
      live.videos=result.files;
      return {id:result.id,...result.files.find(v=>v.id===result.id),kind:'video',duplicate:result.duplicate};
    }catch(error){await api('cancel_video',{token}).catch(()=>{});throw error;}
  }
  async function uploadFiles(files){
    const input=$('upload'),status=$('upload-status'),log=$('upload-log'),total=$('upload-total');
    if(!files.length||input.disabled)return;
    input.disabled=true;log.replaceChildren();total.hidden=false;total.max=files.length;total.value=0;
    let done=0,duplicates=0,summary='';
    const target=current();
    try{
      for(const [index,file] of files.entries()){
        if(disposed)break;
        const row=element('div','tc-actions'),meter=element('progress'),note=element('span','',file.name);
        meter.max=100;meter.value=0;meter.setAttribute('aria-label','Upload '+file.name);row.append(note,meter);log.append(row);
        const progress=n=>{meter.value=n;total.value=index+n/100;};
        try{
          const video=file.type.startsWith('video/')||/\.(mp4|webm|mkv|mov|avi|m4v|ts)$/i.test(file.name);
          status.textContent='Uploading '+(index+1)+' of '+files.length+'…';
          const item=await (video?uploadClip:uploadPicture)(file,progress);
          if(item.duplicate)duplicates++;
          if(files.length===1&&target&&target===current()&&target.type===(video?'video':'image')){
            checkpoint();
            if(video){target.videoFile=item.id;target.videoSource='file';target.videoLive=false;}
            else target.image=item.id;
            changed();
          }
          done++;summary='Uploaded '+item.name+(item.duplicate?' · reused existing file':'')+(item.animation?' · animated GIF · '+item.animation.frames+' prepared frames'+(item.trimmed?' · capped clip':''):'');
          note.textContent=item.duplicate?file.name+' · already in library as '+item.name:file.name+' · ready';
          if(files.length===1)row.remove();
        }catch(error){
          note.textContent=file.name+' · '+(error.message||'Cannot decode this file.');note.classList.add('text-danger');
        }finally{progress(100);meter.remove();}
      }
      status.textContent=files.length===1&&done===1?summary:done+' of '+files.length+' ready · '+duplicates+' reused · '+(files.length-done)+' failed';
      if(done){imageLibrary();settings();properties();draw();schedulePreview();}
    }finally{input.value='';input.disabled=false;total.hidden=true;}
  }
  function teamFavorites(source){
    return Object.fromEntries(Object.keys(leagueNames).map(k=>{
      const ids=source?source[k]:TurtleTeams.read(k,'favorites');
      return [k,Array.isArray(ids)?[...new Set(ids.filter(id=>typeof id==='string'&&/^[0-9]{1,8}$/.test(id)))].slice(0,24):[]];
    }));
  }
  async function backupProject(){
    if(customSession)throw Error('Finish editing the celebration first.');
    if(previewPaused())throw Error('Backups are paused during playback.');
    storeScene();$('backup').disabled=true;
    try{
      const done=await TurtleBackup.save(clone(config),teamFavorites(),(name,args)=>{
        if(previewPaused()||disposed)throw Error('Backup interrupted by show or page change.');
        return api(name,args);
      },(i,n)=>message('Packing file '+i+' of '+n+'…'));
      if(done)message('Backup prepared. Keep it private. It includes your settings and uploaded media used in this project. Verified DejaVu files are included when available. Other fonts, shared FPP videos and streams remain linked.');
    }finally{$('backup').disabled=false;}
  }
  async function exportLayout(){
    storeScene();const exported=clone(config),ids=[...new Set(config.scenes.flatMap(s=>[s.backgroundImage,...s.widgets.flatMap(w=>[w.image,w.fallbackImage,...(w.celebrationCustom?.widgets||[]).flatMap(a=>[a.image,a.fallbackImage])])]).filter(Boolean))];
    exported.assets=[];for(const id of ids)exported.assets.push(await api('export_image',{id}));
    const url=URL.createObjectURL(new Blob([JSON.stringify(exported,null,2)+'\n'],{type:'application/json'})),a=element('a');a.href=url;a.download='Turtle_Clock_Layout.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  async function importLayout(){
    const input=$('import'),file=input.files[0];if(!file||input.disabled)return;
    // Detach the selection immediately. The same file must be selectable again
    // even when the previous dialog's close event runs on a later task.
    input.value='';input.disabled=true;
    const project=window.TurtleImport;
    try{
      if(customSession)throw new Error('Finish editing the celebration first.');
      const archive=/\.tar$/i.test(file.name);
      if(!archive&&file.size>32*1024*1024)throw new Error('Layout JSON exceeds 32 MiB. Use a project backup for large media.');
      const bundle=archive?await TurtleBackup.read(file):null;
      const raw=bundle?.raw??JSON.parse(await file.text());
      if(!raw||typeof raw!=='object'||Array.isArray(raw))throw new Error('Choose a layout JSON object.');
      const assets=raw.assets??[];
      if(!Array.isArray(assets)||assets.length>3200)throw new Error('Invalid image bundle.');
      delete raw.assets;raw.storageReserveMiB=config.storageReserveMiB;
      const conflicts=project.sync(raw),incoming=await api('validate',{config:raw});
      const used=TurtleBackup.references(incoming).videos;
      const videos=(bundle?.videos||[]).filter(v=>used.has(v.id));
      const media={...live,videos:[...(live.videos||[]),...videos]};
      const report=project.inspect(incoming,raw,assets,media,conflicts,TurtleWidgetLibrary.knownFields());
      report.clips=videos.length;report.faces=bundle?.fonts?.length||0;
      const favorites=teamFavorites(bundle?.favorites||{});
      report.favorites=Object.values(favorites).some(ids=>ids.length);
      const decision=await project.review(incoming,config,report,fontCatalog);
      if(!decision)return;
      storeScene();
      const source=JSON.stringify(config),first=decision.mode==='merge'?config.scenes.length:0;
      // Check scaled geometry, birthdays and combined limits before any writes.
      const combined=project.combine(config,incoming,decision.mode,decision.actions,$('resize-mode').value);
      const draft=await api('validate',{config:combined}),map=new Map();
      for(const [index,im] of report.embedded.entries()){
        message('Importing image '+(index+1)+' of '+report.embedded.length+'…');
        const bytes=im.data instanceof Blob?new Uint8Array(await im.data.arrayBuffer()):null;
        const uploaded=im.animation?await uploadBytes(bytes||Uint8Array.from(atob(im.data),ch=>ch.charCodeAt(0)),im.name,im.animation,im.rendering||'smooth'):await api('upload_image',{data:bytes?encodeBytes(bytes):im.data,name:im.name,rendering:im.rendering||'smooth'});
        map.set(im.id,uploaded.id);
        live.images=[...(live.images||[]).filter(i=>i.id!==uploaded.id),uploaded];
      }
      for(const [i,clip] of videos.entries()){
        if(previewPaused())throw Error('Video restore is paused during playback.');
        const name=clip.name.toLowerCase().endsWith(clip.ext)?clip.name:clip.name+clip.ext;
        const result=await uploadClip(new File([clip.file],name),n=>message('Restoring video '+(i+1)+' of '+videos.length+' · '+Math.round(n)+'%'));
        if(result.id!==clip.id)throw Error('The restored video does not match the backup.');
      }
      project.remap(draft.scenes.slice(first),map);project.sync(draft);
      const next=await api('validate',{config:draft});
      storeScene();
      if(customSession||JSON.stringify(config)!==source)throw new Error('The open layout changed during import. Your edits are intact. Review the import again.');
      checkpoint();useConfig(next);selected='';changed();settings();sceneTabs();imageLibrary();layers();properties();bounds();
      if(decision.favorites){
        for(const [league,ids] of Object.entries(favorites)){
          const old=TurtleTeams.read(league,'favorites');
          for(const id of ids.filter(k=>!old.includes(k)).slice(0,Math.max(0,24-old.length)).reverse())TurtleTeams.remember(league,'favorites',id);
        }
      }
      // An overlapping status poll must not erase the confirmation before it can be read.
      importNoticeUntil=performance.now()+3500;
      message('Layout imported · '+incoming.scenes.length+' scenes '+(first?'merged':'loaded')+' and '+map.size+' images. Review the result and save to apply it.');
    }finally{input.disabled=false;}
  }
  const leagueNames={nfl:'NFL',ncaaf:'College football',nba:'NBA',nhl:'NHL',mlb:'MLB · Baseball'};
  const sportEvents={nfl:{score:'Any score (fallback)',touchdown:'Touchdown',fieldGoal:'Field goal',extraPoint:'Extra point',safety:'Safety',win:'Win'},ncaaf:{score:'Any score (fallback)',touchdown:'Touchdown',fieldGoal:'Field goal',extraPoint:'Extra point',safety:'Safety',win:'Win'},nba:{score:'Any score (fallback)',twoPointer:'Two-pointer',threePointer:'Three-pointer',freeThrow:'Free throw',win:'Win'},nhl:{score:'Any score (fallback)',goal:'Goal',win:'Win'},mlb:{score:'Any score (fallback)',run:'Run',homeRun:'Home run',win:'Win'}};
  let sportsBusy=false,sportsLast=0,sportsSelection='',sportsFetchTimer=null,logoKey='';const sportsActionsOpen=new Set();
  function isSports(w){return w&&(w.type==='scoreboard'||(w.type==='ticker'&&w.source==='espn'));}
  function ballLeague(w){return w?.type==='countdown'&&w.countdownPreset==='newyear'?w.newYearLeague:'';}
  function sportsLeagues(w){return w.type==='scoreboard'?[w.scoreboardLeague]:w.leagues;}
  async function warmSports(manual=false){
    if(!document.hidden&&!previewPaused()&&!disposed)for(const el of $('properties').querySelectorAll('[data-catalog]'))if(!catalogRequests.has(el.dataset.catalog)&&Date.now()>=(catalogRetry.get(el.dataset.catalog)||0))void el.retryCatalog();
    const w=current();if(!isSports(w)||sportsBusy||disposed||document.hidden||!manual&&(!previewInView||!$('show-preview').checked||previewPaused()))return;
    const leagues=sportsLeagues(w),signature=JSON.stringify([w.id,leagues,w.scoreboardTeam,w.scoreboardGame]),at=Date.now()/1000;
    const due=leagues.some(l=>!Object.hasOwn(live.sports||{},l)||at>=(live.sportsPolling?.leagues?.[l]||((live.sportsUpdated?.[l]||0)+30)));
    // Saved, running scenes are already refreshed by the player. Poll
    // their snapshots without posting the full layout back to FPP.
    if(!manual&&!dirty&&config.enabled&&sceneCurrent()?.enabled&&!w.hidden&&leagues.every(l=>live.sportsPolling?.leagues?.[l]))return;
    if(!manual&&signature===sportsSelection&&(!due||at-sportsLast<10))return;
    sportsSelection=signature;sportsLast=at;sportsBusy=true;storeScene();refreshSportsPanels();
    try{
      const r=await api('sports',{config,force:manual});live.sports=r.scores;live.sportsUpdated=r.updated;live.sportsPolling=r.polling;live.sportsBusy=r.busy;live.teamLogos=r.logos;live.sportsFetchError=r.error||'';
      draw();refreshSportsPanels();
      if(r.busy||r.requested){clearTimeout(sportsFetchTimer);sportsFetchTimer=setTimeout(()=>{if(!disposed&&!document.hidden)poll();},1200);}
    }catch(e){live.sportsFetchError=e.message;refreshSportsPanels();}finally{sportsBusy=false;refreshSportsPanels();}
  }
  function gameLabel(g){return g.away.name+' '+(g.state==='pre'?'@':g.away.score+' –')+' '+g.home.name+(g.state==='pre'?'':' '+g.home.score)+' · '+(g.state==='post'?'FINAL':g.detail||'UPCOMING');}
  function teamHistory(w,target){
    if(!target)return;
    const p=live.sports?._teams?.[w.scoreboardLeague]?.[w.scoreboardTeam];
    if(!p||w.scoreboardStreaming&&w.scoreboardDelay){target.textContent='';return;}
    const date=s=>new Date(s).toLocaleDateString('en-US',{timeZone:tz()});
    target.textContent=[p.season,p.seasonType||p.seasonComplete&&'Season complete',
      p.opener&&'Opener '+date(p.opener.date)+' vs '+p.opener.opponent,
      p.lastGame&&'Previous result '+date(p.lastGame.date)+' · '+p.lastGame.result].filter(Boolean).join(' · ');
  }
  function refreshSportsPanels(){
    const w=current();
    if(ballLeague(w)){
      teamBadges.refresh();
      const status=$('properties').querySelector('[data-ball-status]');
      if(status)status.textContent=live.teamLogos?.[w.newYearLeague+'_'+w.newYearTeam]?'Logo ready':'Using the crystal ball until the logo is available.';
      return;
    }
    if(!isSports(w))return;const box=$('properties').querySelector('.tc-sports');if(!box||box.dataset.widget!==w.id)return;
    const leagues=sportsLeagues(w),status=box.querySelector('[data-sports-status]'),at=Date.now()/1000;
    teamBadges.refresh();
    teamHistory(w,box.querySelector('[data-team-history]'));
    const location=box.querySelector('[data-game-weather]');
    if(location){
      const game=TurtleRenderer.scoreboardGame(w,live.sports||{},at);
      const info=game?.info||{},row=live.sports?._venue?.[w.id];
      const weather=row&&game&&['id','state','date'].every(k=>row[k]===game[k])&&row.info;
      const parts=[info.venue,info.city,info.venueRegion].filter(Boolean);
      if(w.scoreboardOutdoor!==true)parts.push('ESPN weather only');
      else if(game?.state==='post')parts.push('Game over');
      else if(weather){
        parts.push(weather.weatherSource==='city'?'City estimate':'Venue coordinates');
        parts.push((weather.weatherStale?'Stale · ':'')+(game.state==='pre'?'Forecast ':'')+
          (w.scoreboardCelsius?Math.round((weather.tempF-32)*5/9)+'°C':weather.tempF+'°F')+' '+(weather.weather||''));
        if(weather.weatherAt)parts.push('Checked '+new Date(weather.weatherAt*1000).toLocaleTimeString());
      }else parts.push(game?'No outdoor reading yet':'Waiting for game location');
      location.textContent=parts.join(' · ');
    }
    if(status){
      const time=value=>new Date(value*1000).toLocaleTimeString([],{hour:'numeric',minute:'2-digit',second:'2-digit'});
      const game=w.type==='scoreboard'?TurtleRenderer.scoreboardGame(w,live.sports||{},at):null;
      status.textContent=leagues.map(l=>{
        const stamp=live.sportsUpdated?.[l],next=live.sportsPolling?.leagues?.[l],error=live.sportsPolling?.errors?.[l];
        if(error)return error;
        const label=leagueNames[l]+' · ';
        if(!stamp)return label+(sportsBusy||live.sportsBusy?'Loading scores…':'Waiting for score data.');
        const parts=['ESPN checked '+time(stamp)];
        const held=game&&live.sportsPolling?.unchangedSeconds?.[l]?.[game.id];
        if(game?.stale)parts.push('Stale game data');
        else if(held>=30&&game.state==='in'&&!(w.scoreboardStreaming&&w.scoreboardDelay))parts.push('Scoreboard unchanged for '+held+'s');
        if(next>at)parts.push('Next check '+time(next));
        return label+parts.join(' · ');
      }).join(' | ')+(live.sportsFetchError?' · '+live.sportsFetchError:'');
    }
    if(w.type==='ticker')for(const list of box.querySelectorAll('[data-live-games]')){
      const league=list.dataset.liveGames,games=(live.sports?.[league]||[]).filter(g=>g.state==='in'||(w.selectedGames?.[league]||[]).includes(g.id)),picks=w.selectedGames?.[league]||[],key=JSON.stringify([games,picks,w.teams?.[league],w.includeLive]);if(list.dataset.key===key)continue;list.dataset.key=key;list.replaceChildren();
      if(!games.some(g=>g.state==='in'))list.append(element('p','small text-body-secondary','No live games in the latest scoreboard.'));
      const ids=new Set(games.map(g=>g.id));for(const id of picks)if(!ids.has(id))games.push({id,missing:true});
      for(const g of games){const label=element('label','tc-check small'),input=element('input','form-check-input');input.type='checkbox';input.dataset.game=g.id;input.dataset.gameLeague=league;input.checked=picks.includes(g.id);const favorite=!g.missing&&(w.teams?.[league]||[]).some(id=>[g.home.id,g.away.id].includes(id));label.append(input,document.createTextNode(g.missing?'Saved game '+g.id+' · no longer in scoreboard':gameLabel(g)+(favorite?' · favorite':w.includeLive&&g.state==='in'?' · included live':'')));list.append(label);input.addEventListener('change',()=>{checkpoint();w.selectedGames=w.selectedGames||{};w.selectedGames[league]=input.checked?[...picks,g.id]:picks.filter(id=>id!==g.id);changed();refreshSportsPanels();});}
    }
    const select=box.querySelector('[data-prop="scoreboardGame"]');if(select){const games=live.sports?.[w.scoreboardLeague]||[],key=JSON.stringify([games,w.scoreboardTeam,w.scoreboardGame]);if(select.dataset.key!==key){select.dataset.key=key;select.replaceChildren();const option=element('option','','Automatic · follow team, final for 24h, then next game');option.value='';select.append(option);for(const g of games){if(w.scoreboardTeam&&![g.home.id,g.away.id].includes(w.scoreboardTeam)&&g.id!==w.scoreboardGame)continue;const o=element('option','',gameLabel(g));o.value=g.id;select.append(o);}if(w.scoreboardGame&&!games.some(g=>g.id===w.scoreboardGame)){const o=element('option','','Saved game '+w.scoreboardGame);o.value=w.scoreboardGame;select.append(o);}select.value=w.scoreboardGame;}}
  }
  function sportsFooter(box){
    const status=element('p','small text-body-secondary mt-2');status.dataset.sportsStatus='';status.setAttribute('role','status');box.append(status);
    const refresh=element('button','btn btn-outline-secondary mt-2','Refresh ESPN scores');refresh.type='button';refresh.addEventListener('click',()=>warmSports(true));box.append(refresh);
    box.append(element('p','small text-body-secondary','Live scoreboard scenes check every 15 seconds; text tickers every 30 seconds. Daily rollover and scheduled checks find new games, with faster checks near kickoff. Final results keep their finish time and stop frequent polling.'));
    refreshSportsPanels();queueMicrotask(()=>warmSports());
  }
  const teamBadges=TurtleTeams.badges({api,element,available:()=>live.teamLogos||{},
    requested:(league,ids)=>{
      const w=current();
      if(!disposed&&!document.hidden&&ballLeague(w)===league&&ids.has(w.newYearTeam)){
        clearTimeout(pollTimer);pollTimer=setTimeout(poll,1200);
      }
    },
    active:()=>!disposed&&!document.hidden&&!previewPaused()});
  const catalogRequests=new Map(),catalogRetry=new Map();
  function refreshTeams(league){
    return ()=>action(async()=>{
      if(previewPaused()||document.hidden||disposed)return;
      if(catalogRequests.has(league))return;
      const task=api('teams',{league,refresh:true}).then(teams=>teamCatalog[league]=teams);
      catalogRequests.set(league,task);
      try{
        await task;catalogRetry.delete(league);
        if(ballLeague(current())===league||(isSports(current())&&sportsLeagues(current()).includes(league)))properties();
      }finally{catalogRequests.delete(league);}
    });
  }
  function withCatalog(league,target,ready){
    if(teamCatalog[league]){ready(teamCatalog[league]);return;}
    target.dataset.catalog=league;
    const load=async()=>{
      if(disposed||!target.isConnected||document.hidden||previewPaused()){
        target.textContent='Team search paused';return;
      }
      if(Date.now()<(catalogRetry.get(league)||0)){target.textContent='Teams unavailable · retrying shortly';return;}
      target.textContent='Looking up '+leagueNames[league]+' teams…';
      if(!catalogRequests.has(league)){
        catalogRequests.set(league,api('teams',{league}).then(teams=>teamCatalog[league]=teams).finally(()=>catalogRequests.delete(league)));
      }
      try{
        const teams=await catalogRequests.get(league);
        if(!target.isConnected||disposed)return;
        delete target.dataset.catalog;target.replaceChildren();ready(teams);
      }catch(err){
        catalogRetry.set(league,Date.now()+60000);
        if(target.isConnected){
          target.textContent=err.message+' ';
          tool(target,'Retry team lookup','Retry',refreshTeams(league));
        }
      }
    };
    target.retryCatalog=load;queueMicrotask(load);
  }
  function newYearBallPicker(w,wrap){
    const grid=element('div','tc-prop-grid mt-2');wrap.append(grid);
    const options={'':'Crystal ball'};
    for(const [league,name] of Object.entries(leagueNames))options[league]=name+' team logo';
    const source=field(grid,w,'newYearLeague','New Year ball','text',options,true);
    // Team IDs can refer to different clubs in different leagues.
    source.addEventListener('input',()=>{w.newYearTeam='';w.newYearTeamName='';},{capture:true});
    source.addEventListener('change',properties);
    const league=ballLeague(w);
    if(!league)return;
    if(w.newYearLogoFireworks==null)w.newYearLogoFireworks=true;
    const sparkControl=element('div','tc-wide');grid.append(sparkControl);
    check(sparkControl,w,'newYearLogoFireworks','Team logo fireworks').disabled=w.newYearAnimation===false;
    const selected=w.newYearTeam||'';
    let card;
    if(selected){
      card=element('div','tc-followed-team tc-wide');
      const name=element('div'),status=element('div','small text-body-secondary');
      status.dataset.ballStatus='';status.setAttribute('role','status');
      name.append(element('strong','',w.newYearTeamName||'Team '+selected),status);
      card.append(name);grid.append(card);refreshSportsPanels();
    }
    const details=element('details','tc-wide');
    details.open=!selected;
    details.append(element('summary','',selected?'Change team':'Choose a team'));
    const holder=element('div','mt-2');details.append(holder);grid.append(details);
    const cached=selected&&live.teamLogos?.[league+'_'+selected];
    function showBadge(team){
      const badge=element('div');card.prepend(badge);
      teamBadges.add(badge,league,team,true,true);
    }
    if(cached)showBadge({id:selected});
    const populate=()=>withCatalog(league,holder,teams=>{
      if(card&&!cached)showBadge(teams.find(t=>t.id===selected)||{id:selected});
      const search=element('input','form-control');
      search.type='search';search.placeholder='Search by team, city or abbreviation';
      search.maxLength=70;search.setAttribute('aria-label','Find a New Year team');
      holder.append(search);
      const select=element('select','form-select mt-1');select.dataset.prop='newYearTeam';
      select.setAttribute('aria-label','Team logo');holder.append(select);
      const choose=id=>{
        if(id===selected)return;
        checkpoint();
        w.newYearTeam=id;w.newYearTeamName=teams.find(t=>t.id===id)?.name||'';
        TurtleTeams.remember(league,'recent',id);
        changed();properties();
      };
      select.onchange=()=>choose(select.value);
      TurtleTeams.results({element,box:holder,teams,league,search,logos:teamBadges,select,choose,
        location:()=>config.weather,refresh:refreshTeams(league),emptyLabel:'Choose a team',chosenLabel:'Selected',
        selected:id=>id===undefined?selected:id===selected,selectedName:w.newYearTeamName||'Team '+selected});
    });
    // No league lookup or search list for an already cached team until
    // the editor actually opens Change team.
    if(!cached)populate();
    else details.ontoggle=()=>{if(details.open){details.ontoggle=null;populate();}};
  }
  function followPicker(w,grid){
    const league=w.scoreboardLeague,holder=element('div','tc-wide'),t=TurtleTeams;
    const choices={'':'Any team'};
    if(w.scoreboardTeam)choices[w.scoreboardTeam]=w.scoreboardProfile?.name||w.scoreboardTeamLabel||'Saved team '+w.scoreboardTeam;
    grid.append(holder);
    const pick=field(grid,w,'scoreboardTeam','Follow team','text',choices,true);
    function saveIdentity(team){
      if(team)w.scoreboardProfile={league,id:team.id,name:team.name,shortName:team.shortName||'',abbreviation:team.abbreviation,color:team.color,alternateColor:team.alternateColor};
    }
    pick.addEventListener('change',()=>{
      delete w.scoreboardProfile;
      saveIdentity(teamCatalog[league]?.find(team=>team.id===w.scoreboardTeam));
      t.remember(league,'recent',w.scoreboardTeam);
      w.scoreboardGame='';if(!w.scoreboardTeam&&w.scoreboardActionTeam==='follow')w.scoreboardActions=false;
      protectTeamScene(w);changed();properties();
    });
    withCatalog(league,holder,teams=>{
      const search=element('input','form-control');search.type='search';search.placeholder='Find by team, city or abbreviation';search.maxLength=70;search.setAttribute('aria-label','Find a team');
      holder.replaceChildren(search);
      const selectedTeam=teams.find(team=>team.id===w.scoreboardTeam);
      if(selectedTeam&&(!w.scoreboardProfile||!w.scoreboardProfile.color)){saveIdentity(selectedTeam);draw();}
      if(selectedTeam){
        const card=element('div','tc-followed-team');
        teamBadges.add(card,league,selectedTeam,true);
        const name=element('div');name.append(element('strong','',selectedTeam.name));
        const history=element('div','small text-body-secondary');history.dataset.teamHistory='';name.append(history);
        card.append(name);holder.prepend(card);teamHistory(w,history);
      }
      const results=element('div');holder.append(results);
      const fill=t.results({element,box:results,teams,league,search,logos:teamBadges,
        location:()=>config.weather,refresh:refreshTeams(league),select:pick,selected:id=>id===undefined?w.scoreboardTeam:w.scoreboardTeam===id,
        selectedName:selectedTeam?.name||choices[w.scoreboardTeam],
        choose:id=>{
          pick.value=id;pick.dispatchEvent(new Event('input'));pick.dispatchEvent(new Event('change'));
        }});
      if(selectedTeam){
        const favorite=tool(holder,'Toggle favorite for '+selectedTeam.name,'',()=>{t.remember(league,'favorites',selectedTeam.id);refresh();fill();});
        function refresh(){const active=t.read(league,'favorites').includes(selectedTeam.id);favorite.textContent=active?'★ Favorite':'☆ Add favorite';favorite.setAttribute('aria-pressed',String(active));}
        refresh();
      }
    });
  }
  function teamPicker(league,box,w){
    const target=element('div','mt-2');box.append(target);
    withCatalog(league,target,teams=>fillTeamPicker(league,target,w,teams));
  }
  function fillTeamPicker(league,box,w,teams){
    const all=element('button','btn btn-sm btn-outline-secondary','All '+leagueNames[league]+' teams');all.type='button';all.addEventListener('click',()=>{checkpoint();w.teams[league]=[];changed();properties();});box.append(all);
    const search=element('input','form-control mt-1');search.type='search';search.placeholder='Search '+leagueNames[league]+' teams';search.setAttribute('aria-label',search.placeholder);box.append(search);
    search.maxLength=70;
    TurtleTeams.results({element,box,teams,league,search,logos:teamBadges,location:()=>config.weather,refresh:refreshTeams(league),
      selected:id=>(w.teams[league]||[]).includes(id),
      choose:(id,checked)=>{
        checkpoint();
        if(checked)TurtleTeams.remember(league,'recent',id);
        w.teams[league]=checked?[...(w.teams[league]||[]),id]:(w.teams[league]||[]).filter(t=>t!==id);
        changed();refreshSportsPanels();
      }});
  }
  function sportsControls(w,wrap){
    const box=element('div','tc-sports');box.dataset.widget=w.id;wrap.append(box);w.selectedGames=w.selectedGames||{};
    check(box,w,'sportsLogos','Show team logos beside names');const display=element('div','tc-prop-grid');box.append(display);field(display,w,'sportsNames','Ticker team labels','text',{abbr:'Abbreviations',name:'Full team names'},true);
    check(box,w,'includeLive','Include all currently live games alongside favorite teams').addEventListener('change',refreshSportsPanels);
    box.append(element('p','small text-body-secondary mt-2','Pick favorite teams, individual live games, or both. Include live adds every live game in checked leagues. With no filters, all games are shown.'));
    for(const [league,title] of Object.entries(leagueNames)){
      const label=element('label','tc-check'),enable=element('input','form-check-input');enable.type='checkbox';enable.checked=w.leagues.includes(league);enable.dataset.league=league;label.append(enable,document.createTextNode(title));box.append(label);
      enable.addEventListener('change',()=>{if(!enable.checked&&w.leagues.length===1){enable.checked=true;return;}checkpoint();w.leagues=enable.checked?[...w.leagues,league]:w.leagues.filter(k=>k!==league);changed();properties();});
      if(!enable.checked)continue;teamPicker(league,box,w);
      const details=element('details','mt-2');details.open=true;details.append(element('summary','','Live games · '+title));const games=element('div','tc-team-list');games.dataset.liveGames=league;details.append(games);box.append(details);
    }sportsFooter(box);
  }
  const scoreTextSections={team:'Team labels · both',away:'Away team',home:'Home team',score:'Score / VS',status:'Game status / clock',start:'Start time / possession row',holder:'Team with possession',ball:'BALL caption',matchup:'Matchup',timeouts:'Timeouts',down:'Down or information',meta:'League / game phase',periods:'Period headings',awayPeriods:'Away period scores',homePeriods:'Home period scores',winner:'Winner',awayTimeouts:'Away timeouts',homeTimeouts:'Home timeouts',yard:'Field position',missing:'No game / feed unavailable'},scoreTextSelection=new Map();
  function scoreboardTextControls(w,grid){
    if(!w.scoreboardText||Array.isArray(w.scoreboardText))w.scoreboardText={};for(const part of ['team','status','start','matchup','meta'])w.scoreboardText[part]={font:'pixel',fontSize:0,color:'#dce3ec',align:'center',visible:true,fontRendering:'crisp',...(w.scoreboardText[part]||{})};
    const box=element('details','tc-wide border rounded p-2 mt-2');box.id='tc-scoreboard-text';box.open=true;box.append(element('summary','fw-semibold','Scoreboard labels and game clock'));grid.append(box);
    tool(box,'Choose stats to display','Game stats',()=>showStats(w));
    const pickLabel=element('label','tc-wide','Text section'),pick=element('select','form-select');pick.dataset.prop='scoreboardTextPart';for(const [key,title] of Object.entries(scoreTextSections)){const option=element('option','',title);option.value=key;pick.append(option);}const part=scoreTextSelection.get(w.id)||'team';pick.value=part;pickLabel.append(pick);box.append(pickLabel);pick.addEventListener('change',()=>{scoreTextSelection.set(w.id,pick.value);focusPart={widget:w,part:pick.value};properties();});
    const reset=element('button','btn btn-sm btn-outline-secondary mt-2','Reset this part');reset.type='button';
    reset.onclick=()=>{checkpoint();delete w.scoreboardText[part];changed();properties();};
    box.append(reset);
    const base=part==='score'?w:TurtleRenderer.scoreTextStyle(w,part);
    const style=w.scoreboardText[part]||{font:base.font||'pixel',fontSize:base.fontSize||0,color:base.color||'#dce3ec',align:base.align||'center',fontRendering:base.fontRendering||'crisp',visible:base.visible!==false,text:part==='score'?'':base.text||''};
    const fields=element('div','tc-prop-grid mt-2');box.append(fields);
    const attach=()=>{w.scoreboardText[part]=style;};
    fields.addEventListener('input',attach,true);fields.addEventListener('change',attach,true);
    check(fields,style,'visible','Show '+scoreTextSections[part].toLowerCase());field(fields,style,'text','Custom section text ({value} = game data)','text',null,true);
    fields.append(element('small','tc-wide','Use {value}, {league}, {clock}, {period}, {status}, {awayTeam}, {homeTeam}, {awayName}, {homeName}, {awayRecord}, {homeRecord}, {awayScore} or {homeScore}. Before scores are available, the original label is used.'));
    if(part==='score'){
      field(fields,w,'scoreboardVs','Pregame text','text',null,true).value=w.scoreboardVs??'VS';
      field(fields,w,'scoreboardSeparator','Score separator','text',null,true).value=w.scoreboardSeparator??' - ';
    }
    if(['holder','ball'].includes(part)){
      fields.append(element('small','tc-wide','These labels share the possession row. Clear any custom text on the start row to use separate styles.'));
    }
    fontControls(fields,style,'font','Section font family');field(fields,style,'fontSize','Section text height (px, 0 = fit)','number',null,true);field(fields,style,'color','Section text color','color',null,true);field(fields,style,'align','Section text alignment','text',{left:'Left',center:'Center',right:'Right'},true);
    typographyControls(fields,style);sectionEffects(fields,w,style);partMotion(fields,style);
    box.append(element('p','small text-body-secondary','Auto keeps small-panel labels at least 7 pixels high. Long team names use abbreviations when needed; other long captions shorten. A chosen height stays fixed and clips if it exceeds the available space. Hidden footer sections free space for the others.'));
  }
  const gameRows={status:'Game status',season:'Season and phase',actualStart:'Actual start (24-hour clock)',period:'Quarter, period or inning',clock:'Game clock',periods:'Quarter, period or inning scores',
    possession:'Possession',timeouts:'Timeouts left',down:'Down and field position',redZone:'Red zone',lastPlay:'Last play',lastScore:'Last scoring play',scoringSummary:'Scoring summary · last five plays',
    counts:'Balls, strikes, outs',hits:'Hits and errors',shots:'Shots on goal',rebounds:'Rebounds',assists:'Assists',fieldGoals:'Field goals made',fouls:'Team fouls',bonus:'Bonus',shotClock:'Shot clock',bases:'Occupied bases',batter:'Batter',pitcher:'Pitcher',powerPlay:'Power play',emptyNet:'Empty net',penalty:'Penalty',penaltyClock:'Penalty remaining',shootoutScore:'Shootout score',
    records:'Team records',rankings:'Rankings',venue:'Venue',city:'Game city',weather:'Game weather',local:'Venue time',venueStart:'Start at venue',broadcast:'Broadcast',
    attendance:'Attendance',matchup:'Matchup',message:'Custom message'};
  function rotatingRows(w,grid){
    const options=element('div','tc-wide tc-prop-grid');
    grid.append(options);
    const seconds=field(options,w,'scoreboardPageSeconds','Seconds per row','number');
    if(!seconds.value)seconds.value='4';
    const state=element('select','form-select'),label=element('label','','Edit rows for'),rows=element('div','tc-wide');
    state.setAttribute('aria-label','Edit rows for');
    label.append(state);options.append(label,rows);
    for(const [k,name] of Object.entries({pre:'Upcoming',in:'Live',post:'Final'}))state.append(new Option(name,k));
    state.value='in';
    function renderRows(){
      const key=state.value,items=w.scoreboardPages?.[key]||window.TurtleRenderer.defaultPages[key];
      rows.replaceChildren();
      function save(next){
        checkpoint();
        w.scoreboardPages={...w.scoreboardPages,[key]:next};
        changed();renderRows();
      }
      items.forEach((k,i)=>{
        const row=element('div','d-flex align-items-center gap-1 mb-1');
        row.append(element('span','small flex-grow-1',gameRows[k]));
        for(const [delta,caption,name] of [[-1,'↑','Move up'],[1,'↓','Move down'],[0,'×','Remove']]){
          const btn=element('button','btn btn-sm btn-outline-secondary',caption);btn.type='button';
          btn.title=name+' '+gameRows[k];btn.setAttribute('aria-label',btn.title);
          btn.disabled=i+delta<0||i+delta>=items.length;
          btn.onclick=()=>{const next=items.slice();next.splice(i,1);if(delta)next.splice(i+delta,0,k);save(next);};
          row.append(btn);
        }
        rows.append(row);
      });
      const add=element('select','form-select'),reset=element('button','btn btn-link btn-sm','Restore '+state.selectedOptions[0].text.toLowerCase()+' defaults');
      add.setAttribute('aria-label','Add information row');add.append(new Option(items.length>=8?'8 rows selected':'Add a row…',''));
      for(const [k,name] of Object.entries(gameRows))if(!items.includes(k))add.append(new Option(name,k));
      add.disabled=items.length>=8;
      add.onchange=()=>{if(add.value)save([...items,add.value]);};
      reset.type='button';reset.onclick=()=>save(window.TurtleRenderer.defaultPages[key].slice());rows.append(add,reset);
    }
    state.onchange=renderRows;renderRows();
    grid.append(element('small','tc-wide text-body-secondary','Only available rows rotate. Period scores start with the newest group. An empty list shows the league and game state.'));
  }
  function scoreboardControls(w,wrap){
    const box=element('div','tc-sports');box.dataset.widget=w.id;wrap.append(box);const grid=element('div','tc-prop-grid');box.append(grid);
    field(grid,w,'scoreboardLeague','Scoreboard league','text',leagueNames,true).addEventListener('change',()=>{delete w.scoreboardProfile;w.scoreboardTeam='';w.scoreboardGame='';w.scoreboardActions=false;w.scoreActions={};protectTeamScene(w);changed();properties();});
    const league=w.scoreboardLeague;
    followPicker(w,grid);
    field(grid,w,'scoreboardGame','Game selection','text',{'':'Automatic · follow team, final for 24h, then next game'},true).addEventListener('change',()=>{protectTeamScene(w);changed();refreshSportsPanels();});
    box.append(element('p','small text-body-secondary','For a permanent team display, choose a team and leave Game selection on Automatic. It shows live play, the final for 24 hours, then the next matchup. A specific game remains pinned. Switching an automatic scene to team-follow mode keeps that scene permanently.'));
    field(grid,w,'scoreboardCard','When the schedule is unavailable','text',{next:'Logo and schedule message',identity:'Team identity only',banner:'Logo beside team details',club:'Team colors and dated statistic',season:'Season phase when confirmed'},true).addEventListener('change',properties);
    if(w.scoreboardCard==='club'){
      field(grid,w,'scoreboardStat','Team statistic when available','text',{record:'Season record',standing:'Standing summary',conference:'Conference',division:'Division',conferenceRecord:'Conference record',conferenceStanding:'Conference standing',divisionStanding:'Division standing',leagueStanding:'League standing',rank:'Current rank',previousRecord:'Previous season record'},true);
      grid.append(element('small','tc-wide text-body-secondary','Shows the date checked. Missing statistics and delayed boards use the waiting card title.'));
    }
    field(grid,w,'scoreboardTeamLabel','Waiting card team name (blank = ESPN)','text',null,true);field(grid,w,'scoreboardWaitingTitle','Waiting card title','text',null,true);field(grid,w,'scoreboardWaitingText','Waiting card message','text',null,true);
    const offline=field(grid,w,'scoreboardOfflineText','Schedule lookup failed','text',null,true);
    offline.placeholder='Schedule unavailable';offline.maxLength=100;
    field(grid,w,'scoreboardLayout','Scoreboard layout','text',{adaptive:'Game day · changes with play',broadcast:'Broadcast · team rows & field',stadium:'Stadium · period breakdown',compact:'Compact · no footer',classic:'Classic · kickoff and matchup'},true).addEventListener('change',properties);
    const onAir=w.scoreboardLayout==='broadcast';
    check(grid,w,'scoreboardTopClock','Place status above score').checked=w.scoreboardTopClock??onAir;
    if(league!=='mlb'){
      check(grid,w,'scoreboardTicks','Estimate seconds between updates').checked=w.scoreboardTicks??onAir;
      grid.append(element('small','tc-wide text-body-secondary','Estimates stop after 15 seconds or a repeated time. The next report corrects the clock. Scoring commands use reported events only.'));
    }
    const stats=element('div','tc-wide tc-game-stats');stats.id='tc-game-stats';
    stats.append(element('strong','','Game stats'));grid.append(stats);
    if(league!=='mlb')check(stats,w,'scoreboardClock','Game clock').checked=w.scoreboardClock!==false;
    if(w.scoreboardLayout==='adaptive'&&w.scoreboardDetails&&(w.scoreboardInfo||'auto')==='auto'){
      const sport=league==='mlb'?'innings':league==='nhl'?'periods':'quarters';
      const overrides=['start','matchup','meta'].some(k=>w.scoreboardText?.[k]?.text||w.scoreboardText?.[k]?.visible===false);
      if(overrides){
        tool(stats,'Clear custom footer text and show all rows','Restore automatic stats',()=>{
          checkpoint();for(const k of ['start','matchup','meta'])Object.assign(w.scoreboardText[k],{text:'',visible:true});
          changed();properties();showStats(w);
        });
      }else if(w.w<96||w.h<48)stats.append(element('small','','Use 96 × 48 or larger for team stats.'));
      else{
        stats.append(element('small','','LIVE'));
        check(stats,w,'scoreboardLivePeriods','Table of '+sport,true);
        if(['nfl','ncaaf'].includes(league)&&!w.scoreboardLivePeriods){
          check(stats,w,'scoreboardReplay','Animate new plays and show the halftime receiver').checked=w.scoreboardReplay!==false;
          stats.append(element('small','','Use Preview a play below the panel. Plays use the lower strip; penalty pages stay up long enough to read. Celebrate shows scoring effects separately. LIKELY means the opening kick suggests who receives.'));
          const play=tool(stats,'Preview kick return','Preview kick return',()=>comparison.previewPlay('kickReturn'));
          play.id='tc-try-return';play.disabled=!!TurtleRenderer.footballPreviewIssue(w)||!!previewPaused();
          for(const [key,title] of [['Timeouts','Timeouts by team'],['Possession','Football for possession'],['Down','Down and distance'],['Yard','Field position']])
            check(stats,w,'scoreboard'+key,title).checked=w['scoreboard'+key]!==false;
        }
        stats.append(element('small','','FINAL'));
        check(stats,w,'scoreboardWinner','Winner above stats').checked=w.scoreboardWinner!==false;
        check(stats,w,'scoreboardPeriods','Table of '+sport).checked=w.scoreboardPeriods!==false;
      }
    }else if(w.scoreboardLayout!=='adaptive'||w.scoreboardInfo!=='auto'||!w.scoreboardDetails){
      tool(stats,'Switch to Game day with automatic information','Use automatic game stats',()=>{
        checkpoint();Object.assign(w,{scoreboardLayout:'adaptive',scoreboardInfo:'auto',scoreboardDetails:true});changed();properties();showStats(w);
      });
    }
    if(onAir&&w.scoreboardDetails){
      if(['nfl','ncaaf'].includes(league))check(grid,w,'scoreboardField','Show football field at reported yard line').checked=w.scoreboardField!==false;
      grid.append(element('small','tc-wide text-body-secondary','Team rows need 104 × 54 or larger. Yellow marks the reported position from the away goal. Timeouts appear when the field is off or the spot is missing.'));
    }
    if(w.scoreboardLayout!=='compact'&&w.scoreboardDetails){
      const times=element('details','tc-wide border rounded p-2 mt-2');
      times.id='tc-venue-options';times.append(element('summary','fw-semibold','Start time and venue clock'));
      const fields=element('div','tc-prop-grid');times.append(fields);grid.append(times);
      const zone=field(fields,w,'scoreboardStartZone','Start time','text',{panel:'Panel time zone',venue:'Venue time zone',both:'Both · venue in pregame information row'},true);
      zone.value=w.scoreboardStartZone||'panel';
      const style=field(fields,w,'scoreboardVenueClock','Venue clock','text',{short:'12-hour · A or P',ampm:'12-hour · AM or PM','24':'24-hour'},true);
      style.value=w.scoreboardVenueClock||'short';
      check(fields,w,'scoreboardHideZone','Hide zone abbreviation');
      if(w.scoreboardLayout!=='classic'){
        check(fields,w,'scoreboardVenueDate','Show venue date');
        const format=field(fields,w,'scoreboardVenueFormat','Venue time template','text',null,true);
        format.placeholder='{time} {zone}';format.maxLength=80;
        fields.append(element('small','tc-wide text-body-secondary','Choose Venue time in Information row for the stadium clock. A template overrides date and zone switches. Use {date}, {time}, {zone}, {hour}, {hour24}, {minute} or {ampm}.'));
      }
      fields.append(element('small','tc-wide text-body-secondary','Both uses the lower row for the venue start before play. If the feed omits the zone, only panel time appears. Venue-only starts show ZONE TBD until a zone is known.'));
    }
    if(w.scoreboardLayout!=='compact'&&w.scoreboardDetails&&w.scoreboardLayout!=='classic'){
      field(grid,w,'scoreboardInfo','Information row','text',{auto:'Automatic by game state',rotate:'Rotate selected rows',...gameRows},true).addEventListener('change',properties);
      field(grid,w,'missingInfo','Missing statistic (blank uses game status)','text',null,true).maxLength=80;
      if(w.scoreboardInfo==='rotate')rotatingRows(w,grid);
      if(w.scoreboardInfo==='scoringSummary')field(grid,w,'scoreboardPageSeconds','Seconds per scoring play','number').placeholder='4';
      if(['message','rotate'].includes(w.scoreboardInfo)){
        field(grid,w,'scoreboardMessage','Information text','text',null,true);
        grid.append(element('small','tc-wide text-body-secondary','Example • {awayTeam} {awayScore} – {homeScore} {homeTeam}. If a variable is missing, the row is skipped.'));
      }
      check(grid,w,'scoreboardHideWeather','Hide venue weather',true);
      if(!w.scoreboardHideWeather){
        check(grid,w,'scoreboardCelsius','Game temperature in Celsius');
        check(grid,w,'scoreboardOutdoor','Extra stadium weather (Open-Meteo)',true);
        grid.append(element('small','tc-wide text-body-secondary','Leave off to use only weather supplied by ESPN. Turn on to look up the stadium or city separately. Your local weather widget is independent.'));
        const location=element('small','tc-wide text-body-secondary');
        location.dataset.gameWeather=w.id;grid.append(location);
        check(grid,w,'scoreboardWeatherIcon','Show weather icon if available');
        const format=field(grid,w,'scoreboardWeatherFormat','Venue weather template','text',null,true);
        format.placeholder='{temp} {condition}';format.maxLength=80;
        grid.append(element('small','tc-wide text-body-secondary','Use {city}, {temp}, {condition}, {wind}, {humidity}, {rain} or forecast {chance}. Indoor venues show OUTSIDE. With extra stadium weather on, Game day shows conditions between plays every 20 seconds or near the end of shorter scenes.'));
      }
      grid.append(element('small','tc-wide text-body-secondary','ESPN fields vary by game. Missing data uses league and status. Period scores read away–home. FCST means forecast.'));
    }
    field(grid,w,'scoreboardNames','Team labels','text',{abbr:'Abbreviations · readable on small panels',name:'Full names · larger panels'},true);check(box,w,'scoreboardLogos','Show team logos');if(w.scoreboardLayout!=='compact')check(box,w,'scoreboardDetails',w.scoreboardLayout==='classic'?'Show start date and matchup footer':'Show game information footer',true);field(grid,w,'accent','Followed team highlight color','color',null,true);
    const overlaps=config.widgets.filter(other=>other!==w&&other.type==='scoreboard'&&other.x<w.x+w.w&&w.x<other.x+other.w&&other.y<w.y+w.h&&w.y<other.y+other.h);
    if(overlaps.length){const note=element('div','small text-warning mt-2');note.dataset.scoreboardOverlap='true';note.append(document.createTextNode('Another scoreboard overlaps this one. Its scores or footer can show through transparent areas. Select it in Layers used to edit or delete it. '));const pick=element('button','btn btn-sm btn-outline-secondary','Select overlapping scoreboard');pick.type='button';pick.addEventListener('click',()=>select(overlaps[0].id));note.append(pick);box.append(note);}
    check(box,w,'scoreboardStreaming','I watch on a streaming service',true);if(w.scoreboardStreaming){field(grid,w,'scoreboardDelay','Streaming delay (s)','number',null,true);box.append(element('p','small text-body-secondary','Delay game clock, score/status changes and scoring playback together, from 0 to 600 seconds. Zero adds no delay. Save to apply. Existing scores form the starting baseline; new changes wait in a local buffer.'));}
    const actions=element('details','mt-2 border rounded p-2');actions.dataset.scoreActions=w.id;actions.open=!!w.scoreboardActions||sportsActionsOpen.has(w.id);actions.addEventListener('toggle',()=>{if(actions.isConnected){if(actions.open)sportsActionsOpen.add(w.id);else sportsActionsOpen.delete(w.id);}});actions.append(element('summary','fw-semibold','Scoring commands · local or remote FPP'));box.append(actions);
    actions.append(element('p','small text-body-secondary','Watch new events for this team/game while its scene is enabled for playback. Starting or restarting baselines existing scores. Specific choices override Any score. A home run can use the Run target. A simultaneous Win takes priority unless the idle queue policy is selected. The first snapshot never plays earlier scores.'));
    const ag=element('div','tc-prop-grid');actions.append(ag);field(ag,w,'scoreboardActionTeam','Trigger for','text',{follow:'Followed team',home:'Home team',away:'Away team',both:'Both teams'},true);field(ag,w,'scoreboardBusyPolicy','When FPP is playing','text',{skip:'Skip event · preserve current show',queue:'Wait for idle · up to 60 seconds',replace:'Replace current playback'},true);
    w.scoreActions=w.scoreActions||{};for(const [event,title] of Object.entries(sportEvents[league])){const row=element('div','tc-wide border-top pt-2');row.dataset.scoreEvent=event;row.append(element('strong','small',title));ag.append(row);const a=w.scoreActions[event]||(w.scoreActions[event]={sequence:'',actionType:'sequence',host:'',startChannel:1,loop:false,background:false,ifNotRunning:true,model:''});commandControls(row,a,title);}
    const findPeers=element('button','btn btn-outline-secondary my-2','Find FPP players');findPeers.type='button';findPeers.addEventListener('click',()=>action(async()=>{fppPeers=await api('fpp_peers');properties();message('Found '+fppPeers.length+' FPP address(es). Choose an address in each event’s FPP field.');}));actions.append(findPeers);
    check(actions,w,'scoreboardActions','Enable scoring actions');actions.append(element('p','small text-body-secondary','Choose a followed team or specific game and at least one playback target before enabling. Goal/run/point changes use official details; touchdown, home-run and shot types are never guessed from a score delta. Duplicate events are consumed once; uncertain commands do not retry.'));
    celebrationControls(w,wrap);sportsFooter(box);
  }
  let fppPeers=[],fppCatalogs={},customSession=null;
  function commandControls(row,a,title){
    const known=fppCatalogs[a.host||'']||(a.host?null:catalog),hostField=field(row,a,'host','FPP address (blank = this player)','text',null,true),players=element('datalist');players.id='tc-fpp-'+Math.random().toString(36).slice(2);for(const peer of fppPeers){const o=element('option','',peer.name);o.value=peer.host;players.append(o);}hostField.setAttribute('list',players.id);row.append(players);hostField.addEventListener('change',()=>{a.sequence='';changed();properties();});
    field(row,a,'actionType','Play type','text',{sequence:'Sequence',playlist:'Playlist',effect:'Effect Start · ESEQ',fseqEffect:'FSEQ Effect Start'},true).addEventListener('change',()=>{a.sequence='';changed();properties();});
    const files=(known?(a.actionType==='playlist'?known.playlists:a.actionType==='effect'?known.effects:known.sequences):[])||[];
    field(row,a,'sequence','Play on '+title,'text',Object.fromEntries([['','None'],...files.map(f=>[f,f]),...(a.sequence&&!files.includes(a.sequence)?[[a.sequence,a.sequence+' (saved target)']]:[])]),true);
    const fetchFiles=element('button','btn btn-outline-secondary mt-1',a.host?'Load files from '+a.host:'Reload local files');fetchFiles.type='button';fetchFiles.addEventListener('click',()=>action(async()=>{fetchFiles.disabled=true;try{const result=await api('fpp_catalog',{host:a.host||''});fppCatalogs[a.host||'']=result;properties();if(result.warnings?.length)message(result.warnings.join(' · '),true);}finally{fetchFiles.disabled=false;}}));row.append(fetchFiles);
    if(['effect','fseqEffect'].includes(a.actionType)){if(a.actionType==='effect'){field(row,a,'startChannel','Start channel','number');field(row,a,'model','Overlay model (optional)','text',Object.fromEntries([['','Channels'],...(known?.models||[]).map(name=>[name,name])]),true);}check(row,a,'loop','Loop effect');check(row,a,'background','Background effect');check(row,a,'ifNotRunning','Only if not running');}
  }
  function celebrationControls(w,wrap){
    const box=element('details','border rounded p-2 mt-2');box.id='tc-celebrations';box.open=propertyPanels.get(w.id)?.has(box.id)||false;box.append(element('summary','fw-semibold','Scoring and winning animations'));wrap.append(box);const grid=element('div','tc-prop-grid mt-2');box.append(grid);
    check(grid,w,'celebrationEnabled','Show scoring animations');check(grid,w,'celebrationWin','Show a winning animation');field(grid,w,'celebrationTeam','Celebrate','text',{both:'Both teams',follow:'Followed team',home:'Home team',away:'Away team'},true);field(grid,w,'celebrationStyle','Animation','text',{sport:'Built-in sport animation',custom:'My widget animation'},true);field(grid,w,'celebrationArea','Animation area','text',{center:'Between team logos',full:'Whole scoreboard'},true);field(grid,w,'celebrationSeconds','Scoring duration (s)','number');field(grid,w,'celebrationWinSeconds','Win duration (s)','number');fontControls(grid,w,'celebrationFont','Celebration font');field(grid,w,'celebrationFontSize','Celebration text height (px, 0 = fit)','number');field(grid,w,'celebrationColor','Celebration text color','color');field(grid,w,'celebrationSpeed','Touchdown scroll speed','number');
    w.celebrationLabels=w.celebrationLabels||{};const choice=Object.keys(sportEvents[w.scoreboardLeague]),labelState={kind:choice[0]},pick=field(grid,labelState,'kind','Caption to edit','text',Object.fromEntries(choice.map(k=>[k,TurtleCelebrations.titles[k]])),true),caption=field(grid,w.celebrationLabels,labelState.kind,'Custom caption (blank = built-in)','text',null,true);caption.dataset.celebrationCaption='true';pick.addEventListener('change',()=>{const old=grid.querySelector('[data-celebration-caption]')?.closest('label')||caption.closest('label');const next=field(grid,w.celebrationLabels,pick.value,'Custom caption (blank = built-in)','text',null,true);next.dataset.celebrationCaption='true';old.replaceWith(next.closest('label'));});
    const tests=element('div','tc-actions mt-2');box.append(tests);for(const kind of choice.filter(k=>k!=='score'||choice.length===1)){const b=element('button','btn btn-outline-secondary','Preview '+TurtleCelebrations.titles[kind]);b.type='button';b.dataset.previewCelebration=kind;b.addEventListener('click',()=>{comparison.clearPlay();replayPreview();const {timestamp,sports}=comparison.inputs(live),game=TurtleRenderer.scoreboardGame(w,sports,timestamp/1000),team=game?[game.away,game.home].find(t=>t.id===w.scoreboardTeam)||game.home:sports._teams?.[w.scoreboardLeague]?.[w.scoreboardTeam]||w.scoreboardProfile;TurtleCelebrations.preview(w,kind,team,w.scoreboardLeague,previewTiming().elapsed);schedulePreview();draw();});tests.append(b);}
    const edit=element('button','btn btn-outline-primary mt-2','Edit animation with widgets');edit.type='button';edit.id='tc-edit-celebration';edit.addEventListener('click',()=>beginCustom(w));box.append(edit);box.append(element('p','small text-body-secondary','Previews only draw on this screen. Built-ins keep the caption, sport graphic and team label in separate areas. Long captions wrap or scroll to stay readable. Text height fits within the caption area. Built-ins include confetti, a team logo, a football kicker and uprights, baseball, hockey, basketball and a winner trophy. New scores are baselined on start; animations wait up to 60 seconds for their scene. Streaming delay applies to the animation too.'));
  }
  function beginCustom(w){
    storeScene();checkpoint();const g=TurtleRenderer.scoreboardGeometry(w,w.w,w.h),width=Math.max(8,w.celebrationArea==='full'?w.w:w.w-2*g.side),height=Math.max(8,w.celebrationArea==='full'?w.h:g.body),custom=w.celebrationCustom;
    customSession={config,widget:w,selected,undo,redo,dirty,hidden:[$('scene-tabs').closest('section'),$('model').closest('details')].filter(Boolean)};
    const widgets=custom?clone(custom.widgets):[{...newWidget('text'),x:0,y:0,w:width,h:Math.max(1,Math.floor(height*.4)),text:'{event}',textSizing:'fit',name:'Event caption',textMotion:'scrollLeft'},{...newWidget('image'),x:Math.floor(width/4),y:Math.floor(height*.45),w:Math.floor(width/2),h:Math.max(1,Math.floor(height*.5)),celebrationTeamLogo:true,name:'Scoring team logo'}];
    const scene={id:'animation_canvas',name:'Scoring animation',enabled:true,day:true,night:true,duration:w.celebrationSeconds||7,brightness:100,background:'#081425',backgroundImage:'',backgroundFit:'contain',backgroundOpacity:100,widgets};
    config={...clone(config),enabled:false,width:custom?.width||width,height:custom?.height||height,scenes:[scene],selectedScene:scene.id,singleScene:scene.id,...Object.fromEntries(sceneFields.map(k=>[k,scene[k]])),liveScenes:{enabled:false,leagues:[],ignored:[],duration:15}};selected=widgets[0]?.id||'';undo=[];redo=[];dirty=false;customSession.hidden.forEach(el=>el.hidden=true);for(const key of ['save','start','stop'])$(key).disabled=true;
    widgetLibrary.refresh();
    const banner=element('div','alert alert-info');banner.id='tc-animation-edit';banner.append(element('strong','','Animation canvas · '+config.width+' × '+config.height),element('p','small','This is the area between the team logos, or the full board if selected. Add up to eight widgets. Use {event}, {team}, {teamName} and {points} in text; pictures can use the scoring-team logo.'));
    for(const [title,apply] of [['Save animation',true],['Cancel',false]]){const b=element('button','btn btn-outline-primary me-2',title);b.type='button';b.addEventListener('click',()=>finishCustom(apply));banner.append(b);}$('workspace').before(banner);settings();sceneTabs();layers();properties();bounds();fontKey=imageKey=emojiKey='';previewStart=performance.now()/1000;previewHold=null;draw();banner.scrollIntoView({block:'start'});
  }
  function finishCustom(apply){
    const result={width:config.width,height:config.height,widgets:clone(config.widgets)},session=customSession;customSession=null;config=session.config;selected=session.selected;undo=session.undo;redo=session.redo;dirty=session.dirty;if(apply){session.widget.celebrationCustom=result;session.widget.celebrationStyle='custom';changed();}session.hidden.forEach(el=>el.hidden=false);for(const key of ['save','start','stop'])$(key).disabled=false;widgetLibrary.refresh();$('animation-edit').remove();settings();sceneTabs();layers();properties();bounds();fontKey=imageKey=emojiKey='';schedulePreview();draw();
  }
  let videoPreviewBusy=false,videoPreviewNext=0,videoPreviewGeneration=0,videoPreviewId='';const videoFrames=new Map();window.TurtleVideo={frame:id=>videoFrames.get(id)};
  function stopVideoPreview(){videoPreviewGeneration++;videoPreviewId='';videoFrames.clear();if(!mediaBrowser?.streaming()||document.hidden)void api('video_preview',{stop:true}).catch(()=>{});}
  async function updateVideoPreview(){
    if(mediaBrowser?.streaming()||videoPreviewBusy||performance.now()<videoPreviewNext)return;
    const timing=previewTiming(),w=config.widgets.find(a=>!a.hidden&&a.type==='video'&&TurtleEffects.timing(a,timing.elapsed,timing.duration)[1]>0);
    if(!w){if(videoPreviewId)stopVideoPreview();return;}
    videoPreviewBusy=true;videoPreviewNext=performance.now()+500;const generation=videoPreviewGeneration;videoPreviewId=w.id;
    try{const result=await api('video_preview',{config:{width:config.width,height:config.height,timezone:config.timezone,animationFPS:config.animationFPS,widgets:[w]}});if(generation!==videoPreviewGeneration||document.hidden||!previewInView)return;if(result.png){const im=new Image();im.onload=()=>{if(generation===videoPreviewGeneration){videoFrames.clear();videoFrames.set(w.id,im);draw();}};im.src='data:image/png;base64,'+result.png;}const status=$('video-status');if(status)status.textContent=result.error||'Video preview · 2 fps to reduce player load.';}catch(e){const status=$('video-status');if(status)status.textContent=e.message;}finally{videoPreviewBusy=false;}
  }
  function videoControls(w,wrap){
    const box=element('div','border rounded p-2 mt-2'),grid=element('div','tc-prop-grid');box.append(grid);wrap.append(box);field(grid,w,'videoSource','Video source','text',{file:'Uploaded or FPP video file',url:'HTTP, RTSP or YouTube URL'},true).addEventListener('change',properties);
    if(w.videoSource==='url'){field(grid,w,'videoUrl','Video / stream URL','url',null,true);check(grid,w,'videoLive','This is a live stream');}
    else{field(grid,w,'videoFile','Video file','text',Object.fromEntries([['','Choose video'],...(live.videos||[]).map(f=>[f.id,(f.source==='fpp'?'FPP · ':'')+f.name])]),true);const upload=element('input','form-control');upload.type='file';upload.accept='video/*,.mkv,.ts';upload.setAttribute('aria-label','Upload video');upload.addEventListener('change',()=>action(async()=>{
      const file=upload.files[0];if(!file)return;upload.disabled=true;
      try{
        const item=await uploadClip(file,n=>message('Uploading video · '+Math.round(n)+'%'));
        if(w===current()){checkpoint();w.videoFile=item.id;changed();properties();}
        imageLibrary();message('Video uploaded. Save to apply to panels.');
      }finally{upload.disabled=false;upload.value='';}
    }));box.append(upload);const refresh=element('button','btn btn-outline-secondary mt-2','Refresh FPP Videos');refresh.type='button';refresh.addEventListener('click',()=>action(async()=>{live.videos=await api('video_files');properties();}));box.append(refresh);
      if(w.videoFile&&!w.videoFile.startsWith('fpp:')){const del=element('button','btn btn-outline-danger mt-2','Delete unused uploaded video');del.type='button';del.addEventListener('click',()=>action(async()=>{live.videos=await api('delete_video',{id:w.videoFile});w.videoFile='';changed();properties();}));box.append(del);}}
    check(grid,w,'videoLoop','Loop non-live video');field(grid,w,'videoStart','Start at (seconds, non-live)','number');field(grid,w,'fit','Video fit','text',{contain:'Fit inside',cover:'Fill / crop',stretch:'Stretch'},true);const status=element('p','small text-body-secondary mt-2','One decoder runs for the visible video. It sleeps off-scene and during shows. Preview uses 2 fps; panel playback uses the chosen target rate.');status.id='tc-video-status';box.append(status);box.append(element('p','small text-body-secondary','Use a direct video/stream URL; a webpage usually is not a video source. YouTube requires permission for automated access. Use an authorized direct stream or uploaded file otherwise. The optional yt-dlp resolver depends on source availability. Protected streams and sign-in pages are unsupported. Uploading a panel-sized clip uses less CPU than decoding an HD stream.'));
  }
  function emojiHelp(wrap){wrap.append(element('p','small text-body-secondary mt-2','Emoji work here (Windows: Win + .), including ⛄ ☃️ 🎄 🌲 ❄️. They keep their own colors. A ticker height of 12 pixels or more shows more detail.'));}
  function birthdayCalendar(){
    const wrap=$('birthdays');if(!wrap||!config)return;config.birthdays=config.birthdays||[];if(!birthdayMonth){const p=TurtleRenderer.parts(now(),tz());birthdayMonth=[p.year,p.month-1];}wrap.replaceChildren();const [year,month]=birthdayMonth,head=element('div','tc-actions'),title=element('strong','',new Date(year,month,1).toLocaleDateString([],{month:'long',year:'numeric'}));wrap.append(head);
    for(const [text,delta] of [['Previous month',-1],['Next month',1]]){const button=element('button','btn btn-sm btn-outline-secondary',text);button.type='button';button.addEventListener('click',()=>{const date=new Date(year,month+delta,1);birthdayMonth=[date.getFullYear(),date.getMonth()];birthdayCalendar();});head.append(button);}head.append(title);
    const grid=element('div','tc-calendar-grid mt-2');wrap.append(grid);for(const day of ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'])grid.append(element('strong','small',day));for(let i=0;i<new Date(year,month,1).getDay();i++)grid.append(element('span'));
    const form=element('div','tc-settings-grid mt-3'),name=element('input','form-control'),date=element('input','form-control'),birthYear=element('input','form-control');name.placeholder='Name';name.maxLength=100;date.type='date';date.value=year+'-'+String(month+1).padStart(2,'0')+'-01';birthYear.type='number';birthYear.min=1900;birthYear.max=2200;birthYear.placeholder='Optional birth year';name.id='tc-birthday-name';date.id='tc-birthday-date';birthYear.id='tc-birthday-year';
    for(const [caption,input] of [['Name',name],['Birthday (repeats yearly)',date],['Birth year (for age)',birthYear]]){const label=element('label','',caption);label.append(input);form.append(label);}const add=element('button','btn btn-outline-primary','Add birthday');add.type='button';add.id='tc-add-birthday';add.addEventListener('click',()=>{if(!name.value.trim()||!date.value){message('Enter a name and birthday.',true);return;}if(config.birthdays.length>=100){message('Use up to 100 birthdays.',true);return;}checkpoint();config.birthdays.push({id:'birthday_'+Date.now().toString(36)+'_'+Math.random().toString(36).slice(2,6),name:name.value.trim(),date:date.value.slice(5),year:birthYear.value?+birthYear.value:null});changed();birthdayCalendar();properties();});form.append(add);wrap.append(form);
    for(let day=1;day<=new Date(year,month+1,0).getDate();day++){const key=String(month+1).padStart(2,'0')+'-'+String(day).padStart(2,'0'),people=config.birthdays.filter(p=>p.date===key),cell=element('button','btn btn-outline-secondary tc-calendar-day',day+(people.length?' · '+people.map(p=>p.name).join(', '):''));cell.type='button';cell.dataset.date=key;cell.addEventListener('click',()=>{date.value=year+'-'+key;name.focus();});grid.append(cell);}
    const list=element('div','mt-3');wrap.append(list);for(const person of [...config.birthdays].sort((a,b)=>a.date.localeCompare(b.date)||a.name.localeCompare(b.name))){const row=element('div','tc-actions mt-1');row.append(element('span','',person.date+' · '+person.name+(person.year?' ('+person.year+')':'')));const remove=element('button','btn btn-sm btn-outline-danger','Remove '+person.name);remove.type='button';remove.addEventListener('click',()=>{checkpoint();config.birthdays=config.birthdays.filter(p=>p.id!==person.id);changed();birthdayCalendar();properties();});row.append(remove);list.append(row);}
  }
  function typographyControls(grid,w,spacingOnly=false){
    const group=element('details','tc-wide border rounded p-2'),inner=element('div','tc-prop-grid mt-2');
    group.append(element('summary','fw-semibold',spacingOnly?'Text size and spacing':'Text layout and wrapping'),inner);grid.append(group);
    if(!spacingOnly||w.source!=='espn'||!w.sportsLogos){
      for(const [key,title] of [['letterSpacing','Letter gap adjustment (px)'],['wordSpacing','Extra space per word (px)'],['textWidth','Character width (%)']]){
        const input=field(inner,w,key,title,'number');input.placeholder=key==='textWidth'?'100':'0';
      }
    }
    field(inner,w,'textOpacity','Text opacity (%)','number').placeholder='100';
    if(!isOSFont(w.font))check(inner,w,'integerScale','Whole-pixel multiples of the bitmap grid');
    if(spacingOnly)return;
    field(inner,w,'verticalAlign','Vertical alignment','text',{top:'Top',middle:'Center',bottom:'Bottom'},true).value=w.verticalAlign||'middle';
    check(inner,w,'wrapText','Wrap words');
    for(const [key,title] of [['lineGap','Line spacing'],['textPadding','Padding'],['textOffsetX','Text X offset'],['textOffsetY','Text Y offset'],['minFont','Min fit height'],['maxFont','Max fit height']]){
      const input=field(inner,w,key,title+' (px)','number');input.placeholder=key==='minFont'?'1':'0';
      if(['minFont','maxFont'].includes(key))input.disabled=!!w.textSizing&&w.textSizing!=='fit';
    }
  }
  function outlineControls(grid,w){
    field(grid,w,'outlineColor','Outline color','color');
    field(grid,w,'outlineSize','Outline width (px)','number');
    field(grid,w,'outlineShape','Outline corners','text',{square:'Square · classic',cross:'Beveled · thin corners',open:'Beveled · keep letter holes clear'},true).value=w.outlineShape||'square';
  }
  function sectionEffects(grid,w,style,clockCaption=false){
    field(grid,style,'fontRendering','Section font rendering','text',{crisp:'Crisp pixels',smooth:'Smooth edges'},true).value=style.fontRendering||w.fontRendering||'crisp';
    const detail=element('details','tc-wide border rounded p-2'),body=element('div','tc-prop-grid mt-2');
    detail.append(element('summary','fw-semibold','Section sizing and effects'),body);grid.append(detail);
    const inherit=(key,title,choices)=>{
      const menu=field(body,style,key,title,'text',{'':'Use widget setting',...choices},true);
      menu.addEventListener('input',()=>{if(!menu.value)delete style[key];});
      return menu;
    };
    if(!clockCaption)inherit('textSizing','Section sizing',{fit:'Fit inside box',height:'Exact pixel height',native:'Native font size'});
    inherit('textMetrics','Section proportions',{legacy:'Stretch ink',natural:'Natural baseline'});
    const space=inherit('effectFit','Effect space',{inside:'Include effects in fit',clip:'Clip effects'});
    if(clockCaption)space.options[0].text='Auto · clip effects at cell edges';
    const mode=inherit('textEffect','Section outline and shadow',{none:'None',outline:'Outline',shadow:'Shadow',both:'Outline + shadow'});
    const group=element('div','tc-prop-grid tc-wide');
    body.append(group);
    const refresh=()=>{
      group.replaceChildren();
      const outline=['outline','both'].includes(mode.value),shadow=['shadow','both'].includes(mode.value);
      for(const k of ['outlineColor','outlineSize','outlineShape','shadowColor','shadowX','shadowY']){
        if(k.startsWith('outline')?outline:shadow)style[k]??=w[k]??(k==='outlineShape'?'square':k.endsWith('Color')?'#000000':1);
        else delete style[k];
      }
      if(outline)outlineControls(group,style);
      if(shadow){field(group,style,'shadowColor','Shadow color','color');field(group,style,'shadowX','Shadow X','number');field(group,style,'shadowY','Shadow Y','number');}
    };
    mode.addEventListener('change',()=>{refresh();changed();});refresh();
  }
  const clockLabels={ampm:'AM / PM',date:'Date caption',weather:'Weather caption'};
  function clockPosition(grid,w,part){
    const period=part==='ampm',key=period?'clockAmPmPosition':part==='date'?'clockDatePosition':'clockWeatherPosition';
    const opts=period?TurtleClockWidgets.periodPositions:TurtleClockWidgets.captionPositions;
    const select=field(grid,w,key,clockLabels[part]+' position','text',opts,true);
    select.value=w[key]||(period?'inline':'bottom');
    if(period){
      select.addEventListener('change',()=>{properties();bounds();});
      if(w[key]==='free'){
        const [a,b]=TurtleClockWidgets.periodSize(w,config.width,config.height);
        for(const [axis,limit] of [['X',config.width-a],['Y',config.height-b]]){
          const k='clockAmPm'+axis,input=field(grid,w,k,'Panel '+axis,'number');
          input.value=Math.min(w[k]||0,limit);input.max=limit;
          input.addEventListener('input',()=>{if(w[k]>limit){w[k]=limit;changed();}});
        }
      }
      grid.append(element('small','tc-wide','Drag AM / PM on the panel to place it anywhere. Choose After the digits to reattach it.'));
    }
  }
  function clockControls(grid,w){
    const box=element('div','tc-clock-parts tc-wide');
    grid.append(box);
    for(const [part,key] of [['ampm','clockShowAmPm'],['date','clockShowDate'],['weather','clockShowWeather']]){
      const group=element('div','tc-prop-grid'),head=element('div','tc-wide tc-part-row');
      box.append(group);group.append(head);
      const label=clockLabels[part];
      const toggle=check(head,w,key,'Show '+(part==='ampm'?label:label.toLowerCase()));
      toggle.addEventListener('change',()=>{
        if(toggle.checked&&w.textStyles?.[part])w.textStyles[part].visible=true;
        if(!toggle.checked&&selectedPart(w)===part)focusPart=null;
        if(toggle.checked)expandedParts.add(w.id);
        changed();properties();layers();bounds();
      });
      if(w[key]){
        if(part==='ampm'&&!TurtleClockWidgets.hasPeriod(w)&&w.textStyles?.ampm?.visible!==false){
          group.append(element('small','tc-wide text-warning','The clock template already includes {ampm}. Remove that token for a separate AM / PM.'));
        }else{
          tool(head,'Edit '+label+' settings','Edit',()=>choosePart(w,part));
          clockPosition(group,w,part);
        }
      }
      if(part==='date'){
        const wrap=element('div','tc-wide tc-date-controls');group.append(wrap);
        const input=field(wrap,w,'clockDateFormat','Date format');input.maxLength=80;
        TurtleClockWidgets.dateHelp(element,input,TurtleRenderer.parts(comparison.inputs(live).timestamp,tz()),w);
      }
    }
    check(box,w,'clockLeadingZero','Leading zero on hour');
  }
  // Keep one handle per period across draws so pointer capture survives drag and resize.
  function periodHandles(){
    const root=$('periods'),seen=new Set();
    for(const w of config.widgets){
      if(w.type!=='clock'||w.hidden||w.locked||!TurtleClockWidgets.hasPeriod(w))continue;
      const cell=cells.get(w.id)?.find(item=>item.part==='ampm');
      if(!cell||(!cell.free&&(w.widgetAngle||w.layerAnimate||w.layerRotate||w.layerFlipX||w.layerFlipY||w.layerX||w.layerY||(w.layerScale||100)!==100)))continue;
      const rect=cell.rect,[x,y,a,b]=rect;
      let button=Array.from(root.children).find(item=>item.dataset.clock===w.id);
      if(!button){
        button=element('button','tc-period');button.type='button';button.dataset.clock=w.id;
        button.title='Edit AM / PM or drag to move it';button.setAttribute('aria-label',button.title);
        button.append(element('span','tc-period-size'));root.append(button);
        button.addEventListener('pointerdown',dragPeriod);
        button.onclick=e=>{if(!e.detail)choosePart(button.widget,'ampm',button.cell);};
      }
      seen.add(button);button.widget=w;button.cell=cell;
      button.classList.toggle('selected',selected===w.id&&selectedPart(w)==='ampm');
      Object.assign(button.style,{left:100*((cell.free?0:w.x)+x)/config.width+'%',top:100*((cell.free?0:w.y)+y)/config.height+'%',
        width:100*a/config.width+'%',height:100*b/config.height+'%'});
    }
    for(const node of [...root.children])if(!seen.has(node))node.remove();
  }
  function dragPeriod(e){
    if(e.button!==0)return;
    const button=e.currentTarget,w=button.widget,cell=button.cell,[cx,cy,a,b]=cell.rect;
    if(w.locked)return;
    e.preventDefault();stopFollowing();
    const resizing=e.target!==button,rect=$('stage').getBoundingClientRect();
    const x=(cell.free?0:w.x)+cx,y=(cell.free?0:w.y)+cy;
    let moving=false;
    button.setPointerCapture(e.pointerId);
    function move(ev){
      const dx=Math.round((ev.clientX-e.clientX)*config.width/rect.width),dy=Math.round((ev.clientY-e.clientY)*config.height/rect.height);
      if(!moving&&!dx&&!dy)return;
      if(!moving){
        checkpoint();moving=true;extraLayers.clear();selected=w.id;focusPart={widget:w,part:'ampm'};
        if(!w.textStyles||Array.isArray(w.textStyles))w.textStyles={};
        const style=w.textStyles.ampm??=clockSection(w);
        Object.assign(style,{partWidth:a,partHeight:b});
        Object.assign(w,{clockAmPmPosition:'free',clockAmPmX:x,clockAmPmY:y});
      }
      if(resizing)Object.assign(w.textStyles.ampm,{partWidth:Math.max(1,Math.min(config.width-x,a+dx)),partHeight:Math.max(1,Math.min(config.height-y,b+dy))});
      else Object.assign(w,{clockAmPmX:Math.max(0,Math.min(config.width-a,x+dx)),clockAmPmY:Math.max(0,Math.min(config.height-b,y+dy))});
      changed();bounds();
    }
    function end(){
      button.removeEventListener('pointermove',move);
      for(const type of ['pointerup','pointercancel','lostpointercapture'])button.removeEventListener(type,end);
      choosePart(w,'ampm',button.cell);
    }
    button.addEventListener('pointermove',move);
    for(const type of ['pointerup','pointercancel','lostpointercapture'])button.addEventListener(type,end);
  }
  function clockSection(w){
    return {font:w.font,fontSize:0,color:w.color,align:'center',fontRendering:w.fontRendering||'crisp',visible:true,text:'',textSizing:'fit'};
  }
  function clockSectionControls(grid,w,key){
    const override=w.textStyles[key],style=override||clockSection(w);
    const actions=element('div','tc-part-row tc-wide');grid.append(actions);
    tool(actions,'Open '+clockLabels[key]+' in Text studio','Text studio',()=>{focusPart={widget:w,part:key};contextBar();$('studio-open').click();});
    tool(actions,'Reset '+clockLabels[key]+' style','Reset style',()=>{checkpoint();delete w.textStyles[key];changed();properties();});
    clockPosition(grid,w,key);
    const body=element('div','tc-prop-grid tc-wide');grid.append(body);
    // Previewing a part must not create an override or mark a project dirty.
    const activate=e=>{
      if(!w.textStyles[key]&&e.target.closest('input,textarea,select,button')){
        if(e.type==='click'&&!e.target.closest('button'))return;
        w.textStyles[key]=style;
      }
    };
    for(const type of ['input','change','click'])body.addEventListener(type,activate,true);
    const size=field(body,style,'fontSize','Text height (0 = fit)','number');
    size.addEventListener('input',()=>{if(size.value!==''&&!style.fontSize){style.textSizing='fit';sizing.value='fit';changed();}});
    field(body,style,'color','Color','color');
    if(key==='ampm'){
      field(body,style,'partWidth','Width (0 = auto)','number').placeholder='0';
      field(body,style,'partHeight','Height (0 = auto)','number').placeholder='0';
    }
    fontControls(body,style,'font','Font family');
    const sizing=field(body,style,'textSizing','Sizing','text',{fit:'Fit inside box',height:'Fixed height',native:'Native grid'},true);
    sizing.value=style.textSizing||'fit';
    sizing.addEventListener('change',properties);
    field(body,style,'align','Alignment','text',{left:'Left',center:'Center',right:'Right'},true);
    field(body,style,'text','Custom text · {value} keeps live data','text',null,true);
    typographyControls(body,style);sectionEffects(body,w,style,true);partMotion(body,style,key==='ampm');
  }
  function sectionNames(w){
    if(w.type==='clock'){
      const split=['flip','stacked','diagonal','words'].includes(w.style);
      const fields=w.style==='analog'?{}:split?{hour:'Hour',minute:'Minute',second:'Seconds'}:
        {value:'Clock value',hour:'Hour',minute:'Minute',second:'Seconds',separator:'Time separator'};
      if(!w.seconds)delete fields.second;
      if(w.clockShowAmPm)fields.ampm=clockLabels.ampm;
      if(w.clockShowDate)fields.date=clockLabels.date;
      if(w.clockShowWeather)fields.weather=clockLabels.weather;
      return Object.keys(fields).length?fields:null;
    }
    return w.type==='countdown'?{title:'Title',caption:'Days / units caption',value:'Number / badge',completed:'Completed message',icon:'Icon'}:w.type==='tune'?(w.tuneLayout==='inline'?{value:'Station line'}:{label:'Tune To label',value:'Station / band',band:'Radio band'}):w.type==='birthday'?{title:'Birthday greeting',value:'Names / age',empty:'No upcoming birthdays'}:null;
  }
  const expandedParts=new Set();
  function choosePart(w,part,hit=null){
    // Selecting a part can also select a new layer on the first click.
    focusPart={widget:w,part,hit};
    if(w.type==='clock')expandedParts.add(w.id);
    (w.type==='scoreboard'?scoreTextSelection:textSectionChoice).set(w.id,part);
    stopFollowing();select(w.id);
    const box=$(w.type==='scoreboard'?'scoreboard-text':'text-sections');
    if(box){
      designer?.reveal(box);box.open=true;
      const pick=box.querySelector('select');
      pick?.focus({preventScroll:true});$('inspector').scrollTop=0;
      if(!hit||w.type==='clock')pick?.scrollIntoView({block:'nearest'});
    }
    contextBar();
  }
  function textSections(w,wrap){
    const sections=sectionNames(w);if(!sections)return;
    const box=element('details','mt-2 border rounded p-2');box.id='tc-text-sections';box.open=propertyPanels.get(w.id)?.has(box.id)||false;box.append(element('summary','fw-semibold','Individual text sections'));wrap.append(box);const grid=element('div','tc-prop-grid mt-2');box.append(grid);
    if(w.type==='clock'&&!Object.hasOwn(clockLabels,focusPart?.part))grid.append(element('small','tc-wide','Enable captions in Content. A custom template takes priority over separate digits.'));
    if(w.type!=='clock')grid.append(element('small','tc-wide','Combine {value} with {time}, {date}, {weekday}, {temp}, {location} or {weather}. Station text also supports {label}, {station} and {band}.'));
    const choice=textSectionChoice.get(w.id),selectedPart=Object.hasOwn(sections,choice)?choice:Object.keys(sections)[0];
    const view={part:selectedPart};
    field(grid,view,'part','Text section','text',sections,true).addEventListener('change',()=>{
      textSectionChoice.set(w.id,view.part);focusPart={widget:w,part:view.part};properties();bounds();
    });
    if(!w.textStyles||Array.isArray(w.textStyles))w.textStyles={};
    if(w.type==='clock'&&Object.hasOwn(clockLabels,selectedPart)){
      clockSectionControls(grid,w,selectedPart);return;
    }
    const enabled=Object.hasOwn(w.textStyles,selectedPart),label=element('label','tc-check tc-wide'),input=element('input','form-check-input');input.type='checkbox';input.checked=enabled;input.dataset.partOverride=selectedPart;label.append(input,document.createTextNode('Customize this section'));grid.append(label);input.addEventListener('change',()=>{checkpoint();if(input.checked)w.textStyles[selectedPart]={font:w.font,fontSize:0,color:w.color,align:w.align||'center',fontRendering:w.fontRendering||'crisp',visible:true,text:''};else delete w.textStyles[selectedPart];changed();properties();});if(w.type==='countdown'&&selectedPart==='icon'){
      field(grid,w,'countdownIconMode','Picture','text',{event:'Event',month:'Month',custom:'Custom emoji',none:'None'},true).addEventListener('change',properties);
      if(w.countdownIconMode==='custom')field(grid,w,'countdownIcon','Emoji','text',null,true).maxLength=32;
    }
    if(!enabled)return;const style=w.textStyles[selectedPart];fontControls(grid,style,'font','Section font family');field(grid,style,'fontSize','Section text height (px, 0 = fit)','number');field(grid,style,'color','Section text color','color');field(grid,style,'align','Section text alignment','text',{left:'Left',center:'Center',right:'Right'},true);field(grid,style,'text','Custom text / {value} (blank = automatic)','text',null,true);check(grid,style,'visible','Show section');typographyControls(grid,style);sectionEffects(grid,w,style);partMotion(grid,style);
  }
  function partMotion(grid,style,skipSize=false){
    const box=element('details','tc-wide border rounded p-2'),body=element('div','tc-prop-grid mt-2');
    box.append(element('summary','fw-semibold','Section box and movement'),body);grid.append(box);
    if(!skipSize)for(const [key,title] of [['partWidth','Box width'],['partHeight','Box height']]){
      field(body,style,key,title+' (px, 0 = auto)','number').placeholder='0';
    }
    const menu=field(body,style,'textMotion','Movement','text',{'':'Use default',none:'Still',scrollOverflow:'Scroll only if too wide',scrollLeft:'Scroll left',scrollRight:'Scroll right',scrollUp:'Scroll up',scrollDown:'Scroll down',float:'Float',tilt:'Rock',pop:'Grow'},true);
    menu.addEventListener('input',()=>{if(!menu.value)delete style.textMotion;});
    field(body,style,'motionSpeed','Scroll speed (px/s)','number').placeholder='10';
    field(body,style,'motionPeriod','Cycle (s)','number').placeholder='3';
    body.append(element('small','tc-wide','Use text offsets to position this part. Each part stays inside its own cell.'));
  }
  function pictureControls(w,wrap){
    const box=element('details','mt-2 border rounded p-2'),grid=element('div','tc-prop-grid mt-2');
    const text=w.type==='text';
    box.id='tc-picture-motion';box.open=text||propertyPanels.get(w.id)?.has(box.id)||false;
    box.append(element('summary','fw-semibold',text?'Text block movement':'Artwork size and movement'),grid);wrap.append(box);
    const num=(key,label,fallback=0)=>{field(grid,w,key,label,'number').placeholder=String(fallback);};
    const pick=(key,label,items,refresh=false)=>{const control=field(grid,w,key,label,'text',items,true);control.value=w[key]??Object.keys(items)[0];if(refresh)control.addEventListener('change',properties);};
    if(text){
      pick('textFlow','Moving text',{block:'Whole message',words:'One word at a time',vertical:'Vertical letters · up to 128'},true);
      if(w.textFlow==='words')num('wordSeconds','Seconds per word',1);
      const center=element('button','btn btn-sm btn-outline-secondary tc-wide','Enter from left and hold at center');
      center.type='button';center.onclick=()=>{
        checkpoint();Object.assign(w,{pictureMotion:'vector',artX:-w.w,artY:0,artEndX:0,artEndY:0,artAlign:'center',artVertical:'middle',travelRepeat:'once',travelReverse:false,travelTiming:'duration',travelSeconds:2,startHold:0,endHold:0,artAngle:0,artEndAngle:0,artScale:100,artEndScale:100});
        w.artX=-Math.ceil((w.w+TurtlePictures.position(w,w.w,w.h,w.w,w.h,0)[0])/2);
        changed();properties();replayPreview();
      };grid.append(center);
    }
    const mode=w.pictureMotion||(text?'left':'still');
    pick('pictureMotion','Movement',{still:'Stationary',left:'Move left',right:'Move right',up:'Move up',down:'Move down',upLeft:'Up left',upRight:'Up right',downLeft:'Down left',downRight:'Down right',vector:'Custom start and end',bounce:'Bounce',wiggle:'Wiggle',peekUp:'Peek from bottom',peekDown:'Peek from top',peekLeft:'Peek from right',peekRight:'Peek from left',peek90:'Peek 90° from left',peek180:'Peek 180° from top',peek270:'Peek 270° from right',zoomIn:'Zoom in',zoomOut:'Zoom out',rotate:'Rotate',wave:'Flag wave',tileLeft:'Tile left',tileRight:'Tile right',tileUp:'Tile up',tileDown:'Tile down'},true);
    const full=element('button','btn btn-sm btn-outline-secondary tc-wide','Use full panel for travel');full.type='button';full.disabled=w.locked;
    full.onclick=()=>{checkpoint();if(!w.artWidth&&!w.artHeight&&!w.artNative){w.artWidth=w.w;w.artHeight=w.h;}Object.assign(w,{x:0,y:0,w:config.width,h:config.height});changed();bounds();properties();};grid.append(full);
    grid.append(element('small','tc-wide',text?'Width and height set the block used to fit the text. The widget clips its travel. Set both dimensions smaller for a bounce.':'The widget clips the moving art. Set one dimension to preserve proportions. Leave both at zero for widget or native size. Artwork is limited to 65,536 pixels.'));
    num('artWidth',text?'Block width (px)':'Art width (px)');num('artHeight',text?'Block height (px)':'Art height (px)');if(!text)check(grid,w,'artNative','Use native size when both are zero');
    pick('artAlign','Horizontal anchor',{center:'Center',left:'Left',right:'Right'});pick('artVertical','Vertical anchor',{middle:'Middle',top:'Top',bottom:'Bottom'});
    num('artX','X offset (px)');num('artY','Y offset (px)');num('artScale','Scale (%)',100);num('artAngle','Angle (°)');
    if(mode!=='still'){
      if(mode==='vector'){num('artEndX','End X offset');num('artEndY','End Y offset');}
      num('artEndScale','End scale (%)',100);num('artEndAngle','End angle (°)');
      const timed=['wiggle','rotate','wave','bounce','zoomIn','zoomOut'].includes(mode);
      if(!timed)pick('travelTiming','Travel timing',{speed:'Pixels per second',duration:'Fixed duration'},true);
      if(timed||w.travelTiming==='duration')num('travelSeconds','Travel (s)',5);else num('travelSpeed','Speed (px/s)',30);
      pick('travelRepeat','Repeat',{loop:'Loop',once:'Once and hold',pingpong:'Back and forth'});
      pick('travelEase','Pacing',{linear:'Linear',smooth:'Slow start and end'});
      check(grid,w,'travelReverse','Reverse travel');num('artGap','Repeat gap (px)');num('startHold','Start hold (s)');num('endHold','End hold (s)');
    }
    if(!text){
      num('gifSpeed','GIF speed (%)',100);check(grid,w,'gifLoop','Loop GIF').checked=w.gifLoop!==false;
    }
    const guide=element('details','tc-wide'),canvas=element('canvas','tc-motion-diagram');
    guide.id='tc-motion-guide';guide.open=propertyPanels.get(w.id)?.has(guide.id)||false;
    guide.append(element('summary','','Movement path'),canvas,element('small','','Blue shows the widget. Gold shows the starting artwork box. White traces its center over one pass, before layer effects and transparent trim.'));
    grid.prepend(guide);
    function plot(){
      if(!guide.open||!box.open||!canvas.isConnected||document.hidden)return;
      const record=live.images?.find(item=>item.id===w.image),info=record?.animation||record;
      const crop=(size,a,b)=>Math.max(1,size-Math.floor(size*(a||0)/100)-Math.floor(size*(b||0)/100));
      const sw=crop(info?.width||w.w,w.cropLeft,w.cropRight),sh=crop(info?.height||w.h,w.cropTop,w.cropBottom);
      const path={...w,travelTiming:'duration',travelSeconds:1,travelRepeat:'once',startHold:0,endHold:0};
      const points=Array.from({length:65},(_,i)=>TurtlePictures.position(path,w.w,w.h,sw,sh,i/64));
      const x=Math.min(0,...points.map(p=>p[2])),y=Math.min(0,...points.map(p=>p[3]));
      const width=Math.max(w.w,...points.map(p=>p[0]+p[2]))-x,height=Math.max(w.h,...points.map(p=>p[1]+p[3]))-y;
      canvas.width=500;canvas.height=240;
      const d=canvas.getContext('2d'),scale=Math.min(470/width,210/height);
      d.translate(250-(x+width/2)*scale,120-(y+height/2)*scale);d.scale(scale,scale);
      d.fillStyle='#12385b';d.fillRect(0,0,w.w,w.h);d.strokeStyle='#60bafd';d.lineWidth=3/scale;d.strokeRect(0,0,w.w,w.h);
      const [a,b,left,top,turn]=points[0];
      d.save();d.strokeStyle='#fcca56';d.translate(left+a/2,top+b/2);d.rotate(turn*Math.PI/180);d.strokeRect(-a/2,-b/2,a,b);d.restore();
      d.beginPath();d.strokeStyle='white';
      for(const [pw,ph,px,py] of points)d.lineTo(px+pw/2,py+ph/2);
      d.stroke();d.beginPath();d.arc(left+a/2,top+b/2,6/scale,0,2*Math.PI);d.fillStyle='#fcca56';d.fill();
    }
    guide.ontoggle=box.ontoggle=plot;
    grid.addEventListener('input',plot);
    if(guide.open)requestAnimationFrame(plot);
  }
  function layerControls(w,wrap){
    const box=element('details','mt-2 border rounded p-2');box.id='tc-layer-settings';box.open=propertyPanels.get(w.id)?.has(box.id)||false;box.append(element('summary','fw-semibold','Layer blending, color and picture motion'));wrap.append(box);const grid=element('div','tc-prop-grid mt-2');box.append(grid);
    field(grid,w,'blendMode','Blend with lower layers','text',{normal:'Normal',add:'Add / lights',screen:'Screen',multiply:'Multiply',difference:'Difference',lighten:'Lighten',darken:'Darken',overlay:'Overlay'},true);field(grid,w,'layerOpacity','Layer opacity (%)','number');field(grid,w,'layerBrightness','Brightness (%)','number');field(grid,w,'layerContrast','Contrast','number');field(grid,w,'layerHue','Hue shift (degrees)','number');field(grid,w,'layerSaturation','Saturation (%)','number');
    field(grid,w,'paletteMode','Color palette','text',{original:'Original colors',tint:'Tint with first palette color',horizontal:'Palette across the layer',luminance:'Map brightness to palette'},true);
    w.colorPalette=w.colorPalette||[];const colors=element('div','tc-wide tc-actions');grid.append(colors);w.colorPalette.forEach((value,i)=>{const input=element('input','form-control form-control-color');input.type='color';input.value=value;input.setAttribute('aria-label','Palette color '+(i+1));input.addEventListener('focus',checkpoint,{once:true});input.addEventListener('input',()=>{w.colorPalette[i]=input.value;changed();});colors.append(input);});
    for(const [title,run] of [['Add color',()=>w.colorPalette.push('#ffcf4a')],['Remove color',()=>w.colorPalette.pop()]]){const button=element('button','btn btn-sm btn-outline-secondary',title);button.type='button';button.disabled=title==='Add color'?w.colorPalette.length>=8:!w.colorPalette.length;button.addEventListener('click',()=>{checkpoint();run();changed();properties();});colors.append(button);}
    check(grid,w,'chromaKey','Make a background color transparent');field(grid,w,'chromaColor','Transparent color','color');field(grid,w,'chromaTolerance','Color tolerance','number');
    check(grid,w,'layerFlipX','Flip horizontally');check(grid,w,'layerFlipY','Flip vertically');field(grid,w,'layerScale','Start / static scale (%)','number');field(grid,w,'layerRotate','Start / static rotation','number');field(grid,w,'layerX','Start / static X (%)','number');field(grid,w,'layerY','Start / static Y (%)','number');
    check(grid,w,'layerAnimate','Animate position, scale and rotation',true);field(grid,w,'layerScaleEnd','End scale (%)','number');field(grid,w,'layerRotateEnd','End rotation','number');field(grid,w,'layerXEnd','End X (%)','number');field(grid,w,'layerYEnd','End Y (%)','number');field(grid,w,'layerSeconds','Motion time (s)','number');check(grid,w,'layerLoop','Loop layer motion');
    const reset=element('button','btn btn-sm btn-outline-secondary tc-wide','Reset layer transform');
    reset.type='button';reset.title='Restore position, rotation, scale and flips. Animation keys are kept.';
    reset.onclick=()=>{
      checkpoint();
      Object.assign(w,{widgetAngle:0,layerX:0,layerY:0,layerXEnd:0,layerYEnd:0,layerScale:100,layerScaleEnd:100,layerRotate:0,layerRotateEnd:0,layerFlipX:false,layerFlipY:false,layerAnimate:false});
      changed();properties();bounds();
    };
    grid.append(reset);
    TurtleKeyframes({w,box,element,tool,checkpoint,changed,properties,seek:time=>{
      comparison.cancel(true);stopFollowing();
      previewHold=Math.min(sceneCurrent()?.duration??15,Math.max(0,time));draw();
    }});
    box.append(element('p','small text-body-secondary','Motion stays inside this widget. Use image fit/crop first, then animate its scale and position. Static color and blending controls work on every widget. Save to apply to panels.'));
  }
  function labelControls(grid,w){
    function section(title){
      const box=element('details','tc-wide border rounded p-2'),inner=element('div','tc-prop-grid mt-2');
      box.append(element('summary','fw-semibold',title),inner);grid.append(box);return inner;
    }
    function label(body,key,title,example,limit=80){
      const input=field(body,w,key,title,'text',null,true);
      input.maxLength=limit;input.placeholder=example;
    }
    if(w.type==='countdown'){
      const body=section('Countdown labels and separators');
      label(body,'missingTarget','No target date','SET DATE');
      label(body,'missingCaption','No target caption','CHOOSE A TARGET');
      if(w.format==='days'){
        if(w.countdownStyle==='badge'){
          label(body,'singleDay','One day','DAY',40);label(body,'manyDays','Multiple days','DAYS',40);
        }else if(w.countdownStyle==='card'){
          label(body,'singleCaption','One day left','DAY TO GO');label(body,'manyCaption','Multiple days left','DAYS TO GO');
        }else label(body,'daySuffix','Day abbreviation','D',12);
      }else{
        label(body,'timeSeparator','Time separator',':',8);
        if(w.format!=='hms')label(body,'daySuffix','Day abbreviation','D',12);
        if(w.format==='compact')label(body,'hourSuffix','Hour abbreviation','H',12);
        if(w.countdownStyle==='card'){
          const [key,fallback]=w.format==='compact'?['compactCaption','TIME TO GO']:w.format==='hms'?['hmsCaption','HRS : MIN : SEC']:['fullCaption','DAYS · HRS : MIN : SEC'];
          label(body,key,'Timer caption',fallback);
        }
      }
      return;
    }
    if(w.type==='birthday'){
      label(grid,'birthdayFormat','Birthday line · blank uses the standard name and age','{name} turns {age} in {days} days',200);
      return;
    }
    const strip=['weekday','weekdays'].includes(w.type);
    if(strip&&w.weekdayMode==='all'){
      field(grid,w,'weekDirection','Week layout','text',{column:'Vertical',row:'Horizontal'},true).value=w.weekDirection||'column';
      field(grid,w,'weekStart','First day of week','text',['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'],true).value=w.weekStart??0;
      field(grid,w,'weekGap','Day gap (px)','number').placeholder='1';
    }
    if(!['clock','text','ticker','date','weekday','weekdays','tune','temperature','wind','humidity','weather'].includes(w.type)||w.type==='ticker'&&w.source==='espn'||w.type==='clock'&&w.style==='analog'||w.type==='tune'&&w.tuneLayout!=='inline')return;
    if(!['temperature','wind','humidity','weather'].includes(w.type)){
      const body=section('Calendar names and separators');
      body.append(element('small','tc-wide','Separate names with | starting with Monday or January. Leave a position empty to use the default.'));
      label(body,'weekdayNames','Weekdays','Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday',280);
      label(body,'weekdayShortNames','Short weekdays','Mo|Tu|We|Th|Fr|Sa|Su',140);
      label(body,'monthNames','Months','January|February|March|…',480);
      label(body,'monthShortNames','Short months','Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec',240);
      if(w.type!=='clock'||w.style!=='flip')label(body,'timeSeparator','Time separator',':',8);
      label(body,'dateSeparator','Date separator','Use format default',8);
    }
    const body=section('Weather text and units');
    label(body,'locationLabel','Location label for {location}','Home');
    label(body,'weatherFallback','Missing reading','Use default placeholder');
    label(body,'temperatureUnit','Temperature suffix','°F / °C',16);
    label(body,'windUnit','Wind suffix','MPH / KPH',16);
    label(body,'humidityUnit','Humidity suffix','%',16);
    if(['temperature','wind','humidity','weather'].includes(w.type))check(body,w,'hideMissing','Hide this line if the reading is missing');
    body.append(element('small','tc-wide','Suffixes change the label. Choose units in the weather settings to convert readings.'));
  }
  function organizeInspector(grid,w){
    const sections=new Map();let last='Content';
    for(const child of [...grid.children]){
      const key=child.querySelector('[data-prop]')?.dataset.prop||'';
      let title='Content';
      if(child.id==='tc-scoreboard-text')title='Sections';
      else if(child.id==='tc-transition-options')title='Transitions';
      else if(['x','y','w','h'].includes(key))title='Position and size';
      else if(/^(font|align|textSizing|textMetrics|effectFit|letterSpacing|wordSpacing|lineSpacing|textWidth|textPadding|verticalAlign|wrap)/.test(key))title='Typography';
      else if(/color|accent|shadow|outline|background|opacity|depth/i.test(key))title='Colors and appearance';
      else if(/^(motion|textMotion|speed|gap|direction)/.test(key))title='Movement';
      else if(!key&&child.tagName!=='LABEL')title=last;
      last=title;
      if(!sections.has(title))sections.set(title,[]);
      sections.get(title).push(child);
    }
    for(const [title,children] of sections){
      const box=element('details','tc-wide tc-group'),inner=element('div','tc-prop-grid mt-2');
      box.id='tc-props-'+title.split(' ')[0].toLowerCase();box.open=propertyPanels.get(w.id)?.has(box.id)??true;
      if(title==='Typography'&&selection().length===1){
        const launch=tool(inner,'Open text studio','Text studio',()=>{
          focusPart=null;contextBar();$('studio-open').click();
        });
        launch.classList.add('tc-wide');
      }
      inner.append(...children);
      if(title==='Position and size'){
        const tools=element('div','tc-wide tc-align');inner.append(tools);
        for(const [axis,label] of [['x','Horizontal'],['y','Vertical']]){
          const span=axis==='x'?'w':'h',limit=axis==='x'?config.width:config.height;
          (axis==='x'?['Left','Center','Right']:['Top','Middle','Bottom']).forEach((name,i)=>tool(tools,label+' · '+name,name,()=>{
            const items=selection(),rect=layout.box(items);if(!rect||items.some(w=>w.locked))return;
            checkpoint();const delta=Math.round((limit-rect[span])*i/2)-rect[axis];
            for(const item of items)item[axis]+=delta;
            changed();bounds();properties();
          },selection().some(w=>w.locked)));
        }
      }
      box.append(element('summary','fw-semibold',title),inner);grid.append(box);
    }
  }
  function properties(){
    refreshArrange();
    const pane=$('inspector'),old=$('properties'),same=old.dataset.widget===current()?.id,scroll=pane.scrollTop;
    const active=document.activeElement,key=active?.dataset?.prop;
    const sameField=()=>[...old.querySelectorAll('[data-prop]')].filter(el=>el.dataset.prop===key);
    const index=key&&same&&old.contains(active)?sameField().indexOf(active):-1;
    const expanded=same?[...old.querySelectorAll('details:not([id])[open]')].map(el=>el.querySelector('summary')?.textContent):[];
    teamBadges.reset();
    const wrap=$('properties'),previousId=wrap.dataset.widget,openActions=wrap.querySelector('[data-score-actions]');if(previousId){propertyPanels.set(previousId,new Set([...wrap.querySelectorAll('details[id][open]')].map(el=>el.id)));if(openActions?.open)sportsActionsOpen.add(previousId);else sportsActionsOpen.delete(previousId);}wrap.replaceChildren();const w=current();wrap.dataset.widget=w?.id||'';contextBar();if(!w){designer?.inspect(null);wrap.append(element('p','text-body-secondary','Select a widget from the preview or layer list.'));return;}
    const grid=element('div','tc-prop-grid');wrap.append(grid);field(grid,w,'name','Widget name','text',null,true);
    for(const [key,title] of [['x','X (px)'],['y','Y (px)'],['w','Width'],['h','Height']])field(grid,w,key,title,'number');
    const hasText=!['video','image','marquee','rectangle','line','icon','shape'].includes(w.type)&&!(w.type==='clock'&&w.style==='analog');
    const allDays=['weekday','weekdays'].includes(w.type)&&w.weekdayMode==='all';
    if(hasText){
      fontControls(grid,w,'font',w.type==='scoreboard'?'Score / VS font':'Font family');field(grid,w,'fontSize',w.type==='ticker'?'Text height (px, 0 = fit, max 512)':w.type==='countdown'?'Number height (px, 0 = fit)':w.type==='scoreboard'?'Score / VS height (px, 0 = fit)':'Text height (px, 0 = fit)','number',null,true);
      if(isOSFont(w.font))field(grid,w,'fontRendering','Font rendering','text',{crisp:'Crisp pixels',smooth:'Smooth edges'},true);
      field(grid,w,'textSizing',w.type==='scoreboard'?'Score / VS sizing':'Text sizing','text',{fit:'Fit inside box',height:'Exact pixel height · clip overflow',native:'Native font size · clip overflow'},true).addEventListener('change',properties);
      field(grid,w,'textMetrics','Letter proportions','text',{legacy:'Legacy · stretch ink to height',natural:'Natural · fixed baseline'},true).value=w.textMetrics||'legacy';
      const margins=field(grid,w,'effectFit','Space for outline, shadow and depth','text',{'':'Auto · protect small text',inside:'Fit letters and effects inside',clip:'Keep letter size · clip effects'},true);
      margins.addEventListener('input',()=>{if(!margins.value){delete w.effectFit;changed();}});
      const fontNote=element('p','small text-body-secondary tc-wide','Natural keeps the same baseline for capitals, lowercase and punctuation. Fit can shrink wide lines. Native uses the pixel grid or an OS font line height.');fontNote.id='tc-font-sizing-help';grid.append(fontNote);
      if(w.type==='text'||w.type==='ticker'||w.type==='clock'){
        const measurement=element('div','small tc-wide fw-semibold');measurement.id='tc-text-measurement';grid.append(measurement);
      }
      typographyControls(grid,w,w.type==='ticker');
      field(grid,w,'align',w.type==='scoreboard'?'Score / VS alignment':'Text alignment','text',{left:'Left',center:'Center',right:'Right'},true);
    }
    if(!['video','image','marquee'].includes(w.type))field(grid,w,'color',allDays?'Today’s weekday color':w.type==='scoreboard'?'Score / VS color':w.type==='countdown'?'Number / time color':w.type==='tune'?'Station / frequency color':w.type==='icon'?'Cloud / weather color':['line','rectangle'].includes(w.type)?'Border / line color':w.type==='clock'&&w.style==='analog'?'Clock hands color':'Text color','color');
    if(w.type==='clock')clockControls(grid,w);
    if(w.type==='birthday'){field(grid,w,'birthdayPerson','Person','text',Object.fromEntries([['','Everyone in calendar'],...(config.birthdays||[]).map(p=>[p.id,p.name])]),true);field(grid,w,'birthdayDays','Show upcoming birthdays (days; 0 = today)','number',null,true);field(grid,w,'birthdayGreeting','Greeting','text',null,true);field(grid,w,'birthdayEmpty','Text when no birthday (blank = hidden)','text',null,true);check(grid,w,'birthdayAge','Show age when birth year is set');}
    if(w.type==='shape'){field(grid,w,'shape','Shape','text',{circle:'Circle',square:'Square',triangle:'Triangle',diamond:'Diamond',star:'Star',heart:'Heart',tree:'Tree',snowflake:'Snowflake',hexagon:'Hexagon'},true);check(grid,w,'shapeFilled','Filled shape');field(grid,w,'shapeThickness','Outline thickness','number');}
    if(w.type==='scoreboard')scoreboardTextControls(w,grid);
    if(w.type==='icon')field(grid,w,'accent','Sun / moon / rain color','color');
    if(w.type==='tune')field(grid,w,'accent','TUNE TO label color','color');
    if(w.type==='countdown'&&w.countdownStyle!=='plain')field(grid,w,'accent','Title / caption color','color');
    if(allDays)field(grid,w,'dimColor','Other weekdays color','color');
    else if(w.type==='clock'&&w.style==='analog')field(grid,w,'dimColor','Dial / markers color','color');
    else if(w.type==='clock'&&w.style==='flip')field(grid,w,'dimColor','Flip card color','color');
    else if(['seven','sevenSolid'].includes(w.font)&&hasText&&!['weekday','weekdays','weather'].includes(w.type))field(grid,w,'dimColor','Unlit digit segments','color');
    if(hasText){
      field(grid,w,'textDepth',w.type==='scoreboard'?'Score 3D depth (0 = flat)':'3D text depth (0 = flat)','number').addEventListener('change',properties);
      if(w.textDepth){field(grid,w,'depthColor','3D side color','color');field(grid,w,'depthDirection','3D direction','text',{downright:'Down / right',downleft:'Down / left',upright:'Up / right',upleft:'Up / left'},true);}
      const motion=field(grid,w,'textMotion',w.type==='scoreboard'?'Score animation':'Text animation','text',{none:'None',scrollOverflow:'Scroll only if too wide',scrollLeft:'Scroll left',scrollRight:'Scroll right',scrollUp:'Scroll up',scrollDown:'Scroll down',pop:'3D pop / grow',float:'Float',tilt:'Tilt / rock',flipHorizontal:'3D horizontal flip',flipVertical:'3D vertical flip',spin:'Spin / rotate',trainToward:'Perspective train · toward audience',trainAway:'Perspective train · away from audience',approach:'Fly toward audience',recede:'Fly away from audience',...(w.type==='text'?{path:'Move a text block · choose path below'}:{})},true);
      motion.addEventListener('change',()=>{if(w.textMotion==='path')w.pictureMotion??='left';properties();});
      if(w.textMotion?.startsWith('scroll')||w.textMotion?.startsWith('train')){field(grid,w,'motionSpeed','Scroll speed (px/s)','number');field(grid,w,'motionGap','Scroll gap (px)','number');if(w.textMotion.startsWith('train'))field(grid,w,'motionAmount','Perspective depth','number');}
      else if(w.type==='text'&&w.textMotion==='path')pictureControls(w,wrap);
      else if(w.textMotion&&w.textMotion!=='none'){field(grid,w,'motionPeriod','Animation cycle (s)','number');if(['pop','float','tilt','trainToward','trainAway'].includes(w.textMotion))field(grid,w,'motionAmount','Animation amount','number');}
      grid.append(element('p','small text-body-secondary tc-wide','For a one-time 3D grow-and-hold entrance, choose In transition → 3D fly / grow below. Scrolling and rotation loop while this widget is displayed.'));
      const effect=field(grid,w,'textEffect',w.type==='scoreboard'?'Score outline / shadow':'Text outline / shadow','text',{none:'None',outline:'Outline',shadow:'Shadow',both:'Outline + shadow'},true);effect.addEventListener('change',properties);
      if(['outline','both'].includes(w.textEffect))outlineControls(grid,w);
      if(['shadow','both'].includes(w.textEffect)){field(grid,w,'shadowColor','Shadow color','color');field(grid,w,'shadowX','Shadow X (px)','number');field(grid,w,'shadowY','Shadow Y (px)','number');}
      if(w.textEffect&&w.textEffect!=='none')wrap.append(element('p','small text-body-secondary','Choose Keep letter size to let effects extend to the widget edge.'));
    }
    const transitions=element('details','tc-wide border rounded p-2 mt-2');transitions.id='tc-transition-options';transitions.open=window.TurtleEffects.configured(w);transitions.append(element('summary','fw-semibold','Widget transitions'));
    const transitionGrid=element('div','tc-prop-grid mt-2');transitions.append(transitionGrid);grid.append(transitions);
    for(const side of ['in','out']){
      field(transitionGrid,w,side+'Transition',side==='in'?'In transition':'Out transition','text',window.TurtleEffects.labels(side),true).addEventListener('change',()=>{replayPreview();properties();});
      if((w[side+'Transition']||'none')!=='none')field(transitionGrid,w,side+'Seconds',side==='in'?'In time (s)':'Out time (s)','number');
    }
    field(transitionGrid,w,'startDelay','Start delay (s)','number');field(transitionGrid,w,'displaySeconds','Display time (0 = until scene ends)','number');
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
      field(grid,w,'tuneLayout','Tune To layout','text',{stacked:'Label above station',inline:'One line'},true).addEventListener('change',properties);
    }
    if(w.type==='video'||w.type==='image')tool(wrap,'Browse the media library','Browse media',()=>$('open-media').click());
    if(!customSession&&['video','image','scoreboard','temperature','weather','humidity','wind','icon'].includes(w.type)){
      const options={default:w.type==='scoreboard'?'Team or schedule card':'Widget default',hide:'Hide widget',text:'Show a message',image:'Show a still image'};
      const choice=field(grid,w,'unavailable',w.type==='scoreboard'?'When no game is available':'When source is unavailable','text',options,true);
      choice.value=w.unavailable||'default';choice.addEventListener('change',properties);
      if(w.unavailable==='text')field(grid,w,'fallbackText','Fallback message','text',null,true).maxLength=120;
      if(w.unavailable==='image')imageOptions(field(grid,w,'fallbackImage','Fallback image','text',{},true),w.fallbackImage);
      if((w.image&&!(live.images||[]).some(i=>i.id===w.image))||(w.videoFile&&w.videoSource!=='url'&&!(live.videos||[]).some(v=>v.id===w.videoFile)))
        grid.append(element('small','tc-wide text-warning','Source file missing. Choose another file or set a fallback.'));
    }
    if(w.type==='video')videoControls(w,wrap);
    if(w.type==='image'){pictureControls(w,wrap);for(const [key,title] of [['cropLeft','Crop left (%)'],['cropRight','Crop right (%)'],['cropTop','Crop top (%)'],['cropBottom','Crop bottom (%)']])field(grid,w,key,title,'number');if(customSession)check(grid,w,'celebrationTeamLogo','Use scoring team logo');
      const choices=Object.fromEntries([['','Choose an image…'],...(live.images||[]).map(im=>[im.id,im.name+' · '+im.width+' × '+im.height+(im.animation?' · GIF · '+im.animation.frames+' frames':'')])]);
      field(grid,w,'image','Uploaded image','text',choices,true);field(grid,w,'fit','Image fit','text',{contain:'Fit inside',cover:'Fill / crop',stretch:'Stretch'},true);field(grid,w,'opacity','Image opacity (%)','number',null,true);
      check(grid,w,'trimTransparent','Trim transparent margins');
      check(grid,w,'transparentBlack','Make black transparent',true);
      if(w.transparentBlack){
        const cutoff=field(grid,w,'blackThreshold','Black threshold (0–255)','number',null,true);
        cutoff.value=w.blackThreshold??0;
        cutoff.title='A pixel disappears when all three colors are at or below this level. Zero removes pure black.';
      }
      const upload=element('button','btn btn-outline-secondary mt-2','Upload an image');upload.type='button';upload.addEventListener('click',()=>$('upload').click());wrap.append(upload);
    }
    if(w.type==='scoreboard')scoreboardControls(w,wrap);
    if(w.type==='ticker'){
      const source=field(grid,w,'source','Ticker source','text',{custom:'Custom text / show information',espn:'ESPN scores'},true);source.addEventListener('change',properties);
      field(grid,w,'text',w.source==='espn'?'Custom message before scores (optional)':'Scrolling text / template','text',null,true);
      if(!w.textMotion?.startsWith('scroll')&&!w.textMotion?.startsWith('train')||w.source==='espn'&&w.sportsLogos&&w.textMotion?.startsWith('train')){
        field(grid,w,'speed','Speed (px/s)','number');field(grid,w,'direction','Direction','text',{left:'Scroll left',right:'Scroll right'});field(grid,w,'gap','Gap between repeats (px)','number',null,true);}
      emojiHelp(wrap);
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
    if(w.type==='clock'){field(grid,w,'style','Clock style','text',{digital:'Digital (chosen font)',flip:'Flip cards',analog:'Analog dial',stacked:'Stacked hour / minute',diagonal:'Diagonal split',words:'Word clock',dots:'Dot digits',ring:'Seconds ring'},true).addEventListener('change',properties);if(w.style!=='analog')check(wrap,w,'hour24','24-hour clock');check(wrap,w,'seconds','Show seconds (one frame per second)',true).addEventListener('change',layers);}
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
        fontControls(grid,w,'countdownLabelFont','Title / caption font');
        wrap.append(element('p','small text-body-secondary mt-2','Holiday cards work best around 100 × 32 pixels or larger. Compact badge fits a shorter box. Drag to resize everything together.'));
      }
      if(w.countdownPreset==='newyear'){
        if(w.newYearAnimation==null)w.newYearAnimation=true;
        newYearBallPicker(w,wrap);
        check(wrap,w,'newYearAnimation','Final minute ball drop + midnight fireworks',true);
        wrap.append(element('p','small text-body-secondary','On New Year’s Eve, the emoji becomes a still ball and tower. Shows hours and minutes together (5H 25M), then minutes alone, then seconds in the last minute, with no leading zeros. Fireworks run for 90 seconds after midnight. Use a full-panel widget for the largest animation.'));
        const buttons=element('div','tc-actions');wrap.append(buttons);
        for(const [title,offset] of [['Preview ball drop',-60],['Preview fireworks',0]]){
          const b=element('button','btn btn-outline-secondary btn-sm',title);b.type='button';buttons.append(b);
          b.addEventListener('click',()=>{
            const target=TurtleRenderer.countdownTarget(w,now(),tz());
            if(!Number.isFinite(target)){message('Choose a valid New Year target first.',true);return;}
            newYearPreview={id:w.id,target,offset,started:performance.now()};
            if(!$('show-preview').checked)$('show-preview').click();
            schedulePreview();draw();
          });
        }
        const stop=element('button','btn btn-outline-secondary btn-sm','Back to live countdown');stop.type='button';buttons.append(stop);stop.addEventListener('click',()=>{newYearPreview=null;schedulePreview();draw();});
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
    check(wrap,w,'locked','Lock position and size').addEventListener('change',layers);
    if(['date','weekday','weekdays','temperature','weather','humidity','wind'].includes(w.type)||
       w.type==='clock'&&['digital','dots','ring'].includes(w.style)||w.type==='tune'&&w.tuneLayout==='inline')
      field(grid,w,'textTemplate','Text template · blank uses {value}','text',null,true);
    labelControls(grid,w);
    organizeInspector(grid,w);textSections(w,wrap);layerControls(w,wrap);
    const buttons=element('div','tc-actions mt-3');
    for(const [title,fn] of [['Duplicate',()=>{if(config.widgets.length>=40)throw new Error('A layout supports up to 40 widgets.');if((w.type==='ticker'||(w.type==='marquee'&&w.marqueeStyle!=='solid'))&&config.widgets.filter(a=>a.type==='ticker'||(a.type==='marquee'&&a.marqueeStyle!=='solid')).length>=4)throw new Error('Use up to four moving widgets per layout.');checkpoint();const copy=clone(w);copy.id=newWidget(w.type).id;delete copy.groupId;extraLayers.clear();copy.name+=' copy';copy.x=Math.min(config.width-copy.w,copy.x+2);copy.y=Math.min(config.height-copy.h,copy.y+2);copy.trigger=false;copy.scoreboardActions=false;config.widgets.push(copy);selected=copy.id;}],['Delete',()=>{checkpoint();config.widgets=config.widgets.filter(a=>a.id!==w.id);
        const others=config.widgets.filter(a=>a.groupId&&a.groupId===w.groupId);
        if(others.length===1)delete others[0].groupId;
        extraLayers.clear();selected='';}]]){const b=element('button','btn btn-outline-secondary',title);b.type='button';b.addEventListener('click',()=>action(()=>{fn();changed();layers();properties();bounds();}));buttons.append(b);}wrap.append(buttons);designer?.inspect(w);
    if(same){
      for(const el of wrap.querySelectorAll('details:not([id])'))if(expanded.includes(el.querySelector('summary')?.textContent))el.open=true;
      if(index>=0)sameField()[index]?.focus({preventScroll:true});
      pane.scrollTop=scroll;
    }
  }
  async function preset(kind,preview=false){
    if(customSession)throw new Error('Finish the scoring animation before using a starter layout.');
    const mode=$('preset-mode').value,scene=sceneCurrent(),name=$('preset').selectedOptions[0].textContent;
    if(!preview&&mode==='replace'&&config.widgets.length&&!confirm('Replace the widgets in “'+scene.name+'” with '+name+'?'))return;
    const holiday={countdown:'christmas','countdown-newyear':'newyear','countdown-halloween':'halloween'}[kind];
    const holidayValues=holiday?await api('countdown_preset',{preset:holiday,timezone:config.timezone}):null;
    if(sceneCurrent()!==scene||$('preset').value!==kind||customSession)return;
    const widgets=[];
    function put(type,x,y,w,h,extra={}){widgets.push({...newWidget(type),x,y,w,h,...extra});}
    if(kind==='bank'){
      put('weekdays',1,1,19,62);put('clock',21,7,76,43,{font:'seven'});put('temperature',99,2,28,12);put('icon',104,16,18,15);put('line',99,33,28,1);put('date',99,37,28,12);put('text',23,54,73,8,{text:'FINCH LANDING'});
    }else if(kind==='modern'){
      put('text',2,1,124,8,{text:'{weekday}',color:'#ffcf4a'});put('clock',4,14,87,32,{font:'pixel'});put('icon',101,12,20,20);put('temperature',94,37,32,12);put('date',3,53,83,8,{format:'MON DD'});put('humidity',96,54,29,8);
    }else if(kind==='flip'){
      put('clock',3,3,122,43,{style:'flip',font:'mono',color:'#ffffff',dimColor:'#173149'});put('text',4,53,85,8,{text:'{weekday} {ampm}'});put('temperature',93,52,32,9);
    }else if(kind==='analog'){
      put('clock',1,1,62,62,{style:'analog',seconds:true,color:'#ffffff'});put('weekday',67,5,58,9);put('date',66,21,60,10,{format:'MON DD'});put('icon',71,39,19,19);put('temperature',91,40,35,15);
    }else if(kind==='pro-football'||kind==='college-football'){
      put('scoreboard',0,0,128,64,{scoreboardLayout:'broadcast',scoreboardLeague:kind==='pro-football'?'nfl':'ncaaf'});
    }else if(holiday){
      put('countdown',2,2,124,47,holidayValues);put('clock',4,53,52,9,{font:'pixel'});put('date',72,53,52,9,{format:'MON DD'});
    }
    const visual={width:128,height:64,widgets,background:'#000000',backgroundImage:'',brightness:100,backgroundFit:'cover',backgroundOpacity:100};
    if(preview)return visualSample(visual,$('preset-example'));
    if(mode!=='replace'){
      if(mode==='merge'&&!widgets.length)throw new Error('Blank canvas has no layers to add.');
      return insertTemplate({name,duration:15,scene:mode==='new',visual});
    }
    if(config.scenes.reduce((n,s)=>n+(s===scene?0:s.widgets.length),0)+widgets.length>320)throw new Error('Use up to 320 widgets across all scenes.');
    TurtleResolution.scale(widgets,128,64,config.width,config.height,$('resize-mode').value);
    checkpoint();config.widgets=widgets;extraLayers.clear();selected=widgets[0]?.id||'';changed();layers();properties();bounds();
  }
  function updateLive(data){
    if(data.skipVisual)data={...data,sports:live.sports,weather:live.weather,teamLogos:live.teamLogos};
    const wasPaused=previewPaused();live={images:live.images||[],videos:live.videos||[],...data};if(wasPaused!==previewPaused())imageLibrary();mergeLiveScenes(data);offset=data.serverTime*1000-Date.now();animationOffset=(data.animationTime||0)-performance.now()/1000;systemZone=data.systemTimezone||'UTC';
    $('events').replaceChildren();const events=Object.entries({...data.events,...data.sportsActions});
    if(!events.length)$('events').append(element('p','small text-body-secondary','No sequence triggers are armed.'));
    for(const [id,event] of events){const scene=config.scenes.find(s=>s.widgets.some(w=>w.id===id)),w=scene?.widgets.find(w=>w.id===id);$('events').append(element('div','tc-event',(scene?scene.name+' / ':'')+(w?.name||id)+' · '+event.state+(scene&&!scene.enabled?' (scene disabled)':'')+' · '+event.message));}
    const s=data.status;
    if(!dirty||s.state==='error'||s.error||performance.now()>=importNoticeUntil)message((dirty?'Unsaved changes. ':'')+(s.error||s.message)+(s.weatherError?' '+s.weatherError:'')+(s.sportsError?' '+s.sportsError:''),s.state==='error');
    if(previewPaused()&&!wasPaused){comparison?.cancel(true);stopVideoPreview();}
    showNotice();
    sceneStatus();solarStatus();refreshSportsPanels();performanceStatus();if(wasPaused&&!previewPaused()&&previewInView)void action(previewToggle);else schedulePreview();
  }
  async function save(){if(customSession)throw new Error('Save or cancel the animation canvas first.');storeScene();const result=await api('save',{config});useConfig(result.config);dirty=false;$('unsaved').hidden=true;updateLive(result);settings();sceneTabs();imageLibrary();layers();properties();bounds();draw();return result;}
  async function poll(){if(customSession){pollTimer=setTimeout(poll,8000);return;}
    clearTimeout(pollTimer);pollTimer=null;if(disposed||document.hidden||pollBusy)return;pollBusy=true;
    try{
      // Keep automatic-scene and action status current without building a frame's
      // data for a sleeping canvas. A visible sports inspector still needs its list.
      const skipVisual=previewPaused()||((!previewInView||!$('show-preview').checked)&&!isSports(current())&&!ballLeague(current()));
      const knownAuto=config?.scenes.filter(s=>s.autoGame).map(s=>s.id)||[];
      const data=await api('live',{skipVisual,knownAuto});
      if(disposed||document.hidden)return;
      if(config)config.enabled=data.config.enabled;
      updateLive(data);
      if(data.skipVisual&&previewInView&&$('show-preview').checked&&!previewPaused()){
        // The canvas became visible while a lighter status response was in flight.
        // Request current preview inputs immediately on the next task.
        clearTimeout(pollTimer);pollTimer=setTimeout(poll,0);
      }else{draw();warmSports();}
    }catch(e){message(e.message,true);}finally{
      pollBusy=false;
      if(!disposed&&!document.hidden&&!pollTimer)pollTimer=setTimeout(poll,8000);
    }
  }
  function captureTemplate(scene){
    if(customSession)throw new Error('Finish editing the celebration first.');
    if(!scene&&!current())throw new Error('Select a widget to save.');
    const visual={width:config.width,height:config.height,widgets:selection()};
    if(scene)for(const key of sceneFields)visual[key]=config[key];
    return {scene,visual:clone(visual),name:scene?sceneCurrent().name:current().name,duration:sceneCurrent().duration};
  }
  async function insertTemplate(design){
    if(customSession)throw new Error('Finish editing the celebration first.');
    const visual=design.visual;
    if(!design.scene&&config.widgets.length+visual.widgets.length>40)throw new Error('Use up to 40 widgets in this scene.');
    if(config.scenes.reduce((n,s)=>n+s.widgets.length,0)+visual.widgets.length>320)throw new Error('This design exceeds the total widget budget.');
    const refs=[visual.backgroundImage,...visual.widgets.flatMap(w=>[w.image,w.fallbackImage,...(w.celebrationCustom?.widgets||[]).flatMap(a=>[a.image,a.fallbackImage])])].filter(Boolean);
    const missing=refs.some(id=>!live.images.some(im=>im.id===id))||visual.widgets.some(w=>w.videoFile&&!live.videos.some(v=>v.id===w.videoFile));
    if(missing&&!confirm('Some media is missing from the current menu. Insert the template with its original media references?'))return;
    TurtleResolution.scale(visual.widgets,visual.width,visual.height,config.width,config.height,$('resize-mode').value);
    const offset=design.from&&design.from===config.selectedScene;
    if(offset)layout.offsetPaste(visual.widgets,config,pasteCount+1);
    const groupIds=new Map();
    for(const w of visual.widgets){
      w.id=newWidget(w.type).id;w.trigger=false;w.scoreboardActions=false;w.sequence='';w.scoreActions={};
      if(w.groupId){
        if(!groupIds.has(w.groupId))groupIds.set(w.groupId,newWidget('text').id);
        w.groupId=groupIds.get(w.groupId);
      }
    }
    if(design.scene){
      addScene(false);
      for(const field of sceneFields)config[field]=visual[field];
      Object.assign(sceneCurrent(),{name:design.name,duration:design.duration});
    }else{
      const destination=sceneCurrent(),before=config.widgets.slice();
      await api('validate',{config:{width:config.width,height:config.height,widgets:[...config.widgets,...visual.widgets]}});
      if(customSession||destination!==sceneCurrent()||config.widgets.length!==before.length||before.some((w,i)=>config.widgets[i]!==w))
        throw Error('The scene changed during insertion. Try again in the intended scene.');
      if(offset)pasteCount++;
      checkpoint();config.widgets.push(...visual.widgets);
    }
    extraLayers.clear();
    if(!design.scene)for(const w of visual.widgets.slice(1))extraLayers.add(w.id);
    selected=visual.widgets[0]?.id||'';imageKey=fontKey=emojiKey='';changed();settings();sceneTabs();properties();layers();bounds();
    message((design.from?'Widgets pasted.':'Template inserted.')+' Review and save the layout. Playback commands are off.');
  }
  function wire(){
    comparison=window.TurtlePreview({getConfig:()=>config,current,now,tz,api,action,timing:previewTiming,assets:()=>live,paused:previewPaused,
      start:()=>{replayPreview();schedulePreview();},redraw:draw,
      visible:()=>!!config&&$('show-preview').checked&&previewInView&&!previewPaused()&&!document.hidden&&!disposed});
    setupSceneBrowser();setupArrange();
    designer=TurtleTabs({$,element,refresh:()=>workspace?.refresh()});
    $('property-tabs').addEventListener('click',e=>{
      const key=e.target.closest('[data-tab]')?.dataset.tab,w=current();
      if(!key||!w)return;
      const picker=key==='parts'&&$('properties').querySelector('[data-prop="scoreboardTextPart"],[data-prop="part"]');
      focusPart=picker?.value?{widget:w,part:picker.value}:null;
      contextBar();
    });
    $('draft').onclick=()=>action(async()=>{
      draft=!draft;
      if(draft)await previewToggle();
      else schedulePreview();
      showNotice();
    });
    TurtleTemplates({$,tool,element,api,action,capture:captureTemplate,apply:insertTemplate,preview:visualSample});
    timeline=TurtleTimeline({$,element,select,checkpoint,changed,properties,config:()=>config,current:sceneCurrent,timing:previewTiming,
      paused:()=>previewHold!==null,seek:time=>{comparison.cancel(true);stopFollowing();previewHold=time;draw();},
      resume:()=>{comparison.cancel(true);stopFollowing();previewStart=performance.now()/1000-previewHold;previewHold=null;draw();}});

    viewportTools=window.TurtleViewport({$,dimensions:()=>config,refresh:()=>workspace?.refresh()});
    mediaBrowser=TurtleMedia({$,api,tool,element,apply:useMedia,remove:removeMedia,uses:mediaUses,update:updateMedia,replace:replaceMedia,canRun:()=>!disposed&&!previewPaused()});
    $('reserve').addEventListener('change',()=>{checkpoint();config.storageReserveMiB=Math.max(32,Math.min(1048576,Math.round(+$('reserve').value||128)));$('reserve').value=config.storageReserveMiB;changed();});
    $('add-widgets').addEventListener('toggle',()=>{localStorage.setItem('tc-add-widgets-open',String($('add-widgets').open));workspace?.refresh();});
    $('save').addEventListener('click',()=>action(save));$('start').addEventListener('click',()=>action(async()=>{await save();const data=await api('start');config.enabled=true;updateLive(data);clearTimeout(pollTimer);pollTimer=setTimeout(poll,1200);}));
    $('stop').addEventListener('click',()=>action(async()=>{const data=await api('stop');config.enabled=false;updateLive(data);}));
    $('scene-keep').addEventListener('change',()=>{const scene=sceneCurrent();if(!scene?.autoGame)return;checkpoint();delete scene.autoGame;changed();sceneControls();});
    $('live-scenes-enabled').addEventListener('change',()=>{checkpoint();config.liveScenes.enabled=$('live-scenes-enabled').checked;changed();});
    $('live-scenes-duration').addEventListener('focus',checkpoint);$('live-scenes-duration').addEventListener('input',()=>{if($('live-scenes-duration').value==='')return;config.liveScenes.duration=Math.max(1,Math.min(86400,Math.round(+$('live-scenes-duration').value)));changed();});
    $('create-live-scenes').addEventListener('click',()=>action(createLiveScenes));
    $('add-scene').addEventListener('click',()=>action(()=>addScene()));$('duplicate-scene').addEventListener('click',()=>action(()=>addScene(true)));$('delete-scene').addEventListener('click',deleteScene);
    for(const key of ['name','duration','enabled','day','night','birthdayOnly','availability']){$('scene-'+key).addEventListener('focus',checkpoint);$('scene-'+key).addEventListener('input',()=>{const scene=sceneCurrent();let value=['enabled','day','night','birthdayOnly'].includes(key)?$('scene-'+key).checked:key==='duration'?Number($('scene-'+key).value):$('scene-'+key).value;if(key==='duration'&&(!Number.isFinite(value)||$('scene-'+key).value===''))return;if(key==='duration')value=Math.max(1,Math.min(86400,Math.round(value)));scene[key]=value;changed();if(key==='name'||key==='enabled')sceneTabs();});}
    for(const [id,mode] of [['play-scene','play_scene'],['play-scenes','play_scenes']])$(id).addEventListener('click',()=>action(async()=>{await save();const data=await api(mode,mode==='play_scene'?{id:config.selectedScene}:{});useConfig(data.config);$('follow-scenes').checked=true;updateLive(data);draw();clearTimeout(pollTimer);pollTimer=setTimeout(poll,1200);}));
    $('follow-scenes').addEventListener('change',()=>{if($('follow-scenes').checked)comparison.clearPlay();if(dirty&&$('follow-scenes').checked){$('follow-scenes').checked=false;message('Save your edits before following scene playback.');}draw();});
    $('day-night').addEventListener('focus',checkpoint);$('day-night').addEventListener('change',()=>{config.dayNight.enabled=$('day-night').checked;changed();settings();});
    for(const period of ['day','night'])for(const [suffix,key] of [['start','Start'],['time','Time'],['offset','Offset']]){const input=$(period+'-'+suffix);input.addEventListener('focus',checkpoint);input.addEventListener('input',()=>{config.dayNight[period+key]=suffix==='offset'?Number(input.value):input.value;changed();if(suffix==='start')$(period+'-time-wrap').hidden=input.value!=='time';});}
    $('refresh-solar').addEventListener('click',()=>action(async()=>{await save();updateLive(await api('solar'));message('FPP solar time refresh requested. Times will appear shortly.');clearTimeout(pollTimer);pollTimer=setTimeout(poll,1200);}));
    $('detect').addEventListener('click',()=>action(detect));$('show-preview').addEventListener('change',()=>action(previewToggle));$('grid').addEventListener('change',bounds);
    $('model').addEventListener('change',()=>{checkpoint();const m=catalog.models.find(x=>x.name===$('model').value&&x.available!==false);if(m){config.model=m.name;scaleLayout(m.width,m.height);changed();properties();bounds();}});
    for(const [id,key,checkbox] of [['timezone','timezone'],['brightness','brightness'],['background','background'],['pause','pauseDuringPlayback',true],['pause-background','pauseBackgroundDuringShow',true],['background-image','backgroundImage'],['background-fit','backgroundFit'],['background-opacity','backgroundOpacity'],['animation-fps','animationFPS'],['return-delay','returnDelay'],['preload-seconds','preloadSeconds']]){
      $(id).addEventListener('focus',checkpoint);$(id).addEventListener('input',()=>{config[key]=checkbox?$(id).checked:['brightness','background-opacity','animation-fps','return-delay','preload-seconds'].includes(id)?Number($(id).value):$(id).value;changed();if(id==='timezone')properties();});
    }
    for(const [id,key] of [['weather-enabled','enabled'],['units','units'],['latitude','latitude'],['longitude','longitude'],['location-label','label']]){
      $(id).addEventListener('focus',checkpoint);$(id).addEventListener('input',()=>{if(['latitude','longitude'].includes(key)){delete config.weather.city;delete config.weather.region;}config.weather[key]=id==='weather-enabled'?$(id).checked:['latitude','longitude'].includes(id)?($(id).value===''?null:Number($(id).value)):$(id).value;changed();});
    }
    $('weather-age').addEventListener('focus',checkpoint);
    $('weather-age').onchange=e=>{config.weather.maxAgeMinutes=Math.max(15,Math.min(60,e.target.valueAsNumber||60));e.target.value=config.weather.maxAgeMinutes;changed();};
    TurtleLocation({$,api,element,config:()=>config,checkpoint,changed,settings});
    $('refresh-weather').addEventListener('click',()=>action(async()=>{await save();await api('weather');message('Weather refresh requested for the saved location.');}));
    $('preset').onchange=()=>{$('preset-example').hidden=true;};
    $('preview-preset').onclick=()=>action(()=>preset($('preset').value,true));
    $('apply-preset').addEventListener('click',()=>action(()=>preset($('preset').value)));
    $('undo').addEventListener('click',()=>{if(!undo.length)return;storeScene();redo.push(clone(config));useConfig(undo.pop());selected='';changed();settings();sceneTabs();layers();properties();bounds();historyButtons();});
    $('redo').addEventListener('click',()=>{if(!redo.length)return;storeScene();undo.push(clone(config));useConfig(redo.pop());selected='';changed();settings();sceneTabs();layers();properties();bounds();historyButtons();});
    outputMonitor=TurtleOutputMonitor({$,read:()=>api('measure_output'),
      show:frame=>{if(frame)live.performance=frame.performance;performanceStatus();},
      preview:()=>!!(previewInView&&$('show-preview').checked&&!previewPaused()),
      visible:()=>{
        if(disposed||document.hidden||!$('performance').open)return false;
        const r=$('performance').getBoundingClientRect();
        return r.height>0&&r.bottom>0&&r.top<innerHeight;
      }});
    $('copy-performance').addEventListener('click',()=>action(copyPerformance));$('replay-preview').addEventListener('click',replayPreview);$('preview-time').addEventListener('input',()=>{comparison.cancel(true);stopFollowing();previewHold=+$('preview-time').value;$('preview-seconds').textContent=previewHold.toFixed(1)+' s';draw();});
    $('backup').onclick=()=>action(backupProject);
    $('export').addEventListener('click',()=>action(exportLayout));
    $('import').addEventListener('change',()=>action(importLayout));
    $('upload').addEventListener('change',e=>action(()=>uploadFiles(Array.from(e.target.files))));
    const drop=$('upload-zone');
    drop.addEventListener('dragover',e=>{e.preventDefault();drop.classList.add('border-primary');});
    drop.addEventListener('dragleave',()=>drop.classList.remove('border-primary'));
    drop.addEventListener('drop',e=>{
      e.preventDefault();drop.classList.remove('border-primary');
      const files=Array.from(e.dataTransfer.files);action(()=>uploadFiles(files));
    });
    $('stage').addEventListener('dragover',e=>e.preventDefault());$('stage').addEventListener('drop',e=>{e.preventDefault();const type=e.dataTransfer.getData('text/plain');if(!labels[type])return;const r=$('stage').getBoundingClientRect();addWidget(type,Math.max(0,Math.min(config.width-1,Math.floor((e.clientX-r.left)*config.width/r.width))),Math.max(0,Math.min(config.height-1,Math.floor((e.clientY-r.top)*config.height/r.height))));});
    $('stage').addEventListener('contextmenu',e=>{
      const r=$('stage').getBoundingClientRect(),x=(e.clientX-r.left)*config.width/r.width,y=(e.clientY-r.top)*config.height/r.height;
      const items=config.widgets.filter(w=>layout.contains(w,x,y));
      if(items.length){e.preventDefault();layerMenu(items.reverse());}
    });
    $('stage').addEventListener('pointerdown',e=>{if(!e.altKey)return;const r=$('stage').getBoundingClientRect(),x=(e.clientX-r.left)*config.width/r.width,y=(e.clientY-r.top)*config.height/r.height,hits=config.widgets.filter(w=>layout.contains(w,x,y)).reverse();if(!hits.length)return;e.preventDefault();e.stopPropagation();stopFollowing();const i=hits.findIndex(w=>w.id===selected);select(hits[(i+1)%hits.length].id);},true);
    document.addEventListener('keydown',e=>{
      if(!config||e.defaultPrevented||e.target.closest?.('dialog')||document.activeElement.matches('input:not([type=checkbox]):not([type=radio]),select,textarea')||document.activeElement.isContentEditable)return;
      const items=selection();
      if((e.ctrlKey||e.metaKey)&&!e.altKey&&!e.shiftKey&&!customSession){
        const key=e.key.toLowerCase();
        if(key==='c'&&items.length&&window.getSelection()?.isCollapsed){
          e.preventDefault();if(!e.repeat)action(copySelection);return;
        }
        if(key==='v'&&layerClipboard){
          e.preventDefault();if(!e.repeat)action(pasteSelection);return;
        }
      }
      if(!items.length||items.some(w=>w.locked)||!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))return;
      e.preventDefault();checkpoint();
      const n=e.shiftKey?10:1,dx=e.key==='ArrowRight'?n:e.key==='ArrowLeft'?-n:0,dy=e.key==='ArrowDown'?n:e.key==='ArrowUp'?-n:0;
      const face=current();
      if(items.length===1&&selectedPart(face)==='ampm'&&face.clockAmPmPosition==='free'){
        const [a,b]=TurtleClockWidgets.periodSize(face,config.width,config.height);
        const move=(n,d,max)=>Math.max(0,Math.min(max,Math.min(n||0,max)+d));
        face.clockAmPmX=move(face.clockAmPmX,dx,config.width-a);
        face.clockAmPmY=move(face.clockAmPmY,dy,config.height-b);
        changed();properties();bounds();return;
      }
      const from=layout.box(items),{rect}=layout.move(items,config,dx,dy);
      for(const w of items){w.x+=rect.x-from.x;w.y+=rect.y-from.y;}
      changed();properties();bounds();
    });
    window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue='';}});
    document.addEventListener('visibilitychange',()=>{if(document.hidden){comparison.cancel();stopVideoPreview();}clearTimeout(pollTimer);clearInterval(timer);timer=null;if(!document.hidden){action(previewToggle);poll();}});
    window.addEventListener('pagehide',()=>{teamBadges.reset();comparison.cancel();stopVideoPreview();previewObserver?.disconnect();workspace?.destroy();workspace=null;disposed=true;previewGeneration++;clearInterval(timer);clearTimeout(pollTimer);});
    window.addEventListener('pageshow',e=>{if(e.persisted){disposed=false;observePreview();workspace=window.TurtleWorkspace(document.getElementById('turtle-clock'));action(previewToggle);poll();}});
  }
  async function init(){
    const resize=$('resize-mode'),savedMode=localStorage.getItem('tc-resize-mode');
    if(['stretch','fixed','fit'].includes(savedMode))resize.value=savedMode;
    resize.onchange=()=>localStorage.setItem('tc-resize-mode',resize.value);
    $('add-widgets').open=localStorage.getItem('tc-add-widgets-open')==='true';
    $('show-preview').checked=localStorage.getItem('tc-show-preview')!=='false';
    workspace=window.TurtleWorkspace(document.getElementById('turtle-clock'));observePreview();
    try{const [initial,installedFonts]=await Promise.all([api('get'),api('font_catalog')]);TurtleWidgetLibrary.configure(initial.widgetSchema);fontCatalog=installedFonts;TurtleRenderer.fontVersions(fontCatalog);useConfig(initial.config);updateLive(initial);palette();wire();settings();sceneTabs();imageLibrary();layers();properties();await previewToggle();await detect();pollTimer=setTimeout(poll,8000);}
    catch(e){message(e.message,true);for(const id of ['save','start','stop'])$(id).disabled=true;}
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
