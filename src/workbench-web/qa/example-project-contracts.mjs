import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {build} from 'esbuild';
import {webcrypto} from 'node:crypto';
globalThis.crypto ||= webcrypto;
globalThis.localStorage={getItem:()=>null,setItem:()=>{},removeItem:()=>{}};
const output='qa/.example-project.mjs';
try {
 await build({stdin:{contents:"export {initialProject,exampleStudy,upgradeProject} from './src/domain';",resolveDir:process.cwd()},outfile:output,bundle:true,format:'esm',platform:'node'});
 const {initialProject,exampleStudy,upgradeProject}=await import('./.example-project.mjs');
 const project=initialProject();assert.equal(project.name,'Example Theatre');
 const study=exampleStudy();assert.equal(study.scenarios.length,2);assert.equal(study.runs.length,2);
 const legacy=initialProject();legacy.name='Laboratori · AE Theatre';delete legacy.receiverModelVersion;
 legacy.entities.filter(e=>e.kind==='receiver').forEach(e=>e.position[2]-=.9);
 const migrated=upgradeProject(legacy);assert.deepEqual(migrated.entities.filter(e=>e.kind==='receiver').map(e=>e.position),project.entities.filter(e=>e.kind==='receiver').map(e=>e.position));
 const old=exampleStudy({...project,name:'Laboratori · AE Theatre'});assert.equal(old.scenarios.length,2);
 assert.equal(study.runs[0].samples.length,7);assert.ok(study.runs[0].mappingSamples.length>0);
 const treatment=study.scenarios[1].project;assert.equal(treatment.entities.length,project.entities.length);
 assert.deepEqual(treatment.entities.map(e=>e.id),project.entities.map(e=>e.id));
 assert.ok(project.entities.some(e=>e.kind==='mapping'));assert.ok(project.entities.some(e=>e.kind==='surface'&&e.rearMaterial));
 console.log('PASS Example Theatre retains source/receiver identities, front/rear materials, seeded scenarios and point/mapping results; old display name remains compatible');
} finally {await fs.rm(output,{force:true});}
