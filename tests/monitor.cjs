// Exercise the whole 30-second window with a deterministic clock.
const assert=require('node:assert/strict');
const controls={},timers=new Map();
const $=name=>controls[name]??={addEventListener(){}};
let at=0,active=true,readCount=0,state='running',waitFor=null;
global.window=global;
global.document={addEventListener(){}};
global.addEventListener=()=>{};
global.setTimeout=(fn,delay)=>{timers.set(fn,delay);return fn;};
global.clearTimeout=fn=>timers.delete(fn);
require('../assets/output-monitor.js');
const monitor=TurtleOutputMonitor({$,read:async()=>{
  readCount++;if(waitFor)await waitFor;
  return {clockState:state,scene:at<12000?'Clock':'Game',performance:{maxOutputGapMilliseconds:51}};
},now:()=>at,visible:()=>active,show(){},preview:()=>false});
const settle=()=>new Promise(resolve=>setImmediate(resolve));
async function advance(){
  const [fn,delay]=[...timers.entries()][0];at+=delay;timers.delete(fn);
  await fn();
}
(async()=>{
  assert.equal(readCount,0);$('measure-output').onclick();await settle();
  while(timers.size)await advance();
  assert.equal(readCount,9);assert.equal(at,30000);
  assert.equal(monitor.history().length,9);
  assert(monitor.history().every(row=>!row.previewVisible));
  assert.match($('measurement-status').textContent,/Complete.*2 scenes.*51 ms/);
  $('clear-output').onclick();assert.deepEqual(monitor.history(),[]);
  $('measure-output').onclick();await settle();
  active=false;monitor.check();
  assert.equal(timers.size,0);
  assert.equal(monitor.history().length,1);
  active=true;
  $('measure-output').onclick();await settle();state='paused';await advance();
  assert.match($('measurement-status').textContent,/paused/);
  assert.equal(timers.size,0);assert.equal(monitor.history().length,1);
  let release;state='running';waitFor=new Promise(r=>release=r);
  $('measure-output').onclick();$('measure-output').onclick();release();await settle();
  assert.equal(monitor.history().length,0);assert.equal(timers.size,0);
  console.log('PASS bounded output history, preview off, pause, hide, clear and in-flight cancellation');
})().catch(e=>{console.error(e);process.exitCode=1;});
