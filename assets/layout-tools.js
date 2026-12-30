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
  function visibleBox(items){
    // Match the axis-aligned pixel bounds of the turned widget in both renderers.
    return box(items.map(item=>{
      if(!item.widgetAngle)return item;
      const {x,y,w,h}=item,radians=((item.widgetAngle%360+360)%360)*Math.PI/180;
      const c=Math.abs(Math.round(Math.cos(radians)*256)/256),s=Math.abs(Math.round(Math.sin(radians)*256)/256);
      const left=Math.floor(x+(w-c*w-s*h)/2),top=Math.floor(y+(h-s*w-c*h)/2);
      return {x:left,y:top,w:2*x+w-2*left,h:2*y+h-2*top};
    }));
  }
  function contains(w,x,y){
    if(w.hidden)return false;
    const angle=(w.widgetAngle||0)*Math.PI/180,dx=x-w.x-w.w/2,dy=y-w.y-w.h/2;
    const localX=dx*Math.cos(angle)+dy*Math.sin(angle)+w.w/2;
    const localY=dy*Math.cos(angle)-dx*Math.sin(angle)+w.h/2;
    return localX>=0&&localX<w.w&&localY>=0&&localY<w.h;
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
  function resizeTurned(original,frame,edge,dx,dy,options,angle){
    if(!angle)return resize(original,frame,edge,dx,dy,options);
    // Project pointer travel onto the local axes, then rotate the center shift
    // back to the panel so the opposite handle stays in place.
    const a=angle*Math.PI/180,c=Math.cos(a),s=Math.sin(a);
    const next=resize(original,frame,edge,Math.round(c*dx+s*dy),Math.round(c*dy-s*dx),options);
    const mx=next.x-original.x+(next.w-original.w)/2,my=next.y-original.y+(next.h-original.h)/2;
    next.x=clamp(Math.round(next.x-mx+c*mx-s*my),0,frame.width-next.w);
    next.y=clamp(Math.round(next.y-my+s*mx+c*my),0,frame.height-next.h);
    return next;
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
    if(items.length<3)return;
    const span=axis==='x'?'w':'h',ordered=items.slice().sort((a,b)=>a[axis]-b[axis]);
    const start=ordered[0][axis],end=ordered.at(-1)[axis]+ordered.at(-1)[span];
    const gap=(end-start-ordered.reduce((sum,w)=>sum+w[span],0))/(items.length-1);
    if(gap<0)throw new Error('Make more room between the outer layers to distribute without overlap.');
    let pos=start;
    for(const widget of ordered){widget[axis]=Math.round(pos);pos+=widget[span]+gap;}
  }
  const unitCount=items=>new Set(items.map(w=>w.groupId||w)).size;
  function units(items){
    const groups=new Map();
    for(const item of items){
      const key=item.groupId||item;
      if(!groups.has(key))groups.set(key,[]);
      groups.get(key).push(item);
    }
    return Array.from(groups.values(),members=>({...visibleBox(members),members}));
  }
  function shift(items,axis,delta){
    for(const item of items)item[axis]+=delta;
  }
  function mirror(items,axis){
    const frame=box(items),span=axis==='x'?'w':'h',flip=axis==='x'?'layerFlipX':'layerFlipY';
    const offset=axis==='x'?'layerX':'layerY';
    const swap=axis==='x'?{Left:'Right',Right:'Left'}:{Up:'Down',Down:'Up'};
    for(const w of items){
      w[axis]=2*frame[axis]+frame[span]-w[axis]-w[span];
      w[flip]=!w[flip];
      // Reflection reverses the rotation and the matching motion axis.
      for(const key of [offset,offset+'End','widgetAngle','layerRotate','layerRotateEnd'])if(w[key])w[key]=-w[key];
      for(const point of w.layerKeys||[]){
        if(point[axis])point[axis]=-point[axis];
        if(point.rotate)point.rotate=-point.rotate;
      }
      for(const key of ['inTransition','outTransition'])if(w[key])
        w[key]=w[key].replace(/^(slide|wipe)(Left|Right|Up|Down)$/,(_,effect,dir)=>effect+(swap[dir]||dir));
    }
  }
  function arrange(items,frame,operation,axis,across=false){
    if(!items.length||items.some(w=>w.locked))return;
    if(operation==='mirror')return mirror(items,axis);
    const rect=visibleBox(items),blocks=units(items),moves=[];
    for(const [key,span,limit] of axes){
      if(axis&&axis!==key)continue;
      if(operation==='center'){
        moves.push([items,key,Math.round((frame[limit]-rect[span])/2)-rect[key]]);
      }else if(operation==='align'){
        for(const block of blocks)moves.push([block.members,key,rect[key]+Math.round((rect[span]-block[span])/2)-block[key]]);
      }else if(operation==='space'){
        if(blocks.length<(across?2:3))throw Error(across?'Select at least two widgets or groups.':'Select at least three widgets or groups.');
        const ordered=blocks.slice().sort((a,b)=>a[key]-b[key]);
        if(across){
          const room=frame[limit]-ordered.reduce((sum,b)=>sum+b[span],0);
          if(room<0)throw Error('The selected widgets are too large to fit side by side on this axis.');
          let used=0;
          ordered.forEach((b,i)=>{
            b[key]=used+Math.round(room*(i+1)/(ordered.length+1));
            used+=b[span];
          });
        }else{
          distribute(ordered,key);
        }
        for(const b of ordered)moves.push([b.members,key,b[key]-visibleBox(b.members)[key]]);
      }
    }
    // The saved, unrotated source must still be inside the panel.
    for(const [members,key,delta] of moves){
      const span=key==='x'?'w':'h',max=key==='x'?frame.width:frame.height;
      if(members.some(w=>w[key]+delta<0||w[key]+delta+w[span]>max))
        throw Error('A rotated widget needs more room. Reduce its size or change the spacing.');
    }
    for(const move of moves)shift(...move);
  }
  function offsetPaste(items,frame,count){
    const rect=box(items);
    for(const [axis,span,limit] of axes){
      const before=rect[axis],after=frame[limit]-rect[span]-before;
      const room=Math.max(before,after);
      if(!room)continue;
      const step=Math.min(2*count,room);
      shift(items,axis,after>=step?step:-step);
    }
  }
  window.TurtleLayoutTools={box,contains,members,reorder,move,resize,resizeTurned,fit,distribute,units,unitCount,arrange,offsetPaste};
})();
