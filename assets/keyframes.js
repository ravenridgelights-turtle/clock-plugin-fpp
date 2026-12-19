/* Per-widget motion. Positions and key times are percentages, independent of panel size. */
(() => {
  'use strict';
  const point=(at,overrides={})=>({at,x:0,y:0,scale:100,rotate:0,opacity:100,tint:'#ffffff',ease:'smooth',...overrides});
  const base=(w,end=false)=>point(end?100:0,{
    x:(end?w.layerXEnd:w.layerX)??0,y:(end?w.layerYEnd:w.layerY)??0,
    rotate:(end?w.layerRotateEnd:w.layerRotate)??0,scale:(end?w.layerScaleEnd:w.layerScale)??100,ease:'linear'
  });
  const presets={
    basic:['Start and end',w=>[base(w),base(w,true)]],
    fly:['Fly toward viewer',()=>[point(0,{scale:12,opacity:0}),point(25,{scale:36}),point(68,{scale:100}),
      point(82),point(100,{scale:220,opacity:0,ease:'in'})]],
    drift:['Drift away',()=>[point(0,{scale:140,opacity:0}),point(18),point(45),
      point(100,{scale:8,y:-15,opacity:0,ease:'in'})]],
    bounce:['Bounce across',()=>[point(0,{scale:40,x:-28,y:20}),point(25,{scale:44,x:-14,y:-20,rotate:-12}),
      point(50,{scale:40,y:20}),point(75,{scale:44,x:14,y:-20,rotate:12}),point(100,{scale:40,x:28,y:20})]],
    pulse:['Color pulse',()=>[point(0,{scale:72,tint:'#4bc6ff',opacity:65}),point(50,{tint:'#ffcf4a'}),
      point(100,{scale:72,tint:'#4bc6ff',opacity:65})]],
    twist:['Turn and settle',()=>[point(0,{scale:20,rotate:-180,opacity:0}),point(55,{scale:105,rotate:12,ease:'out'}),
      point(78,{scale:92,rotate:-4}),point(100)]]
  };
  const chosen=new WeakMap();
  window.TurtleKeyframes=({w,box,element,tool,checkpoint,changed,properties,seek})=>{
    const section=element('div','tc-keyframes mt-2 pt-2 border-top');
    box.append(section);
    const top=element('div','tc-actions'),preset=element('select','form-select form-select-sm');
    preset.id='tc-motion-preset';preset.setAttribute('aria-label','Keyframe preset');
    for(const [id,[name]] of Object.entries(presets))preset.append(new Option(name,id));
    section.append(element('strong','small','Motion keyframes'),top);top.append(preset);
    const keys=w.layerKeys||[];
    const replace=()=>{checkpoint();w.layerKeys=presets[preset.value][1](w);w.layerAnimate=true;chosen.set(w,0);changed();properties();};
    tool(top,'Apply keyframe preset',keys.length?'Replace path':'Create path',replace);
    if(!keys.length)return;
    tool(top,'Clear motion keyframes','Clear path',()=>{checkpoint();delete w.layerKeys;chosen.delete(w);changed();properties();});
    for(const input of box.querySelectorAll('[data-prop]')){
      if(/^layer(X|Y|Rotate|Scale)(End)?$/.test(input.dataset.prop))input.disabled=!!w.layerAnimate;
    }
    section.append(element('p','small text-body-secondary my-2',w.layerAnimate?
      'The path replaces start and end transforms. Each point uses a percentage of motion time after this layer appears. Tint multiplies existing colors. White keeps them unchanged.':
      'Turn on Animate position, scale and rotation to use this path.'));
    const picker=element('select','form-select form-select-sm'),actions=element('div','tc-actions my-2'),fields=element('div','tc-prop-grid');
    picker.id='tc-keyframe';picker.setAttribute('aria-label','Motion point');
    section.append(picker,actions,fields);
    let index=Math.min(keys.length-1,chosen.get(w)||0);
    function captions(){
      picker.replaceChildren(...keys.map((k,i)=>new Option((i+1)+' · '+k.at+'% · '+(k.at*(w.layerSeconds||5)/100).toFixed(2)+' s',i)));
      picker.selectedIndex=index;
    }
    function focusPoint(){
      const at=keys[index].at;
      seek((w.startDelay||0)+(w.layerSeconds||5)*(at/100)-(at===100&&w.layerLoop!==false ? .00001 : 0));
    }
    function show(){
      const key=keys[index],last=index===keys.length-1;
      chosen.set(w,index);captions();fields.replaceChildren();actions.replaceChildren();
      tool(actions,'Seek to motion point','Seek',focusPoint);
      tool(actions,'Insert motion point after selected point','Add after',()=>{
        const next=keys[index+1],at=Math.floor((key.at+next.at)/2);
        const localTime=(w.startDelay||0)+(w.layerSeconds||5)*at/100;
        const sample=TurtleLayers.keyStyle({...w,layerOpacity:100},localTime);
        const tint=sample._keyTint?'#'+sample._keyTint.map(c=>c.toString(16).padStart(2,'0')).join(''):'#ffffff';
        checkpoint();
        keys.splice(index+1,0,point(at,{x:Math.round(sample.layerX),y:Math.round(sample.layerY),scale:Math.round(sample.layerScale),
          rotate:Math.round(sample.layerRotate),opacity:Math.round(sample.layerOpacity),tint,ease:next.ease}));
        index++;changed();show();focusPoint();
      },last||keys.length>=16||keys[index+1].at-key.at<2);
      tool(actions,'Remove selected motion point','Remove',()=>{
        checkpoint();keys.splice(index,1);index--;changed();show();focusPoint();
      },index===0||last);
      function input(name,title,control){
        const label=element('label','small',title);
        control.dataset.keyframe=name;control.value=key[name];label.append(control);fields.append(label);
        control.addEventListener('focus',checkpoint,{once:true});
        control.oninput=()=>{
          if(control.type==='number'){
            if(!control.validity.valid||control.value==='')return;
            key[name]=control.valueAsNumber;
          }else key[name]=control.value;
          if(name==='at')captions();
          changed();focusPoint();
        };
        control.onchange=()=>{control.value=key[name];};
      }
      function number(name,title,min,max){
        const el=element('input','form-control form-control-sm');el.type='number';el.step='1';el.min=min;el.max=max;el.required=true;
        input(name,title,el);
      }
      if(index&&!last)number('at','Time (%)',keys[index-1].at+1,keys[index+1].at-1);
      if(index){
        const shape=element('select','form-select form-select-sm');
        for(const [v,title] of Object.entries({linear:'Linear',smooth:'Smooth',in:'Ease in',out:'Ease out',hold:'Hold then jump'}))shape.append(new Option(title,v));
        input('ease','Approach',shape);
      }
      number('x','X offset (%)',-200,200);number('y','Y offset (%)',-200,200);
      number('scale','Scale (%)',1,400);number('rotate','Rotation (°)',-360,360);
      number('opacity','Opacity (%)',0,100);
      const color=element('input','form-control form-control-color');color.type='color';input('tint','Tint',color);
    }
    picker.onchange=()=>{index=picker.selectedIndex;show();focusPoint();};
    show();
  };
})();
