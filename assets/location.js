/* Explicit browser map. Request only visible tiles after opening or finishing a pan. */
(() => {
  'use strict';
  const clamp=(x,lo,hi)=>Math.max(lo,Math.min(hi,x)),wrap=x=>x-Math.floor(x);
  const project=(lat,lon)=>({x:wrap(lon/360+.5),y:clamp(.5-Math.asinh(Math.tan(clamp(lat,-85.0511,85.0511)*Math.PI/180))/(2*Math.PI),0,1)});
  const coords=(x,y)=>({longitude:+((wrap(x)-.5)*360).toFixed(5),latitude:+(180*Math.atan(Math.sinh((.5-clamp(y,0,1))*2*Math.PI))/Math.PI).toFixed(5)});
  window.TurtleMap={project,coords};
  window.TurtleLocation=({$,api,element,config,checkpoint,changed,settings})=>{
    const root=$('map'),tiles=$('map-tiles'),frame=$('map-tools'),match=$('zone-match'),use=$('apply-zone'),result=$('locations');
    const state=()=>[config(),config().weather,config().weather.latitude,config().weather.longitude];
    let zoom=2,center=project(30,0),drag=null,generation=0;
    function clear(){
      generation++;use.hidden=true;match.textContent='';result.replaceChildren();
    }
    function valid(id,prev){return id===generation&&state().every((v,i)=>v===prev[i]);}
    async function wait(label,fn){
      clear();const id=generation,prev=state();result.textContent=label;
      try{const accept=await fn();if(valid(id,prev)){result.replaceChildren();accept();}}
      catch(e){if(valid(id,prev))result.textContent=e.message;}
    }
    function suggest(zone){
      if(!zone){match.textContent='Time zone unknown. Clock settings are unchanged.';return;}
      const prev=state(),id=generation;
      match.textContent='Local time zone · '+zone;
      use.hidden=zone===config().timezone;
      use.onclick=()=>{
        if(!valid(id,prev)){clear();return;}
        checkpoint();config().timezone=zone;changed();settings();use.hidden=true;
        match.textContent='Clock set to '+zone+'. Check countdown times before saving.';
      };
    }
    function select(place){
      clear();checkpoint();
      const {latitude,longitude,label,timezone}=place;
      Object.assign(config().weather,{latitude,longitude,label,city:place.city||'',region:place.region||''});
      changed();settings();
      center=project(latitude,longitude);paint();
      if(timezone)suggest(timezone);
      else void wait('Looking up time zone…',async()=>{
        const zone=await api('location_zone',{latitude,longitude});return ()=>suggest(zone);
      });
    }
    for(const k of ['latitude','longitude','city'])$(k).addEventListener('input',clear);
    $('search').onclick=()=>wait('Finding nearby matches…',async()=>{
      const places=await api('search',{query:$('city').value});
      return ()=>{
        if(!places.length)result.textContent='No matches. Try a nearby city, a postal code or the map.';
        for(const p of places){
          const b=element('button','btn btn-outline-secondary m-1',p.label);b.type='button';
          b.onclick=()=>{zoom=10;select(p);};result.append(b);
        }
      };
    });
    $('city').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();$('search').click();}};
    $('location-fpp').onclick=()=>wait('Reading FPP settings…',async()=>{
      const place=await api('fpp_location');return ()=>{zoom=10;select(place);};
    });
    const size=()=>256*2**zoom;
    function removeTile(img){img.tileAbort?.abort();if(img.tileURL)URL.revokeObjectURL(img.tileURL);img.remove();}
    async function loadTile(img,z,x,y){
      const controller=new AbortController();img.tileAbort=controller;
      try{
        const r=await fetch('https://tile.openstreetmap.org/'+z+'/'+x+'/'+y+'.png',
          {signal:controller.signal,referrerPolicy:'origin',credentials:'omit'});
        if(!r.ok)throw Error('Tile unavailable');
        const blob=await r.blob();
        if(controller.signal.aborted||!img.isConnected)return;
        img.tileURL=URL.createObjectURL(blob);img.src=img.tileURL;
      }catch(e){if(!controller.signal.aborted&&img.isConnected)match.textContent='Some map tiles are unavailable. Use the city search or FPP settings.';}
    }
    function paint(){
      if(frame.hidden||document.hidden||!root.clientWidth)return;
      const width=root.clientWidth,height=root.clientHeight,n=2**zoom;
      const x0=center.x*size()-width/2,y0=center.y*size()-height/2;
      const existing=new Map(Array.from(tiles.children,img=>[img.dataset.key,img]));
      tiles.style.transform='';
      for(let x=Math.floor(x0/256);x<(x0+width)/256;x++){
        for(let y=Math.max(0,Math.floor(y0/256));y<Math.min(n,(y0+height)/256);y++){
          const key=[zoom,x,y].join('/');let img=existing.get(key);
          if(!img){
            img=new Image();img.alt='';img.draggable=false;img.dataset.key=key;img.referrerPolicy='origin';
            img.onerror=()=>{if(img.isConnected)match.textContent='Some map tiles are unavailable. Use the city search or FPP settings.';};
            tiles.append(img);void loadTile(img,zoom,(x%n+n)%n,y);
          }
          existing.delete(key);img.style.left=Math.round(x*256-x0)+'px';img.style.top=Math.round(y*256-y0)+'px';
        }
      }
      for(const img of existing.values())removeTile(img);
      $('map-plus').disabled=zoom===18;$('map-minus').disabled=zoom===1;
    }
    function move(dx,dy){
      center={x:wrap(center.x+dx/size()),y:clamp(center.y+dy/size(),0,1)};paint();
    }
    function choose(dx=0,dy=0){
      const x=center.x+dx/size(),y=center.y+dy/size();
      if(y>=0&&y<=1)select({...coords(x,y),label:'Map location'});
    }
    root.onkeydown=e=>{
      const delta={ArrowLeft:[-96,0],ArrowRight:[96,0],ArrowUp:[0,-96],ArrowDown:[0,96]}[e.key];
      if(delta){e.preventDefault();move(...delta);}
      if(e.key==='Enter'&&e.target===root)choose();
    };
    root.onpointerdown=e=>{
      if(e.button!==0||!e.isPrimary||e.target.closest('a'))return;
      drag=e;root.setPointerCapture(e.pointerId);
    };
    root.onpointermove=e=>{if(drag?.pointerId===e.pointerId)tiles.style.transform='translate('+(e.clientX-drag.clientX)+'px,'+(e.clientY-drag.clientY)+'px)';};
    root.onpointerup=e=>{
      if(drag?.pointerId!==e.pointerId)return;
      const dx=drag.clientX-e.clientX,dy=drag.clientY-e.clientY,r=root.getBoundingClientRect();
      drag=null;tiles.style.transform='';
      if(Math.hypot(dx,dy)>4)move(dx,dy);
      else choose(e.clientX-r.left-r.width/2,e.clientY-r.top-r.height/2);
    };
    root.onlostpointercapture=()=>{drag=null;tiles.style.transform='';};
    $('map-pin').onclick=()=>choose();
    $('map-plus').onclick=()=>{zoom=Math.min(18,zoom+1);paint();};
    $('map-minus').onclick=()=>{zoom=Math.max(1,zoom-1);paint();};
    function close(){
      frame.hidden=true;for(const img of Array.from(tiles.children))removeTile(img);$('location-map').setAttribute('aria-expanded','false');$('location-map').textContent='Open world map';
    }
    $('location-map').onclick=()=>{
      if(!frame.hidden){close();return;}
      const w=config().weather;
      if(w.latitude!=null&&w.longitude!=null){center=project(w.latitude,w.longitude);zoom=9;}
      frame.hidden=false;$('location-map').setAttribute('aria-expanded','true');$('location-map').textContent='Close map';paint();
    };
    $('data-weather').addEventListener('toggle',()=>{if(!$('data-weather').open)close();});
    if(window.ResizeObserver)new ResizeObserver(paint).observe(root);
    document.addEventListener('visibilitychange',paint);
  };
})();
