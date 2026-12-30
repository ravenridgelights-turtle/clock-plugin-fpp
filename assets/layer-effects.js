/* Local per-widget color/transform controls and backdrop blending. */
(()=>{'use strict';
const surface=(w,h)=>{const c=document.createElement('canvas');c.width=w;c.height=h;return c;},rgb=c=>[1,3,5].map(i=>parseInt(c.slice(i,i+2),16)),round=v=>Math.floor(v+.5);
function keyStyle(w,elapsed){
 const keys=w.layerKeys,time=Math.max(0,elapsed-(w.startDelay||0))/(w.layerSeconds||5);
 const at=100*(w.layerLoop!==false?time%1:Math.min(1,time));
 let i=1;
 while(i<keys.length-1&&at>keys[i].at)i++;
 const a=keys[i-1],b=keys[i];
 let u=(at-a.at)/(b.at-a.at);
 if(b.ease==='smooth')u=u*u*(3-2*u);
 else if(b.ease==='in')u*=u;
 else if(b.ease==='out')u=1-(1-u)**2;
 else if(b.ease==='hold')u=u>=1?1:0;
 const lerp=key=>a[key]+(b[key]-a[key])*u;
 let tint=null;
 if(a.tint!=='#ffffff'||b.tint!=='#ffffff'){
  const end=rgb(b.tint);
  tint=rgb(a.tint).map((v,index)=>round(v+(end[index]-v)*u));
 }
 return {...w,layerAnimate:false,layerX:lerp('x'),layerY:lerp('y'),layerScale:lerp('scale'),
         layerRotate:lerp('rotate'),layerOpacity:(w.layerOpacity??100)*lerp('opacity')/100,_keyTint:tint};
}
function apply(c,w,elapsed){
 if(w.layerAnimate&&w.layerKeys?.length)w=keyStyle(w,elapsed);
 const color=w._keyTint||w.layerHue||w.layerSaturation!==undefined&&w.layerSaturation!==100||w.layerBrightness!==undefined&&w.layerBrightness!==100||w.layerContrast||w.chromaKey||(w.layerOpacity??100)!==100||(w.paletteMode&&w.paletteMode!=='original'&&w.colorPalette?.length);
 if(color){const b=c.getContext('2d'),data=b.getImageData(0,0,c.width,c.height),p=data.data,key=rgb(w.chromaColor||'#000000'),palette=(w.colorPalette||[]).map(rgb),co=Math.cos((w.layerHue||0)*Math.PI/180),si=Math.sin((w.layerHue||0)*Math.PI/180),grey=[.299,.587,.114],sat=(w.layerSaturation??100)/100,br=(w.layerBrightness??100)/100,ct=(w.layerContrast||0)/100+1,rows=[[.299+.701*co+.168*si,.587-.587*co+.330*si,.114-.114*co-.497*si],[.299-.299*co-.328*si,.587+.413*co+.035*si,.114-.114*co+.292*si],[.299-.300*co+1.250*si,.587-.588*co-1.050*si,.114+.886*co-.203*si]],matrix=rows.map(row=>row.map((v,i)=>(grey[i]*(1-sat)+v*sat)*br*ct));
 const shade=t=>{const at=Math.max(0,Math.min(1,t))*(palette.length-1),i=Math.min(palette.length-1,Math.floor(at)),j=Math.min(palette.length-1,i+1);return palette[i].map((v,k)=>round(v+(palette[j][k]-v)*(at-i)));};
 for(let i=0;i<p.length;i+=4){let v=[p[i],p[i+1],p[i+2]];if(w.chromaKey&&Math.max(...v.map((n,k)=>Math.abs(n-key[k])))<=(w.chromaTolerance||0))p[i+3]=0;
 if(palette.length&&w.paletteMode&&w.paletteMode!=='original'){const l=round(v[0]*.299+v[1]*.587+v[2]*.114);if(w.paletteMode==='tint')v=v.map((n,k)=>Math.floor(n*palette[0][k]/255));else if(w.paletteMode==='horizontal')v=shade((i/4%c.width)/Math.max(1,c.width-1)).map(n=>Math.floor(n*l/255));else v=shade(l/255);}
 if(w.layerHue||sat!==1||br!==1||ct!==1)v=matrix.map(row=>Math.max(0,Math.min(255,round(row.reduce((sum,a,k)=>sum+a*v[k],128*(1-ct))))));
 if(w._keyTint)for(let channel=0;channel<3;channel++)v[channel]=Math.floor(v[channel]*w._keyTint[channel]/255);
 p[i]=v[0];p[i+1]=v[1];p[i+2]=v[2];p[i+3]=round(p[i+3]*(w.layerOpacity??100)/100);}
 b.putImageData(data,0,0);}
 let t=Math.min(1,Math.max(0,elapsed)/(w.layerSeconds||5));if(w.layerLoop!==false)t=(Math.max(0,elapsed)/(w.layerSeconds||5))%1;if(!w.layerAnimate)t=0;
 const lerp=(a,end,fallback)=>(w[a]??fallback)+((w[end]??w[a]??fallback)-(w[a]??fallback))*t,scale=round(lerp('layerScale','layerScaleEnd',100)*2.56),angle=round(lerp('layerRotate','layerRotateEnd',0)),dx=round(lerp('layerX','layerXEnd',0)*c.width/100),dy=round(lerp('layerY','layerYEnd',0)*c.height/100);
 return scale!==256||angle%360||dx||dy||w.layerFlipX||w.layerFlipY?TurtleEffects.transform(c,w.layerFlipX?-scale:scale,w.layerFlipY?-scale:scale,0,dx,dy,angle):c;
}
function place(context,c,w){
 let {x,y}=w;
 const angle=((w.widgetAngle||0)%360+360)%360;
 if(angle){
  const radians=angle*Math.PI/180;
  const co=Math.abs(round(256*Math.cos(radians))/256),si=Math.abs(round(256*Math.sin(radians))/256);
  const cx=x+c.width/2,cy=y+c.height/2,rx=(co*c.width+si*c.height)/2,ry=(si*c.width+co*c.height)/2;
  x=Math.max(0,Math.floor(cx-rx));y=Math.max(0,Math.floor(cy-ry));
  const width=Math.min(context.canvas.width,Math.ceil(cx+rx))-x,height=Math.min(context.canvas.height,Math.ceil(cy+ry))-y;
  if(width<=0||height<=0)return;
  c=TurtleEffects.transform(c,256,256,0,0,0,angle,{width,height,cx:cx-x,cy:cy-y});
 }
 blend(context,c,x,y,w.blendMode||'normal');
}
function blend(context,c,x,y,mode='normal'){context.save();context.globalCompositeOperation={normal:'source-over',add:'lighter',screen:'screen',multiply:'multiply',difference:'difference',lighten:'lighten',darken:'darken',overlay:'overlay'}[mode]||'source-over';context.drawImage(c,x,y);context.restore();}
function points(kind,width,height){
 if(kind==='square')return [[0,0],[width,0],[width,height],[0,height]];if(kind==='triangle')return [[width/2,0],[width,height],[0,height]];if(kind==='diamond')return [[width/2,0],[width,height/2],[width/2,height],[0,height/2]];if(kind==='tree')return [[width/2,0],[width*.9,height*.72],[width*.6,height*.72],[width*.6,height],[width*.4,height],[width*.4,height*.72],[width*.1,height*.72]];
 const n=kind==='star'?10:kind==='snowflake'?24:kind==='hexagon'?6:64;return Array.from({length:n},(_,i)=>{const a=i*Math.PI*2/n;if(kind==='heart')return [width*(.5+Math.sin(a)**3*.48),height*(.48-(13*Math.cos(a)-5*Math.cos(2*a)-2*Math.cos(3*a)-Math.cos(4*a))/34)];const radius=['star','snowflake'].includes(kind)&&i%2?.45:1;return [width/2+Math.sin(a)*width/2*radius,height/2-Math.cos(a)*height/2*radius];});
}
function shape(c,w){const b=c.getContext('2d'),pts=points(w.shape||'star',c.width,c.height);b.fillStyle=w.color;
 if(w.shapeFilled!==false){for(let y=0;y<c.height;y++){const crossings=[];pts.forEach(([ax,ay],i)=>{const [bx,by]=pts[(i+1)%pts.length];if(ay<=y+.5&&y+.5<by||by<=y+.5&&y+.5<ay)crossings.push(ax+(y+.5-ay)*(bx-ax)/(by-ay));});crossings.sort((a,b)=>a-b);for(let i=0;i+1<crossings.length;i+=2){const left=Math.max(0,Math.ceil(crossings[i]-.5)),right=Math.min(c.width-1,Math.ceil(crossings[i+1]-.5)-1);if(left<=right)b.fillRect(left,y,right-left+1,1);}}}
 else{b.strokeStyle=w.color;b.lineWidth=w.shapeThickness||1;b.beginPath();pts.forEach(([x,y],i)=>i?b.lineTo(Math.max(0,Math.min(c.width-1,round(x)))+.5,Math.max(0,Math.min(c.height-1,round(y)))+.5):b.moveTo(Math.max(0,Math.min(c.width-1,round(x)))+.5,Math.max(0,Math.min(c.height-1,round(y)))+.5));b.closePath();b.stroke();}
}
window.TurtleLayers={apply,blend,place,shape,keyStyle};})();
