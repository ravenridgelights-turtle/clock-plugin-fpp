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

const {arrange,offsetPaste,units,resizeTurned}=window.TurtleLayoutTools;
const line=[
 {x:4,y:3,w:8,h:5,groupId:'pair',layerFlipX:false,layerX:15,layerRotate:30,widgetAngle:27,layerKeys:[{x:-12,y:4,rotate:45}],inTransition:'slideLeft'},
 {x:14,y:3,w:6,h:6,groupId:'pair',layerFlipX:true},
 {x:32,y:22,w:8,h:8,layerFlipX:false},
 {x:84,y:42,w:12,h:10,layerFlipX:false}
];
const arranged=structuredClone(line);
arranged[0].widgetAngle=0;
assert.equal(units(arranged).length,3);
arrange(arranged,frame,'space','x');
assert.deepEqual(arranged.map(w=>w.x),[4,14,48,84]);
arrange(arranged,frame,'center');
assert.deepEqual(box(arranged),{x:18,y:8,w:92,h:49});
arrange(arranged,frame,'align','y');
assert.deepEqual(arranged.map(w=>w.y),[30,30,29,28]);
arrange(arranged,frame,'space','x',true);
assert.deepEqual(arranged.map(w=>w.x),[23,33,62,93]);
const reflection=structuredClone(line);
arrange(reflection,frame,'mirror','x');
assert.deepEqual(reflection.map(w=>w.x),[88,80,60,4]);
assert.deepEqual(reflection[0].layerKeys,[{x:12,y:4,rotate:-45}]);
assert.equal(reflection[0].widgetAngle,-27);
assert.equal(reflection[0].inTransition,'slideRight');
arrange(reflection,frame,'mirror','x');
assert.deepEqual(reflection,line);
assert.throws(()=>arrange(reflection,{width:30},'space','x',true));
assert.deepEqual(reflection,line);
const copy=[{x:110,y:5,w:18,h:11,locked:true}];
arrange(copy,frame,'center');assert.equal(copy[0].x,110);
offsetPaste(copy,frame,2);assert.deepEqual(copy.map(w=>[w.x,w.y]),[[106,9]]);
const turned=resizeTurned({x:44,y:20,w:20,h:10},frame,'e',0,8,{},90);
assert.deepEqual(turned,{x:40,y:24,w:28,h:10});
console.log('PASS center, align, group spacing, mirroring, motion, locked widgets and rotated resize');

const pole={x:4,y:12,w:24,h:4,widgetAngle:90};
assert(window.TurtleLayoutTools.contains(pole,16,5));
assert(!window.TurtleLayoutTools.contains(pole,8,13));
assert(!window.TurtleLayoutTools.contains({...pole,hidden:true},16,5));

const row=[{x:2,y:12,w:10,h:10},{x:27,y:15,w:34,h:6,widgetAngle:90},{x:102,y:12,w:10,h:10}];
arrange(row,frame,'space','x');
assert.equal(row[1].x,40);
const narrow=[{x:0,y:0,w:60,h:4,widgetAngle:90},{x:51,y:0,w:10,h:8}];
const before=structuredClone(narrow);
assert.throws(()=>arrange(narrow,{width:64,height:32},'space','x',true),/rotated/);
assert.deepEqual(narrow,before);
