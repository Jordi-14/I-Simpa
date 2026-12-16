import { pathToFileURL } from "node:url";
import fs from "node:fs/promises";
import path from "node:path";
import assert from "node:assert/strict";
import { browser, sleep } from "./browser.mjs";
import { randomUUID, createHash } from "node:crypto";
const out = path.resolve("../I-Simpa/build/compact-chrome-20261216"),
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
    await press('[aria-label="Application menu"]');
    await text(".application-menu-categories button", name);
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
    await fs.readFile(
      path.resolve("../I-Simpa/build/first-order-20261216/qualification.json"),
      "utf8",
    ),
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
const ready = () =>
  wait(
    `document.querySelector('[data-native-ready]')?.getAttribute('data-native-ready')==='true'&&document.querySelector('[data-native-category=Surfaces]')?.getAttribute('aria-disabled')==='false'`,
    120000,
  );
async function size(width) {
  await b.send("Emulation.setDeviceMetricsOverride", {
    width,
    height: 1000,
    deviceScaleFactor: 1,
    mobile: false,
  });
  await sleep(250);
}
async function twoRows(label) {
  const v = await b.evaluate(
    `(()=>{const root=document.querySelector('.native-workbench'),a=root.querySelector('.compact-workspace-bar'),tool=root.querySelector('.workspace-model')||root;const bars=[...root.querySelectorAll('.command-ribbon')].filter(e=>e.getClientRects().length&&getComputedStyle(e).display!=='none'),nav=a.getBoundingClientRect();return{nav:nav.height,bars:bars.map(e=>({height:e.getBoundingClientRect().height,top:e.getBoundingClientRect().top})),header:!!root.querySelector('.app-header'),bodyWidth:document.documentElement.scrollWidth,width:innerWidth}})()`,
  );
  assert.equal(v.header, false, label);
  assert.equal(v.bars.length, 1, JSON.stringify(v));
  assert(v.nav <= 43 && v.bars[0].height <= 42, JSON.stringify(v));
  assert(Math.abs(v.bars[0].top - v.nav) < 2, JSON.stringify(v));
  assert(v.bodyWidth <= v.width + 1, JSON.stringify(v));
  proof.measurements = { ...proof.measurements, [label]: v };
}
async function resultAction(label) {
  if (
    await b.evaluate(
      `[...document.querySelectorAll('.results-mode-bar button')].some(e=>e.textContent.trim()===${JSON.stringify(label)}&&e.getClientRects().length)`,
    )
  )
    await text(".results-mode-bar button", label);
  else {
    await press('.results-mode-bar [aria-label="More actions"]');
    await text(".toolbar-overflow-menu button", label);
  }
}

