/* Short, explicitly requested sample of existing player counters. No frames or files. */
(() => {
  'use strict';
  window.TurtleOutputMonitor=({$,read,show,visible,preview,now=()=>performance.now()})=>{
    const toggle=$('measure-output'),clear=$('clear-output'),label=$('measurement-status');
    let token=0,timer=null,running=false,started=0,history=[];
    function stop(reason){
      if(!running)return;
      running=false;++token;
      clearTimeout(timer);timer=null;
      toggle.textContent='Measure 30 seconds';
      label.textContent=reason;
    }
    function summary(){
      const gaps=history.map(r=>r.performance.maxOutputGapMilliseconds||0);
      const n=history.length;
      return n+' sample'+(n===1?'':'s')+' · '+new Set(history.map(r=>r.scene)).size+' scenes'+
        (gaps.some(Boolean)?' · longest output gap '+Math.max(...gaps)+' ms':' · no output gaps measured');
    }
    async function sample(id){
      if(!running||id!==token)return;
      if(!visible()){stop('Measurement stopped while hidden.');return;}
      try{
        const frame=await read();
        if(!running||id!==token)return;
        if(!visible()){stop('Measurement stopped while hidden.');return;}
        const elapsed=now()-started;
        if(frame.clockState!=='running'){
          stop('Measurement stopped. Clock is '+frame.clockState+'.');return;
        }
        history.push({...frame,elapsedSeconds:Math.round(elapsed/100)/10,previewVisible:preview()});
        clear.hidden=false;show(frame);
        label.textContent=summary();
        if(elapsed>=30000||history.length>=9){stop('Complete · '+summary());return;}
        timer=setTimeout(()=>sample(id),Math.min(4000,30000-elapsed));
      }catch(e){if(id===token)stop('Measurement stopped. '+e.message);}
    }
    toggle.onclick=()=>{
      if(running){stop('Stopped · '+summary());return;}
      history=[];started=now();running=true;
      clear.hidden=true;show();
      toggle.textContent='Stop measuring';label.textContent='Reading output…';
      void sample(++token);
    };
    clear.onclick=()=>{stop('');history=[];label.textContent='';clear.hidden=true;show();};
    function check(){if(running&&!visible())stop('Measurement stopped while hidden.');}
    $('performance').addEventListener('toggle',check);
    document.addEventListener('visibilitychange',check);
    window.addEventListener('pagehide',()=>stop('Measurement stopped while hidden.'));
    return {history:()=>history,check};
  };
})();
