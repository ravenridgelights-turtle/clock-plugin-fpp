/* Store only the pixels that lost precision. An explicit edit becomes the new reference. */
(() => {
  'use strict';
  const dimensions={
    partWidth:['x',1,2048],partHeight:['y',1,2048],fontSize:['y',1,2048],minFont:['y',1,512],maxFont:['y',1,2048],lineGap:['y',0,128],
    letterSpacing:['x',-8,64],wordSpacing:['x',0,128],
    textOffsetX:['x',-2048,2048],textOffsetY:['y',-2048,2048],textPadding:['min',0,256],
    outlineSize:['min',1,4],shadowX:['x',-8,8],shadowY:['y',-8,8],textDepth:['min',0,8],
    motionGap:['x',0,256],gap:['x',4,256],celebrationFontSize:['y',1,2048],
    thickness:['min',1,8],shapeThickness:['min',1,8],bulbGap:['min',0,16],bulbSize:['min',1,16],
    artWidth:['x',1,1024],artHeight:['y',1,1024],artX:['x',-2048,2048],artY:['y',-2048,2048],
    artEndX:['x',-2048,2048],artEndY:['y',-2048,2048],artGap:['x',0,1024]
  };
  function scale(widgets,oldWidth,oldHeight,width,height){
    if(oldWidth===width&&oldHeight===height)return;
    const from={x:oldWidth,y:oldHeight,min:Math.min(oldWidth,oldHeight)};
    const to={x:width,y:height,min:Math.min(width,height)};
    for(const w of widgets){
      const saved=w.pixelOrigins||{},next={};
      function value(section,field,axis,min,max,path=field){
        const current=section[field];
        if(!Number.isFinite(current))return;
        const ref=saved[path];
        const [basis,units]=ref&&ref[0]===current?[ref[1],ref[2]]:[current,from[axis]];
        if(!basis&&min>0)return; // zero means auto-fit
        const scaled=Math.max(min,Math.min(max,Math.round(basis*to[axis]/units)));
        section[field]=scaled;
        if(basis*to[axis]!==scaled*units)next[path]=[scaled,basis,units];
      }
      value(w,'x','x',0,width-1);value(w,'y','y',0,height-1);
      value(w,'w','x',1,width-w.x);value(w,'h','y',1,height-w.y);
      function styles(section,prefix=''){
        for(const [field,[axis,min,max]] of Object.entries(dimensions)){
          // Only explicit pixel dimensions scale. Speeds, time and percentages are unchanged.
          const vertical=field==='motionGap'&&/up|down/i.test(section.textMotion||'');
          value(section,field,vertical?'y':axis,min,max,prefix+field);
        }
      }
      styles(w);
      for(const name of ['textStyles','scoreboardText']){
        for(const [key,section] of Object.entries(w[name]||{}))styles(section,name+'.'+key+'.');
      }
      // Custom celebrations already have their own independent source canvas.
      if(Object.keys(next).length)w.pixelOrigins=next;else delete w.pixelOrigins;
    }
  }
  window.TurtleResolution={scale};
})();
