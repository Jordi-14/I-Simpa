import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {build} from 'esbuild';
import {browser,sleep} from './browser.mjs';
const temp='qa/.full-ui-offline-fixture.mjs',file='/private/tmp/isimpa-full-review-inputs.json',checks=[];
await build({stdin:{contents:"export {createTwoShoeboxProject} from './src/two-shoebox';",resolveDir:process.cwd()},outfile:temp,bundle:true,platform:'node',format:'esm',logLevel:'silent'});
const {createTwoShoeboxProject}=await import('./.full-ui-offline-fixture.mjs?'+Date.now());
const project=createTwoShoeboxProject();delete project.origin;await fs.writeFile(file,JSON.stringify(project));
const b=await browser();
async function check(name,expression){assert.ok(await b.evaluate(`Boolean(${expression})`),name);checks.push(name);console.log('PASS '+name)}
const button=label=>`Array.from(document.querySelectorAll('button')).find(e=>e.textContent.trim()===${JSON.stringify(label)})`;
async function click(expression){const p=await b.evaluate(`(()=>{const e=${expression};e.scrollIntoView({block:'nearest',inline:'nearest'});const r=e.getBoundingClientRect();return{x:r.x+r.width/2,y:r.y+r.height/2}})()`);await b.mouse(p.x,p.y)}
async function reload(){const origin=await b.evaluate('performance.timeOrigin');await b.send('Page.reload',{ignoreCache:true});await b.until(`performance.timeOrigin!==${origin}&&!!document.querySelector('.workspace-tabs')`);await sleep(150)}
async function open(){const {root}=await b.send('DOM.getDocument'),{nodeId}=await b.send('DOM.querySelector',{nodeId:root.nodeId,selector:'.workbench>input[type=file]'});await b.send('DOM.setFileInputFiles',{nodeId,files:[file]});await sleep(180)}
async function intercept(){await b.evaluate(`(()=>{window.__offlineFiles=[];const create=window.__offlineOriginalObjectURL||URL.createObjectURL;window.__offlineOriginalObjectURL=create;URL.createObjectURL=blob=>{window.__offlineFiles.push(blob);return create(blob)}})()`)}
try{
 await b.send('Emulation.setDeviceMetricsOverride',{width:1280,height:800,deviceScaleFactor:1,mobile:false});
 await b.send('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:-1,uploadThroughput:-1});
 const navigation=await b.evaluate('performance.timeOrigin');await b.send('Page.navigate',{url:'file:///Users/jordialbaredafortuny/Desktop/iSimpa/I-Simpa%20Workbench%2002.html?review=full-ui-'+Date.now()});await b.until(`performance.timeOrigin!==${navigation}&&!!document.querySelector('.workspace-tabs')`);await b.evaluate('localStorage.clear()');await reload();
 await check('Standalone production UI works offline without development hooks','!window.__lab&&document.querySelectorAll(".workspace-tabs button").length===3');
 await open();await check('Offline file opening detects the two separate Spaces','document.querySelectorAll(".project-spaces .field").length===2&&document.querySelector(".document-title strong").textContent==="Two shoebox rooms"');
 await intercept();await click(button('File'));await click(`document.querySelector('[data-command="save"]')`);const exported=JSON.parse(await b.evaluate('window.__offlineFiles.at(-1).text()'));assert.ok(!Object.hasOwn(exported,'origin'));checks.push('Offline Open removes the previous optional origin rather than inheriting it');
 await b.fill('[aria-label="Space 1 name"]','Foyer');await b.key('Enter');await reload();
 await check('Offline reload restores custom project inputs and Space names','document.querySelector(".document-title strong").textContent==="Two shoebox rooms"&&document.querySelector(\'[aria-label="Space 1 name"]\').value==="Foyer"');
 await click(`document.querySelector('[data-group="Listening positions / Box A"]')`);const selected=await b.evaluate('document.querySelector(".properties-content h2").textContent');await click(button('File'));await b.key('Escape');await check('Offline menu Escape preserves the selected object',`document.querySelector('.properties-content h2').textContent===${JSON.stringify(selected)}&&!document.querySelector('.context-menu')`);
 await click(button('Materials'));await click(`document.querySelector('[data-material-tab="custom"]')`);await click(button('New material'));await b.fill('[aria-label="Material name"]','Offline resize draft');
 await b.send('Emulation.setDeviceMetricsOverride',{width:900,height:650,deviceScaleFactor:1,mobile:false});
 await b.until(`(()=>{const r=document.querySelector('.floating .dockable-materials')?.parentElement.getBoundingClientRect();return r&&r.right<=innerWidth&&r.bottom<=innerHeight})()`);
 await check('Offline floating panel reflows within a smaller browser window',`(()=>{const r=document.querySelector('.floating .dockable-materials').parentElement.getBoundingClientRect();return r.x>=0&&r.y>=0&&r.right<=innerWidth&&r.bottom<=innerHeight})()`);
 await check('Offline resize preserves the focused input and unapplied draft','document.activeElement===document.querySelector(\'[aria-label="Material name"]\')&&document.activeElement.value==="Offline resize draft"');await b.screenshot('full-ui-review-offline');await click(button('Cancel'));await click(`document.querySelector('[aria-label="Close Materials"]')`);
 const raw='{"schema":99,"original":"offline exact bytes"}';await b.evaluate(`localStorage.setItem('isimpa-lab-v2-project',${JSON.stringify(raw)})`);await reload();
 await check('Offline unreadable saved inputs produce a visible recovery action','!!document.querySelector("dialog[open] .recovery-details")&&document.querySelector(".recovery-status").getBoundingClientRect().width>0');await intercept();await click(button('Export original saved inputs'));assert.equal(await b.evaluate('window.__offlineFiles.at(-1).text()'),raw);checks.push('Offline recovery exports original bytes unchanged');await b.key('Escape');await open();
 await check('Opening valid inputs while recovery is protected leaves the original local bytes intact',`localStorage.getItem('isimpa-lab-v2-project')===${JSON.stringify(raw)}&&document.querySelector('.save-indicator').textContent.includes('Session only')`);
 await intercept();await click(button('File'));await click(`document.querySelector('[data-command="save"]')`);assert.equal(JSON.parse(await b.evaluate('window.__offlineFiles.at(-1).text()')).name,'Two shoebox rooms');checks.push('Current valid inputs remain exportable while local recovery is protected');
 await b.evaluate('localStorage.clear()');assert.deepEqual(b.errors,[]);await fs.writeFile('qa/full-ui-review-offline-results.json',JSON.stringify({passed:checks.length,checks,errors:b.errors,scope:'Standalone file with networking disabled; no native or scientific qualification'},null,2)+'\n');
}catch(error){await b.screenshot('full-ui-review-offline-failure');console.error(error);console.error(b.errors);process.exitCode=1}finally{
 await b.send('Network.emulateNetworkConditions',{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1});await fs.rm(file,{force:true});await fs.rm(temp,{force:true});b.close();
}
