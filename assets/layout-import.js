/* Review and rebind a validated project before copying its assets or changing the editor. */
(() => {
  'use strict';
  const fields=['widgets','brightness','background','backgroundImage','backgroundFit','backgroundOpacity'];
  function sync(c){
    const scene=Array.isArray(c.scenes)?c.scenes.find(s=>s?.id===c.selectedScene)||c.scenes[0]:null;
    const differences=[];
    if(scene)for(const key of fields){
      if(!Object.hasOwn(scene,key))continue;
      if(Object.hasOwn(c,key)&&JSON.stringify(c[key])!==JSON.stringify(scene[key]))differences.push(key);
      c[key]=scene[key];
    }
    return differences;
  }
  function inspect(c,raw,assets,media,conflicts,widgetDefaults={}){
    const supplied=new Map(),images=new Set(),videos=new Set(),fonts=new Map(),ignored=new Set();
    let count=0,commands=0,streams=0;
    for(const item of assets){
      if(!item||typeof item.id!=='string'||!/^[a-f0-9]{32}$/.test(item.id)||supplied.has(item.id)||
         !(item.data instanceof Blob?item.data.size>0&&item.data.size<=(item.animation?1300000:350000):
           typeof item.data==='string'&&item.data.length>0&&item.data.length<=(item.animation?1733336:470000)))
        throw Error('The layout contains an invalid, duplicate or oversized image.');
      supplied.set(item.id,item);
    }
    function checkFields(before,after,prefix,defaults={}){
      if(!before||!after)return;
      // Older exports kept the editor's unused controls on every widget.
      for(const key of Object.keys(before)){
        if(Object.hasOwn(after,key)||Object.hasOwn(defaults,key))continue;
        ignored.add(prefix+key.slice(0,70));
      }
    }
    checkFields(raw,c,'Layout · ');
    function style(s){
      for(const key of ['font','countdownLabelFont','celebrationFont']){
        const id=s[key+'Missing'];
        if(!id)continue;
        if(!fonts.has(id))fonts.set(id,{name:s[key+'Family']||id,style:s[key+'Style']||'',fallback:s[key],fields:[]});
        fonts.get(id).fields.push([s,key]);
      }
    }
    function inspectWidget(w){
      style(w);
      for(const s of [...Object.values(w.textStyles||{}),...Object.values(w.scoreboardText||{})])style(s);
      if(w.image)images.add(w.image);
      if(w.fallbackImage)images.add(w.fallbackImage);
      if(w.type==='video'&&w.videoSource==='file'&&w.videoFile)videos.add(w.videoFile);
      if(w.type==='video'&&w.videoSource==='url'&&w.videoUrl)streams++;
      if(w.trigger||w.scoreboardActions)commands++;
      for(const inner of w.celebrationCustom?.widgets||[])inspectWidget(inner);
    }
    for(let i=0;i<c.scenes.length;i++){
      const scene=c.scenes[i],input=raw.scenes?.[i];
      checkFields(input,scene,'Scene · ');
      if(scene.backgroundImage)images.add(scene.backgroundImage);
      for(const [j,w] of scene.widgets.entries()){
        count++;inspectWidget(w);
        checkFields((input?.widgets||raw.widgets)?.[j],w,w.type+' · ',widgetDefaults);
      }
    }
    const available=new Set((media.images||[]).map(i=>i.id));
    const clips=new Set((media.videos||[]).map(v=>v.id));
    const missing=[...[...images].filter(id=>!supplied.has(id)&&!available.has(id)).map(id=>'Image · '+id),
                   ...[...videos].filter(id=>!clips.has(id)).map(id=>'Video · '+id)];
    const embedded=[...images].filter(id=>supplied.has(id)).map(id=>supplied.get(id));
    return {count,commands,streams,missing,embedded,fonts,conflicts,images:images.size,videos:videos.size,
            ignored:[...ignored],unused:supplied.size-embedded.length};
  }
  function replaceFont(font,choice){
    if(!choice)return;
    for(const [obj,key] of font.fields){
      obj[key]=choice;
      for(const suffix of ['Family','Style','Missing'])delete obj[key+suffix];
    }
  }
  function remap(scenes,map){
    function update(w){
      if(map.has(w.fallbackImage))w.fallbackImage=map.get(w.fallbackImage);
      if(map.has(w.image))w.image=map.get(w.image);
      for(const item of w.celebrationCustom?.widgets||[])update(item);
    }
    for(const scene of scenes){
      if(map.has(scene.backgroundImage))scene.backgroundImage=map.get(scene.backgroundImage);
      scene.widgets.forEach(update);
    }
  }
  function combine(current,incoming,mode,actions=false,resize='stretch'){
    if(!actions||mode==='merge')for(const scene of incoming.scenes)for(const w of scene.widgets){
      w.trigger=false;
      if(w.type==='scoreboard')w.scoreboardActions=false;
    }
    incoming.enabled=false;
    sync(incoming);
    if(mode==='replace')return incoming;
    if(mode!=='merge')throw Error('Choose how to import these scenes.');
    const out=JSON.parse(JSON.stringify(current)),dates=new Map();
    const used=new Set([...out.birthdays.map(b=>b.id),...out.scenes.flatMap(s=>[s.id,...s.widgets.flatMap(w=>[w.id,w.groupId])])]);
    const prefix='copy_'+Date.now().toString(36)+'_';
    let serial=0;
    function unique(){
      let id;
      do{id=prefix+(serial++);}while(used.has(id));
      used.add(id);return id;
    }
    for(const entry of incoming.birthdays){
      let match=out.birthdays.find(b=>b.date===entry.date&&b.year===entry.year&&b.name===entry.name);
      if(!match){match={...entry,id:unique()};out.birthdays.push(match);}
      dates.set(entry.id,match.id);
    }
    for(const scene of incoming.scenes){
      const groups=new Map();
      // Independent copies must not expire with a managed game from a different project.
      delete scene.autoGame;
      scene.id=unique();
      TurtleResolution.scale(scene.widgets,incoming.width,incoming.height,out.width,out.height,resize);
      for(const w of scene.widgets){
        w.id=unique();
        if(w.groupId){
          if(!groups.has(w.groupId))groups.set(w.groupId,unique());
          w.groupId=groups.get(w.groupId);
        }
        if(w.birthdayPerson){
          if(!dates.has(w.birthdayPerson))throw Error('An imported widget refers to a missing birthday.');
          w.birthdayPerson=dates.get(w.birthdayPerson);
        }
      }
      out.scenes.push(scene);
    }
    out.selectedScene=incoming.scenes[0].id;
    sync(out);
    return out;
  }
  function review(input,current,report,catalog){
    const $=id=>document.getElementById('tc-import-'+id);
    const dialog=$('review'),area=$('issues'),choices=[];
    function line(text){
      const p=document.createElement('p');p.className='small mb-2';p.textContent=text;area.append(p);
    }
    function list(title,values){
      if(!values.length)return;
      const details=document.createElement('details'),summary=document.createElement('summary'),items=document.createElement('ul');
      summary.textContent=title+' ('+values.length+')';
      for(const value of values){const li=document.createElement('li');li.textContent=value;items.append(li);}
      details.append(summary,items);area.append(details);
    }
    area.replaceChildren();
    $('summary').textContent=input.width+' × '+input.height+' · '+input.scenes.length+' scenes · '+report.count+
      ' widgets · '+report.images+' images ('+report.embedded.length+' bundled) · '+report.videos+' video files · '+input.birthdays.length+' birthdays';
    $('favorites-wrap').hidden=!report.favorites;
    $('favorites').checked=false;
    if(report.clips)line(report.clips+' uploaded video files bundled. Shared FPP videos remain linked.');
    if(report.faces)line(report.faces+' DejaVu files included in fonts/ for recovery. The player uses its installed copies. Import never installs fonts from an archive.');
    if(report.streams)line(report.streams+' video links may contact external services during preview or playback. Only load a project you trust.');
    if(report.unused)line(report.unused+' unused embedded images will be skipped.');
    if(report.conflicts.length)line('The selected scene differs from the top-level copy. Using the saved scene for '+report.conflicts.join(', ')+'.');
    if(report.missing.length)line('Missing media retains its references. Reconnect or replace the files after import.');
    list('Missing from this player',report.missing);
    list('Settings omitted by this version',report.ignored);
    const available=new Map();
    for(const family of catalog)for(const [style,id] of Object.entries(family.styles))available.set(id,family.name+' · '+style);
    for(const face of report.fonts.values()){
      const label=document.createElement('label'),select=document.createElement('select');
      label.className='d-block mb-2';select.className='form-select form-select-sm';
      label.textContent='Missing font · '+face.name+' '+face.style+' ('+face.fields.length+')';
      select.append(new Option('Remember original · use '+(available.get(face.fallback)||face.fallback),''));
      for(const [key,name] of available)select.append(new Option('Replace with '+name,key));
      label.append(select);area.append(label);choices.push([face,select]);
    }
    const room=80-current.scenes.length;
    const widgets=320-current.scenes.reduce((sum,s)=>sum+s.widgets.length,0);
    $('merge').disabled=input.scenes.length>room||report.count>widgets;
    $('merge-note').textContent=$('merge').disabled?'Merge needs more room. This project has space for '+room+' scenes and '+widgets+' widgets.':
      'Merge adds permanent copies scaled to '+current.width+' × '+current.height+' and combines birthdays. Current panel settings stay in place. Imported playback triggers are turned off.';
    $('keep-actions').checked=false;$('actions-wrap').hidden=!report.commands;
    dialog.returnValue='';
    for(const mode of ['cancel','merge','replace'])$(mode).onclick=()=>dialog.close(mode);
    return new Promise(resolve=>{
      dialog.addEventListener('close',()=>{
        const mode=dialog.returnValue;
        const actions=$('keep-actions').checked;
        area.replaceChildren();
        if(!['merge','replace'].includes(mode)){resolve(null);return;}
        for(const [face,select] of choices)replaceFont(face,select.value);
        resolve({mode,actions,favorites:$('favorites').checked});
      },{once:true});
      dialog.showModal();
    });
  }
  window.TurtleImport={sync,inspect,replaceFont,remap,combine,review};
})();
