/* Work on a detached widget. The editor commits all matching layers in one undo step. */
(()=>{
  'use strict';
  const weekday=w=>['weekday','weekdays'].includes(w.type)&&w.weekdayMode!=='all';
  const typeKeys=['font','fontFamily','fontStyle','fontMissing','fontRendering','fontSize','textSizing','textMetrics','integerScale','letterSpacing','wordSpacing','textWidth','lineGap'];
  const copyKeys=(to,from,keys)=>{for(const k of keys)if(from[k]===undefined)delete to[k];else to[k]=from[k];};
  function section(w,part){
    if(!part)return w;
    const board=w.type==='scoreboard',sectionKey=board?'scoreboardText':'textStyles';
    if(!w[sectionKey]||Array.isArray(w[sectionKey]))w[sectionKey]={};
    const label=w.type==='countdown'&&['title','caption','completed'].includes(part);
    const base=board&&part!=='score'?TurtleRenderer.scoreTextStyle(w,part):
      {font:label?w.countdownLabelFont||'pixel':w.font,fontSize:label?0:w.fontSize,color:label&&part!=='completed'?w.accent:w.color,
       align:label?'center':w.align,fontRendering:w.fontRendering,visible:true,text:''};
    if(w.type==='clock'&&['ampm','weather','date'].includes(part))Object.assign(base,{fontSize:0,align:'center',textSizing:'fit'});
    return w[sectionKey][part]??={...base,text:base.text||''};
  }
  // Freeze only the current crop. Paths carry numeric pixel runs, never labels or font data.
  function svg(canvas,region){
    const [x,y,width,height]=region||[0,0,canvas.width,canvas.height];
    const pixels=canvas.getContext('2d').getImageData(x,y,width,height);
    const rgb=new Uint8Array(pixels.data.buffer),paths=new Map();
    let runs=0;
    for(let row=0;row<height;row++){
      for(let col=0;col<width;){
        const start=col,i=(row*width+col)*4;
        while(++col<width){
          const j=(row*width+col)*4;
          if(rgb[i]!==rgb[j]||rgb[i+1]!==rgb[j+1]||rgb[i+2]!==rgb[j+2]||rgb[i+3]!==rgb[j+3])break;
        }
        if(!rgb[i+3])continue;
        if(++runs>60000)throw Error('Reduce the box size or use crisp edges for SVG export.');
        const color=Array.from(rgb.subarray(i,i+4),v=>v.toString(16).padStart(2,'0')).join('');
        if(!paths.has(color))paths.set(color,[]);
        paths.get(color).push('M'+start+' '+row+'h'+(col-start)+'v1H'+start+'Z');
      }
    }
    if(!paths.size)throw Error('There are no visible pixels to export.');
    const shapes=Array.from(paths,([rgba,list])=>'<path fill="#'+rgba.slice(0,6)+'" fill-opacity="'+(parseInt(rgba.slice(6),16)/255)+'" d="'+list.join('')+'"/>');
    return '<svg xmlns="http://www.w3.org/2000/svg" width="'+width+'" height="'+height+'" viewBox="0 0 '+width+' '+height+'" shape-rendering="crispEdges">'+shapes.join('')+'</svg>';
  }
  function open({w,config,part,hit,element:el,faceNames,fonts,upload,inputs,tz,canLoad,commit}){
    const R=TurtleRenderer,draft=structuredClone(w),style=section(draft,part),board=w.type==='scoreboard';
    const modal=el('dialog','tc-studio'),title=el('h2','',w.name+(part?' / '+document.getElementById('tc-context-part').textContent:''));
    modal.id='tc-studio';title.id='tc-studio-title';modal.setAttribute('aria-labelledby',title.id);
    const header=el('header'),body=el('div','tc-studio-body'),controls=el('div','tc-studio-controls'),left=el('div','tc-studio-preview');
    const canvas=el('canvas'),readout=el('div','tc-studio-readout'),error=el('span','tc-studio-error'),footer=el('footer');
    error.setAttribute('role','alert');readout.setAttribute('aria-live','polite');
    canvas.setAttribute('aria-label','Selected widget at panel resolution');
    const stage=el('div','tc-studio-stage');canvas.style.backgroundColor=config.background||'#000';stage.append(canvas);left.append(stage,readout);
    header.append(el('small','','TEXT STUDIO'),title);
    body.append(left,controls);footer.append(error);modal.append(header,body,footer);
    function button(box,text,click,name=text){
      const b=el('button','btn btn-sm',text);b.type='button';b.setAttribute('aria-label',name);b.title=name;b.onclick=click;box.append(b);return b;
    }
    button(header,'×',()=>modal.close(),'Close text studio');
    function field(box,label,node,key){
      const row=el('label','',label);node.dataset.studio=key;node.setAttribute('aria-label',label);row.append(node);box.append(row);return node;
    }
    function menu(box,title,items,key,value,change){
      const select=field(box,title,el('select','form-select'),key);
      for(const [id,text] of Object.entries(items))select.append(new Option(text,id));
      select.value=value;select.onchange=()=>{change(select.value);refresh();};return select;
    }
    const rows=()=>{const group=el('div','tc-studio-grid');controls.append(group);return group;};
    function check(box,text,value,change){
      const row=el('label','tc-check'),input=el('input','form-check-input');input.type='checkbox';input.checked=value;
      row.append(input,document.createTextNode(text));box.append(row);input.onchange=()=>{change?.(input.checked);refresh();};return input;
    }
    function step(box,title,obj,key,fallback=0,min=null,max=null){
      const group=el('div','tc-step'),label=el('span','',title),input=el('input','form-control');
      input.type='number';input.value=obj[key]??fallback;input.dataset.studio=key;input.setAttribute('aria-label',title);
      const limits=()=>{const {low,high}=TurtleWidgetLibrary.bounds(key,draft,config);input.min=min??low;input.max=max??high;};
      limits();input.onfocus=limits;
      const update=()=>{
        if(input.value==='')return;
        limits();obj[key]=Math.min(+input.max,Math.max(+input.min,Math.round(+input.value)));
        if(key==='fontSize')fixed(obj[key]);refresh();
      };
      input.oninput=update;input.onchange=()=>{input.value=obj[key]??fallback;};
      group.append(label);
      for(const delta of [-1,1]){
        if(delta>0)group.append(input);
        button(group,delta>0?'+':'−',()=>{
          const measured=w.type==='countdown'&&part&&crop&&!obj[key]?(key==='partWidth'?crop[2]:key==='partHeight'?crop[3]:null):null;
          input.value=(key==='fontSize'&&!obj[key]?actual:measured??obj[key]??fallback)+delta;
          update();input.onchange();
        },(delta>0?'Increase ':'Decrease ')+title);
      }
      box.append(group);return input;
    }
    let actual=style.fontSize||draft.h,version=0,uploading=false;
    function fixed(value){
      style.textSizing=value?'height':'fit';sizing.value=style.textSizing;style.integerScale=false;
      if(value)style.textMetrics='natural';
      height.value=value;style.fontSize=value;
    }
    if(w.type==='clock'){
      const {captionPositions,periodPositions}=TurtleClockWidgets;
      for(const [id,key,name,pos] of [['ampm','clockShowAmPm','AM / PM','clockAmPmPosition'],
          ['date','clockShowDate','date caption','clockDatePosition'],['weather','clockShowWeather','weather caption','clockWeatherPosition']]){
        if(part&&part!==id)continue;
        const group=el('div','tc-clock-parts');
        controls.append(group);
        const toggle=check(group,'Show '+name,!!draft[key],v=>{
          draft[key]=v;
          if(v&&draft.textStyles?.[id])draft.textStyles[id].visible=true;
          options.hidden=!v;
        });
        toggle.dataset.studio=key;
        const options=el('div','tc-clock-parts');options.hidden=!draft[key];group.append(options);
        const period=id==='ampm';
        const select=menu(options,name+' position',period?periodPositions:captionPositions,pos,draft[pos]||(period?'inline':'bottom'),v=>{
          draft[pos]=v;
          if(period)coords.hidden=v!=='free';
        });
        const coords=el('div','tc-studio-grid');
        if(period){
          options.append(coords);coords.hidden=select.value!=='free';
          step(coords,'Panel X',draft,'clockAmPmX',0,0,config.width-1);
          step(coords,'Panel Y',draft,'clockAmPmY',0,0,config.height-1);
          options.append(el('small','','Drag AM / PM in the main preview to move it. Select it there for its own font and size.'));
        }
        if(id==='date'){
          const wrap=el('div','tc-date-controls');options.append(wrap);
          const input=field(wrap,'Date format',el('input','form-control'),'clockDateFormat');
          input.maxLength=80;input.value=draft.clockDateFormat??'%a %b %d';
          input.oninput=()=>{draft.clockDateFormat=input.value;refresh();};
          TurtleClockWidgets.dateHelp(el,input,R.parts(inputs.timestamp,tz),draft);
        }
      }
      if(!part)check(controls,'Leading zero on hour',!!draft.clockLeadingZero,v=>draft.clockLeadingZero=v).dataset.studio='clockLeadingZero';
    }
    const sizing=menu(controls,'Sizing',{fit:'Fit inside box',height:'Fixed height',native:'Native grid'},'textSizing',style.textSizing||w.textSizing||'fit',v=>{
      style.textSizing=v;
      if(v==='height')fixed(style.fontSize||actual);
      if(v==='fit'){style.fontSize=0;height.value=0;}
    });
    const sizes=rows(),height=step(sizes,'Text height',style,'fontSize',0,0,w.type==='ticker'?512:2048);
    step(sizes,'Letter spacing',style,'letterSpacing',w.letterSpacing||0);
    const row=rows();
    if(part){
      const countdown=w.type==='countdown';
      step(row,countdown?'Box width (0 = auto)':'Cell width',style,'partWidth');step(row,countdown?'Row height (0 = auto)':'Cell height',style,'partHeight');
      const shift=rows();step(shift,'Shift X',style,'textOffsetX');step(shift,'Shift Y',style,'textOffsetY');
    }else{
      step(row,'Box width',draft,'w');step(row,'Box height',draft,'h');
      if(w.locked)for(const node of row.querySelectorAll('button,input'))node.disabled=true;
    }
    const family=field(controls,'Typeface',el('select','form-select'),'font');
    function fillFonts(){
      family.replaceChildren();
      for(const f of fonts){
        const group=el('optgroup');group.label=f.name;
        for(const [face,id] of Object.entries(f.styles)){
          const name=f.source==='Built-in pixel font'?faceNames[id]||({mini:'Seven segment · 5 × 9'}[face])||f.name:
            f.name+(face==='regular'?'':' · '+(face==='boldItalic'?'Bold italic':face[0].toUpperCase()+face.slice(1)));
          group.append(new Option(name,id));
        }
        family.append(group);
      }
      family.value=style.font;
    }
    function choose(id){
      const f=fonts.find(f=>Object.values(f.styles).includes(id));if(!f)return;
      style.font=id;style.fontFamily=f.name;style.fontStyle=Object.keys(f.styles).find(k=>f.styles[k]===id);
      delete style.fontMissing;style.textMetrics='natural';family.value=id;
    }
    fillFonts();family.onchange=()=>{choose(family.value);refresh();};
    const options=rows();
    menu(options,'Align',{left:'Left',center:'Center',right:'Right'},'align',style.align||'center',v=>style.align=v);
    const color=field(options,'Color',el('input','form-control'),'color');color.type='color';color.value=style.color||'#ffffff';color.oninput=()=>{style.color=color.value;refresh();};
    if(part||w.type==='text'||w.type==='ticker'&&w.source!=='espn'){
      const input=field(controls,part?'Override · {value} keeps live data':'Text',el('textarea','form-control'),'text');
      input.value=style.text||'';input.placeholder=part?'{value}':'';input.maxLength=part?200:w.type==='ticker'?6000:500;
      input.oninput=()=>{style.text=input.value;refresh();};
    }
    const details=el('details');details.append(el('summary','','Spacing & rendering'));controls.append(details);
    const grid=el('div','tc-studio-grid');details.append(grid);step(grid,'Word space',style,'wordSpacing',0);const widthPercent=step(grid,'Letter width %',style,'textWidth',100);
    if(w.type==='countdown'&&part&&part!=='icon'){
      const fit=button(controls,'Fit width at current text height',()=>{
        if(!selectedCell||!crop||!actual)return;
        const [boxWidth,boxHeight]=crop.slice(2),pad=2*(style.textPadding||0);
        const innerW=Math.min(boxWidth,style.partWidth||boxWidth),innerH=Math.min(boxHeight,style.partHeight||boxHeight);
        const {left,right}=R.effectInsets({...draft,...style},innerH);
        const room=Math.max(1,innerW-left-right-pad),value=style.text?style.text.replaceAll('{value}',selectedCell.text||''):selectedCell.text||'';
        const low=+widthPercent.min||25,font=R.textFont({...draft,...style});
        let percent=100;
        while(percent>low&&R.runWidth(value,{...draft,...style,textWidth:percent},font,actual)>room)percent--;
        style.textWidth=percent;widthPercent.value=percent;refresh();
      });
      fit.title='Keep the current text height and reduce letter width only as needed to fit this section';
    }
    if(w.type!=='ticker'){step(grid,'Line gap',style,'lineGap');step(grid,'Padding',style,'textPadding');}
    const edges=menu(details,'Outline font edges',{crisp:'Crisp',smooth:'Smooth'},'rendering',style.fontRendering||'crisp',v=>style.fontRendering=v);
    const file=el('input');file.type='file';file.hidden=true;file.accept='.ttf,.otf';controls.append(file);
    const actions=rows();
    const importButton=button(actions,'＋ Upload font',()=>file.click(),'Upload TTF or OTF font');
    file.onchange=async()=>{
      if(!file.files[0])return;
      uploading=importButton.disabled=apply.disabled=true;error.textContent='Checking font…';
      try{
        const result=await upload(file.files[0]);
        if(!modal.open)return;
        fonts=result.catalog;fillFonts();choose(result.font);refresh();
      }catch(e){error.textContent=e.message;}
      finally{file.value='';uploading=importButton.disabled=apply.disabled=false;}
    };
    const help=el('details');help.append(el('summary','','How sizing works'),el('p','','Change text height to lock the line in pixels. A smaller box clips the edges. Fit follows the box. Native uses the original bitmap grid. A cell of 0 uses the full section. Uploaded fonts stay on this player, even if you cancel. Use fonts you have permission to install.'));
    if(w.type==='countdown'&&part)help.append(el('p','','Countdown title and caption rows grow with fixed text height or an explicit row height. The number uses the remaining space. Box width limits the text inside its column; 0 uses the full column.'));
    left.append(help);
    let crop;
    let selectedCell;
    const exportBtn=button(actions,'Export pixel SVG',()=>{
      try{
        const data=svg(canvas,crop),link=el('a');
        link.download='Turtle-Clock-'+(part||w.type)+'.svg';
        link.href=URL.createObjectURL(new Blob([data],{type:'image/svg+xml'}));link.click();
        setTimeout(()=>URL.revokeObjectURL(link.href),10000);
      }catch(e){error.textContent=e.message;}
    });
    help.append(el('p','','Exports this frame as pixel paths with the box dimensions. Live values become a still snapshot.'));
    exportBtn.disabled=true;
    const match=el('details','tc-match'),targets=[];
    const isDay=weekday(w);
    const compatible=other=>isDay?weekday(other):other.type===w.type&&(!['weekday','weekdays'].includes(w.type)||!weekday(other));
    for(const scene of config.scenes)for(const other of scene.widgets){
      if(other===w||other.locked||!compatible(other))continue;
      if(part&&!board&&other.type==='countdown'&&other.countdownStyle==='plain'&&part!=='value')continue;
      targets.push({other,name:scene.name+' / '+other.name+' · '+other.w+' × '+other.h});
    }
    const chosen=()=>targets.filter(t=>t.input.checked);
    let boxes,positions,colors;
    if(targets.length){
      const list=el('div','tc-match-list');
      match.append(el('summary','','Match across scenes · '+targets.length),el('small','','Copy typeface, sizing and spacing'));
      const all=check(match,'All matching layers',false,v=>targets.forEach(t=>t.input.checked=v));
      for(const t of targets)t.input=check(list,t.name,false,()=>{
        all.checked=chosen().length===targets.length;all.indeterminate=chosen().length>0&&!all.checked;
      });
      match.append(list);
      colors=check(match,'Also match color',false);
      if(!part){
        boxes=check(match,'Also match box size',false);
        positions=check(match,'Also match position',false);
      }
      left.append(match);
    }
    const days=el('div','tc-days');
    const label=(item,i)=>R.calendarName(item,'weekday',i,item.weekdayFormat==='short',true);
    function space(item){
      const {left,right,top,bottom}=R.effectInsets(item),pad=2*(item.textPadding||0);
      return [item.w-left-right-pad,item.h-top-bottom-pad];
    }
    function matches(item,n){
      const [width,h]=space(item);
      return n<=h&&Array.from({length:7},(_,i)=>label(item,i)).every(t=>R.runWidth(t,item,R.textFont(item),n)<=width);
    }
    if(isDay&&!w.textTemplate){
      left.insertBefore(days,help);
      const fit=button(left,'Fit all 7 days at one height',()=>{
        const items=[draft,...chosen().map(({other})=>({...other,...Object.fromEntries(typeKeys.map(k=>[k,draft[k]])),...(boxes?.checked?{w:draft.w,h:draft.h}:{})}))];
        let n=Math.min(...items.map(v=>space(v)[1]));
        for(const item of items){item.integerScale=false;item.textMetrics='natural';}
        while(n>0&&!items.every(item=>matches(item,n)))n--;
        if(!n){error.textContent='Enlarge the smallest box first.';return;}
        fixed(n);refresh();
      });
      left.insertBefore(fit,help);
    }
    function refresh(){
      const mine=++version;exportBtn.disabled=true;
      edges.parentElement.hidden=fonts.some(f=>f.source==='Built-in pixel font'&&Object.values(f.styles).includes(style.font));
      requestAnimationFrame(async()=>{
        if(mine!==version||!modal.open||uploading)return;
        error.textContent='';apply.textContent=chosen().length?'Apply to '+(chosen().length+1)+' layers':'Apply';
        const {timestamp,weather,sports}=inputs;
        const item={...draft,x:0,y:0,hidden:false,layerAnimate:false,layerRotate:0,layerX:0,layerY:0,layerScale:100,
          layerFlipX:false,layerFlipY:false,inTransition:'none',outTransition:'none',startDelay:0,displaySeconds:0};
        const detached=item.type==='clock'&&item.clockShowAmPm&&item.clockAmPmPosition==='free';
        if(detached)Object.assign(item,{x:draft.x,y:draft.y});
        const preview={width:detached?config.width:item.w,height:detached?config.height:item.h,widgets:[item],background:config.background||'#000000',brightness:100,birthdays:config.birthdays};
        try{
          if(!canLoad()){readout.textContent='Preview paused during playback.';return;}
          await R.load();await Promise.all([R.loadFonts(preview),R.loadEmoji(preview,timestamp,tz)]);
          if(!modal.open||mine!==version||!canLoad())return;
          const metrics={id:item.id,part,cells:new Map()};
          preview._transparent=true;
          R.draw(canvas,preview,timestamp,weather,tz,sports,1,null,metrics);
          const cells=(metrics.cells.get(item.id)||[]).filter(c=>c.part===part);
          const distance=cell=>Math.abs(cell.rect[0]-hit.rect[0])+Math.abs(cell.rect[1]-hit.rect[1]);
          const cell=hit?cells.sort((a,b)=>distance(a)-distance(b))[0]:cells[0];
          selectedCell=cell;crop=cell?.rect;
          if(crop&&detached&&!cell.free)crop=[crop[0]+item.x,crop[1]+item.y,...crop.slice(2)];
          if(crop){
            // Outline the selected cell on a separate preview layer. Keep the SVG clean.
            const [x,y,a,b]=crop;
            const masked=el('canvas');masked.width=preview.width;masked.height=preview.height;
            const ink=masked.getContext('2d');
            ink.drawImage(canvas,0,0);ink.fillStyle='#030b17a0';ink.fillRect(0,0,preview.width,preview.height);
            ink.clearRect(x,y,a,b);ink.drawImage(canvas,x,y,a,b,x,y,a,b);
            ink.strokeStyle='#4fbcff';ink.strokeRect(x-.5,y-.5,a+1,b+1);
            masked.style.backgroundColor=canvas.style.backgroundColor;
            masked.setAttribute('aria-label',title.textContent);
            stage.replaceChildren(masked);
          }else if(!canvas.isConnected)stage.replaceChildren(canvas);
          exportBtn.disabled=!!part&&!cell;
          actual=cell?.height||metrics.height||style.fontSize||cell?.rect[3]||item.h;
          const mode=sizing.value==='height'?'Fixed':sizing.selectedOptions[0].text;
          let [boxWidth,boxHeight]=crop?crop.slice(2):[item.w,item.h];
          const reservedWidth=boxWidth,reservedHeight=boxHeight;
          if(w.type==='countdown'&&part&&cell){boxWidth=Math.min(boxWidth,style.partWidth||boxWidth);boxHeight=Math.min(boxHeight,style.partHeight||boxHeight);}
          readout.textContent=boxWidth+' × '+boxHeight+' px'+(reservedWidth!==boxWidth||reservedHeight!==boxHeight?' inside '+reservedWidth+' × '+reservedHeight+' px':'')+'  ·  '+(part&&!cell?'Section outside this frame':mode+' · '+actual+' px');
          if(metrics.clipped||actual>boxHeight)error.textContent='Text is clipped. Use Fit inside box or enlarge the box.';
          else if(actual<5)error.textContent='Below 5 px. Enlarge the box or shorten the text.';
          else if(part&&cell&&sizing.value==='height'&&style.fontSize>actual)error.textContent='This section limits text to '+actual+' px.';
          if(days.isConnected){
            days.replaceChildren();
            for(let i=0;i<7;i++){
              const tile=el('canvas');tile.title=label(item,i);
              R.draw(tile,{...preview,widgets:[{...item,type:'text',text:tile.title}]},timestamp,weather,tz);
              days.append(tile);
            }
            if(sizing.value==='height'&&!matches(item,actual))error.textContent='Some weekdays may clip. Try Fit all 7 days.';
          }
        }catch(e){error.textContent=e.message;}
      });
    }
    button(footer,'Cancel',()=>modal.close());
    const apply=button(footer,'Apply',()=>{
      const others=chosen();
      for(const {other} of others){
        if((boxes?.checked?draft.w:other.w)+(positions?.checked?draft.x:other.x)>config.width||
           (boxes?.checked?draft.h:other.h)+(positions?.checked?draft.y:other.y)>config.height){
          error.textContent='A matching box would leave the panel. Match position too or reduce its size.';return;
        }
      }
      try{
        commit(()=>{
          if(w.type==='clock'){
            copyKeys(w,draft,TurtleClockWidgets.clockKeys);
            for(const [key,flag] of [['ampm','clockShowAmPm'],['date','clockShowDate'],['weather','clockShowWeather']]){
              if(w[flag]&&w.textStyles?.[key]&&draft.textStyles?.[key]?.visible)w.textStyles[key].visible=true;
            }
          }
          const selected=section(w,part);
          copyKeys(selected,style,[...typeKeys,'color','align','textPadding',...(part?['text','partWidth','partHeight','textOffsetX','textOffsetY']:['w','h','text'])]);
          for(const {other} of others){
            const target=section(other,part);
            copyKeys(target,style,typeKeys);
            if(colors.checked)target.color=style.color;
            if(boxes?.checked)copyKeys(other,draft,['w','h']);
            if(positions?.checked)copyKeys(other,draft,['x','y']);
          }
        });
        modal.close();
      }catch(e){error.textContent=e.message;}
    });
    apply.classList.add('tc-primary');
    (document.fullscreenElement||document.getElementById('turtle-clock')).append(modal);
    modal.onclose=()=>{version++;modal.remove();};modal.showModal();refresh();
  }
  window.TurtleStudio={open,svg};
})();
