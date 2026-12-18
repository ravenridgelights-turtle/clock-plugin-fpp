/* Library browsing is user driven. Nothing here runs on the panel frame clock. */
(() => {
  'use strict';
  const bytes=n=>n>=1073741824?(n/1073741824).toFixed(2)+' GiB':n>=1048576?(n/1048576).toFixed(1)+' MiB':Math.ceil(n/1024)+' KiB';
  window.TurtleMedia=({$,api,tool,element,apply,remove,uses,canRun})=>{
    const panel=$('image-library'),grid=$('images'),viewer=$('media-viewer'),count=$('media-count');
    let epoch=0,offset=0,timer,observer,large=0,debounce,queue=[],inFlight=0;
    function awake(){return panel.open&&!document.hidden&&canRun();}
    function stop(){
      ++large;clearTimeout(timer);viewer.replaceChildren();viewer.hidden=true;
    }
    function suspend(){
      ++epoch;stop();observer?.disconnect();queue=[];clearTimeout(debounce);grid.replaceChildren();
    }
    function preview(file,canvas,cycle,token){
      const im=new Image(),anim=file.animation;
      return new Promise(resolve=>{
        im.onerror=()=>{canvas.replaceWith(element('span','small','Preview unavailable'));resolve();};
        im.onload=()=>{
          const d=canvas.getContext('2d');
          let index=0;
          function frame(){
            if(!awake()||!canvas.isConnected||(cycle?token!==large:token!==epoch))return;
            const x=anim?index%anim.columns*file.width:0,y=anim?Math.floor(index/anim.columns)*file.height:0;
            d.clearRect(0,0,canvas.width,canvas.height);d.imageSmoothingEnabled=false;
            d.drawImage(im,x,y,file.width,file.height,0,0,canvas.width,canvas.height);
            if(cycle&&anim){
              const delay=Math.max(50,anim.durations[index]);index=(index+1)%anim.frames;
              timer=setTimeout(frame,delay);
            }
          }
          frame();resolve();
        };
        im.src=TurtleRenderer.imageURL(file.id);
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
      const c=element('canvas','tc-thumb'),factor=Math.min(1,(largeView?768:192)/Math.max(file.width,file.height));
      c.width=Math.max(1,Math.round(file.width*factor));c.height=Math.max(1,Math.round(file.height*factor));
      c.setAttribute('aria-label',file.name);c.asset=file;
      return c;
    }
    function show(file){
      stop();viewer.hidden=false;
      const c=picture(file,true);viewer.append(c,element('strong','',file.name));
      tool(viewer,'Close preview','Close',stop);preview(file,c,true,large);
      viewer.scrollIntoView({block:'nearest'});
    }
    function card(file){
      const article=element('article','tc-media-card border rounded'),video=file.kind==='video';
      if(!video){
        const button=element('button','tc-thumb-button'),c=picture(file);button.type='button';
        button.setAttribute('aria-label','Preview '+file.name);button.onclick=()=>show(file);
        button.append(c);article.append(button);observer.observe(c);
      }else article.append(element('div','tc-video-tile','▶ Video'));
      const title=element('strong','',file.name),info=element('small','text-body-secondary',
        [video?(file.source==='fpp'?'FPP video':'Video'):file.kind==='gif'?'GIF · '+file.animation.frames+' frames':'Image',
         video?'':file.width+' × '+file.height,bytes(file.size)].filter(Boolean).join(' · '));
      const where=uses(file),usage=element('small','text-body-secondary',where.length?'Used in '+where.length+' scene'+(where.length===1?'':'s'):'Unused in this layout');
      usage.title=where.join(', ');article.append(title,info,usage);
      const buttons=element('div','tc-actions');article.append(buttons);
      tool(buttons,'Use '+file.name,'Use on panel',()=>apply(file,false));
      if(!video)tool(buttons,'Use '+file.name+' as background','Background',()=>apply(file,true));
      if(file.source!=='fpp')tool(buttons,'Delete '+file.name,'Delete',async()=>{
        if(!confirm('Delete '+file.name+' from this FPP?'))return;
        await remove(file);refresh();
      },!!where.length);
      return article;
    }
    async function browse(){
      suspend();if(!awake())return;
      const key=epoch;count.textContent='Loading media…';
      try{
        const result=await api('media_page',{offset,kind:$('media-kind').value,sort:$('media-sort').value,query:$('media-search').value});
        if(epoch!==key||!awake())return;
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
        if(s.low)wrap.append(element('div','text-warning','Storage is low. FPP’s free-space reserve is protected.'));
      }catch(e){wrap.textContent=e.message;}
    }
    function refresh(){if(awake()){browse();space();}else suspend();}
    panel.addEventListener('toggle',refresh);document.addEventListener('visibilitychange',refresh);
    $('media-search').oninput=()=>{clearTimeout(debounce);debounce=setTimeout(()=>{offset=0;browse();},220);};
    $('media-kind').onchange=$('media-sort').onchange=()=>{offset=0;browse();};
    $('media-prev').onclick=()=>{offset=Math.max(0,offset-18);browse();};
    $('media-next').onclick=()=>{offset+=18;browse();};
    $('media-refresh').onclick=refresh;
    $('media-view').onchange=e=>grid.classList.toggle('tc-media-list',e.target.value==='list');
    new IntersectionObserver(entries=>{if(!entries[0].isIntersecting&&!viewer.hidden)stop();}).observe(viewer);
    return {refresh,suspend};
  };
})();
