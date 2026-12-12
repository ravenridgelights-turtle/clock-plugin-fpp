/* Compact FPP Status controls. No preview, font download or frame rendering here. */
(() => {
  'use strict';
  function init(){
    if(document.getElementById('tc-status'))return;
    // FPP keeps every mode in the DOM and hides inactive panels. Put the
    // card outside those panels, so a hidden Player section cannot capture it.
    const anchor=document.getElementById('programControl')||document.getElementById('remoteModeInfo')||document.getElementById('playerModeInfo')||document.getElementById('playerStatusTop');if(!anchor)return;
    const api='plugin.php?plugin=clock-plugin-fpp&page=clock-api.php&nopage=1';
    const box=document.createElement('section');box.id='tc-status';box.hidden=true;box.setAttribute('aria-label','Turtle Clock');
    const title=document.createElement('strong'),titleText=document.createElement('span'),icon=document.createElement('img'),detail=document.createElement('span'),link=document.createElement('a'),stop=document.createElement('button');
    icon.src='plugin.php?plugin=clock-plugin-fpp&file=icon.png&nopage=1&v=1.1.0';icon.alt='';icon.width=28;icon.height=28;titleText.textContent='Turtle Clock';title.append(icon,titleText);link.textContent='Panel designer';link.href='plugin.php?_menu=status&plugin=clock-plugin-fpp&page=editor.php';stop.type='button';stop.textContent='Stop clock';box.append(title,detail,link,stop);anchor.insertAdjacentElement('beforebegin',box);
    let timer,request,disposed=false;
    async function read(){
      clearTimeout(timer);if(document.hidden||disposed||request)return;
      request=new AbortController();const timeout=setTimeout(()=>request?.abort(),5000);
      try{const r=await fetch(api+'&action=status',{credentials:'same-origin',cache:'no-store',signal:request.signal});const result=await r.json();if(!r.ok||!result.ok)throw new Error();const d=result.data;box.hidden=!d.enabled;titleText.textContent='Turtle Clock · '+d.status.state;detail.textContent=d.status.model+' · '+(d.status.error||d.status.message)+(d.scene?.mode==='cycle'?' · '+(d.scene.phase?d.scene.phase+' scenes':'scene cycle'):'')+(d.nextCountdown?' · '+d.nextCountdown.name+' → '+d.nextCountdown.target:'');}
      catch(_){box.hidden=true;}finally{clearTimeout(timeout);request=null;if(!disposed&&!document.hidden)timer=setTimeout(read,8000);}
    }
    stop.addEventListener('click',async()=>{stop.disabled=true;try{const r=await fetch(api,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'stop'})});const d=await r.json();if(!r.ok||!d.ok)throw new Error(d.error||'Stop failed.');box.hidden=true;}catch(e){detail.textContent=e.message;}finally{stop.disabled=false;read();}});
    document.addEventListener('visibilitychange',()=>{clearTimeout(timer);if(document.hidden)request?.abort();else read();});
    window.addEventListener('pagehide',()=>{disposed=true;clearTimeout(timer);request?.abort();});
    window.addEventListener('pageshow',e=>{if(e.persisted){disposed=false;read();}});read();
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
