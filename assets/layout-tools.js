/* Editor-only geometry. The saved widget rectangles remain in panel pixels. */
(() => {
  'use strict';
  const clamp=(n,min,max)=>Math.max(min,Math.min(n,max));
  const axes=[['x','w','width'],['y','h','height']];
  function box(items){
    if(!items.length)return null;
    const result={};
    for(const [axis,span] of axes){
      result[axis]=Math.min(...items.map(w=>w[axis]));
      result[span]=Math.max(...items.map(w=>w[axis]+w[span]))-result[axis];
    }
    return result;
  }
  function members(items,ids){
    const groups=new Set(items.filter(w=>ids.has(w.id)&&w.groupId).map(w=>w.groupId));
    return items.filter(w=>ids.has(w.id)||groups.has(w.groupId));
  }
  function reorder(items,selected,before){
    if(selected.some(w=>w.id===before))return items;
    const rest=items.filter(w=>!selected.includes(w)),index=rest.findIndex(w=>w.id===before);
    rest.splice(index<0?rest.length:index,0,...items.filter(w=>selected.includes(w)));
    return rest;
  }
  function move(source,frame,dx,dy,options={}){
    const original=box(source),result={...original},guides={};
    for(const [axis,span,limit] of axes){
      let start=original[axis]+(axis==='x'?dx:dy);
      if(options.step>1)start=Math.round(start/options.step)*options.step;
      if(options.snap){
        const target=[0,frame[limit]/2,frame[limit]];
        for(const w of options.neighbors||[])target.push(w[axis],w[axis]+w[span]/2,w[axis]+w[span]);
        let closest=Infinity,offset=0;
        for(const point of target)for(const delta of [0,original[span]/2,original[span]]){
          const gap=point-delta-start;
          if(Math.abs(gap)<=2&&Math.abs(gap)<closest){
            closest=Math.abs(gap);offset=Math.round(gap);guides[axis]=point;
          }
        }
        start+=offset;
      }
      result[axis]=clamp(start,0,frame[limit]-original[span]);
      if(start!==result[axis])delete guides[axis];
    }
    return {rect:result,guides};
  }
  function resize(original,frame,edge,dx,dy,{aspect=false,center=false,step=1}={}){
    const rect={...original},factors=[],maximum=[];
    for(const [axis,span,limit] of axes){
      const low=edge.includes(axis==='x'?'w':'n'),high=edge.includes(axis==='x'?'e':'s');
      let delta=axis==='x'?dx:dy;
      const point=original[axis]+(low?0:original[span]);
      if(step>1&&delta)delta=Math.round((point+delta)/step)*step-point;
      const middle=original[axis]+original[span]/2;
      const available=center||!(low||high)?2*Math.min(middle,frame[limit]-middle):
        low?original[axis]+original[span]:frame[limit]-original[axis];
      maximum.push(available/original[span]);
      if(low||high){
        rect[span]=clamp(original[span]+(low?-delta:delta)*(center?2:1),1,available);
        factors.push(rect[span]/original[span]);
      }
    }
    if(aspect){
      const factor=Math.min(...maximum,factors.sort((a,b)=>Math.abs(b-1)-Math.abs(a-1))[0]||1);
      for(const [,span] of axes)rect[span]=Math.max(1,Math.round(original[span]*factor));
    }
    for(const [axis,span,limit] of axes){
      const low=edge.includes(axis==='x'?'w':'n'),high=edge.includes(axis==='x'?'e':'s');
      const amount=(center||!(low||high))?0.5:(low?1:0);
      rect[axis]=clamp(Math.round(original[axis]+amount*(original[span]-rect[span])),0,frame[limit]-rect[span]);
    }
    return rect;
  }
  function fit(targets,source,rect){
    const origin=box(source);
    targets.forEach((w,i)=>{
      const old=source[i];
      for(const [axis,span] of axes){
        const scale=rect[span]/origin[span],start=old[axis]-origin[axis];
        const offset=Math.min(rect[span]-1,Math.round(start*scale));
        w[axis]=rect[axis]+offset;
        w[span]=Math.max(1,Math.round((start+old[span])*scale)-offset);
      }
    });
  }
  function distribute(items,axis){
    const span=axis==='x'?'w':'h',ordered=items.slice().sort((a,b)=>a[axis]-b[axis]);
    const start=ordered[0][axis],end=ordered.at(-1)[axis]+ordered.at(-1)[span];
    const gap=(end-start-ordered.reduce((sum,w)=>sum+w[span],0))/(items.length-1);
    if(gap<0)throw new Error('Make more room between the outer layers to distribute without overlap.');
    let pos=start;
    for(const widget of ordered){widget[axis]=Math.round(pos);pos+=widget[span]+gap;}
  }
  window.TurtleLayoutTools={box,members,reorder,move,resize,fit,distribute};
})();
