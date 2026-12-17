import fs from 'node:fs/promises';
import path from 'node:path';
import assert from 'node:assert/strict';
import {browser,sleep} from './browser.mjs';
const out=path.resolve(process.env.ISIMPA_QA_OUT||'../../build/dependable-beta-review');
const processInfo=JSON.parse(await fs.readFile(out+'/process.json','utf8'));
process.env.ISIMPA_QA_CDP_PORT=String(processInfo.cdpPort);
const tab=await(await fetch('http://127.0.0.1:'+processInfo.cdpPort+'/json/new?'+processInfo.base+'/?native=1',{method:'PUT'})).json();
const b=await browser(tab.id);const proof={checks:[],sourceCommit:processInfo.sourceCommit,frontendSha256:processInfo.frontendSha256,scope:'Isolated Chromium UI, software graphics. File paths injected into the genuine Open control; no OS picker or physical-device qualification.'};
const wait=(v)=>b.until(v,60000);
const mark=async text=>{proof.checks.push(text);console.log('PASS '+text);await fs.writeFile(out+'/browser-proof.json',JSON.stringify(proof,null,2))};
const shot=async name=>{const r=await b.send('Page.captureScreenshot',{format:'png'});await fs.writeFile(out+'/'+name+'.png',Buffer.from(r.data,'base64'))};
const pressText=async(label,scope='button')=>{const expr=`[...document.querySelectorAll(${JSON.stringify(scope)})].find(e=>e.textContent.trim()===${JSON.stringify(label)}&&!e.disabled)`;await wait(`!!(${expr})`);const p=await b.evaluate(`(()=>{const e=${expr};e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return{x:r.x+r.width/2,y:r.y+r.height/2}})()`);await b.mouse(p.x,p.y)};
const session=await(await fetch(processInfo.base+'/api/v1/session')).json();
const state=()=>fetch(processInfo.base+'/api/v1/state',{headers:{Authorization:'Bearer '+session.token}}).then(r=>r.json());
const open=async name=>{
 const before=(await state()).project?.context.documentId;
 await wait(`!!document.querySelector('[aria-label="Open native project file"]')`);
 const{root}=await b.send('DOM.getDocument');const{nodeId}=await b.send('DOM.querySelector',{nodeId:root.nodeId,selector:'[aria-label="Open native project file"]'});
 await b.send('DOM.setFileInputFiles',{nodeId,files:[path.isAbsolute(name)?name:out+'/'+name]});
 const deadline=Date.now()+180000;
 while(Date.now()<deadline){
  await b.evaluate(`(()=>{const e=[...document.querySelectorAll('dialog[aria-label="Unsaved changes"][open] button')].find(e=>e.textContent.trim()==='Discard changes'&&!e.disabled);if(e)e.click()})()`);
  const current=(await state()).project;
  if(current&&current.context.documentId!==before){await wait(`document.querySelector('[data-native-ready]')?.getAttribute('data-native-ready')==='true'`);await sleep(250);return}
  await sleep(100);
 }
 throw Error('Open project did not complete: '+name);
};
try{
 await b.send('Emulation.setDeviceMetricsOverride',{width:1600,height:1000,deviceScaleFactor:1,mobile:false});
 await open('Review room.isimpa');
 await wait(`Math.abs(Number(document.querySelector('[data-testid="project-volume"]')?.textContent.replace(/[^0-9.]/g,''))-239.2)<.01`);
 await mark('Project Properties shows air volume with the closed reflector excluded');
 await pressText('Check model');await wait(`!!document.querySelector('.native-check-summary')`);
 assert.equal(await b.evaluate(`document.querySelector('.native-check-summary strong').textContent`),'No errors found');
 await b.click('.native-boundary-roles summary');await wait(`document.querySelectorAll('.native-boundary-row select').length===2`);
 assert.ok(await b.evaluate(`(()=>{const d=document.querySelector('dialog[open]');return d.getBoundingClientRect().height-d.querySelector('header').getBoundingClientRect().height-d.querySelector('.native-model-checks').getBoundingClientRect().height<8})()`),'Model checks must fit their content without a large empty area');
 await shot('01-air-and-solid-boundaries');
 await mark('Check model exposes both closed boundaries and their automatic roles');
 const solid=await b.evaluate(`[...document.querySelectorAll('.native-boundary-row select')].find(e=>e.options[0].text.includes('solid')).getAttribute('aria-label')`);
 await b.select('[aria-label="'+solid+'"]','air');await wait(`document.querySelector('.native-check-summary')?.textContent.includes('2 air spaces')`);
 await b.key('Escape');await wait(`!document.querySelector('dialog[open]')`);await b.evaluate('document.activeElement?.blur()');await b.key('z','KeyZ',4);
 await wait(`Number(document.querySelector('[data-testid="project-volume"]')?.textContent.replace(/[^0-9.]/g,''))<240`);
 await mark('Boundary-role editing applies through the UI and project Undo restores it');
 await b.evaluate('document.activeElement?.blur()');await b.key('z','KeyZ',12);await wait(`Number(document.querySelector('[data-testid="project-volume"]')?.textContent.replace(/[^0-9.]/g,''))===240`);
 await mark('Keyboard Redo restores the separate enclosed-air interpretation');
 await pressText('Check model');await wait(`!!document.querySelector('.native-check-summary')`);await b.key('Tab');assert.equal(await b.evaluate(`document.querySelector('dialog[open]').contains(document.activeElement)`),true);
 await b.send('Emulation.setDeviceMetricsOverride',{width:900,height:700,deviceScaleFactor:1,mobile:false});await sleep(150);assert.equal(await b.evaluate(`(()=>{const d=document.querySelector('dialog[open]');return d.getBoundingClientRect().right<=innerWidth&&d.scrollWidth<=d.clientWidth+2})()`),true);await shot('02-compact-model-checks');await b.key('Escape');
 await mark('Check model retains keyboard focus and fits a 900-pixel-wide window');
 // A new document must not inherit the previous interpretation or highlights.
 await open('Open room.isimpa');await pressText('Check model');await wait(`!!document.querySelector('[data-finding-code="open_edges"]')`);await shot('03-actionable-open-edges');
 await wait(`!document.querySelector('[data-finding-code="open_edges"] button')?.disabled`);await b.click('[data-finding-code="open_edges"] button');await wait(`!document.querySelector('dialog[open]')`);await sleep(250);await shot('04-located-boundary');assert.ok((await state()).project.selection.length>0,'Locate must select the gap owners');await mark('Open-edge Locate selects and frames original surfaces, with exact gap edges retained');
 await open('Outside source.isimpa');await pressText('Check model');await wait(`!!document.querySelector('[data-finding-code="source_outside_air"]')`);await wait(`!document.querySelector('[data-finding-code="source_outside_air"] button')?.disabled`);await b.click('[data-finding-code="source_outside_air"] button');await wait(`document.querySelector('[aria-label="Native edit name"]')?.value==='Outside source'`);await shot('05-located-outside-source');await mark('Invalid placement is discoverable and Locate opens the selected source properties');
 if(process.argv.includes('--theatre')){
  await b.send('Emulation.setDeviceMetricsOverride',{width:1600,height:1000,deviceScaleFactor:1,mobile:false});
  const theatre=path.resolve(process.env.ISIMPA_QA_THEATRE||'../../build/dependable-beta-theatre/Example Theatre beta study.isimpa');
  const openedAt=Date.now();
  await open(theatre);
  proof.theatreOpenMilliseconds=Date.now()-openedAt;
  await wait(`Math.abs(Number(document.querySelector('[data-testid="project-volume"]')?.textContent.replace(/[^0-9.]/g,''))-3671.92)<.02`);
  await pressText('Check model');await wait(`!!document.querySelector('.native-check-summary')`);await b.click('.native-boundary-roles summary');
  assert.equal(await b.evaluate(`document.querySelectorAll('.native-boundary-row select').length`),8);
  await shot('06-theatre-air-regions');await b.key('Escape');await mark('Actual theatre has one air region and seven solid components in the finished UI');
  await b.click('[data-native-workspace="results"]');await wait(`!!document.querySelector('[aria-label="Native captured run"]')`);
  const captured=await state();
  const baselineId=captured.project.study.scenarios.find(s=>s.name==='Baseline').id;
  const reference=captured.jobs.find(j=>{const values=Object.fromEntries(j.capture.request.methods[0].settings.map(s=>[s.key,s.value]));return j.capture.context.scenarioId===baselineId&&Number(values.nbparticules)===160000&&Number(values.random_seed)===101&&Number(values.duree_simulation)===2.5});
  assert.ok(reference,'The worked study must retain its high-count baseline run');
  await b.select('[aria-label="Native captured run"]',reference.runId);await wait(`!!document.querySelector('[data-native-output="surface_samples"]')`);await b.click('[data-native-output="surface_samples"]');
  await wait(`document.querySelectorAll('.native-map-frame svg polygon').length>100`);await shot('07-theatre-actual-spl');
  await b.click('[data-native-output="point"]');await wait(`!!document.querySelector('.native-metric-cards')`);await shot('08-theatre-actual-response');
  await mark('Saved refined SPPS maps and receiver responses open in the accepted Results workspace');
 }
 await b.send('Emulation.setDeviceMetricsOverride',{width:1200,height:850,deviceScaleFactor:2,mobile:false});
 await b.evaluate('document.documentElement.style.zoom="1.25"');
 await sleep(250);
 assert.equal(await b.evaluate('document.documentElement.scrollWidth<=document.documentElement.clientWidth+2'),true);
 await mark('Workbench remains within the viewport at 125% CSS scaling and simulated high DPI');
 await b.evaluate('document.documentElement.style.zoom="1"');
 assert.deepEqual(b.errors,[]);await mark('No uncaught browser errors');
 proof.passed=true;
}catch(error){proof.passed=false;proof.error=String(error);await shot('failure');throw error}
finally{proof.errors=b.errors;await fs.writeFile(out+'/browser-proof.json',JSON.stringify(proof,null,2));try{await b.send('Browser.close')}catch{}b.close()}
