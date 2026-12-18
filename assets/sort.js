/* Pointer/touch and keyboard sorting without a third-party UI dependency. */
(() => {
  window.TurtleSort=(handle,row,list,kind,commit)=>{
    handle.style.touchAction='none';
    handle.addEventListener('keydown',e=>{
      const delta=['ArrowUp','ArrowLeft'].includes(e.key)?-1:['ArrowDown','ArrowRight'].includes(e.key)?1:0;
      if(!delta)return;e.preventDefault();e.stopPropagation();
      const rows=Array.from(list.children).filter(child=>!child.hidden),index=rows.indexOf(row),target=rows[index+delta];
      if(target)commit(row.dataset.sortId,delta<0?target.dataset.sortId:(rows[index+2]?.dataset.sortId||null));
    });
    handle.addEventListener('pointerdown',e=>{
      if(e.button!==0)return;e.preventDefault();e.stopPropagation();handle.setPointerCapture(e.pointerId);
      let before=null,moved=false,autoFrame=0,lastX=e.clientX,lastY=e.clientY;const start={x:e.clientX,y:e.clientY};
      let scroller=list;
      while(scroller&&scroller!==document.body){const style=getComputedStyle(scroller);if(/auto|scroll/.test(style.overflowY)&&scroller.scrollHeight>scroller.clientHeight+1)break;scroller=scroller.parentElement;}
      if(scroller===document.body)scroller=null;
      const autoScroll=()=>{
        autoFrame=0;if(!moved)return;
        const r=scroller?scroller.getBoundingClientRect():{top:0,bottom:innerHeight};
        const delta=lastY<r.top+28?-12:lastY>r.bottom-28?12:0;
        if(delta){if(scroller)scroller.scrollTop+=delta;else window.scrollBy(0,delta);targetAt(lastX,lastY);autoFrame=requestAnimationFrame(autoScroll);}
      };
      const clear=()=>{for(const child of list.children)child.classList.remove('tc-drop-before','tc-drop-after');};
      const targetAt=(x,y)=>{
        clear();
        const others=Array.from(list.children).filter(child=>!child.hidden&&child!==row);
        if(kind==='vertical'){
          const target=others.find(child=>{const r=child.getBoundingClientRect();return y<r.top+r.height/2;});
          before=target?.dataset.sortId||null;if(target)target.classList.add('tc-drop-before');else others.at(-1)?.classList.add('tc-drop-after');
        }else{
          let nearest=null,distance=Infinity;
          for(const child of others){const r=child.getBoundingClientRect(),d=Math.hypot(x-r.left-r.width/2,y-r.top-r.height/2);if(d<distance){distance=d;nearest=child;}}
          if(nearest){const r=nearest.getBoundingClientRect(),after=y>r.bottom||(y>=r.top&&x>r.left+r.width/2),index=others.indexOf(nearest);before=after?(others[index+1]?.dataset.sortId||null):nearest.dataset.sortId;nearest.classList.add(after?'tc-drop-after':'tc-drop-before');}
        }
      };
      const move=ev=>{
        if(Math.hypot(ev.clientX-start.x,ev.clientY-start.y)<4&&!moved)return;
        moved=true;lastX=ev.clientX;lastY=ev.clientY;if(!autoFrame)autoFrame=requestAnimationFrame(autoScroll);row.classList.add('tc-sorting');targetAt(lastX,lastY);
      };
      const finish=ev=>{const didMove=moved;cancelAnimationFrame(autoFrame);moved=false;handle.removeEventListener('pointermove',move);handle.removeEventListener('pointerup',finish);handle.removeEventListener('pointercancel',finish);row.classList.remove('tc-sorting');clear();if(didMove&&ev.type!=='pointercancel')commit(row.dataset.sortId,before);};
      handle.addEventListener('pointermove',move);handle.addEventListener('pointerup',finish);handle.addEventListener('pointercancel',finish);
    });
  };
})();
