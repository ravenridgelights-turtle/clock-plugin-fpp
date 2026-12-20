/* Library browsing is user driven. Nothing here runs on the panel frame clock. */
(() => {
  'use strict';
  const bytes=n=>n>=1073741824?(n/1073741824).toFixed(2)+' GiB':n>=1048576?(n/1048576).toFixed(1)+' MiB':Math.ceil(n/1024)+' KiB';
  window.TurtleMedia=({$,api,tool,element,apply,remove,uses,update,replace,canRun})=>{
    const panel=$('image-library'),grid=$('images'),viewer=$('media-viewer'),count=$('media-count');
    let epoch=0,offset=0,timer,observer,large=0,debounce,queue=[],inFlight=0;
    let streaming=false;
    const previews=new Map();
    function awake(){return panel.open&&!document.hidden&&canRun();}
    function stop(){
      ++large;clearTimeout(timer);viewer.replaceChildren();viewer.hidden=true;
      if(streaming){streaming=false;void api('video_preview',{stop:true}).catch(()=>{});}
    }
    function suspend(){
      ++epoch;stop();observer?.disconnect();queue=[];clearTimeout(debounce);grid.replaceChildren();
    }
    function preview(file,canvas,cycle,token){
      const thumb=!cycle&&file.thumbnail,im=new Image(),anim=thumb?null:file.animation;
      return new Promise(resolve=>{
        im.onerror=()=>{canvas.replaceWith(element('span','small','Preview unavailable'));resolve();};
        im.onload=()=>{
          const d=canvas.getContext('2d');
          let index=0;
          function frame(){
            if(!awake()||!canvas.isConnected||(cycle?token!==large:token!==epoch))return;
            const x=anim?index%anim.columns*file.width:0,y=anim?Math.floor(index/anim.columns)*file.height:0;
            d.clearRect(0,0,canvas.width,canvas.height);d.imageSmoothingEnabled=false;
            d.drawImage(im,x,y,thumb?im.width:file.width,thumb?im.height:file.height,0,0,canvas.width,canvas.height);
            if(cycle&&anim){
              const delay=Math.max(50,anim.durations[index]);index=(index+1)%anim.frames;
              timer=setTimeout(frame,delay);
            }
          }
          frame();resolve();
        };
        im.src=TurtleRenderer.imageURL(file.id)+(thumb?'&thumb=1':'');
      });
    }
    function fillQueue(){
      while(awake()&&queue.length&&inFlight<2){
        const [entry,canvas,token]=queue.shift();
        if(token!==epoch||!canvas.isConnected)continue;
        inFlight++;preview(entry,canvas,false,token).finally(()=>{inFlight--;fillQueue();});
      }
    }
    function picture(file,largeView=false){
      const c=element('canvas','tc-thumb'),factor=largeView?1:Math.min(1,192/Math.max(file.width,file.height));
      c.width=Math.max(1,Math.round(file.width*factor));c.height=Math.max(1,Math.round(file.height*factor));
      c.setAttribute('aria-label',file.name);c.asset=file;
      return c;
    }
    function show(file){
      stop();viewer.hidden=false;
      const c=picture(file,true),windowBox=element('div','tc-image-window');
      windowBox.append(c);viewer.append(windowBox,element('strong','',file.name+' · '+c.width+' × '+c.height));
      const zoom=tool(viewer,'Toggle actual pixel size','Actual pixels',()=>{
        zoom.textContent=c.classList.toggle('tc-native')?'Fit window':'Actual pixels';
      });
      tool(viewer,'Close preview','Close',stop);preview(file,c,true,large);
      viewer.scrollIntoView({block:'nearest'});
    }
    function showVideo(file){
      stop();viewer.hidden=false;streaming=true;
      const token=large,im=element('img','tc-thumb'),status=element('span','small','Loading video preview…');
      im.hidden=true;im.alt='Silent preview of '+file.name;
      viewer.append(im,element('strong','',file.name),status);
      tool(viewer,'Close preview','Close',stop);viewer.scrollIntoView({block:'center'});
      const widget={type:'video',id:'library_'+Math.random().toString(36).slice(2),x:0,y:0,w:128,h:64,videoSource:'file',videoFile:file.id,videoLoop:true};
      const config={width:128,height:64,animationFPS:2,widgets:[widget]};
      const start=performance.now();
      async function tick(){
        if(token!==large||!streaming)return;
        if(!awake()||performance.now()-start>30000){stop();return;}
        try{
          const result=await api('video_preview',{config});
          if(token!==large)return;
          if(result.error)throw new Error(result.error);
          if(result.png){
            im.src='data:image/png;base64,'+result.png;im.hidden=false;status.textContent=' · 2 fps · silent';
            if(!previews.has(file.id)){
              if(previews.size>=8)previews.delete(previews.keys().next().value);
              previews.set(file.id,im.src);
            }
          }
          timer=setTimeout(tick,500);
        }catch(error){
          if(token===large){status.textContent=' · '+error.message;streaming=false;void api('video_preview',{stop:true}).catch(()=>{});}
        }
      }
      tick();
    }
    const chosen=new Map(),recentKey='turtle-clock-recent-media',folder=$('media-folder');
    let replacing=null,busy=false;
    function recent(){
      try{
        const value=JSON.parse(localStorage.getItem(recentKey));
        if(Array.isArray(value))return value.filter(k=>typeof k==='string'&&k.length<=300).slice(0,48);
      }catch(_){}
      return [];
    }
    function remember(file){
      try{localStorage.setItem(recentKey,JSON.stringify([file.id,...recent().filter(id=>id!==file.id)].slice(0,48)));}catch(_){}
    }
    function folderChoices(names){
      const previous=folder.value;
      const options=[['','All folders'],['favorites','Favorites'],['recent','Recently used'],['unfiled','Unfiled'],...names.map(name=>['folder:'+name,name])];
      folder.replaceChildren(...options.map(([value,name])=>new Option(name,value)));
      folder.value=options.some(([value])=>previous===value)?previous:'';
      return previous===folder.value;
    }
    async function bulk(operation){
      if(busy||!chosen.size)return;
      const files=[...chosen.values()];
      if(operation==='delete'){
        const protectedFile=files.find(f=>uses(f).length);
        if(protectedFile)throw new Error(protectedFile.name+' is used in this layout. Deselect it first.');
        if(!confirm('Permanently delete '+files.length+' selected upload(s)? Saved scenes are checked before each removal.'))return;
      }
      const name=$('media-folder-input').value.trim();
      busy=true;
      try{
        for(const file of files){
          if(operation==='delete')await remove(file);else await update(file,{folder:name});
          chosen.delete(file.id);
        }
      }finally{busy=false;refresh();}
    }
    function controls(){
      const bar=$('media-tools'),note=$('media-replace');bar.replaceChildren();note.replaceChildren();
      if(replacing){
        note.append(element('strong','','Choose a replacement for '+replacing.name));
        tool(note,'Cancel media replacement','Cancel',()=>{replacing=null;refresh();});
      }
      if(!chosen.size)return;
      const input=element('input','form-control');input.id='tc-media-folder-input';input.placeholder='Folder · blank removes';input.maxLength=40;
      input.setAttribute('aria-label','Move to folder');
      bar.append(element('strong','',chosen.size+' selected'),input);
      tool(bar,'Move selected media','Move',()=>bulk('move'));
      tool(bar,'Delete selected uploads','Delete selected',()=>bulk('delete'));
      tool(bar,'Clear selected media','Clear',()=>{chosen.clear();refresh();});
    }
    function editFields(article,file){
      const edit=element('details','small'),form=element('div','mt-1');
      const field=(title,value,max)=>{
        const label=element('label','d-block',title),input=element('input','form-control');
        input.type='text';input.value=value||'';input.maxLength=max;label.append(input);form.append(label);return input;
      };
      edit.append(element('summary','','Organize'),form);article.append(edit);
      const name=field('Display name',file.name,80),category=field('Folder',file.folder,40);
      const label=element('label','tc-check'),star=element('input','form-check-input');
      star.type='checkbox';star.checked=!!file.favorite;label.append(star,document.createTextNode('Favorite'));form.append(label);
      tool(form,'Save details for '+file.name,'Save details',async()=>{
        await update(file,{name:name.value,folder:category.value,favorite:star.checked});
        if(chosen.has(file.id))chosen.set(file.id,file);refresh();
      });
    }
    function card(file){
      const article=element('article','tc-media-card border rounded'),video=file.kind==='video';
      if(!video){
        const button=element('button','tc-thumb-button'),c=picture(file);button.type='button';
        button.setAttribute('aria-label','Preview '+file.name);button.onclick=()=>show(file);
        button.append(c);article.append(button);observer.observe(c);
      }else{
        const button=tool(article,'Preview '+file.name,'▶ Preview video',()=>showVideo(file));
        button.className='tc-video-tile';
        if(previews.has(file.id)){
          const im=element('img','tc-thumb');im.alt='';im.src=previews.get(file.id);button.prepend(im);
        }
      }
      if(file.source!=='fpp'){
        const select=element('label','tc-check small'),mark=element('input','form-check-input');
        mark.type='checkbox';mark.checked=chosen.has(file.id);mark.disabled=busy;
        mark.setAttribute('aria-label','Select '+file.name);
        mark.onchange=()=>{if(mark.checked)chosen.set(file.id,file);else chosen.delete(file.id);controls();};
        select.append(mark,document.createTextNode((file.favorite?'★ ':'')+(file.folder||'Select')));article.append(select);
      }
      const title=element('strong','',file.name),info=element('small','text-body-secondary',
        [video?(file.source==='fpp'?'FPP video':'Video'):file.kind==='gif'?'GIF · '+file.animation.frames+' frames · '+(file.animation.durations.reduce((a,b)=>a+b,0)/1000).toFixed(1)+' s':'Image',
         file.width?file.width+' × '+file.height:'',file.duration?file.duration.toFixed(1)+' s':'',bytes(file.size)].filter(Boolean).join(' · '));
      const where=uses(file),usage=element('small','text-body-secondary',where.length?'Used in '+where.length+' scene'+(where.length===1?'':'s'):'Unused in this layout');
      article.append(title,info);
      if(where.length){
        const refs=element('details','small');refs.append(element('summary','',usage.textContent));
        for(const row of where)refs.append(element('div','text-body-secondary',row));
        article.append(refs);
      }else article.append(usage);
      if(file.modified)info.append(document.createTextNode(' · '+new Date(file.modified*1000).toLocaleDateString()));
      if(file.source!=='fpp')editFields(article,file);
      const buttons=element('div','tc-actions');article.append(buttons);
      if(replacing){
        if(file.id!==replacing.id&&video===(replacing.kind==='video')){
          tool(buttons,'Replace with '+file.name,'Replace with this',()=>{
            if(replace(replacing,file)){remember(file);replacing=null;refresh();}
          });
        }
        return article;
      }
      if(where.length)tool(buttons,'Replace '+file.name+' in layout','Replace in scenes',()=>{
        replacing=file;offset=0;$('media-search').value='';$('media-kind').value=video?'video':'all';folder.value='';refresh();
      });
      tool(buttons,'Use '+file.name,'Use on panel',()=>{apply(file,false);remember(file);});
      if(!video)tool(buttons,'Use '+file.name+' as background','Background',()=>{apply(file,true);remember(file);});
      if(file.source!=='fpp')tool(buttons,'Delete '+file.name,'Delete',async()=>{
        if(!confirm('Delete '+file.name+' from this FPP?'))return;
        await remove(file);chosen.delete(file.id);refresh();
      },!!where.length);
      return article;
    }
    async function browse(){
      suspend();if(!awake())return;
      const key=epoch;count.textContent='Loading media…';
      try{
        const result=await api('media_page',{offset,folder:folder.value,recent:folder.value==='recent'?recent():[],kind:$('media-kind').value,sort:$('media-sort').value,query:$('media-search').value});
        if(epoch!==key||!awake())return;
        if(!folderChoices(result.folders||[])){offset=0;return browse();}
        controls();
        if(result.total<=offset&&offset){offset=0;return browse();}
        observer=new IntersectionObserver(entries=>{
          for(const entry of entries)if(entry.isIntersecting&&entry.target.isConnected&&key===epoch){
            observer.unobserve(entry.target);queue.push([entry.target.asset,entry.target,key]);
          }
          fillQueue();
        });
        for(const file of result.items)grid.append(card(file));
        count.textContent=result.total?(offset+1)+'–'+(offset+result.items.length)+' of '+result.total:'No matching media';
        $('media-prev').disabled=!offset;$('media-next').disabled=offset+result.items.length>=result.total;
      }catch(e){if(key===epoch)count.textContent=e.message;}
    }
    async function space(){
      if(!awake())return;
      const wrap=$('media-space');
      try{
        const s=await api('media_storage');if(!awake())return;
        const percent=s.total?Math.round(s.used/s.total*100):0;
        const title=element('strong','',percent+'% used · '+bytes(s.free)+' free of '+bytes(s.total));
        const meter=element('progress','w-100');meter.max=s.total||1;meter.value=s.used;meter.setAttribute('aria-label','FPP filesystem used');
        wrap.replaceChildren(title,meter,element('div','small','Turtle Clock '+bytes(s.pluginBytes)+' · '+Object.keys(s.counts).map(k=>s.counts[k]+' '+k+' ('+bytes(s.sizes[k])+')').join(' · ')),
          element('div','small text-body-secondary',s.path+' · '+bytes(s.reserve)+' reserved · '+bytes(s.available)+' before upload overhead'));
        wrap.append(element('div','small','Plugin media files '+s.mediaCount+' · Thumbnails '+bytes(s.thumbnailBytes)+' · Cached data '+bytes(s.cacheBytes)+' · Local font files '+bytes(s.fontBytes)),
          element('div','small text-body-secondary','Storage volume '+s.mount));
        if(s.fppVideos?.path)wrap.append(element('div','small','FPP videos · '+s.fppVideos.path+' · '+bytes(s.fppVideos.free)+' free on '+s.fppVideos.mount));
        if(s.missingCount)wrap.append(element('div','small text-warning',s.missingCount+' missing media file(s) · '+s.missing.join(', ')+(s.missingCount>s.missing.length?' …':'')));
        if(s.low)wrap.append(element('div','text-warning','Storage is low. FPP’s free-space reserve is protected.'));
      }catch(e){wrap.textContent=e.message;}
    }
    function refresh(){if(awake()){browse();space();}else suspend();}
    panel.addEventListener('toggle',refresh);document.addEventListener('visibilitychange',refresh);
    $('media-search').oninput=()=>{clearTimeout(debounce);debounce=setTimeout(()=>{offset=0;browse();},220);};
    folder.onchange=$('media-kind').onchange=$('media-sort').onchange=()=>{offset=0;browse();};
    $('media-prev').onclick=()=>{offset=Math.max(0,offset-18);browse();};
    $('media-next').onclick=()=>{offset+=18;browse();};
    $('media-refresh').onclick=refresh;
    $('media-view').onchange=e=>grid.classList.toggle('tc-media-list',e.target.value==='list');
    new IntersectionObserver(entries=>{if(!entries[0].isIntersecting&&!viewer.hidden)stop();}).observe(viewer);
    $('media-size').onchange=e=>grid.style.setProperty('--tc-tile-width',e.target.value+'rem');
    $('media-checkers').onchange=e=>panel.classList.toggle('tc-checkers',e.target.checked);
    return {refresh,suspend,streaming:()=>streaming};
  };
})();
