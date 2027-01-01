// Test visibility, request limits and ordering without an external image server.
const assert=require('node:assert/strict');
const timers=new Map(),calls=[];
let observer,active=true;
global.window=global;
global.setTimeout=fn=>{timers.set(fn,fn);return fn;};
global.clearTimeout=fn=>timers.delete(fn);
global.IntersectionObserver=class {
  constructor(fn){observer=fn;}
  observe(){}
  unobserve(){}
  disconnect(){}
};
require('../assets/team-picker.js');
const badges=TurtleTeams.badges({api:async(action,data)=>{calls.push([action,data]);return {retry:60};},
    available:()=>({}),active:()=>active,
    element:()=>({isConnected:true,dataset:{},style:{},setAttribute(){}})});
const shown=[],parent={append:el=>shown.push(el)};
for(let i=1;i<=20;i++)badges.add(parent,'nfl',{id:String(i),logo:'https://ignored.invalid/'+i},i===8);
const entries=shown.map((target,i)=>({target,isIntersecting:i<8,intersectionRatio:i<8?1:0}));
async function run(){
  const current=Array.from(timers.values());timers.clear();
  for(const fn of current)await fn();
}
(async()=>{
  assert.equal(timers.size,0);
  observer(entries);active=false;await run();
  assert.deepEqual(calls,[]);
  active=true;badges.refresh();await run();
  assert.deepEqual(calls,[['picker_logos',{league:'nfl',ids:['8','1','2','3']}]]);
  badges.refresh();await run();
  assert.deepEqual(calls[1][1].ids,['4','5','6','7']);
  badges.refresh();assert.equal(timers.size,0);
  observer([{target:shown[11],isIntersecting:true,intersectionRatio:1}]);
  badges.reset();await run();
  assert.equal(calls.length,2);
  console.log('PASS team badges and visible demand, selected first, hidden cancellation and bounded requests');
})().catch(e=>{console.error(e);process.exitCode=1;});

const preferences=new Map();
global.localStorage={getItem:key=>preferences.get(key),setItem:(k,v)=>preferences.set(k,v)};
const origin={latitude:33.74,longitude:-84.39};
const catalog=[{name:'Georgia Tech Yellow Jackets',id:'59',abbreviation:'GT',city:'Atlanta',state:'Georgia',conference:'ACC',latitude:33.77,longitude:-84.39},
    {name:'Pittsburgh Steelers',id:'23',abbreviation:'PIT',latitude:40.44,longitude:-80},
    {name:'Atlanta Falcons',id:'1',abbreviation:'ATL',latitude:33.75,longitude:-84.39},
    ...Array.from({length:997},(_,i)=>({name:'A College '+i,id:String(300+i)}))];
const sorted=(q='',point=origin)=>TurtleTeams.rank(catalog,q,'test',point).map(t=>t.id);
for(const term of ['Georgia Tech Yellow Jackets','Geor','jackets','gt','ga tech','Georiga Tech','Yellow Atlanta','ACC Georgia','GEORGIA','Tech','AtlántA Jackets'])
  assert.equal(sorted(term)[0],'59',term);
assert.deepEqual(sorted('PIT'),['23']);
assert.deepEqual(sorted().slice(0,3),['1','59','300']);
assert.equal(sorted('',null)[0],'300');
assert.equal(TurtleTeams.distance(origin,catalog[3]),Infinity);
const localTeams=[{name:'A',id:'0'},{name:'B',id:'1',state:'Georgia',division:'East'},{name:'C',id:'2',state:'Georgia',city:'Atlanta',division:'West'}];
assert.deepEqual(TurtleTeams.rank(localTeams,'','local',{city:'Atlanta',region:'Georgia'}).map(t=>t.id),['2','1','0']);
assert.deepEqual(TurtleTeams.rank(localTeams,'West','local').map(t=>t.id),['2']);
TurtleTeams.remember('test','recent','310');TurtleTeams.remember('test','favorites','23');
assert.deepEqual(sorted().slice(0,4),['23','310','1','59']);
assert.deepEqual(TurtleTeams.read('nfl','favorites'),[]);
TurtleTeams.remember('test','favorites','23');
assert.deepEqual(sorted().slice(0,3),['310','1','59']);
assert.equal(sorted().length,1000);
console.log('PASS local team search, favorites, recent picks and optional distance in 1000 teams');

// Badge thumbnails and the canvas share the same two downloads.
global.document={getElementById:()=>null};
require('../assets/renderer.js');
(async()=>{
  const started=[];
  global.Image=class {set src(url){this.url=url;started.push(this);}};
  const request=(id,wanted=()=>true)=>TurtleRenderer.teamImage('nfl',id,'abc',wanted);
  const first=request('1'),duplicate=request('1'),second=request('2');
  let visible=true;
  const gone=request('3',()=>visible),next=request('4');
  visible=false;
  assert.equal(started.length,2);
  started[0].onload();
  assert.equal(started.length,3);
  assert.match(started[2].url,/team=4&/);
  started[1].onerror();started[2].onload();
  assert.deepEqual(await Promise.all([first,duplicate,second,gone,next]),[started[0],started[0],null,null,started[2]]);
  assert.equal(await request('1'),started[0]);
  assert.equal(started.length,3);
  console.log('PASS logo requests share two slots, reuse images and skip hidden teams');
})().catch(e=>{console.error(e);process.exitCode=1;});
