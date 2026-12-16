import assert from 'node:assert/strict';import fs from 'node:fs/promises';import {build} from 'esbuild';
await build({stdin:{contents:`export * from './src/result-group-selection';export {loadNativeSurfaceSelection} from './src/native-result-data';export {filteredSamples,queryForRun,queryMappingGroups} from './src/analysis';export {syntheticRun} from './src/domain';export {industrialStudy} from './src/industrial-demo';export {studyProject} from './src/study-model';`,resolveDir:process.cwd()},outfile:'qa/.result-group-contracts.mjs',bundle:true,format:'esm',platform:'node',loader:{'.css':'empty'}});const d=await import('./.result-group-contracts.mjs'),checks=[];const check=(name,fn)=>{fn();checks.push(name)};
try{
 const groups=d.resultGroupOptions([{group:'PLATEA_FRONT',surfaceId:'f1'},{group:'PLATEA_FRONT',surfaceId:'f1'},{group:'PLATEA_REAR',surfaceId:'f2'},{group:'BALCONY',surfaceId:'b1'},{surfaceId:'u1'}]);
 check('Group counts count captured surfaces, not repeated patches',()=>assert.equal(groups.find(g=>g.id==='PLATEA_FRONT').count,1));
 check('Unassigned captured surfaces remain an explicit selectable group',()=>assert.equal(groups.find(g=>g.id==='').label,'Ungrouped'));
 check('All includes named and unassigned groups',()=>{assert.equal(d.matchesResultGroup(null,'BALCONY'),true);assert.equal(d.matchesResultGroup(null,undefined),true)});
 check('Empty selection means no groups, with no silent all fallback',()=>{assert.equal(d.matchesResultGroup([],'BALCONY'),false);assert.equal(d.matchesResultGroup([],undefined),false)});
 check('Two stalls groups form a union excluding balcony',()=>{const v=['PLATEA_FRONT','PLATEA_REAR'];assert.equal(d.matchesResultGroup(v,'PLATEA_FRONT'),true);assert.equal(d.matchesResultGroup(v,'PLATEA_REAR'),true);assert.equal(d.matchesResultGroup(v,'BALCONY'),false)});
 check('Only unassigned does not include named groups',()=>{assert.equal(d.matchesResultGroup([''],undefined),true);assert.equal(d.matchesResultGroup([''],'BALCONY'),false)});
 check('The compact selection label is unambiguous',()=>{assert.equal(d.resultGroupSelectionLabel(null,groups),'All groups');assert.equal(d.resultGroupSelectionLabel([],groups),'No groups');assert.equal(d.resultGroupSelectionLabel(['BALCONY'],groups),'BALCONY');assert.equal(d.resultGroupSelectionLabel(['PLATEA_FRONT','PLATEA_REAR'],groups),'2 groups')});
 check('Stale group identities cannot accidentally show all',()=>assert.equal(d.resultGroupSelectionLabel(['unknown'],groups),'No groups'));
 check('Selection identity is independent of click order',()=>assert.equal(d.resultGroupSelectionKey(['a','b']),d.resultGroupSelectionKey(['b','a'])));
 const band={id:'band-1000',nominalHz:1000},base={kind:'scalar_band',datasetId:'a',receiverId:'stalls',runId:'run',geometryHash:'g',inputHash:'i',frameId:'world',quantity:{unit:'Pa²',referenceValue:4e-10},bandAxis:{bands:[band],bandwidth:'third_octave'},sampleGeometry:{positions:{bufferId:'p1',dtype:'float64'},triangles:{bufferId:'t1',dtype:'uint32'}}},balcony={...base,datasetId:'b',receiverId:'balcony',sampleGeometry:{positions:{bufferId:'p2',dtype:'float64'},triangles:{bufferId:'t2',dtype:'uint32'}}};
 const buffers={p1:new Float64Array([0,0,1.2,1,0,1.2,0,1,1.2]).buffer,p2:new Float64Array([0,0,5,1,0,5,0,1,5]).buffer,t1:new Uint32Array([0,1,2]).buffer,t2:new Uint32Array([0,1,2]).buffer};let calls=0;const client={values:async data=>{calls++;return [data.datasetId==='a'?10:20]},buffer:async ref=>buffers[ref.bufferId]};
 const result=await d.loadNativeSurfaceSelection(client,[base,balcony],{kind:'single',hz:1000},1);
 check('Overlapping levels retain separate original energy values',()=>assert.deepEqual(result.values,[10,20]));
 check('Overlay geometry retains both heights',()=>assert.deepEqual(result.geometry.positions,[0,0,1.2,1,0,1.2,0,1,1.2,0,0,5,1,0,5,0,1,5]));
 check('Every displayed patch retains captured receiver and dataset identity',()=>assert.deepEqual(result.geometry.samples.map(s=>[s.datasetId,s.receiverId]),[['a','stalls'],['b','balcony']]));
 calls=0;let current=true;await assert.rejects(()=>d.loadNativeSurfaceSelection({...client,values:async data=>{calls++;current=false;return [10]}},[base,balcony],{kind:'single',hz:1000},2,()=>current),error=>error.name==='AbortError');check('Stale selections stop before querying the next group',()=>assert.equal(calls,1));
 const project=d.studyProject(d.industrialStudy()),run=d.syntheticRun(project,'Group query');
 const query={runId:run.id,receiverId:'',metric:'total',band:1000,min:40,max:80,domain:'mapping',area:'all',mappingId:'all'};
 run.mappingSamples=[{id:'one',mappingId:'s1',area:'Front'},{id:'two',mappingId:'s2',area:'Rear'},{id:'three',mappingId:'b1',area:'Balcony'}];
 check('Legacy single-area queries retain their meaning',()=>assert.deepEqual(d.filteredSamples(run,{...query,area:'Balcony'}).map(s=>s.id),['three']));
 check('Design-lab queries apply the same multiple-group union',()=>assert.deepEqual(d.filteredSamples(run,{...query,mappingGroups:['Front','Rear']}).map(s=>s.id),['one','two']));
 check('Query normalization preserves an explicitly empty filter',()=>{const q=d.queryForRun(run,{...query,mappingGroups:[]});assert.deepEqual(q.mappingGroups,[]);assert.deepEqual(d.filteredSamples(run,q),[])});
 check('Fresh query initialization resets old display filters explicitly',()=>assert.equal(d.queryForRun(run,{...query,mappingGroups:['Front']},true).mappingGroups,null));
 await fs.writeFile('qa/result-group-contracts-results.json',JSON.stringify({passed:checks.length,checks},null,2)+'\n');console.log({passed:checks.length,checks});
}finally{await fs.unlink('qa/.result-group-contracts.mjs')}
