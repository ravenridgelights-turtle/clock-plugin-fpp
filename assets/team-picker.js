/* Search the small, local league catalog. Queries and favorites never leave this browser. */
(() => {
  'use strict';
  const clean=value=>String(value||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
  function close(a,b){
    if(a.length<4||Math.abs(a.length-b.length)>1)return false;
    let i=0;while(i<a.length&&a[i]===b[i])i++;
    if(a.length===b.length)return a.slice(i+1)===b.slice(i+1)||(a[i]===b[i+1]&&a[i+1]===b[i]&&a.slice(i+2)===b.slice(i+2));
    return a.length>b.length?a.slice(i+1)===b.slice(i):b.slice(i+1)===a.slice(i);
  }
  const key=(league,kind)=>'tc-'+league+'-'+kind;
  function read(league,kind){
    try{const ids=JSON.parse(localStorage.getItem(key(league,kind)));return Array.isArray(ids)?ids.slice(0,24):[];}catch(_){return [];}
  }
  function remember(league,kind,id){
    if(!id)return;
    const ids=read(league,kind),others=ids.filter(item=>item!==id);
    if(kind==='recent'||!ids.includes(id))others.unshift(id);
    try{localStorage.setItem(key(league,kind),JSON.stringify(others.slice(0,kind==='recent'?8:24)));}catch(_){}
  }
  function distance(point,t){
    if(![point?.latitude,point?.longitude,t.latitude,t.longitude].every(Number.isFinite))return Infinity;
    const k=Math.PI/180,dy=k*(point.latitude-t.latitude),dx=k*(point.longitude-t.longitude);
    const a=Math.sin(dy/2)**2+Math.cos(k*point.latitude)*Math.cos(k*t.latitude)*Math.sin(dx/2)**2;
    return Math.round(12742*Math.asin(Math.min(1,Math.sqrt(a))));
  }
  function rank(teams,query,league,point=null){
    const q=clean(query).slice(0,70),terms=q.replace(/^ga /,'georgia ').split(' '),favorites=read(league,'favorites'),recent=read(league,'recent');
    const rows=[],city=clean(point?.city),region=clean(point?.region);
    for(const t of teams){
      const name=clean(t.name),abbr=clean(t.abbreviation),text=[name,abbr,clean(t.shortName),clean(t.city),clean(t.state),clean(t.location),clean(t.conference),clean(t.division)].join(' '),words=text.split(' ');
      const km=distance(point,t),state=clean(t.state);
      const local=city&&city===clean(t.city)&&(!region||!state||state===region);
      const priority=favorites.includes(t.id)?0:recent.includes(t.id)?1+recent.indexOf(t.id):
        km<=250?10+km:!Number.isFinite(km)&&local?261:!Number.isFinite(km)&&region&&state===region?262:300;
      let score=0;
      if(q){
        if(q===abbr||q===name)score=0;
        else if(name.startsWith(q))score=1;
        else if(text.includes(q))score=2;
        else if(terms.every(term=>words.some(word=>word.startsWith(term))))score=3;
        else if(terms.every(term=>words.some(word=>word.startsWith(term)||close(term,word))))score=4;
        else continue;
      }
      rows.push({team:t,priority,score});
    }
    return rows.sort((a,b)=>a.score-b.score||a.priority-b.priority||a.team.name.localeCompare(b.team.name)).map(r=>r.team);
  }
  // Read only the visible rows. Browser requests contain IDs, never image URLs.
  function badges({api,available,active,element,requested}){
    const visible=new Set(),next=new Map();
    let timer,busy=false;
    const observer=new IntersectionObserver(entries=>{
      for(const e of entries){
        if(e.isIntersecting&&e.intersectionRatio>0&&e.target.isConnected)visible.add(e.target);
        else visible.delete(e.target);
      }
      refresh();
    });
    function reset(){
      clearTimeout(timer);timer=null;visible.clear();observer.disconnect();
    }
    function remove(list){
      for(const el of list.querySelectorAll('.tc-team-badge')){
        observer.unobserve(el);visible.delete(el);
      }
      list.replaceChildren();
    }
    function add(parent,league,team,selected,pinned=false){
      const el=element('span','tc-team-badge',team.abbreviation||'–');
      el.setAttribute('aria-hidden','true');el.dataset.key=league+'_'+team.id;
      if(/^#[0-9a-f]{6}$/i.test(team.color))el.style.borderColor=team.color;
      el.selectedTeam=selected;el.hasLogo=!!team.logo;
      parent.append(el);
      // A selected countdown logo is needed by the canvas even when the
      // inspector has scrolled past it. All search rows remain lazy.
      if(pinned){visible.add(el);refresh();}else observer.observe(el);
    }
    function refresh(){
      if(!active()||!visible.size)return;
      const versions=available(),now=Date.now();let pending=false;
      for(const el of visible){
        if(!el.isConnected){visible.delete(el);observer.unobserve(el);continue;}
        const key=el.dataset.key,version=versions[key];
        if(!version){
          if(el.hasLogo&&now>=(next.get(key)||0))pending=true;
          continue;
        }
        if(el.dataset.version===version)continue;
        el.dataset.version=version;
        const [league,team]=key.split('_');
        const wanted=()=>active()&&visible.has(el)&&el.isConnected&&el.dataset.version===version;
        TurtleRenderer.teamImage(league,team,version,wanted).then(image=>{
          if(!wanted()||!image){
            if(el.dataset.version===version)delete el.dataset.version;
            return;
          }
          const badge=element('canvas');badge.width=badge.height=28;
          badge.getContext('2d').drawImage(image,0,0,28,28);
          el.replaceChildren(badge);
        });
      }
      if(pending&&!busy&&!timer)timer=setTimeout(request,550);
    }
    async function request(){
      timer=null;
      if(!active())return;
      const ids=new Set(),versions=available(),now=Date.now();let league='';
      for(const el of [...visible].sort((a,b)=>Number(b.selectedTeam)-Number(a.selectedTeam))){
        const key=el.dataset.key,[sport,id]=key.split('_');
        if(!el.isConnected||!el.hasLogo||versions[key]||now<(next.get(key)||0))continue;
        if(league&&league!==sport)continue;
        league=sport;ids.add(id);
        if(ids.size===4)break;
      }
      if(!ids.size)return;
      busy=true;
      let retry=60;
      try{
        retry=(await api('picker_logos',{league,ids:[...ids]})).retry||60;
        requested?.(league,ids);
      }
      catch(_){/* Leave the abbreviation visible offline. */}
      finally{
        for(const id of ids)next.set(league+'_'+id,Date.now()+1000*retry);
        while(next.size>256)next.delete(next.keys().next().value);
        busy=false;
      }
    }
    return {add,reset,refresh,remove};
  }

  // The single and multi selectors share a small page of real buttons/checkboxes.
  function results({element,box,teams,league,search,logos,selected,choose,select,selectedName,location,refresh,
                    emptyLabel='Any team',chosenLabel='Following'}){
    const size=24,single=!!select;
    const list=element('div','tc-team-list tc-team-results'),nav=element('div','tc-team-nav');
    const status=element('small','text-body-secondary'),back=element('button','btn btn-outline-secondary btn-sm','Previous'),
          more=element('button','btn btn-outline-secondary btn-sm','Next');
    list.setAttribute('aria-label','Team results');list.setAttribute('role','group');
    status.setAttribute('aria-live','polite');back.type=more.type='button';
    let offset=0,matches=[];
    const options=element('details','mt-2 small'),filters=[];
    options.append(element('summary','','Team filters and refresh'));
    const near=element('input','form-check-input'),label=element('label','tc-check');
    near.type='checkbox';near.checked=true;
    try{near.checked=localStorage.getItem('tc-nearby')!=='false';}catch(_){}
    near.onchange=()=>{try{localStorage.setItem('tc-nearby',String(near.checked));}catch(_){}filter();};
    label.append(near,document.createTextNode('Prefer teams within 250 km of weather location'));options.append(label);
    options.append(element('p','text-body-secondary','Favorites and recent picks stay first. Where distance is unavailable, a city search can match a reported home city or region.'));
    for(const key of ['conference','division','state']){
      const values=[...new Set(teams.map(t=>t[key]).filter(Boolean))].sort();
      if(!values.length)continue;
      const select=element('select','form-select mb-1');
      select.setAttribute('aria-label','Filter by '+key);
      select.append(new Option('All '+key+'s',''),...values.map(v=>new Option(v,v)));
      options.append(select);filters.push([key,select]);select.onchange=filter;
    }
    const reload=element('button','btn btn-sm btn-outline-secondary','Refresh teams');
    reload.type='button';reload.onclick=refresh;options.append(reload);
    nav.append(back,status,more);box.append(options,nav,list);
    function fill(){
      logos.remove(list);
      const favorites=read(league,'favorites'),recent=read(league,'recent');
      const items=matches.slice(offset,offset+size);
      if(single)select.replaceChildren(new Option(emptyLabel,''));
      let previous='';
      for(const t of items){
        const chosen=selected(t.id),fav=favorites.includes(t.id);
        const km=near.checked?distance(location?.(),t):Infinity;
        const group=fav?'Favorites':recent.includes(t.id)?'Recent':km<=250?'Nearby teams':'All other teams';
        if(group!==previous&&(group!=='All other teams'||previous))list.append(element('strong','small',group));
        previous=group;
        const name=(fav?'★ ':recent.includes(t.id)?'Recent · ':'')+t.name;
        const row=element(single?'button':'label','tc-team-result'+(single?'':' tc-check'));
        row.dataset.choice=t.id;
        if(single){
          select.append(new Option(name,t.id));
          row.type='button';row.setAttribute('aria-pressed',String(chosen));
          row.addEventListener('click',()=>choose(t.id,true));
        }else{
          const input=element('input','form-check-input');
          input.type='checkbox';input.checked=chosen;input.dataset.team=t.id;input.dataset.teamLeague=league;
          row.append(input);
          input.addEventListener('change',()=>{
            row.querySelector('.tc-team-badge').selectedTeam=input.checked;
            choose(t.id,input.checked);
          });
        }
        logos.add(row,league,t,chosen);
        const words=element('span','tc-team-info',name);
        words.append(element('small','text-body-secondary',[t.abbreviation,t.shortName!==t.name?t.shortName:'',single&&chosen?chosenLabel:'',km<=250?km+' km':''].filter(Boolean).join(' · ')));
        row.append(words);list.append(row);
      }
      if(single){
        const id=selected();
        if(id&&!items.some(t=>t.id===id))select.append(new Option(selectedName,id));
        select.value=id||'';
      }
      back.hidden=more.hidden=matches.length<=size;back.disabled=!offset;more.disabled=offset+size>=matches.length;
      status.textContent=matches.length?(offset+1)+'–'+(offset+items.length)+' of '+matches.length:'No matches. Try another spelling.';
      list.hidden=!matches.length;list.scrollTop=0;
    }
    function focusRow(last=false){
      const rows=list.querySelectorAll('button,input');
      rows[last?rows.length-1:0]?.focus();
    }
    function page(delta){
      if((delta<0&&back.disabled)||(delta>0&&more.disabled))return;
      offset+=size*delta;fill();focusRow(delta<0);
    }
    back.onclick=()=>page(-1);more.onclick=()=>page(1);
    function filter(){
      matches=rank(teams.filter(t=>filters.every(([key,s])=>!s.value||t[key]===s.value)),search.value,league,near.checked?location?.():null);offset=0;fill();
    }
    search.oninput=filter;
    search.onkeydown=e=>{
      if(e.key==='Enter'&&search.value.trim()){
        e.preventDefault();list.querySelector('button,input')?.click();
      }else if(e.key==='ArrowDown'||e.key==='ArrowUp'){
        e.preventDefault();focusRow(e.key==='ArrowUp');
      }
    };
    list.onkeydown=e=>{
      if(!single&&e.key==='Enter'&&e.target.matches('input')){
        e.preventDefault();e.target.click();return;
      }
      if(e.key==='Escape'){e.preventDefault();search.focus();return;}
      const delta=e.key==='ArrowDown'?1:e.key==='ArrowUp'?-1:0;
      if(!delta)return;
      e.preventDefault();const rows=[...list.querySelectorAll('button,input')],next=rows[rows.indexOf(e.target)+delta];
      if(next)next.focus();else page(delta);
    };
    filter();
    return filter;
  }
  window.TurtleTeams={rank,read,remember,badges,results,distance};
})();
