import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import { browser, sleep } from './browser.mjs';

const b = await browser(), checks = [];
const pass = name => { checks.push(name); console.log('PASS ' + name); };
// Compare glyph axes with the actual rendered face edges. This catches upright
// flipping, missing foreshortening and missing shear without copying face data.
async function inspectFaces(name) {
  await sleep(120);
  const labels = await b.evaluate(`Array.from(document.querySelectorAll('[data-cube-label]'), text => {
    const face = text.parentElement.querySelector('.cube-face');
    const p = Array.from(face.points, point => [point.x, point.y]);
    const m = text.transform.baseVal.consolidate().matrix;
    return {name: text.dataset.cubeLabel, matrix: [m.a,m.b,m.c,m.d,m.e,m.f],
      expected: [(p[1][0]-p[0][0])/54, (p[1][1]-p[0][1])/54,
        -(p[3][0]-p[0][0])/54, -(p[3][1]-p[0][1])/54,
        p.reduce((sum,v)=>sum+v[0],0)/4, p.reduce((sum,v)=>sum+v[1],0)/4]};
  })`);
  assert.ok(labels.length > 0, 'Visible labels exist');
  for (const label of labels) label.matrix.forEach((value, i) =>
    assert.ok(Math.abs(value-label.expected[i]) < 0.00002,
      `${name}: ${label.name} glyph axis/anchor ${i} follows its face`));
  pass(name + ': lettering follows the rendered face axes and anchor');
  return labels;
}
async function roll(degrees) {
  await b.click('[data-view="top"]');
  await b.evaluate(`(() => { const s=__lab.scene;
    s.camera.up.applyAxisAngle(s.camera.getWorldDirection(s.camera.position.clone()), -${degrees}*Math.PI/180);
    s.camera.lookAt(s.orbit.target); s.orbit.update(); })()`);
}
try {
  await b.send('Emulation.setDeviceMetricsOverride', {width:1512,height:982,deviceScaleFactor:1,mobile:false});
  const oldOrigin=await b.evaluate('performance.timeOrigin');await b.send('Page.navigate', {url:'http://127.0.0.1:4174/?qa=cube-labels-'+Date.now()+'#model'});
  await b.until(`performance.timeOrigin!==${oldOrigin}&&Boolean(window.__lab?.scene && document.querySelector("[data-cube-label]"))`);
  const project = await b.evaluate('JSON.stringify(__lab.store.getSnapshot().project)');
  await b.click('[data-cube="home"]');
  const oblique = await inspectFaces('Oblique view');
  assert.ok(oblique.length > 1 && oblique.some(l => Math.abs(l.matrix[0]*l.matrix[2]+l.matrix[1]*l.matrix[3]) > .05),
    'Oblique label axes include the same shear as the cube face');
  pass('Oblique faces foreshorten and shear their labels');
  await b.screenshot('cube-labels-oblique');
  await roll(89); const before = (await inspectFaces('89 degree roll'))[0].matrix;
  await roll(91); const after = (await inspectFaces('91 degree roll'))[0].matrix;
  assert.ok(before.slice(0,4).every((value,i) => Math.abs(value-after[i]) < .04),
    'Crossing 90 degrees must not flip the label upright');
  pass('Lettering stays continuous through the former upright-flip boundary');
  await roll(180); const upsideDown = await inspectFaces('180 degree roll');
  assert.ok(upsideDown[0].matrix[0] < -.99 && upsideDown[0].matrix[3] < -.99,
    'Printed lettering remains upside down with the rolled face');
  pass('Half-turn keeps printed lettering upside down');
  await b.screenshot('cube-labels-rolled');
  await roll(270); await inspectFaces('270 degree roll');
  await b.click('[data-cube="home"]'); await b.click('[data-cube="right"]');
  await inspectFaces('Adjacent-view arrow');
  assert.equal(await b.evaluate('JSON.stringify(__lab.store.getSnapshot().project)'), project);
  pass('Cube navigation leaves model data unchanged');
  assert.deepEqual(b.errors, []); pass('No browser runtime exceptions');
  await b.click('[data-cube="home"]');
  await fs.writeFile('qa/cube-labels-results.json', JSON.stringify({passed:checks.length,checks,errors:b.errors},null,2)+'\n');
} catch(error) {
  await b.screenshot('cube-labels-failure'); console.error(error); process.exitCode=1;
} finally { b.close(); }
