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
  function viewport(width,height,designWidth,designHeight){
    const ratio=Math.min(width/designWidth,height/designHeight);
    const x=Math.max(1,Math.round(designWidth*ratio)),y=Math.max(1,Math.round(designHeight*ratio));
    return {x,y,min:Math.min(x,y),left:Math.floor((width-x)/2),top:Math.floor((height-y)/2)};
  }
  function scale(widgets,oldWidth,oldHeight,width,height,mode='stretch'){
    if(oldWidth===width&&oldHeight===height)return;
    // A separator next to a label can land on its last row when both coordinates round up.
    // Only correct that single row on short labels during reduction. Preserve deliberate overlaps.
    const lines=mode==='fixed'?[]:widgets.filter(w=>w.type==='line'&&w.h===1&&w.w>1&&!w.hidden&&!w.widgetAngle&&!w.layerRotate);
    const labels=[];
    for(const w of widgets){
      const next={},fit=mode==='fit',fixed=mode==='fixed';
      let saved=w.pixelOrigins||{};
      // Switching modes starts from the current visible pixels, including any margins.
      if(!!saved.fixed!==fixed||(!fit&&saved.design))saved={};
      const design=saved.design;
      const [,dw,dh]=design?.[0]===oldWidth&&design[1]>0?design:[0,oldWidth,oldHeight];
      const from=viewport(oldWidth,oldHeight,dw,dh);
      const to=fit?viewport(width,height,dw,dh):viewport(width,height,width,height);
      if(fit&&width*dh!==height*dw)next.design=[width,dw,dh];
      function value(section,field,axis,min,max,path=field,offset=null){
        const current=section[field];
        if(!Number.isFinite(current))return;
        const ref=saved[path];
        const [basis,units]=ref&&ref[0]===current?[ref[1],ref[2]]:
          [current-(offset?from[offset]:0),fixed?1:from[axis]];
        if(!basis&&min>0)return; // zero means auto-fit
        const target=fixed?1:to[axis],pad=offset?to[offset]:0;
        // A 3x5 character needs five rows. Preserve smaller intentional designs,
        // manual height edits and the original coordinates on the return trip.
        if(!fixed&&field==='fontSize'&&basis>=5&&w.h>=5&&target<units)min=5;
        const scaled=Math.max(min,Math.min(max,pad+Math.round(basis*target/units)));
        section[field]=scaled;
        if(basis*target!==(scaled-pad)*units)next[path]=[scaled,basis,units];
      }
      if(lines.length&&to.y<from.y&&!w.widgetAngle&&!w.layerRotate&&['date','weekday','weekdays','temperature','humidity','wind','text'].includes(w.type)){
        const y=saved.y?.[0]===w.y?saved.y.slice(1):[w.y-from.top,from.y];
        labels.push({w,y});
      }
      value(w,'x','x',0,width-1,'x','left');value(w,'y','y',0,height-1,'y','top');
      value(w,'w','x',1,width-w.x);value(w,'h','y',1,height-w.y);
      if(w.type==='clock'&&w.clockAmPmPosition==='free'){
        value(w,'clockAmPmX','x',0,width-1,'clockAmPmX','left');
        value(w,'clockAmPmY','y',0,height-1,'clockAmPmY','top');
      }
      if(fixed&&Object.keys(next).length)next.fixed=[1,1,1];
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
    for(const {w,y} of labels){
      if(w.h!==5||w.y<=0)continue;
      const crosses=line=>line.x<w.x+w.w&&line.x+line.w>w.x;
      if(lines.some(line=>line.y===w.y+w.h-1&&crosses(line))&&!lines.some(line=>line.y===w.y-1&&crosses(line))){
        w.y--;
        (w.pixelOrigins??={}).y=[w.y,...y];
      }
    }
  }
  window.TurtleResolution={scale};
})();
