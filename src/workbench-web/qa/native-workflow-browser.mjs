import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import { browser, sleep } from './browser.mjs';
import { unzipSync, strFromU8 } from 'fflate';
const b = await browser(), checks = [], folder = path.resolve('../Native workflow review/verified');
await fs.mkdir(folder, { recursive: true });
const sel = s => `document.querySelector(${JSON.stringify(s)})`, button = (t, root = 'document') => `Array.from(${root}.querySelectorAll('button')).find(e=>e.textContent.trim()===${JSON.stringify(t)})`;
async function click(e) { await b.until(`!!(${e})&&!(${e}).disabled`, 30000); await b.evaluate(`(${e}).scrollIntoView({block:'center',behavior:'instant'})`); await sleep(100); const p = await b.evaluate(`(()=>{const e=${e},r=e.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2,h=document.elementFromPoint(x,y);if(e.disabled||!(e===h||e.contains(h)))throw Error('Control unavailable: '+e.textContent);return{x,y}})()`); await b.mouse(p.x, p.y); }
async function check(n, e) { assert.ok(await b.evaluate(`Boolean(${e})`), n); checks.push(n); console.log('PASS ' + n); }
async function shot(name) { await sleep(250); const r = await b.send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false }); await fs.writeFile(path.join(folder, name + '.png'), Buffer.from(r.data, 'base64')); console.log('SCREENSHOT ' + name); }
async function downloaded(name) { for (let i = 0; i < 200; i++) {
    try {
        return await fs.readFile(path.join(folder, name));
    }
    catch {
        await sleep(100);
    }
} throw Error('No download ' + name); }
try {
    await b.send('Emulation.setDeviceMetricsOverride', { width: 1600, height: 1000, deviceScaleFactor: 1, mobile: false });
    await b.send('Browser.setDownloadBehavior', { behavior: 'allow', downloadPath: folder });
    await b.send('Page.navigate', { url: 'http://127.0.0.1:4188/?native=1&qa=' + Date.now() });
    await b.until('!!document.querySelector(".native-start article,.native-layout")', 30000);
    if (await b.evaluate('!!document.querySelector(".native-start")'))
        await click(button('Open project', `Array.from(document.querySelectorAll('.native-start article')).find(e=>e.textContent.includes('Teaching room'))`));
    await b.until('!!document.querySelector(".native-scene canvas")&&!document.querySelector(".native-error")&&!document.querySelector(".native-tree>button").disabled', 30000);
    await click(`Array.from(document.querySelectorAll('.native-tree>button')).find(e=>e.textContent.trim()==='Floor')`);
    const floor = await b.evaluate('document.querySelector(\'[aria-label="Native assigned material"]\').value');
    await click(`Array.from(document.querySelectorAll('.native-tree>button')).find(e=>e.textContent.trim()==='Ceiling')`);
    const ceiling = await b.evaluate('document.querySelector(\'[aria-label="Native assigned material"]\').value');
    assert.notEqual(floor, ceiling);
    await check('Official native project opens with real geometry and face-group properties', 'document.querySelector(".native-properties").textContent.includes("triangles")&&document.querySelector(".native-properties h2").textContent==="Ceiling"&&document.querySelector(".dummy-badge").textContent.includes("Native Python")');
    await shot('01-native-model');
    await click(sel('[data-native-workspace="calculate"]'));
    await click(button('Clear', 'document.querySelector(".native-calculate")'));
    await click(sel('[aria-label="Native band 1000"]'));
    for (const [key, value] of [['nbparticules', 50000], ['duree_simulation', 1], ['pasdetemps', .01], ['random_seed', 42]])
        await b.fill('[aria-label="Native setting ' + key + '"]', value);
    await shot('02-native-calculation');
    await click(button('Run SPPS'));
    await b.until('Array.from(document.querySelectorAll(".native-job strong")).some(e=>e.textContent.includes("succeeded"))', 60000);
    await check('Actual SPPS job succeeds through the HTTP/Python/native path', '!document.querySelector(".native-error")&&document.querySelectorAll(".native-job").length===1');
    await click(button('Inspect actual results', 'document.querySelector(".native-job")'));
    await b.until('document.querySelector("[data-native-energy-trace]")?.getAttribute("d")?.startsWith("M")', 20000);
    await click(button('Export actual values CSV'));
    const baseline = (await downloaded('native-spps-energy.csv')).toString();
    await fs.rename(path.join(folder, 'native-spps-energy.csv'), path.join(folder, 'baseline-receiver.csv'));
    assert.ok(baseline.includes('Actual native SPPS'));
    const base = baseline.split('\n').slice(3).filter(Boolean).map(l => Number(l.split(',')[1]));
    assert.equal(base.length, 100);
    assert.ok(base.some(v => v > 0));
    checks.push('CSV contains actual native samples, not synthetic UI values');
    await shot('03-native-baseline-energy');
    await click(sel('[data-native-workspace="model"]'));
    await b.select('[aria-label="Native assigned material"]', floor);
    await click(button('Assign to selection'));
    await b.until('!document.querySelector(".native-error")&&document.querySelector(".native-message").textContent.includes("assignment applied")');
    await click(button('Undo', 'document.querySelector(".native-properties")'));
    await b.until('document.querySelector(\'[aria-label="Native assigned material"]\').value===' + JSON.stringify(ceiling));
    await check('Native Undo restores the actual assignment and UI value', 'document.querySelector(\'[aria-label="Native assigned material"]\').value===' + JSON.stringify(ceiling));
    await click(button('Redo', 'document.querySelector(".native-properties")'));
    await b.until('document.querySelector(\'[aria-label="Native assigned material"]\').value===' + JSON.stringify(floor));
    await check('Native Redo restores the material edit', 'true');
    await shot('04-native-material-edit');
    await click(sel('[data-native-workspace="calculate"]'));
    await check('Native accepted calculation settings survive a material edit', 'document.querySelector(\'[aria-label="Native setting nbparticules"]\').value==="50000"&&document.querySelector(\'[aria-label="Native setting random_seed"]\').value==="42"');
    await click(button('Run SPPS'));
    await b.until('Array.from(document.querySelectorAll(".native-job strong")).filter(e=>e.textContent.includes("succeeded")).length===2', 60000);
    await click(button('Inspect actual results', 'document.querySelectorAll(".native-job")[1]'));
    await b.until('document.querySelector("[data-native-energy-trace]")?.getAttribute("d")?.startsWith("M")');
    await click(button('Export actual values CSV'));
    const edited = (await downloaded('native-spps-energy.csv')).toString();
    await fs.rename(path.join(folder, 'native-spps-energy.csv'), path.join(folder, 'edited-receiver.csv'));
    const after = edited.split('\n').slice(3).filter(Boolean).map(l => Number(l.split(',')[1]));
    assert.notDeepEqual(base, after);
    checks.push('Material edit changes actual SPPS receiver samples with matching seed/settings');
    await shot('05-native-edited-energy');
    await click(button('File', 'document.querySelector(".app-header")'));
    await click(button('Save native copy…'));
    await b.until('!!document.querySelector(".native-message")&&document.querySelector(".native-message").textContent.includes("Saved native copy")', 30000);
    let nativeFile;
    for (let i = 0; i < 150; i++) {
        nativeFile = (await fs.readdir(folder)).find(n => n.endsWith('.proj'));
        if (nativeFile)
            break;
        await sleep(100);
    }
    assert.ok(nativeFile);
    const bytes = await fs.readFile(path.join(folder, nativeFile)), zip = unzipSync(bytes), indexName = Object.keys(zip).find(n => n.endsWith('workbench/native-web-runs.json')), index = JSON.parse(strFromU8(zip[indexName]));
    assert.equal(index.length, 2);
    checks.push('Native .proj copy contains both real runs and preserved project members');
    await click(button('File', 'document.querySelector(".app-header")'));
    await click(button('Open native project…'));
    const { root } = await b.send('DOM.getDocument'), { nodeId } = await b.send('DOM.querySelector', { nodeId: root.nodeId, selector: 'input[aria-label="Open native project file"]' });
    await b.send('DOM.setFileInputFiles', { nodeId, files: [path.join(folder, nativeFile)] });
    await b.until('document.querySelector(".native-message").textContent.includes("Opened original safely")&&!document.querySelector(".native-error")', 30000);
    await click(`Array.from(document.querySelectorAll('.native-tree>button')).find(e=>e.textContent.trim()==='Ceiling')`);
    await b.until('!!document.querySelector(\'[aria-label="Native assigned material"]\')&&!document.querySelector(".native-tree>button").disabled');
    await check('Reopening the saved native copy preserves the edited material', 'document.querySelector(\'[aria-label="Native assigned material"]\').value===' + JSON.stringify(floor));
    await click(sel('[data-native-workspace="calculate"]'));
    await check('Reopening preserves accepted native settings and both completed runs', 'document.querySelector(\'[aria-label="Native setting nbparticules"]\').value==="50000"&&document.querySelectorAll(".native-job").length===2');
    await shot('06-native-reopened');
    assert.deepEqual(b.errors, []);
    await fs.writeFile('qa/native-workflow-browser-results.json', JSON.stringify({ passed: checks.length, checks, errors: b.errors, scope: 'Real browser upload/open, native Python commands, actual C++ SPPS, raw native .recp export, material Undo/Redo and native .proj save/reopen. Sample settings are not a convergence certification.', project_file: path.join(folder, nativeFile), baseline_sum: base.reduce((a, b) => a + b, 0), edited_sum: after.reduce((a, b) => a + b, 0) }, null, 2) + '\n');
}
catch (e) {
    console.error(e);
    console.error(b.errors);
    await shot('native-workflow-failure');
    process.exitCode = 1;
}
finally {
    b.close();
}
