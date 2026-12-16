import assert from 'node:assert/strict';import fs from 'node:fs/promises';import ts from 'typescript';const files=['qa/.review-bands.mjs','qa/.review-response.mjs'],checks=[];const pass=name=>{checks.push(name);console.log('PASS '+name)};
for(const [index,name]of ['bands','synthetic-response'].entries()){const code=ts.transpileModule(await fs.readFile('src/'+name+'.ts','utf8'),{compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022}}).outputText.replaceAll("'./bands'","'./.review-bands.mjs'");await fs.writeFile(files[index],code)}
try{
 const R=await import('./.review-response.mjs?'+Date.now()),sample={position:[.2,5,1.4],t20:Array(27).fill(1.3),c50:Array(27).fill(3),availableBands:[1000]},run={project:{settings:{duration:2,bands:[1000]}},calculationPlan:[{outputs:['echogram'],settings:{duration:3.5}}]};
 let rows=R.syntheticEnergyResponse(run,sample,1000);assert.equal(rows[0].time,0);assert.equal(rows.at(-1).time,3.5);pass('Response range follows captured configuration rather than editable/legacy defaults');
 assert.ok(rows.every((row,i)=>Number.isFinite(row.energy)&&Number.isFinite(row.levelDb)&&(i===0||row.time>rows[i-1].time)));pass('Response values are finite and the time axis has no duplicates');
 assert.equal(Math.max(...rows.map(row=>row.energy)),1);assert.equal(Math.max(...rows.map(row=>row.levelDb)),0);pass('Peak-normalized energy and zero-dB reference are explicit');
 assert.deepEqual(rows,R.syntheticEnergyResponse(run,sample,1000));pass('Repeated chart/export requests produce identical series');
 assert.ok(rows.some(row=>row.time===.05));pass('The 50 ms marker has an exact sample when inside the recorded range');
 assert.deepEqual(R.syntheticEnergyResponse(run,sample,500),[]);pass('Uncaptured bands cannot acquire synthetic response data');
 run.calculationPlan[0].settings.duration=.001;rows=R.syntheticEnergyResponse(run,sample,1000);assert.equal(rows.at(-1).time,.001);assert.ok(rows.every(row=>Number.isFinite(row.levelDb)));pass('Very short captured windows remain finite without an invented late response');
 run.calculationPlan[0].settings.duration=60;rows=R.syntheticEnergyResponse(run,sample,1000);assert.ok(rows.length<=3002);assert.equal(rows.at(-1).time,60);assert.ok(rows.every(row=>row.levelDb>=-80));pass('Long windows have bounded preview size and a declared display floor');
 delete run.calculationPlan;assert.equal(R.responseDuration(run),2);pass('Legacy synthetic runs use their captured project duration');
 await fs.writeFile('qa/synthetic-response-contracts-results.json',JSON.stringify({passed:checks.length,checks,errors:[]},null,2)+'\n');
}finally{await Promise.all(files.map(file=>fs.unlink(file)))}
