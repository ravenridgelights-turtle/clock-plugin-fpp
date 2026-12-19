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
