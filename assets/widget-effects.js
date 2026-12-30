/* Local per-widget scene transitions. No whole-panel fades or external runtime. */
(() => {
  'use strict';
  const surface=(w,h)=>{const c=document.createElement('canvas');c.width=w;c.height=h;return c;};
  const ctx=c=>{const b=c.getContext('2d');b.imageSmoothingEnabled=false;return b;};
  const gradients=new Map();
  function configured(w){return !!(w.startDelay||w.displaySeconds||['in','out'].some(side=>(w[side+'Transition']||'none')!=='none'&&(w[side+'Seconds']??1)>0));}
  function windowTimes(w,duration){
    const start=w.startDelay||0;let end=w.displaySeconds?start+w.displaySeconds:duration,incoming=(w.inTransition||'none')!=='none'?(w.inSeconds??1):0,outgoing=(w.outTransition||'none')!=='none'?(w.outSeconds??1):0;
    if(duration!=null)end=end!=null?Math.min(end,duration):duration;if(end==null)outgoing=0;
    if(end!=null&&incoming+outgoing>end-start&&end>start){const factor=(end-start)/(incoming+outgoing);incoming*=factor;outgoing*=factor;}
    return {start,end,incoming,outgoing};
  }
  function timing(w,elapsed,duration=null){
    if(!configured(w))return [2,1,'none'];
    const {start,end,incoming,outgoing}=windowTimes(w,duration);
    if(end!=null&&end<=start)return [4,0,'none'];if(elapsed<start)return [0,0,'none'];if(end!=null&&elapsed>=end)return [4,0,'none'];
    let stage,q,kind;
    if(incoming&&elapsed<start+incoming){stage=1;q=(elapsed-start)/incoming;kind=w.inTransition;}
    else if(outgoing&&elapsed>=end-outgoing){stage=3;q=(end-elapsed)/outgoing;kind=w.outTransition;}
    else return [2,1,'none'];
    if((w.transitionEase||'smooth')==='smooth')q=q*q*(3-2*q);
    return [stage,Math.max(0,Math.min(1,q)),kind];
  }
  const stages=(config,elapsed,duration=null)=>config.widgets.filter(configured).map(w=>timing(w,elapsed,duration)[0]);
  const moving=(config,elapsed,duration=null)=>config.widgets.some(w=>configured(w)&&[1,3].includes(timing(w,elapsed,duration)[0]));
  function nextChange(config,elapsed,duration=null){let result=null;for(const w of config.widgets){if(!configured(w))continue;const {start,end,incoming,outgoing}=windowTimes(w,duration);if(end!=null&&end<=start)continue;for(const value of [start,start+incoming,end!=null?end-outgoing:null,end])if(value!=null&&value>elapsed+1e-6)result=result==null?value-elapsed:Math.min(result,value-elapsed);}return result;}
  function transform(layer,sx=256,sy=256,shear=0,dx=0,dy=0,angle=0,output=null){
    if(sx===256&&sy===256&&shear===0&&dx===0&&dy===0&&angle===0)return layer;
    const c=surface(output?.width??layer.width,output?.height??layer.height),b=ctx(c);if(!sx||!sy)return c;
    const co=Math.floor(256*Math.cos(angle*Math.PI/180)+.5)/256,si=Math.floor(256*Math.sin(angle*Math.PI/180)+.5)/256;
    const ax=co*sx/256,bx=(co*shear-si*sy)/256,ay=si*sx/256,by=(si*shear+co*sy)/256,det=ax*by-bx*ay;
    const a=by/det,f=-bx/det,d=-ay/det,e=ax/det,cx=layer.width/2,cy=layer.height/2;
    const ox=(output?.cx??cx)+dx,oy=(output?.cy??cy)+dy,tx=cx-a*ox-f*oy+1e-7,ty=cy-d*ox-e*oy+1e-7;
    // Pillow uses a 16.16 step and a separately rounded first pixel center
    // for nearest-neighbor affine transforms. Match its rotated raster at ties.
    const fixed=v=>Math.floor(v*65536+.5);
    const axStep=fixed(a),ayStep=fixed(d),bxStep=fixed(f),byStep=fixed(e);
    const x0=fixed(tx+(a+f)*.5),y0=fixed(ty+(d+e)*.5);
    const pixels=b.createImageData(c.width,c.height),source=ctx(layer).getImageData(0,0,layer.width,layer.height).data;
    for(let y=0;y<c.height;y++)for(let x=0;x<c.width;x++){
      const xx=output?Math.floor((x0+axStep*x+bxStep*y)/65536):Math.floor(a*(x+.5)+f*(y+.5)+tx);
      const yy=output?Math.floor((y0+ayStep*x+byStep*y)/65536):Math.floor(d*(x+.5)+e*(y+.5)+ty);
      if(xx<0||xx>=layer.width||yy<0||yy>=layer.height)continue;
      const from=(yy*layer.width+xx)*4;
      pixels.data.set(source.subarray(from,from+4),(y*c.width+x)*4);
    }
    b.putImageData(pixels,0,0);return c;
  }
  function gradient(kind){
    if(gradients.has(kind))return gradients.get(kind);
    const size=kind==='dissolve'?16:64,values=new Uint8Array(size*size);
    for(let y=0;y<size;y++)for(let x=0;x<size;x++)values[y*size+x]=kind==='dissolve'?(x*73+y*151+((x^y)*19))%256:kind==='iris'?Math.min(255,Math.floor(Math.hypot((x+.5)/size-.5,(y+.5)/size-.5)*Math.SQRT2*255)):Math.floor(((Math.atan2((x+.5)/size-.5,-((y+.5)/size-.5))/(2*Math.PI)+1)%1)*255);
    const result={size,values};gradients.set(kind,result);return result;
  }
  function apply(tile,w,elapsed,duration=null){
    const [,q,kind]=timing(w,elapsed,duration);if(q>=1)return tile;
    const width=tile.width,height=tile.height;if(q<=0)return surface(width,height);
    if(kind.startsWith('slide')){const distance=Math.floor((1-q)*(['slideLeft','slideRight'].includes(kind)?width:height)+.5);return transform(tile,256,256,0,kind==='slideLeft'?-distance:kind==='slideRight'?distance:0,kind==='slideUp'?-distance:kind==='slideDown'?distance:0);}
    if(['zoom','fly','flipHorizontal','flipVertical','spin'].includes(kind)){
      const scale=Math.max(1,Math.floor(q*256+.5));if(kind==='zoom')return transform(tile,scale,scale);if(kind==='fly')return transform(tile,scale,scale,0,0,Math.floor((1-q)*height/3+.5));if(kind==='spin')return transform(tile,scale,scale,0,0,0,Math.floor((1-q)*-360+.5));
      const flip=Math.max(1,Math.floor(Math.sin(q*Math.PI/2)*256+.5)),shear=Math.floor((1-q)*48+.5);return transform(tile,kind==='flipHorizontal'?flip:256,kind==='flipVertical'?flip:256,shear);
    }
    const c=surface(width,height),b=ctx(c),pixels=ctx(tile).getImageData(0,0,width,height),n=Math.floor(q*(['wipeLeft','wipeRight'].includes(kind)?width:height)+.5),threshold=Math.floor(q*256);
    let source=null,columns=null;if(['dissolve','iris','clock'].includes(kind))source=gradient(kind);
    if(kind==='blinds'){columns=new Uint8Array(width);for(let i=0;i<8;i++){const start=Math.floor(i*width/8),stop=Math.floor((i+1)*width/8);columns.fill(1,start,start+Math.floor((stop-start)*q+.5));}}
    for(let y=0;y<height;y++)for(let x=0;x<width;x++){
      const index=(y*width+x)*4+3;if(kind==='fade'){pixels.data[index]=Math.floor(pixels.data[index]*q+.5);continue;}
      let visible=kind==='wipeLeft'?x<n:kind==='wipeRight'?x>=width-n:kind==='wipeUp'?y<n:kind==='wipeDown'?y>=height-n:kind==='blinds'?columns[x]:source.values[Math.floor((y+.5)*source.size/height)*source.size+Math.floor((x+.5)*source.size/width)]<threshold;
      if(!visible)pixels.data[index]=0;
    }
    b.putImageData(pixels,0,0);return c;
  }
  function labels(side){const place=side==='in'?'from':'to';return {none:'None · stay steady',fade:'Fade',slideLeft:'Slide '+place+' left',slideRight:'Slide '+place+' right',slideUp:'Slide '+place+' top',slideDown:'Slide '+place+' bottom',wipeLeft:'Wipe '+place+' left',wipeRight:'Wipe '+place+' right',wipeUp:'Wipe '+place+' top',wipeDown:'Wipe '+place+' bottom',zoom:'Zoom',fly:'3D fly / grow',flipHorizontal:'3D horizontal flip',flipVertical:'3D vertical flip',spin:'Spin / grow',blinds:'Blinds',dissolve:'Dissolve',iris:'Circle / iris',clock:'Clock wipe'};}
  window.TurtleEffects={configured,timing,stages,moving,nextChange,transform,apply,labels};
})();
