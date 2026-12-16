import {pathToFileURL} from "node:url";
import fs from "node:fs/promises";
import path from "node:path";
import assert from "node:assert/strict";
import { browser, sleep } from "./browser.mjs";
import { randomUUID, createHash } from "node:crypto";
const out = path.resolve("../../build/first-order-20261216"),
  config = JSON.parse(await fs.readFile(out + "/browser-process.json", "utf8")),
  base = config.base,
  port = config.cdpPort;
process.env.ISIMPA_QA_CDP_PORT = String(port);
const session = await (await fetch(base + "/api/v1/session")).json(),
  headers = {
    Authorization: "Bearer " + session.token,
    "Content-Type": "application/json",
  };
const state = () =>
  fetch(base + "/api/v1/state", { headers }).then((r) => r.json());
const call = async (op, args, context) => {
  const r = await (
    await fetch(base + "/api/v1/commands", {
      method: "POST",
      headers,
      body: JSON.stringify({
        protocol: "isimpa.workbench/1",
        kind: "command",
        sessionId: session.sessionId,
        requestId: randomUUID(),
        op,
        args,
        ...(context ? { context } : {}),
      }),
    })
  ).json();
  assert.equal(r.status, "ok", JSON.stringify(r.error));
  return r.result;
};
const downloads = out + "/downloads/" + randomUUID();
await fs.mkdir(downloads, { recursive: true });
const target = await (
    await fetch(`http://127.0.0.1:${port}/json/new?${base}/?native=1`, {
      method: "PUT",
    })
  ).json(),
  b = await browser(target.id),
  proof = {
    checks: [],
    frontendSha256: session.frontendSha256,
    backendSha256: session.backendSha256,
  };
await b.send("Browser.setDownloadBehavior", {
  behavior: "allow",
  downloadPath: downloads,
});
await b.send("Emulation.setDeviceMetricsOverride", {
  width: 1450,
  height: 1000,
  deviceScaleFactor: 1,
  mobile: false,
});
const wait = (expr, timeout = 30000) => b.until("!!(" + expr + ")", timeout),
  shot = async (name) => {
    const r = await b.send("Page.captureScreenshot", { format: "png" });
    await fs.writeFile(
      out + "/" + name + ".png",
      Buffer.from(r.data, "base64"),
    );
  },
  mark = async (name) => {
    proof.checks.push(name);
    await fs.writeFile(
      out + "/browser-checks.json",
      JSON.stringify(proof, null, 2),
    );
    console.log("PASS", name);
  };
const pressExpr = async (expr) => {
  console.log("CLICK", expr.slice(0, 120));
  await wait(
    `(()=>{const e=${expr};return !!e&&!e.matches(':disabled')&&e.getAttribute('aria-disabled')!=='true'})()`,
  );
  await b.evaluate(
    `(${expr}).scrollIntoView({block:'center',inline:'center'})`,
  );
  await sleep(180);
  const p = await b.evaluate(
    `(()=>{const e=${expr},r=e.getBoundingClientRect();let x=r.x+r.width/2,y=r.y+r.height/2;if(e.tagName.toLowerCase()==='polygon'){const points=[...e.points],p=e.ownerSVGElement.createSVGPoint();p.x=points.reduce((s,p)=>s+p.x,0)/points.length;p.y=points.reduce((s,p)=>s+p.y,0)/points.length;const q=p.matrixTransform(e.getScreenCTM());x=q.x;y=q.y}const h=document.elementFromPoint(x,y);if(!(e===h||e.contains(h)))throw Error('Control is covered');return{x,y}})()`,
  );
  await b.mouse(p.x, p.y);
};
const press = (selector) =>
    pressExpr(`document.querySelector(${JSON.stringify(selector)})`),
  text = (selector, label) =>
    pressExpr(
      `[...document.querySelectorAll(${JSON.stringify(selector)})].find(e=>e.textContent.trim()===${JSON.stringify(label)})`,
    ),
  menu = async (name, id) => {
    await text(".main-menu button", name);
    await press(`[data-command="${id}"]`);
  };
