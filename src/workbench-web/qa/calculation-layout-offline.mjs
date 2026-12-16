import assert from 'node:assert/strict';import fs from 'node:fs/promises';import {browser} from './browser.mjs';const b=await browser(),checks=[];
async function check(name,expression){assert.ok(await b.evaluate(`Boolean(${expression})`),name);checks.push(name);console.log('PASS '+name)}
try{
 await b.send('Emulation.setDeviceMetricsOverride',{width:1512,height:982,deviceScaleFactor:1,mobile:false});
 await b.send('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:-1,uploadThroughput:-1});
 const origin=await b.evaluate('performance.timeOrigin');await b.send('Page.navigate',{url:'file:///Users/jordialbaredafortuny/Desktop/iSimpa/I-Simpa%20Workbench%2002.html#calculate'});await b.until(`performance.timeOrigin!==${origin}&&!!document.querySelector('.calculate-sheet')`);
 if(!await b.evaluate('!!document.querySelector(".calculation-details")'))await b.click('[title="Toggle calculation details"]');
 await check('Standalone offline Calculate has one contextual dock and no Model docks','document.querySelectorAll(".calculation-details").length===1&&!document.querySelector(\'[data-panel="project"]\')&&!document.querySelector(\'[data-panel="properties"]\')');
 const selected=await b.evaluate('Array.from(document.querySelectorAll(".output-choice input:checked")).map(e=>e.ariaLabel).join()');await b.click('[aria-label="Explain Speech intelligibility · STI"]');
 await check('Standalone offline output inspection keeps selection unchanged',`document.querySelector('.calculation-context').textContent.includes('versioned IEC')&&Array.from(document.querySelectorAll('.output-choice input:checked')).map(e=>e.ariaLabel).join()===${JSON.stringify(selected)}`);
 if(!await b.evaluate('document.querySelector(\'[aria-label="Phase & transfer response"]\').checked'))await b.click('[aria-label="Phase & transfer response"]');
 await check('Standalone offline request still blocks unavailable capabilities','Array.from(document.querySelectorAll(".request-problem")).some(e=>e.textContent.includes("Complex-pressure"))&&document.querySelector(".command-ribbon .primary").disabled');
 await b.screenshot('calculation-layout-offline');assert.deepEqual(b.errors,[]);await fs.writeFile('qa/calculation-layout-offline-results.json',JSON.stringify({passed:checks.length,checks,errors:b.errors},null,2)+'\n');
}finally{await b.send('Network.emulateNetworkConditions',{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1});b.close()}
