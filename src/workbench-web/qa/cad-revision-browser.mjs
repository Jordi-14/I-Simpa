import fs from 'node:fs/promises';
import path from 'node:path';
import assert from 'node:assert/strict';
import {randomUUID, createHash} from 'node:crypto';
import {browser, sleep} from './browser.mjs';

const output = path.resolve('../../build/cad-revision-20261217');
const config = JSON.parse(await fs.readFile(output + '/browser-process.json', 'utf8'));
const baseline = JSON.parse(await fs.readFile(output + '/baseline-proof.json', 'utf8'));
process.env.ISIMPA_QA_CDP_PORT = String(config.cdpPort);
const base = config.base;
const session = await (await fetch(base + '/api/v1/session')).json();
const headers = {'Authorization': 'Bearer ' + session.token, 'Content-Type': 'application/json'};
const state = () => fetch(base + '/api/v1/state', {headers}).then(reply => reply.json());
const command = async (op, args, context) => {
    const reply = await (await fetch(base + '/api/v1/commands', {method: 'POST', headers, body: JSON.stringify({
        protocol: 'isimpa.workbench/1', kind: 'command', sessionId: session.sessionId, requestId: randomUUID(), op, args,
        ...(context ? {context} : {})
    })})).json();
    assert.equal(reply.status, 'ok', JSON.stringify(reply.error));
    return reply.result;
};
const tab = await (await fetch('http://127.0.0.1:' + config.cdpPort + '/json/new?' + base + '/?native=1', {method: 'PUT'})).json();
const b = await browser(tab.id);
const reviewOnly = process.argv.includes('--review-only');
const evidence = {checks: [], frontendSha256: session.frontendSha256, backendSha256: session.backendSha256};
const mark = async message => {
    evidence.checks.push(message);
    await fs.writeFile(output + (reviewOnly ? '/browser-review-proof.json' : '/browser-proof.json'), JSON.stringify(evidence, null, 2));
    console.log('PASS', message);
};
const wait = (expression, timeout = 120000) => b.until('!!(' + expression + ')', timeout);
const shot = async name => {
    const image = await b.send('Page.captureScreenshot', {format: 'png'});
    await fs.writeFile(output + '/' + name + '.png', Buffer.from(image.data, 'base64'));
};
const press = async expression => {
    await wait('(()=>{const e=' + expression + '; return e && !e.disabled})()');
    await b.evaluate('(' + expression + ').scrollIntoView({block:"center"})');
    await sleep(100);
    const point = await b.evaluate('(()=>{const e=' + expression + ',r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()');
    await b.mouse(point.x, point.y);
};
const selector = value => 'document.querySelector(' + JSON.stringify(value) + ')';
const text = (css, value) => '[...document.querySelectorAll(' + JSON.stringify(css) + ')].find(e=>e.textContent.trim()===' + JSON.stringify(value) + ')';
const menu = async (name, id) => {
    await press(selector('[aria-label="Application menu"]'));
    await press(text('.application-menu-categories button', name));
    await press(selector('[data-command="' + id + '"]'));
};
const inputFile = async (css, filename) => {
    const document = await b.send('DOM.getDocument');
    const input = await b.send('DOM.querySelector', {nodeId: document.root.nodeId, selector: css});
    await b.send('DOM.setFileInputFiles', {nodeId: input.nodeId, files: [filename]});
};
const ready = () => wait('document.querySelector("[data-native-ready]")?.getAttribute("data-native-ready")==="true"');
await b.send('Emulation.setDeviceMetricsOverride', {width: 1600, height: 1100, deviceScaleFactor: 1, mobile: false});
try {
    await menu('File', 'open');
    await inputFile('[aria-label="Open native project file"]', baseline.baselineStudy);
    await ready();
    let project = (await state()).project;
    const identities = project.entities.map(entity => entity.ref.entityId).sort();
    await mark('Opened the calculated CAD baseline through File Open');
    await shot('01-cad-baseline');
    project = await command('scenario.duplicate', {name: 'Reflector lower by 150 mm'}, project.context);
    await b.reload({acceptBeforeUnload: true});
    await ready();
    await menu('File', 'update-geometry');
    await inputFile('[aria-label="Native geometry tool file"]', output + '/example-autocad-revised-final.dxf');
    await press('[...document.querySelectorAll(".native-workspace-tools button")].find(e=>e.textContent.trim().startsWith("Preview"))');
    await wait(selector('[aria-label="Reviewed geometry update"]') + ' && document.querySelectorAll(".geometry-revision-views canvas").length===2');
    await wait('document.querySelectorAll(".geometry-revision-list button").length===6');
    await wait('document.querySelectorAll(".geometry-revision-views [data-native-ready=true]").length===2');
    await sleep(350);
    await shot('02-linked-cad-review');
    if (reviewOnly) {
        await press(text('.geometry-revision-detail button', 'Locate'));
        await sleep(500);
        await shot('02b-reflector-detail');
        await mark('Reviewed the compact controls and unobstructed linked geometry views');
    } else {
    for (let index = 0; index < 6; index++) {
        await press('document.querySelectorAll(".geometry-revision-list button")[' + index + ']');
        await press(selector('[aria-label="Confirm surface correspondence"]'));
    }
    await mark('Reviewed six moved reflector faces in linked current and incoming 3D views');
    await press(text('.native-workspace-tools button', 'Apply reviewed geometry'));
    await wait('!' + selector('[aria-label="Update geometry"]'));
    project = (await state()).project;
    assert.deepEqual(project.entities.map(entity => entity.ref.entityId).sort(), identities);
    await shot('03-updated-reflector-model');
    await mark('Applied the update through the UI and retained every object identity');
    const runsBefore = (await state()).jobs.length;
    await press(text('button', 'Calculate'));
    await press(text('button', 'Run selected outputs'));
    await wait('document.querySelector("progress")');
    await shot('04-native-calculation-progress');
    let job;
    for (let attempt = 0; attempt < 1200; attempt++) {
        const current = await state();
        job = current.jobs.at(-1);
        if (current.jobs.length > runsBefore && ['succeeded', 'failed', 'cancelled'].includes(job?.state)) break;
        await sleep(200);
    }
    assert.equal(job?.state, 'succeeded', JSON.stringify(job));
    evidence.revisedRunId = job.runId;
    await mark('Calculated the revised theatre through Calculate with visible native progress');
    await press(text('button', 'Results'));
    await wait('document.querySelector(".native-result-controls")?.getAttribute("aria-busy")==="false"');
    await shot('05-actual-revised-results');
    const comparison = {id: randomUUID(), name: 'CAD reflector revision', referenceRunId: baseline.baselineRunId, alternativeRunId: job.runId,
        kind: 'maps', metric: 'total_spl', frequencySelection: {kind: 'single', hz: 1000}, groups: null,
        referenceReceiverId: null, alternativeReceiverId: null, pairing: 'matched', view: 'side', relative: false,
        legend: {mode: 'auto', min: 40, max: 80, differenceLimit: 6}};
    project = (await state()).project;
    const result = await command('comparison.query', {definition: comparison}, project.context);
    assert.equal(result.eligibility.status, 'compatible');
    assert(result.matchedSamples > 0);
    evidence.matchedSamples = result.matchedSamples;
    project = await command('comparison.save', {definition: comparison}, project.context);
    await b.reload({acceptBeforeUnload: true});
    await ready();
    await press(text('button', 'Results'));
    await press(text('button', 'Compare values'));
    await b.select('[aria-label="Saved comparison"]', comparison.id);
    await wait('document.querySelectorAll(".native-comparison-pair canvas, .native-comparison-pair svg").length>=2');
    await shot('06-captured-cad-comparison');
    await mark('Compared compatible captured maps at shared frequency and colour limits');
    project = (await state()).project;
    const saved = await command('project.save', {}, project.context);
    const bytes = Buffer.from(await (await fetch(base + '/api/v1/assets/' + saved.asset.assetId, {headers})).arrayBuffer());
    const filename = output + '/Example Theatre CAD comparison.isimpa';
    await fs.writeFile(filename, bytes);
    const reopened = await command('project.open', {assetId: saved.asset.assetId});
    assert.deepEqual(reopened.entities.map(entity => entity.ref.entityId).sort(), identities);
    assert(reopened.study.comparisons.some(value => value.id === comparison.id));
    assert((await command('result.list', {runId: job.runId})).length > 0);
    evidence.savedStudy = filename;
    evidence.savedSha256 = createHash('sha256').update(bytes).digest('hex');
    await mark('Saved and reopened both scenarios, their runs and the comparison definition');
    assert.deepEqual(b.errors, []);
    await mark('No uncaught browser errors during the complete review');
    }
} finally {
    try {await b.send('Browser.close');} catch {}
    b.close();
}
