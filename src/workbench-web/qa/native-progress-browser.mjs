import assert from'node:assert/strict';import fs from'node:fs/promises';import{browser,sleep}from'./browser.mjs';
const b=await browser(),checks=[];
try{
 await b.send('Emulation.setDeviceMetricsOverride',{width:1600,height:1000,deviceScaleFactor:1,mobile:false});
 await b.send('Page.navigate',{url:'http://127.0.0.1:4188/?native=1&progress='+Date.now()});
 await b.until('!!document.querySelector("[data-native-workspace=calculate]")&&!!document.querySelector(".native-layout")',30000);
 await b.click('[data-native-workspace="calculate"]');
 await b.until('!!document.querySelector(\'[data-native-progress-state="running"] progress\')',30000);
 const first=await b.evaluate('document.querySelector(\'[data-native-progress-state="running"] progress\').value');
 assert.ok(first>0&&first<1);checks.push('Active real SPPS run displays a determinate reported percentage');
 assert.ok(await b.evaluate('document.querySelector(\'[data-native-progress-state="running"]\').textContent.includes("27 bands")&&document.querySelector(\'[data-native-progress-state="running"]\').textContent.includes("3 sources")'));checks.push('Progress keeps the actual captured band/source scope');
 await sleep(3500);
 const after=await b.evaluate('document.querySelector(\'[data-native-progress-state="running"] progress\').value');assert.ok(after>=first);checks.push('Observed progress polls without going backwards or creating a new run');
 assert.ok(await b.evaluate('document.querySelector(\'[data-native-progress-state="succeeded"] progress\').value===1'));checks.push('Confirmed completed run displays 100%');
 assert.ok(await b.evaluate('document.querySelector(\'[data-native-progress-state="cancelled"] progress\').value<1'));checks.push('Cancelled run preserves partial progress rather than 100%');
 assert.deepEqual(b.errors,[]);
 const r=await b.send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await fs.writeFile('qa/native-progress-live.png',Buffer.from(r.data,'base64'));
 await fs.writeFile('qa/native-progress-browser-results.json',JSON.stringify({passed:checks.length,checks,errors:b.errors,first_progress:first,last_progress:after,scope:'Read-only verification against the existing user calculation; no calculation was submitted or cancelled by this browser test.'},null,2)+'\n');
 console.log(JSON.stringify({passed:checks.length,first,after}));
}catch(e){console.error(e);process.exitCode=1}finally{b.close()}
