/* Compact FPP Status controls. No preview, font download or frame rendering here. */
(() => {
  'use strict';
  function init(){
    if(document.getElementById('tc-status'))return;
    const anchor=document.querySelector('#playerStatusTop .playerStatusRow')||document.querySelector('#remoteModeInfo .statusTable');if(!anchor)return;
    const api='plugin.php?plugin=clock-plugin-fpp&page=clock-api.php&nopage=1';
    const box=document.createElement('section');box.id='tc-status';box.hidden=true;box.setAttribute('aria-label','Turtle Clock');
    const title=document.createElement('strong'),detail=document.createElement('span'),link=document.createElement('a'),stop=document.createElement('button');
    title.textContent='◷ Turtle Clock';link.textContent='Panel designer';link.href='plugin.php?_menu=status&plugin=clock-plugin-fpp&page=editor.php';stop.type='button';stop.textContent='Stop clock';box.append(title,detail,link,stop);anchor.insertAdjacentElement('afterend',box);
    let timer,request,disposed=false;
    async function read(){
      clearTimeout(timer);if(document.hidden||disposed||request)return;
      request=new AbortController();const timeout=setTimeout(()=>request?.abort(),5000);
      try{const r=await fetch(api+'&action=status',{credentials:'same-origin',cache:'no-store',signal:request.signal});const result=await r.json();if(!r.ok||!result.ok)throw new Error();const d=result.data;box.hidden=!d.enabled;title.textContent='◷ Turtle Clock · '+d.status.state;detail.textContent=d.status.model+' · '+(d.status.error||d.status.message)+(d.nextCountdown?' · '+d.nextCountdown.name+' → '+d.nextCountdown.target:'');}
      catch(_){box.hidden=true;}finally{clearTimeout(timeout);request=null;if(!disposed&&!document.hidden)timer=setTimeout(read,8000);}
    }
    stop.addEventListener('click',async()=>{stop.disabled=true;try{const r=await fetch(api,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'stop'})});const d=await r.json();if(!r.ok||!d.ok)throw new Error(d.error||'Stop failed.');box.hidden=true;}catch(e){detail.textContent=e.message;}finally{stop.disabled=false;read();}});
    document.addEventListener('visibilitychange',()=>{clearTimeout(timer);if(document.hidden)request?.abort();else read();});
    window.addEventListener('pagehide',()=>{disposed=true;clearTimeout(timer);request?.abort();});
    window.addEventListener('pageshow',e=>{if(e.persisted){disposed=false;read();}});read();
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
