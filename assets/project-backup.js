/* A standard, uncompressed ustar archive. Never extract user-controlled paths.
   Read headers and one referenced asset at a time, even for large videos. */
(()=>{
  'use strict';
  const utf8=new TextEncoder(),decoder=new TextDecoder('utf-8',{fatal:true});
  const digits=n=>n.toString(8);
  const round=n=>Math.ceil(n/512)*512;
  const clips=/^videos\/[a-f0-9]{32}\.(mp4|mkv|webm|mov|avi|m4v|ts)$/;
  const photos=/^images\/[a-f0-9]{32}\.png$/;
  function sum(header){return header.reduce((n,b,i)=>n+(i>=148&&i<156?32:b),0);}
  function header(name,size){
    const h=new Uint8Array(512),set=(p,s)=>h.set(utf8.encode(s),p);
    set(0,name);set(100,'0000600');set(108,'0000000');set(116,'0000000');
    set(124,digits(size).padStart(11,'0'));set(136,digits(Math.floor(Date.now()/1000)).padStart(11,'0'));
    set(156,'0');set(257,'ustar');set(263,'00');
    set(148,digits(sum(h)).padStart(6,'0')+'\0 ');return h;
  }
  function references(config){
    const images=new Set(),videos=new Set();
    function visit(w){
      if(w.image)images.add(w.image);
      if(w.fallbackImage)images.add(w.fallbackImage);
      if(w.type==='video'&&w.videoSource!=='url'&&w.videoFile&&!w.videoFile.startsWith('fpp:'))videos.add(w.videoFile);
      for(const part of w.celebrationCustom?.widgets||[])visit(part);
    }
    for(const scene of config.scenes){
      if(scene.backgroundImage)images.add(scene.backgroundImage);
      for(const w of scene.widgets)visit(w);
    }
    return {images,videos};
  }
  function unpack(encoded){return Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));}
  async function write(config,favorites,api,emit,progress){
    const refs=references(config),total=refs.images.size+refs.videos.size;
    const manifest={format:'turtle-clock-1',config,favorites,images:[],videos:[]};
    let done=0;
    const pad=async size=>{if(size%512)await emit(new Uint8Array(round(size)-size));};
    for(const id of refs.images){
      if(!/^[a-f0-9]{32}$/.test(id))throw Error('Invalid image reference.');
      progress(++done,total);
      const {data,...meta}=await api('export_image',{id}),bytes=unpack(data);
      await emit(header('images/'+id+'.png',bytes.length));await emit(bytes);await pad(bytes.length);
      manifest.images.push(meta);
    }
    for(const id of refs.videos){
      if(!/^[a-f0-9]{32}$/.test(id))throw Error('Invalid video reference.');
      progress(++done,total);
      let offset=0,size,ext;
      do{
        const part=await api('export_video',{id,offset});
        if(offset===0){
          size=part.size;ext=part.ext;
          const path='videos/'+id+ext;
          if(!clips.test(path)||!Number.isSafeInteger(size)||size<1||size>67108864)throw Error('Unsupported video.');
          manifest.videos.push({id,ext,name:part.name});await emit(header(path,size));
        }
        const bytes=unpack(part.data);
        if(!bytes.length||offset+bytes.length>size||size!==part.size||ext!==part.ext)throw Error('Video changed during backup.');
        await emit(bytes);offset+=bytes.length;
      }while(offset<size);
      await pad(size);
    }
    const json=utf8.encode(JSON.stringify(manifest));
    if(json.length>4194304)throw Error('Project metadata exceeds 4 MiB.');
    await emit(header('project.json',json.length));await emit(json);await pad(json.length);await emit(new Uint8Array(1024));
  }
  async function save(config,favorites,api,progress){
    const name='Turtle_Clock_Project.tar';
    let stream=null;
    if(window.showSaveFilePicker&&window.isSecureContext&&window.top===window){
      try{const handle=await window.showSaveFilePicker({suggestedName:name});stream=await handle.createWritable();}
      catch(e){if(e.name==='AbortError')return false;if(e.name!=='SecurityError')throw e;}
    }
    const chunks=[];
    try{
      await write(config,favorites,api,stream?part=>stream.write(part):part=>chunks.push(new Blob([part])),progress);
      if(stream)await stream.close();
      else{
        const link=document.createElement('a');
        link.download=name;link.href=URL.createObjectURL(new Blob(chunks,{type:'application/x-tar'}));link.click();
        setTimeout(()=>URL.revokeObjectURL(link.href),60000);
      }
      return true;
    }catch(error){if(stream)await stream.abort().catch(()=>{});throw error;}
  }
  async function read(file){
    const parts=new Map();
    let offset=0,end=false;
    const invalid=()=>{throw Error('Incomplete or unsupported Turtle Clock project archive.');};
    while(offset+512<=file.size){
      const h=new Uint8Array(await file.slice(offset,offset+512).arrayBuffer());offset+=512;
      if(!h.some(Boolean)){
        if(offset+512>file.size||new Uint8Array(await file.slice(offset,offset+512).arrayBuffer()).some(Boolean))invalid();
        end=true;break;
      }
      const str=(i,n)=>decoder.decode(h.slice(i,i+n)).split('\0')[0];
      const name=str(0,100),size=parseInt(str(124,12),8);
      if(h[156]!==48||str(257,6)!=='ustar'||parseInt(str(148,8),8)!==sum(h)||parts.has(name)||
         parts.size>3520||!Number.isSafeInteger(size)||size<1||offset+round(size)>file.size)invalid();
      const max=name==='project.json'?4194304:photos.test(name)?1300000:clips.test(name)?67108864:0;
      if(size>max)invalid();
      parts.set(name,file.slice(offset,offset+size));offset+=round(size);
    }
    if(!end||!parts.has('project.json'))invalid();
    const m=JSON.parse(await parts.get('project.json').text());
    if(m?.format!=='turtle-clock-1'||!Array.isArray(m.config?.scenes)||!Array.isArray(m.images)||!Array.isArray(m.videos)||
       m.images.length>3200||m.videos.length>320)invalid();
    const used=new Set();
    function get(path,id){
      if(!/^[a-f0-9]{32}$/.test(id)||used.has(path)||!parts.has(path))invalid();
      used.add(path);return parts.get(path);
    }
    const assets=m.images.map(im=>({...im,data:get('images/'+im.id+'.png',im.id)}));
    const videos=m.videos.map(v=>({id:v.id,name:String(v.name||'Clip').slice(0,100),ext:v.ext,file:get('videos/'+v.id+v.ext,v.id)}));
    if(used.size+1!==parts.size)invalid();
    return {raw:{...m.config,assets},videos,favorites:m.favorites};
  }
  window.TurtleBackup={save,read,write,references};
})();
