import fs from 'node:fs/promises';
import {spawn} from 'node:child_process';
import {browser,sleep} from './browser.mjs';

const all=[
 ['compact-ui-workflows.mjs','compact-ui-workflows-results.json'],
 ['selection-editing-workflows.mjs','selection-editing-results.json'],
 ['source-workflows.mjs','source-workflows-results.json'],
 ['mapping-polygon-workflows.mjs','mapping-polygon-workflows-results.json'],
 ['noise-room-workflows.mjs','noise-room-results.json'],
 ['calculation-layout.mjs','calculation-layout-results.json'],
 ['output-approach-workflows.mjs','output-approach-workflows-results.json'],
 ['mapping-results.mjs','mapping-results-results.json'],
 ['clipped-3d-results.mjs','clipped-3d-results-results.json'],
 ['window-workflows.mjs','window-workflows-results.json'],
 ['three-workspaces.mjs','three-workspaces-results.json'],
 ['project-lifecycle-workflows.mjs','project-lifecycle-workflows-results.json'],
 ['project-lifecycle-imports.mjs','project-lifecycle-imports-results.json'],
];
const chosen=process.argv.slice(2),suites=chosen.length?all.filter(([name])=>chosen.includes(name)):all;
let records=[];try{records=JSON.parse(await fs.readFile('qa/compact-ui-regressions.json','utf8')).suites||[]}catch{}
for(const [script,result] of suites){
 const b=await browser();
 try{
  if(!await b.evaluate('!!window.__lab?.lifecycle'))await b.send('Page.navigate',{url:'http://127.0.0.1:4174/#model'});
  await b.until('!!window.__lab?.lifecycle',25000);
  await b.evaluate(`(async()=>{for(const draft of (await import('/src/drafts.ts')).pendingDrafts())draft.discard();__lab.store.cancelGeometryChange();__lab.lifecycle.setManager(null);__lab.lifecycle.setPreview(null);__lab.lifecycle.setGuide(false);await __lab.lifecycle.activate((await import('/src/domain.ts')).exampleStudy());__lab.action('reset-panels');__lab.go('model')})()`);
  await b.until('__lab.lifecycle.status==="saved"',25000);
  const origin=await b.evaluate('performance.timeOrigin');await b.send('Page.navigate',{url:'http://127.0.0.1:4174/?qa=compact-regression-'+Date.now()+'#model'});await b.until(`performance.timeOrigin!==${origin}&&!!window.__lab?.scene`,25000);
 }finally{b.close()}
 await sleep(150);
 const status=await new Promise((resolve,reject)=>{const child=spawn(process.execPath,['--experimental-websocket','qa/'+script],{stdio:'inherit'}),timeout=setTimeout(()=>child.kill(),180000);child.on('error',reject);child.on('exit',code=>{clearTimeout(timeout);resolve(code)})});
 if(status!==0){process.exitCode=1;break}
 const evidence=JSON.parse(await fs.readFile('qa/'+result,'utf8'));
 records=records.filter(record=>record.script!==script);records.push({script,result,passed:evidence.passed,date:'2026-11-29'});
 await fs.writeFile('qa/compact-ui-regressions.json',JSON.stringify({scope:'Sequential UI regressions, fresh persisted example before each suite',suites:records,total:records.reduce((sum,record)=>sum+record.passed,0)},null,2)+'\n');
 console.log('PASS '+script+' · '+evidence.passed+' checks');
}
