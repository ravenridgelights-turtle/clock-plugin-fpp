/* ShellGlow browser preview. Capped browser-only animation; no frame uploads, video or WebGL. */
(() => {
  'use strict';
  const API='plugin.php?plugin=clock-plugin-fpp&nopage=1&v='+encodeURIComponent(document.getElementById('turtle-clock')?.dataset.version||'1.7.1')+'&';
  const digits=Object.fromEntries(['abcdef','bc','abdeg','abcdg','bcfg','acdfg','acdefg','abc','abcdefg','abcdfg'].map((v,i)=>[String(i),v]));
  const surface=(w,h)=>{const c=document.createElement('canvas');c.width=Math.max(1,w);c.height=Math.max(1,h);return c;};
  const ctx=c=>{const x=c.getContext('2d');x.imageSmoothingEnabled=false;return x;};
  const pad=n=>String(n).padStart(2,'0');
  let glyphs,rules,emojiMeta,emojiTrie={};
  const emojiDefs=new Map(),emojiSheets=new Map(),emojiLoads=new Map(),emojiTokenCache=new Map(),emojiRunCache=new Map();
  let ready;
  const fontLoads=new Map(),imageLoads=new Map(),images=new Map(),imageInfo=new Map(),imageRasters=new Map(),stripCache=new Map(),layoutCache=new Map(),outlineCache=new Map();
  const imageURL=id=>API+'page=image.php&image='+encodeURIComponent(id);
  async function loadImages(config,entries=null){
    if(entries){const ids=new Set(entries.map(im=>im.id));for(const id of imageInfo.keys())if(!ids.has(id)){images.delete(id);imageLoads.delete(id);imageInfo.delete(id);}for(const im of entries)imageInfo.set(im.id,im);}
    const ids=[config.backgroundImage,...config.widgets.flatMap(w=>[w.image,w.fallbackImage,...(w.celebrationCustom?.widgets||[]).flatMap(a=>[a.image,a.fallbackImage])])].filter(Boolean);
    const wanted=new Set(ids);
    // Keep active assets and a bounded set of recent ones. Do not let resolved
    // jobs pin every image viewed since opening the editor.
    for(const id of imageLoads.keys())if(!wanted.has(id))imageLoads.delete(id);
    for(const id of images.keys())if(!wanted.has(id)&&images.size>16)images.delete(id);
    await Promise.all([...wanted].map(id=>{
      if(images.has(id))return;
      if(!imageLoads.has(id)){
        const job=new Promise((resolve,reject)=>{
          const im=new Image();
          im.onload=()=>{if(imageLoads.get(id)===job)images.set(id,im);resolve();};
          im.onerror=()=>reject(new Error('Could not load an uploaded image.'));
          im.src=imageURL(id);
        }).finally(()=>{if(imageLoads.get(id)===job)imageLoads.delete(id);});
        imageLoads.set(id,job);
      }
      return imageLoads.get(id);
    }));
  }
  function imageFrame(id,elapsed,fps,loop=true){
    const anim=imageInfo.get(id)?.animation;if(!anim)return 0;
    const durations=anim.durations.map(d=>Math.max(1000/fps,d)),total=durations.reduce((n,d)=>n+d,0);let at=Math.max(0,elapsed)*1000+1e-6;at=loop?at%total:Math.min(total-.01,at);
    for(let i=0;i<durations.length;i++){if(at<durations[i])return i;at-=durations[i];}return durations.length-1;
  }
  function isMoving(config,entries=null){
    const flags={ampm:'clockShowAmPm',date:'clockShowDate',weather:'clockShowWeather'};
    const moving=id=>!!(entries?entries.find(im=>im.id===id):imageInfo.get(id))?.animation;
    return window.TurtleCelebrations?.active()||moving(config.backgroundImage)||config.widgets.some(w=>!w.hidden&&(
      [w.textStyles,w.scoreboardText].some(group=>Object.entries(group||{}).some(([key,part])=>part.visible!==false&&part.textMotion&&part.textMotion!=='none'&&(w.type!=='clock'||!flags[key]||w[flags[key]])))||
      w.layerAnimate||window.TurtleEffects.configured(w)||w.type==='image'&&(w.pictureMotion&&w.pictureMotion!=='still'||moving(w.image))||
      w.textMotion&&w.textMotion!=='none'&&!['image','line','rectangle','marquee','icon'].includes(w.type)&&!(w.type==='clock'&&w.style==='analog')||
      ['ticker','video'].includes(w.type)||w.type==='marquee'&&w.marqueeStyle!=='solid'));
  }
  const preparedFrames=new Map();
  function preparedFrame(key,im,x,y,width,height,trim,cutoff){
    if(preparedFrames.has(key))return preparedFrames.get(key);
    const source=surface(width,height),b=ctx(source);
    b.drawImage(im,x,y,width,height,0,0,width,height);
    const pixels=b.getImageData(0,0,width,height),p=pixels.data;
    let left=width,top=height,right=0,bottom=0;
    for(let i=0;i<p.length;i+=4){
      if(Math.max(p[i],p[i+1],p[i+2])<=cutoff)p[i+3]=0;
      if(!trim||!p[i+3])continue;
      const col=(i/4)%width,row=Math.floor(i/4/width);
      left=Math.min(left,col);top=Math.min(top,row);
      right=Math.max(right,col+1);bottom=Math.max(bottom,row+1);
    }
    if(cutoff>=0)b.putImageData(pixels,0,0);
    const bounds=right>left?[source,left,top,right-left,bottom-top]:[source,0,0,width,height];
    return memo(preparedFrames,key,bounds,4);
  }
  function image(c,id,fit,opacity=100,elapsed=0,fps=2,crop={}){
    const im=images.get(id);if(!im)return;
    const anim=imageInfo.get(id)?.animation,index=imageFrame(id,elapsed*(crop.gifSpeed||100)/100,fps,crop.gifLoop!==false),sw=anim?.width||im.width,sh=anim?.height||im.height,sx=anim?(index%anim.columns)*sw:0,sy=anim?Math.floor(index/anim.columns)*sh:0;
    const b=ctx(c);b.save();b.globalAlpha=opacity/100;
    const left=Math.floor(sw*(crop.cropLeft||0)/100),top=Math.floor(sh*(crop.cropTop||0)/100),right=Math.floor(sw*(crop.cropRight||0)/100),bottom=Math.floor(sh*(crop.cropBottom||0)/100);
    let width=Math.max(1,sw-left-right),height=Math.max(1,sh-top-bottom),source=im,x=sx+left,y=sy+top;
    const key=id+JSON.stringify([left,top,right,bottom,!!crop.trimTransparent,crop.transparentBlack?crop.blackThreshold||0:-1]);
    if(crop.trimTransparent||crop.transparentBlack){
      [source,x,y,width,height]=preparedFrame(key+':'+index,im,x,y,width,height,crop.trimTransparent,crop.transparentBlack?crop.blackThreshold||0:-1);
    }
    const custom=crop.pictureMotion&&crop.pictureMotion!=='still'||crop.artWidth||crop.artHeight||crop.artNative||crop.artX||crop.artY||crop.artAngle||(crop.artScale||100)!==100||(crop.gifSpeed||100)!==100||crop.gifLoop===false||(crop.artAlign||'center')!=='center'||(crop.artVertical||'middle')!=='middle';
    const geometry=custom?TurtlePictures.position(crop,c.width,c.height,width,height,elapsed):[c.width,c.height];
    const art=imageRaster(key,index,source,x,y,width,height,geometry[0],geometry[1],fit);
    if(custom)TurtlePictures.paint(b,crop,art,geometry);else b.drawImage(art,0,0);
    b.restore();
  }
  function imageWeights(source,count,virtual,offset){
    const scale=source/virtual,out=[];
    for(let x=0;x<count;x++){
      const center=(offset+x+.5)*scale;
      if(virtual>=source){out.push([[Math.min(source-1,Math.floor(center+rules.epsilon)),4194304]]);continue;}
      const start=Math.max(0,Math.floor(center-scale+.5)),end=Math.min(source,Math.floor(center+scale+.5)),weights=[];let sum=0;
      for(let i=start;i<end;i++){const weight=Math.max(0,1-Math.abs((i-center+.5)/scale));weights.push([i,weight]);sum+=weight;}
      out.push(weights.map(([i,w])=>[i,Math.floor(w/sum*4194304+.5)]));
    }return out;
  }
  function imageBox(sw,sh,width,height,fit){
    let dw=width,dh=height;
    if(fit!=='stretch'){
      const scale=(fit==='cover'?Math.max:Math.min)(width/sw,height/sh);
      dw=Math.max(1,Math.floor(sw*scale+.5));dh=Math.max(1,Math.floor(sh*scale+.5));
    }
    return [dw,dh,Math.floor((width-dw)/2),Math.floor((height-dh)/2),Math.min(width,dw),Math.min(height,dh)];
  }
  function imageRaster(id,index,im,sx,sy,sw,sh,width,height,fit){
    const key=JSON.stringify([id,index,width,height,fit]);if(imageRasters.has(key))return imageRasters.get(key);
    const [dw,dh,dx,dy,ow,oh]=imageBox(sw,sh,width,height,fit),source=surface(sw,sh);ctx(source).drawImage(im,sx,sy,sw,sh,0,0,sw,sh);
    if(ow===sw&&oh===sh&&dx>=0&&dy>=0){const result=surface(width,height);ctx(result).drawImage(source,dx,dy);return memo(imageRasters,key,result,16);}
    const pixels=ctx(source).getImageData(0,0,sw,sh).data,wx=imageWeights(sw,ow,dw,Math.max(0,-dx)),wy=imageWeights(sh,oh,dh,Math.max(0,-dy));
    const horizontal=new Uint8Array(ow*sh*4),result=surface(width,height),b=ctx(result),target=b.createImageData(ow,oh);
    for(let i=0;i<pixels.length;i+=4)for(let k=0;k<3;k++)pixels[i+k]=Math.floor((pixels[i+k]*pixels[i+3]+127)/255);
    for(let y=0;y<sh;y++)for(let x=0;x<ow;x++)for(let k=0;k<4;k++){let sum=2097152;for(const [i,w] of wx[x])sum+=pixels[(y*sw+i)*4+k]*w;horizontal[(y*ow+x)*4+k]=Math.max(0,Math.min(255,Math.floor(sum/4194304)));}
    for(let y=0;y<oh;y++)for(let x=0;x<ow;x++)for(let k=0;k<4;k++){let sum=2097152;for(const [i,w] of wy[y])sum+=horizontal[(i*ow+x)*4+k]*w;target.data[(y*ow+x)*4+k]=Math.max(0,Math.min(255,Math.floor(sum/4194304)));}
    for(let i=0;i<target.data.length;i+=4)for(let k=0;k<3;k++)target.data[i+k]=target.data[i+3]?Math.min(255,Math.floor(target.data[i+k]*255/target.data[i+3])):0;
    b.putImageData(target,Math.max(0,dx),Math.max(0,dy));return memo(imageRasters,key,result,16);
  }
  const weakHeights=new Map(),coverage=new Map(),revisions=new Map(),substitutions=new Set();
  function fontVersions(catalog){
    for(const family of catalog)for(const [name,rev] of Object.entries(family.revisions||{}))revisions.set(name,rev);
  }
  function decodeCoverage(value){
    if(!value||value.length>3500||!/^[0-9a-f.]+$/.test(value))return [];
    let n=0;
    const points=value.split('.').map(s=>n+=parseInt(s,16));
    return n<=0x110000&&points.length%2===0?points:[];
  }
  function covers(points,ch){
    if(!points?.length)return true;
    const code=ch.codePointAt(0);
    let lo=0,hi=points.length;
    while(lo<hi){
      const i=(lo+hi)>>1;
      if(points[i]<=code)lo=i+1;else hi=i;
    }
    return lo%2===1;
  }
  function safeText(t,font){
    if(!/[^\x20-\x7e]/.test(t))return [t,font];
    const name=outlineName(font),fallback=coverage.get('sans');
    let chosen=coverage.get(name);
    if(!chosen?.length)return [t,font];
    const chars=Array.from(t);
    if(chars.every(ch=>covers(chosen,ch)))return [t,font];
    if(name!=='sans'&&fallback?.length&&chars.every(ch=>covers(fallback,ch)||!covers(chosen,ch))&&
       chars.some(ch=>covers(fallback,ch)&&!covers(chosen,ch))){
      chosen=fallback;font=font.replace(name,'sans');substitutions.add('DejaVu Sans');
    }
    return [chars.map(ch=>{
      if(covers(chosen,ch))return ch;
      if(/\s/u.test(ch))return ' ';
      substitutions.add('a question mark');return '?';
    }).join(''),font];
  }
  async function loadFace(name){
    const r=await fetch(API+'page=font.php&font='+encodeURIComponent(name)+'&rev='+encodeURIComponent(revisions.get(name)||''));
    if(!r.ok)throw new Error('Font unavailable');
    const font=new FontFace('TC-'+name,await r.arrayBuffer());
    await font.load();
    document.fonts.add(font);coverage.set(name,decodeCoverage(r.headers.get('X-Turtle-Glyphs')));
    // Follow the player's own raster probe when choosing a tiny fallback grid.
    const grid=r.headers.get('X-Turtle-Small-Grid')||';';
    if(/^[0-9,]{0,48};[0-9,]{0,48}$/.test(grid)){
      grid.split(';').forEach((list,i)=>weakHeights.set(i?name:name+'Crisp',new Set(list.split(',').filter(Boolean).map(Number))));
    }
    stripCache.clear();layoutCache.clear();outlineCache.clear();spacedRows.clear();unitTiles.clear();richLayouts.clear();
  }
  async function loadFonts(config){
    const names=new Set(config.widgets.flatMap(w=>[w.font,w.countdownLabelFont,w.celebrationFont,
      ...(w.celebrationCustom?.widgets||[]).map(a=>a.font),...Object.values(w.scoreboardText||{}).map(style=>style.font),
      ...Object.values(w.textStyles||{}).map(style=>style.font)]).filter(n=>isOutline(n||'')).map(outlineName));
    if(names.size)names.add('sans');
    await Promise.all([...names].map(name=>{
      if(!fontLoads.has(name))fontLoads.set(name,loadFace(name).catch(error=>{fontLoads.delete(name);throw error;}));
      return fontLoads.get(name);
    }));
  }
  async function load(){
    if(ready)return ready;
    ready=(async()=>{
      const results=await Promise.all([fetch(API+'file=assets/glyphs.json'),fetch(API+'file=assets/emoji/index.json'),fetch(API+'file=assets/layout.json')]);
      if(results.some(r=>!r.ok))throw new Error('Could not load bundled fonts and emoji.');
      [glyphs,emojiMeta,rules]=await Promise.all(results.map(r=>r.json()));
      for(const [key,value] of Object.entries(emojiMeta.glyphs)){const token=key.split('-').map(hex=>String.fromCodePoint(parseInt(hex,16))).join('');emojiDefs.set(token,value);let node=emojiTrie;for(const ch of token)node=node[ch]||(node[ch]={});node['']=token;}
    })();return ready;
  }
  function normalizeEmoji(t){return t.replace(/[\ufe0e\ufe0f]/g,'');}
  function memo(map,key,value,limit=64){if(map.size>=limit)map.delete(map.keys().next().value);map.set(key,value);return value;}
  function emojiTokens(t){
    if(emojiTokenCache.has(t))return emojiTokenCache.get(t);
    const chars=Array.from(normalizeEmoji(t)).slice(0,6000),result=[];let i=0;
    while(i<chars.length){let node=emojiTrie,end=i,match=null;
      while(end<chars.length&&node[chars[end]]){node=node[chars[end++]];if(node[''])match=[node[''],end];}
      if(match){result.push(match[0]);i=match[1];}
      else{const ch=chars[i++],cp=ch.codePointAt(0);if(ch!=='\u200d'&&!(cp>=0xe0020&&cp<=0xe007f))result.push(ch);}
    }
    return memo(emojiTokenCache,t,result);
  }
  function emojiRuns(t){
    if(emojiRunCache.has(t))return emojiRunCache.get(t);
    const result=[];let plain='';
    for(const token of emojiTokens(t)){if(emojiDefs.has(token)){if(plain){result.push([plain,false]);plain='';}result.push([token,true]);}else plain+=token;}
    if(plain)result.push([plain,false]);return memo(emojiRunCache,t,result);
  }
  function hasEmoji(t){return !!emojiMeta&&emojiRuns(t).some(run=>run[1]);}
  function emojiFields(w,birthdays=[]){
    return [w.weekdayNames,w.weekdayShortNames,w.monthNames,w.monthShortNames,w.weatherFallback,w.locationLabel,w.temperatureUnit,w.windUnit,w.humidityUnit,w.birthdayFormat,w.singleDay,w.manyDays,w.singleCaption,w.manyCaption,w.hmsCaption,w.fullCaption,w.compactCaption,w.missingTarget,w.missingCaption,w.daySuffix,w.hourSuffix,w.dateSeparator,w.timeSeparator,w.clockDateFormat,w.text,w.label,w.station,w.band,w.doneText,w.countdownIcon,w.countdownTitle,w.textTemplate,w.birthdayGreeting,w.birthdayEmpty,w.scoreboardVs,w.scoreboardSeparator,w.scoreboardTeamLabel,w.scoreboardWaitingTitle,w.scoreboardWaitingText,w.scoreboardOfflineText,w.scoreboardMessage,w.scoreboardVenueFormat,w.scoreboardWeatherFormat,w.missingInfo,w.fallbackText,w.scoreboardProfile?.name,w.scoreboardProfile?.abbreviation,
      ...(w.type==='birthday'?birthdays.filter(b=>!w.birthdayPerson||w.birthdayPerson===b.id).map(b=>b.name):[]),...Object.values(w.celebrationLabels||{}),...[...Object.values(w.textStyles||{}),...Object.values(w.scoreboardText||{})].map(a=>a.text),...(w.celebrationCustom?.widgets||[]).flatMap(child=>emojiFields(child,birthdays))];
  }
  async function loadEmoji(config,timestamp=Date.now(),timezone='UTC'){
    await load();const sheets=new Set();
    for(const w of config.widgets)for(const value of emojiFields(w,config.birthdays||[]))for(const token of emojiTokens(value||'')){const def=emojiDefs.get(token);if(def)sheets.add(def[0]);}
    for(const w of config.widgets)if(w.type==='countdown'&&w.countdownStyle!=='plain')for(const token of emojiTokens(countdownIcon(w,parts(timestamp,timezone)))){const def=emojiDefs.get(token);if(def)sheets.add(def[0]);}
    await Promise.all([...sheets].map(index=>{if(!emojiLoads.has(index))emojiLoads.set(index,new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>{emojiSheets.set(index,im);stripCache.clear();layoutCache.clear();resolve();};im.onerror=()=>reject(new Error('Could not load bundled emoji artwork. Refresh the page after updating.'));im.src=API+'file=assets/emoji/'+emojiMeta.sheets[index].file;}));return emojiLoads.get(index);}));
  }
  function emojiSprite(token,height){
    const [sheet,position]=emojiDefs.get(token),source=emojiSheets.get(sheet),size=emojiMeta.cell,base=surface(size,size);
    if(source)ctx(base).drawImage(source,(position%emojiMeta.columns)*size,Math.floor(position/emojiMeta.columns)*size,size,size,0,0,size,size);
    return height<size?reduceInk(base,height,height,height,0):nearest(base,height,height);
  }
  const outlineName=font=>font.replace(/^@/,'').replace(/Crisp$/,'');
  const isOutline=font=>/^os_[a-f0-9]{12}$/.test(outlineName(font))||['sans','mono','serif','sansBold','sansItalic','sansBoldItalic','monoBold','monoItalic','monoBoldItalic','serifBold','serifItalic','serifBoldItalic'].includes(outlineName(font));
  const textFont=w=>(w.textMetrics==='natural'?'@':'')+(isOutline(w.font||'pixel')&&w.fontRendering!=='smooth'?outlineName(w.font)+'Crisp':w.font||'pixel');
  function textHeight(w,available,limit=2048){const font=w.font||'pixel',mode=w.textSizing||'fit';let wanted;if(mode==='native')wanted=['seven','sevenSolid'].includes(font)?18:font==='dots'?21:isOutline(font)?w.fontSize||12:glyphs.metrics?.[font]?.cap||glyphs.metrics?.[font]?.h||7;else wanted=w.fontSize||available;if(mode==='fit')wanted=Math.max(w.minFont||1,Math.min(available,wanted,w.maxFont||limit));return snapHeight(w,Math.max(1,Math.min(limit,wanted)));}
  function bitmapLetters(t,font){
    if(!/[^\x00-\x7f]/.test(t))return t;
    const punctuation={'’':"'",'‘':"'",'“':'"','”':'"','–':'-','—':'-','−':'-',' ':' ','…':'...'};
    const glyphSet=glyphs[font]||glyphs.pixel;
    return Array.from(t.normalize('NFC'),ch=>punctuation[ch]??(glyphSet[ch]?ch:ch.normalize('NFD').replace(/\p{M}/gu,''))).join('');
  }
  function fontForHeight(font,height){
    if(font.startsWith('@')){
      const face=fontForHeight(font.slice(1),height);
      if(weakHeights.get(face)?.has(height))return height>=rules.pixelMinimum?'@pixel':'@compact';
      return '@'+face;
    }
    const small=height>=rules.pixelMinimum?'pixel':'compact';
    if(['seven','sevenSolid','miniSeven'].includes(font)&&height<rules.segments.minimum)return height>=rules.segments.mini?'miniSeven':small;
    if(font==='dots'&&height<rules.dotMinimum)return small;
    if(font.endsWith('Crisp')&&height<rules.crispMinimum)return small;
    if(isOutline(font))return font;
    const m=glyphs.metrics?.[font]||{},cap=m.cap||m.h||7;if(height>=cap||['sans','mono','serif','seven','sevenSolid','dots'].includes(font))return font;
    const choices=rules.grid[m.family||'block']||rules.grid.regular;
    const capOf=k=>glyphs.metrics[k].cap||glyphs.metrics[k].h;
    return choices.reduce((best,key)=>capOf(key)<=height&&capOf(key)>capOf(best)?key:best,'compact');
  }
  function bitmapMetrics(font,t=''){
    if(font.startsWith('@')){font=font.slice(1);t=rules.baseline;}
    const seven=['seven','sevenSolid'].includes(font),m=glyphs.metrics?.[font]||{};
    return {seven,gh:seven?rules.segmentHeight:font==='dots'?rules.dotHeight:Math.max(m.cap||m.h||7,...Array.from(t,ch=>m.bottoms?.[ch]||0)),mag:font==='dots'?3:1};
  }
  function outlineMetrics(t,font,height){
    if(font.startsWith('@')){
      const key=font+'-'+height;if(outlineCache.has(key))return outlineCache.get(key);
      const b=ctx(surface(1,1));let size=height,m,span;
      for(let i=0;i<3;i++){
        b.font=size+'px "TC-'+outlineName(font)+'"';m=b.measureText('HÅÉÁgjpqy_f|0');
        span=Math.max(1,Math.ceil(m.actualBoundingBoxAscent)+Math.ceil(m.actualBoundingBoxDescent));
        if(span<=height)break;
        size=Math.max(1,Math.min(size-1,Math.floor(size*height/span)));
      }
      return memo(outlineCache,key,{font:b.font,natural:true,top:Math.floor((height-span)/2)+Math.ceil(m.actualBoundingBoxAscent),height},64);
    }
    const key=JSON.stringify([t,font,height]);if(outlineCache.has(key))return outlineCache.get(key);
    const b=ctx(surface(1,1)),plain=emojiMeta?emojiRuns(t).filter(r=>!r[1]).map(r=>r[0]).join(''):t,sample=plain.trim()?plain:'H';let size=Math.max(1,height),m;
    const measure=()=>{b.font=size+'px "TC-'+outlineName(font)+'"';m=b.measureText(sample);return Math.max(1,Math.ceil(m.actualBoundingBoxAscent)+Math.ceil(m.actualBoundingBoxDescent));};
    for(let i=0;i<3;i++){const actual=measure(),wanted=Math.max(1,Math.min(2048,height*3,Math.round(size*height/actual)));if(wanted===size)break;size=wanted;}
    const actual=measure();return memo(outlineCache,key,{font:b.font,top:Math.ceil(m.actualBoundingBoxAscent),height:actual},64);
  }
  function outlinePart(t,metrics,b=ctx(surface(1,1))){
    b.font=metrics.font;
    let m=b.measureText(t);
    if(metrics.natural)for(let i=0;i<3;i++){
      const span=Math.ceil(m.actualBoundingBoxAscent)+Math.ceil(m.actualBoundingBoxDescent),size=parseInt(b.font,10);
      if(span<=metrics.height||!(size>1))break;
      b.font=b.font.replace(/^\d+px/,Math.max(1,Math.min(size-1,Math.floor(size*metrics.height/span)))+'px');
      m=b.measureText(t);
    }
    const left=-Math.max(0,Math.ceil(m.actualBoundingBoxLeft));
    return {font:b.font,left,width:Math.max(1,Math.ceil(Math.max(m.width,m.actualBoundingBoxRight))-left),advance:m.width};
  }
  function plainMeasure(t,font,height,reference=''){
    t=t.normalize('NFC');
    font=fontForHeight(font,height);
    if(isOutline(font)){
      if(reference===t)reference='';
      [t,font]=safeText(t,font);
      const metrics=outlineMetrics(reference||t,font,height),part=outlinePart(t,metrics);return [Math.max(1,Math.floor(part.width*height/metrics.height)),height];
    }
    const {units,gh}=bitmapWidth(t,font,reference);
    return [Math.max(1,Math.floor(units*height/gh)),height];
  }
  function bitmapWidth(t,font,reference){
    const {seven,gh,mag}=bitmapMetrics(font,reference||t);font=font.replace(/^@/,'');t=bitmapLetters(t,font);if(!seven&&(!glyphs[font]||['pixel','compact'].includes(font)||glyphs.metrics?.[font]?.uppercase))t=t.toUpperCase();
    const set=glyphs[font]||glyphs.pixel,chars=Array.from(t),widths=chars.map(ch=>seven?(':.'.includes(ch)?4:ch===' '?6:10):(set[ch]||set['?'])[0].length);
    return {units:(widths.reduce((a,b)=>a+b,0)+Math.max(0,chars.length-1))*mag,gh,mag};
  }
  function mixedSpacing(font,height){font=fontForHeight(font,height);if(isOutline(font))return 0;const {gh,mag}=bitmapMetrics(font);return Math.max(1,Math.floor(mag*height/gh));}
  function mixedMeasure(t,font,height){const runs=emojiRuns(t);return Math.max(1,runs.reduce((sum,[part,em])=>sum+(em?height:plainMeasure(part,font,height,t)[0]),0)+Math.max(0,runs.length-1)*mixedSpacing(font,height));}
  function mixedImage(t,w,height,maxWidth){
    const units=emojiTokens(t).slice(0,1800);let lo=1,hi=units.length;
    while(lo<hi){const mid=Math.floor((lo+hi+1)/2);if(mixedMeasure(units.slice(0,mid).join(''),w.font,height)<=maxWidth)lo=mid;else hi=mid-1;}
    t=units.slice(0,lo).join('');const c=surface(Math.min(maxWidth,mixedMeasure(t,w.font,height)),height),d=ctx(c),gap=mixedSpacing(w.font,height);let x=0;
    for(const [part,em] of emojiRuns(t)){const tile=em?emojiSprite(part,height):tickerStrip(part,{...w,fontSize:0},height,Math.min(16384,Math.floor(262144/height)),t);d.drawImage(tile,x,Math.floor((height-tile.height)/2));x+=(em?height:plainMeasure(part,w.font,height,t)[0])+gap;}return c;
  }
  function paintMixed(c,t,w){
    let height=textHeight(w,c.height,512);
    w={...w,font:textFont(w)};
    const reference=sizeReference(t,w);
    while(height>1&&(w.textSizing||'fit')==='fit'){
      let width=mixedMeasure(t,w.font,height);
      if(reference!==t)width=Math.max(width,mixedMeasure(reference,w.font,height));
      if(width<=c.width)break;
      height=Math.max(1,Math.min(height-1,Math.floor(height*c.width/width)));
    }
    if(w._metrics)w._metrics.height=height;
    let base=mixedImage(t,w,height,Math.min(16384,Math.floor(262144/height)));
    if(base.width>c.width&&(w.textSizing||'fit')==='fit')base=nearest(base,c.width,Math.max(1,Math.floor(base.height*c.width/base.width)));
    const x=w.align==='left'?0:w.align==='right'?c.width-base.width:Math.floor((c.width-base.width)/2);ctx(c).drawImage(base,x,Math.floor((c.height-base.height)/2));
  }
  function parts(timestamp,tz){
    const f=new Intl.DateTimeFormat('en-US',{timeZone:tz,year:'numeric',month:'2-digit',day:'2-digit',weekday:'long',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'});
    const p=Object.fromEntries(f.formatToParts(new Date(timestamp)).map(a=>[a.type,a.value]));
    for(const k of ['year','month','day','hour','minute','second'])p[k]=Number(p[k]);return p;
  }
  function targetMillis(value,tz){
    if(!value)return NaN;
    if(/Z$|[+-]\d\d:\d\d$/.test(value))return Date.parse(value);
    const m=value.match(/^(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d)(?::(\d\d))?$/);if(!m)return NaN;
    const desired=Date.UTC(+m[1],+m[2]-1,+m[3],+m[4],+m[5],+(m[6]||0));let guess=desired;
    for(let i=0;i<3;i++){const p=parts(guess,tz);const actual=Date.UTC(p.year,p.month-1,p.day,p.hour,p.minute,p.second);guess+=desired-actual;}
    return guess;
  }
  function condition(code,day=true){
    if(code===0)return ['CLEAR',day?'sun':'moon'];
    if([1,2].includes(code))return ['PARTLY CLOUDY','partly'];if(code===3)return ['CLOUDY','cloud'];
    if([45,48].includes(code))return ['FOG','fog'];if([71,73,75,77,85,86].includes(code))return ['SNOW','snow'];
    if([95,96,99].includes(code))return ['STORM','storm'];if([51,53,55,56,57,61,63,65,66,67,80,81,82].includes(code))return ['RAIN','rain'];
    return ['UNKNOWN','unknown'];
  }
  const holidays={christmas:{title:'CHRISTMAS',month:12,day:25,icon:'🎄'},newyear:{title:'NEW YEAR',month:1,day:1,icon:'🎆'},halloween:{title:'HALLOWEEN',month:10,day:31,icon:'🎃'}};
  const monthIcons=['❄️','❤️','🍀','🌷','🌼','☀️','🎆','🌻','🍂','🎃','🦃','🎄'];
  function countdownTarget(w,timestamp,timezone){
    const event=holidays[w.countdownPreset];
    if(w.repeatYearly&&!w.trigger&&event){
      const p=parts(timestamp,timezone);let year=p.year;if(p.month>event.month||(p.month===event.month&&p.day>event.day))year++;
      return targetMillis(year+'-'+pad(event.month)+'-'+pad(event.day)+'T00:00:00',timezone);
    }
    return targetMillis(w.target,timezone);
  }
  function countdownIcon(w,p){const mode=w.countdownIconMode||'event';return mode==='none'?'':mode==='month'?monthIcons[p.month-1]:mode==='custom'?(w.countdownIcon||''):(holidays[w.countdownPreset]?.icon||w.countdownIcon||'📅');}
  function countdownData(w,p,timestamp,timezone){
    const target=countdownTarget(w,timestamp,timezone),result={title:w.countdownTitle??holidays[w.countdownPreset]?.title??'COUNTDOWN',icon:countdownIcon(w,p),target,done:false,value:w.missingTarget||'SET DATE',unit:w.missingCaption||'CHOOSE A TARGET',days:null};
    if(!Number.isFinite(target))return result;
    const delta=(target-timestamp)/1000;let seconds=Math.max(0,Math.ceil(delta));const durationDays=Math.floor(seconds/86400),left=seconds%86400,h=Math.floor(left/3600),m=Math.floor(left%3600/60),s=left%60;
    let days=durationDays;
    if(w.countdownDays==='calendar'){const q=parts(target,timezone);days=Math.max(0,Math.round((Date.UTC(q.year,q.month-1,q.day)-Date.UTC(p.year,p.month-1,p.day))/86400000));}
    const format=w.countdownPreset==='newyear'&&seconds>0&&seconds<=86400?'newyear-unit':w.format;
    result.days=days;result.done=seconds===0;result.format=format;result.seconds=seconds;
    const sep=w.timeSeparator??':',timer=[h,m,s].map(pad).join(sep),dayLabel=durationDays+(w.daySuffix||'D');
    if(!seconds){result.value=w.doneText??'00:00:00';result.unit='';}
    else if(format==='newyear-unit'){result.value=delta>=3600?Math.floor(delta/3600)+'H '+(Math.floor(delta/60)%60)+'M':delta>=60?Math.floor(delta/60)+'M':Math.max(1,Math.ceil(delta))+'S';result.unit='';result.tower=!!result.icon;result.icon='';}
    else if(format==='days'){result.value=String(days);result.unit=days===1?(w.singleCaption||'DAY TO GO'):(w.manyCaption||'DAYS TO GO');}
    else if(format==='hms'){result.value=[durationDays*24+h,m,s].map(pad).join(sep);result.unit=w.hmsCaption||'HRS : MIN : SEC';}
    else if(format==='compact'){result.value=durationDays?dayLabel+' '+pad(h)+(w.hourSuffix||'H'):timer;result.unit=w.compactCaption||'TIME TO GO';}
    else{result.value=dayLabel+' '+timer;result.unit=w.fullCaption||'DAYS · HRS : MIN : SEC';}
    return result;
  }
  const newYearPalette=[[255,204,75],[91,220,255],[255,91,176],[144,118,255],[102,255,185],[255,147,85]];
  function newyearPhase(w,timestamp,timezone){
    if(w.type!=='countdown'||w.countdownPreset!=='newyear'||w.newYearAnimation===false)return '';
    const delta=(countdownTarget(w,timestamp,timezone)-timestamp)/1000;
    return delta>0&&delta<=60?'drop':delta<=0&&delta> -90?'fireworks':'';
  }
  function newYearMoving(config,timestamp,timezone){return config.widgets.some(w=>!w.hidden&&newyearPhase(w,w._newYearPreviewTimestamp??timestamp,timezone));}
  const nyBlend=(a,b,t)=>a.map((v,i)=>Math.round(v+(b[i]-v)*Math.max(0,Math.min(1,t))));
  const nyColor=c=>Array.isArray(c)?'rgb('+c.join(',')+')':c;
  const sparkMaps=new WeakMap();
  function sparkMap(logo){
    if(sparkMaps.has(logo))return sparkMaps.get(logo);
    const n=logo.width,center=(n-1)/2,rgba=ctx(logo).getImageData(0,0,n,n).data,sparks=[];
    for(let i=0;i<n*n;i++){
      if(rgba[4*i+3]<80)continue;
      const x=i%n,y=Math.floor(i/n),seed=(x*37+y*71+x*y*13)%251;
      let color=[rgba[4*i],rgba[4*i+1],rgba[4*i+2]];
      if(Math.max(...color)<65)color=[85,117,166];
      sparks.push([x-center,y-center,seed,nyColor(color),nyColor(nyBlend(color,[255,250,207],.58)),nyColor(nyBlend([8,10,32],color,.42))]);
    }
    sparkMaps.set(logo,sparks);
    return sparks;
  }
  function newYearArt(c,w,timestamp,timezone,iconOnly=false){
    const phase=iconOnly?'icon':newyearPhase(w,timestamp,timezone);if(!phase)return false;
    const target=countdownTarget(w,timestamp,timezone),delta=(target-timestamp)/1000;
    const {width,height}=c,b=ctx(c),pal=newYearPalette,round=Math.round;
    const rect=(x,y,ww,hh,col)=>{if(ww>0&&hh>0){b.fillStyle=nyColor(col);b.fillRect(x,y,ww,hh);}};
    function line(x,y,X,Y,col){ // pixel-exact Bresenham, no blurred canvas strokes
      x=round(x);y=round(y);X=round(X);Y=round(Y);
      const dx=Math.abs(X-x),dy=-Math.abs(Y-y),sx=x<X?1:-1,sy=y<Y?1:-1;let e=dx+dy;
      for(;;){rect(x,y,1,1,col);if(x===X&&y===Y)break;const ee=2*e;if(ee>=dy){e+=dy;x+=sx;}if(ee<=dx){e+=dx;y+=sy;}}
    }
    function polygon(points,col){b.fillStyle=nyColor(col);b.beginPath();points.forEach(([x,y],i)=>i?b.lineTo(x,y):b.moveTo(x,y));b.closePath();b.fill();}
    function disk(cx,cy,r,col){
      for(let y=-r;y<=r;y++){const span=Math.floor(Math.sqrt(Math.max(0,r*r-y*y)));rect(cx-span,cy+y,span*2+1,1,col);}
    }
    function label(t,x,y,ww,hh,color,number=false){
      if(ww<=0||hh<=0)return;const art=surface(ww,hh);
      paintText(art,t,{...w,font:number?'seven':'pixel',fontSize:0,textSizing:'fit',fontRendering:'crisp',color,
        dimColor:'#000000',align:'center',textEffect:'none',textMotion:'none',textPadding:0,textOffsetX:0,textOffsetY:0,letterSpacing:0,wordSpacing:0,textOpacity:100,scale:100});
      b.drawImage(art,x,y);
    }
    if(!iconOnly){
    for(let y=0;y<height;y++)rect(0,y,width,1,nyBlend([4,7,26],[36,12,60],y/Math.max(1,height-1)));
    for(let i=0;i<Math.min(55,Math.max(5,Math.floor(width*height/150)));i++)
      rect((i*73+11)%width,(i*37+3)%Math.max(1,Math.floor(height*3/4)),1,1,[66+i%3*30,77+i%3*29,121+i%3*29]);
    }
    function launch(aw,ah,x,y,seconds,hue){
      const r=Math.max(1,Math.min(6,Math.floor(Math.min(aw,ah)/13))),base=ah-1;
      let ox=Math.max(r,Math.min(aw-1-r,round(x)));
      if(ox>.30*aw&&ox<.70*aw)ox=round(aw*(ox<aw/2?.19:.81));
      if(seconds<.22){
        const heat=1-(seconds/.22)**2,span=Math.max(1,round(r*heat)),gold=nyBlend([41,17,30],[255,167,42],heat);
        line(ox-span,base,ox+span,base,gold);
        line(ox,base-span,ox,base,gold);
        if(span>=3)for(const k of [-1,1])line(ox,base,ox+k*(span-1),base-span+1,gold);
        rect(ox,base,1,1,nyBlend(gold,[255,255,233],heat));
      }
      if(seconds<.09)return;
      const u=Math.min(1,(seconds-.09)/.53);
      const point=t=>{
        t=Math.max(0,t);
        return [round(ox+(x-ox)*t),round(base+(y-base)*t*(1.4-.4*t))];
      };
      for(let i=3;i>0;i--)line(...point(u-.055*i),...point(u-.055*(i-1)),nyBlend([18,12,42],hue,1.10-i*.28));
      rect(...point(u),1,1,'#ffffe9');
    }
    function bursts(aw,ah,age,drop=false){
      const scale=Math.max(2,Math.min(aw,ah));
      for(let i=0;i<(drop?3:6);i++){
        const cycle=age+i*.67,run=Math.floor(cycle/3.1),seconds=cycle%3.1;if(seconds>3.1*.88)continue;
        let x=(.12+((i*37+run*19)%77)/100)*aw,y=(.12+((i*29+run*13)%62)/100)*ah;
        if(!drop&&ah>=24){x=(.1+((i*29+run*11)%81)/100)*aw;y=i<4?(.10+.11*((i+run)%3)/2)*ah:.83*ah;if(i>=4)x=(i===4?.12:.88)*aw;}
        const hue=pal[(i+run)%pal.length];
        if(seconds<.62){launch(aw,ah,x,y,seconds,hue);continue;}
        const t=.11+.77*(seconds-.62)/(3.1*.88-.62);
        let radius=scale*(.20+.14*((i+run)%3)/2)*(.11+1.15*t);if(drop)radius*=.58;
        const fade=Math.sqrt(Math.max(0,(.88-t)/.77))*(drop?.65:1),rays=scale<32?12:24;
        for(let j=0;j<rays;j++){
          const angle=2*Math.PI*j/rays+run*.23+i*.5,r=radius*(.74+.26*((j*7+i)%5)/4),dx=Math.cos(angle)*r,dy=Math.sin(angle)*r,gravity=t*t*scale*.14;
          line(x+dx*.50,y+dy*.50+gravity*.7,x+dx,y+dy+gravity,nyBlend([12,10,31],hue,fade*.75));
          rect(round(x+dx),round(y+dy+gravity),1,1,nyBlend([15,12,34],nyBlend(hue,[255,255,255],.3),fade));
        }
      }
    }
    const entry=w.newYearLeague&&w.newYearTeam&&teamLogo(w.newYearLeague,w.newYearTeam);
    function teamArt(size){
      const [id,image]=entry;
      return imageRaster('team:'+id,0,image,0,0,image.width,image.height,size,size,'contain');
    }
    function teamBurst(x,y,side,age,aw,ah){
      if(!entry||w.newYearLogoFireworks===false||side<8)return false;
      const n=Math.min(52,side),sparks=sparkMap(teamArt(n));
      if(!sparks.length)return false;
      const t=age%4,cx=x+(side-1)/2,cy=y+(side-1)/2;
      if(t<.62){launch(aw,ah,cx,cy,t,pal[0]);return true;}
      const flight=Math.min(1,(t-.62)/1.05),spread=(1-(1-flight)**2)*(side-1)/(n-1);
      const fall=Math.max(0,(t-2.5)/1.5),lift=side*.20*flight*(1-flight);
      const tick=Math.floor(t*10),block=Math.max(1,Math.floor(side/n));
      for(const [dx,dy,seed,color,hot,dim] of sparks){
        if(fall&&seed<fall*251)continue;
        let px=cx+dx*spread,py=cy+dy*spread-lift;
        if(fall){
          px+=side*fall*((seed%17)-8)*.012;
          py+=side*fall*fall*(.23+seed*.00085);
        }
        const xx=round(px),yy=round(py);
        if(xx<x||xx>=x+side||yy<y||yy>=y+side)continue;
        const glow=(seed+tick*7)%23,ink=fall>.55||glow===1?dim:flight<.32||glow<4?hot:color;
        rect(xx,yy,Math.min(x+side-xx,block),Math.min(y+side-yy,block),ink);
        if(flight<.94&&seed%11===0){
          line(round(cx+(px-cx)*.72),round(cy+(py-cy)*.72),xx,yy,dim);
          rect(xx,yy,1,1,hot);
        }
      }
      return true;
    }
    function ball(cx,cy,r,age){
      if(r<2){rect(cx,cy,1,1,[255,250,197]);return;}
      for(const [n,color] of [[3,[25,31,69]],[2,[55,76,118]],[1,[106,141,180]]])disk(cx,cy,r+n*Math.max(1,Math.floor(r/8)),color);
      disk(cx,cy,r,[168,209,244]);const bands=Math.max(3,Math.min(8,Math.floor(r/2)+1)),rows=bands*2;
      for(let j=0;j<rows;j++){
        const ya=-r+2*r*j/rows,yb=-r+2*r*(j+1)/rows,mid=(ya+yb)/2,span=Math.sqrt(Math.max(0,r*r-mid*mid)),cols=Math.max(1,round(bands*span/r));
        for(let i=0;i<cols;i++){
          const xx=-span+2*span*i/cols,xe=-span+2*span*(i+1)/cols,shade=(i*3+j*5+Math.floor(age*5))%9;
          let color=nyBlend([48,75,139],pal[(i+j)%pal.length],.35+shade/15);if(shade>=7)color=nyBlend(color,[255,255,235],.65);
          polygon([[round(cx+xx),round(cy+mid)],[round(cx+(xx+xe)/2),round(cy+ya)],[round(cx+xe),round(cy+mid)],[round(cx+(xx+xe)/2),round(cy+yb)]],color);
        }
      }
      const q=Math.max(1,Math.floor(r/4));line(cx-q,cy-Math.floor(r/2),cx+q,cy-Math.floor(r/2),[255,255,244]);line(cx,cy-Math.floor(r/2)-q,cx,cy-Math.floor(r/2)+q,[255,255,244]);
    }
    if(phase==='drop'||iconOnly){
      const sec=Math.max(1,Math.ceil(delta)),age=iconOnly?0:60-delta;
      if(!iconOnly&&(width<16||height<10)){label(String(sec),0,0,width,height,'#ffffff',true);return true;}
      const wide=width>=height*1.25,aw=iconOnly?width:wide?Math.max(9,Math.floor(width*42/100)):width,ah=iconOnly?height:wide?height:Math.max(7,Math.floor(height*58/100));
      if(!iconOnly)bursts(aw,ah,age,true);
      const radius=Math.min(Math.floor((aw-3)/2),Math.floor(ah*(iconOnly?25:23)/100));
      const logo=radius>=2&&entry;
      const r=logo?radius:iconOnly?Math.max(1,Math.min(Math.floor(aw/3),Math.floor(ah/5))):Math.max(2,Math.min(Math.floor(aw/5),Math.floor(ah/6)));
      const cx=Math.floor(aw/2),top=r+Math.max(logo?2:1,Math.floor(ah/12)),bottom=Math.max(top,ah-r-Math.max(logo?3:2,Math.floor(ah/10)));
      const cy=round(top+(bottom-top)*Math.min(1,Math.max(0,age/60))),base=Math.max(1,Math.floor(aw/7)),mast=Math.max(1,Math.floor(r/4));
      polygon([[cx-mast,top-1],[cx+mast,top-1],[cx+base,ah-2],[cx-base,ah-2]],[30,42,79]);
      line(cx-mast,top-1,cx-base,ah-2,[86,127,195]);line(cx+mast,top-1,cx+base,ah-2,[189,161,102]);
      for(let y=top;y<ah-1;y+=Math.max(2,Math.floor(ah/9))){
        const span=Math.max(1,round(mast+(base-mast)*Math.max(0,y-top)/Math.max(1,ah-top)));line(cx-span,y,cx+span,y,[60,86,133]);
      }
      rect(Math.max(0,cx-base-2),ah-2,Math.min(aw-1,cx+base+2)-Math.max(0,cx-base-2)+1,2,[193,139,62]);
      if(logo){
        if(!iconOnly&&w.newYearLogoFireworks!==false){
          const slot=Math.floor(age/4),above=slot>=7;
          const edge=top+(bottom-top)*(above?slot:slot+1)/15;
          const free=above?edge-r-3:ah-edge-r-4;
          const side=Math.min(Math.floor(aw/2)-1,Math.floor(ah*2/5),Math.floor(free));
          if(side>=8)teamBurst(slot%2?aw-side-1:1,above?1:ah-side-2,side,age,aw,ah);
        }
        disk(cx,cy,r+1,[255,204,75]);disk(cx,cy,r,[193,212,236]);
        b.drawImage(teamArt(2*r+1),cx-r,cy-r);
      }else ball(cx,cy,r,age);
      if(iconOnly)return true;
      const x=wide?aw+1:0,y=wide?0:ah,ww=width-x,hh=height-y;
      if(ww<2||hh<2)return true;rect(x,y,ww,hh,[7,13,32]);
      if(hh>=20&&ww>=27){
        const th=Math.max(7,Math.floor(hh/6)),bh=Math.max(7,Math.floor(hh/6));
        label('NEW YEAR',x,y,ww,th,'#ffe69a');label(String(sec),x+1,y+th,ww-2,Math.max(1,hh-th-bh-1),'#ffffff',true);
        label('SECONDS',x,y+hh-bh,ww,bh-1,'#a8d8ff');
      }else label(String(sec),x,y,ww,Math.max(1,hh-1),'#ffffff',true);
      const progress=round((ww-1)*Math.max(0,delta)/60);if(progress)line(x,height-1,x+progress,height-1,[255,204,75]);
    }else{
      bursts(width,height,-delta);
      const year=String(parts(target,timezone).year);
      if(width<24||height<13){label(year,0,0,width,height,'#fff4c7');return true;}
      const wide=width>=height*1.25,aw=wide?Math.min(height,Math.floor(width*42/100)):width,ah=wide?height:Math.floor(height/2);
      const side=Math.min(aw,ah)-2;
      const team=(wide?width-aw>=27:height-ah>=15)&&teamBurst(Math.floor((aw-side)/2),Math.floor((ah-side)/2),side,-delta,aw,height);
      const left=team&&wide?aw:0,offset=team&&!wide?ah:0,ww=width-left,hh=height-offset;
      const ribbon=Math.max(12,Math.min(Math.floor(hh*54/100),hh-2)),top=offset+Math.floor((hh-ribbon)/2),inset=Math.floor(ww/18),room=ribbon-2;
      const x=left+inset,right=width-inset-1;
      rect(x,top,ww-2*inset,ribbon,[6,11,28]);line(x,top,right,top,[183,132,56]);line(x,top+ribbon-1,right,top+ribbon-1,[183,132,56]);
      if(hh>=32&&ww>=44){const h1=Math.max(7,Math.floor(room/3));label('HAPPY',x+1,top+1,ww-2*inset-2,h1,'#ffe8a1');label('NEW YEAR',x+1,top+1+h1,ww-2*inset-2,room-h1,'#ffffff');}
      else label('NEW YEAR',x,top+1,ww-2*inset,room,'#ffffff');
      if(hh>=42)label(year,left,top+ribbon,ww,height-top-ribbon,'#ffda78',true);
    }
    return true;
  }
  function countdownRowHeight(style,defaultHeight,available){
    let wanted=defaultHeight;
    if(style.partHeight)wanted=style.partHeight;
    else if(style.textSizing==='height'&&style.fontSize){
      const pad=style.textPadding||0, fixed=style.fontSize,{top,bottom}=effectInsets(style,Math.max(available,fixed+2*pad));
      wanted=Math.max(defaultHeight,fixed+2*pad+top+bottom);
    }
    return Math.max(1,Math.min(available,wanted));
  }
  function countdownCard(c,w,p,timestamp,timezone){
    const data=countdownData(w,p,timestamp,timezone);
    const record=(part,rect,text)=>w._cells?.push({part,rect,text});
    if(c.width<10||c.height<10){record(data.done?'completed':'value',[0,0,c.width,c.height],data.value);paintText(c,data.value,TurtleClockWidgets.part(w,data.done?'completed':'value'));return;}
    const b=ctx(c),padSize=1,gap=c.height>=24?2:1;let x=padSize,width=Math.max(1,c.width-2*padSize);
    if((data.icon||data.tower)&&width>=24&&w.textStyles?.icon?.visible!==false){const size=Math.max(1,Math.min(c.height-2*padSize,Math.floor(width/3))),picture=surface(size,Math.max(1,c.height-2*padSize));if(data.tower)newYearArt(picture,w,timestamp,timezone,true);else paintText(picture,data.icon,TurtleClockWidgets.part({...w,font:'pixel',fontSize:0,align:'center'},'icon'));record('icon',[padSize,padSize,size,picture.height],data.tower?'New Year ball and tower':data.icon);b.drawImage(picture,padSize,padSize);x+=size+gap;width=Math.max(1,width-size-gap);}
    const height=Math.max(1,c.height-2*padSize),label={...w,font:w.countdownLabelFont||'pixel',fontSize:0,color:w.accent||w.color,align:'center'};
    const row=(t,y,h,settings)=>{record(settings._section||'completed',[x,y,width,h],t);const tile=surface(width,Math.max(1,h));paintText(tile,t,settings);b.drawImage(tile,x,y);};
    let titleHeight=w.countdownStyle==='card'?Math.max(1,Math.floor(height/5)):Math.max(1,Math.floor((height-1)/2));if(!data.title||w.textStyles?.title?.visible===false)titleHeight=0;
    if(titleHeight){const titleStyle=TurtleClockWidgets.part(label,'title');titleHeight=countdownRowHeight(titleStyle,titleHeight,Math.max(1,height-1-Math.min(5,Math.max(1,Math.floor(height/3)))));row(data.title,padSize,titleHeight,titleStyle);}
    const top=padSize+titleHeight+(titleHeight?1:0),available=Math.max(1,c.height-padSize-top);
    if(data.done){if(w.textStyles?.completed){row(data.value,top,available,TurtleClockWidgets.part({...label,color:w.color},'completed'));return;}const words=data.value.trim().split(/\s+/),mid=Math.max(1,Math.floor(words.length/2));const lines=(words.length>1&&available>=12?[words.slice(0,mid).join(' '),words.slice(mid).join(' ')]:[data.value]).filter(Boolean);
      lines.forEach((line,i)=>row(line,top+Math.floor(i*available/lines.length),Math.max(1,Math.floor((i+1)*available/lines.length)-Math.floor(i*available/lines.length)),{...label,color:w.color}));
    }else if(w.countdownStyle==='badge'){const value=data.format==='days'&&data.days!==null?data.value+' '+(data.days===1?(w.singleDay||'DAY'):(w.manyDays||'DAYS')):data.value;row(value,top,available,TurtleClockWidgets.part(w,'value'));}
    else{let footer=data.unit&&w.textStyles?.caption?.visible!==false?Math.max(1,Math.floor(available/4)):0;const captionStyle=TurtleClockWidgets.part(label,'caption');if(footer)footer=countdownRowHeight(captionStyle,footer,Math.max(1,available-1-Math.min(5,Math.max(1,Math.floor(available/3)))));row(data.value,top,Math.max(1,available-footer-(footer?1:0)),TurtleClockWidgets.part(w,'value'));if(footer)row(data.unit,c.height-padSize-footer,footer,captionStyle);}
  }
  function value(w,key,suffix=''){return (w[key]==null?'--':(w.stale?'~':'')+Math.round(w[key]))+suffix;}
  const weatherFields={temperature:'temp',humidity:'humidity',wind:'wind',weather:'code'};
  const week=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'];
  const months=['January','February','March','April','May','June','July','August','September','October','November','December'];
  function calendarName(w,kind,index,short=false,upper=false){
    const label=w[kind+(short?'ShortNames':'Names')]?.split('|')[index]?.trim();
    if(label)return label;
    let name=(kind==='weekday'?week:months)[index];
    if(short)name=name.slice(0,3);
    return upper?name.toUpperCase():name;
  }
  function expand(template,tokens){
    return template.replace(/\{([A-Za-z0-9_]+)\}/g,(match,k)=>Object.hasOwn(tokens,k.toLowerCase())?String(tokens[k.toLowerCase()]):match);
  }
  function templateText(w,template,p,weather,now,tz,raw,index=week.indexOf(p.weekday)){
    if(!template.includes('{'))return template;
    const celsius=weather.units==='celsius';
    const tokens={year:p.year,year2:String(p.year).slice(-2),month:p.month,month2:pad(p.month),
      monthname:calendarName(w,'month',p.month-1),monthshort:calendarName(w,'month',p.month-1,true),
      weekday:calendarName(w,'weekday',index),weekdayshort:calendarName(w,'weekday',index,true),
      day:p.day,day2:pad(p.day),hour:p.hour%12||12,hour24:pad(p.hour),minute:pad(p.minute),second:pad(p.second),ampm:p.hour<12?'AM':'PM',
      time:text({type:'clock',timeSeparator:w.timeSeparator},p,weather,now,tz),date:[pad(p.month),pad(p.day),p.year].join(w.dateSeparator??'/'),
      location:w.locationLabel||'',tempunit:w.temperatureUnit??(celsius?'°C':'°F'),
      windunit:w.windUnit??(celsius?'KPH':'MPH'),humidityunit:w.humidityUnit??'%'};
    if(raw!==undefined)tokens.value=raw;
    if(w.type==='tune')Object.assign(tokens,{station:w.station,band:w.band,label:w.label});
    for(const k of ['temp','humidity','wind','weather']){
      tokens[k]=text({...w,type:k==='temp'?'temperature':k},p,weather,now,tz);
      if(k!=='weather')tokens[k+'value']=weather[k]==null?(w.weatherFallback||'--'):value(weather,k);
    }
    return expand(template,tokens);
  }
  function text(w,p,weather,now,tz){
    if(Object.hasOwn(weatherFields,w.type)){
      const key=weatherFields[w.type],celsius=weather.units==='celsius';
      if(weather[key]==null&&(w.hideMissing||w.weatherFallback))return w.hideMissing?'':w.weatherFallback;
      if(w.type==='weather')return weather.code==null?'NO WEATHER':(weather.stale?'~':'')+condition(weather.code,weather.isDay??true)[0];
      const units={temperature:celsius?'°C':'°F',humidity:'%',wind:celsius?'KPH':'MPH'};
      return value(weather,key,w[w.type+'Unit']||units[w.type]);
    }
    switch(w.type){
      case 'clock':{
        const sep=w.style==='flip'?':':w.timeSeparator??':';
        return (w.hour24?pad(p.hour):w.clockLeadingZero?pad(p.hour%12||12):String(p.hour%12||12))+sep+pad(p.minute)+(w.seconds?sep+pad(p.second):'');
      }
      case 'date':{
        if(w.format==='MON DD')return calendarName(w,'month',p.month-1,true,true)+(w.dateSeparator??' ')+pad(p.day);
        if(w.format==='YYYY-MM-DD')return [p.year,pad(p.month),pad(p.day)].join(w.dateSeparator??'-');
        return (w.format==='DD/MM'?[p.day,p.month]:[p.month,p.day]).map(pad).join(w.dateSeparator??'/');
      }
      case 'weekday':case 'weekdays':return calendarName(w,'weekday',week.indexOf(p.weekday),w.weekdayFormat==='short',true);
      case 'countdown':{
        const data=countdownData(w,p,now,tz);return !Number.isFinite(data.target)||data.done?data.value:data.format==='days'?data.days+(w.daySuffix||'D'):data.value;
      }
      case 'text':return templateText(w,w.text||'',p,weather,now,tz);
      case 'tune':return [w.label,w.station,w.band].filter(Boolean).join(' ').trim();
      default:return '';
    }
  }
  function bitmap(text,font,color,dark){
    text=bitmapLetters(text,font);
    if(['seven','sevenSolid'].includes(font)){
      const widths=Array.from(text,ch=>':.'.includes(ch)?4:ch===' '?6:10);const c=surface(widths.reduce((a,b)=>a+b,0)+Array.from(text).length-1,18),d=ctx(c);let x=0;
      Array.from(text).forEach((ch,i)=>{
        if(digits[ch]||ch==='-'){
          const active=digits[ch]||'g',masks=glyphs[font==='sevenSolid'?'solidSegments':'segments'];
          for(const lit of [false,true])for(const [key,rows] of Object.entries(masks)){
            if(active.includes(key)!==lit)continue;d.fillStyle=lit?color:dark;
            rows.forEach((row,yy)=>Array.from(row).forEach((bit,xx)=>{if(bit==='1')d.fillRect(x+xx,yy,1,1);}));
          }
        }else if(':.'.includes(ch)){
          d.fillStyle=color;for(const y of ch===':'?[5,12]:[15])d.fillRect(x+1,y,2,2);
        }else if(ch!==' '){d.drawImage(nearest(bitmap(ch,'pixel',color,dark),widths[i],14),x,2);}
        x+=widths[i]+1;
      });return c;
    }
    if(!glyphs[font]||['pixel','compact'].includes(font)||glyphs.metrics?.[font]?.uppercase)text=text.toUpperCase();const set=glyphs[font]||glyphs.pixel,{gh:height,mag}=bitmapMetrics(font,text),h=height/mag,bold=0;
    const chars=Array.from(text,ch=>set[ch]||set['?']);const width=chars.reduce((n,rows)=>n+rows[0].length,0)+Math.max(0,Array.from(text).length-1)+bold;
    const c=surface(width*mag,h*mag),d=ctx(c);d.fillStyle=color;let x=0;
    for(const rows of chars){rows.forEach((row,y)=>Array.from(row).forEach((bit,i)=>{if(bit!=='1')return;if(font==='dots'){d.fillRect((x+i)*3,y*3,2,2);}else d.fillRect(x+i,y,1+bold,1);}));x+=rows[0].length+1;}return c;
  }
  // Match Pillow BOX. Average in premultiplied color so that transparent
  // sprite pixels cannot turn into a dark outline or erase a thin stroke.
  function reduceInk(base,width,height,limit,minimum){
    const out=surface(Math.min(width,limit),height),b=ctx(out);
    const src=ctx(base).getImageData(0,0,base.width,base.height).data;
    const result=b.createImageData(out.width,height),dest=result.data;
    for(let y=0;y<height;y++){
      const top=Math.round(y*base.height/height),bottom=Math.round((y+1)*base.height/height);
      for(let x=0;x<out.width;x++){
        const left=Math.round(x*base.width/width),right=Math.round((x+1)*base.width/width);
        let r=0,g=0,blue=0,a=0;
        for(let v=top;v<bottom;v++)for(let u=left;u<right;u++){
          const i=4*(v*base.width+u),alpha=src[i+3];
          r+=src[i]*alpha;g+=src[i+1]*alpha;blue+=src[i+2]*alpha;a+=alpha;
        }
        if(!a)continue;
        const offset=4*(y*out.width+x);
        dest[offset]=r/a;dest[offset+1]=g/a;dest[offset+2]=blue/a;
        dest[offset+3]=Math.max(minimum,Math.round(a/((right-left)*(bottom-top))));
      }
    }
    b.putImageData(result,0,0);return out;
  }
  function nearest(base,width,height){
    width=Math.max(1,width);height=Math.max(1,height);
    const canvas=surface(width,height),out=ctx(canvas),source=ctx(base).getImageData(0,0,base.width,base.height).data,pixels=out.createImageData(width,height);
    const xx=Array.from({length:width},(_,x)=>Math.min(base.width-1,Math.floor((2*x+1)*base.width/(2*width))));
    for(let y=0;y<height;y++){
      const sy=Math.min(base.height-1,Math.floor((2*y+1)*base.height/(2*height)))*base.width;
      for(let x=0;x<width;x++){const from=(sy+xx[x])*4,to=(y*width+x)*4;for(let k=0;k<4;k++)pixels.data[to+k]=source[from+k];}
    }
    out.putImageData(pixels,0,0);return canvas;
  }
  function animateText(layer,w,elapsed){
    const amount=w.motionAmount||3,phase=Math.max(0,elapsed)*2*Math.PI/(w.motionPeriod||3),sine=Math.floor(256*Math.sin(phase)+.5),cosine=Math.floor(256*Math.cos(phase)+.5);
    let sx=256,sy=256,shear=0,dy=0,angle=0;
    if(['approach','recede'].includes(w.textMotion)){let t=(Math.max(0,elapsed)/(w.motionPeriod||3))%1;if(w.textMotion==='recede')t=1-t;sx=sy=Math.floor(256*(.05+3.45*t)+.5);}
    else if(w.textMotion==='pop')sx=sy=256-Math.floor(amount*16*(256-cosine)/512);
    else if(w.textMotion==='float')dy=Math.floor(amount*sine/256+.5);
    else if(w.textMotion==='tilt'){sx=256-Math.floor(amount*8*Math.abs(sine)/256);shear=Math.floor(amount*8*sine/256+.5);}
    else if(['flipHorizontal','flipVertical'].includes(w.textMotion)){const flip=Math.abs(cosine)<8?(cosine>=0?8:-8):cosine;if(w.textMotion==='flipHorizontal')sx=flip;else sy=flip;}
    else if(w.textMotion==='spin')angle=Math.floor(phase*180/Math.PI+.5)%360;
    return window.TurtleEffects.transform(layer,sx,sy,shear,0,dy,angle);
  }
  function crossBorder(alpha,width,height,radius,protect){
    let result=alpha;
    for(let r=0;r<radius;r++){
      const source=result;result=source.slice();
      for(let i=0;i<source.length;i++)result[i]=Math.max(source[i],i%width?source[i-1]:0,(i+1)%width?source[i+1]:0,source[i-width]||0,source[i+width]||0);
    }
    if(!protect)return result;
    const visited=new Uint8Array(alpha.length),queue=new Uint32Array(alpha.length);
    let count=0;
    const add=i=>{if(alpha[i]<128&&!visited[i]){visited[i]=1;queue[count++]=i;}};
    for(let x=0;x<width;x++){add(x);add(alpha.length-width+x);}
    for(let y=0;y<height;y++){add(y*width);add((y+1)*width-1);}
    for(let n=0;n<count;n++){
      const i=queue[n];if(i%width)add(i-1);if((i+1)%width)add(i+1);
      if(i>=width)add(i-width);if(i+width<alpha.length)add(i+width);
    }
    for(let i=0;i<alpha.length;i++)if(!visited[i]&&alpha[i]<128)result[i]=0;
    return result;
  }
  function effectInsets(w,height=w.h){
    const mode=w.textEffect||'none',depth=w.textDepth||0;
    const outline=['outline','both'].includes(mode),shadow=['shadow','both'].includes(mode),radius=outline?(w.outlineSize||1):0,dx=shadow?(w.shadowX??1):0,dy=shadow?(w.shadowY??1):0;
    const direction=w.depthDirection||'downright',ex=direction.endsWith('left')?-1:1,ey=direction.startsWith('up')?-1:1;
    let left=Math.max(radius,-dx,-ex*depth),right=Math.max(radius,dx,ex*depth),top=Math.max(radius,-dy,-ey*depth)+(w.textMotion==='float'?(w.motionAmount||3):0),bottom=Math.max(radius,dy,ey*depth)+(w.textMotion==='float'?(w.motionAmount||3):0);
    const fixed=w.textSizing==='height'?w.fontSize:0,protectedHeight=Math.max(5,fixed>0&&fixed<=height?fixed:0);
    if(w.effectFit==='clip'||(!w.effectFit&&height-top-bottom<protectedHeight))left=right=top=bottom=0;
    return {left,right,top,bottom,outline,shadow,radius,dx,dy,ex,ey};
  }
  function textEffects(c,w,draw){
    if((w.textOpacity??100)<100){
      if(w.textOpacity>0){
        const layer=surface(c.width,c.height),d=ctx(c);
        textEffects(layer,{...w,textOpacity:100},draw);
        d.save();d.globalAlpha=w.textOpacity/100;d.drawImage(layer,0,0);d.restore();
      }
      return;
    }
    const mode=w.textEffect||'none',depth=w.textDepth||0,moving=w.textMotion&&w.textMotion!=='none';if(mode==='none'&&!depth&&!moving){draw(c);return;}
    const {left,right,top,bottom,outline,shadow,radius,dx,dy,ex,ey}=effectInsets(w,c.height);
    if(w._metrics)w._metrics.insets=top+bottom;
    if(c.width<=left+right||c.height<=top+bottom){draw(c);return;}
    const body=surface(c.width-left-right,c.height-top-bottom);draw(body);
    const layer=surface(c.width,c.height);ctx(layer).drawImage(body,left,top);
    const source=ctx(layer).getImageData(0,0,c.width,c.height),alpha=new Uint8Array(c.width*c.height),output=moving?surface(c.width,c.height):c;
    const skipDim=['seven','sevenSolid'].includes(w.font)&&w.dimColor!==w.color,dim=[1,3,5].map(n=>parseInt((w.dimColor||'#17283d').slice(n,n+2),16));
    for(let i=0;i<alpha.length;i++)alpha[i]=skipDim&&dim.every((v,k)=>v===source.data[i*4+k])?0:source.data[i*4+3];
    const colored=(mask,color)=>{const tile=surface(c.width,c.height),b=ctx(tile),data=b.createImageData(c.width,c.height),rgb=Array.isArray(color)?color:[1,3,5].map(n=>parseInt(color.slice(n,n+2),16));for(let i=0;i<mask.length;i++){data.data.set(rgb,i*4);data.data[i*4+3]=mask[i];}b.putImageData(data,0,0);return tile;};
    if(shadow)ctx(output).drawImage(colored(alpha,w.shadowColor||'#000000'),dx,dy);
    if(depth){const side=[1,3,5].map(n=>parseInt((w.depthColor||'#6b1820').slice(n,n+2),16));for(let step=depth;step>0;step--){const factor=1-.3*(step-1)/Math.max(1,depth-1);ctx(output).drawImage(colored(alpha,side.map(value=>Math.floor(value*factor+.5))),ex*step,ey*step);}}
    if(outline&&['cross','open'].includes(w.outlineShape)){
      ctx(output).drawImage(colored(crossBorder(alpha,c.width,c.height,radius,w.outlineShape==='open'),w.outlineColor||'#000000'),0,0);
    }else if(outline){
      const horizontal=new Uint8Array(alpha.length),expanded=new Uint8Array(alpha.length);
      for(let y=0;y<c.height;y++)for(let x=0;x<c.width;x++){let value=0;for(let k=Math.max(0,x-radius);k<=Math.min(c.width-1,x+radius);k++)value=Math.max(value,alpha[y*c.width+k]);horizontal[y*c.width+x]=value;}
      for(let y=0;y<c.height;y++)for(let x=0;x<c.width;x++){let value=0;for(let k=Math.max(0,y-radius);k<=Math.min(c.height-1,y+radius);k++)value=Math.max(value,horizontal[k*c.width+x]);expanded[y*c.width+x]=value;}
      ctx(output).drawImage(colored(expanded,w.outlineColor||'#000000'),0,0);
    }
    ctx(output).drawImage(layer,0,0);if(moving)ctx(c).drawImage(animateText(output,w,w._elapsed||0),0,0);
  }
  function paintTrain(c,t,w){
    const base=surface(c.width*2,c.height),scroll={...w,textMotion:'none',speed:w.motionSpeed||10,gap:w.motionGap??24,direction:w.textMotion==='trainToward'?'left':'right'};textEffects(base,scroll,target=>plainTicker(target,scroll,t,w._elapsed||0));
    const width=c.width,height=c.height,k=.15+.15*(w.motionAmount||3),cx=width/2,cy=height/2,d0=1+k*cx/width,a=(1-cx*k/width)/d0,cc=(cx*d0-cx)/d0,dd=-cy*k/width/d0,ee=1/d0,ff=(cy*d0-cy)/d0,gg=-k/width/d0,source=ctx(base).getImageData(0,0,base.width,height).data,pixels=ctx(c).createImageData(width,height);
    for(let y=0;y<height;y++)for(let x=0;x<width;x++){const den=gg*(x+.5)+1,sx=Math.floor((a*(x+.5)+cc)/den),sy=Math.floor((dd*(x+.5)+ee*(y+.5)+ff)/den);if(sx>=0&&sx<base.width&&sy>=0&&sy<height)pixels.data.set(source.subarray((sy*base.width+sx)*4,(sy*base.width+sx)*4+4),(y*width+x)*4);}ctx(c).putImageData(pixels,0,0);
  }
  function paintText(c,t,w){
    if(w.visible===false)return;
    // Studio measures the selected line independently of the other labels on a card.
    if(w._metrics?.part){
      const {_metrics:meter,_section:key}=w;
      const selected=key===meter.part;
      w={...w,_metrics:selected?meter:null};
    }
    if(w._partText)t=w._textContext?templateText(w,w._partText,...w._textContext,t):expand(w._partText,{value:t});
    if(w.partWidth||w.partHeight){
      const inner=surface(Math.min(c.width,w.partWidth||c.width),Math.min(c.height,w.partHeight||c.height));
      paintText(inner,t,{...w,partWidth:0,partHeight:0,_partText:'',textOffsetX:0,textOffsetY:0});
      ctx(c).drawImage(inner,Math.floor((c.width-inner.width)/2)+(w.textOffsetX||0),Math.floor((c.height-inner.height)/2)+(w.textOffsetY||0));return;
    }
    const pad=Math.min(w.textPadding||0,Math.floor((Math.min(c.width,c.height)-1)/2)),dx=w.textOffsetX||0,dy=w.textOffsetY||0;
    if(pad||dx||dy){
      const inner=surface(c.width-2*pad,c.height-2*pad);
      paintText(inner,t,{...w,textPadding:0,textOffsetX:0,textOffsetY:0,_partText:''});
      ctx(c).drawImage(inner,pad+dx,pad+dy);return;
    }
    let motion=w.textMotion||'none';
    if(motion==='scrollOverflow'){
      const size=textHeight(w,c.height,512);
      motion=runWidth(t,w,textFont(w),size)>c.width?'scrollLeft':'none';
      w={...w,textMotion:motion};
    }
    if(['trainToward','trainAway'].includes(motion)){paintTrain(c,t,w);return;}if(motion.startsWith('scroll')){
      const scroll={...w,textMotion:'none',speed:w.motionSpeed||10,gap:w.motionGap??24,direction:motion==='scrollRight'?'right':'left'};
      textEffects(c,scroll,target=>['scrollLeft','scrollRight'].includes(motion)?plainTicker(target,scroll,t,w._elapsed||0):verticalText(target,scroll,t,w._elapsed||0,motion==='scrollDown'));
    }else textEffects(c,w,target=>plainText(target,t,w));
  }
  function verticalText(c,w,t,elapsed,down){
    const height=textHeight(w,c.height,512),base=surface(c.width,height);plainText(base,t,{...w,textSizing:'height',fontSize:height});
    const period=c.height+base.height+w.gap,offset=Math.floor(Math.max(0,elapsed)*w.speed)%period;let y=down?-base.height+offset:c.height-offset;
    while(y>c.height)y-=period;while(y+base.height<0)y+=period;while(y<c.height){ctx(c).drawImage(base,0,y);y+=period;}
  }
  function sizeReference(t,w){
    if(w.textMetrics!=='natural')return t;
    if(w.type==='clock'){
      const sep=w.timeSeparator??':';
      if(!sep&&/^\d{1,6}$/.test(t))return '88'.repeat(Math.ceil(t.length/2));
      const fields=sep?t.split(sep):[];
      if(fields.length&&fields.length<=3&&/^\d{1,2}$/.test(fields[0])&&fields.slice(1).every(v=>/^\d{2}$/.test(v)))return Array(fields.length).fill('88').join(sep);
    }
    if(w.type==='temperature'){
      const m=t.match(/^-?\d+(.*)$/);
      if(m&&['°F','°C',w.temperatureUnit].includes(m[1]))return '888'+m[1];
    }
    if(w.type==='scoreboard'&&/^\d+ - \d+$/.test(t))return w.scoreboardLeague==='nba'?'888 - 888':'88 - 88';
    return t;
  }
  function snapHeight(w,height){
    if((w.textSizing==='height'&&w.fontSize)||!w.integerScale||isOutline(w.font||'pixel'))return height;
    const {gh}=bitmapMetrics(fontForHeight(textFont(w),height));
    return height<gh?height:Math.floor(height/gh)*gh;
  }
  const spacedRows=new Map(),unitTiles=new Map();
  const styledSpacing=w=>w.letterSpacing||w.wordSpacing||(w.textWidth||100)!==100;
  function spacedPlan(t,w,height){
    const font='@'+textFont(w).replace(/^@/,''),scale=w.textWidth||100,gap=mixedSpacing(font,height)+(w.letterSpacing||0),word=w.wordSpacing||0;
    const key=JSON.stringify([t,font,height,scale,gap,word]);
    if(spacedRows.has(key))return spacedRows.get(key);
    const units=[],items=[],widths=new Map();
    for(const ch of emojiTokens(t.normalize('NFC'))){
      if(units.length&&/^\p{M}$/u.test(ch))units[units.length-1]+=ch;
      else units.push(ch);
    }
    let x=0,width=1;
    for(const unit of units){
      if(!widths.has(unit))widths.set(unit,Math.max(1,Math.round((emojiDefs.has(unit)?height:plainMeasure(unit,font,height)[0])*scale/100)));
      const advance=widths.get(unit);
      items.push([x,unit,advance]);
      const end=x+advance+(unit===' '?word:0);
      width=Math.max(width,end);x=Math.max(x+1,end+gap);
    }
    return memo(spacedRows,key,{font,items,width},12);
  }
  function runWidth(t,w,font,size){return styledSpacing(w)?spacedPlan(t,w,size).width:mixedMeasure(t,font,size);}
  function paintSpaced(c,t,w,elapsed=null){
    let size=textHeight(w,c.height,512),plan;
    const fit=elapsed===null&&(w.textSizing||'fit')==='fit',floor=w.minFont||1;
    while(true){
      plan=spacedPlan(t,w,size);
      const measured=fit?Math.max(plan.width,spacedPlan(sizeReference(t,w),w,size).width):plan.width;
      if(!fit||size<=floor||measured<=c.width)break;
      size=snapHeight(w,Math.max(floor,Math.min(size-1,Math.floor(size*c.width/measured))));
    }
    if(w._metrics){w._metrics.height=size;if(size>c.height||elapsed===null&&plan.width>c.width)w._metrics.clipped=true;}
    const {font,items,width}=plan,period=width+(w.gap??24),offset=Math.floor(Math.max(0,elapsed)*(w.speed||10))%period;
    let x=elapsed===null?(w.align==='left'?0:w.align==='right'?c.width-width:Math.floor((c.width-width)/2)):(w.direction==='right'?offset-period:-offset);
    const y=Math.floor((c.height-size)/2),b=ctx(c);
    while(x<c.width){
      let first=0,last=items.length;
      while(first<last){const mid=(first+last)>>1;if(items[mid][0]<-x-12*size-8)first=mid+1;else last=mid;}
      for(let i=first;i<items.length;i++){
        const [pos,unit,advance]=items[i],left=x+pos;
        if(left>=c.width)break;
        if(left+advance<=0||unit===' ')continue;
        const limit=Math.floor(262144/size),target=Math.min(advance,limit),key=JSON.stringify([unit,font,size,target,w.color,w.dimColor]);
        let glyph=unitTiles.get(key);
        if(!glyph){
          const em=emojiDefs.has(unit);
          const source=em?emojiSprite(unit,size):plainRaster(unit,{...w,font},size,limit,'',true);
          glyph=nearest(source,target,size);
          if(!em&&size*target<=4096)memo(unitTiles,key,glyph,64);
        }
        b.drawImage(glyph,left,y);
      }
      if(elapsed===null)break;
      x+=period;
    }
  }
  function linePlan(t,w,width,height){
    const font=textFont(w),gap=w.lineGap||0;
    let size=textHeight(w,height,512);
    const minimum=(w.textSizing||'fit')==='fit'?Math.min(size,w.minFont||1):size;
    while(true){
      const lines=[];
      for(const paragraph of t.replaceAll('\r','').split('\n')){
        let line='';
        if(w.wrapText){
          for(const word of paragraph.match(/\S+\s*|^\s+/gu)||[]){
            if(line&&runWidth(line+word,w,font,size)>width){lines.push(line.trimEnd());line='';}
            line+=word;
          }
        }else line=paragraph;
        lines.push(line);
      }
      const used=lines.length*(size+gap)-gap;
      let wide=Math.max(...lines.map(line=>runWidth(line,w,font,size)));
      if(lines.length===1&&(w.textSizing||'fit')==='fit'){
        const reference=sizeReference(lines[0],w);
        if(reference!==lines[0]&&size!==5)wide=Math.max(wide,runWidth(reference,w,font,size));
      }
      if(size<=minimum||used<=height&&wide<=width){size=snapHeight(w,size);return {lines,size,used:lines.length*(size+gap)-gap};}
      size=Math.max(minimum,size>5?5:1,Math.min(size-1,Math.floor((height+gap)/lines.length)-gap,Math.floor(width*size/wide)));
    }
  }
  function plainText(c,t,w){
    if(t.includes('\n')||w.wrapText||w.verticalAlign&&w.verticalAlign!=='middle'){
      const {lines,size,used}=linePlan(t,w,c.width,c.height);
      if(w._metrics){w._metrics.height=size;if(used>c.height)w._metrics.clipped=true;}
      let y=w.verticalAlign==='top'?0:w.verticalAlign==='bottom'?c.height-used:Math.floor((c.height-used)/2);
      for(const line of lines){
        if(y>=c.height)break;
        if(line&&y+size>0){
          const row=surface(c.width,size);
          plainText(row,line,{...w,textSizing:'height',fontSize:size,verticalAlign:'middle',wrapText:false});
          ctx(c).drawImage(row,0,y);
        }
        y+=size+(w.lineGap||0);
      }
      return;
    }
    if(styledSpacing(w)){paintSpaced(c,t,w);return;}
    if(hasEmoji(t)){paintMixed(c,t,w);return;}t=normalizeEmoji(t);
    const font=textFont(w);let size=textHeight(w,c.height);
    while(size>(w.minFont||1)&&(w.textSizing||'fit')==='fit'){
      const actual=plainMeasure(t,font,size)[0],measured=Math.max(actual,plainMeasure(sizeReference(t,w),font,size)[0]);
      if(measured<=c.width||(size===5&&actual<=c.width))break;
      size=Math.max(w.minFont||1,size>5?5:1,Math.min(size-1,Math.floor(size*c.width/measured)));
    }
    size=snapHeight(w,size);
    if(w._metrics){
      w._metrics.height=size;
      if(size>c.height||((w.textSizing||'fit')!=='fit'||size===(w.minFont||1))&&plainMeasure(t,font,size)[0]>c.width)w._metrics.clipped=true;
    }
    const limit=w.textSizing==='height'&&w.fontSize?Math.max(c.width,Math.min(16384,Math.floor(262144/size))):c.width;
    const base=plainRaster(t,{...w,font},size,limit,'',(w.textSizing||'fit')!=='fit'),x=w.align==='left'?0:w.align==='right'?c.width-base.width:Math.floor((c.width-base.width)/2);ctx(c).drawImage(base,x,Math.floor((c.height-base.height)/2));
  }
  function icon(c,w,weather){
    const name=condition(weather.code,weather.isDay)[1],base=surface(16,16),d=ctx(base);
    function ellipse(x,y,ww,hh,color){d.fillStyle=color;d.beginPath();d.ellipse(x+ww/2,y+hh/2,ww/2,hh/2,0,0,Math.PI*2);d.fill();}
    if(['sun','partly'].includes(name)){
      ellipse(5,2,7,7,w.accent);d.fillStyle=w.accent;for(const [x,y] of [[8,0],[8,10],[3,5],[13,5],[3,0],[12,0],[3,9],[12,9]])d.fillRect(x,y,1,1);
    }
    if(name==='moon'){ellipse(3,1,11,12,w.accent);d.globalCompositeOperation='destination-out';ellipse(7,0,9,10,w.color);d.globalCompositeOperation='source-over';}
    if(['partly','cloud','rain','snow','storm','fog'].includes(name)){
      ellipse(1,6,8,7,w.color);ellipse(5,4,8,9,w.color);ellipse(9,7,7,6,w.color);d.fillStyle=w.color;d.fillRect(4,9,9,4);
    }
    d.fillStyle=w.accent;if(['rain','snow'].includes(name))for(const x of [3,8,13]){d.fillRect(x,14,1,1);d.fillRect(x-1,15,1,1);}
    if(name==='fog')d.fillRect(2,14,12,1);
    if(name==='storm'){d.beginPath();[[8,10],[5,14],[8,14],[6,15],[11,12],[8,12]].forEach(([x,y],i)=>i?d.lineTo(x,y):d.moveTo(x,y));d.fill();}
    if(name==='unknown')paintText(base,'?',{...w,font:'pixel',fontSize:0});
    const size=Math.max(1,Math.floor(Math.min(c.width,c.height)));ctx(c).drawImage(base,Math.floor((c.width-size)/2),Math.floor((c.height-size)/2),size,size);
  }
  function sportsText(w,scores,timezone){
    const entries=[];
    for(const league of w.leagues||['nfl']){
      const label=league.toUpperCase();if(!Object.hasOwn(scores,league)){entries.push(label+' · ESPN UNAVAILABLE');continue;}
      const selected=new Set(w.teams?.[league]||[]),picks=new Set(w.selectedGames?.[league]||[]),filtered=selected.size||picks.size||w.includeLive,seen=new Set();
      const games=scores[league].filter(g=>{if(filtered&&!(selected.has(g.home.id)||selected.has(g.away.id)||picks.has(g.id)||(w.includeLive&&g.state==='in')))return false;if(g.id&&seen.has(g.id))return false;if(g.id)seen.add(g.id);return true;});
      if(!games.length){const message=w.includeLive&&!selected.size&&!picks.size?'NO LIVE GAMES RIGHT NOW':picks.size||w.includeLive?'NO LIVE OR SELECTED GAMES IN CURRENT SCOREBOARD':'NO GAMES IN CURRENT SCOREBOARD'+(selected.size?' FOR SELECTED TEAMS':'');entries.push(label+' · '+message);}
      for(const g of games.slice(0,40)){
        if(g.state==='pre'){
          let when=g.detail;try{const p=parts(Date.parse(g.date),timezone);when=p.weekday.slice(0,3)+' '+pad(p.month)+'/'+pad(p.day)+' '+(p.hour%12||12)+':'+pad(p.minute)+(p.hour<12?'AM':'PM');}catch(_){}
          entries.push(label+' '+(w.sportsNames==='name'?g.away.name:g.away.abbreviation)+' @ '+(w.sportsNames==='name'?g.home.name:g.home.abbreviation)+' · '+when);
        }else entries.push(label+' '+(w.sportsNames==='name'?g.away.name:g.away.abbreviation)+' '+g.away.score+' - '+(w.sportsNames==='name'?g.home.name:g.home.abbreviation)+' '+g.home.score+' · '+(g.stale?'STALE':g.detail));
      }
    }
    if(w.text)entries.unshift(w.text);return entries.join('   |   ').slice(0,6000);
  }
  function scoreboardGame(w,scores,at=Date.now()/1000){
    scores=scores._delayed?.[w.id]||scores;
    const games=scores[w.scoreboardLeague||'nfl']||[];
    if(w.scoreboardGame)return games.find(g=>g.id===w.scoreboardGame);
    const choices=games.filter(g=>!g.withdrawn&&(!w.scoreboardTeam||[g.home.id,g.away.id].includes(w.scoreboardTeam))),time=g=>Date.parse(g.date)/1000||0;
    const live=choices.find(g=>g.state==='in');if(live)return live;
    const recent=choices.filter(g=>g.state==='post'&&((at-(g.finalAt||time(g))>=0&&at-(g.finalAt||time(g))<86400)||(!g.finalAt&&time(g)>at))).sort((a,b)=>(b.finalAt||time(b))-(a.finalAt||time(a)));if(w.scoreboardTeam&&recent.length)return recent[0];
    return choices.filter(g=>g.state==='pre').sort((a,b)=>time(a)-time(b))[0]||recent[0];
  }
  function selectedSportsGames(w,league,scores){const teams=new Set(w.teams?.[league]||[]),picks=new Set(w.selectedGames?.[league]||[]),filtered=teams.size||picks.size||w.includeLive,seen=new Set();return (scores[league]||[]).filter(g=>{if(filtered&&!(teams.has(g.home.id)||teams.has(g.away.id)||picks.has(g.id)||(w.includeLive&&g.state==='in')))return false;if(g.id&&seen.has(g.id))return false;if(g.id)seen.add(g.id);return true;});}
  function sportsParts(w,scores,timezone){
    const parts=[];let used=0,first=true;
    const text=value=>{value=Array.from(value).slice(0,Math.max(0,6000-used)).join('');used+=Array.from(value).length;if(value)parts.push({text:value});};
    if(w.text){text(w.text);first=false;}
    for(const league of w.leagues||['nfl']){
      const games=selectedSportsGames(w,league,scores);
      if(!games.length){if(!first)text('   |   ');text(sportsText({...w,leagues:[league],text:''},scores,timezone));first=false;}
      for(const g of games.slice(0,40)){if(used>=6000)break;if(!first)text('   |   ');first=false;text(league.toUpperCase()+' ');
        [g.away,g.home].forEach((side,i)=>{parts.push({league,team:side.id});const label=w.sportsNames==='name'?side.name:side.abbreviation;text(' '+label+(g.state!=='pre'?' '+side.score:'')+(i===0?(g.state==='pre'?' @ ':' - '):''));});
        const message=sportsText({...w,leagues:[league],text:'',teams:{},selectedGames:{[league]:[g.id]},includeLive:false},{[league]:[g]},timezone);text(' · '+message.split(' · ').at(-1));
      }
    }return parts;
  }
  function logoTargets(config,scores){
    const result=new Map();
    const add=(league,team)=>{if(result.size<64)result.set(league+'_'+team,{league,team});};
    for(const w of config.widgets){
      if(!w.hidden&&w.type==='countdown'&&w.countdownPreset==='newyear'&&w.newYearLeague&&w.newYearTeam)
        add(w.newYearLeague,w.newYearTeam);
    }
    for(const w of config.widgets){
      if(w.type==='scoreboard'&&w.scoreboardLogos!==false){
        const game=scoreboardGame(w,scores);
        if(game){add(w.scoreboardLeague,game.away.id);add(w.scoreboardLeague,game.home.id);}
        else{
          const team=scores._teams?.[w.scoreboardLeague]?.[w.scoreboardTeam]||w.scoreboardProfile;
          if(team)add(w.scoreboardLeague,team.id);
        }
      }else if(w.type==='ticker'&&w.source==='espn'&&w.sportsLogos){
        for(const league of w.leagues||['nfl'])for(const game of selectedSportsGames(w,league,scores).slice(0,40)){
          add(league,game.away.id);add(league,game.home.id);
        }
      }
    }
    return [...result.values()];
  }
  const sportsLogos=new Map(),logoLoads=new Map(),richLayouts=new Map();
  function sportsLogoKey(config,scores,available){return JSON.stringify(logoTargets(config,scores).map(t=>[t.league,t.team,available[t.league+'_'+t.team]||'']));}
  // The FPP web UI shares PHP workers with these image requests. Let
  // the picker and preview share a maximum of two at once per editor.
  const logoQueue=[],badgeImages=new Map();
  let loadingLogos=0,previewLogos=new Set();
  function pumpLogos(){
    while(loadingLogos<2&&logoQueue.length){
      const job=logoQueue.shift();
      if(!job.clients.some(wanted=>wanted())){
        logoLoads.delete(job.id);job.resolve(null);continue;
      }
      loadingLogos++;
      const image=new Image();
      function done(value){
        loadingLogos--;logoLoads.delete(job.id);
        if(value)memo(badgeImages,job.id,value,32);
        job.resolve(value);pumpLogos();
      }
      image.onload=()=>done(image);image.onerror=()=>done(null);
      image.src=API+'page=team-logo.php&league='+encodeURIComponent(job.league)+'&team='+encodeURIComponent(job.team)+'&v='+encodeURIComponent(job.version);
    }
  }
  function teamImage(league,team,version,wanted){
    const key=league+'_'+team,id=key+':'+version,existing=sportsLogos.get(key);
    if(existing?.[0]===id)return Promise.resolve(existing[1]);
    if(badgeImages.has(id))return Promise.resolve(badgeImages.get(id));
    let job=logoLoads.get(id);
    if(job){job.clients.push(wanted);return job.promise;}
    job={id,league,team,version,clients:[wanted]};
    job.promise=new Promise(resolve=>{job.resolve=resolve;});
    logoLoads.set(id,job);logoQueue.push(job);pumpLogos();
    return job.promise;
  }
  async function loadSportsLogos(config,scores,available){
    const targets=logoTargets(config,scores);
    previewLogos=new Set(targets.map(t=>t.league+'_'+t.team+':'+available[t.league+'_'+t.team]));
    await Promise.all(targets.map(async({league,team})=>{
      const key=league+'_'+team,version=available[key],id=key+':'+version;
      if(!version||sportsLogos.get(key)?.[0]===id)return;
      const wanted=()=>previewLogos.has(id),image=await teamImage(league,team,version,wanted);
      if(image&&wanted())memo(sportsLogos,key,[id,image],64);
    }));
  }
  function teamLogo(league,team){return sportsLogos.get(league+'_'+team);}
  function richSportsTicker(c,w,scores,timezone,elapsed){
    const parts=sportsParts(w,scores,timezone);let style=w;
    if(w.textMotion?.startsWith('scroll'))style={...w,textMotion:'none',speed:w.motionSpeed||10,gap:w.motionGap??24,direction:w.textMotion==='scrollRight'?'right':'left'};
    textEffects(c,style,target=>{
      const height=textHeight(style,target.height,512),font=textFont(style),key=JSON.stringify([parts,font,height]);let line=richLayouts.get(key);
      if(w._metrics)w._metrics.height=height;
      if(!line){const chunks=[];let x=0;for(const part of parts){if(Object.hasOwn(part,'text')){const layout=tickerLayout(part.text,{...style,font,fontSize:height},height);chunks.push(...layout.chunks.map(chunk=>({text:chunk.value,start:x+chunk.start,width:chunk.width,reference:part.text,maxWidth:layout.maxWidth})));x+=layout.total;}else{chunks.push({...part,start:x,width:height+2});x+=height+2;}}line={chunks,total:Math.max(1,x)};memo(richLayouts,key,line,16);}
      const period=line.total+(style.gap??24),offset=Math.floor(Math.max(0,elapsed)*(style.speed||10))%period,b=ctx(target);let x=style.direction==='right'?offset-period:-offset;
      while(x<target.width){for(let i=firstChunk(line.chunks,x);i<line.chunks.length;i++){const part=line.chunks[i],left=x+part.start;if(left>=target.width)break;if(left+part.width<=0)continue;let strip=null;if(Object.hasOwn(part,'text'))strip=tickerStrip(part.text,{...style,font,fontSize:height},height,part.maxWidth,part.reference);else{const entry=teamLogo(part.league,part.team);if(entry)strip=imageRaster('team:'+entry[0],0,entry[1],0,0,entry[1].width,entry[1].height,height,height,'contain');}if(strip)b.drawImage(strip,left,Math.floor((target.height-strip.height)/2));}x+=period;}
    });
  }
  function gameStatus(g){if(g.state==='post')return 'FINAL';const detail=g.detail||'',clock=g.clock||'',stopped=['HALFTIME','INTERMISSION','END','DELAY','SUSPEND','POSTPON','CANCEL'].some(word=>detail.toUpperCase().includes(word));return g.state==='in'&&clock&&!detail.includes(clock)&&!stopped?(detail+' '+clock).trim():detail||(g.state==='in'?'LIVE':'UPCOMING');}
  const scoreboardParts=['team','status','start','matchup','meta'];
  function scoreTextStyle(w,part){
    const styles=w.scoreboardText||{},parent={away:'team',home:'team',winner:'status',awayTimeouts:'timeouts',homeTimeouts:'timeouts'}[part];
    return {font:'pixel',fontSize:0,color:part==='down'&&w.scoreboardLayout==='adaptive'?'#ff525c':'#dce3ec',align:'center',visible:true,fontRendering:'crisp',
      ...(!styles[part]||!['away','home'].includes(part)?styles[parent]:{}),...styles[part]};
  }
  function customFooter(w){
    return ['start','matchup','meta'].some(k=>w.scoreboardText?.[k]?.text||w.scoreboardText?.[k]?.visible===false);
  }
  function gameStrip(w,g,width,height){
    if(!g||w.scoreboardLayout!=='adaptive'||(w.scoreboardInfo||'auto')!=='auto'||width<96||height<48||w.scoreboardDetails===false)return '';
    if(customFooter(w))return '';
    const live=g.state==='in';
    if(live&&['nfl','ncaaf'].includes(w.scoreboardLeague)&&!w.scoreboardLivePeriods)return 'drive';
    if((g.state==='post'?w.scoreboardPeriods!==false:live&&w.scoreboardLivePeriods)&&(g.away.lines?.length||g.home.lines?.length))return 'table';
    return g.state==='post'?'result':'';
  }
  function footballPreviewIssue(w){
    if(!w||w.type!=='scoreboard'||!['nfl','ncaaf'].includes(w.scoreboardLeague))return 'Select an NFL or college football scoreboard.';
    if(w.hidden)return 'Show this scoreboard layer to preview plays.';
    if(w.w<96||w.h<48)return 'Enlarge this scoreboard to at least 96 × 48 pixels.';
    if(w.scoreboardLayout!=='adaptive'||(w.scoreboardInfo||'auto')!=='auto'||w.scoreboardDetails===false)return 'Choose Use automatic game stats in Layout.';
    if(customFooter(w))return 'Choose Restore automatic stats in Layout to use the play strip.';
    if(w.scoreboardLivePeriods)return 'Turn off Table of quarters in Layout to make room for plays.';
    if(w.scoreboardReplay===false)return 'Turn on Animate new plays in Layout to preview the field.';
    return '';
  }
  function kickoffCells(w,g,styles,width,pad,base){
    const network=g.info?.broadcast,gap=4*pad;
    if(!network||(w.scoreboardStartZone||'panel')!=='panel')return null;
    for(const size of new Set([base,Math.max(7,Math.floor(base*3/4)),Math.max(7,Math.floor(base/2)),7,6,5])){
      const [a,b]=[[styles.start,'08/28 10:58P'],[styles.meta,network]].map(([s,text])=>runWidth(text,s,textFont(s),s.fontSize||size));
      const left=Math.floor((width-a-b-gap)/2);
      if(left>=pad)return {start:[left,a],meta:[left+a+gap,b]};
    }
    return null;
  }
  function scoreboardGeometry(w,width,height,g=null){
    const pad=Math.max(1,Math.floor(height/64)),base=Math.max(7,Math.floor(height*7/64)),styles=Object.fromEntries(scoreboardParts.map(k=>[k,scoreTextStyle(w,k)])),wanted=k=>styles[k].fontSize||base,rows=[];
    const footer={};let foot=0,kickoff=null;
    if(w.scoreboardDetails!==false&&w.scoreboardLayout!=='compact'&&height>=40){
      let groups=[['start','matchup'],['meta']];
      if(g?.state==='pre'&&w.scoreboardLayout==='adaptive'&&['auto','broadcast'].includes(w.scoreboardInfo||'auto')&&!customFooter(w)){
        kickoff=kickoffCells(w,g,styles,width,pad,base);
        groups=kickoff?[['start','meta'],['matchup']]:[['start'],['meta'],['matchup']];
      }
      for(const group of groups){
        const keys=group.filter(k=>styles[k].visible);
        if(keys.length)rows.push([keys,Math.max(...keys.map(wanted))]);
      }
    }
    if(rows.length){
      const available=Math.max(rows.length,Math.floor(height/2)-1-pad*(rows.length+1)),total=rows.reduce((n,row)=>n+row[1],0);
      const heights=rows.map(([,h])=>Math.min(h,Math.max(1,Math.floor(h*available/total))));
      foot=1+pad*(rows.length+1)+heights.reduce((n,h)=>n+h,0);
      let y=height-foot+1+pad;
      rows.forEach(([keys],r)=>{
        keys.forEach((key,i)=>{
          const left=Math.floor(width*i/keys.length)+pad,right=Math.floor(width*(i+1)/keys.length)-pad;
          const [x,span]=kickoff?.[key]||[left,right-left];
          footer[key]=[x,y,Math.max(1,span),heights[r]];
        });
        y+=heights[r]+pad;
      });
    }
    const ribbon=w.scoreboardLayout==='broadcast'&&w.scoreboardDetails!==false&&height>=54&&width>=104;
    const strip=gameStrip(w,g,width,height);
    if(ribbon||strip==='table')foot=1+4*pad+3*base;
    if(strip==='drive')foot=1+3*pad+2*base;
    if(strip==='result')foot=w.scoreboardWinner!==false&&(g.away.winner||g.home.winner)&&styles.status.visible&&scoreTextStyle(w,'winner').visible?1+2*pad+base:0;
    if(strip)for(const k in footer)delete footer[k];
    const above=w.scoreboardTopClock??(w.scoreboardLayout==='broadcast');
    const body=height-foot,side=Math.max(1,Math.floor(width*27/100)),middle=width-2*side,teamH=styles.team.visible&&height>=24?Math.min(wanted('team'),Math.max(1,Math.floor(body/3))):0,statusH=styles.status.visible&&height>=32?Math.min(wanted('status'),Math.max(1,Math.floor(body/3))):0;
    return {strip,pad,body,side,footer,teamH,statusH,ribbon,logo:Math.max(1,Math.min(side-2*pad,body-teamH-4*pad)),score:[side+pad,3*pad+(above?statusH:0),Math.max(1,middle-2*pad),Math.max(1,body-5*pad-statusH)],status:[side+pad,above?pad:body-pad-statusH,Math.max(1,middle-2*pad),statusH]};
  }
  function scoreLabelPlan(text,w,part,width,height,fallback='',minSize=7){
    if(['away','home','status'].includes(part)&&width<32)minSize=5;
    const style=scoreTextStyle(w,part);let size=Math.min(style.fontSize||height,height);
    if((style.textSizing||'height')==='height'&&!style.fontSize&&!['scrollOverflow','scrollLeft','scrollRight'].includes(style.textMotion)){const minimum=Math.min(minSize,height);while(size>minimum&&runWidth(text,style,textFont(style),size)>width)size=Math.max(minimum,Math.min(size-1,Math.floor(size*width/runWidth(text,style,textFont(style),size))));if(fallback&&runWidth(text,style,textFont(style),size)>width)text=fallback;if(runWidth(text,style,textFont(style),size)>width){let shortened=text;while(shortened&&runWidth(shortened+'..',style,textFont(style),size)>width)shortened=Array.from(shortened).slice(0,-1).join('');text=shortened?shortened+'..':'';}}
    return {text,style:{...w,...style,fontSize:Math.max(1,size),textSizing:style.textSizing||'height',textDepth:style.textDepth||0,textMotion:style.textMotion||'none',textEffect:style.textEffect||'none'}};
  }
  const defaultPages={pre:['broadcast','weather','city','records','rankings'],
    in:['down','periods','lastScore','shots','hits','rebounds','assists'],
    post:['periods','lastScore','hits','shots','records','attendance']};
  function periodName(g,league,n){
    if(!Number.isInteger(n)||n<=0)return '';
    if(league==='mlb')return 'I'+n;
    const limit=g.info?.regulation||(league==='nhl'?3:4),detail=(g.detail||'').toUpperCase();
    if(n<=limit)return (league==='nhl'?'P':'Q')+n;
    if(league==='nhl'&&n===g.period&&(detail.includes('SHOOTOUT')||detail.split('/').includes('SO')||detail.startsWith('SO ')))return 'SO';
    return 'OT'+(n>limit+1?n-limit:'');
  }
  function scoreboardStatus(g,league){
    if(g.stale&&g.state==='in')return 'STALE';
    const detail=gameStatus(g),stopped=['HALFTIME','INTERMISSION','END','DELAY','SUSPEND','POSTPON','CANCEL'].some(word=>detail.toUpperCase().includes(word));
    if(g.state==='pre')return stopped?detail:'UPCOMING';
    if(league==='mlb')return g.detail||(g.state==='post'?'FINAL':'LIVE');
    const prefix=periodName(g,league,g.period);
    if(g.state==='post'&&(prefix.startsWith('OT')||prefix==='SO'))return 'FINAL/'+prefix;
    if(g.state==='in'&&!stopped&&prefix){
      if(prefix==='SO')return prefix;
      if(g.clock)return prefix+' '+g.clock;
    }
    return detail;
  }
  function gameMessage(w,g,data){
    const tokens={league:w.scoreboardLeague.toUpperCase()};
    for(const [key,val] of Object.entries(data))if(val!==''&&val!=null)tokens[key.toLowerCase()]=val;
    for(const key of ['away','home']){
      const team=g[key];
      tokens[key+'team']=team.abbreviation;
      if(g.state!=='pre'&&team.score!=null&&!['?',''].includes(team.score))tokens[key+'score']=team.score;
      if(team.record)tokens[key+'record']=team.record;
      if(team.rank)tokens[key+'rank']=team.rank;
    }
    if([...w.scoreboardMessage.matchAll(/\{([A-Za-z0-9_]+)\}/g)].some(m=>!Object.hasOwn(tokens,m[1].toLowerCase())))return '';
    return Array.from(expand(w.scoreboardMessage,tokens).trim()).slice(0,240).join('');
  }
  const venueClocks=new Map();
  function venueClock(w,ms,tz){
    const key=JSON.stringify([tz,Math.floor(ms/60000),w.scoreboardVenueClock]);
    if(venueClocks.has(key))return venueClocks.get(key);
    const p=parts(ms,tz),ampm=p.hour<12?'AM':'PM',hour=String(p.hour%12||12),hour24=pad(p.hour),minute=pad(p.minute);
    let zone=new Intl.DateTimeFormat('en-US',{timeZone:tz,timeZoneName:'short'}).formatToParts(ms).find(v=>v.type==='timeZoneName')?.value;
    if(!['EST','EDT','CST','CDT','MST','MDT','PST','PDT','AKST','AKDT','HST','UTC'].includes(zone)){
      const offset=Date.UTC(p.year,p.month-1,p.day,p.hour,p.minute)/60000-Math.floor(ms/60000);
      zone=offset?'UTC'+(offset>0?'+':'-')+pad(Math.floor(Math.abs(offset)/60))+':'+pad(Math.abs(offset)%60):'UTC';
    }
    const time=w.scoreboardVenueClock==='24'?hour24+':'+minute:hour+':'+minute+(w.scoreboardVenueClock==='ampm'?' '+ampm:ampm[0]);
    return memo(venueClocks,key,{date:pad(p.month)+'/'+pad(p.day),time,zone,hour,hour24,minute,ampm},64);
  }
  function venueTimes(w,g,at){
    const tz=g.info?.zone;if(!tz)return {};
    const suffix=w.scoreboardHideZone?'':' {zone}';
    const format=w.scoreboardVenueFormat||((w.scoreboardVenueDate?'{date} ':'')+'{time}'+suffix);
    const result={};
    try{
      result.local=Array.from(expand(format,venueClock(w,+at,tz)).trim()).slice(0,120).join('');
      if(/Z$|[+-]\d\d:\d\d$/.test(g.date)&&Number.isFinite(Date.parse(g.date))){
        const kickoff=venueClock(w,Date.parse(g.date),tz);
        result.shortStart=expand('{date} {time}',kickoff);
        result.venueStart=expand('{date} {time}'+suffix,kickoff);
      }
    }catch(_){/* Leave the unavailable fields unset. */}
    return result;
  }
  function venueWeather(w,info,state){
    if(w.scoreboardHideWeather||(!info.weather&&info.tempF==null))return '';
    const temp=info.tempF==null?'':w.scoreboardCelsius?Math.round((info.tempF-32)*5/9)+'C':info.tempF+'F';
    const values={temp,condition:info.weather||'',city:info.city||''};
    for(const [field,key,unit] of [['windMph','wind','MPH'],['humidity','humidity','%'],['rainMm','rain','MM'],['chance','chance','%']]){
      values[key]=info[field]==null?'':info[field]+unit;
    }
    const text=Array.from(expand(w.scoreboardWeatherFormat||'{temp} {condition}',values).trim()).slice(0,100).join('');
    return text?(info.weatherStale?'STALE ':'')+(state==='pre'?'FCST ':'')+(info.indoor?'OUTSIDE ':'')+text:'';
  }
  function sectionText(w,g,template,value){
    if(!template)return value;
    const data={value,league:w.scoreboardLeague.toUpperCase(),clock:g?.clock||'',
      period:g?.period||'',status:g?scoreboardStatus(g,w.scoreboardLeague):''};
    for(const side of ['away','home']){
      const team=g?.[side]||{};
      for(const [token,key] of Object.entries({team:'abbreviation',name:'name',record:'record',score:'score'})){
        data[side+token]=key==='score'&&g?.state==='pre'?'':team[key]??'';
      }
    }
    for(const [,key] of template.matchAll(/\{([a-zA-Z0-9_]+)\}/g)){
      if(key.toLowerCase().endsWith('score')&&['','?',undefined].includes(data[key.toLowerCase()]))return value;
    }
    return expand(template,data);
  }
  function possession(w,g){
    const team=[g.away,g.home].find(t=>t.id&&t.id===g.info?.possession);
    if(!team)return '';
    function token(key,value){
      const part=w.scoreboardText?.[key];
      return part?.visible===false?'':sectionText(w,g,part?.text,value);
    }
    return (token('holder',team.abbreviation)+' '+token('ball','BALL')).trim();
  }
  function tickingGame(w,g,at){
    if(!g||g.state!=='in'||w.scoreboardLeague==='mlb'||!(w.scoreboardTicks??(w.scoreboardLayout==='broadcast'))||
       !g.observedAt||g.timeout||g.clockHeld||g.info?.clockRunning===false||
       /HALFTIME|INTERMISSION|END|DELAY|SUSPEND|POSTPON|CANCEL|TIME\s*OUT|BREAK|SHOOTOUT|STOPPED|FINAL/i.test(g.detail))return g;
    const m=/^([0-9]{1,2}):([0-5][0-9])$/.exec(g.clock);
    const age=Math.floor(at)-Math.floor(g.observedAt)-(w.scoreboardStreaming?w.scoreboardDelay||0:0);
    if(!m||age<=0)return g;
    const seconds=Math.max(0,60*Number(m[1])+Number(m[2])-Math.min(age,15)),clock=Math.floor(seconds/60)+':'+pad(seconds%60);
    return {...g,clock,detail:(g.detail||'').replaceAll(g.clock,clock),estimated:true};
  }
  function fieldPosition(g){
    const yard=g.info?.yard||'';
    if(yard==='50')return 50;
    const m=/^([A-Z0-9]{1,12})\s+([0-9]{1,2})$/.exec(yard.toUpperCase());
    if(!m||+m[2]>50)return null;
    if(m[1]===g.away.abbreviation.toUpperCase())return +m[2];
    if(m[1]===g.home.abbreviation.toUpperCase())return 100-Number(m[2]);
    return null;
  }
  function broadcast(c,w,g,layout,label,at,timezone){
    const b=ctx(c),width=c.width,height=c.height,{body,pad}=layout,league=w.scoreboardLeague,info=g.info||{};
    const unit=Math.max(7,Math.floor(height*7/64)),step=unit+pad,top=body+1+pad,split=Math.floor(width*59/100);
    const fill=(x,y,ww,hh,color)=>{b.fillStyle=color;b.fillRect(x,y,ww,hh);};
    fill(0,body,width,height-body,'#101c31');fill(0,body,width,1,'#5c7993');fill(split,body+1,1,height-body-1,'#47607c');
    const count=league==='nhl'?3:league==='mlb'?9:4;
    const n=Math.min(count,Math.max(3,Math.floor((split-unit-3*pad)/(2*unit)))),left=unit+3*pad;
    let last=Math.max(n,Math.min(20,g.period||g.away.lines?.length||0));
    if(league==='mlb')last=Math.max(n,Math.min(last+Math.floor(n/2),Math.max(count,last)));
    for(const [r,key] of ['periods','awayPeriods','homePeriods'].entries()){
      const y=top+r*step,t=r===1?g.away:r===2?g.home:null;
      if(t){
        fill(0,y,left-2*pad,unit,t.color||'#303947');
        const entry=w.scoreboardLogos!==false&&teamLogo(league,t.id);
        if(entry)b.drawImage(imageRaster('team:'+entry[0],0,entry[1],0,0,entry[1].width,entry[1].height,unit,unit,'contain'),pad,y);
        else label(t.abbreviation.slice(0,1),[pad,y,unit,unit],'team');
      }
      for(let j=0;j<n;j++){
        const num=last-n+1+j,x=left+Math.floor(j*(split-left)/n),right=left+Math.floor((j+1)*(split-left)/n);
        if(num===g.period&&g.state==='in')fill(x,y,right-x,unit,'#215477');
        label(t?String(t.lines?.[num-1]??'-'):periodName(g,league,num),[x,y,right-x-pad,unit],key);
      }
    }
    const x=split+2*pad,span=width-x-pad,values=scoreFooter(w,g,at,'',timezone);
    if(g.state==='post'){
      label(values.start,[x,top,span,unit],'start');
      label(info.broadcast||league.toUpperCase(),[x,top+step,span,unit],'meta');
      label(info.city||'',[x,top+2*step,span,unit],'matchup');return;
    }
    const down=info.down||(info.downNumber&&info.distance!=null?info.downNumber+' & '+info.distance:'');
    label(possession(w,g)||(!info.possession?values.start:''),[x,top,span,unit],'start');
    label(w.scoreboardInfo&&w.scoreboardInfo!=='auto'?values.meta:down||info.yard||(/^(P1|Q1|I1) /.test(values.meta)?'':values.meta),[x,top+step,span,unit],'down');
    const y=top+2*step,pos=['nfl','ncaaf'].includes(league)&&w.scoreboardField!==false?fieldPosition(g):null;
    if(pos===null)label(values.matchup.startsWith('TO ')?values.matchup:info.yard||'',[x,y,span,unit],'timeouts');
    else{
      fill(x,y,span,unit,'#12614e');
      for(let j=1;j<10;j++)fill(x+Math.floor(j*(span-1)/10),y,1,j===5?unit:Math.floor(unit/3)+1,'#8dd6aa');
      fill(x+Math.floor(pos*(span-1)/100)-Math.floor(pad/2),y,pad+1,unit,'#ffda46');
    }
  }
  function scoreFooter(w,g,at,start,timezone='UTC'){
    const a=g.away,b=g.home,league=w.scoreboardLeague,state=g.state,info=g.info||{};
    let matchup=a.abbreviation+' VS '+b.abbreviation,meta=league.toUpperCase()+(state==='in'?' LIVE':state==='post'?' FINAL':' NEXT GAME');
    const classic=!w.scoreboardLayout||w.scoreboardLayout==='classic',mode=w.scoreboardStartZone||'panel';
    if(classic&&mode==='panel')return {start,matchup,meta};
    const times=venueTimes(w,g,at);
    if(mode==='venue')start=times.shortStart??(times.local==null?'ZONE TBD':'START TBD');
    if(mode==='both'&&state==='pre'&&times.venueStart)return {start,matchup,meta:'AT '+times.venueStart};
    if(classic)return {start,matchup,meta};
    const data={status:scoreboardStatus(g,league),matchup,venue:info.venue,city:info.city,broadcast:info.broadcast,
                weather:venueWeather(w,info,state),...times},pages=[];
    data.season=[info.season,info.opener?'OPENER':info.seasonType].filter(Boolean).join(' ');
    if(info.actualStart&&state!=='pre'){
      const local=parts(info.actualStart*1000,timezone);
      data.actualStart='START '+pad(local.hour)+':'+pad(local.minute);
    }
    data.rankings=[a,b].filter(t=>t.rank).map(t=>'#'+t.rank+' '+t.abbreviation).join(' ');
    if(info.attendance)data.attendance='ATT '+info.attendance.toLocaleString('en-US');
    if(a.record&&b.record)data.records=a.record+' / '+b.record;
    if(state!=='pre'){
      if(info.homeTimeouts!=null&&info.awayTimeouts!=null)data.timeouts='TO '+info.awayTimeouts+' - '+info.homeTimeouts;
      for(const t of [a,b])if(t.id&&t.id===info.possession)data.possession=possession(w,g);
      data.period=periodName(g,league,g.period);
      if(state==='in'&&league!=='mlb')data.clock=g.clock;
      data.down=info.down||(info.downNumber&&info.distance!=null?info.downNumber+' & '+info.distance:'');
      if(info.yard&&!data.down.includes(info.yard))data.down=(data.down+' '+info.yard).trim();
      if(info.redZone&&state==='in')data.redZone='RED ZONE';
      for(const key of ['lastPlay','lastScore'])if(info[key])data[key]=info[key];
      for(const [key,title] of [['rebounds','REB'],['assists','AST'],['fieldGoalsMade','FG']]){
        if(a[key]!=null&&b[key]!=null)data[key==='fieldGoalsMade'?'fieldGoals':key]=title+' '+a[key]+'-'+b[key];
      }
      if([info.balls,info.strikes,info.outs].every(x=>x!=null))data.counts='B'+info.balls+' S'+info.strikes+' O'+info.outs;
      if([a.hits,b.hits,a.errors,b.errors].every(x=>x!=null))data.hits='H '+a.hits+'-'+b.hits+' E '+a.errors+'-'+b.errors;
      if(a.shotsOnGoal!=null&&b.shotsOnGoal!=null)data.shots='SOG '+a.shotsOnGoal+'-'+b.shotsOnGoal;
      const n=Math.min(a.lines?.length||0,b.lines?.length||0),list=[],width=Math.max(1,Math.min(5,Math.floor(w.w/42)));
      for(let i=0;i<n;i++)if(a.lines[i]!=null&&b.lines[i]!=null)list.push(periodName(g,league,i+1)+' '+a.lines[i]+'-'+b.lines[i]);
      for(let end=list.length;end>0;end-=width)pages.push(list.slice(Math.max(0,end-width),end).join(' '));
      if(pages.length)data.periods=pages[0];
    }
    if(state==='in'){
      const prefixes={bases:'BASES ',shotClock:'SHOT ',batter:'AT BAT ',pitcher:'P '};
      for(const key of ['penalty','penaltyClock','batter','pitcher','bases','shotClock'])if(info[key]!=null)data[key]=(prefixes[key]||'')+info[key];
      for(const [key,title] of [['bonus','BONUS'],['emptyNet','EMPTY NET'],['powerPlay','POWER PLAY']])if(info[key])data[key]=title;
    }
    for(const [key,title] of [['fouls','FOULS'],['shootoutScore','SO']])if(a[key]!=null&&b[key]!=null)data[key]=title+' '+a[key]+'-'+b[key];
    if(w.scoreboardMessage)data.message=gameMessage(w,g,data);
    const summary=state!=='pre'&&info.scoringSummary?info.scoringSummary.split('|'):[];
    if(summary.length)data.scoringSummary=summary[Math.floor(+at/(1000*(w.scoreboardPageSeconds||4)))%summary.length];
    if(w.scoreboardInfo==='rotate'){
      const keys=w.scoreboardPages?.[state]||defaultPages[state]||[];
      const items=[...new Set(keys.flatMap(key=>key==='periods'?pages:key==='scoringSummary'?summary:[data[key]]).filter(Boolean))];
      if(items.length)meta=items[Math.floor(+at/(1000*(w.scoreboardPageSeconds||4)))%items.length];
      else if(w.missingInfo)meta=w.missingInfo;
    }
    let fields;
    if(state==='pre')fields=['broadcast','weather','city','records'];
    else if(state==='post'){
      const winner=[a,b].find(t=>t.winner);start=winner?winner.abbreviation+' WINS':'FINAL';
      fields=['periods','hits','shots','records'];
    }else{
      start=data.possession!=null?data.possession:data.counts||league.toUpperCase();matchup=data.timeouts||matchup;
      fields=['down','hits','shots','periods','city'];
    }
    if(w.scoreboardLayout==='stadium'&&state!=='pre')fields.unshift('periods');
    if(w.scoreboardInfo==='rotate')return {start,matchup,meta};
    if(w.scoreboardInfo&&w.scoreboardInfo!=='auto')fields=[w.scoreboardInfo];
    meta=fields.map(k=>data[k]).find(Boolean)||w.missingInfo||meta;
    return {start,matchup,meta};
  }
  function teamRows(w,team,timezone){
    let title=w.scoreboardWaitingTitle??'NEXT GAME';
    if(w.scoreboardCard==='season'&&!(w.scoreboardStreaming&&w.scoreboardDelay)){
      const year=team.season||'';
      if(team.seasonType)title=(year+' '+team.seasonType).trim();
      else if(year&&team.seasonComplete)title=year+' COMPLETE';
    }
    const stat=w.scoreboardStat||'record',at=stat==='record'?team.recordAt:team.profileAt;
    if(w.scoreboardCard==='club'&&team[stat]&&at&&!(w.scoreboardStreaming&&w.scoreboardDelay))try{
      const p=parts(at*1000,timezone),prefix=({rank:'#',previousRecord:'PREV ',conferenceRecord:'CONF '})[stat]||'';
      title=prefix+team[stat]+'  '+pad(p.month)+'/'+pad(p.day)+'/'+String(p.year).slice(-2);
    }catch(_){}
    return [title,team.scheduleUnavailable?w.scoreboardOfflineText||'Schedule unavailable':w.scoreboardWaitingText??'Schedule not announced'];
  }
  // Port of football.field. All coordinates stay inside the two-row drive footer.
  function footballStrip(c,w,g,layout,replay){
    const half=g.state==='in'&&!g.stale&&/\b(?:HALF[ -]?TIME|HT)\b/i.test(g.detail||'');
    const flagActive=replay?.game===g.id&&replay.play?.penalty&&w._elapsed-replay.sceneStart>=0&&w._elapsed-replay.sceneStart<replay.duration;
    const timeout=!flagActive&&!g.stale&&w.scoreboardTimeouts!==false&&g.timeout;
    if(!half&&!timeout&&(!replay||replay.game!==g.id||g.stale))return false;
    const age=w._elapsed-(replay?.sceneStart??0);
    if(!half&&!timeout&&!(age>=0&&age<replay.duration))return false;
    const {width,height}=c,b=ctx(c),top=layout.body+1,unit=Math.max(7,Math.floor(height*7/64));
    const bottom=height-unit-2,pad=Math.max(1,Math.floor(height/64)),zone=Math.max(4,Math.floor(width/14));
    function rect(x,y,a,h,color){if(a>0&&h>0){b.fillStyle=color;b.fillRect(x,y,a,h);}}
    function label(value,y,color,badge){
      let left=pad;
      if(badge){
        const team=[g.away,g.home].find(t=>t.abbreviation.toUpperCase()===badge);
        const entry=team&&w.scoreboardLogos!==false&&teamLogo(w.scoreboardLeague,team.id);
        if(entry){
          left=Math.max(pad,Math.floor((width-unit-2*pad-value.length*6*Math.max(1,Math.floor(unit/7)))/2));
          b.drawImage(imageRaster('team:'+entry[0],0,entry[1],0,0,entry[1].width,entry[1].height,unit,unit,'contain'),left,y);
          left+=unit+2*pad;
        }else value=badge+' '+value;
      }
      const box=surface(width-left-pad,unit);
      paintText(box,value,{font:'pixel',fontSize:0,textSizing:'fit',textEffect:'none',color,dimColor:'#000000',align:'center',type:'text',fontRendering:'crisp'});
      b.drawImage(box,left,y);
    }
    if(timeout&&!half){
      rect(0,top,width,bottom-top+1,'#543410');
      label(timeout,top+pad,'#ffe17c');
      const counts=['away','home'].filter(k=>g.info?.[k+'Timeouts']!=null).map(k=>g[k].abbreviation+' '+g.info[k+'Timeouts']);
      label(counts.length?'TO   '+counts.join('   '):'CLOCK STOPPED',height-unit-1,'#ffffff');
      return true;
    }
    if(half){
      rect(0,top,width,bottom-top+1,'#123849');
      label('2ND HALF KICK',top+pad,'#ffcf4a');
      label(g.receiver?g.receiver+(g.projected?' LIKELY RECEIVES':' RECEIVES'):'RECEIVER TBD',height-unit-1,'#ffffff');
      return true;
    }
    const xAt=v=>zone+Math.round((width-2*zone-1)*v/100);
    for(let i=0;i<10;i++){
      const x=xAt(i*10);
      rect(x,top,xAt((i+1)*10)-x,bottom-top+1,i%2?'#154a32':'#15553c');
      rect(x,top,1,bottom-top+1,i===0||i===5?'#a5d5bc':'#478c65');
      rect(xAt(i*10+5),bottom-pad,1,pad,'#cae4cf');
    }
    rect(xAt(100),top,1,bottom-top+1,'#a5d5bc');
    rect(0,top,zone,bottom-top+1,g.away.color||'#36496e');
    rect(width-zone,top,zone,bottom-top+1,g.home.color||'#36496e');
    const lead=replay.play.prior;
    const play=lead&&age<4?lead:replay.play,phase=lead&&age>=4?age-4:age;
    const {start,landing,end,title,detail,spot,arc}=play,y=bottom-2*pad,dest=landing??end;
    if(/^(FG |FIELD GOAL)/.test(title)&&(landing===0||landing===100)){
      const post=xAt(landing);
      for(const dx of [-2*pad,2*pad])rect(post+dx,top,pad,4*pad,'#ffdb4c');
      rect(post-2*pad,top+3*pad,5*pad,pad,'#ffdb4c');
      rect(post,top+3*pad,pad,bottom-top-3*pad+1,'#ffdb4c');
    }
    if(play.penalty){
      const flag=start==null?zone:Math.min(width-zone-4*pad,xAt(start));
      rect(Math.max(zone,flag),top+pad,pad,Math.max(1,bottom-top-pad),'#ffdc42');
      rect(Math.max(zone,flag),top+pad,Math.min(4*pad,width-zone-flag),2*pad,'#ffdc42');
    }
    if(dest!=null){
      function track(a,z,progress,lift,color){
        const steps=Math.max(1,Math.abs(xAt(z)-xAt(a)));let x,row;
        for(let j=0;j<=Math.floor(progress*steps);j++){
          const f=j/steps;
          x=xAt(a+(z-a)*f);row=y-Math.round(4*f*(1-f)*lift);
          if(j%(2*pad)===0)rect(x,row,pad,pad,color);
        }
        return [x,row];
      }
      const motionAge=play.penalty?Math.max(0,phase-2):phase;
      let [x,row]=track(start??dest,dest,Math.min(1,motionAge/2.2),arc&&start!=null&&start!==dest?Math.max(0,y-top-pad):0,play.penalty?'#ffdc42':'#d8f995');
      if(end!=null&&end!==dest&&motionAge>=2.2){
        rect(xAt(dest),top+pad,pad,y-top,'#ffffff');
        [x,row]=track(dest,end,Math.min(1,(motionAge-2.2)/1.6),0,'#7adfff');
      }
      rect(x-pad,row-pad,3*pad,3*pad,'#ff7c2c');
      rect(x-2*pad,row,5*pad,pad,'#ff7c2c');
      rect(x-pad,row,3*pad,pad,'#ffffff');
    }
    let caption;
    if(play.penalty){
      const pages=[title];
      if(detail&&detail!=='PENALTY'&&detail!==title){
        const words=detail.replace('ROUGHING THE ','ROUGHING ').replace('DEFENSIVE ','DEF ').replace('OFFENSIVE ','OFF ').split(/ +/);
        let row='';
        for(const word of words){if(row&&row.length+1+word.length>15){pages.push(row);row='';}row+=(row?' ':'')+word;}
        if(row)pages.push(row);
      }
      if(play.penaltyStatus)pages.push(play.penaltyStatus);
      if(play.penaltyExtra)pages.push(play.penaltyExtra);
      if(play.additionalFlags)pages.push(...play.additionalFlags);
      if(spot)pages.push('BALL '+spot);
      caption=pages[Math.min(Math.floor(Math.max(0,phase)/2),pages.length-1)];
    }else caption=phase<1.8?title:phase>=3.8&&play.finish?(play.finish+' '+spot).trim():phase>=4&&spot?title+'  '+spot:detail||title;
    label(caption,height-unit-1,play.penalty||phase<1.8?'#ffdc65':'#ffffff',phase<1.8&&play.badge);
    rect(0,height-1,Math.floor(width*(1-age/replay.duration)),1,'#539bbd');
    return true;
  }
  function paintStrip(c,w,g,layout,label,timestamp){
    const {pad,body,side,strip}=layout;
    if(body>=c.height)return;
    const {width,height}=c,b=ctx(c),unit=Math.max(7,Math.floor(height*7/64)),top=body+1+pad,step=unit+pad,info=g.info||{};
    const rect=(x,y,a,h,color)=>{b.fillStyle=color;b.fillRect(x,y,a,h);};
    rect(0,body,width,height-body,'#101c31');rect(0,body,width,1,'#53667d');
    if(strip==='result'){label(scoreboardStatus(g,w.scoreboardLeague),[pad,top,width-2*pad,unit],'meta');return;}
    if(strip==='drive'){
      for(const [key,x] of [['away',0],['home',width-side]]){
        const team=g[key];
        rect(x,body+1,side,height-body-1,'#1c2c42');rect(x,height-pad,side,pad,team.color||'#607080');
        if(w.scoreboardPossession!==false&&team.id&&team.id===info.possession){
          const r=Math.floor(unit/2),cx=x+Math.floor(side/2),cy=top+r;
          b.fillStyle='#c66530';b.beginPath();b.ellipse(cx+.5,cy+.5,2*r+.5,r+.5,0,0,2*Math.PI);b.fill();
          rect(cx-r,cy,2*r+1,1,'white');
          for(const i of [1-r,0,r-1])rect(cx+i,cy-1,1,3,'white');
          w._cells?.push({part:'possession',rect:[x,top,side,unit]});
        }
        if(w.scoreboardTimeouts!==false&&info[key+'Timeouts']!=null)label('TO '+info[key+'Timeouts'],[x+pad,top+step,side-2*pad,unit],key+'Timeouts');
      }
      let down=info.down||(info.downNumber&&info.distance!=null?info.downNumber+' & '+info.distance:'');
      const yard=info.yard||'',span=width-2*(side+pad);
      if(yard&&down.endsWith(' '+yard))down=down.slice(0,-yard.length).trim();
      if(w.scoreboardDown!==false)label(down,[side+pad,top,span,unit],'down');
      if(w.scoreboardYard!==false)label(yard,[side+pad,top+step,span,unit],'yard');
      return;
    }
    const left=Math.max(Math.floor(side*3/4),unit*3+pad);
    const count=Math.min(20,Math.max(1,g.period||0,g.away.lines?.length||0,g.home.lines?.length||0,
      g.state==='in'?({nhl:3,mlb:9}[w.scoreboardLeague]||4):0));
    const capacity=Math.max(1,Math.floor((width-left)/(2*unit+2))),start=Math.floor(timestamp/4000)%Math.ceil(count/capacity)*capacity,n=Math.min(count-start,capacity);
    ['periods','awayPeriods','homePeriods'].forEach((key,row)=>{
      const y=top+row*step,sideKey=row===1?'away':'home',team=row?g[sideKey]:null;
      if(team){
        rect(0,y,pad+1,unit,team.color||'#607080');label(team.abbreviation,[pad*2,y,left-3*pad,unit],sideKey);
      }else label(g.state==='post'?'FIN':'LIVE',[pad,y,left-2*pad,unit],'meta');
      for(let j=0;j<n;j++){
        const num=start+j+1,x=left+Math.floor((width-left)*j/n),right=left+Math.floor((width-left)*(j+1)/n);
        if(!row||j%2===0)rect(x,y,right-x,unit,row?'#172a42':'#223a55');
        label(team?String(team.lines?.[num-1]??'-'):periodName(g,w.scoreboardLeague,num),[x,y,right-x-pad,unit],key);
      }
    });
  }
  function scoreboard(c,w,scores,timestamp,timezone){
    const b=ctx(c),width=c.width,height=c.height,outdoor=scores._venue?.[w.id];
    let g=tickingGame(w,scoreboardGame(w,scores,timestamp/1000),timestamp/1000);
    const layout=scoreboardGeometry(w,width,height,g);
    if(w._cells)w._cells.layout=layout;
    if(g&&w.scoreboardOutdoor===true&&!w.scoreboardHideWeather&&outdoor&&['id','state','date'].every(k=>outdoor[k]===g[k])){
      g={...g,info:{...g.info,...outdoor.info}};
    }
    function label(text,rect,part,fallback=''){
      let [x,y,ww,hh]=rect;
      const style=scoreTextStyle(w,part);
      if(ww<1||hh<1||!style.visible)return;
      if(part==='start'&&g?.state==='in'&&w.scoreboardLayout&&w.scoreboardLayout!=='classic'&&
          (w.scoreboardText?.holder||w.scoreboardText?.ball)&&!style.text){
        const team=[g.away,g.home].find(t=>t.id&&t.id===g.info?.possession);
        if(team){
          const items=[['holder',team.abbreviation],['ball','BALL']].filter(([key])=>scoreTextStyle(w,key).visible);
          items.forEach(([key,value],i)=>{
            const left=Math.floor(i*ww/items.length);
            label(value,[x+left,y,Math.floor((i+1)*ww/items.length)-left,hh],key);
          });
          return;
        }
      }
      if(w.scoreboardWeatherIcon&&g?.info?.weatherCode!=null&&text&&ww>hh*2&&text===venueWeather(w,g.info,g.state)){
        const badge=surface(hh,hh);
        icon(badge,w,{code:g.info.weatherCode,isDay:g.info.weatherDay!==false});
        b.drawImage(badge,x,y);x+=hh+1;ww-=hh+1;
      }
      const small=!g||part==='start'||layout.ribbon||layout.strip||(g.state==='pre'&&['meta','matchup'].includes(part));
      const planned=scoreLabelPlan(sectionText(w,g,style.text,text),w,part,ww,hh,style.text?'':fallback,small?5:7),target=surface(ww,hh);
      if(w._cells){
        const cell={part,rect,text:planned.text};
        w._cells.push(cell);
        if(w._metrics?.part===part){
          // Period labels share one style. Measure each cell at its own available width.
          planned.style._section=part;
          planned.style._metrics=cell;
        }
      }
      paintText(target,planned.text,planned.style);b.drawImage(target,x,y);
    }
    if(!g){
      const custom=w.scoreboardTeamLabel;
      const team={id:w.scoreboardTeam,...w.scoreboardProfile,...scores._teams?.[w.scoreboardLeague]?.[w.scoreboardTeam]};
      if(w.scoreboardTeam&&(custom||team.name||team.shortName||team.abbreviation)){
        const padding=Math.max(1,Math.floor(height/32)),identity=w.scoreboardCard==='identity'||height<32,banner=w.scoreboardCard==='banner'&&width>=2*height;
        if(w.scoreboardCard==='club'){
          const mid=Math.floor(width/2);
          b.fillStyle=team.color||'#303947';b.fillRect(0,0,mid,padding);
          b.fillStyle=team.alternateColor||w.accent||'#ffcf4a';b.fillRect(mid,0,width-mid,padding);
        }
        const size=Math.max(1,banner?Math.min(height-2*padding,Math.floor(width/3)):Math.min(Math.floor(width/2),Math.floor(identity?height/2:height*3/8)));
        const x=banner?padding:Math.floor((width-size)/2),y=banner?Math.floor((height-size)/2):padding,entry=teamLogo(w.scoreboardLeague,team.id);
        if(w.scoreboardLogos!==false&&entry)b.drawImage(imageRaster('team:'+entry[0],0,entry[1],0,0,entry[1].width,entry[1].height,size,size,'contain'),x,y);
        else label(team.abbreviation||w.scoreboardLeague.toUpperCase(),[banner?x:padding,y,banner?size:width-2*padding,size],'team');
        const gap=Math.max(1,Math.floor(height/48)),top=banner?padding:padding+size+gap,left=banner?size+2*padding:padding,avail=width-left-padding,row=Math.max(1,Math.floor((height-top-3*padding-gap)/(identity?2:4)));
        const name=custom||team.shortName||team.name||team.abbreviation,words=name.trim().split(/\s+/),cut=Math.ceil(words.length/2),names=name.length>18&&words.length>1?[words.slice(0,cut).join(' '),words.slice(cut).join(' ')]:[name];
        names.forEach((value,i)=>label(value,[left,top+i*(row+gap),avail,names.length>1?row:2*row+gap],'team'));
        if(!identity){
          const [title,message]=teamRows(w,team,timezone);
          label(title,[left,top+2*row+gap+padding,avail,row],'meta');
          label(message,[left,top+3*row+gap+2*padding,avail,row],'status');
        }
        return;
      }
      label((w.scoreboardLeague||'nfl').toUpperCase(),[0,0,width,Math.max(1,Math.floor(height/3))],'meta');label(Object.hasOwn(scores,w.scoreboardLeague)?'NO CURRENT GAME':'ESPN UNAVAILABLE',[1,Math.floor(height/3),width-2,Math.max(1,Math.floor(height/3))],w.scoreboardText?.missing?'missing':'status');return;}
    const {pad:padding,body,side}=layout;
    for(const [t,x,key] of [[g.away,0,'away'],[g.home,width-side,'home']]){
      b.fillStyle='#141923';b.fillRect(x,0,side,body);b.fillStyle=t.id===w.scoreboardTeam?w.accent||'#ffcf4a':t.color||'#303947';b.fillRect(x,0,side,padding);
      const entry=teamLogo(w.scoreboardLeague,t.id);
      if(w.scoreboardLogos!==false&&entry)w._cells?.push({part:'logo',rect:[x+Math.floor((side-layout.logo)/2),3*padding,layout.logo,layout.logo]});
      if(w.scoreboardLogos!==false&&entry)b.drawImage(imageRaster('team:'+entry[0],0,entry[1],0,0,entry[1].width,entry[1].height,layout.logo,layout.logo,'contain'),x+Math.floor((side-layout.logo)/2),3*padding);
      else label(t.abbreviation,[x+padding,3*padding,Math.max(1,side-2*padding),Math.max(1,body-(layout.ribbon||layout.strip?0:layout.teamH)-5*padding)],key);
      if((layout.ribbon||layout.strip||w.scoreboardNames!=='name'||width<96)&&(!entry||w.scoreboardLogos===false))continue;
      label(w.scoreboardNames==='name'?t.name:t.abbreviation,[x+padding,body-padding-layout.teamH,Math.max(1,side-2*padding),layout.teamH],key,t.abbreviation);
    }
    const [x,y,ww,hh]=layout.score,score=surface(ww,hh),scoreStyle=w.scoreboardText?.score||{};
    const value=g.state==='pre'?(w.scoreboardVs??'VS'):g.away.score+(w.scoreboardSeparator??' - ')+g.home.score;
    paintText(score,sectionText(w,g,scoreStyle.text,value),{...w,...scoreStyle,_section:'score'});b.drawImage(score,x,y);
    w._cells?.push({part:'score',rect:layout.score,text:value});
    let status=scoreboardStatus(g,w.scoreboardLeague),key='status';
    if(layout.strip&&g.state==='post'&&w.scoreboardWinner!==false&&scoreTextStyle(w,'status').visible&&scoreTextStyle(w,'winner').visible){
      const winner=[g.away,g.home].find(t=>t.winner);
      if(winner){status=winner.abbreviation+' WINS';key='winner';}
    }
    if(g.state==='in'&&w.scoreboardClock===false&&g.clock&&status.includes(g.clock))status=status.replace(g.clock,'').trim()||'LIVE';
    label(status,layout.status,key,({UPCOMING:'NEXT',HALFTIME:'HALF',INTERMISSION:'INT'})[status.toUpperCase()]||'');
    if(layout.strip==='drive'&&w.scoreboardReplay!==false){
      b.fillStyle='#101c31';b.fillRect(0,body,width,height-body);b.fillStyle='#53667d';b.fillRect(0,body,width,1);
      if(footballStrip(c,w,g,layout,scores._replays?.[w.id]))return;
    }
    const info=g.info||{},duration=w._sceneDuration;
    const weatherDue=duration&&duration<20?w._elapsed>=duration-Math.min(4,duration*.3):Math.floor(timestamp/4000)%5===4;
    if(w.scoreboardLayout==='adaptive'&&(w.scoreboardInfo||'auto')==='auto'&&(w.scoreboardOutdoor===true||info.weatherSource==='sample')&&info.weatherSource&&
      !g.stale&&['pre','in'].includes(g.state)&&height>=40&&!customFooter(w)&&(info.weatherSource==='sample'||weatherDue)&&
      (layout.strip||Object.keys(layout.footer).length)&&venueWeather(w,info,g.state)){
      const unit=Math.max(7,Math.floor(height*7/64));
      b.fillStyle='#102d40';b.fillRect(0,body,width,height-body);b.fillStyle='#54afcc';b.fillRect(0,body,width,1);
      label((info.city||info.venue||'GAME WEATHER').toUpperCase(),[padding,body+1+padding,width-2*padding,unit],'matchup');
      label(venueWeather(w,info,g.state),[padding,height-unit-padding,width-2*padding,unit],'meta');
      return;
    }
    if(layout.strip){paintStrip(c,w,g,layout,label,timestamp);return;}
    if(layout.ribbon&&g.state!=='pre'){broadcast(c,w,g,layout,label,timestamp,timezone);return;}
    if(Object.keys(layout.footer).length){b.fillStyle='#38404b';b.fillRect(0,body,width,1);let start='START TBD';try{const p=parts(Date.parse(g.date),timezone);start=pad(p.month)+'/'+pad(p.day)+' '+(p.hour%12||12)+':'+pad(p.minute)+(p.hour<12?'A':'P');}catch(_){}const values=scoreFooter(w,g,timestamp,start,timezone);for(const [part,rect] of Object.entries(layout.footer)){
        let key=part;
        if(g.state==='in'&&w.scoreboardLayout!=='classic'){
          if(part==='matchup'&&values[part].startsWith('TO '))key='timeouts';
          if(part==='meta'&&g.info?.down&&values[part]===scoreFooter({...w,scoreboardInfo:'down'},g,timestamp,start,timezone).meta)key='down';
        }
        label(values[part],rect,w.scoreboardText?.[key]?key:part);
      }
    }
  }
  function firstChunk(chunks,x){
    let lo=0,hi=chunks.length;
    while(lo<hi){
      const mid=Math.floor((lo+hi)/2);
      if(chunks[mid].start+x<=0)lo=mid+1;else hi=mid;
    }
    let first=Math.max(0,lo-1);
    while(first&&chunks[first-1].start+chunks[first-1].width+x>0)first--;
    return first;
  }
  function* tickerSections(t,limit){
    let packed=[],length=0;
    for(const [part,sprite] of emojiRuns(t)){
      const count=sprite?1:Array.from(part).length;
      if(packed.length&&length+count>limit){yield packed.join('');packed=[];length=0;}
      if(count>limit)yield part;
      else{packed.push(part);length+=count;}
    }
    if(packed.length)yield packed.join('');
  }
  function outlineStep(value,following,font,height,reference){
    [value,font]=safeText(value,font);
    const metrics=outlineMetrics(reference,font,height),scale=height/metrics.height;
    const b=ctx(surface(1,1)),part=outlinePart(value,metrics,b),left=part.left;
    const width=Math.max(1,Math.floor(part.width*scale));
    const advance=following?b.measureText(value+following).width-b.measureText(following).width:part.advance;
    return {left:left*scale,step:advance*scale,width};
  }
  // Same continuous pen as the player, independent of the strip cache size.
  function tickerLayout(t,w,height){
    t=Array.from((t||' ').normalize('NFC')).slice(0,6000).join('');
    height=Math.max(1,Math.min(512,height,w.fontSize||height));
    const key=JSON.stringify([t,w.font,w.fontSize,height]);if(layoutCache.has(key))return layoutCache.get(key);
    const maxWidth=Math.min(16384,Math.floor(262144/height)),mixed=hasEmoji(t);
    t=normalizeEmoji(t)||' ';
    const spacing=mixedSpacing(w.font,height),units=mixed?emojiTokens(t):t;
    const advance=Math.max(1,...Array.from(new Set(units),ch=>mixed&&emojiDefs.has(ch)?height:plainMeasure(ch,w.font,height,mixed?'':t)[0]));
    const limit=Math.max(1,Math.min(1800,Math.floor(maxWidth/(advance+spacing+2))));
    const face=fontForHeight(w.font,height),outline=isOutline(face),chunks=[],steps=new Map();
    let x=0;
    for(const section of mixed?tickerSections(t,limit):[t]){
      const chars=Array.from(section),sprites=mixed&&hasEmoji(section);
      if(sprites||chars.length<=limit){
        const width=Math.min(maxWidth,sprites?mixedMeasure(section,w.font,height):plainMeasure(section,w.font,height,t)[0]);
        chunks.push({value:section,start:x,width});x+=width+spacing;
        continue;
      }
      let pen=0,end=0;
      for(let i=0;i<chars.length;i+=limit){
        const value=chars.slice(i,i+limit).join('');
        let start,width;
        if(outline){
          const following=chars[i+limit]||'',pair=value+following;
          if(!steps.has(pair))steps.set(pair,outlineStep(value,following,face,height,t));
          const m=steps.get(pair);
          if(!i)pen=-m.left;
          start=Math.max(i?chunks[chunks.length-1].start-x:0,Math.floor(pen+m.left+.5));
          pen+=m.step;width=m.width;
        }else{
          const {units,gh,mag}=bitmapWidth(value,face,t);
          start=Math.floor(pen*height/gh);width=Math.max(1,Math.floor(units*height/gh));
          pen+=units+mag;
          if(i+limit>=chars.length)end=Math.max(end,Math.floor((pen-mag)*height/gh));
        }
        width=Math.min(maxWidth,width);
        chunks.push({value,start:x+start,width});end=Math.max(end,start+width);
      }
      x+=end+spacing;
    }
    return memo(layoutCache,key,{chunks,total:Math.max(1,x-spacing),height,maxWidth},8);
  }
  function plainRaster(t,w,height,maxWidth,reference='',clip=false){
    w={...w,font:fontForHeight(w.font,height)};
    t=normalizeEmoji(t).normalize('NFC');
    if(isOutline(w.font)){
      if(reference===t)reference='';
      [t,w.font]=safeText(t,w.font);
    }
    reference=reference||t;let units=Array.from(t).slice(0,1800);t=units.join('');
    if(units.length>1&&plainMeasure(t,w.font,height,reference)[0]>maxWidth){let lo=1,hi=units.length;while(lo<hi){const mid=Math.floor((lo+hi+1)/2);if(plainMeasure(units.slice(0,mid).join(''),w.font,height,reference)[0]<=maxWidth)lo=mid;else hi=mid-1;}t=units.slice(0,clip?lo+1:lo).join('');}
    if(isOutline(w.font)){
      const metrics=outlineMetrics(reference,w.font,height),part=outlinePart(t,metrics),raw=surface(Math.min(part.width,Math.max(1,Math.floor(4194304/metrics.height))),metrics.height),d=ctx(raw);d.font=part.font;d.fillStyle=w.color;
      let baseline=metrics.top;
      if(w.font.startsWith('@')){
        const m=d.measureText(t),above=Math.ceil(m.actualBoundingBoxAscent),below=Math.ceil(m.actualBoundingBoxDescent);
        if(above+below<=height)baseline=Math.max(above,Math.min(height-below,baseline));
      }
      d.fillText(t,-part.left,baseline);
      const fullWidth=Math.max(1,Math.floor(raw.width*height/metrics.height)),c=surface(Math.min(maxWidth,fullWidth),height),b=ctx(c);b.imageSmoothingEnabled=!w.font.endsWith('Crisp');b.drawImage(raw,0,0,clip?fullWidth:c.width,c.height);
      const pixels=b.getImageData(0,0,c.width,c.height);if(w.font.endsWith('Crisp')){for(let i=3;i<pixels.data.length;i+=4)pixels.data[i]=pixels.data[i]>=(w.font.startsWith('@')?rules.naturalAlpha:rules.crispAlpha)?255:0;b.putImageData(pixels,0,0);}
      if(!w.font.startsWith('@')&&reference===t){let top=c.height,bottom=0;for(let y=0;y<c.height;y++)for(let x=0;x<c.width;x++)if(pixels.data[(y*c.width+x)*4+3]){top=Math.min(top,y);bottom=Math.max(bottom,y+1);}if(bottom>top&&(top||bottom!==c.height)){const crop=surface(c.width,bottom-top);ctx(crop).drawImage(c,0,top,c.width,bottom-top,0,0,c.width,bottom-top);if(w.font.endsWith('Crisp'))return nearest(crop,c.width,c.height);b.clearRect(0,0,c.width,c.height);b.imageSmoothingEnabled=true;b.drawImage(crop,0,0,c.width,c.height);}}return c;
    }
    const font=fontForHeight(w.font,height),{gh}=bitmapMetrics(font,reference),source=bitmap(t,font.replace(/^@/,''),w.color,w.dimColor||'#17283d');let raw=source;
    if(raw.height!==gh){raw=surface(raw.width,gh);ctx(raw).drawImage(source,0,0);}
    const fullWidth=Math.max(1,Math.floor(raw.width*height/gh));
    if(height<gh)return reduceInk(raw,clip?fullWidth:Math.min(maxWidth,fullWidth),height,maxWidth,rules.inkFloor);
    if(clip&&fullWidth>maxWidth){const c=surface(maxWidth,height),b=ctx(c),source=ctx(raw).getImageData(0,0,raw.width,raw.height),target=b.createImageData(maxWidth,height);for(let y=0;y<height;y++)for(let x=0;x<maxWidth;x++){const from=(Math.floor((y+.5)*raw.height/height)*raw.width+Math.floor((x+.5)*raw.width/fullWidth))*4,to=(y*maxWidth+x)*4;target.data.set(source.data.subarray(from,from+4),to);}b.putImageData(target,0,0);return c;}
    return nearest(raw,Math.min(maxWidth,fullWidth),height);
  }
  function tickerStrip(t,w,height,maxWidth,reference=''){
    const key=JSON.stringify([t,w.font,w.fontSize,height,w.color,w.dimColor,reference]);let base=stripCache.get(key);
    if(!base){
      if(hasEmoji(t))base=mixedImage(t,w,height,maxWidth);
      else base=plainRaster(t,w,height,maxWidth,reference);
      if(stripCache.size>=8)stripCache.delete(stripCache.keys().next().value);stripCache.set(key,base);
    }
    return base;
  }
  function ticker(c,w,t,elapsed){if(w._metrics)w._metrics.resolved=t;if(w.textMotion?.startsWith('scroll')||w.textMotion?.startsWith('train'))paintText(c,t,{...w,_elapsed:elapsed});else textEffects(c,w,target=>plainTicker(target,w,t,elapsed));}
  function plainTicker(c,w,t,elapsed){
    if(styledSpacing(w)){paintSpaced(c,t,w,elapsed);return;}
    const chosen=textHeight(w,c.height,512);w={...w,font:textFont(w),fontSize:chosen};
    if(w._metrics){w._metrics.height=chosen;if(chosen>c.height)w._metrics.clipped=true;}
    const layout=tickerLayout(t,w,chosen),period=layout.total+(w.gap??24),offset=Math.floor(Math.max(0,elapsed)*(w.speed||10))%period;
    if(w._metrics)w._metrics.stripWidth=layout.total;
    let x=w.direction==='right'?offset-period:-offset;
    while(x<c.width){for(let i=firstChunk(layout.chunks,x);i<layout.chunks.length;i++){const chunk=layout.chunks[i],left=x+chunk.start;if(left>=c.width)break;if(left+chunk.width>0){const base=tickerStrip(chunk.value,w,layout.height,layout.maxWidth,t),sx=Math.max(0,-left),width=Math.min(base.width-sx,c.width-Math.max(0,left));if(width>0)ctx(c).drawImage(base,sx,0,width,base.height,left+sx,Math.floor((c.height-base.height)/2),width,base.height);}}x+=period;}
  }
  function marquee(c,w,elapsed){
    const b=ctx(c),points=[];for(let x=0;x<c.width;x++)points.push([x,0]);for(let y=1;y<c.height;y++)points.push([c.width-1,y]);
    if(c.height>1)for(let x=c.width-2;x>=0;x--)points.push([x,c.height-1]);if(c.width>1)for(let y=c.height-2;y>0;y--)points.push([0,y]);
    const style=w.marqueeStyle||'chase',phase=Math.floor(Math.max(0,elapsed)*(w.speed||8));if(style==='blink'&&phase%2)return;
    const size=w.bulbSize||2,unit=size+(style==='solid'?0:(w.bulbGap??1)),colors=w.palette||[w.color],thickness=Math.min(w.thickness||1,Math.max(1,Math.floor(Math.min(c.width,c.height)/2)));
    points.forEach(([x,y],i)=>{const pos=i+(style==='chase'?phase:0);if(style!=='solid'&&pos%unit>=size)return;b.fillStyle=colors[Math.floor(pos/unit)%colors.length];
      if(y===0)b.fillRect(x,0,1,thickness);else if(x===c.width-1)b.fillRect(c.width-thickness,y,thickness,1);else if(y===c.height-1)b.fillRect(x,c.height-thickness,1,thickness);else b.fillRect(0,y,thickness,1);
    });
  }
  function travelText(w,value,elapsed){
    if(w.textFlow==='vertical')return emojiTokens(value.normalize('NFC')).slice(0,128).join('\n');
    if(w.textFlow!=='words')return value;
    const words=value.trim().split(/\s+/),edge=words.length-1;
    let index=Math.floor(Math.max(0,elapsed)/(w.wordSeconds||1)+1e-9);
    if(w.travelRepeat==='once')index=Math.min(index,edge);
    else if(w.travelRepeat==='pingpong'&&edge)index=edge-Math.abs(index%(edge*2)-edge);
    return words[index%words.length];
  }
  function drawTravel(c,w,value,elapsed){
    const [width,height]=TurtlePictures.position({...w,pictureMotion:'still',artScale:100},c.width,c.height,c.width,c.height,0);
    const geometry=TurtlePictures.position(w,c.width,c.height,c.width,c.height,elapsed),art=surface(width,height);
    paintText(art,travelText(w,value,elapsed),{...TurtleClockWidgets.part(w,'value'),textMotion:'none'});
    TurtlePictures.paint(ctx(c),w,width===geometry[0]&&height===geometry[1]?art:nearest(art,geometry[0],geometry[1]),geometry);
  }
  function shownText(w,p,weather,timestamp,timezone){
    const value=text(w,p,weather,timestamp,timezone);
    const result=(!w.textTemplate||w.hideMissing&&Object.hasOwn(weatherFields,w.type)&&!value)?value:templateText(w,w.textTemplate,p,weather,timestamp,timezone,value);
    if(w._metrics)w._metrics.resolved=result;
    return result;
  }
  function missingContent(c,w){
    if(w.unavailable==='hide')ctx(c).clearRect(0,0,c.width,c.height);
    else if(w.unavailable==='image')image(c,w.fallbackImage,'contain');
    else if(w.unavailable==='text')paintText(c,w.fallbackText||'UNAVAILABLE',{...w,textMotion:'none'});
    else if(w.type==='video')paintText(c,'VIDEO',{...w,font:'pixel',fontSize:0});
  }
  function draw(canvas,config,timestamp,weather,timezone,scores={},elapsed=0,sceneDuration=null,metrics=null){
    if(!glyphs)return;
    const p=parts(timestamp,timezone);canvas.width=config.width;canvas.height=config.height;const d=ctx(canvas);if(!config._transparent){d.fillStyle=config.background;d.fillRect(0,0,canvas.width,canvas.height);}
    if(config.backgroundImage)image(canvas,config.backgroundImage,config.backgroundFit,config.backgroundOpacity,elapsed,config.animationFPS||2);
    for(const sourceWidget of TurtleClockWidgets.displayLayers(config)){
      if(sourceWidget.hidden)continue;
      const w={...sourceWidget,_elapsed:elapsed,_sceneDuration:sceneDuration};
      if(w.textStyles)w._textContext=[p,weather,timestamp,timezone];
      // Collect the actual line height on the selected text layer's existing render pass.
      if(metrics&&w.id===metrics.id)w._metrics=metrics;
      if(metrics?.cells&&['clock','countdown','scoreboard','birthday','tune'].includes(w.type)){
        w._cells=w._period?metrics.cells.get(w.id):[];metrics.cells.set(w.id,w._cells);
      }
      if(window.TurtleEffects.timing(w,elapsed,sceneDuration)[1]<=0)continue;const c=surface(w.w,w.h),b=ctx(c);if(w.background){b.fillStyle=w.background;b.fillRect(0,0,c.width,c.height);}
      const dependency=w.type==='icon'?'code':weatherFields[w.type];
      if(w.unavailable&&w.unavailable!=='default'&&((dependency&&weather?.[dependency]==null)||
         (w.type==='scoreboard'&&!scoreboardGame(w,scores,timestamp/1000))))missingContent(c,w);
      else if(['weekday','weekdays'].includes(w.type)&&(w.weekdayMode||(w.type==='weekdays'?'all':'current'))==='all'){
        const active=week.indexOf(p.weekday),horizontal=w.weekDirection==='row',length=horizontal?c.width:c.height;
        for(let pos=0;pos<7;pos++){
          const i=((+w.weekStart||0)+pos)%7,start=Math.floor(pos*length/7);
          const extent=Math.max(1,Math.floor((pos+1)*length/7)-start-(w.weekGap??1));
          const row=horizontal?surface(extent,c.height):surface(c.width,extent);
          let label=calendarName(w,'weekday',i,w.weekdayFormat!=='long',true);
          if(w.textTemplate)label=templateText(w,w.textTemplate,p,weather,timestamp,timezone,label,i);
          if(w._metrics)w._metrics.resolved=(w._metrics.resolved?w._metrics.resolved+' · ':'')+label;
          paintText(row,label,{...w,color:i===active?w.color:w.dimColor});
          b.drawImage(row,horizontal?start:0,horizontal?0:start);
        }
      }else if(w.type==='birthday')TurtleClockWidgets.paintBirthday(c,w,p,config,paintText);
      else if(w.type==='clock')TurtleClockWidgets.clock(c,w,p,config,weather,timestamp,timezone,paintText,shownText);
      else if(w.type==='countdown'&&newYearArt(c,w,w._newYearPreviewTimestamp??timestamp,timezone)){}
      else if(w.type==='countdown'&&(w.countdownStyle||'plain')!=='plain')countdownCard(c,w,p,timestamp,timezone);
      else if(w.type==='countdown'){
        const data=countdownData(w,p,timestamp,timezone),value=data.format==='days'&&Number.isFinite(data.target)&&!data.done?data.days+(w.daySuffix||'D'):data.value;
        w._cells?.push({part:data.done&&w.textStyles?.completed?'completed':'value',rect:[0,0,w.w,w.h],text:value});
        paintText(c,value,TurtleClockWidgets.part(w,data.done&&w.textStyles?.completed?'completed':'value'));
      }
      else if(w.type==='ticker'&&w.source==='espn'&&w.sportsLogos&&!['scrollUp','scrollDown'].includes(w.textMotion))richSportsTicker(c,w,scores,timezone,elapsed);
      else if(w.type==='ticker')ticker(c,w,w.source==='espn'?sportsText(w,scores,timezone):text({...w,type:'text'},p,weather,timestamp,timezone),elapsed);
      else if(w.type==='scoreboard'){
        scoreboard(c,w,scores,timestamp,timezone);const event=TurtleCelebrations.event(w,scores,elapsed);
        if(event&&elapsed>=(event.sceneStart||0)&&elapsed-(event.sceneStart||0)<(event.duration||7))TurtleCelebrations.paint(c,w,event,Math.max(0,elapsed-(event.sceneStart||0)),{paintText,geometry:(item,width,height)=>scoreboardGeometry(item,width,height,scoreboardGame(item,scores,timestamp/1000)),logo:(target,league,id,x,y,width,height)=>{const entry=teamLogo(league,id);if(!entry)return false;target.drawImage(imageRaster('team:'+entry[0],0,entry[1],0,0,entry[1].width,entry[1].height,width,height,'contain'),x,y);return true;},drawWidget:(target,item,width,height,age,duration)=>{const cc=surface(width,height);draw(cc,{...config,_transparent:true,width,height,background:'#000000',backgroundImage:'',brightness:100,widgets:[item]},timestamp,weather,timezone,{},age,duration);target.drawImage(cc,0,0);}});
      }
      else if(w.type==='video'){const frame=window.TurtleVideo?.frame(w.id);if(frame)b.drawImage(frame,0,0,w.w,w.h);else missingContent(c,w);}
      else if(w.type==='image'){if(w.celebrationTeamLogo)paintText(c,'TEAM',{...w,font:'pixel',fontSize:0});else if(images.has(w.image))image(c,w.image,w.fit,w.opacity,elapsed,config.animationFPS||2,w);else missingContent(c,w);}
      else if(w.type==='shape')TurtleLayers.shape(c,w);
      else if(w.type==='marquee')marquee(c,w,elapsed);
      else if(w.type==='tune'){
        const station=((w.station||'')+' '+(w.band||'')).trim();
        if(w._cells){
          const h=w.tuneLayout==='inline'?0:Math.max(1,Math.floor(c.height/3))+1;
          const split=h&&w.textStyles?.band?.visible?Math.max(1,Math.floor(w.w*2/3)):w.w;
          if(h)w._cells.push({part:'label',rect:[0,0,w.w,h],text:w.label});
          w._cells.push({part:'value',rect:[0,h,split,w.h-h],text:w.station});
          if(split<w.w)w._cells.push({part:'band',rect:[split,h,w.w-split,w.h-h],text:w.band});
        }
        if(w.tuneLayout==='inline')paintText(c,shownText(w,p,weather,timestamp,timezone),TurtleClockWidgets.part(w,'value'));
        else{const h=Math.max(1,Math.floor(c.height/3)),label=surface(c.width,h),value=surface(c.width,Math.max(1,c.height-h-1));paintText(label,w.label||'',TurtleClockWidgets.part({...w,color:w.accent},'label'));b.drawImage(label,0,0);if(w.textStyles?.band&&w.textStyles.band.visible!==false){
          const split=Math.max(1,Math.floor(value.width*2/3));
          for(const [key,left,ww,data] of [['value',0,split,w.station],['band',split,value.width-split,w.band]]){
            const cell=surface(ww,value.height);paintText(cell,data,TurtleClockWidgets.part(w,key));ctx(value).drawImage(cell,left,0);
          }
        }else paintText(value,w.textStyles?.band?w.station:station,TurtleClockWidgets.part(w,'value'));b.drawImage(value,0,h+1);}
      }
      else if(w.type==='icon')icon(c,w,weather);
      else if(w.type==='line'){b.fillStyle=w.color;b.fillRect(0,0,c.width,c.height);}
      else if(w.type==='rectangle'){b.strokeStyle=w.color;b.strokeRect(.5,.5,c.width-1,c.height-1);}
      else if(w.type==='text'&&w.textMotion==='path')drawTravel(c,w,shownText(w,p,weather,timestamp,timezone),elapsed);
      else paintText(c,shownText(w,p,weather,timestamp,timezone),TurtleClockWidgets.part(w,'value'));
      TurtleLayers.place(d,window.TurtleEffects.apply(TurtleLayers.apply(c,w,elapsed),w,elapsed,sceneDuration),w);
    }
    if(config.brightness<100){d.fillStyle='rgba(0,0,0,'+(1-config.brightness/100)+')';d.fillRect(0,0,canvas.width,canvas.height);}
  }
  window.TurtleRenderer={load,effectInsets,imageBox,sectionText,runWidth,emojiFields,textHeight,loadFonts,fontVersions,safeText,substitutions,loadImages,loadEmoji,loadSportsLogos,teamImage,sportsLogoKey,tickingGame,fieldPosition,footballPreviewIssue,scoreboardGame,scoreboardGeometry,scoreTextStyle,scoreLabelPlan,scoreboardStatus,scoreFooter,teamRows,defaultPages,imageURL,draw,parts,targetMillis,text,shownText,sizeReference,templateText,expand,calendarName,sportsText,sportsParts,emojiTokens,countdownData,countdownTarget,countdownRowHeight,newyearPhase,newYearMoving,fontForHeight,plainMeasure,textFont,isMoving};
})();
