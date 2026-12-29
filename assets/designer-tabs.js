/* Switch among existing controls. Leave editor state and media lifecycle on their original nodes. */
(() => {
  'use strict';
  window.TurtleTabs=({$,element,refresh})=>{
    const app=$('workspace').parentElement,legacy=$('stacked'),left=$('library-tabs'),below=$('data-tabs'),right=$('property-tabs');
    const memory=new Map();
    let side=$('add-widgets').open?'add':'layers',widget='',active='',groups=new Map(),resource='';
    const files={media:'image-library',sports:'data-sports',weather:'data-weather',clock:'data-clock'};
    function tabs(where,title,choices,choose){
      where.setAttribute('role','tablist');where.setAttribute('aria-label',title);where.replaceChildren();
      for(const [value,name] of Object.entries(choices)){
        const b=element('button','btn btn-sm',name);b.type='button';b.dataset.tab=value;
        b.setAttribute('role','tab');b.onclick=()=>choose(value);
        b.onkeydown=e=>{
          const siblings=Array.from(where.children),n=siblings.length,index=siblings.indexOf(b);
          const next={ArrowRight:(index+1)%n,ArrowLeft:(index+n-1)%n,Home:0,End:n-1}[e.key];
          if(next===undefined)return;
          e.preventDefault();siblings[next].click();siblings[next].focus({preventScroll:true});
        };
        where.append(b);
      }
    }
    function mark(box,name){
      for(const b of box.children){
        const selected=name===b.dataset.tab;
        b.setAttribute('aria-selected',String(selected));b.tabIndex=selected||!name?0:-1;
      }
    }
    const collapse=$('collapse-library'),widths=[$('sidebar-width'),$('inspector-width')];
    function columns(){
      const folded=collapse.getAttribute('aria-expanded')==='false';
      $('workspace').classList.toggle('tc-folded',folded);
      collapse.textContent=folded?'Show sidebar':'Hide sidebar';
      for(const input of widths)app.style.setProperty('--'+input.id,input.value+'rem');
      refresh();
    }
    collapse.onclick=()=>{collapse.setAttribute('aria-expanded',String(collapse.getAttribute('aria-expanded')!=='true'));columns();};
    for(const input of widths){
      input.value=localStorage.getItem(input.id)||input.defaultValue;
      input.oninput=columns;
      input.onchange=()=>localStorage.setItem(input.id,input.value);
    }
    $('default-widths').onclick=()=>{
      for(const input of widths){input.value=input.defaultValue;localStorage.removeItem(input.id);}
      collapse.setAttribute('aria-expanded','true');columns();
    };
    columns();
    function library(key){
      if(collapse.getAttribute('aria-expanded')==='false')collapse.click();
      side=key;mark(left,key);
      $('add-widgets').open=side==='add';
      $('library').scrollTop=0;
      left.hidden=legacy.checked;
      $('add-widgets').hidden=!legacy.checked&&key!=='add';
      $('layer-panel').hidden=!legacy.checked&&key!=='layers';
      refresh();
    }
    function data(key,scroll=false){
      resource=key;mark(below,key);
      for(const [k,id] of Object.entries(files)){
        const el=$(id);el.hidden=!legacy.checked&&k!==key;
        if(!legacy.checked||key===k)el.open=key===k;
      }
      if(scroll)(legacy.checked?$(files[key]):below).scrollIntoView({block:'start'});
    }
    function show(key,keep=false){
      if(!groups.has(key))key=groups.keys().next().value||'';
      active=key;mark(right,key);
      if(widget){
        if(memory.size>150)memory.clear();
        memory.set(widget,key);
      }
      for(const [name,nodes] of groups)for(const el of nodes)el.classList.toggle('tc-filtered',!legacy.checked&&key!==name);
      if(!keep)$('inspector').scrollTop=0;
      refresh();
    }
    // The main grid and the sports grid are also used by the field validators.
    // Hide their sections independently, without replacing inputs on tab changes.
    function inspect(w){
      const wrap=$('properties');
      const same=widget===wrap.dataset.widget;
      widget=wrap.dataset.widget;groups=new Map();right.replaceChildren();
      if(!w)return;
      const add=(key,node)=>{
        if(!groups.has(key))groups.set(key,[]);
        groups.get(key).push(node);
      };
      const labels={content:'Content',game:'Game',board:'Layout',parts:'Text parts',type:'Font',position:'Size & position',colors:'Color',motion:'Motion',time:'Timing',effects:'Layer',scores:'Celebrate',commands:'Commands',waiting:'Waiting'};
      if(w.type==='scoreboard')labels.content='Setup';
      const general={'tc-props-position':'position','tc-props-typography':'type','tc-props-colors':'colors','tc-props-movement':'motion','tc-props-transitions':'time','tc-props-sections':'parts'};
      const extras={'tc-picture-motion':'motion','tc-layer-settings':'effects','tc-text-sections':'parts','tc-celebrations':'scores'};
      const main=wrap.firstElementChild;
      for(const el of main.children)add(general[el.id]||'content',el);
      for(const el of Array.from(wrap.children).slice(1,-1)){
        if(!el.classList.contains('tc-sports')||w.type!=='scoreboard'){add(extras[el.id]||'content',el);continue;}
        const grid=el.querySelector('.tc-prop-grid');
        let last='content';
        for(const child of grid.children){
          const name=child.querySelector('[data-prop]')?.dataset.prop||'';
          if(['tc-venue-options','tc-game-stats'].includes(child.id))last='board';
          else if(/^scoreboard(Card|Stat$|Waiting|Offline|TeamLabel)/.test(name))last='waiting';
          else if(/^scoreboard(Layout|Info|Names|Page|Message|Hide|Weather|Celsius|Clock|Field|Ribbon|Ticks|Live|TopClock)/.test(name)||name==='accent')last='board';
          else if(/^scoreboard(League|Team|Game|Delay)/.test(name))last='content';
          add(last,child);
        }
        for(const child of el.children){
          if(child===grid)continue;
          const name=child.querySelector('[data-prop]')?.dataset.prop;
          add(child.hasAttribute('data-score-actions')?'commands':/^scoreboard(Logos|Details)/.test(name)?'board':'content',child);
        }
      }
      if(!legacy.checked){
        for(const note of wrap.querySelectorAll('p.small.text-body-secondary,small.tc-wide')){
          if(note.textContent.length<86||note.children.length||note.closest('[role="alert"],[data-score-actions]')||note.id)continue;
          const help=element('details','tc-inline-help tc-wide'),summary=element('summary','small','Tips');
          summary.title=note.textContent;
          note.replaceWith(help);help.append(summary,note);
          for(const list of groups.values()){
            const index=list.indexOf(note);
            if(index>=0)list[index]=help;
          }
        }
      }
      const choices=Object.fromEntries(Object.entries(labels).filter(([k])=>groups.has(k)));
      tabs(right,'Widget controls',choices,k=>{show(k);for(const node of groups.get(k))if(node.tagName==='DETAILS'&&!node.classList.contains('tc-inline-help'))node.open=true;});
      right.hidden=legacy.checked;
      show(memory.get(widget),same);
    }
    function reveal(node){
      for(const [key,list] of groups)if(list.some(el=>el.contains(node)))show(key);
      for(let el=node;el&&el!==$('properties');el=el.parentElement)if(el.tagName==='DETAILS')el.open=true;
    }
    tabs(left,'Scene tools',{add:'Add widget',layers:'Layers'},library);
    tabs(below,'Library and services',{media:'Media',sports:'Sports ticker',weather:'Weather',clock:'Clock & countdown'},key=>data(resource===key?'':key));
    $('open-media').onclick=()=>data('media',true);
    $('jump').addEventListener('click',e=>{
      const jump=e.target.closest('[data-jump]')?.dataset.jump;
      if(jump==='add-widgets'||jump==='layer-panel')library(jump==='add-widgets'?'add':'layers');
    },true);
    function mode(){
      app.classList.toggle('tc-tabbed',!legacy.checked);
      $('view-mode').textContent=legacy.checked?'Tabs off · scroll through all settings':'Tabbed view';
      right.hidden=below.hidden=legacy.checked;library(side);data(resource);show(active,true);
    }
    legacy.checked=localStorage.getItem('tc-stacked')==='true';
    legacy.onchange=()=>{localStorage.setItem('tc-stacked',String(legacy.checked));mode();};
    mode();
    return {inspect,reveal,library};
  };
})();
