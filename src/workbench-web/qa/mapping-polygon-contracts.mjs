import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import ts from 'typescript';
const temporary=['qa/.polygon-geometry.mjs','qa/.polygon-mapping.mjs'],checks=[];
const pass=name=>{checks.push(name);console.log('PASS '+name)};
for(const [index,name]of ['geometry','mapping'].entries()){
 let text=ts.transpileModule(await fs.readFile('src/'+name+'.ts','utf8'),{compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022}}).outputText;
 text=text.replaceAll("'./geometry'","'./.polygon-geometry.mjs'");await fs.writeFile(temporary[index],text);
}
try{
 const M=await import('./.polygon-mapping.mjs?'+Date.now()),G=await import('./.polygon-geometry.mjs');
 const triangle=[[0,0,1.2],[4,0,1.2],[0,4,1.2]],quad=[[0,0,1.2],[4,0,1.2],[3,3,1.2],[0,2,1.2]],concave=[[0,0,1.2],[4,0,1.2],[1,1,1.2],[0,4,1.2]];
 const item=points=>({id:'mapping',kind:'mapping',position:[0,0,0],rotation:[0,0,0],polygon:structuredClone(points),resolution:.5});
 const inside=(point,shape)=>{const delta=point.map((v,i)=>v-shape.origin[i]);return M.pointInMappingPolygon([delta.reduce((s,v,i)=>s+v*shape.u[i],0),delta.reduce((s,v,i)=>s+v*shape.v[i],0)],shape.xy)};
 const t=M.analyseMappingPolygon(triangle);assert.equal(t.area,8);let e=item(triangle);M.regenerateMapping(e);assert.equal(e.polygon.length,3);assert.equal(e.samplingPoints.length,36);pass('Three actual corners remain a triangle with exact area and clipped samples');
 assert.ok(e.samplingPoints.every(p=>p[0]>=0&&p[1]>=0&&p[0]+p[1]<=4+1e-9));pass('Triangle samples never fill the missing half of its bounding rectangle');
 assert.equal(M.analyseMappingPolygon(quad).area,9);e=item(quad);M.regenerateMapping(e);assert.equal(e.polygon.length,4);assert.ok(e.samplingPoints.every(p=>inside(p,M.analyseMappingPolygon(quad))));pass('Irregular quadrilaterals retain their explicit shape and area');
 const c=M.analyseMappingPolygon(concave);assert.equal(c.area,4);assert.ok(!inside([2,2,1.2],c));e=item(concave);M.regenerateMapping(e);assert.ok(e.samplingPoints.every(p=>inside(p,c)));assert.ok(e.samplingPoints.length<64);pass('Concave quadrilateral samples exclude the inward notch');
 const reverse=[...concave].reverse(),r=M.analyseMappingPolygon(reverse);assert.equal(r.area,c.area);e=item(reverse);M.regenerateMapping(e);assert.ok(e.samplingPoints.every(p=>inside(p,r)));pass('Both clockwise and anticlockwise corner order are supported');
 const tilted=quad.map(([x,y])=>[x,y,1.2+y*.5]);e=item(tilted);M.regenerateMapping(e);assert.ok(e.samplingPoints.every(([x,y,z])=>Math.abs(z-(1.2+y*.5))<1e-9));pass('Samples follow an inclined receiving plane');
 assert.throws(()=>M.analyseMappingPolygon([[0,0,0],[4,3,0],[0,3,0],[3,0,0]]),/cross/);pass('Crossed boundaries with nonzero signed area are rejected');
 assert.throws(()=>M.analyseMappingPolygon([[0,0,0],[4,4,0],[0,4,0],[4,0,0]]),/cross/);pass('Symmetric bow-tie boundaries are rejected');
 assert.throws(()=>M.analyseMappingPolygon([[0,0,0],[4,0,0],[4,0,0],[0,4,0]]),/distinct/);pass('Repeated corners cannot define a receiver');
 assert.throws(()=>M.analyseMappingPolygon([[0,0,0],[1,1,1],[2,2,2]]),/non-zero/);pass('Collinear corners fail instead of creating a zero-area receiver');
 assert.throws(()=>M.analyseMappingPolygon([[0,0,0],[4,0,0],[4,4,0],[0,4,.1]]),/planar/);pass('Out-of-plane fourth vertices are rejected');
 assert.throws(()=>M.analyseMappingPolygon([[0,0,0],[4,0,0],[0,4,NaN]]),/finite/);pass('Missing or nonfinite coordinates do not enter sampling');
 e=item([[0,0,0],[.01,0,0],[0,.01,0]]);e.resolution=5;M.regenerateMapping(e);assert.equal(e.samplingPoints.length,1);assert.ok(inside(e.samplingPoints[0],M.analyseMappingPolygon(e.polygon)));pass('A small polygon gets an interior fallback sample');
 assert.throws(()=>M.regenerateMapping({...item(quad),resolution:0}),/spacing/);assert.throws(()=>M.regenerateMapping({...item(quad),resolution:NaN}),/spacing/);pass('Zero and nonfinite spacing are rejected explicitly');
 assert.throws(()=>M.regenerateMapping({...item([[0,0,0],[100,0,0],[100,100,0],[0,100,0]]),resolution:.1}),/too many/);pass('Oversized sample grids stop before allocation');
 const planeQuad=[[0,0,5],[4,0,13],[3,3,20],[0,2,11]];
 for(let vertex=0;vertex<4;vertex++)for(let axis=0;axis<3;axis++){
  const values=structuredClone(planeQuad),expected=values[vertex][axis];values[vertex][axis]=null;
  const result=M.completePlanarQuad(values);assert.equal(result.automatic.vertex,vertex);assert.equal(result.automatic.axis,axis);assert.ok(Math.abs(result.values[vertex][axis]-expected)<1e-9);assert.equal(values[vertex][axis],null);
 }pass('Any one of the twelve missing coordinates can be solved without mutating entered values');
 const missingY=[[0,null,8],[4,0,13],[3,3,20],[0,2,11]],completedY=M.completePlanarQuad(missingY);assert.ok(Math.abs(completedY.values[0][1]-1)<1e-9);pass('Y of the first vertex can be the last calculated coordinate');
 assert.equal(M.completePlanarQuad([[0,null,1.2],[4,0,1.2],[3,3,1.2],[0,2,1.2]]).automatic,null);pass('An unconstrained coordinate stays available for quiet manual entry');
 assert.equal(M.completePlanarQuad([[0,null,5],[4,0,1.2],[3,3,1.2],[0,2,1.2]]).automatic,null);pass('When no one-coordinate solution exists no value is invented');
 assert.equal(M.completePlanarQuad([[0,1,null],[1,0,0],[2,0,0],[3,0,0]]).automatic,null);pass('Collinear complete corners leave completion manual');
 const collinearBoundary=[[0,1,2],[1,0,0],[2,0,0],[3,0,0]];assert.ok(Math.abs(M.analyseMappingPolygon(collinearBoundary).area-Math.sqrt(5))<1e-9);e=item(collinearBoundary);M.regenerateMapping(e);assert.ok(e.samplingPoints.length>0);pass('Manual completion with three collinear corners remains valid and samples its triangular footprint');
 assert.equal(M.completePlanarQuad([[null,null,1.2],[4,0,1.2],[3,3,1.2],[0,2,1.2]]).automatic,null);pass('Autocomplete waits until exactly eleven values are known');
 const theatre=JSON.parse(await fs.readFile('src/data/laboratori.json','utf8'));for(const area of theatre.mappingSurfaces)M.analyseMappingPolygon(area.polygon);pass('All 66 original EASE receiver boundaries remain valid');
 const physical=theatre.surfaces.map(s=>({id:s.id,kind:'surface',enabled:s.enabled,position:[0,0,0],rotation:[0,0,0],polygon:s.points,geometryRole:s.role==='treatment'?'panel':'boundary'})),before=G.analyseGeometry({entities:physical});
 e=item(concave);M.regenerateMapping(e);const after=G.analyseGeometry({entities:[...physical,e]});assert.equal(after.status,'closed');assert.equal(after.volume,before.volume);assert.equal(after.spaces.length,before.spaces.length);pass('A virtual concave receiver does not affect enclosure or volume');
 await fs.writeFile('qa/mapping-polygon-contracts-results.json',JSON.stringify({passed:checks.length,checks},null,2)+'\n');
}finally{await Promise.all(temporary.map(name=>fs.unlink(name)))}
