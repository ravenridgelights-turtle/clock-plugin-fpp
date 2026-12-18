/* The scene clock, transition durations and activation windows belong to the native scheduler. */
(() => {
  'use strict';
  window.TurtleTimeline=({$,element,select,checkpoint,changed,properties,config,current,timing,seek,resume,paused})=>{
    const panel=$('timeline'),rows=$('tracks'),toggle=$('time-toggle');
    let dragging=false;
    function head(){
      if(!panel.open)return;
      const {elapsed}=timing(),duration=current().duration;
      rows.style.setProperty('--tc-playhead',Math.min(100,100*elapsed/duration)+'%');
      $('time-value').textContent=elapsed.toFixed(1)+' / '+duration+' s';
      toggle.textContent=paused()?'Resume':'Pause';
    }
    function refresh(){
      if(!panel.open||dragging||!current())return;
      const duration=current().duration;
      rows.replaceChildren();
      for(const w of [...config().widgets].reverse()){
        const row=element('div','tc-time-row'),name=element('button','btn btn-sm btn-outline-secondary',w.name);
        name.type='button';name.title=w.name;name.onclick=()=>select(w.id);
        const lane=element('div','tc-lane'),bar=element('div','tc-time-block'),label=element('small');
        row.dataset.widget=w.id;
        const start=w.startDelay||0,end=Math.min(duration,w.displaySeconds?start+w.displaySeconds:duration);
        const inside=Math.max(0,end-start);
        const left=element('span','tc-time-edge left'),right=element('span','tc-time-edge right');
        const seconds=n=>Math.round(10*n)/10;
        bar.append(left,label,right);lane.append(bar);row.append(name,lane);rows.append(row);
        if(!inside){bar.hidden=true;name.title+=' · outside scene duration';}
        if(w.hidden)bar.style.opacity='.35';
        function set(a,b){
          const entry=(w.inTransition&&w.inTransition!=='none')?w.inSeconds??1:0;
          const exit=(w.outTransition&&w.outTransition!=='none')?w.outSeconds??1:0;
          bar.style.left=100*a/duration+'%';bar.style.width=100*(b-a)/duration+'%';
          const sum=Math.max(b-a,entry+exit,.1);
          bar.style.setProperty('--enter',100*entry/sum+'%');bar.style.setProperty('--leave',(100-100*exit/sum)+'%');
          label.textContent=seconds(a)+'–'+seconds(b)+' s';
          bar.title=w.name+' · '+label.textContent+' · In '+entry+' s · Out '+exit+' s'+(w.locked?' · Locked':'');
        }
        set(start,end);
        lane.onclick=e=>{if(e.target===lane)seek(seconds(Math.max(0,Math.min(duration,e.offsetX/lane.clientWidth*duration))));};
        bar.onpointerdown=e=>{
          if(e.button!==0)return;
          e.preventDefault();dragging=true;bar.setPointerCapture(e.pointerId);
          const mode=e.target===left?'start':e.target===right?'end':'move';
          const width=lane.getBoundingClientRect().width;
          let moved=false;
          bar.onpointermove=ev=>{
            if(w.locked||Math.abs(ev.clientX-e.clientX)<3&&!moved)return;
            const delta=seconds((ev.clientX-e.clientX)*duration/width);
            if(!moved){checkpoint();moved=true;}
            const a=mode==='end'?start:seconds(Math.max(0,Math.min(mode==='move'?duration-inside:end-.1,start+delta)));
            const b=mode==='start'?end:mode==='move'?seconds(a+inside):seconds(Math.min(duration,Math.max(start+.1,end+delta)));
            w.startDelay=a;w.displaySeconds=b===duration&&!w.displaySeconds&&mode!=='end'?0:seconds(b-a);
            set(a,b);changed();seek(mode==='end'?Math.max(a,b-.1):a);
          };
          const finish=ev=>{
            bar.onpointermove=bar.onpointerup=bar.onpointercancel=bar.onlostpointercapture=null;
            dragging=false;select(w.id);
            if(moved){properties();refresh();}
          };
          bar.onpointerup=bar.onpointercancel=bar.onlostpointercapture=finish;
        };
      }
      head();
    }
    panel.addEventListener('toggle',refresh);
    toggle.onclick=()=>paused()?resume():seek(timing().elapsed);
    return {head,refresh};
  };
})();
