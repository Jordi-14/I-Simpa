import assert from'node:assert/strict';import fs from'node:fs/promises';import{build}from'esbuild';globalThis.localStorage={getItem:()=>null,setItem:()=>{},removeItem:()=>{}};
await build({stdin:{contents:`export * from './src/native-surface-presentation';export * from './src/surface-presentation';export * from './src/actor-markers';`,resolveDir:process.cwd()},outfile:'qa/.native-viewport-contracts.mjs',bundle:true,format:'esm',platform:'node',external:['three','react']});const d=await import('./.native-viewport-contracts.mjs'),checks=[];
try{
const points=new Float64Array([0,0,0,1,0,0,0,1,0,0,0,1,20,20,20,21,20,20,20,21,20]),indices=new Uint32Array([0,1,2,0,3,1,4,5,6]),before=[...points],ibefore=[...indices],shape=d.nativeSurfaceGeometry(points,indices,0,2);assert.equal(shape.index,null);assert.equal(shape.getAttribute('position').count,6);assert.deepEqual([...points],before);assert.deepEqual([...indices],ibefore);checks.push('Rendering copies only the selected source triangles and leaves native inputs untouched');
assert.deepEqual(shape.boundingBox.min.toArray(),[0,0,0]);assert.deepEqual(shape.boundingBox.max.toArray(),[1,1,1]);checks.push('Each logical surface has its own bounds for correct depth sorting');
const n=shape.getAttribute('normal');assert.ok(Math.abs(n.getZ(0)-1)<1e-8&&Math.abs(n.getY(3)-1)<1e-8);checks.push('Hard corners retain per-face normals rather than averaging across surfaces');
for(const role of ['roof','floor','wall','treatment'])assert.equal(d.surfacePresentation({role,style:'xray'}).depthWrite,false);assert.equal(d.surfacePresentation({role:'wall',style:'solid'}).depthWrite,true);assert.equal(d.surfacePresentation({role:'wall',style:'wire'}).opacity,.015);checks.push('Reference X-ray, shaded and wireframe depth/opacity policies are shared');
assert.equal(d.nativeMaterialColor('WOOFLR HWD'),'#b7a184');assert.equal(d.nativeMaterialColor('unknown material'),'#b8b6a8');checks.push('Known native materials use the reference display palette; unknown names remain neutral');

const T=await import('three');
for(const [kind,legacy,expected] of [['source','#ff0000',{fill:'#b0824d',label:'#775b3c'}],['receiver','#00ff00',{fill:'#56878b',label:'#3d646a'}]])assert.deepEqual(d.actorMarkerPresentation(kind,legacy),expected);
checks.push('Legacy red/green defaults use the single muted amber/blue-green presentation with darker labels');
for(const kind of ['source','receiver']){const custom=new T.Color('#824b9c'),before=custom.getHexString(),presentation=d.actorMarkerPresentation(kind,custom);assert.equal(presentation.fill,'#824b9c');assert.notEqual(presentation.label,presentation.fill);assert.equal(custom.getHexString(),before)}
checks.push('Explicit custom colour fills and input objects stay unchanged; labels use a quieter ink tone');
assert.deepEqual(d.actorMarkerPresentation('source'),d.actorMarkerPresentation('source','#d59b46'));assert.deepEqual(d.actorMarkerPresentation('receiver'),d.actorMarkerPresentation('receiver','#4f88b9'));
checks.push('Native and reference-view default palettes resolve identically');

for(const kind of ['source','receiver']){const light=d.actorMarkerPresentation(kind),dark=d.actorMarkerPresentation(kind,undefined,true);assert.equal(dark.fill,light.fill);assert.notEqual(dark.label,light.label)}
checks.push('Existing dark views retain legible labels without changing the muted symbol fills');
for(const kind of ['source','receiver'])for(const vector of [[1,0,0],[0,-1,0],[0,0,1],[0,0,-1],[3,4,5]]){
 const marker=d.createActorMarker(kind,'#bc7a2c',vector,'actor');marker.position.set(12,9,1.2);marker.updateMatrixWorld(true);
 const direction=new T.Vector3(0,1,0).applyQuaternion(marker.quaternion),expected=new T.Vector3(...vector).normalize();assert.ok(direction.distanceTo(expected)<1e-10);
 assert.deepEqual(marker.getObjectByName('Exact acoustic position').getWorldPosition(new T.Vector3()).toArray(),[12,9,1.2]);
 marker.traverse(part=>{if(part.isMesh)assert.equal(part.userData.entityId,'actor')});
}
checks.push('Source horn and receiver nose follow axial, vertical and oblique directions without moving the acoustic anchor; all marker meshes pick the same actor');
const actor=d.createActorMarker('source','#bc7a2c',[0,1,0],'source'),anchor=actor.getObjectByName('Exact acoustic position'),shell=actor.getObjectByName('Translucent source sphere');
assert.equal(anchor.material.opacity,1);assert.equal(shell.material.opacity,.5);assert.equal(shell.material.side,T.FrontSide);assert.equal(shell.material.depthWrite,false);assert.ok(anchor.renderOrder>shell.renderOrder);
const original=anchor.material.color.getHex();d.setActorMarkerState(actor,true,false);assert.equal(anchor.material.color.getHex(),original);assert.equal(actor.getObjectByName('Selected acoustic position').visible,true);assert.equal(actor.getObjectByName('Aiming reference').visible,true);d.setActorMarkerState(actor,false,false);assert.equal(actor.getObjectByName('Aiming reference').visible,false);
checks.push('Exact position stays solid above the translucent single-sided shell; selection uses a separate ring and reveals aiming without replacing the object colour');
for(const camera of [new T.PerspectiveCamera(42,1.6,.02,1000),new T.OrthographicCamera(-8,8,5,-5,.02,1000)])for(const distance of [20,200])for(const zoom of [1,3])for(const height of [360,900]){
 camera.position.set(0,0,distance);camera.zoom=zoom;camera.updateProjectionMatrix();camera.updateMatrixWorld(true);actor.position.set(0,0,0);d.updateActorMarker(actor,camera,height);
 const left=new T.Vector3(-.5,0,0).applyMatrix4(actor.matrixWorld).project(camera),right=new T.Vector3(.5,0,0).applyMatrix4(actor.matrixWorld).project(camera);assert.ok(Math.abs((right.x-left.x)*height*1.6/2-14)<1e-8);
}
checks.push('Marker screen size is stable across perspective depth, orthographic zoom and viewport resolution');
const parent=new T.Group();parent.rotation.set(.7,.2,.9);parent.add(actor);parent.updateMatrixWorld(true);const camera=new T.PerspectiveCamera(40,1.6,.1,100);camera.position.set(4,3,20);camera.lookAt(0,0,0);camera.updateMatrixWorld(true);d.updateActorMarker(actor,camera,600);
const ring=actor.getObjectByName('Selected acoustic position'),normal=new T.Vector3(0,0,1).applyQuaternion(ring.getWorldQuaternion(new T.Quaternion())),cameraNormal=new T.Vector3(0,0,1).applyQuaternion(camera.quaternion);assert.ok(normal.distanceTo(cameraNormal)<1e-10);
checks.push('Selection ring faces the camera independently of actor orientation and parent rotation');
for(const vector of [null,[0,0,0],[NaN,0,1]]){assert.equal(d.actorOrientation(vector),null);const missing=d.createActorMarker('source','#bc7a2c',vector,'unknown');assert.equal(missing.userData.directionAvailable,false);assert.equal(missing.getObjectByName('Forward horn opening'),undefined)}
checks.push('Missing or zero aiming vectors never acquire an invented horn direction');
const guideActor=d.createActorMarker('source','#bc7a2c',[0,1,0],'guide',false,false);guideActor.updateMatrixWorld(true);const ray=new T.Raycaster(new T.Vector3(0,4.2,5),new T.Vector3(0,0,-1));assert.equal(ray.intersectObject(guideActor,true).length,0);d.setActorMarkerState(guideActor,true,true);assert.equal(ray.intersectObject(guideActor,true).length,0);checks.push('Hidden and extended aiming guides cannot create ghost selection targets');

assert.throws(()=>d.nativeSurfaceGeometry(points,indices,2,2));checks.push('Invalid native surface spans reject instead of drawing invented geometry');shape.dispose();await fs.writeFile('qa/native-viewport-contracts-results.json',JSON.stringify({passed:checks.length,checks},null,2)+'\n');console.log(JSON.stringify({passed:checks.length,checks}));
}finally{await fs.unlink('qa/.native-viewport-contracts.mjs')}
