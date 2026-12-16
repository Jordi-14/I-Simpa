import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {browser,sleep} from './browser.mjs';
const b=await browser(),checks=[];
const check=async(name,expression)=>{assert.ok(await b.evaluate(`Boolean(${expression})`),name);checks.push(name);console.log('PASS '+name)};
const element=selector=>`document.querySelector(${JSON.stringify(selector)})`;
const text=(label,root='document')=>`Array.from(${root}.querySelectorAll('button')).find(e=>e.textContent.trim()===${JSON.stringify(label)})`;
async function click(expression){
 await b.evaluate(`(()=>{const e=${expression};if(!e)throw Error('Missing control');e.scrollIntoView({block:'nearest',behavior:'instant'})})()`);await sleep(80);
 const point=await b.evaluate(`(()=>{const e=${expression},r=e.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2,hit=document.elementFromPoint(x,y);if(!r.width||!r.height||!(e===hit||e.contains(hit)))throw Error('Obstructed control: '+e.textContent);return{x,y}})()`);await b.mouse(point.x,point.y);
}
const bounds=()=>b.evaluate(`(()=>{const r=document.querySelector('.lifecycle-guide').getBoundingClientRect();return{x:r.x,y:r.y,width:r.width,height:r.height}})()`);
const inside=`(()=>{const r=document.querySelector('.lifecycle-guide').getBoundingClientRect();return r.left>=7&&r.top>=7&&r.right<=innerWidth-7&&r.bottom<=innerHeight-7})()`;
async function dragTo(x,y){
 const start=await b.evaluate(`(()=>{const r=document.querySelector('.guide-drag-handle').getBoundingClientRect();return{x:r.x+20,y:r.y+r.height/2}})()`);
 await b.send('Input.dispatchMouseEvent',{type:'mouseMoved',...start});await b.send('Input.dispatchMouseEvent',{type:'mousePressed',...start,button:'left',buttons:1,clickCount:1});
 await b.send('Input.dispatchMouseEvent',{type:'mouseMoved',x:(start.x+x)/2,y:(start.y+y)/2,button:'left',buttons:1});await b.send('Input.dispatchMouseEvent',{type:'mouseMoved',x,y,button:'left',buttons:1});
 await b.send('Input.dispatchMouseEvent',{type:'mouseReleased',x,y,button:'left',buttons:0,clickCount:1});await sleep(150);
}
const next=()=>click(element('.lifecycle-guide footer .primary'));
try{
 await b.send('Emulation.setDeviceMetricsOverride',{width:1512,height:982,deviceScaleFactor:1,mobile:false});
 await b.send('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:-1,uploadThroughput:-1});
 const origin=await b.evaluate('performance.timeOrigin');await b.send('Page.navigate',{url:'file:///Users/jordialbaredafortuny/Desktop/iSimpa/I-Simpa%20Workbench%2002.html?guide-review='+Date.now()+'#model'});
 await b.until(`performance.timeOrigin!==${origin}&&!!document.querySelector('.workspace-tabs')`,25000);
 await click(text('File',"document.querySelector('.main-menu')"));await click(element('[data-command="examples"]'));await b.until(`!!document.querySelector('.lifecycle-demo-start')`);
 await click(text('Start lifecycle demo'));await b.until(`!!document.querySelector('.lifecycle-guide')&&!document.querySelector('dialog[open]')`,25000);
 await check('The production walkthrough starts offline without development hooks',`!window.__lab&&document.querySelector('.lifecycle-guide h3').textContent==='Save the baseline'`);
 const initial=await bounds(),undo=await b.evaluate(`document.querySelector('.command-ribbon [title^="Undo:"]').title`);
 const handle=await b.evaluate(`(()=>{const r=document.querySelector('.guide-drag-handle').getBoundingClientRect();return{x:r.x+20,y:r.y+r.height/2}})()`);
 await dragTo(handle.x+320,handle.y-210);let moved=await bounds();assert.ok(Math.abs(moved.x-initial.x-320)<2&&Math.abs(moved.y-initial.y+210)<2);checks.push('Dragging the title handle repositions the actual guide');
 await check('Moving the guide preserves the current step and model edit history',`document.querySelector('.lifecycle-guide h3').textContent==='Save the baseline'&&document.querySelector('.command-ribbon [title^="Undo:"]').title===${JSON.stringify(undo)}`);
 await next();let following=await bounds();assert.ok(Math.abs(following.x-moved.x)<2&&Math.abs(following.y-moved.y)<2);checks.push('The next step keeps the guide at the chosen position');
 await click(element('.lifecycle-guide .guide-action'));await check('A guide action opens Calculate without moving the guide',`document.querySelector('[data-workspace="calculate"]').getAttribute('aria-current')==='page'&&Math.abs(document.querySelector('.lifecycle-guide').getBoundingClientRect().x-${moved.x})<2`);
 await click(element('[data-workspace="model"]'));
 await click(element('[aria-label="Minimize lifecycle guide"]'));await check('Minimize has its own control and keeps a reachable move handle',`!!document.querySelector('.lifecycle-guide.collapsed .guide-drag-handle')&&!document.querySelector('.lifecycle-guide h3')`);
 const minimized=await bounds();assert.ok(Math.abs(minimized.x-moved.x)<2&&Math.abs(minimized.y-moved.y)<2);checks.push('Minimizing preserves the panel origin');
 await click(element('[aria-label="Expand lifecycle guide"]'));await check('Expanding restores the same step',`document.querySelector('.lifecycle-guide h3').textContent==='Capture a baseline run'`);
 await dragTo(1511,981);await check('Dragging to the lower-right edge keeps the whole guide visible',inside);
 await dragTo(1,1);await check('Dragging to the upper-left edge stays inside the viewport',inside);
 const corner=await bounds();await b.evaluate(`document.querySelector('.guide-drag-handle').focus()`);await b.key('ArrowRight');await b.key('ArrowDown');const keyboard=await bounds();assert.ok(Math.abs(keyboard.x-corner.x-10)<2&&Math.abs(keyboard.y-corner.y-10)<2);checks.push('Keyboard arrows move the focused handle without advancing the guide');
 await b.key('Home');await check('Home restores the default guide position',`Math.abs(document.querySelector('.lifecycle-guide').getBoundingClientRect().left-245)<2`);
 await b.send('Emulation.setDeviceMetricsOverride',{width:360,height:500,deviceScaleFactor:1,mobile:false});await sleep(150);await check('Window resizing keeps the guide and footer reachable',`${inside}&&document.querySelector('.lifecycle-guide footer').getBoundingClientRect().bottom<=innerHeight`);
 await b.send('Emulation.setDeviceMetricsOverride',{width:1512,height:982,deviceScaleFactor:1,mobile:false});await b.evaluate(`document.querySelector('.guide-drag-handle').focus()`);await b.key('Home');
 await next();await check('The Scenarios step explicitly names its File menu location',`document.querySelector('.lifecycle-guide>p').textContent.includes('File → Scenarios')`);
 await click(text('File',"document.querySelector('.main-menu')"));await check('Both guide routes match actual File commands',`!!document.querySelector('[data-command="scenarios"]')&&!!document.querySelector('[data-command="update-geometry"]')`);await b.key('Escape');
 await click(element('.lifecycle-guide .guide-action'));await check('The Scenarios action opens the real scenario manager',`!!document.querySelector('.scenario-list')&&!!document.querySelector('[aria-label="New scenario name"]')`);await click(element('[aria-label="Close Projects"]'));
 await next();await next();await check('The geometry step explicitly names its File menu location',`document.querySelector('.lifecycle-guide>p').textContent.includes('File → Update geometry')`);
 await b.screenshot('lifecycle-guide-movable');await click(element('.lifecycle-guide .guide-action'));await check('The geometry action opens the real CAD update review',`!!document.querySelector('dialog[aria-label="Update geometry"] .cad-import-layout')`);
 await click(text('Use included revised DXF'));await b.until(`!!document.querySelector('.cad-preview')`,25000);await check('The walkthrough update still stages the bundled revision',`!!document.querySelector('.cad-row-list')&&document.querySelector('.cad-import-controls').textContent.includes('Drawing units')`);
 await click(text('Cancel',"document.querySelector('dialog[aria-label=\"Update geometry\"] footer')"));
 await check('Cancelling CAD review retains the current walkthrough step',`!document.querySelector('.cad-import-layout')&&document.querySelector('.lifecycle-guide h3').textContent==='Review the revised CAD'`);
 await click(element('[aria-label="Close lifecycle guide"]'));await check('Close dismisses the guide without closing the workbench',`!document.querySelector('.lifecycle-guide')&&!!document.querySelector('.workspace-tabs')`);
 assert.deepEqual(b.errors,[]);
 await fs.writeFile('qa/lifecycle-guide-workflows-results.json',JSON.stringify({date:'2026-11-30',passed:checks.length,checks,errors:b.errors,scope:'Offline production artifact; actual pointer/keyboard movement and real scenario/CAD commands'},null,2)+'\n');
}catch(error){await b.screenshot('lifecycle-guide-failure');console.error(error);console.error(b.errors);process.exitCode=1}finally{await b.send('Network.emulateNetworkConditions',{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1});b.close()}
