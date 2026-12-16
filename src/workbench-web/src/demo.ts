import easeBindings from './data/ease-material-bindings.json';
import type { Entity, Project, Vec3 } from './domain';
import { THIRD_OCTAVE_BANDS } from './bands';
import { polygonArea } from './geometry';
import model from './data/laboratori.json';

// Embedded extraction of the current EASE DXF, not a general CAD importer.
// Coordinates remain in the original CAD frame, including negative X values.
export function createDemoProject(): Project {
    const entities: Entity[] = model.surfaces.map(face => {
        const points = face.points as Vec3[];
        const center = points.reduce((sum, p) => sum.map((v, i) => v + p[i]) as Vec3, [0, 0, 0] as Vec3).map(v => v / points.length) as Vec3;
        const normal = [0, 0, 0];
        points.forEach((p, i) => { const q = points[(i + 1) % points.length]; normal[0] += (p[1] - q[1]) * (p[2] + q[2]); normal[1] += (p[2] - q[2]) * (p[0] + q[0]); normal[2] += (p[0] - q[0]) * (p[1] + q[1]); });
        return { id: face.id, name: face.name, kind: 'surface', position: center, rotation: [0, 0, 0], visible: face.visible, enabled: face.enabled, locked: false, layer: face.layer, material: face.role==='treatment'&&face.material==='wood'?'ease-reflector':face.material, role: face.role, geometryProtected: true, geometryRole: face.role === 'treatment' ? 'panel' : 'boundary', cadColorIndex: (face as typeof face & { cadColorIndex?: number }).cadColorIndex, polygon: points.map(p => p.map((v, i) => v - center[i]) as Vec3), area: Math.hypot(...normal) / 2 };
    });
    for(const e of entities){const binding=(easeBindings.bindings as Record<string,{front:string;rear:string;easeFaces:string[]}>)[e.id];if(binding){e.material=binding.front;e.rearMaterial=binding.rear;e.easeFaces=[...binding.easeFaces];}}
    entities.push({ id: 'demo-source', name: 'Demo source', kind: 'source', position: [0, 1, 2.5], rotation: [-1, 0, 0], power: 90, visible: true, enabled: true, locked: false, layer: 'Sound system / Demo source' });
    model.listeners.forEach(listener => entities.push({ ...listener, kind: 'receiver', position: listener.position as Vec3, rotation: [0, 0, 0], visible: true, enabled: true, locked: false }));
    model.mappingSurfaces.forEach(area => { const center=area.polygon.reduce((sum,p)=>sum.map((v,i)=>v+p[i]) as Vec3,[0,0,0] as Vec3).map(v=>v/area.polygon.length) as Vec3; entities.push({id:area.id,name:area.name,kind:'mapping',position:center,rotation:[0,0,0],visible:false,enabled:true,locked:false,layer:'Mapping surfaces / '+area.group,polygon:area.polygon.map(p=>p.map((v,i)=>v-center[i]) as Vec3),samplingPoints:area.samples.map(p=>p.map((v,i)=>v-center[i]) as Vec3),area:polygonArea(area.polygon as Vec3[]),resolution:area.resolution,receiverHeight:area.receiverHeight,floorReference:area.floorReference,samplingGrid:'xy',samplingSource:'Original EASE area · exported 0.5 m XY sampling'}); });
    return { schema: 2, receiverModelVersion: 2, name: 'Example Theatre', scenario: 'Baseline', origin: model.origin as Vec3, dimensions: model.dimensions as Vec3, entities,
        sets: [{ id: 'ceiling-treatment', name: 'Roof treatment surfaces', ids: entities.filter(e => e.role === 'roof').map(e => e.id) }, { id: 'audience', name: 'Seven listener positions', ids: model.listeners.map(r => r.id) }],
        settings: { method: 'SPPS', particles: 100000, duration: 2, bands: [...THIRD_OCTAVE_BANDS], temperature: 25, humidity: 60, pressure:101300 } };
}
