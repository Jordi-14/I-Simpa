import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import {browser, sleep} from './browser.mjs';

const b = await browser();
const folder = path.resolve('../Native workflow review/verified');
const workflow = JSON.parse(await fs.readFile('qa/native-workflow-browser-results.json', 'utf8'));
const checks = [];

async function openFile(file) {
    await b.until('!!document.querySelector(".native-workbench")', 30000);
    await b.evaluate('Array.from(document.querySelectorAll(".app-header button")).find(e=>e.textContent==="File").click()');
    await b.evaluate('Array.from(document.querySelectorAll(".native-file-menu button")).find(e=>e.textContent==="Open native project…").click()');
    const {root} = await b.send('DOM.getDocument');
    const {nodeId} = await b.send('DOM.querySelector', {nodeId: root.nodeId, selector: 'input[aria-label="Open native project file"]'});
    await b.send('DOM.setFileInputFiles', {nodeId, files: [file]});
    await b.until('!!document.querySelector(".native-layout")&&document.querySelector(".native-title").textContent==='+JSON.stringify(path.basename(file))+'&&!document.querySelector(".native-tree>button").disabled&&!document.querySelector(".native-error")', 30000);
    await sleep(500);
}
async function shot(name) {
    const r = await b.send('Page.captureScreenshot', {format: 'png', captureBeyondViewport: false});
    await fs.writeFile(path.join(folder, name + '.png'), Buffer.from(r.data, 'base64'));
}

try {
    await b.send('Emulation.setDeviceMetricsOverride', {width:1600,height:1000,deviceScaleFactor:1,mobile:false});
    await b.send('Page.navigate', {url:'http://127.0.0.1:4188/?native=1'});
    await openFile(path.resolve('../../build/native-web/public-projects/elmia-hall.proj'));
    assert.equal(await b.evaluate('document.querySelectorAll(".native-tree>button").length'), 10);
    assert.ok(await b.evaluate('document.querySelector(".native-properties").textContent.includes("7860 triangles")'));
    checks.push('Elmia Hall opens with 10 actual face groups and 7,860 native triangles');
    await shot('07-elmia-native-geometry');
    await b.click('[data-native-workspace="calculate"]');
    assert.ok(await b.evaluate('document.querySelector(".native-calculate .native-error").textContent.includes("No verified historical mesh")'));
    assert.ok(await b.evaluate('Array.from(document.querySelectorAll("button")).find(e=>e.textContent==="Run SPPS").disabled'));
    checks.push('Unverified Elmia mesh preparation blocks Run with an explicit reason');
    await shot('08-elmia-preparation-boundary');
    await openFile(workflow.project_file);
    await b.click('[data-native-workspace="calculate"]');
    await b.until('document.querySelectorAll(".native-job").length===2');
    assert.ok(await b.evaluate('!document.querySelector(".native-calculate .native-error")'));
    checks.push('Saved edited teaching-room project restores both actual runs after the reference review');
    assert.deepEqual(b.errors, []);
    await fs.writeFile('qa/native-reference-browser-results.json', JSON.stringify({passed:checks.length,checks,errors:b.errors},null,2)+'\n');
    console.log(JSON.stringify({passed:checks.length,checks}));
} finally {
    b.close();
}
