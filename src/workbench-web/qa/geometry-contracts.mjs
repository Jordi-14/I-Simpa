import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import ts from 'typescript';
const output=ts.transpileModule(await fs.readFile('src/geometry.ts','utf8'),{compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022}}).outputText;
await fs.writeFile('qa/.geometry-test.mjs',output);
const {analyseGeometry,projectedFloorArea}=await import('./.geometry-test.mjs?'+Date.now());
const checks=[];const pass=n=>{checks.push(n);console.log('PASS '+n)};
function box(prefix,x0,x1,y0=0,y1=10,z0=0,z1=10){const points=[[[x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0]],[[x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1]],[[x0,y0,z0],[x1,y0,z0],[x1,y0,z1],[x0,y0,z1]],[[x0,y1,z0],[x1,y1,z0],[x1,y1,z1],[x0,y1,z1]],[[x0,y0,z0],[x0,y1,z0],[x0,y1,z1],[x0,y0,z1]],[[x1,y0,z0],[x1,y1,z0],[x1,y1,z1],[x1,y0,z1]]];return points.map((polygon,i)=>({id:prefix+i,kind:'surface',position:[0,0,0],rotation:[0,0,0],enabled:true,geometryRole:'boundary',polygon}));}
try{
 const p={entities:box('a',0,10)};let g=analyseGeometry(p);assert.equal(g.status,'closed');assert.ok(Math.abs(g.volume-1000)<1e-8);assert.equal(g.spaces.length,1);pass('Closed cube: one air region and exact analytic volume');assert.ok(Math.abs(projectedFloorArea(p,g.spaces[0])-100)<1e-8);pass('Floor plan projection matches an analytic 100 m² floor');
 const open={entities:p.entities.filter(e=>e.id!=='a1')};g=analyseGeometry(open);assert.equal(g.status,'open');assert.equal(g.volume,null);assert.equal(g.openEdges.length,4);pass('Removing a wall exposes actual open edges and suppresses volume');
 const multi={entities:[...p.entities,...box('b',20,25)]};g=analyseGeometry(multi);assert.equal(g.spaces.length,2);assert.ok(Math.abs(g.volume-1500)<1e-8);pass('Separate enclosures: two Spaces with additive volumes');
 const adjacent={entities:[...p.entities,...box('c',10,15).filter(e=>e.id!=='c4')]};g=analyseGeometry(adjacent);assert.equal(g.status,'closed');assert.equal(g.spaces.length,2);assert.ok(Math.abs(g.volume-1500)<1e-8);pass('Shared partition: two distinct air cells, not one mesh component');
 const merged={entities:adjacent.entities.filter(e=>e.id!=='a5')};g=analyseGeometry(merged);assert.equal(g.status,'closed');assert.equal(g.spaces.length,1);assert.ok(Math.abs(g.volume-1500)<1e-8);pass('Disabling the partition merges Spaces while retaining enclosure');
 const overlapping={entities:[...p.entities,...box('overlap',5,15)]};assert.notEqual(analyseGeometry(overlapping).status,'closed');pass('Overlapping enclosure bounds are reviewed instead of double-counted');
 const panel={...box('panel',4,6)[0],geometryRole:'panel',polygon:[[4,4,5],[6,4,5],[6,6,5],[4,6,5]]};g=analyseGeometry({entities:[...p.entities,panel]});assert.equal(g.status,'closed');assert.ok(Math.abs(g.volume-1000)<1e-8);pass('Two-sided freestanding panel does not form a separate air volume');
 const bad=structuredClone(p);bad.entities[0].polygon[0][2]=1;g=analyseGeometry(bad);assert.equal(g.status,'invalid');assert.equal(g.volume,null);pass('Nonplanar boundaries are unavailable rather than fabricated closed volumes');
 const m=JSON.parse(await fs.readFile('src/data/laboratori.json','utf8'));const theatre={entities:m.surfaces.map(s=>({id:s.id,kind:'surface',enabled:s.enabled,position:[0,0,0],rotation:[0,0,0],polygon:s.points,geometryRole:s.role==='treatment'?'panel':'boundary'}))};g=analyseGeometry(theatre);assert.equal(g.status,'closed');assert.equal(g.spaces.length,1);assert.ok(Math.abs(g.volume-3672.00796)<.001);pass('Actual EASE theatre closes across T-junctions (3672.008 m³)');
 const withoutPanel=structuredClone(theatre);withoutPanel.entities.find(e=>e.geometryRole==='panel').enabled=false;assert.equal(analyseGeometry(withoutPanel).status,'closed');pass('Disabling an actual two-sided theatre panel preserves closure');
 const withoutWall=structuredClone(theatre);withoutWall.entities.find(e=>e.geometryRole==='boundary').enabled=false;assert.notEqual(analyseGeometry(withoutWall).status,'closed');pass('Disabling an actual enclosure face blocks closed-room calculations');
 await fs.writeFile('qa/geometry-contracts-results.json',JSON.stringify({passed:checks.length,checks},null,2)+'\n');
}finally{await fs.unlink('qa/.geometry-test.mjs')}
