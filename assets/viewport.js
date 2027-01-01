/* Move the view, never the layout. The existing preview canvas stays in use. */
(() => {
  'use strict';
  window.TurtleViewport=({$,dimensions,refresh})=>{
    const view=$('viewport'),stage=$('stage'),wrap=$('preview-wrap'),zoom=$('zoom'),pan=$('pan');
    const focus=$('focus'),leave=$('focus-close'),dialog=$('focus-dialog');
    let drag=null,focused=false,native=false,scheduled=0,previousSize='',lastWidth=0;
    function size(){
      const {width,height}=dimensions();
      return [width,height,window.devicePixelRatio||1].join('/');
    }
    function fit(center=false){
      scheduled=0;
      if(wrap.hidden||!wrap.getClientRects().length)return;
      const {width,height}=dimensions();
      const fraction=(offset,visible,total)=>center||total<=visible ? .5 : (offset+visible/2)/total;
      const x=fraction(view.scrollLeft,view.clientWidth,view.scrollWidth);
      const y=fraction(view.scrollTop,view.clientHeight,view.scrollHeight);
      previousSize=size();
      view.style.height='';stage.style.maxWidth='';stage.style.width='';view.classList.remove('tc-zoomed');
      if(focused){
        // Leave black bars where the screen and the panel have different proportions.
        stage.style.maxWidth='none';
        stage.style.width=Math.max(1,Math.floor(Math.min(view.clientWidth,view.clientHeight*width/height)))+'px';
        return;
      }
      if(zoom.value!=='1'){
        const rect=stage.getBoundingClientRect();
        if(!rect.width)return;
        const factor=zoom.value;
        let pixels;
        if(factor.startsWith('px'))pixels=width*Number(factor.slice(2))/(window.devicePixelRatio||1);
        else pixels=Math.ceil(rect.width*Number(factor));
        if(pixels>rect.width+.1){
          view.style.height=Math.ceil(rect.width*height/width)+'px';
          view.classList.add('tc-zoomed');
        }
        stage.style.maxWidth='none';stage.style.width=pixels+'px';
        view.scrollLeft=view.scrollWidth*x-view.clientWidth/2;
        view.scrollTop=view.scrollHeight*y-view.clientHeight/2;
      }
      // Selection handles can extend beyond a fitted panel without any panning.
      const movable=view.classList.contains('tc-zoomed')&&(view.scrollWidth>view.clientWidth||view.scrollHeight>view.clientHeight);
      pan.disabled=!movable;
      if(!movable)pan.checked=false;
      view.classList.toggle('tc-hand',pan.checked);
      refresh();
    }
    function schedule(){
      if(!scheduled&&!wrap.hidden)scheduled=requestAnimationFrame(()=>fit());
    }
    function update(){
      if(previousSize!==size())schedule();
    }
    const observer=window.ResizeObserver?new ResizeObserver(()=>{
      if(lastWidth!==wrap.clientWidth){lastWidth=wrap.clientWidth;schedule();}
    }):null;
    observer?.observe(wrap);
    stage.addEventListener('tc-fit-change',()=>{if(!focused&&zoom.value!=='1')schedule();});
    window.addEventListener('resize',schedule);
    zoom.onchange=()=>fit(true);
    pan.onchange=()=>view.classList.toggle('tc-hand',pan.checked);
    $('outlines').onchange=()=>stage.classList.toggle('tc-no-outlines',!$('outlines').checked);
    $('guides').onchange=()=>stage.classList.toggle('tc-no-guides',!$('guides').checked);
    view.addEventListener('pointerdown',event=>{
      if(focused||pan.disabled||drag||!event.isPrimary||!(event.button===1||(pan.checked&&event.button===0)))return;
      if(view.scrollWidth<=view.clientWidth&&view.scrollHeight<=view.clientHeight)return;
      event.stopPropagation();event.preventDefault();
      drag={id:event.pointerId,x:event.clientX,y:event.clientY,left:view.scrollLeft,top:view.scrollTop};
      view.setPointerCapture(drag.id);view.classList.add('tc-panning');
    },true);
    view.addEventListener('pointermove',e=>{
      if(!drag||e.pointerId!==drag.id)return;
      view.scrollLeft=drag.left+drag.x-e.clientX;
      view.scrollTop=drag.top+drag.y-e.clientY;
    });
    function finish(e){
      if(e.pointerId===drag?.id){drag=null;view.classList.remove('tc-panning');}
    }
    for(const type of ['pointercancel','pointerup','lostpointercapture'])view.addEventListener(type,finish);
    function restore(){
      if(!focused)return;
      focused=false;native=false;
      if(dialog.contains(wrap)){dialog.close();dialog.before(wrap);}
      wrap.classList.remove('tc-focused');
      leave.hidden=true;focus.focus({preventScroll:true});fit(true);refresh();
    }
    function close(){
      if(document.fullscreenElement===wrap)document.exitFullscreen().catch(restore);
      else restore();
    }
    async function open(){
      if(focused||wrap.hidden)return;
      focused=true;leave.hidden=false;wrap.classList.add('tc-focused');
      try{
        await wrap.requestFullscreen();
        native=true;
      }catch(_){
        // Embedded FPP and mobile browsers can restrict the Fullscreen API.
        if(!focused)return;
        dialog.append(wrap);dialog.showModal();
      }
      if(!focused)return;
      leave.focus({preventScroll:true});fit();
    }
    document.addEventListener('fullscreenchange',()=>{
      if(document.fullscreenElement===wrap){native=true;schedule();}
      else if(native)restore();
    });
    dialog.oncancel=e=>{e.preventDefault();close();};
    document.addEventListener('keydown',e=>{
      if(!focused||e.target.closest?.('.tc-studio'))return;
      if(e.key==='Escape'){e.preventDefault();close();}
      if(e.key.startsWith('Arrow'))e.preventDefault();
    },true);
    focus.onclick=open;leave.onclick=close;
    update();
    return {update,close};
  };
})();
