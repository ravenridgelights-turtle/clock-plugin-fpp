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
  function rank(teams,query,league){
    const q=clean(query).slice(0,70),terms=q.replace(/^ga /,'georgia ').split(' '),favorites=read(league,'favorites'),recent=read(league,'recent');
    const rows=[];
    for(const t of teams){
      const name=clean(t.name),abbr=clean(t.abbreviation),text=[name,abbr,clean(t.shortName)].join(' '),words=text.split(' ');
      const priority=favorites.includes(t.id)?0:recent.includes(t.id)?1+recent.indexOf(t.id):10;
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
  window.TurtleTeams={rank,read,remember};
})();
