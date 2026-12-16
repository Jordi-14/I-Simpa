import * as THREE from 'three';
import {MATERIALS,type Entity} from './domain';
import {groupDisplayColor} from './colors';
/** Render one logical surface independently, so transparency is depth-sorted by surface. */
export function nativeSurfaceGeometry(points:Float64Array,indices:Uint32Array,firstTriangle:number,triangleCount:number){
 if(firstTriangle<0||triangleCount<0||(firstTriangle+triangleCount)*3>indices.length)throw Error('Invalid native surface span');
 const positions=new Float32Array(triangleCount*9);
 for(let t=0;t<triangleCount*3;t++){
  const vertex=indices[firstTriangle*3+t];if(vertex>=points.length/3)throw Error('Invalid native surface vertex');
  for(let a=0;a<3;a++)positions[t*3+a]=points[vertex*3+a];
 }
 const geometry=new THREE.BufferGeometry();geometry.setAttribute('position',new THREE.BufferAttribute(positions,3));geometry.computeVertexNormals();geometry.computeBoundingBox();geometry.computeBoundingSphere();return geometry;
}
export function nativeMaterialColor(name:string){return MATERIALS.find(m=>m.name.trim().toLowerCase()===name.trim().toLowerCase())?.color||'#b8b6a8'}
export function nativeGroupColor(name:string){return groupDisplayColor(name)}
export function nativeSurfaceHint(name:string,materialName:string,geometry:THREE.BufferGeometry,modelBox:THREE.Box3):Entity['role']{
 // A display-only opacity hint where native logical faces have no CAD role metadata.
 const label=(name+' '+materialName).toLowerCase();if(/reflector/.test(label))return 'treatment';if(/glaz|glass/.test(label))return 'glazing';if(/ceiling|roof/.test(name.toLowerCase()))return 'roof';
 const normals=geometry.getAttribute('normal');let horizontal=0;for(let i=0;i<normals.count;i++)horizontal+=Math.abs(normals.getZ(i));
 if(normals.count&&horizontal/normals.count>.65){const z=geometry.boundingBox!.getCenter(new THREE.Vector3()).z,height=modelBox.max.z-modelBox.min.z;return z>modelBox.min.z+height*.8?'roof':'floor'}
 return 'wall';
}
