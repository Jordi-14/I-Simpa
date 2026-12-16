import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import ts from 'typescript';

const file='qa/.section-contracts.mjs',checks=[];
const code=ts.transpileModule(await fs.readFile('src/section.ts','utf8'),{compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022}}).outputText;
await fs.writeFile(file,code);
const pass=name=>{checks.push(name);console.log('PASS '+name)};
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-9,`${a} differs from ${b}`);
const area=polygon=>{
 const vector=[0,0,0];
 polygon.forEach((p,i)=>{const q=polygon[(i+1)%polygon.length];vector[0]+=p[1]*q[2]-p[2]*q[1];vector[1]+=p[2]*q[0]-p[0]*q[2];vector[2]+=p[0]*q[1]-p[1]*q[0]});
 return Math.hypot(...vector)/2;
};
try{
 const {defaultSection,sectionRange,sectionContains,clipSectionPolygon,sectionNormal,sectionCoordinate,sectionLabel,sectionEquation,isDiagonalSection,sectionInitialPosition}=await import('./.section-contracts.mjs?'+Date.now());
 const project={origin:[-20,10,-8],dimensions:[10,6,4]},state=defaultSection(project);
 assert.deepEqual(state,{enabled:false,axis:'z',position:-6,keep:'below',showPlane:false});assert.deepEqual(sectionRange(project,'x'),{min:-20,max:-10});assert.deepEqual(sectionRange(project,'y'),{min:10,max:16});pass('Translated and negative CAD coordinates retain their real ranges and midpoint');
 assert.deepEqual(sectionRange({dimensions:[12,8,4]},'z'),{min:0,max:4});assert.equal(defaultSection({dimensions:[12,8,4]}).position,2);pass('Projects without an explicit origin use world zero');
 const section={...state,enabled:true,axis:'x',position:2},triangle=[[0,0,1],[4,0,1],[0,4,1]],original=structuredClone(triangle);
 assert.ok(sectionContains([2,100,-12],section)&&sectionContains([1.999,0,0],section));assert.ok(!sectionContains([2.001,0,0],section));assert.ok(sectionContains([2+5e-8,0,0],section));assert.ok(!sectionContains([2+5e-8,0,0],section,0));pass('The kept side includes the exact boundary with explicit hit-test tolerance');
 assert.ok(sectionContains([2,0,0],{...section,keep:'above'}));assert.ok(sectionContains([3,0,0],{...section,keep:'above'}));assert.ok(!sectionContains([1,0,0],{...section,keep:'above'}));pass('Flipping the section reverses the visible half-space and retains the boundary');
 const below=clipSectionPolygon(triangle,section);assert.equal(below.length,4);near(area(below),6);assert.ok(below.some(p=>p[0]===2&&p[1]===0)&&below.some(p=>p[0]===2&&p[1]===2));assert.ok(below.every(p=>sectionContains(p,section,0)));pass('A cut triangle produces the analytical four-corner remainder and exact intersections');
 const above=clipSectionPolygon(triangle,{...section,keep:'above'});assert.equal(above.length,3);near(area(above),2);near(area(above)+area(below),area(triangle));pass('Opposite halves preserve the complete original area without overlap');
 assert.deepEqual(triangle,original);assert.equal(section.position,2);const disabled=clipSectionPolygon(triangle,{...section,enabled:false});assert.deepEqual(disabled,triangle);assert.notEqual(disabled,triangle);assert.notEqual(disabled[0],triangle[0]);assert.ok(sectionContains([1e6,-1e6,1e6],{...section,enabled:false}));pass('Sectioning and restoring the view never mutate source geometry or state');
 assert.deepEqual(clipSectionPolygon(triangle,{...section,position:-1}),[]);assert.deepEqual(clipSectionPolygon(triangle,{...section,position:5}),triangle);pass('Fully clipped triangles vanish while fully retained triangles stay exact');
 const onPlane=[[2,0,0],[2,3,0],[2,0,4]];assert.deepEqual(clipSectionPolygon(onPlane,section),onPlane);assert.deepEqual(clipSectionPolygon(onPlane,{...section,keep:'above'}),onPlane);pass('Coplanar faces remain intact on either kept side');
 const touching=[[2,0,0],[3,0,0],[3,2,0]],edgeTouching=[[2,0,0],[3,0,0],[2,2,0]];assert.deepEqual(clipSectionPolygon(touching,section),[]);assert.deepEqual(clipSectionPolygon(edgeTouching,section),[]);pass('Point-only and edge-only intersections do not become selectable polygon faces');
 const inclined=[[0,0,0],[4,0,4],[0,4,4]],zSection={...section,axis:'z',position:2};const kept=clipSectionPolygon(inclined,zSection);near(area(kept),area(inclined)/4);assert.ok(kept.some(p=>p[0]===2&&p[1]===0&&p[2]===2)&&kept.some(p=>p[0]===0&&p[1]===2&&p[2]===2));pass('Inclined triangle clipping interpolates all world coordinates, not only height');
 const shifted=triangle.map(p=>[p[0]-12,p[1]+30,p[2]-5]),shiftedKept=clipSectionPolygon(shifted,{...section,position:-10});near(area(shiftedKept),6);assert.deepEqual(shiftedKept,below.map(p=>[p[0]-12,p[1]+30,p[2]-5]));pass('Clipped geometry is invariant under a matching translated section plane');
 const reversed=clipSectionPolygon([...triangle].reverse(),section);near(area(reversed),6);const signed=points=>points.reduce((sum,p,i)=>sum+p[0]*points[(i+1)%points.length][1]-p[1]*points[(i+1)%points.length][0],0);assert.ok(signed(below)>0&&signed(reversed)<0);pass('Reversed source winding remains reversed after clipping');
 const yKept=clipSectionPolygon(triangle,{...section,axis:'y'});near(area(yKept),6);assert.ok(yKept.every(p=>p[1]<=2));pass('X, Y and Z sections share the same half-space semantics');
 const axes=[['xy',0,1,'X = Y',[-36,-20]],['xz',0,2,'X = Z',[-16,-2]],['yz',1,2,'Y = Z',[14,24]]];
 for(const [axis,a,b,label,translatedRange] of axes){
  const normal=sectionNormal(axis),diagonal={...section,axis,position:0};
  near(Math.hypot(...normal),1);near(sectionCoordinate(normal,axis),1);near(sectionCoordinate([2,2,2],axis),0);assert.equal(sectionLabel(axis),label);assert.ok(isDiagonalSection(axis));
  const copy=sectionNormal(axis);copy[0]=99;assert.notDeepEqual(sectionNormal(axis),copy);pass(label+' uses a unit normal and true perpendicular-metre coordinates');
  const range=sectionRange(project,axis);near(range.min,translatedRange[0]/Math.SQRT2);near(range.max,translatedRange[1]/Math.SQRT2);
  assert.equal(sectionInitialPosition({origin:[0,0,0],dimensions:[8,6,4]},axis),0);near(sectionInitialPosition(project,axis),(range.min+range.max)/2);
  const touchingOrigin=[0,0,0],touchingDimensions=[1,1,1];touchingOrigin[a]=4;touchingDimensions[a]=2;touchingDimensions[b]=4;near(sectionRange({origin:touchingOrigin,dimensions:touchingDimensions},axis).min,0);near(sectionInitialPosition({origin:touchingOrigin,dimensions:touchingDimensions},axis),3/Math.SQRT2);
  const oppositeTouch=[0,0,0];oppositeTouch[b]=2;near(sectionRange({origin:oppositeTouch,dimensions:touchingDimensions},axis).max,0);near(sectionInitialPosition({origin:oppositeTouch,dimensions:touchingDimensions},axis),-3/Math.SQRT2);
  pass(label+' projects translated bounds and avoids an initial cut that only touches an edge');
  const point=(first,second,third=0)=>{const p=[0,0,0];p[a]=first;p[b]=second;p[[0,1,2].find(i=>i!==a&&i!==b)]=third;return p};
  const square=[point(0,0),point(4,0),point(4,4),point(0,4)],squareBefore=structuredClone(square);
  const half=clipSectionPolygon(square,diagonal),other=clipSectionPolygon(square,{...diagonal,keep:'above'});near(area(half),8);near(area(other),8);assert.ok(half.every(p=>sectionContains(p,diagonal)));assert.ok(other.every(p=>sectionContains(p,{...diagonal,keep:'above'})));pass(label+' divides an analytical square into equal complementary triangles');
  const offset={...diagonal,position:1},offsetPolygon=clipSectionPolygon(square,offset),offsetOpposite=clipSectionPolygon(square,{...offset,keep:'above'});
  near(area(offsetPolygon),16-(4-Math.SQRT2)**2/2);near(area(offsetPolygon)+area(offsetOpposite),16);
  const intersections=offsetPolygon.filter(p=>Math.abs(sectionCoordinate(p,axis)-1)<1e-9);assert.equal(intersections.length,2);assert.ok(intersections.some(p=>Math.abs(p[a]-Math.SQRT2)<1e-9&&Math.abs(p[b])<1e-9));
  assert.ok(offsetPolygon.every(p=>sectionContains(p,offset)));assert.deepEqual(square,squareBefore);pass(label+' offsets by one perpendicular metre with planar, area-conserving intersections');
  const translation=[-12,30,-5],translated=square.map(p=>p.map((n,i)=>n+translation[i])),shift=(translation[a]-translation[b])/Math.SQRT2;
  const shiftedPolygon=clipSectionPolygon(translated,{...offset,position:1+shift});near(area(shiftedPolygon),area(offsetPolygon));
  shiftedPolygon.forEach((p,i)=>p.forEach((n,j)=>near(n,offsetPolygon[i][j]+translation[j])));pass(label+' clipping is translation invariant at negative world coordinates');
  const coplanar=[point(0,0,0),point(3,3,0),point(0,0,4)];assert.deepEqual(clipSectionPolygon(coplanar,diagonal),coplanar);assert.deepEqual(clipSectionPolygon(coplanar,{...diagonal,keep:'above'}),coplanar);
  const positive=normal.map(n=>n*1e-5);assert.ok(!sectionContains(positive,diagonal)&&sectionContains(positive,{...diagonal,keep:'above'}));assert.ok(sectionContains(normal.map(n=>n*5e-8),diagonal));pass(label+' keeps coplanar faces and applies hit tolerance in perpendicular metres');
  const [first,second]=label.split(' = ');assert.equal(sectionEquation(diagonal),first+' ≤ '+second);assert.equal(sectionEquation({...diagonal,keep:'above'}),first+' ≥ '+second);assert.equal(sectionEquation({...offset,position:1.25}),'('+first+' − '+second+')/√2 ≤ 1.25 m');pass(label+' equations distinguish literal equality from normalized offsets');
 }
 const negativeAxes=[['xny',0,1,'X = −Y',[-10,6]],['xnz',0,2,'X = −Z',[-28,-14]],['ynz',1,2,'Y = −Z',[2,12]]];
 for(const [axis,a,b,label,translatedRange]of negativeAxes){
  const normal=sectionNormal(axis),negative={...section,axis,position:0},point=(first,second,third=0)=>{const p=[0,0,0];p[a]=first;p[b]=second;p[[0,1,2].find(i=>i!==a&&i!==b)]=third;return p};
  near(Math.hypot(...normal),1);near(sectionCoordinate(normal,axis),1);near(sectionCoordinate(point(3,-3),axis),0);assert.equal(sectionLabel(axis),label);assert.ok(isDiagonalSection(axis));assert.ok(normal[a]>0&&normal[b]>0);pass(label+' uses the complementary unit normal and sum coordinate');
  const range=sectionRange(project,axis);near(range.min,translatedRange[0]/Math.SQRT2);near(range.max,translatedRange[1]/Math.SQRT2);
  near(sectionInitialPosition(project,axis),range.min<0&&range.max>0?0:(range.min+range.max)/2);
  assert.equal(sectionInitialPosition({origin:[-2,-2,-2],dimensions:[4,4,4]},axis),0);
  const dims=[1,1,1];dims[a]=2;dims[b]=4;const belowOrigin=[0,0,0];belowOrigin[a]=-2;belowOrigin[b]=-4;
  near(sectionRange({origin:[0,0,0],dimensions:dims},axis).min,0);near(sectionInitialPosition({origin:[0,0,0],dimensions:dims},axis),3/Math.SQRT2);
  near(sectionRange({origin:belowOrigin,dimensions:dims},axis).max,0);near(sectionInitialPosition({origin:belowOrigin,dimensions:dims},axis),-3/Math.SQRT2);pass(label+' ranges retain negative origins and choose an interior initial section');
  const square=[point(-2,-2),point(2,-2),point(2,2),point(-2,2)],beforeSquare=structuredClone(square),half=clipSectionPolygon(square,negative),other=clipSectionPolygon(square,{...negative,keep:'above'});
  near(area(half),8);near(area(other),8);near(area(half)+area(other),16);assert.ok(half.every(p=>sectionContains(p,negative)));assert.ok(other.every(p=>sectionContains(p,{...negative,keep:'above'})));pass(label+' and Flip divide a centred square into complementary halves');
  const offset={...negative,position:1},part=clipSectionPolygon(square,offset),opposite=clipSectionPolygon(square,{...offset,keep:'above'}),edges=part.filter(p=>Math.abs(sectionCoordinate(p,axis)-1)<1e-9);
  near(area(part),16-(4-Math.SQRT2)**2/2);near(area(part)+area(opposite),16);assert.equal(edges.length,2);assert.ok(edges.every(p=>Math.abs(p[a]+p[b]-Math.SQRT2)<1e-9));assert.deepEqual(square,beforeSquare);pass(label+' offset is a true perpendicular metre with unchanged source vertices');
  const translation=[-12,30,-5],translated=square.map(p=>p.map((v,i)=>v+translation[i])),shift=(translation[a]+translation[b])/Math.SQRT2,shifted=clipSectionPolygon(translated,{...offset,position:1+shift});
  near(area(shifted),area(part));shifted.forEach((p,i)=>p.forEach((v,j)=>near(v,part[i][j]+translation[j])));pass(label+' clipping remains translation invariant across world origins');
  const orientation=poly=>poly.reduce((sum,p,i)=>sum+p[a]*poly[(i+1)%poly.length][b]-p[b]*poly[(i+1)%poly.length][a],0),reversed=clipSectionPolygon([...square].reverse(),offset);
  near(area(reversed),area(part));assert.ok(orientation(part)>0&&orientation(reversed)<0);pass(label+' retains winding for both polygon orientations');
  const coplanar=[point(0,0,0),point(3,-3,0),point(0,0,4)];assert.deepEqual(clipSectionPolygon(coplanar,negative),coplanar);assert.deepEqual(clipSectionPolygon(coplanar,{...negative,keep:'above'}),coplanar);
  assert.ok(!sectionContains(normal.map(v=>v*1e-5),negative)&&sectionContains(normal.map(v=>v*1e-5),{...negative,keep:'above'}));assert.ok(sectionContains(normal.map(v=>v*5e-8),negative));pass(label+' retains coplanar faces and metre-based boundary tolerance');
  const first=['X','Y','Z'][a],second=['X','Y','Z'][b];assert.equal(sectionEquation(negative),first+' ≤ −'+second);assert.equal(sectionEquation({...negative,keep:'above'}),first+' ≥ −'+second);assert.equal(sectionEquation({...offset,position:-1.25}),'('+first+' + '+second+')/√2 ≤ -1.25 m');pass(label+' equations distinguish the equality from signed sum offsets');
 }
 assert.ok(!isDiagonalSection('x'));assert.equal(sectionEquation(section),'X ≤ 2 m');assert.equal(sectionInitialPosition(project,'x'),-15);pass('Axis-aligned labels, equations and midpoint defaults remain compatible');
 assert.equal(sectionRange({origin:[0,1e-13,2e-13],dimensions:[12,8,4]},'ynz').min,0);assert.ok(sectionInitialPosition({origin:[0,1e-13,2e-13],dimensions:[12,8,4]},'ynz')>0);pass('Imported near-zero coordinate noise keeps exact equality reachable and preserves a useful initial cut');
 await fs.writeFile('qa/section-contracts-results.json',JSON.stringify({passed:checks.length,checks,scope:'Analytical display-section math only; no room/topology or acoustic changes'},null,2)+'\n');
}finally{await fs.unlink(file)}
