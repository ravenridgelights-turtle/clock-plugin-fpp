/* Pointer/touch and keyboard sorting without a third-party UI dependency. */
(() => {
  window.TurtleSort=(handle,row,list,kind,commit)=>{
    handle.style.touchAction='none';
    handle.addEventListener('keydown',e=>{
      const delta=['ArrowUp','ArrowLeft'].includes(e.key)?-1:['ArrowDown','ArrowRight'].includes(e.key)?1:0;
      if(!delta)return;e.preventDefault();e.stopPropagation();
      const rows=Array.from(list.children),index=rows.indexOf(row),target=rows[index+delta];
      if(target)commit(row.dataset.sortId,delta<0?target.dataset.sortId:(rows[index+2]?.dataset.sortId||null));
    });
    handle.addEventListener('pointerdown',e=>{
      if(e.button!==0)return;e.preventDefault();e.stopPropagation();handle.setPointerCapture(e.pointerId);
      let before=null,moved=false;const start={x:e.clientX,y:e.clientY};
      const clear=()=>{for(const child of list.children)child.classList.remove('tc-drop-before','tc-drop-after');};
      const move=ev=>{
        if(Math.hypot(ev.clientX-start.x,ev.clientY-start.y)<4&&!moved)return;
        moved=true;row.classList.add('tc-sorting');clear();
        const others=Array.from(list.children).filter(child=>child!==row);
        if(kind==='vertical'){
          const target=others.find(child=>{const r=child.getBoundingClientRect();return ev.clientY<r.top+r.height/2;});
          before=target?.dataset.sortId||null;if(target)target.classList.add('tc-drop-before');else others.at(-1)?.classList.add('tc-drop-after');
        }else{
          let nearest=null,distance=Infinity;
          for(const child of others){const r=child.getBoundingClientRect(),d=Math.hypot(ev.clientX-r.left-r.width/2,ev.clientY-r.top-r.height/2);if(d<distance){distance=d;nearest=child;}}
          if(nearest){const r=nearest.getBoundingClientRect(),after=ev.clientY>r.bottom||(ev.clientY>=r.top&&ev.clientX>r.left+r.width/2),index=others.indexOf(nearest);before=after?(others[index+1]?.dataset.sortId||null):nearest.dataset.sortId;nearest.classList.add(after?'tc-drop-after':'tc-drop-before');}
        }
        if(ev.clientY>innerHeight-30)window.scrollBy(0,18);else if(ev.clientY<30)window.scrollBy(0,-18);
      };
      const finish=ev=>{handle.removeEventListener('pointermove',move);handle.removeEventListener('pointerup',finish);handle.removeEventListener('pointercancel',finish);row.classList.remove('tc-sorting');clear();if(moved&&ev.type!=='pointercancel')commit(row.dataset.sortId,before);};
      handle.addEventListener('pointermove',move);handle.addEventListener('pointerup',finish);handle.addEventListener('pointercancel',finish);
    });
  };
})();
