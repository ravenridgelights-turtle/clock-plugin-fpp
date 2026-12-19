/* Reusable visual templates live on the editing device. Always validate before applying. */
(() => {
  'use strict';
  window.TurtleTemplates=({$,tool,element,api,action,capture,apply})=>{
    const key='tc-design-templates-v1',list=$('saved-templates'),title=$('template-name');
    const toolbar=$('template-actions');
    let designs=[];
    const clean=name=>String(name||'').trim().slice(0,80);
    function update(index){
      list.replaceChildren(...designs.map((d,i)=>new Option((d.scene?'Scene · ':d.visual.widgets.length>1?'Layers · ':'Widget · ')+d.name,i)));
      list.selectedIndex=index??0;
      for(const b of toolbar.children)b.disabled=!designs.length;
    }
    function persist(entries,index){
      try{localStorage.setItem(key,JSON.stringify(entries));}catch(_){throw new Error('Browser storage is full or disabled. Export a template before freeing space.');}
      designs=entries;update(index);
    }
    try{
      const stored=JSON.parse(localStorage.getItem(key));
      if(Array.isArray(stored))designs=stored.filter(d=>d&&typeof d.name==='string'&&d.visual);
    }catch(_){}
    async function checked(d){
      if(!d||d.format!=='turtle-design-1'||!d.visual||!Array.isArray(d.visual.widgets)||!d.scene&&(!d.visual.widgets.length||d.visual.widgets.length>40))throw new Error('Choose a Turtle Clock visual template.');
      const {width,height,widgets,brightness,background,backgroundImage,backgroundFit,backgroundOpacity}=d.visual;
      const safe=widgets.map(w=>({...w,trigger:false,sequence:'',scoreboardActions:false,scoreActions:{}}));
      const request={width,height,widgets:safe,enabled:false};
      if(d.scene)Object.assign(request,{brightness,background,backgroundImage,backgroundFit,backgroundOpacity});
      const result=await api('validate',{config:request});
      const visual={width:result.width,height:result.height,widgets:result.widgets};
      if(d.scene)for(const field of ['brightness','background','backgroundImage','backgroundFit','backgroundOpacity'])visual[field]=result[field];
      return {format:d.format,name:clean(d.name)||'Design',scene:!!d.scene,duration:Math.min(86400,Math.max(1,Math.round(+d.duration||15))),visual};
    }
    function add(d){persist([...designs,d],designs.length);title.value='';}
    for(const [label,scene] of [['Save widget',false],['Save scene',true]]){
      tool($('template-capture'),label+' as a reusable template',label,async()=>{
        const d=capture(scene);d.format='turtle-design-1';d.name=clean(title.value)||d.name;
        add(await checked(d));
      });
    }
    function selected(){return designs[list.selectedIndex];}
    tool(toolbar,'Use selected template','Insert',async()=>apply(await checked(selected())));
    tool(toolbar,'Rename selected template','Rename',()=>{
      if(!clean(title.value))throw new Error('Enter a template name first.');
      persist(designs.map(d=>d===selected()?{...d,name:clean(title.value)}:d),list.selectedIndex);title.value='';
    });
    tool(toolbar,'Copy selected template','Copy',()=>add({...selected(),name:clean(selected().name+' copy')}));
    tool(toolbar,'Export selected template','Export',()=>{
      const blob=new Blob([JSON.stringify(selected(),null,2)],{type:'application/json'});
      const a=element('a');a.href=URL.createObjectURL(blob);a.download='Turtle_Design.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
    });
    tool(toolbar,'Remove selected template','Remove',()=>{
      if(confirm('Remove this saved template from this browser?'))persist(designs.filter(d=>d!==selected()),0);
    });
    $('template-import').onchange=e=>action(async()=>{
      const file=e.target.files[0];e.target.value='';if(!file)return;
      if(file.size>512*1024)throw new Error('This template exceeds the layout request limit.');
      add(await checked(JSON.parse(await file.text())));
    });
    update();
  };
})();
