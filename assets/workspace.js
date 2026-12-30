/* Size the local designer below FPP's fixed header. No player/API work. */
(() => {
  'use strict';
  window.TurtleWorkspace=root=>{
    const editor=root.querySelector('#tc-workspace'),center=root.querySelector('.tc-center'),stage=root.querySelector('#tc-stage'),wrap=root.querySelector('#tc-preview-wrap'),canvas=root.querySelector('#tc-canvas');
    const jump=root.querySelector('#tc-jump');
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
    function layout(){
      frame=0;if(dead)return;
      const viewport=window.visualViewport?.height||innerHeight;
      let top=0,bottom=0;
      for(const el of headers){const r=el.getBoundingClientRect();if(r.width>innerWidth*.5&&r.height<viewport*.4){if(r.top<=4&&r.bottom>0)top=Math.max(top,r.bottom);else if(r.bottom>=viewport-4&&r.top<viewport)bottom=Math.max(bottom,viewport-r.top);}}
      top=Math.ceil(top)+12;set('--tc-sticky-top',top+'px');
      const fullHeight=Math.max(120,Math.floor(viewport-top-bottom-16));set('--tc-editor-height',fullHeight+'px');
      const start=editor.getBoundingClientRect().top;
      const height=start>top&&start<viewport-240?Math.max(240,Math.floor(viewport-start-bottom-16)):fullHeight;set('--tc-pane-height',height+'px');
      if(!desktop.matches){root.style.removeProperty('--tc-stage-limit');return;}
      if(wrap.hidden||wrap.classList.contains('tc-focused')||!wrap.getClientRects().length)return;
      const padding=getComputedStyle(wrap),available=wrap.clientWidth-parseFloat(padding.paddingLeft)-parseFloat(padding.paddingRight);
      let chrome=center.getBoundingClientRect().height-stage.parentElement.getBoundingClientRect().height;
      // Expanded tests and timeline controls may scroll below the canvas. Do
      // not shrink the whole panel to a sliver to fit an open form.
      for(const details of center.querySelectorAll('#tc-sim[open],#tc-timeline[open],#tc-performance[open]')){
        chrome-=Math.max(0,details.offsetHeight-details.querySelector('summary').offsetHeight);
      }
      // Near the bottom of the page, a partly visible editor may have less
      // height than its own toolbars. Do not squeeze the handles together.
      const aspect=canvas.width/canvas.height;
      const minimum=Math.min(320,Math.max(110,fullHeight-chrome-2)*aspect);
      const width=Math.max(16,Math.min(available,Math.max(minimum,(height-chrome-2)*aspect)));
      set('--tc-stage-limit',Math.floor(width)+'px');
    }
    const observer=window.ResizeObserver?new ResizeObserver(refresh):null;
    function resize(){
      // Include FPP theme wrappers, rather than relying on one header ID.
      headers=Array.from(document.body.querySelectorAll('*')).filter(el=>!root.contains(el)&&['fixed','sticky'].includes(getComputedStyle(el).position));
      observer?.disconnect();for(const el of [center,wrap,...headers])observer?.observe(el);refresh();
    }
    window.addEventListener('resize',resize);window.addEventListener('scroll',refresh,{passive:true});window.visualViewport?.addEventListener('resize',resize);
    root.addEventListener('toggle',refresh,true);resize();
    return {refresh,destroy(){jump.onclick=null;dead=true;cancelAnimationFrame(frame);observer?.disconnect();window.removeEventListener('resize',resize);window.removeEventListener('scroll',refresh);window.visualViewport?.removeEventListener('resize',resize);root.removeEventListener('toggle',refresh,true);}};
  };
})();
