import fs from 'node:fs/promises';
import {browser,sleep} from './browser.mjs';
const port=process.env.ISIMPA_QA_CDP_PORT||'9391';
const tab=await(await fetch(`http://127.0.0.1:${port}/json/new?http://127.0.0.1:4191/`,{method:'PUT'})).json();
const b=await browser(tab.id),checks=[];
const check=async(name,expr)=>{if(!await b.evaluate(expr))throw Error(name);checks.push(name)};
const clickText=async(sel,text)=>b.evaluate(`(()=>{const e=[...document.querySelectorAll(${JSON.stringify(sel)})].find(e=>e.textContent.trim()===${JSON.stringify(text)});if(!e)throw Error('Missing button');e.click()})()`);
const menu=async(name,id)=>{await clickText('.main-menu .menu-button',name);await b.click(`[data-command="${id}"]`)};
try{
 await b.send('Emulation.setDeviceMetricsOverride',{width:1600,height:1000,deviceScaleFactor:1,mobile:false});
 await b.until("document.querySelector('[data-native-category=\"Surfaces\"]')?.disabled===false",60000);
 await check('Normal preview root opens native mode',"location.search==='?native=1'");
 await check('Laboratori retains physical groups, listeners and receiving areas',"document.querySelector('[data-native-category=\"Surfaces\"]').textContent.includes('615')&&document.querySelector('[data-native-category=\"Point receivers\"]').textContent.includes('7')&&document.querySelector('[data-native-category=\"Mapping surfaces\"]').textContent.includes('46')");
 await check('Modern saved state is shown',"!document.querySelector('.project-storage-status').textContent.includes('Modified')");
 await b.screenshot('native-authoring-laboratori-model');
 await menu('File','new-project');await b.until("!!document.querySelector('[aria-label=\"New native project geometry\"]')");checks.push('Normal File menu opens the native new-project form');await clickText('[aria-label="New project"] button','Cancel');
 await b.click('[data-native-workspace="calculate"]');await b.until("!!document.querySelector('[aria-label=\"Native setting nbparticules\"]')");await check('Live million-particle setting is preserved',"document.querySelector('[aria-label=\"Native setting nbparticules\"]').value==='1000000'");
 await b.click('[data-native-workspace="results"]');await b.until("!!document.querySelector('[aria-label=\"Native captured run\"]')",60000);await check('All seven captured runs are available',"document.querySelector('[aria-label=\"Native captured run\"]').options.length===7");
 const last=await b.evaluate("[...document.querySelector('[aria-label=\"Native captured run\"]').options].at(-1).value");await b.select('[aria-label="Native captured run"]',last);await b.until("!!document.querySelector('button[data-native-output=\"surface_samples\"]')",30000);await b.click('button[data-native-output="surface_samples"]');await b.until("document.querySelectorAll('.native-map-frame svg polygon').length>5",30000);await b.screenshot('native-authoring-laboratori-mapping');checks.push('Restored actual surface mapping is rendered');
 await check('Only actual calculated output choices are presented',"[...document.querySelectorAll('[data-native-output]')].every(e=>!e.disabled)&&document.querySelectorAll('[data-native-output]').length===2");
 await b.click('button[data-native-output="point"]');await b.until("!!document.querySelector('.native-result-canvas .echogram svg')",30000);await b.screenshot('native-authoring-laboratori-response');checks.push('Restored actual point response is rendered');
 await b.click('[data-native-workspace="model"]');await b.until("document.querySelector('[data-native-category=\"Surfaces\"]')?.disabled===false",30000);await check('Review did not modify the project',"!document.querySelector('.project-storage-status').textContent.includes('Modified')");
 await sleep(200);if(b.errors.length)throw Error(b.errors.join('\n'));checks.push('No runtime exceptions');
 await fs.writeFile('qa/native-authoring-primary-smoke-results.json',JSON.stringify({passed:checks.length,checks,errors:b.errors},null,2)+'\n');console.log({passed:checks.length,checks});
}catch(error){await b.screenshot('native-authoring-primary-failure').catch(()=>{});await fs.writeFile('qa/native-authoring-primary-smoke-results.json',JSON.stringify({passed:checks.length,checks,errors:b.errors,error:String(error)},null,2)+'\n');console.error(error);process.exitCode=1}finally{b.close()}
