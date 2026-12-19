import * as THREE from 'three';

export type ActorMarkerKind = 'source' | 'receiver';
const forwardAxis = new THREE.Vector3(0, 1, 0);

export const actorMarkerPalette = {
  source: { fill: '#b0824d', label: '#775b3c' },
  receiver: { fill: '#56878b', label: '#3d646a' },
} as const;

/** Refine legacy display defaults without rewriting a project's colour values. */
export function actorMarkerPresentation(kind: ActorMarkerKind, stored?: THREE.ColorRepresentation, dark = false): { fill: string; label: string } {
  const palette={...actorMarkerPalette[kind],...(dark?{label:kind==='source'?'#d4b28b':'#98c2c6'}:{})};
  if(stored===undefined)return {...palette};
  const colour=new THREE.Color(stored),hex='#'+colour.getHexString();
  const defaults=kind==='source'?['#ff0000','#bc7a2c','#d59b46',palette.fill]:['#00ff00','#288a72','#4f88b9',palette.fill];
  if(defaults.includes(hex))return {...palette};
  return {fill:hex,label:'#'+colour.clone().lerp(new THREE.Color(dark?'#e5edf2':'#20384e'),.5).getHexString()};
}

/** Display symbols only. Their fixed horn shape is not acoustic coverage. */
export function actorOrientation(direction: readonly number[] | null): THREE.Quaternion | null {
  if (!direction || direction.length !== 3 || !direction.every(Number.isFinite)) return null;
  const forward = new THREE.Vector3(...direction as [number, number, number]);
  if (forward.lengthSq() < 1e-16) return null;
  forward.normalize();
  const up = Math.abs(forward.z) > .999 ? new THREE.Vector3(0, 1, 0) : new THREE.Vector3(0, 0, 1);
  const right = forward.clone().cross(up).normalize();
  return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(right, forward, right.clone().cross(forward)));
}

export function markerWorldUnitsPerPixel(camera: THREE.Camera, position: THREE.Vector3, height: number): number {
  const projection = camera.projectionMatrix.elements;
  const depth = camera instanceof THREE.OrthographicCamera ? 1 : Math.max(.001, -position.clone().applyMatrix4(camera.matrixWorldInverse).z);
  return 2 * depth / (Math.abs(projection[5]) * Math.max(1, height));
}

export function createActorMarker(kind: ActorMarkerKind, colour: THREE.ColorRepresentation, direction: readonly number[] | null, id: string, selected = false, aim = false): THREE.Group {
  const marker = new THREE.Group();
  marker.name = kind === 'source' ? 'Source position and horn' : 'Receiver position and head';
  marker.userData = { actorMarker: true, entityId: id, id };
  const orientation = actorOrientation(direction);
  if (orientation) marker.quaternion.copy(orientation);
  marker.userData.directionAvailable = !!orientation;
  const shell = new THREE.MeshBasicMaterial({ color: colour, transparent: true, opacity: .5, side: THREE.FrontSide, depthTest: false, depthWrite: false });
  const mesh = (geometry: THREE.BufferGeometry, name: string, material: THREE.Material = shell) => {
    const object = new THREE.Mesh(geometry, material);
    object.name = name;
    object.userData = { entityId: id, id, pick: true, actorPart: true };
    material.userData.actorOpacity = material.opacity;
    object.renderOrder = 30;
    object.frustumCulled = false;
    marker.add(object);
    return object;
  };
  const body = mesh(new THREE.SphereGeometry(.5, 24, 16), kind === 'source' ? 'Translucent source sphere' : 'Translucent receiver ovoid');
  if (kind === 'receiver') body.scale.set(.9, .76, 1.3);
  if (orientation && kind === 'source') {
    const horn = mesh(new THREE.CylinderGeometry(.6, .16, .95, 24, 1, true), 'Forward horn opening');
    horn.position.y = .79;
    const rim = mesh(new THREE.TorusGeometry(.6, .025, 6, 32), 'Horn rim', shell.clone());
    (rim.material as THREE.MeshBasicMaterial).opacity = .65;
    rim.material.userData.actorOpacity = .65;
    rim.rotation.x = Math.PI / 2;
    rim.position.y = 1.265;
  } else if (orientation) {
    const nose = mesh(new THREE.ConeGeometry(.15, .43, 12), 'Forward receiver nose');
    nose.position.y = .54;
  }
  // Opacity one in the transparent queue keeps the solid dot above its shell.
  const anchor = mesh(new THREE.SphereGeometry(.15, 16, 12), 'Exact acoustic position', new THREE.MeshBasicMaterial({ color: colour, transparent: true, opacity: 1, depthTest: false, depthWrite: false }));
  anchor.renderOrder = 33;
  const ring = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(Array.from({ length: 48 }, (_, i) => new THREE.Vector3(Math.cos(i * Math.PI / 24) * .28, Math.sin(i * Math.PI / 24) * .28, 0))), new THREE.LineBasicMaterial({ color: '#237bd0', transparent: true, opacity: 1, depthTest: false, depthWrite: false }));
  ring.name = 'Selected acoustic position';
  ring.userData.actorSelection = true;
  ring.renderOrder = 34;
  ring.frustumCulled = false;
  marker.add(ring);
  if (orientation) {
    const guide = new THREE.ArrowHelper(forwardAxis, new THREE.Vector3(0, 1.35, 0), 3.2, 0x597c9b, .35, .18);
    guide.name = 'Aiming reference';
    guide.userData.actorAim = true;
    guide.traverse(part => {
      // Guides explain orientation; their invisible/extended area is not a hit target.
      part.raycast = () => {};
      const material = (part as THREE.Mesh).material;
      if (material && !Array.isArray(material)) {
        material.depthTest = false; material.depthWrite = false; material.userData.actorOpacity=material.opacity;
        if((part as THREE.Mesh).isMesh)part.userData={id,entityId:id,pick:true,actorPart:true};
      }
      part.renderOrder = 31;
    });
    marker.add(guide);
  }
  setActorMarkerState(marker, selected, aim);
  return marker;
}

export function setActorMarkerState(marker: THREE.Object3D, selected: boolean, aim: boolean, enabled = true): void {
  for (const child of marker.children) {
    if (child.userData.actorSelection) child.visible = selected;
    if (child.userData.actorAim) child.visible = selected || aim;
  }
  marker.traverse(part=>{
    const material=(part as THREE.Mesh).material;
    if(part.userData.actorPart && material && !Array.isArray(material))material.opacity=material.userData.actorOpacity*(enabled?1:.2);
  });
}

/** Size in CSS pixels, in perspective and orthographic views and detached windows. */
export function updateActorMarker(marker: THREE.Object3D, camera: THREE.Camera, height: number): void {
  const position = marker.getWorldPosition(new THREE.Vector3());
  marker.scale.setScalar(markerWorldUnitsPerPixel(camera, position, height) * 14);
  marker.updateMatrixWorld(true);
  const inverse = marker.getWorldQuaternion(new THREE.Quaternion()).invert();
  for (const child of marker.children) if (child.userData.actorSelection) {
    child.quaternion.copy(inverse).multiply(camera.getWorldQuaternion(new THREE.Quaternion()));
    child.updateMatrixWorld(true);
  }
}
