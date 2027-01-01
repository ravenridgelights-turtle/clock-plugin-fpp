// Each suite resets its fixture; run every suite so a failure does not hide later regressions.
const {spawnSync}=require('node:child_process');
let failed=false;
for(const suite of ['backup','layout-tools','layout-import','timing','picker','monitor','editor','gif','transitions','workspace','newyear','sports','designer2','scoreboard_visuals','preview','tabs','studio','clock_parts','arrange']){
 const result=spawnSync(process.execPath,[`tests/${suite}.cjs`],{stdio:'inherit',timeout:180000});
 if(result.status!==0||result.error){failed=true;console.error(`FAIL ${suite}: ${result.error?.message||'exit '+result.status}`);}
}
process.exit(failed?1:0);
