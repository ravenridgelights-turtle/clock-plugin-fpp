const assert=require('node:assert/strict');
global.window=global;
require('../assets/resolution.js');
require('../assets/layout-import.js');
const project=TurtleImport;
const old='a'.repeat(32),fresh='b'.repeat(32),face='os_111111111111';
const typeface={font:'sans',fontMissing:face,fontFamily:'Absent',fontStyle:'italic'};
const first={id:'same',type:'scoreboard',scoreboardActions:true,scoreboardLeague:'nfl',scoreboardTeam:'22',scoreboardText:{status:{...typeface}},
  scoreActions:{win:{sequence:'Show'}},groupId:'squad',x:0,y:0,w:64,h:24,
  celebrationCustom:{widgets:[{type:'image',image:old},{type:'text',text:'{team}',...typeface}]}};
const second={id:'other',type:'birthday',birthdayPerson:'same',groupId:'squad',x:16,y:24,w:32,h:8,...typeface};
const imported={width:64,height:32,enabled:true,selectedScene:'abc',widgets:[],
  birthdays:[{id:'same',name:'Two',date:'11-02',year:null}],
  scenes:[{id:'abc',name:'Example',autoGame:{league:'nfl',id:'101'},backgroundImage:old,widgets:[first,second]}]};
const current={width:128,height:64,model:'Panels',enabled:true,selectedScene:'abc',singleScene:'abc',
  birthdays:[{id:'same',name:'One',date:'04-22',year:null}],scenes:[{id:'abc',widgets:[{id:'same',type:'image',image:old}]}]};
const previous=structuredClone(current);
const conflicts=project.sync(imported);
assert.deepEqual(conflicts,['widgets']);assert.equal(imported.widgets.length,2);
const source=structuredClone(imported);source.futureSetting=true;
source.scenes[0].widgets[1].station='89.3';
assert.equal(project.inspect(imported,source,[],{},[]).missing.length,1);
const report=project.inspect(imported,source,[{id:old,data:'YQ=='},{id:fresh,data:'Yg=='}],{},conflicts,{station:'89.3'});
assert.equal(report.unused,1);assert.equal(report.embedded.length,1);
assert.equal(report.commands,1);assert.equal(report.missing.length,0);
assert.equal(report.fonts.get(face).fields.length,3);
assert.deepEqual(report.ignored,['Layout · futureSetting']);
assert.throws(()=>project.inspect(imported,source,[{id:'invalid',data:'x'}],{},[]));
assert.throws(()=>project.inspect(imported,source,[{id:old,data:'a'},{id:old,data:'b'}],{},[]));
const replace=project.combine(current,structuredClone(imported),'replace',true);
assert.equal(replace.widgets[0].scoreboardActions,true);assert.equal(replace.enabled,false);
project.replaceFont(report.fonts.get(face),'compact');
const draft=project.combine(current,imported,'merge',true);
project.remap(draft.scenes.slice(1),new Map([[old,fresh]]));project.sync(draft);
const [a,b]=draft.widgets;
assert.deepEqual(current,previous);
assert.equal(draft.scenes[0].widgets[0].image,old);
assert.equal(draft.model,'Panels');assert.equal(draft.enabled,true);
assert.equal(draft.width,128);assert.equal(draft.backgroundImage,fresh);
assert.equal(draft.singleScene,'abc');assert.notEqual(draft.selectedScene,'abc');
assert(!draft.scenes[1].autoGame);assert.notEqual(a.id,'same');assert.notEqual(a.id,b.id);
assert.equal(a.w,128);assert.equal(b.h,16);
assert.equal(a.groupId,b.groupId);assert.notEqual(a.groupId,'squad');
assert.equal(a.scoreboardActions,false);assert.equal(a.scoreActions.win.sequence,'Show');
assert.equal(a.scoreboardText.status.font,'compact');assert.equal(b.font,'compact');
assert(!b.fontMissing&&!b.fontFamily);
assert.equal(a.celebrationCustom.widgets[0].image,fresh);
assert.equal(a.celebrationCustom.widgets[1].font,'compact');
assert.notEqual(b.birthdayPerson,'same');assert.equal(b.birthdayPerson,draft.birthdays[1].id);
console.log('PASS import review, rebinding and scaled scene merge');
