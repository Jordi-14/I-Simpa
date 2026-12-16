import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {browser,sleep} from './browser.mjs';
const b=await browser(),checks=[];
async function check(name,expression){assert.ok(await b.evaluate(`Boolean(${expression})`),name);checks.push(name);console.log('PASS '+name)}
const button=(label,root='document')=>`Array.from(${root}.querySelectorAll('button')).find(e=>e.textContent.trim()===${JSON.stringify(label)})`;
async function click(expression){const point=await b.evaluate(`(()=>{const e=${expression};if(!e)throw Error('Missing control');e.scrollIntoView({block:'nearest',inline:'nearest'});const r=e.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2,hit=document.elementFromPoint(x,y);if(e.disabled||!r.width||!r.height||!(hit===e||e.contains(hit)))throw Error('Unavailable control: '+e.textContent);return{x,y}})()`);await b.mouse(point.x,point.y)}
async function reload(){const origin=await b.evaluate('performance.timeOrigin');await b.send('Page.reload',{ignoreCache:true});await b.until(`performance.timeOrigin!==${origin}&&!!window.__lab?.scene`);await sleep(150)}
async function menu(name,command){await click(button(name,"document.querySelector('.main-menu')"));if(command)await click(`document.querySelector('[data-command="${command}"]')`)}
async function run(){const count=await b.evaluate('__lab.runs.length');await click(`document.querySelector('.command-ribbon .primary')`);await b.until(`__lab.runs.length===${count+1}`,15000);await click(button('Inspect results'))}
try{
 await b.send('Emulation.setDeviceMetricsOverride',{width:1512,height:982,deviceScaleFactor:1,mobile:false});
 await b.send('Page.navigate',{url:'http://127.0.0.1:4174/?review=full-ui-'+Date.now()+'#model'});await b.until('!!window.__lab?.scene');await b.evaluate('localStorage.clear()');await reload();
 await menu('File','two-shoebox');await check('File menu opens two independently detected enclosed Spaces','__lab.store.getSnapshot().project.name==="Two shoebox rooms"&&document.querySelectorAll(".project-spaces .field").length===2');
 await b.fill('[aria-label="Space 1 name"]','Theatre');await b.key('Enter');await reload();
 await check('Reload restores the saved non-demo study and renamed Space','__lab.store.getSnapshot().project.name==="Two shoebox rooms"&&document.querySelector(\'[aria-label="Space 1 name"]\').value==="Theatre"&&document.querySelector(".save-indicator").textContent.includes("Saved locally")');
 await b.evaluate(`__lab.store.select(['Box A-receiver'])`);await menu('File');
 await check('Opening a menu puts keyboard focus on its first enabled action','document.activeElement.dataset.command==="open"');await b.key('ArrowDown');
 await check('Menu arrow navigation reaches the next action','document.activeElement.dataset.command==="save"');await b.key('m','KeyM');
 await check('Typing in an open menu does not trigger a Model transform','__lab.tool==="select"');await b.key('Escape');
 await check('Escape closes only the menu and preserves model selection','!document.querySelector(".context-menu")&&__lab.store.getSnapshot().selection.join() === "Box A-receiver"');
 await menu('Tools','array');await check('Receiver generation has keyboard-contained dialog focus','!!document.querySelector("dialog[open]")&&!!document.activeElement.closest("dialog")');
 for(const [label,value]of [['Array rows',2],['Array columns',2],['Array origin X',1],['Array origin Y',1]])await b.fill('[aria-label="'+label+'"]',value);
 await click(button('Create 4 receivers'));await check('Receiver array creates four positions as one selected command','__lab.store.getSnapshot().selection.length===4&&__lab.store.getSnapshot().undoLabel==="Create 4 receiver array"');
 await b.key('z','KeyZ',4);await check('Undo removes the whole receiver array','__lab.store.getSnapshot().project.entities.filter(e=>e.kind==="receiver").length===2');
 await b.key('z','KeyZ',12);await check('Redo restores the same receiver identities','__lab.store.getSnapshot().selection.length===4');
 await menu('File','baseline');await menu('Tools','material');
 await b.send('Emulation.setDeviceMetricsOverride',{width:900,height:650,deviceScaleFactor:1,mobile:false});
 await b.until(`(()=>{const r=document.querySelector('.floating .dockable-materials').parentElement.getBoundingClientRect();return r.x>=0&&r.y>=0&&r.right<=innerWidth&&r.bottom<=innerHeight})()`);
 await check('Floating material browser stays completely on screen after shrinking the window',`(()=>{const r=document.querySelector('.floating .dockable-materials').parentElement.getBoundingClientRect();return r.x>=0&&r.y>=0&&r.right<=innerWidth&&r.bottom<=innerHeight})()`);
 await check('Floating panel close control remains reachable','(()=>{const e=document.querySelector(\'[aria-label="Close Materials"]\'),r=e.getBoundingClientRect();return r.bottom<innerHeight&&r.right<innerWidth&&!!document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)?.closest("button")})()');await b.screenshot('full-review-floating-after');
 await click(`document.querySelector('[aria-label="Close Materials"]')`);await b.send('Emulation.setDeviceMetricsOverride',{width:1512,height:982,deviceScaleFactor:1,mobile:false});await sleep(100);
 const panel=await b.evaluate(`__lab.store.getSnapshot().project.entities.find(e=>e.kind==='surface'&&e.geometryRole==='panel').id`);
 await b.evaluate(`__lab.store.patch([${JSON.stringify(panel)}],{locked:true});__lab.store.select([${JSON.stringify(panel)}])`);
 await check('Locked surface activation is disabled in Properties',`${button('Disable selected surfaces')}.disabled`);
 await b.evaluate(`__lab.store.commit('Unlock test panel',p=>p.entities.find(e=>e.id===${JSON.stringify(panel)}).locked=false)`);await click(button('Disable selected surfaces'));
 await check('An unlocked two-sided panel deactivates without an enclosure warning',`!__lab.store.getSnapshot().project.entities.find(e=>e.id===${JSON.stringify(panel)}).enabled&&!document.querySelector('.geometry-review')`);await b.evaluate('__lab.store.undo();__lab.store.select([])');
 await menu('Tools','source');
 const cursor=await b.evaluate('(()=>{const r=__lab.scene.renderer.domElement.getBoundingClientRect();return{x:r.x+r.width/2,y:r.y+r.height/2}})()');await b.send('Input.dispatchMouseEvent',{type:'mouseMoved',...cursor});
 await check('Shift-Space typing is not consumed by viewport selection cycling',`(()=>{const input=document.querySelector('[aria-label="Source name"]');input.focus();const event=new KeyboardEvent('keydown',{key:' ',code:'Space',shiftKey:true,bubbles:true,cancelable:true});input.dispatchEvent(event);return !event.defaultPrevented})()`);
 await check('Space on a focused button is not consumed by viewport panning',`(()=>{const input=${button('Duplicate',"document.querySelector('.source-editor')")};input.focus();const event=new KeyboardEvent('keydown',{key:' ',code:'Space',bubbles:true,cancelable:true});input.dispatchEvent(event);return !event.defaultPrevented})()`);
 const originalX=await b.evaluate('Number(document.querySelector(\'[aria-label="Source X"]\').value)');await b.fill('[aria-label="Source X"]',originalX+.25);
 await click(button('New source',"document.querySelector('.source-editor')"));
 await check('Starting another source retains an unapplied source draft','document.querySelector(".source-editor").textContent.includes("Another source action is waiting")&&Number(document.querySelector(\'[aria-label="Source X"]\').value)==='+String(originalX+.25));
 await click(button('Discard changes',"document.querySelector('.source-editor')"));await check('Discard resolves the queued source action explicitly','document.querySelector(".source-editor h2").textContent==="New source"&&!document.querySelector(".source-editor").textContent.includes("Another source action is waiting")');await click(`document.querySelector('[aria-label="Close Source editor"]')`);
 await b.evaluate(`__lab.action('reset-panels');__lab.store.reset()`);await click(`document.querySelector('[data-workspace="calculate"]')`);
 await click(`document.querySelector('[aria-label="Direct sound level"]')`);await run();
 const directId=await b.evaluate('__lab.runs.at(-1).id');
 await click(button('Compare values'));await b.select('[aria-label="Alternative run"]',await b.evaluate('__lab.runs[0].id'));await b.select('[aria-label="Comparison display"]','difference');
 await check('Unverified recorded-versus-legacy comparison explains why difference is unavailable','document.querySelector(".comparison-compatibility").textContent.includes("older unrecorded")&&!document.querySelector(".comparison-maps .heatmap")&&document.querySelector(".comparison-summary strong").textContent.includes("Unavailable")');
 await b.evaluate(`window.__reviewDownloads=[];const create=URL.createObjectURL;URL.createObjectURL=blob=>{window.__reviewDownloads.push(blob);return create(blob)}`);await click(button('Export comparison'));
 const incompatibleCsv=await b.evaluate('window.__reviewDownloads.at(-1).text()');assert.ok(incompatibleCsv.includes('older unrecorded')&&incompatibleCsv.includes('Comparison status')&&incompatibleCsv.includes('Receiver ID')&&incompatibleCsv.includes('Unavailable'));checks.push('Comparison CSV uses the same eligibility result and includes stable receiver identities');
 await b.select('[aria-label="Comparison display"]','side');await check('Incompatible runs still permit inspection of their captured absolute maps','document.querySelectorAll(".comparison-maps .heatmap").length===2');await b.screenshot('full-review-incompatible-comparison');
 await click(button('Single run'));await click(`document.querySelector('[data-workspace="calculate"]')`);
 await b.evaluate(`__lab.store.commit('Change environment',p=>p.settings.temperature=18)`);await run();const changedId=await b.evaluate('__lab.runs.at(-1).id');await click(button('Compare values'));await b.select('[aria-label="Alternative run"]',directId);
 await check('Changed-input inspector identifies the captured environment edit','document.querySelector(".properties-content").textContent.includes("Environment: temperature, humidity or pressure changed")&&!document.querySelector(".properties-content").textContent.includes("inputs are identical")');
 await b.select('[aria-label="Comparison display"]','difference');await check('Same-method environment study retains available pointwise differences','!!document.querySelector(".comparison-maps .heatmap")&&!document.querySelector(".comparison-compatibility")');
 await click(button('Single run'));await b.select('[aria-label="Receiver type"]','points');
 if(await b.evaluate('!document.querySelector(".probe-host")'))await click(button('Spectrum & values'));
 await click(`document.querySelector('.probe-header input[type=checkbox]')`);await check('Response overlay names its captured run explicitly','!!document.querySelector(\'[aria-label="Overlay captured run"]\')&&document.querySelector(".plot-key").textContent.includes("Run 03")');
 await b.screenshot('full-review-explicit-response-overlay');
 // A T20-only run has latent demo time data, but did not request an echogram.
 await b.evaluate(`__lab.store.reset();__lab.store.commit('Scope new point fixture',p=>{p.entities.find(e=>e.id==='L01').id='review-only-point';p.settings.request={outputs:['t20'],sources:p.entities.filter(e=>e.kind==='source').map(e=>e.id),receivers:['review-only-point']}})`);
 await click(`document.querySelector('[data-workspace="calculate"]')`);await run();await click(`document.querySelector('[data-workspace="model"]')`);await b.evaluate(`__lab.store.select(['review-only-point']);__lab.action('properties')`);await click(button('Inspect echogram'));
 await check('Inspect echogram does not substitute a T20-only run for an unrequested response','__lab.workspace==="model"&&document.querySelector(".toast").textContent.includes("Request Energy echogram")');
 // Recover an unreadable local save without allowing an automatic overwrite.
 const raw='{"schema":99,"keep":"original bytes"}';await b.evaluate(`localStorage.setItem('isimpa-lab-v2-project',${JSON.stringify(raw)})`);await reload();
 await check('Unreadable local inputs open an explicit recovery state','document.querySelector("dialog[open] h2").textContent.includes("Local prototype recovery")&&!!document.querySelector(".recovery-status")');
 await b.evaluate(`window.__reviewDownloads=[];const create=URL.createObjectURL;URL.createObjectURL=blob=>{window.__reviewDownloads.push(blob);return create(blob)}`);await click(button('Export original saved inputs'));assert.equal(await b.evaluate('window.__reviewDownloads.at(-1).text()'),raw);checks.push('Recovery exports the exact original saved bytes');
 await b.key('Escape');await b.evaluate(`__lab.store.commit('Keep session work',p=>p.scenario='Recoverable session edits')`);
 await check('Editing after recovery preserves the unreadable save and reports session-only status',`localStorage.getItem('isimpa-lab-v2-project')===${JSON.stringify(raw)}&&document.querySelector('.save-indicator').textContent.includes('Session only')`);await b.screenshot('full-review-recovery');
 await b.evaluate(`localStorage.clear()`);await reload();
 await check('No recovery notice is invented for a fresh valid session','!document.querySelector(".recovery-status,dialog[open]")');
 assert.deepEqual(b.errors,[]);await fs.writeFile('qa/full-ui-review-workflows-results.json',JSON.stringify({passed:checks.length,checks,errors:b.errors,scope:'Agent browser review; no human, native or scientific qualification'},null,2)+'\n');
}catch(error){await b.screenshot('full-ui-review-failure');console.error(error);console.error(b.errors);process.exitCode=1}finally{b.close()}
