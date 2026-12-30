/* The widget list and its shortcuts contain only local preferences. */
(() => {
  'use strict';
  let schema;
  function configure(value){
    if(!value?.shared||!value.widgets||!value.limits)throw Error('Reload the designer after updating the clock service.');
    schema=value;
  }
  function defaults(type){
    // Never share mutable style, league or palette lists across layers.
    return JSON.parse(JSON.stringify({...schema.shared,...schema.widgets[type]}));
  }
  const knownFields=()=>Object.assign({},schema.shared,...Object.values(schema.widgets));
  function bounds(key,w,canvas){
    const edge={x:canvas.width-w.w,y:canvas.height-w.h,w:canvas.width-w.x,h:canvas.height-w.y};
    if(w.type==='ticker'&&key==='fontSize')edge.fontSize=512;
    const [low,high]=schema.limits[key]||[1,2048];
    const limit=Object.hasOwn(edge,key)&&Number.isFinite(edge[key])?edge[key]:high;
    return {low,high:limit,decimal:schema.decimal.includes(key)};
  }
  const groups={
    'Text and signs':['text','ticker','tune'],
    'Clocks and events':['clock','date','weekday','weekdays','countdown','birthday'],
    'Media and sports':['image','video','scoreboard'],
    Weather:['temperature','weather','icon','humidity','wind'],
    'Shapes and borders':['shape','line','rectangle','marquee']
  };
  const examples={
    text:['Aa','Write a message or use live values'],ticker:['⇠','Scroll text or a sports feed'],
    tune:['FM','Show a radio station and frequency'],clock:['◷','Digital, styled or analog time'],
    date:['31','Show the current date'],weekday:['Fr','Display today’s weekday'],
    weekdays:['▥','Highlight today in the week'],countdown:['⌛','Count down to a holiday or date'],
    birthday:['♧','Show names from the birthday calendar'],image:['▧','Show a still picture or animated GIF'],
    video:['▶','Play a file or stream'],scoreboard:['VS','Follow a team or one specific game'],
    temperature:['°','Display the outdoor temperature'],weather:['☁','Show local conditions'],
    icon:['☀','Draw current weather'],humidity:['%','Show relative humidity'],wind:['≋','Display wind speed'],
    shape:['★','Add a geometric shape'],line:['━','Divide areas of the panel'],
    rectangle:['□','Frame a region'],marquee:['▤','Animate a border']
  };
  function icon(element,kind){
    const mark=element('span','tc-widget-symbol',examples[kind]?.[0]||'');
    mark.setAttribute('aria-hidden','true');return mark;
  }
  function start({$,element,labels,add,preview,allowed}){
    const palette=$('palette'),search=$('widget-search'),sample=$('widget-example');
    function read(name){
      try{const data=JSON.parse(localStorage.getItem('tc-widget-'+name));if(Array.isArray(data))return data.filter(k=>typeof k==='string'&&Object.hasOwn(labels,k));}catch(_){}
      return [];
    }
    function write(name,values){try{localStorage.setItem('tc-widget-'+name,JSON.stringify(values));}catch(_){}}
    let favorites=read('favorites'),recent=read('recent');
    const folders=new Map();
    function row(kind,shortcut){
      const line=element('div','tc-choice'),b=element('button','btn btn-outline-secondary',labels[kind]);
      b.type='button';b.draggable=true;b.dataset[shortcut?'shortcut':'type']=kind;
      b.prepend(icon(element,kind));b.title=examples[kind][1]+' · Click or drag onto the panel';
      b.onclick=()=>add(kind);b.ondragstart=e=>e.dataTransfer.setData('text/plain',kind);
      b.onfocus=b.onmouseenter=()=>{if($('widget-samples').checked)preview(kind,sample);};
      b.disabled=!allowed(kind);line.append(b);
      if(!shortcut){
        const star=element('button','btn btn-sm tc-favorite',favorites.includes(kind)?'★':'☆');
        const label='Favorite '+labels[kind];
        star.type='button';star.title=label;star.setAttribute('aria-label',label);
        star.setAttribute('aria-pressed',String(favorites.includes(kind)));
        star.onclick=()=>{
          favorites=favorites.includes(kind)?favorites.filter(k=>k!==kind):[kind,...favorites];
          write('favorites',favorites);star.textContent=favorites.includes(kind)?'★':'☆';
          star.setAttribute('aria-pressed',String(favorites.includes(kind)));shortcuts();
        };
        line.append(star);
      }
      line.dataset.search=[kind,labels[kind],examples[kind][1]].join(' ').toLowerCase();return line;
    }
    function group(name,items,shortcut=false){
      const box=element('details','tc-picker-group'),heading=element('summary','small fw-semibold',name);
      box.open=true;box.append(heading);
      for(const k of items)box.append(row(k,shortcut));
      palette.append(box);folders.set(name,box);return box;
    }
    function shortcuts(){
      for(const [heading,items] of [['Favorites',favorites],['Recent',recent.filter(k=>!favorites.includes(k))]]){
        const box=folders.get(heading);
        box.replaceChildren(box.firstChild,...items.map(k=>row(k,true)));
        box.hidden=items.length===0||!!search.value.trim();
      }
    }
    group('Favorites',[]);group('Recent',[]);shortcuts();
    for(const [name,types] of Object.entries(groups))group(name,types);
    search.oninput=()=>{
      const q=search.value.trim().toLowerCase();shortcuts();
      for(const name of Object.keys(groups)){
        const box=folders.get(name);
        for(const line of box.querySelectorAll('.tc-choice'))line.hidden=!(line.dataset.search+' '+name.toLowerCase()).includes(q);
        box.hidden=!box.querySelector('.tc-choice:not([hidden])');
        if(q&&!box.hidden)box.open=true;
      }
    };
    $('widget-samples').onchange=()=>{sample.hidden=true;};
    return {
      recent(kind){recent=[kind,...recent.filter(k=>k!==kind)].slice(0,3);write('recent',recent);shortcuts();},
      refresh(){for(const btn of palette.querySelectorAll('[data-type],[data-shortcut]'))btn.disabled=!allowed(btn.dataset.type||btn.dataset.shortcut);}
    };
  }
  window.TurtleWidgetLibrary={start,icon,defaults,knownFields,configure,bounds,get resets(){return schema.resets;}};
})();
