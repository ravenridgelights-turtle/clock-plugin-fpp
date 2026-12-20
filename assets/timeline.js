/* The scene clock, transition durations and activation windows belong to the native scheduler. */
(() => {
  'use strict';
  const seconds=n=>Math.round(10*n)/10;
  function windowFor(w,duration){
    const start=w.startDelay||0;
    return {w,start,end:Math.min(duration,w.displaySeconds?start+w.displaySeconds:duration),untilEnd:!w.displaySeconds};
  }
  function tracks(widgets,duration){
    const result=[],groups=new Map();
    for(const w of [...widgets].reverse()){
      const span=windowFor(w,duration);
      if(w.groupId){
        if(!groups.has(w.groupId)){
          const group={group:w.groupId,members:[],start:duration,end:0,w:{id:w.id}};
          groups.set(w.groupId,group);result.push(group);
        }
        const row=groups.get(w.groupId);
        row.start=Math.min(row.start,span.start);row.end=Math.max(row.end,span.end);
        row.members.push(span);
        row.w.name='Group '+groups.size+' · '+row.members.length;
        row.w.locked=!!(row.w.locked||w.locked||span.start>=span.end);
      }
      result.push(span);
    }
    return result.filter(r=>!r.group||r.members.length>1);
  }
  function retime(row,a,b,duration,mode){
    if(row.w.locked||b<=a||row.end<=row.start)return;
    for(const member of row.members||[row]){
      const offset=t=>a+(t-row.start)*(b-a)/(row.end-row.start);
      const start=Math.max(a,Math.min(seconds(b-.1),seconds(offset(member.start))));
      const end=Math.min(b,Math.max(seconds(start+.1),seconds(offset(member.end))));
      member.w.startDelay=start;
      member.w.displaySeconds=end===duration&&member.untilEnd&&mode!=='end'?0:Math.max(.1,seconds(end-start));
      member.update?.(start,end);
    }
  }
  window.TurtleTiming={tracks,retime};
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
      const scale=element('div','tc-time-row'),ticks=element('div','tc-ruler');
      for(let i=0;i<=4;i++)ticks.append(element('span','',seconds(duration*i/4)+'s'));
      scale.append(element('small','','Scene time'),ticks);rows.append(scale);
      for(const track of tracks(config().widgets,duration)){
        const {w,start,end}=track;
        const row=element('div','tc-time-row'),name=element('button','btn btn-sm btn-outline-secondary',w.name);
        name.type='button';name.title=w.name;name.onclick=()=>select(w.id);
        const lane=element('div','tc-lane'),bar=element('div','tc-time-block'),label=element('small');
        if(track.group){
          row.dataset.group=track.group;
          name.title=track.members.map(m=>m.w.name).join(', ');
          row.classList.add('tc-group-track');
        }else row.dataset.widget=w.id;
        const inside=Math.max(0,end-start);
        const left=element('span','tc-time-edge left'),right=element('span','tc-time-edge right');
        bar.append(left,label,right);lane.append(bar);row.append(name,lane);rows.append(row);
        if(w.layerAnimate&&w.layerKeys?.length){
          // Mark the first pass. Repeated cycles cost no extra DOM nodes.
          for(const key of w.layerKeys){
            const tick=element('span','tc-key-tick'),at=start+key.at*(w.layerSeconds||5)/100;
            if(at>end)continue;
            tick.style.left=(100*at/duration)+'%';tick.title='Keyframe at '+seconds(at)+' s';lane.append(tick);
          }
        }
        if(!inside){bar.hidden=true;name.title+=' · outside scene duration';}
        if(w.hidden)bar.style.opacity='.35';
        const windowLabel=element('small');name.append(windowLabel);
        function set(a,b){
          const entry=(w.inTransition&&w.inTransition!=='none')?w.inSeconds??1:0;
          const exit=(w.outTransition&&w.outTransition!=='none')?w.outSeconds??1:0;
          bar.style.left=100*a/duration+'%';bar.style.width=100*(b-a)/duration+'%';
          const sum=Math.max(b-a,entry+exit,.1);
          bar.style.setProperty('--enter',100*entry/sum+'%');bar.style.setProperty('--leave',(100-100*exit/sum)+'%');
          label.textContent=seconds(a)+'–'+seconds(b)+' s';
          windowLabel.textContent=w.hidden?'Hidden':!inside?'Outside scene':a===0&&b===duration?'Entire scene':label.textContent;
          name.title=bar.title=w.name+' · Appears at '+seconds(a)+' s and ends at '+seconds(b)+' s'+(entry?' · Enters over '+entry+' s':'')+(exit?' · Leaves over '+exit+' s':'')+(w.locked?' · Locked':'');
        }
        track.update=set;set(start,end);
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
            retime(track,a,b,duration,mode);
            set(a,b);changed();seek(mode==='end'?Math.max(a,b-.1):a);
          };
          const finish=ev=>{
            bar.onpointermove=bar.onpointerup=bar.onpointercancel=bar.onlostpointercapture=null;
            dragging=false;select(w.id);
            if(moved)properties();
            // Rebuild the drag origin even when a full loop was undone.
            refresh();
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
