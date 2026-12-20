/* Geometry mirrors clock/pictures.py. The time argument is scene seconds. */
(()=>{'use strict';
 function position(w,width,height,sw,sh,at){
   const choice=w.pictureMotion||'still',gap=w.artGap||0;
   const [mode,turn]=({peek90:['peekRight',90],peek180:['peekDown',180],peek270:['peekLeft',270]})[choice]||[choice,0];
   let aw=w.artWidth||0,ah=w.artHeight||0;
   if(!aw&&!ah)[aw,ah]=w.artNative?[sw,sh]:[width,height];
   else if(!ah)ah=aw*sh/sw;
   else if(!aw)aw=ah*sw/sh;
   const left=/left/i.test(mode),up=/up/i.test(mode),horiz=left||/right/i.test(mode),vert=up||/down/i.test(mode),tiled=mode.startsWith('tile');
   let distance=Math.hypot(horiz?aw+(tiled?0:width)+gap:0,vert?ah+(tiled?0:height)+gap:0);
   let x=w.artX||0,y=w.artY||0;
   const dx=(w.artEndX||0)-x,dy=(w.artEndY||0)-y;
   if(mode==='vector')distance=Math.hypot(dx,dy);
   const seconds=distance&&w.travelTiming!=='duration'?distance/(w.travelSpeed||30):w.travelSeconds||5;
   const hold=w.startHold||0,cycle=seconds+hold+(w.endHold||0);
   let phase=Math.max(0,at);
   if(w.travelRepeat==='pingpong')phase=cycle-Math.abs(phase%(cycle*2)-cycle);
   else if(w.travelRepeat!=='once')phase%=cycle;
   let t=mode==='still'?0:Math.max(0,Math.min(1,(phase-hold)/seconds));
   if(w.travelReverse&&mode!=='still')t=1-t;
   if(w.travelEase==='smooth')t=t*t*(3-2*t);
   let scale=((w.artScale||100)*(1-t)+(w.artEndScale||100)*t)/100;
   if(['zoomIn','zoomOut'].includes(mode))scale*=.05+.95*(mode==='zoomIn'?t:1-t);
   scale=Math.min(scale,1024/aw,1024/ah,Math.sqrt(65536/(aw*ah)));
   let a=Math.max(1,Math.round(aw*scale)),b=Math.max(1,Math.round(ah*scale));
   if(a*b>65536){if(a>=b)a=Math.floor(65536/b);else b=Math.floor(65536/a);}
   let cx=w.artAlign==='left'?0:w.artAlign==='right'?width-a:Math.floor((width-a)/2);
   let cy=w.artVertical==='top'?0:w.artVertical==='bottom'?height-b:Math.floor((height-b)/2);
   const angle=turn+(w.artAngle||0)*(1-t)+(w.artEndAngle||0)*t+(mode==='rotate'?360*t:0);
   if(mode==='vector'){x+=dx*t;y+=dy*t;}
   else if(mode==='bounce'){cx=(width-a)*(1-Math.abs(2*t-1));cy=(height-b)*Math.abs(Math.sin(t*2*Math.PI));}
   else if(mode==='wiggle')x+=Math.sin(4*Math.PI*t)*width/8;
   else if(mode.startsWith('peek')){
     const f=Math.min(1,3*Math.min(t,1-t));
     const inset=turn%180?Math.max(0,Math.ceil((b-a)/2)):0;
     if(horiz)cx=cx*f+(left?width+inset:-a-inset)*(1-f);
     if(vert)cy=cy*f+(up?height:-b)*(1-f);
   }else if(tiled){
     if(horiz)cx=-(a+gap)*(left?t:1-t);
     if(vert)cy=-(b+gap)*(up?t:1-t);
   }else{
     if(horiz)cx=left?width-(width+a+gap)*t:-a+(width+a+gap)*t;
     if(vert)cy=up?height-(height+b+gap)*t:-b+(height+b+gap)*t;
   }
   return [a,b,Math.round(cx+x),Math.round(cy+y),Math.round(angle),t];
 }
 function paint(ctx,w,art,[a,b,x,y,angle,t]){
   const mode=w.pictureMotion||'still';
   ctx.save();ctx.translate(x+a/2,y+b/2);ctx.rotate(angle*Math.PI/180);ctx.translate(-a/2,-b/2);
   if(mode==='wave'){
     for(let i=0;i<a;i++)ctx.drawImage(art,i,0,1,b,i,Math.round(Math.sin(2*Math.PI*(i/a-t))*b/8),1,b);
   }else if(mode.startsWith('tile')){
     const horizontal=['tileLeft','tileRight'].includes(mode),step=(horizontal?a:b)+(w.artGap||0),start=horizontal?x:y;
     for(let z=((start%step)+step)%step-step;z<(horizontal?ctx.canvas.width:ctx.canvas.height);z+=step)ctx.drawImage(art,horizontal?z-x:0,horizontal?0:z-y);
   }else ctx.drawImage(art,0,0);
   ctx.restore();
 }
 window.TurtlePictures={position,paint};
})();
