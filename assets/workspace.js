/* Size the local designer below FPP's fixed header. No player/API work. */
(() => {
  'use strict';
  window.TurtleWorkspace=root=>{
    const editor=root.querySelector('#tc-workspace'),center=root.querySelector('.tc-center'),stage=root.querySelector('#tc-stage'),wrap=root.querySelector('#tc-preview-wrap'),canvas=root.querySelector('#tc-canvas');
    const jump=root.querySelector('#tc-jump'),wide=root.querySelector('#tc-wide-preview'),show=root.querySelector('#tc-show-preview');
    jump.onclick=e=>{
      const button=e.target.closest('[data-jump]');
      if(!button)return;
      const target=root.querySelector('#tc-'+button.dataset.jump);
      if(target.tagName==='DETAILS')target.open=true;
      target.tabIndex=-1;
      target.focus({preventScroll:true});
      target.scrollIntoView({block:'start',behavior:'instant'});
    };
    const desktop=matchMedia('(min-width:1000px) and (min-height:520px)');
    let headers=[],frame=0,dead=false;
    const set=(name,value)=>{if(root.style.getPropertyValue(name)!==value)root.style.setProperty(name,value);};
    const refresh=()=>{if(!dead&&!frame)frame=requestAnimationFrame(layout);};
    let expanded=localStorage.getItem('tc-wide-preview')==='true';
    function applyWidth(){
      wide.disabled=!show.checked;
      wide.setAttribute('aria-pressed',String(expanded&&show.checked));
      editor.classList.toggle('tc-wide-preview',expanded&&show.checked);
      refresh();
    }
    wide.onclick=()=>{
      expanded=!expanded;
      applyWidth();
      localStorage.setItem('tc-wide-preview',String(expanded));
      editor.scrollIntoView({block:'start',behavior:'instant'});
    };
    show.addEventListener('change',applyWidth);
    applyWidth();
    function stageLimit(limit){
      if(root.style.getPropertyValue('--tc-stage-limit')===limit)return;
      root.style.setProperty('--tc-stage-limit',limit);
      stage.dispatchEvent(new Event('tc-fit-change'));
    }
    function layout(){
      frame=0;if(dead)return;
      const viewport=window.visualViewport?.height||innerHeight;
      let top=0,bottom=0;
      for(const el of headers){const r=el.getBoundingClientRect();if(r.width>innerWidth*.5&&r.height<viewport*.4){if(r.top<=4&&r.bottom>0)top=Math.max(top,r.bottom);else if(r.bottom>=viewport-4&&r.top<viewport)bottom=Math.max(bottom,viewport-r.top);}}
      top=Math.ceil(top)+12;set('--tc-sticky-top',top+'px');
      const fullHeight=Math.max(120,Math.floor(viewport-top-bottom-16));set('--tc-editor-height',fullHeight+'px');
      const start=editor.getBoundingClientRect().top;
      const height=start>top&&start<viewport-240?Math.max(240,Math.floor(viewport-start-bottom-16)):fullHeight;set('--tc-pane-height',height+'px');
      if(!desktop.matches){stageLimit('');return;}
      if(wrap.hidden||wrap.classList.contains('tc-focused')||!wrap.getClientRects().length)return;
      // Fit the panel once the workspace is in view. Controls below the canvas
      // scroll with the page, so selecting a widget, showing football samples
      // or scrolling past the scene tabs never steals space from the panel.
      const above=stage.parentElement.getBoundingClientRect().top-center.getBoundingClientRect().top;
      const maxHeight=Math.max(110,fullHeight-above-34); // clearance for rotation handles
      const aspect=canvas.width/canvas.height;
      stageLimit(Math.max(1,Math.floor(maxHeight*aspect))+'px');
    }
    const observer=window.ResizeObserver?new ResizeObserver(refresh):null;
    function resize(){
      // Include FPP theme wrappers, rather than relying on one header ID.
      headers=Array.from(document.body.querySelectorAll('*')).filter(el=>!root.contains(el)&&['fixed','sticky'].includes(getComputedStyle(el).position));
      observer?.disconnect();for(const el of [center,wrap,...headers])observer?.observe(el);refresh();
    }
    window.addEventListener('resize',resize);window.addEventListener('scroll',refresh,{passive:true});window.visualViewport?.addEventListener('resize',resize);
    root.addEventListener('toggle',refresh,true);resize();
    return {refresh,destroy(){jump.onclick=wide.onclick=null;show.removeEventListener('change',applyWidth);dead=true;cancelAnimationFrame(frame);observer?.disconnect();window.removeEventListener('resize',resize);window.removeEventListener('scroll',refresh);window.visualViewport?.removeEventListener('resize',resize);root.removeEventListener('toggle',refresh,true);}};
  };
})();
