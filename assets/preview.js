/* Isolated editor samples and explicit, single-frame comparisons. */
(() => {
  'use strict';
  const $=name=>document.getElementById('tc-'+name);
  const field=name=>$('sim-'+name);
  const pad=n=>String(n).padStart(2,'0');
  const localString=p=>p.year+'-'+pad(p.month)+'-'+pad(p.day)+'T'+pad(p.hour)+':'+pad(p.minute)+':'+pad(p.second);

  function previewTime(config,selected,ms,zone) {
    const r=window.TurtleRenderer,p=r.parts(ms,zone),mode=field('date').value;
    if(mode==='now')return ms;
    if(mode==='custom'){
      const date=field('local').value;
      const value=r.targetMillis(date,zone);
      if(!Number.isFinite(value)||localString(r.parts(value,zone))!==(date.length===16?date+':00':date))
        throw Error('Choose a valid date and time in '+zone+'.');
      return value;
    }
    if(mode==='countdown'){
      const w=selected?.type==='countdown'?selected:config.widgets.find(w=>w.type==='countdown'&&!w.hidden);
      const end=w?r.countdownTarget(w,ms,zone):NaN;
      if(!Number.isFinite(end))throw Error('Choose a countdown with a target date in this scene.');
      return end;
    }
    function nextDate(monthDay) {
      let year=p.year;
      if(monthDay<pad(p.month)+'-'+pad(p.day))year++;
      if(monthDay==='02-29'&&new Date(Date.UTC(year,2,0)).getUTCDate()===28)monthDay='02-28';
      return r.targetMillis(year+'-'+monthDay+'T12:00:00',zone);
    }
    if(mode==='birthday'){
      const who=selected?.type==='birthday'?selected.birthdayPerson:'';
      const dates=config.birthdays.filter(b=>!who||who===b.id).map(b=>nextDate(b.date));
      if(!dates.length)throw Error('Add a birthday to the calendar first.');
      return Math.min(...dates);
    }
    return nextDate(mode);
  }

  window.TurtlePreview=({getConfig,current,now,tz,api,action,visible,start,redraw,timing,assets,paused})=>{
    let frozen=null,revision=0,pending=null,requestTimer=null,loadingPlay=null,playError='',lastStatus='';
    const playButtons=Array.from($('play-choices').querySelectorAll('[data-play]'));
    const playNames=Object.fromEntries(playButtons.map(b=>[b.dataset.play,b.textContent]));
    const quick=()=>frozen?.sampleSports?.board?frozen.sampleSports:null;
    function footballBoard(){
      const w=current();
      const football=item=>item?.type==='scoreboard'&&['nfl','ncaaf'].includes(item.scoreboardLeague);
      if(w)return football(w)?w:null;
      const boards=getConfig()?.widgets.filter(item=>football(item)&&!item.hidden);
      return boards?.length===1?boards[0]:null;
    }
    function clearPlay(){
      if(quick()||loadingPlay)reset();
    }
    function updatePlays(){
      const w=footballBoard(),active=quick(),issue=w?TurtleRenderer.footballPreviewIssue(w):'';
      if((active||loadingPlay)&&(issue||(active||loadingPlay).board!==w?.id||paused())){
        reset();
        queueMicrotask(redraw);
      }
      const reason=paused()?'Play previews pause during a show.':issue;
      const state=quick()?.state;
      const key=[w?.id,reason,state,loadingPlay?.state,playError,$('show-preview').checked].join('|');
      if($('try-return'))$('try-return').disabled=!!reason;
      if(key===lastStatus)return;
      lastStatus=key;
      $('plays').hidden=!w;
      if(!w){playError='';return;}
      $('play-choices').hidden=!!reason;
      $('play-clear').hidden=!state&&!loadingPlay;
      $('play-receiver').hidden=state!=='half';
      for(const b of playButtons)b.setAttribute('aria-pressed',String(state===b.dataset.play));
      const help=state==='half'?'Change the receiver below.':state==='timeout'?'Shown until play resumes.':state==='gameWeather'?'Sample outdoor conditions.':state?'Click again to replay.':'Choose a play to see its animation and penalty details.';
      $('play-status').textContent=reason||playError||(loadingPlay?'Loading '+playNames[loadingPlay.state]+'…':
        (state?'Sample · '+playNames[state]:'Editor only')+' · '+help);
    }
    function previewPlay(state){
      const w=footballBoard();
      if(!w||TurtleRenderer.footballPreviewIssue(w)||paused())return;
      if($('play-receiver').hidden&&state==='half')$('play-receiver').value='confirmed';
      if(!$('show-preview').checked)$('show-preview').click();
      $('preview-wrap').scrollIntoView({block:'nearest'});
      cancel(true);
      const token=revision,timestamp=now(),sampleSports={state,board:w.id};
      const game=TurtleRenderer.scoreboardGame(w,assets().sports||{},timestamp/1000);
      if(game){
        const identity=({id,name,shortName,abbreviation,color})=>({id,name,shortName,abbreviation,color});
        sampleSports.matchup={away:identity(game.away),home:identity(game.home)};
      }
      if(state==='half')sampleSports.receiver=$('play-receiver').value;
      loadingPlay=sampleSports;playError='';updatePlays();
      requestTimer=setTimeout(async()=>{
        try{
          if(!visible()||token!==revision)return;
          const data=await api('preview',{samplesOnly:true,config:snapshot(),timestamp:timestamp/1000,sampleSports});
          if(!visible()||token!==revision||footballBoard()?.id!==w.id)return;
          if(!data.sports?._delayed?.[w.id]||(!['half','timeout','gameWeather'].includes(state)&&!data.sports._replays?.[w.id]))throw Error('Play unavailable. Check the Game day settings.');
          frozen={timestamp,sports:data.sports,sampleSports,key:sampleKey()};
          TurtleCelebrations.clear();
          field('status').textContent='Football sample · '+playNames[state];
          start();
        }catch(e){
          if(token===revision)playError=e.message;
        }finally{
          if(token===revision){loadingPlay=null;updatePlays();}
        }
      },100);
    }
    function boardSample(live,sample,ident){
      const result={...live};
      for(const key of ['_delayed','_replays','_celebrations','_venue']){
        const items={...live?.[key]};
        delete items[ident];
        Object.assign(items,sample[key]);
        if(Object.keys(items).length)result[key]=items;
        else delete result[key];
      }
      return result;
    }
    function conditions(){
      const value=field('weather').value;
      if(!value)return null;
      if(value==='missing')return {missing:true};
      return {code:+value,temp:field('temp').valueAsNumber,humidity:field('humidity').valueAsNumber,
              wind:field('wind').valueAsNumber,isDay:!field('night').checked};
    }
    function sport(){
      const state=field('game').value;
      if(!state)return null;
      if(!['live','half','final'].includes(state))return {state};
      return {state,period:field('period').valueAsNumber,clock:state==='live'?field('clock').value:'00:00',
              away:field('away').valueAsNumber,home:field('home').valueAsNumber,
              awayTimeouts:field('away-to').valueAsNumber,homeTimeouts:field('home-to').valueAsNumber};
    }
    function controls(){
      field('local-wrap').hidden=field('date').value!=='custom';
      const condition=field('weather').value,game=field('game').value;
      field('conditions').hidden=!condition||condition==='missing';
      field('game-fields').hidden=!['live','half','final'].includes(game);
      field('clock').parentNode.hidden=game!=='live';
      field('unit').textContent=getConfig().weather.units==='celsius'?'(°C)':'(°F)';
      if(!field('local').value)field('local').value=localString(TurtleRenderer.parts(now(),tz()));
    }
    function hideComparison(){
      $('actual-wrap').hidden=true;
      $('actual').removeAttribute('src');
    }
    function cancel(hide=false){
      revision++;clearTimeout(requestTimer);
      loadingPlay=null;playError='';
      if(hide)hideComparison();
    }
    function snapshot(){
      // Avoid sending all the other saved scenes, especially during game days.
      const c=getConfig(),active=c.scenes?.find(s=>s.id===c.selectedScene);
      if(!active)return c;
      return {...c,scenes:[{...active,widgets:c.widgets}],singleScene:active.id};
    }
    function sampleKey(){
      const c=getConfig();
      return JSON.stringify([c.selectedScene,tz(),c.weather.units,c.widgets.filter(w=>w.type==='scoreboard'||w.source==='espn')
        .map(w=>[w.id,w.scoreboardTeam,w.scoreboardGame,w.scoreboardLeague,w.leagues,w.teams,w.selectedGames])]);
    }
    function reset(){
      cancel(true);
      if(frozen){frozen=null;TurtleCelebrations.clear();}
      playError='';$('play-receiver').value='confirmed';
      field('status').textContent='';
    }
    function edited(){
      cancel(true);
      if(frozen&&frozen.key!==sampleKey())reset();
      if(quick()&&frozen.sports._replays?.[quick().board]?.sceneStart!==undefined&&
         frozen.sports._replays[quick().board].sceneStart!==(footballBoard()?.startDelay||0))reset();
    }
    function inputs(live){
      const weather=$('sample').checked?{temp:72,humidity:61,wind:4,code:2,isDay:true,units:getConfig().weather.units}:live.weather||{};
      if(quick())return {timestamp:now(),sports:boardSample(live.sports,frozen.sports,quick().board),weather};
      return {timestamp:frozen?.timestamp??now(),sports:frozen?.sports??live.sports??{},weather:frozen?.weather??weather};
    }
    function ready(){
      if(!visible())throw Error('Keep the preview visible and wait until playback is idle.');
    }
    async function apply(){
      ready();cancel(true);
      const token=revision,timestamp=previewTime(getConfig(),current(),now(),tz()),sampleWeather=conditions(),sampleSports=sport();
      const data=await api('preview',{samplesOnly:true,config:snapshot(),timestamp:timestamp/1000,sampleWeather,sampleSports});
      if(token!==revision||!visible())return;
      frozen={timestamp,sports:data.sports,weather:data.weather,sampleWeather,sampleSports,key:sampleKey()};
      TurtleCelebrations.clear();
      field('status').textContent='Frozen · '+new Date(timestamp).toLocaleString('en-US',{timeZone:tz()})+' '+tz();
      start();
    }
    async function compare(){
      ready();
      const token=revision,scene=timing(),timestamp=quick()?now():frozen?.timestamp??now(),zone=tz();
      const config=snapshot(),sampleWeather=frozen?.sampleWeather??($('sample').checked?{temp:72,humidity:61,wind:4,code:2,isDay:true}:null);
      const sampleSports=frozen?.sampleSports,demos=TurtleCelebrations.demos(config,scene.elapsed);
      const data=await api('preview',{config,timestamp:timestamp/1000,sceneTime:scene.elapsed,finite:scene.duration!=null,
                           compare:true,sampleWeather,sampleSports,demos});
      if(token!==revision||!visible())return;
      const catalog=assets();
      const files=await Promise.allSettled([TurtleRenderer.loadFonts(config),TurtleRenderer.loadImages(config,catalog.images||[]),
        TurtleRenderer.loadEmoji(config,timestamp,zone),TurtleRenderer.loadSportsLogos(config,data.sports,catalog.teamLogos||{})]);
      if(token!==revision||!visible())return;
      TurtleRenderer.draw($('estimate'),config,timestamp,data.weather,zone,{...data.sports,_comparison:true},scene.elapsed,scene.duration);
      $('actual').src='data:image/png;base64,'+data.png;
      $('actual-info').textContent=config.width+' × '+config.height+' · '+new Date(timestamp).toLocaleString('en-US',{timeZone:zone})+
        ' '+zone+' · '+scene.elapsed.toFixed(2)+' s into scene'+(frozen||sampleWeather?' · Sample':'')+
        (files.some(f=>f.status==='rejected')?' · Browser assets unavailable. Use the native frame.':'')+
        (config.widgets.some(w=>w.type==='video')?' · Video frames can differ.':'');
      $('actual-wrap').hidden=false;
      $('actual-wrap').scrollIntoView({block:'start'});
    }
    // Only explicit clicks can request a native frame. Collapse double clicks,
    // and invalidate late results on edits, navigation and page visibility.
    function request(fn){
      if(pending)return;
      if(!visible()){
        if($('show-preview').checked&&!document.hidden)$('preview-wrap').scrollIntoView({block:'center'});
        else return;
      }
      cancel(true);
      requestTimer=setTimeout(()=>{
        if(!visible())return;
        pending=action(fn).finally(()=>{pending=null;});
      },140);
    }
    $('sim').addEventListener('toggle',()=>{if($('sim').open)controls();});
    for(const b of playButtons)b.onclick=()=>previewPlay(b.dataset.play);
    $('play-receiver').onchange=()=>previewPlay('half');
    $('play-clear').onclick=()=>{reset();updatePlays();start();};
    $('sim').addEventListener('input',()=>{cancel();controls();});
    field('apply').onclick=()=>request(apply);
    field('clear').onclick=()=>{reset();$('sample').checked=false;start();};
    $('output-preview').onclick=()=>request(compare);
    $('actual-close').onclick=()=>{cancel(true);$('workspace').scrollIntoView({block:'start'});};
    $('sample').onchange=()=>{cancel(true);if(frozen){frozen.weather=null;frozen.sampleWeather=null;}redraw();};
    return {inputs,reset,cancel,edited,updatePlays,previewPlay,clearPlay,playing:()=>!!quick(),
      playOffset:()=>quick()?footballBoard()?.startDelay||0:0,
       playDuration:()=>quick()?frozen?.sports?._replays?.[quick().board]?.duration||6:6,
      active:()=>!!frozen,replay:()=>!!frozen?.sports?._replays};
  };
})();