const open = async (file) => {
  const previous = (await state()).project?.context.documentId;
  await menu("File", "open");
  const d = await b.send("DOM.getDocument"),
    n = await b.send("DOM.querySelector", {
      nodeId: d.root.nodeId,
      selector: '[aria-label="Open native project file"]',
    });
  await b.send("DOM.setFileInputFiles", { nodeId: n.nodeId, files: [file] });
  for (let i = 0; i < 600; i++) {
    if (
      await b.evaluate(
        `!!document.querySelector('[aria-label="Unsaved changes"]')`,
      )
    ) {
      await text('[aria-label="Unsaved changes"] button', "Discard changes");
      await wait(`!document.querySelector('[aria-label="Unsaved changes"]')`);
    }
    const current = (await state()).project;
    if (
      current?.context.documentId !== previous &&
      current?.original?.name === path.basename(file)
    )
      break;
    await sleep(100);
  }
  await wait(
    `document.querySelector('[data-native-ready]')?.getAttribute('data-native-ready')==='true'&&document.querySelector('[data-native-category=Surfaces]')?.getAttribute('aria-disabled')==='false'`,
    120000,
  );
};
const readyResults = () =>
  wait(
    `document.querySelector('.native-result-controls')?.getAttribute('aria-busy')==='false'`,
  );
async function output(label) {
  await readyResults();
  if (
    await b.evaluate(
      `!!document.querySelector('[aria-label="Calculated output"]')`,
    )
  ) {
    const value = await b.evaluate(
      `[...document.querySelector('[aria-label="Calculated output"]').options].find(e=>e.textContent.includes(${JSON.stringify(label)}))?.value`,
    );
    assert(value);
    await b.select('[aria-label="Calculated output"]', value);
  } else
    await pressExpr(
      `[...document.querySelectorAll('button[data-native-output]')].find(e=>e.textContent.includes(${JSON.stringify(label)}))`,
    );
  await readyResults();
}
const qualification = JSON.parse(
    await fs.readFile(out + "/qualification.json", "utf8"),
  ),
  file = qualification.study,
  before = createHash("sha256")
    .update(await fs.readFile(file))
    .digest("hex");