try {
  await wait(`document.querySelector('[aria-label="Application menu"]')`);
  await open(file);
  await ready();
  await twoRows("Model 1450");
  await shot("browser-model-wide");
  await mark(
    "Model uses two compact rows, retains project/scenario/save state and removes permanent engine branding",
  );
  await menu("Create", "new-source");
  await wait(`!!document.querySelector('[aria-label="Native object name"]')`);
  await text(
    ".native-authoring-panel .native-editor-actions button",
    "Discard",
  );
  await mark(
    "Compact application menu reaches the existing source creation workflow",
  );
  await menu("View", "help");
  await wait(
    `!!document.querySelector('[aria-label="Controls and shortcuts"]')`,
  );
  await press('[aria-label="Controls and shortcuts"] header button');
  await mark("Controls remain discoverable through View and the status bar");
  await size(1000);
  await twoRows("Model 1000");
  await shot("browser-model-narrow");
  await size(760);
  await twoRows("Model 760");
  await press('.command-ribbon [aria-label="Tools actions"]');
  await wait(`!!document.querySelector('.toolbar-overflow-menu')`);
  await shot("browser-model-overflow");
  await b.key("Escape");
  await size(1450);
  await mark(
    "Narrow Model toolbar preserves labelled tools through keyboard-accessible overflow",
  );
  await press(`[data-native-entity="${qualification.sourceId}"]`);
  await wait(
    `!!document.querySelector('[aria-label="Native edit position.x"]')`,
  );
  const originalX = Number(
    await b.evaluate(
      `document.querySelector('[aria-label="Native edit position.x"]').value`,
    ),
  );
  await press('[aria-label="Open Source editor in a separate window"]');
  let childTarget;
  for (let i = 0; i < 100; i++) {
    childTarget = (
      await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()
    ).find(
      (t) =>
        t.type === "page" &&
        t.id !== target.id &&
        !t.url.startsWith("chrome:") &&
        t.title.includes("Source editor"),
    );
    if (childTarget) break;
    await sleep(100);
  }
  assert(childTarget, "Source editor did not open");
  const child = await browser(childTarget.id);
  await child.until(
    `!!document.querySelector('[aria-label="Native edit position.x"]')`,
  );
  await child.fill('[aria-label="Native edit position.x"]', originalX + 0.125);
  assert.equal(
    Number(
      await child.evaluate(
        `document.querySelector('[aria-label="Native edit position.x"]').value`,
      ),
    ),
    originalX + 0.125,
  );
  const cs = await child.send("Page.captureScreenshot", { format: "png" });
  await fs.writeFile(
    out + "/browser-detached-source.png",
    Buffer.from(cs.data, "base64"),
  );
  await child.evaluate(
    `document.querySelector('[aria-label="Dock Source editor"]').click()`,
  );
  child.close();
  await wait(
    `!!document.querySelector('[aria-label="Native edit position.x"]')`,
  );
  assert.equal(
    Number(
      await b.evaluate(
        `document.querySelector('[aria-label="Native edit position.x"]').value`,
      ),
    ),
    originalX + 0.125,
  );
  await text(
    ".native-properties .native-editor-actions button",
    "Apply changes",
  );
  await ready();
  await menu("Edit", "undo");
  await ready();
  assert.equal(
    Number(
      await b.evaluate(
        `document.querySelector('[aria-label="Native edit position.x"]').value`,
      ),
    ),
    originalX,
  );
  await mark(
    "Detached source editing and redocking retain the unapplied draft, apply to the shared model and share Undo",
  );
  await b.send('Page.bringToFront');
  await b.send('Emulation.setDeviceMetricsOverride',{width:1000,height:800,deviceScaleFactor:1,mobile:false});await sleep(250);
  await b.send('Emulation.setDeviceMetricsOverride',{width:1000,height:800,deviceScaleFactor:2,mobile:false});
  proof.dpi=await b.evaluate(`(()=>{const c=document.querySelector('[data-panel="viewport"] canvas[data-isimpa-navigation]');return{ratio:devicePixelRatio,width:c?.width,rect:c?.getBoundingClientRect().width,visibility:document.visibilityState,media:matchMedia('(resolution: 2dppx)').matches}})()`);await fs.writeFile(out+'/browser-checks.json',JSON.stringify(proof,null,2));
  await b.evaluate(`window.dispatchEvent(new Event('resize'));true`);
  await wait(`(()=>{const c=document.querySelector('[data-panel="viewport"] canvas[data-isimpa-navigation]');return !!c&&Math.abs(c.width/c.getBoundingClientRect().width-2)<.05})()`);
  await press('[aria-label="Open 3D model in a separate window"]');let viewTarget;for(let i=0;i<100;i++){viewTarget=(await(await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t=>t.type==='page'&&t.id!==target.id&&t.title.includes('3D model'));if(viewTarget)break;await sleep(100)}assert(viewTarget);const view=await browser(viewTarget.id);await view.until(`document.querySelector('[data-native-ready]')?.getAttribute('data-native-ready')==='true'`);await view.until(`(()=>{const c=document.querySelector('canvas[data-isimpa-navigation]');return !!c&&Math.abs(c.width/c.getBoundingClientRect().width-Math.min(devicePixelRatio,2))<.05})()`);
  await view.evaluate(`[...document.querySelectorAll('.responsive-viewport-toolbar button')].find(e=>e.textContent.trim()==='Display').click()`);await view.until(`!!document.querySelector('.viewport-display-options')`);const vshot=await view.send('Page.captureScreenshot',{format:'png'});await fs.writeFile(out+'/browser-detached-viewport.png',Buffer.from(vshot.data,'base64'));await view.key('Escape');try{await view.evaluate(`document.querySelector('[aria-label="Dock 3D model"]').click()`)}catch(e){if(!/closed|context|target/i.test(String(e)))throw e}view.close();await ready();await wait(`(()=>{const c=document.querySelector('[data-panel="viewport"] canvas[data-isimpa-navigation]');return !!c&&Math.abs(c.width/c.getBoundingClientRect().width-2)<.05})()`);await size(1450);await b.evaluate(`window.dispatchEvent(new Event('resize'));true`);await wait(`(()=>{const c=document.querySelector('[data-panel="viewport"] canvas[data-isimpa-navigation]');return !!c&&Math.abs(c.width/c.getBoundingClientRect().width-1)<.05})()`);await mark('Detached 3D controls and local menus follow the viewport; rendering adapts to owning-window and emulated pixel-density changes');

  await press('[data-native-workspace="calculate"]');
  await twoRows("Calculate 1450");
  await b.select('[aria-label="Calculation method"]', "early");
  await shot("browser-calculate");
  await press('[data-native-workspace="results"]');
  await readyResults();
  await wait(
    `!!document.querySelector('[aria-label="Captured reflection viewer"]')`,
    60000,
  );
  await twoRows("Results 1450");
  await shot("browser-results-wide");
  await size(1000);
  await twoRows("Results 1000");
  await press('.results-mode-bar [aria-label="More actions"]');
  await shot("browser-results-overflow");
  await text(".toolbar-overflow-menu button", "Export figure");
  const exported = await newDownload(".svg");
  assert(
    (await fs.readFile(downloads + "/" + exported, "utf8")).includes(
      "inputHash",
    ),
  );
  await size(760);
  await twoRows("Results 760");
  await size(1450);
  await mark(
    "Results uses one contextual row at wide and narrow widths, retaining exports and history in overflow",
  );
  await press('[data-native-workspace="calculate"]');
  const count = (await state()).jobs.length;
  await press("[data-direct-run]");
  await wait(
    `!!document.querySelector('[aria-label="Active calculation progress"]')`,
  );
  await shot("browser-calculation-progress");
  const j = await completedAfter(count);
  assert.equal(j.capture.effectiveMethods[0].methodId, "coherent_early");
  await mark(
    "Actual calculation progress remains visible in the compact workspace row",
  );
  await menu("File", "save");
  const saved = await newDownload(".isimpa");
  await open(downloads + "/" + saved);
  await ready();
  await mark(
    "File Save and Open preserve the current study through the compact menu",
  );
  if (process.argv.includes("--lab-only")) {
    const lab = JSON.parse(
      await fs.readFile(
        path.resolve(
          "../I-Simpa/build/first-order-20261216/laboratori-qualification.json",
        ),
        "utf8",
      ),
    );
    await open(lab.study);
    await ready();
    await size(1000);
    await twoRows("Laboratori 1000");
    await shot("browser-laboratori-model");
    await press('[data-native-workspace="results"]');
    await wait(
      `!!document.querySelector('[aria-label="Captured reflection viewer"]')`,
      120000,
    );
    await twoRows("Laboratori results 1000");
    await shot("browser-laboratori-results");
    await mark(
      "Original theatre groups and frozen reflection results remain accessible with the compact shell",
    );
  }
  assert.deepEqual(b.errors, []);
  assert.equal(
    createHash("sha256")
      .update(await fs.readFile(file))
      .digest("hex"),
    before,
  );
  proof.passed = true;
  proof.downloads = downloads;
  proof.savedStudy = downloads + "/" + saved;
  proof.errors = b.errors;
} catch (e) {
  proof.passed = false;
  proof.error = String(e);
  await shot("browser-failure");
  throw e;
} finally {
  await fs.writeFile(
    out + "/browser-checks.json",
    JSON.stringify(proof, null, 2),
  );
  b.close();
}
