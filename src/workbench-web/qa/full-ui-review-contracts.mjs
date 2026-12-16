import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {build} from 'esbuild';
import {webcrypto} from 'node:crypto';
globalThis.crypto ||= webcrypto;
const saved=new Map();
globalThis.localStorage={getItem:key=>saved.get(key)??null,setItem:(key,value)=>saved.set(key,String(value)),removeItem:key=>saved.delete(key)};
const temporary='qa/.full-ui-review-contracts.mjs',checks=[];
const pass=name=>{checks.push(name);console.log('PASS '+name)};
await build({stdin:{contents:"export * from './src/domain'; export * from './src/result-comparison'; export {createTwoShoeboxProject} from './src/two-shoebox'; export {worldPoints} from './src/geometry';",resolveDir:process.cwd()},outfile:temporary,bundle:true,platform:'node',format:'esm',target:'es2022',logLevel:'silent'});
try{
 const D=await import('./.full-ui-review-contracts.mjs?'+Date.now()),base=D.upgradeProject(D.initialProject());
 const copy=value=>structuredClone(value),store=new D.DocumentStore();
 const project=D.createTwoShoeboxProject();store.load(project);
 const restarted=new D.DocumentStore();assert.equal(restarted.getSnapshot().project.name,project.name);assert.equal(restarted.getSnapshot().project.entities.length,project.entities.length);pass('Local recovery restores non-demo project names and their actual objects');
 const input=copy(base);delete input.origin;input.name='Independent origin-free study';input.extensionReview={preserved:'original extension data'};const original=JSON.stringify(input);store.load(input);
 assert.equal(store.getSnapshot().project.origin,undefined);assert.deepEqual(store.getSnapshot().project.extensionReview,input.extensionReview);assert.equal(JSON.stringify(input),original);pass('Opening replaces optional old fields, retains incoming extension data and leaves the input untouched');
 store.undo();assert.equal(store.getSnapshot().project.name,project.name);store.redo();assert.equal(store.getSnapshot().project.origin,undefined);pass('Opening and undo/redo preserve complete independent project revisions');
 assert.throws(()=>store.load({schema:99}),/supported prototype input study/);assert.equal(store.getSnapshot().project.name,input.name);pass('Unsupported files fail before upgrading or altering the current study');
 const invalid=copy(base);invalid.settings.bands=[1000,1000];assert.throws(()=>D.validateProject(invalid));pass('Repeated imported frequency bands are rejected instead of generating ambiguous axes');
 const metadata=copy(base);metadata.scenario='Renamed';metadata.entities[0].visible=!metadata.entities[0].visible;metadata.entities[0].geometryProtected=false;metadata.materialColors={plaster:'#cc00aa'};metadata.groupColors={'Stage':'#ff00aa'};assert.deepEqual(D.changedInputs(base,metadata),[]);pass('Presentation-only colours, visibility, protection and scenario labels do not masquerade as acoustic changes');
 const cases=[
  ['temperature',p=>p.settings.temperature+=1,'Environment'],
  ['humidity',p=>p.settings.humidity-=1,'Environment'],
  ['pressure',p=>p.settings.pressure=100000,'Environment'],
  ['frequency selection',p=>p.settings.bands=[1000],'frequency bands'],
  ['outputs and scope',p=>p.settings.request={outputs:['direct'],sources:[],receivers:[]},'outputs, scope'],
  ['legacy settings',p=>p.settings.duration+=1,'calculation defaults'],
  ['surface shape',p=>p.entities.find(e=>e.kind==='surface').polygon[0][0]+=.1,'geometry changed'],
  ['surface rotation',p=>p.entities.find(e=>e.kind==='surface').rotation[0]+=5,'orientation changed'],
  ['mapping density',p=>p.entities.find(e=>e.kind==='mapping').resolution=1,'sampling definition'],
  ['point noise',p=>p.entities.find(e=>e.kind==='receiver').noise=Array(27).fill(40),'background noise'],
  ['room noise',p=>p.room.noise[0]+=1,'Room / Space'],
  ['source power',p=>p.entities.find(e=>e.kind==='source').source.power[0]+=1,'source data'],
  ['source definitions',p=>p.sourceModels=[{id:'model-review',sha256:'new data'}],'Source model assets'],
  ['source spectra',p=>p.sourceSpectra=[{id:'spectrum-review',values:Array(27).fill(60)}],'Source spectrum'],
 ];
 for(const [label,mutate,expected]of cases){const after=copy(base);mutate(after);assert.ok(D.changedInputs(base,after).some(value=>value.includes(expected)),label);pass('Changed-input summary captures '+label);}
 const material=copy(D.MATERIALS[0]);material.id='review-material';const before=copy(base);before.customMaterials=[material];before.entities.find(e=>e.kind==='surface').material=material.id;const after=copy(before);after.customMaterials[0].alpha[10]=.987;assert.ok(D.changedInputs(before,after).includes('Custom material definitions changed'));pass('Editing coefficients under an unchanged assigned material ID remains visible');
 const ordered=copy(base);ordered.settings={...ordered.settings,humidity:ordered.settings.humidity,temperature:ordered.settings.temperature};assert.deepEqual(D.changedInputs(base,ordered),[]);pass('Serialization property order does not create false changed-input messages');
 store.reset();const panels=store.getSnapshot().project.entities.filter(e=>e.kind==='surface'&&e.geometryRole==='panel').slice(0,2);store.patch([panels[1].id],{locked:true});const locked=JSON.stringify(store.getSnapshot().project);assert.throws(()=>store.setSurfaceEnabled(panels.map(e=>e.id),false),/Unlock every/);assert.equal(JSON.stringify(store.getSnapshot().project),locked);pass('A locked surface rejects the whole acoustic activation batch atomically');
 assert.throws(()=>store.editCorner(panels[1].id,0,0,1),/Unlock/);assert.equal(JSON.stringify(store.getSnapshot().project),locked);pass('Locked corners cannot bypass object protection through the shared command');
 store.load(D.createTwoShoeboxProject());store.commit('Prepare connected corner test',p=>{p.entities.filter(e=>e.kind==='surface').forEach(e=>e.geometryProtected=false);p.entities.find(e=>e.kind==='surface').locked=true;});
 const room=store.getSnapshot().project,lockedFace=room.entities.find(e=>e.locked),corner=D.worldPoints(lockedFace)[0];
 const face=room.entities.find(e=>e.kind==='surface'&&!e.locked&&D.worldPoints(e).some(point=>point.every((value,i)=>Math.abs(value-corner[i])<1e-6)));
 assert.ok(face);const index=D.worldPoints(face).findIndex(point=>point.every((value,i)=>Math.abs(value-corner[i])<1e-6)),snapshot=JSON.stringify(room);
 assert.throws(()=>store.editCorner(face.id,index,0,corner[0]+.1),/locked surface/);assert.equal(JSON.stringify(store.getSnapshot().project),snapshot);pass('Editing a joined corner cannot move a locked neighbouring face or partially apply');
 const sample={id:'r1',position:[1,2,1.2],total:Array(27).fill(70),direct:Array(27).fill(68),t20:Array(27).fill(1),c50:Array(27).fill(3)};
 assert.ok(D.receiverCompatible(sample,copy(sample)));assert.ok(!D.receiverCompatible(sample,{...sample,id:'r2'}));pass('Equal coordinates alone cannot establish receiver identity');
 assert.ok(!D.receiverCompatible(sample,{...sample,position:[1,2,1.21]}));pass('Moved receivers cannot acquire a pointwise difference');
 const mapped={...sample,mappingId:'area-1',cell:[[[0,0,1.2],[2,0,1.2],[2,2,1.2]]],cellArea:2};const changedCell=copy(mapped);changedCell.cell[0][1][0]=3;assert.match(D.receiverComparisonProblem(mapped,changedCell),/footprints/);assert.match(D.receiverComparisonProblem(mapped,{...mapped,mappingId:'area-2'}),/domains/);pass('Mapping differences require corresponding captured domains and cell footprints');
 const run={project:copy(base),timeData:true,calculationPlan:[{method:'spps-energy',execution:'synthetic-preview',catalogVersion:2,outputs:['direct','total'],settings:{particles:1000}}]};
 assert.equal(D.scalarComparisonProblem(run,copy(run),'total',1000),null);const tuning=copy(run);tuning.calculationPlan[0].settings.particles=2000;assert.equal(D.scalarComparisonProblem(run,tuning,'total',1000),null);pass('Compatible definitions allow input and tuning studies without requiring identical numerical settings');
 const method=copy(run);method.calculationPlan[0].method='direct-field';assert.match(D.scalarComparisonProblem(run,method,'direct',1000),/different calculation approaches/);pass('Unqualified cross-method estimator differences are blocked');
 const legacy=copy(run);delete legacy.calculationPlan;assert.match(D.scalarComparisonProblem(run,legacy,'total',1000),/older unrecorded/);pass('Recorded and unrecorded estimator identities are not silently equated');
 const missing=copy(run);missing.project.settings.bands=[500];assert.match(D.scalarComparisonProblem(run,missing,'total',1000),/not captured/);pass('Comparison availability checks the captured frequency in both runs');
 saved.set('isimpa-lab-v2-project','{"schema":99,"original":"keep exactly"}');const raw=saved.get('isimpa-lab-v2-project'),recovery=new D.DocumentStore();assert.ok(recovery.getSnapshot().recoveryNotice);recovery.commit('Continue editing',p=>p.scenario='Session work');assert.equal(saved.get('isimpa-lab-v2-project'),raw);assert.equal(recovery.getRecoveryOriginal(),raw);assert.equal(recovery.getSnapshot().persisted,false);pass('An unreadable or future local save is preserved byte for byte while current edits remain session-only');
 saved.clear();const working=new D.DocumentStore(),setter=localStorage.setItem;localStorage.setItem=()=>{throw Error('Quota exceeded')};working.commit('Quota test',p=>p.scenario='Retained in memory');assert.equal(working.getSnapshot().persisted,false);assert.equal(working.getSnapshot().project.scenario,'Retained in memory');localStorage.setItem=setter;pass('Storage failure keeps edits in memory and reports session-only persistence');
 await fs.writeFile('qa/full-ui-review-contracts-results.json',JSON.stringify({passed:checks.length,checks,errors:[],scope:'Prototype contracts, not native or scientific qualification'},null,2)+'\n');
}finally{await fs.rm(temporary,{force:true})}
