import {browser,sleep} from './browser.mjs';
const b=await browser();try{
 await b.send('Emulation.setDeviceMetricsOverride',{width:1512,height:982,deviceScaleFactor:1,mobile:false});
 await b.evaluate('__lab.go("model");__lab.action("reset-panels");__lab.store.reset()');await sleep(150);await b.click('[data-category="mapping"]');await b.screenshot('receivers-model');
 console.log(await b.evaluate('({kinds:__lab.store.getSnapshot().project.entities.reduce((out,e)=>(out[e.kind]=(out[e.kind]||0)+1,out),{}),selected:__lab.store.getSnapshot().selection.length})'));
 await b.click('[data-workspace="results"]');await b.select('[aria-label="Result quantity"]','c50');await sleep(150);await b.screenshot('receivers-mapping-results');
 console.log(await b.evaluate('({cells:document.querySelectorAll(".mapping-cell").length,rows:document.querySelectorAll("[data-probe-row]").length,metric:__lab.query.metric})'));
 await b.click('[data-workspace="model"]');await b.evaluate('__lab.store.select(["L01"])');await sleep(100);await b.evaluate('Array.from(document.querySelectorAll("button")).find(e=>e.textContent.trim()==="Inspect echogram").click()');await sleep(150);await b.screenshot('receivers-point-echogram');console.log('errors',b.errors);
}finally{b.close()}
