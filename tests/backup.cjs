const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
global.window=global;
require('../assets/project-backup.js');
const clip='a'.repeat(32),im='f'.repeat(32);
const config={scenes:Array.from({length:68},()=>({backgroundImage:im,widgets:[
  {type:'video',videoFile:clip},{type:'video',videoFile:'fpp:local.mp4'},
  {type:'scoreboard',celebrationCustom:{widgets:[{type:'image',image:im}]}}
]}))};
(async()=>{
  const text={type:'text',font:'sans',textStyles:{label:{font:'sansItalic'}}};
  const widgets=[text,{type:'scoreboard',font:'os_123456abcdef',celebrationCustom:{widgets:[text]}}];
  const files=[],callsByFace=[];
  await TurtleBackup.write({scenes:[{widgets}]},{},async(action,{font,offset})=>{
    assert.equal(action,'export_font');callsByFace.push(font);
    if(font==='sansItalic')return null;
    return {notice:'license',size:6,data:btoa(offset?'def':'abc'),name:'DejaVuSans.ttf'};
  },part=>files.push(part),()=>{});
  const archive=new Blob(files);
  assert.deepEqual(callsByFace,['sans','sans','sansItalic']);
  assert.deepEqual((await TurtleBackup.read(archive)).fonts,['DejaVuSans.ttf']);
  assert.equal(execFileSync('tar',['xOf','-','fonts/DejaVuSans.ttf'],{input:Buffer.from(await archive.arrayBuffer()),encoding:'utf8'}),'abcdef');
  const pieces=[],steps=[],faves={ncaaf:['59']};
  const size=65*1024*1024+15;
  let calls=0;
  const api=async(action,{id,offset})=>{
    if(action==='export_image'){assert.equal(id,im);return {id,name:'Picture.png',data:btoa('pixels')};}
    assert.equal(action,'export_video');assert.equal(id,clip);
    calls++;
    return {name:'Sample',size,ext:'.mp4',data:Buffer.alloc(Math.min(262144,size-offset),calls).toString('base64')};
  };
  await TurtleBackup.write(config,faves,api,b=>pieces.push(new Blob([b])),(i,n)=>steps.push([i,n]));
  assert.deepEqual(steps,[[1,2],[2,2]]);
  const data=new Blob(pieces);
  const parsed=await TurtleBackup.read(data);
  assert.deepEqual(parsed.favorites,faves);assert.equal(parsed.raw.scenes.length,68);
  assert.equal(parsed.videos[0].file.size,size);
  assert.equal(new Uint8Array(await parsed.videos[0].file.slice(-1).arrayBuffer())[0],calls%256);
  assert.equal(await parsed.raw.assets[0].data.text(),'pixels');
  assert.equal(execFileSync('tar',['tf','-'],{input:Buffer.from(await data.arrayBuffer()),encoding:'utf8'}).trim(),
    'images/'+im+'.png\nvideos/'+clip+'.mp4\nproject.json');
  await assert.rejects(TurtleBackup.read(data.slice(0,-1)),/Incomplete/);
  await assert.rejects(TurtleBackup.read(new Blob(['../',data.slice(3)])),/unsupported/);
  console.log('PASS 68 scenes, over 64 MiB, single-copy media, TAR compatibility, preferences and rejection of incomplete files');
})().catch(e=>{console.error(e);process.exitCode=1;});