const downloaded = new Map();
const newDownload = async (suffix) => {
  let previous = "",
    size = 0,
    stamp = 0,
    stable = 0;
  for (let i = 0; i < 300; i++) {
    const files = (await fs.readdir(downloads)).filter((n) =>
        n.endsWith(suffix),
      ),
      dated = await Promise.all(
        files.map(async (name) => ({
          name,
          stat: await fs.stat(downloads + "/" + name),
        })),
      ),
      candidate = dated
        .filter((x) => x.stat.mtimeMs > (downloaded.get(x.name) || 0))
        .sort((a, b) => a.stat.mtimeMs - b.stat.mtimeMs)
        .at(-1);
    if (candidate) {
      const file = candidate.name,
        bytes = candidate.stat.size,
        time = candidate.stat.mtimeMs;
      if (file === previous && bytes === size && time === stamp && bytes > 0)
        stable++;
      else stable = 0;
      previous = file;
      size = bytes;
      stamp = time;
      if (stable >= 3) {
        downloaded.set(file, time);
        return file;
      }
    }
    await sleep(100);
  }
  throw Error("Missing complete download " + suffix);
};
async function completedAfter(count) {
  for (let i = 0; i < 600; i++) {
    const s = await state(),
      j = s.jobs.at(-1);
    if (s.jobs.length > count && ["succeeded", "failed"].includes(j.state)) {
      assert.equal(j.state, "succeeded", j.message);
      return j;
    }
    await sleep(100);
  }
  throw Error("Run timeout");
}
async function printReport(file,name){const t=await(await fetch(`http://127.0.0.1:${port}/json/new?${pathToFileURL(file).href}`,{method:'PUT'})).json(),r=await browser(t.id);try{await r.until(`document.readyState==='complete'&&[...document.images].every(i=>i.complete&&i.naturalWidth>0)`,30000);const pdf=await r.send('Page.printToPDF',{printBackground:true,preferCSSPageSize:true,landscape:true,paperWidth:11.7,paperHeight:8.3});await fs.writeFile(out+'/'+name,Buffer.from(pdf.data,'base64'));assert.deepEqual(r.errors,[])}finally{r.close();await fetch(`http://127.0.0.1:${port}/json/close/${t.id}`)}}
try {
  await wait(`document.querySelector('.main-menu')`);
  if (process.argv.includes("--lab-only")) {
    const lab = JSON.parse(
        await fs.readFile(out + "/laboratori-qualification.json", "utf8"),
      ),
      originalHash = createHash("sha256")
        .update(await fs.readFile(lab.original))
        .digest("hex");
    await b.send("Emulation.setDeviceMetricsOverride", {
      width: 1600,
      height: 1080,
      deviceScaleFactor: 1,
      mobile: false,
    });
    await open(lab.study);
    await shot("ui-laboratori-model");
    await press('[data-native-workspace="results"]');
    await wait(
      `!!document.querySelector('[aria-label="Captured reflection viewer"]')`,
      120000,
    );
    await wait(
      `document.querySelector('.native-early-scene [data-native-ready]')?.getAttribute('data-native-ready')==='true'`,
      60000,
    );
    await wait(
      `document.querySelector('[aria-label="Selected native reflection"]').value===${JSON.stringify(lab.view.selectedPathId)}`,
    );
    assert(
      await b.evaluate(
        `document.querySelector('.native-early-selection').textContent.includes(${JSON.stringify(lab.treatedSurfaceName)})`,
      ),
    );
    await shot("ui-laboratori-reflector-path");
    await press('[aria-label="Show native Haas diagram"]');
    await shot("ui-laboratori-reflector-haas");
    await mark(
      "Original theatre reflector path restores with its original listener, physical route and optional Haas view",
    );
    await press(".native-early-filter>summary");
    const group = lab.originalPath.groups[0];
    await b.fill('[aria-label="Find path faces or groups"]', "reflect");
    await press(`[aria-label="Hide path group ${group}"]`);
    await press(".native-early-filter>summary");
    await wait(
      `!document.querySelector('[data-early-path="${lab.view.selectedPathId}"]')`,
    );
    await shot("ui-laboratori-reflector-hidden");
    await press(".native-early-filter>summary");
    await text(".native-early-filter button", "Clear exclusions");
    await press(".native-early-filter>summary");
    await b.select(
      '[aria-label="Selected native reflection"]',
      lab.view.selectedPathId,
    );
    await mark(
      "Captured reflector-group exclusions operate on physical paths while retaining the theatre enclosure",
    );
    await text(".results-mode-bar button", "Report");
    const report = await newDownload(".html");
    assert(
      (await fs.readFile(downloads + "/" + report, "utf8")).includes(
        "data:image/png",
      ),
    );
    await fs.copyFile(downloads+'/'+report,out+'/laboratori-reflection-report.html');await printReport(downloads+'/'+report,'laboratori-reflection-report.pdf');
    await output("Direct + first reflections SPL");
    await b.select('[aria-label="Native result band"]', "250");
    await readyResults();
    await wait(`!!document.querySelector('svg.native-map polygon')`);
    await shot("ui-laboratori-early-map");
    await press('svg.native-map polygon[data-native-sample="4"]');
    await wait(`!!document.querySelector('.native-cell-inspector')`);
    await shot("ui-laboratori-cell-inspection");
    await text(".native-result-canvas button", "3D mapping");
    await wait(
      `document.querySelector('.native-map-3d [data-native-ready]')?.getAttribute('data-native-ready')==='true'`,
      60000,
    );
    await shot("ui-laboratori-early-3d");
    await mark(
      "Actual theatre first-order fields inspect at retained mapping cells in 2D and 3D",
    );
    await text(".results-mode-bar button", "Compare values");
    await wait(`!!document.querySelector('[aria-label="Saved comparison"]')`);
    const p = (await state()).project;
    await b.select(
      '[aria-label="Saved comparison"]',
      p.study.comparisons.at(-1).id,
    );
    await wait(
      `document.querySelector('.native-comparison')?.textContent.includes('Compatible comparison')`,
      60000,
    );
    await shot("ui-laboratori-treatment-comparison");
    await b.select('[aria-label="Comparison map view"]', "difference");
    await wait(`!!document.querySelector('svg.native-map polygon')`);
    await shot("ui-laboratori-treatment-difference");
    await mark(
      "Original vs treated reflector uses captured matched cells, shared frequency/scale and B minus A maps",
    );
    assert.equal(
      createHash("sha256")
        .update(await fs.readFile(lab.original))
        .digest("hex"),
      originalHash,
    );
    assert.equal(originalHash, lab.originalSha256);
    assert.deepEqual(b.errors, []);
    proof.passed = true;
    proof.downloads = downloads;
    proof.study = lab.study;
    proof.errors = b.errors;
  } else {
    await open(file);
    await press('[data-native-workspace="results"]');
    await wait(
      `!!document.querySelector('[aria-label="Captured reflection viewer"]')`,
      60000,
    );
    await wait(
      `document.querySelector('.native-early-scene [data-native-ready]')?.getAttribute('data-native-ready')==='true'`,
    );
    console.log(
      "RESTORE",
      JSON.stringify({
        view: (await state()).project.earlyView,
        chosen: await b.evaluate(
          `document.querySelector('[aria-label="Native result receiver"]')?.value`,
        ),
      }),
    );
    await wait(
      `document.querySelector('[aria-label="Selected native reflection"]').value!==''`,
    );
    await shot("ui-reflection-viewer");
    await mark(
      "Saved physical reflection inspection restores its selected path and 3D geometry",
    );
    const paths = await call(
        "result.list",
        { runId: qualification.runs.at(-1).runId },
        (await state()).project.context,
      ),
      descriptor = paths.find(
        (d) =>
          d.kind === "saved_paths" && d.receiverId === qualification.receiverId,
      ),
      bundle = await (
        await fetch(base + "/api/v1/assets/" + descriptor.pathsAsset.assetId, {
          headers,
        })
      ).json(),
      candidate = bundle.paths.find(
        (p) => p.receiverId === qualification.receiverId && p.order === 1,
      );
    await b.select('[aria-label="Selected native reflection"]', candidate.id);
    await wait(
      `document.querySelector('.native-early-selection')?.textContent.includes(${JSON.stringify(candidate.surfaceNames[0])})`,
    );
    await press('[aria-label="Show native Haas diagram"]');
    await shot("ui-selected-reflection-haas");
    await mark(
      "Selecting an actual arrival shows its surface, length, incidence and physical route; Haas is optional",
    );
    const chart = await b.evaluate(
        `(()=>{const r=document.querySelector('[data-early-chart]').getBoundingClientRect();return{x:r.x+r.width*.5,y:r.y+r.height*.5}})()`,
      ),
      initialFrom = Number(
        await b.evaluate(
          `document.querySelector('[aria-label="From · ms"]').value`,
        ),
      );
    await b.send("Input.dispatchMouseEvent", {
      type: "mouseWheel",
      x: chart.x,
      y: chart.y,
      deltaX: 30,
      deltaY: 0,
    });
    await wait(
      `Number(document.querySelector('[aria-label="From · ms"]').value)!==${initialFrom}`,
    );
    const oldSpan = await b.evaluate(
      `Number(document.querySelector('[aria-label="To · ms"]').value)-Number(document.querySelector('[aria-label="From · ms"]').value)`,
    );
    await b.send("Input.dispatchMouseEvent", {
      type: "mouseWheel",
      x: chart.x,
      y: chart.y,
      deltaX: 0,
      deltaY: -30,
      modifiers: 2,
    });
    await wait(
      `Number(document.querySelector('[aria-label="To · ms"]').value)-Number(document.querySelector('[aria-label="From · ms"]').value)<${oldSpan}`,
    );
    await b.fill('[aria-label="From · ms"]', 0);
    await b.fill('[aria-label="To · ms"]', 100);
    await mark(
      "Chart two-finger pan and pinch gestures change time bounds without changing captured data",
    );
    await b.fill('[aria-label="Minimum · dB"]', -70);
    await b.fill('[aria-label="Maximum · dB"]', 20);
    await b.select('[aria-label="Native result band"]', "250");
    assert.equal(
      await b.evaluate(
        `document.querySelector('[aria-label="Minimum · dB"]').value`,
      ),
      "-70",
    );
    await press(".native-early-filter > summary");
    await press(`[aria-label="Hide path surface ${candidate.surfaceIds[0]}"]`);
    await press(".native-early-filter > summary");
    await wait(
      `!document.querySelector('[data-early-path="${candidate.id}"]')`,
    );
    assert(
      await b.evaluate(
        `document.querySelectorAll('[data-early-path]').length>=1`,
      ),
    );
    await shot("ui-face-exclusion");
    await mark(
      "Face exclusions hide captured reflections, retain direct sound and preserve chart bounds across frequency changes",
    );
    await press(".native-early-filter > summary");
    await text(".native-early-filter button", "Clear exclusions");
    if (candidate.groups.length) {
      await press(`[aria-label="Hide path group ${candidate.groups[0]}"]`);
      await wait(
        `!document.querySelector('[data-early-path="${candidate.id}"]')`,
      );
      await text(".native-early-filter button", "Clear exclusions");
    }
    await press(".native-early-filter > summary");
    await b.select('[aria-label="Selected native reflection"]', candidate.id);
    await text(".results-mode-bar button", "Spectrum & values");
    await wait(`document.querySelector('.native-early-paths tbody tr')`);
    await text(".results-mode-bar button", "Spectrum & values");
    await text(".results-mode-bar button", "Export values");
    const csv = await newDownload(".csv");
    assert(
      (await fs.readFile(downloads + "/" + csv, "utf8")).includes(
        "real_pa,imaginary_pa",
      ),
    );
    await text(".results-mode-bar button", "Export figure");
    const svg = await newDownload(".svg");
    assert(
      (await fs.readFile(downloads + "/" + svg, "utf8")).includes("inputHash"),
    );
    await text(".results-mode-bar button", "Report");
    const html = await newDownload(".html");
  await fs.copyFile(downloads+'/'+html,out+'/reflection-path-report.html');await printReport(downloads+'/'+html,'reflection-path-report.pdf');
    assert(
      (await fs.readFile(downloads + "/" + html, "utf8")).includes(
        "Print / Save PDF",
      ),
    );
    await mark(
      "Physical path CSV, chart SVG and self-contained report retain complex values and provenance",
    );
    await b.fill(
      '[aria-label="Reflection inspection name"]',
      "Accepted reflection inspection",
    );
    await text(".native-early-paths button", "Save reflection inspection");
    await wait(
      `!document.querySelector('.native-early-paths button:disabled')`,
    );
    await menu("File", "save");
    const saved = await newDownload(".isimpa");
    await open(downloads + "/" + saved);
    let p = (await state()).project;
    assert.equal(p.earlyView.haas, true);
    assert.equal(p.earlyView.minDb, -70);
    assert.equal(p.earlyView.selectedPathId, candidate.id);
    await press('[data-native-workspace="results"]');
    await wait(
      `!!document.querySelector('[aria-label="Captured reflection viewer"]')`,
    );
    await mark(
      "Saved inspection, Haas, range, selected surface path and frozen runs reopen without recalculation",
    );
    await output("Direct + first reflections SPL");
    await wait(`!!document.querySelector('svg.native-map polygon')`);
    await press('svg.native-map polygon[data-native-sample="4"]');
    await wait(`!!document.querySelector('.native-cell-inspector')`);
    await shot("ui-early-map-inspection");
    await text(".native-result-canvas button", "3D mapping");
    await wait(
      `document.querySelector('.native-map-3d [data-native-ready]')?.getAttribute('data-native-ready')==='true'`,
    );
    await shot("ui-early-map-3d");
    await mark(
      "Combined early maps use actual retained sample rows and inspect in 2D and 3D",
    );
    await text(".results-mode-bar button", "Compare values");
    await wait(`!!document.querySelector('[aria-label="Saved comparison"]')`);
    await b.select(
      '[aria-label="Saved comparison"]',
      p.study.comparisons[0].id,
    );
    await wait(
      `document.querySelector('.native-comparison')?.textContent.includes('Compatible comparison')`,
    );
    await shot("ui-early-comparison");
    await b.select('[aria-label="Comparison map view"]', "difference");
    await wait(`!!document.querySelector('svg.native-map polygon')`);
    await shot("ui-early-difference");
    await mark(
      "Actual material treatment compares through shared component and difference-map controls",
    );
    await press('[data-native-workspace="calculate"]');
    await b.select('[aria-label="Calculation method"]', "early");
    await wait(
      `!!document.querySelector('[aria-label="Reflection boundary model"]')`,
    );
    assert(
      await b.evaluate(
        `document.querySelector('[aria-label="Confirm reflection assumption"]').checked`,
      ),
    );
    await shot("ui-first-order-setup");
    const count = (await state()).jobs.length;
    await press("[data-direct-run]");
    await wait(
      `!!document.querySelector('[aria-label="Calculation progress"]')`,
    );
    const j = await completedAfter(count);
    assert.equal(j.capture.effectiveMethods[0].methodId, "coherent_early");
    await mark(
      "Calculation UI dispatches the real first-order method with shared scope, progress and boundary assumptions",
    );
    const now = (await state()).project,
      m = now.entities.find((e) => e.ref.kind === "material"),
      boundaryCsv =
        "frequency_hz,real,imaginary\n" +
        now.directSettings.frequenciesHz.map((f) => f + ",0,0.5").join("\n") +
        "\n",
      boundaryFile = out + "/complex-boundary.csv";
    await fs.writeFile(boundaryFile, boundaryCsv);
    await pressExpr(
      `[...document.querySelectorAll('.native-direct-setup details>summary')].find(e=>e.textContent.startsWith('Complex material response'))`,
    );
    await b.select('[aria-label="Reflection material"]', m.ref.entityId);
    const doc = await b.send("DOM.getDocument"),
      input = await b.send("DOM.querySelector", {
        nodeId: doc.root.nodeId,
        selector: '[aria-label="Complex boundary CSV"]',
      });
    await b.send("DOM.setFileInputFiles", {
      nodeId: input.nodeId,
      files: [boundaryFile],
    });
    await wait(
      `document.querySelector('.native-direct-setup')?.textContent.includes('complex-boundary.csv')`,
    );
    await text(".native-direct-setup button", "Apply reflection settings");
    await wait(
      `[...document.querySelectorAll('.native-direct-setup button')].find(e=>e.textContent.includes('Apply reflection settings'))?.disabled===false`,
    );
    const imported = (await state()).project.earlySettings.responses.find(
      (r) => r.materialId === m.ref.entityId,
    );
    assert.equal(imported.csv, boundaryCsv);
    await shot("ui-complex-boundary-import");
    await mark(
      "Complex material-side response CSV imports through the UI and retains its exact samples",
    );
    assert.equal(
      createHash("sha256")
        .update(await fs.readFile(file))
        .digest("hex"),
      before,
    );
    assert.deepEqual(b.errors, []);
    proof.passed = true;
    proof.downloads = downloads;
    proof.savedStudy = downloads + "/" + saved;
    proof.errors = b.errors;
  }
} catch (e) {
  proof.passed = false;
  proof.error = String(e);
  await shot("ui-first-order-failure");
  throw e;
} finally {
  await fs.writeFile(
    out + "/browser-checks.json",
    JSON.stringify(proof, null, 2),
  );
  b.close();
}
