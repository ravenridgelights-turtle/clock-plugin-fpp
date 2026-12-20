/* Pure editor geometry and stable saved layer order. Run with node tests/layout-tools.cjs. */
const assert=require('node:assert/strict');
global.window={};
require('../assets/layout-tools.js');
require('../assets/widget-library.js');
window.TurtleWidgetLibrary.configure(require('../clock/widget-schema.json'));
const {defaults,knownFields}=window.TurtleWidgetLibrary;
const geometry={width:128,height:64},item={x:21,y:7,w:76,h:43};
const limits=key=>window.TurtleWidgetLibrary.bounds(key,item,geometry);
assert.equal(limits('x').high,52);
assert.equal(limits('h').high,57);
assert.equal(limits('videoStart').decimal,true);
assert.equal(limits('layerSeconds').low,.5);
assert.equal(limits('layerSeconds').decimal,true);
const legacy=knownFields();
for(const [type,key] of [['ticker','teams'],['countdown','trigger'],['scoreboard','scoreActions'],
                        ['image','image'],['video','videoUrl'],['marquee','palette'],['birthday','birthdayPerson']]){
  assert(Object.hasOwn(legacy,key));
  assert(Object.hasOwn(defaults(type),key));
  assert(!Object.hasOwn(defaults('text'),key));
}
const ticker=defaults('ticker');
ticker.teams.nfl.push('17');
assert.deepEqual(ticker.selectedGames.nfl,[]);
assert.deepEqual(defaults('ticker').teams.nfl,[]);
assert.deepEqual(legacy.teams.nfl,[]);
const {box,members,reorder,move,resize,fit,distribute}=window.TurtleLayoutTools;
const items=[
 {id:'label',groupId:'sign',x:0,y:4,w:8,h:8},
 {id:'line',x:23,y:9,w:5,h:1},
 {id:'time',groupId:'sign',x:32,y:4,w:8,h:8}
];
const sign=members(items,new Set(['label']));
assert.deepEqual(sign,[items[0],items[2]]);
assert.deepEqual(reorder(items,sign,'line').map(w=>w.id),['label','time','line']);
assert.deepEqual(reorder(items,sign,null).map(w=>w.id),['line','label','time']);
assert.deepEqual(reorder(items,sign,'time'),items);
const frame={width:128,height:64};
assert.deepEqual(move(sign,frame,-20,55).rect,{x:0,y:56,w:40,h:8});
assert.equal(move(sign,frame,7,0,{step:4}).rect.x,8);
const centered=move(sign,frame,43,23,{snap:true});
assert.deepEqual(centered.guides,{x:64,y:32});
assert.deepEqual(centered.rect,{x:44,y:28,w:40,h:8});
assert.equal(move(sign,frame,6,0,{snap:true,neighbors:[{x:7,w:20,y:52,h:4}]}).rect.x,7);
for(const edge of ['n','e','w','s','ne','nw','se','sw']){
  for(const aspect of [false,true])for(const center of [false,true]){
    for(const dx of [-250,-5,0,5,150])for(const dy of [-80,-1,0,1,80]){
      const source=[{x:20,w:10,y:10,h:8},{x:45,w:15,y:23,h:7}];
      const rect=resize(box(source),frame,edge,dx,dy,{aspect,center}),target=structuredClone(source);
      fit(target,source,rect);
      assert.deepEqual(box(target),rect);
      for(const w of target)assert(w.x>=0&&w.y>=0&&w.w>=1&&w.h>=1&&w.x+w.w<=128&&w.y+w.h<=64);
      if(aspect&&rect.w>1&&rect.h>1)assert(Math.abs(rect.w-rect.h*2)<=1);
      if(center)assert(Math.abs(rect.x+rect.w/2-40)<=.5&&Math.abs(rect.y+rect.h/2-20)<=.5);
    }
  }
}
distribute(items,'x');
assert.equal(items[1].x,18);
assert.throws(()=>distribute([{x:0,w:20},{x:0,w:20},{x:0,w:5}],'x'));
console.log('PASS 800 selection transforms, snap, order and distribution');
