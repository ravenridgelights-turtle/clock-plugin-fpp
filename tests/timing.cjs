const assert=require('node:assert/strict');
global.window=global;
require('../assets/timeline.js');
const {tracks,retime}=TurtleTiming;
const widgets=[
  {id:'early',groupId:'a',startDelay:0,displaySeconds:6},
  {id:'other',startDelay:0,displaySeconds:0},
  {id:'late',groupId:'a',startDelay:4,displaySeconds:0}
];
const rows=tracks(widgets,10),group=rows[0];
assert.equal(rows.length,4);
assert.deepEqual([group.group,group.start,group.end],['a',0,10]);
retime(group,0,5,10,'end');
assert.deepEqual(widgets.map(w=>[w.startDelay,w.displaySeconds]),[[0,3],[0,0],[2,3]]);
retime(group,0,10,10,'start');
assert.equal(widgets[2].displaySeconds,0,'Dragging back restores native hold');
retime(group,3,8,10,'end');
assert.deepEqual(widgets.map(w=>[w.startDelay,w.displaySeconds]),[[3,3],[0,0],[5,3]]);
widgets[0].locked=true;
const frozen=structuredClone(widgets);
retime(tracks(widgets,10)[0],0,5,10,'move');
assert.deepEqual(widgets,frozen);
for(let step=1;step<=100;step++){
  const items=[{groupId:'g',startDelay:.1,displaySeconds:.1},{groupId:'g',startDelay:6},{groupId:'g',startDelay:4,displaySeconds:2}];
  retime(tracks(items,10)[0],0,step/10,10,'end');
  for(const w of items){
    assert(w.displaySeconds>=.1);
    assert(w.startDelay>=0&&w.startDelay+w.displaySeconds<=step/10+1e-6);
  }
}
console.log('PASS group timeline offsets, relative scale, locks and minimum durations');
