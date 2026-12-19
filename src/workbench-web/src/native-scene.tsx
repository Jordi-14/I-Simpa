import {createActorMarker,markerWorldUnitsPerPixel,actorMarkerPresentation} from './actor-markers';
import {desktop} from './desktop-bridge';
import {nativePickOrder,type NativePickHit} from './native-picking';
import { t } from './native-i18n';
import { polygonInFrame, type Rect2, type Point2 } from './native-frame-selection';
import { mappingTriangles } from './mapping';
import type { Entity as ModelEntity } from './domain';
import type { Vec3 } from './domain';
import { nativeSurfaceGeometry, nativeMaterialColor, nativeGroupColor, nativeSurfaceHint } from './native-surface-presentation';
import { surfacePresentation } from './surface-presentation';
import type { Entity as ViewEntity } from './domain';
import { SectionControls } from './section-controls';
import { defaultSection, sectionNormal, sectionContains, clipSectionPolygon, type SectionState } from './section';
import { Button } from './components';
import React, { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { SceneEngine } from './scene';
import { NavigationCube } from './navigation-cube';
import { blankProject } from './project-primitives';
import { selectionIntent } from './selection-gestures';
import type { NativeClient, ProjectSnapshot } from './native-client';
import type { SelectionIntent } from './selection-gestures';
export interface NativeDisplayOptions {
    style: 'xray' | 'solid' | 'wire';
    colorBy: 'material' | 'group' | 'original';
    labelScale?:number;
    labelFont?:'system-ui'|'serif'|'monospace';
    grid: boolean;
    tool: 'select' | 'pan' | 'orbit' | 'zoom';
    filter: string;
    chooseBehind: boolean;
    hiddenIds: string[];
    showNormals?: boolean;
    showAim?: boolean;
    faceSide?: 'both' | 'front' | 'back' | 'none';
    lines?: 'contour' | 'all' | 'none';
    gridXZ?: boolean;
    gridYZ?: boolean;
    snap?: boolean;
}
const noDiagnosticEdges: [
    number,
    number,
    number
][][] = [];
const defaultDisplay: NativeDisplayOptions = { style: 'xray', colorBy: 'material', grid: true, tool: 'select', filter: 'all', chooseBehind: false, hiddenIds: [] };
export function NativeScene({ client, project, onPick, overlay, onReady, onContext, display = defaultDisplay, placement, onSamplePick, onMeasure, onFrame, onFitReady, selectedSample = -1, diagnosticEdges = noDiagnosticEdges }: {
    onContext?: (x: number, y: number, ids: string[]) => void;
    onSamplePick?: (index: number) => void;
    onMeasure?: (point: [
        number,
        number,
        number
    ]) => void;
    onFrame?: (ids: string[], intent: SelectionIntent) => void;
    onFitReady?: (fit: (ids: string[]) => void) => void;
    selectedSample?: number;
    placement?: {
        z: number;
        onPick: (point: [
            number,
            number,
            number
        ]) => void;
    };
    diagnosticEdges?: [
        number,
        number,
        number
    ][][];
    display?: NativeDisplayOptions;
    client: NativeClient;
    project: ProjectSnapshot;
    onPick: (id: string, mode: SelectionIntent) => void;
    overlay?: {
        positions: number[];
        triangles: number[];
        colours: number[];
        samples?: {datasetId:string;cellIndex:number}[];
    };
    onReady?: (engine: SceneEngine) => void;
}) {
    const host = useRef<HTMLDivElement>(null), [engine, setEngine] = useState<SceneEngine | null>(null), [error, setError] = useState(''), [ready, setReady] = useState(0), pick = useRef(onPick), mesh = useRef<THREE.Mesh | null>(null), markers = useRef<THREE.Group | null>(null), down = useRef<{
        x: number;
        y: number;
        drag: boolean;
        button: number;
    } | null>(null);
    const nativeGroupRef = useRef<THREE.Group | null>(null), surfaceMeshes = useRef(new Map<string, THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>>()), surfaceRoles = useRef(new Map<string, ViewEntity['role']>());
    const overlayRef = useRef<THREE.Mesh | null>(null);
    const scaffoldRef = useRef<ReturnType<typeof blankProject> | null>(null), [hitChoices, setHitChoices] = useState<string[]>([]), [section, setSection] = useState<SectionState | null>(null), [sectionOpen, setSectionOpen] = useState(false);
    pick.current = onPick;
    useEffect(() => {
        if (!engine)
            return;
        onFitReady?.(ids => {
            const box = new THREE.Box3();
            for (const id of ids) {
                const obj = surfaceMeshes.current.get(id);
                if (obj)
                    box.expandByObject(obj);
                const e = project.entities.find(e => e.ref.entityId === id);
                if (e && ['source', 'point_receiver'].includes(e.ref.kind)) {
                    const p = ['x', 'y', 'z'].map(a => Number(e.properties.find(p => p.spec.key === 'position.' + a)?.value));
                    if (p.every(Number.isFinite))
                        box.expandByPoint(new THREE.Vector3(...p as [
                            number,
                            number,
                            number
                        ]));
                }
            }
            if (!box.isEmpty())
                engine.fitBounds(box.min.toArray() as [
                    number,
                    number,
                    number
                ], box.max.toArray() as [
                    number,
                    number,
                    number
                ]);
        });
    }, [engine, project.entities, ready]);
    useEffect(() => {
        if (!engine)
            return;
        const group = new THREE.Group();
        group.name='Native acoustic objects';
        markers.current = group;
        const bounds = project.geometry?.positions.shape[0] || 1, radius = bounds > 1000 ? .09 : .055;
        for (const e of project.entities) {
            if (!['source', 'point_receiver', 'surface_receiver', 'fitting_zone', 'volume'].includes(e.ref.kind) || display.hiddenIds.includes(e.ref.entityId))
                continue;
            const value = (key: string) => e.properties.find(p => p.spec.key === key)?.value;
            if (value('enable') === false || value('enabled') === false)
                continue;
            const selected = project.selection.some(r => r.entityId === e.ref.entityId);
            if(e.regionTrianglesM?.length){const geometry=new THREE.BufferGeometry().setFromPoints(e.regionTrianglesM.flat().map(p=>new THREE.Vector3(...p))),object=new THREE.Mesh(geometry,new THREE.MeshBasicMaterial({color:selected?'#247cc0':'#a88456',wireframe:true,transparent:true,opacity:selected?.8:.45,depthWrite:false}));object.userData.entityId=e.ref.entityId;group.add(object);continue}
            if (e.boundSurfaceIds?.length) {
                const regions = new THREE.Group();
                for (const id of e.boundSurfaceIds) {
                    const obj = surfaceMeshes.current.get(id);
                    if (obj) {
                        const outline = new THREE.LineSegments(new THREE.EdgesGeometry(obj.geometry), new THREE.LineBasicMaterial({ color: e.ref.kind === 'fitting_zone' ? '#9b7952' : '#448c8f', transparent: true, opacity: selected ? .9 : .5, depthWrite: false }));
                        outline.userData.entityId = e.ref.entityId;
                        regions.add(outline);
                    }
                }
                group.add(regions);
                continue;
            }
            if (e.ref.kind === 'fitting_zone' && value('ba.x') !== undefined) {
                const a = ['x', 'y', 'z'].map(k => Number(value('ba.' + k))), b = ['x', 'y', 'z'].map(k => Number(value('hc.' + k)));
                const box = new THREE.Box3(new THREE.Vector3(...a as [
                    number,
                    number,
                    number
                ]), new THREE.Vector3(...b as [
                    number,
                    number,
                    number
                ]));
                const helper = new THREE.Box3Helper(box, selected ? 0x267dba : 0xa88456);
                helper.userData.entityId = e.ref.entityId;
                group.add(helper);
                continue;
            }
            if (e.ref.kind === 'surface_receiver') {
                if (value('showplane') === false)
                    continue;
                const points = ['verta', 'vertb', 'vertc'].map(p => new THREE.Vector3(...'xyz'.split('').map(a => Number(value(p + '.' + a))) as [
                    number,
                    number,
                    number
                ]));
                if (points.some(p => !Number.isFinite(p.x + p.y + p.z)))
                    continue;
                const [a, b, c] = points, d = a.clone().add(c).sub(b), polygon = (e.mappingPolygonM || [a.toArray(), b.toArray(), c.toArray(), d.toArray()]) as Vec3[], geometry = new THREE.BufferGeometry().setFromPoints(mappingTriangles({ polygon, mappingHoles: e.mappingHolesM || [] } as ModelEntity).flat().map(p => new THREE.Vector3(...p)));
                const object = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({ color: selected ? '#247cc0' : '#72afd4', side: THREE.DoubleSide, transparent: true, opacity: selected ? .38 : .2, depthWrite: false, depthTest: !selected }));
                object.userData.entityId = e.ref.entityId;
                object.renderOrder = selected ? 25 : 0;
                group.add(object);
                const outline = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(polygon.map(p => new THREE.Vector3(...p))), new THREE.LineBasicMaterial({ color: selected ? '#087cdb' : '#5496bb', transparent: true, opacity: selected ? 1 : .5, depthWrite: false, depthTest: !selected }));
                outline.userData.entityId = e.ref.entityId;
                outline.renderOrder = 26;
                group.add(outline);
                continue;
            }
            const xyz = 'xyz'.split('').map(a => Number(value('position.' + a)));
            if (xyz.some(v => !Number.isFinite(v)))
                continue;
            const rgb = ['r','g','b'].map(c=>value('couleur.'+c));
            const storedColour=rgb.every(v=>typeof v==='number')?'#'+new THREE.Color().setRGB(Number(rgb[0])/255,Number(rgb[1])/255,Number(rgb[2])/255,THREE.SRGBColorSpace).getHexString():undefined;
            const presentation=e.ref.kind==='source'||e.ref.kind==='point_receiver'?actorMarkerPresentation(e.ref.kind==='source'?'source':'receiver',storedColour):{fill:storedColour||'#288a72',label:storedColour||'#288a72'};
            const colour=presentation.fill,r=radius*(selected?1.7:1);
            const direction = ['u','v','w'].map(k=>Number(value(k)));
            const object = ['source','point_receiver'].includes(e.ref.kind)
                ? createActorMarker(e.ref.kind==='source'?'source':'receiver',colour,direction,e.ref.entityId,selected,!!display.showAim)
                : new THREE.Mesh(new THREE.SphereGeometry(r,12,8),new THREE.MeshBasicMaterial({color:selected?'#247cc0':colour,depthTest:false}));
            object.position.set(...xyz as [number,number,number]);
            object.userData.entityId=e.ref.entityId;
            group.add(object);
            if (value('showlabel') === false)
                continue;
            const canvas = document.createElement('canvas');
            canvas.width = 256;
            canvas.height = 48;
            const ctx = canvas.getContext('2d')!;
            ctx.font='26px '+(display.labelFont||'system-ui');
            const text=e.label.slice(0,18);
            canvas.width=Math.ceil(ctx.measureText(text).width)+8;
            ctx.font='26px '+(display.labelFont||'system-ui');
            ctx.fillStyle = presentation.label;
            ctx.fillText(text, 4, 32);
            const texture = new THREE.CanvasTexture(canvas);
            texture.colorSpace=THREE.SRGBColorSpace;
            const label = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, depthTest: false }));
            label.position.copy(object.position).add(new THREE.Vector3(r * 2, 0, r * 3));
            label.scale.set(radius*25*(display.labelScale||1),radius*5*(display.labelScale||1),1);
            label.userData.entityId = e.ref.entityId;
            label.frustumCulled=false;
            label.renderOrder = 35;
            label.onBeforeRender=(_renderer,_scene,camera)=>{
                const unit=markerWorldUnitsPerPixel(camera,object.getWorldPosition(new THREE.Vector3()),engine.renderer.domElement.clientHeight);
                const size=display.labelScale||1;
                label.scale.set(unit*canvas.width/2*size,unit*24*size,1);
                label.position.copy(object.position).add(new THREE.Vector3(unit*(20+canvas.width/4*size),unit*17,0).applyQuaternion(camera.getWorldQuaternion(new THREE.Quaternion())));
                label.updateMatrixWorld(true);
            };
            group.add(label);
        }
        engine.scene.add(group);
        return () => {
            markers.current = null;
            engine.scene.remove(group);
            group.traverse(o => {
                const m = o as THREE.Mesh;
                m.geometry?.dispose();
                if (m.material)
                    (Array.isArray(m.material) ? m.material : [m.material]).forEach(x => { (x as THREE.SpriteMaterial).map?.dispose(); x.dispose(); });
            });
        };
    }, [engine, project.entities, project.selection, display.hiddenIds, display.showAim,display.labelScale,display.labelFont, ready]);
    useEffect(() => {
        if (!engine || !overlay)
            return;
        const geometry = new THREE.BufferGeometry();
        geometry.setAttribute('position', new THREE.Float32BufferAttribute(overlay.positions, 3));
        geometry.setIndex(overlay.triangles);
        geometry.setAttribute('color', new THREE.Float32BufferAttribute(overlay.colours, 3));
        const material = new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
        const object = new THREE.Mesh(geometry, material);
        object.renderOrder = 10;
        overlayRef.current = object;
        engine.scene.add(object);
        return () => { overlayRef.current = null; engine.scene.remove(object); geometry.dispose(); material.dispose(); };
    }, [engine, overlay]);
    useEffect(() => {
        if (!host.current)
            return;
        const s = new SceneEngine(host.current, { select: () => { }, hover: () => { }, context: () => { }, transform: () => { }, measure: () => { }, error: setError }, 'iso', 'native');
        s.scene.background = new THREE.Color('#eef4f8');
        s.orient([1, -1, .8]);
        setEngine(s);
        return () => s.dispose();
    }, []);
    useEffect(() => {
        if (!engine || !project.geometry)
            return;
        let cancelled = false;
        let group: THREE.Group | undefined;
        let nativeMesh: THREE.Mesh | undefined;
        const sourceTextures:THREE.Texture[]=[];
        (async () => {
            const g = project.geometry!, [vb, ib] = await Promise.all([client.buffer(g.positions), client.buffer(g.triangles)]);
            if (cancelled)
                return;
            const points = new Float64Array(vb), triangles = new Uint32Array(ib);
            if (points.some(v => !Number.isFinite(v)) || triangles.some(v => v >= points.length / 3))
                throw Error('Native geometry buffer has invalid coordinates/indices');
            const geometry = new THREE.BufferGeometry();
            geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(points), 3));
            geometry.setIndex(new THREE.BufferAttribute(triangles, 1));
            // The indexed source mesh is retained only for exact native face picking.
            nativeMesh = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }));
            nativeMesh.updateMatrixWorld(true);
            const modelBox = new THREE.Box3().setFromObject(nativeMesh);
            group = new THREE.Group();
            group.name = 'Native logical surfaces';
            const appearance=new Map<string,{color?:number[];uv?:Float32Array;texture?:THREE.Texture}>();
            await Promise.all(g.surfaces.map(async span=>{const value:{color?:number[];uv?:Float32Array;texture?:THREE.Texture}={color:span.originalColor};if(span.uvs)value.uv=new Float32Array(await client.buffer(span.uvs));if(span.texture&&value.uv){const blob=await(await client.request('/api/v1/assets/'+span.texture.assetId)).blob(),url=URL.createObjectURL(blob);try{const texture=await new THREE.TextureLoader().loadAsync(url);texture.colorSpace=THREE.SRGBColorSpace;texture.wrapS=texture.wrapT=THREE.RepeatWrapping;if(cancelled)texture.dispose();else{sourceTextures.push(texture);value.texture=texture}}catch(error){if(!cancelled)setError('A source texture could not be decoded; retained geometry and original CAD colour are still shown.')}finally{URL.revokeObjectURL(url)}}appearance.set(span.entity.entityId,value)}));
            if (cancelled) return;
            mesh.current = nativeMesh;
            nativeGroupRef.current = group;
            surfaceMeshes.current.clear();
            surfaceRoles.current.clear();
            if(cancelled)return;
            let covered = 0;
            const addSurface = (id: string, label: string, first: number, count: number) => {
                const shape = nativeSurfaceGeometry(points, triangles, first, count), entity = project.entities.find(e => e.ref.entityId === id), materialId = entity?.properties.find(p => p.spec.key === 'idmat')?.value, materialName = project.entities.find(e => e.ref.entityId === materialId)?.label || '';
                const material = new THREE.MeshStandardMaterial({ color: nativeMaterialColor(materialName), side: THREE.DoubleSide, transparent: true, opacity: .18, roughness: .85, metalness: 0, depthWrite: false, flatShading: true });
                const original=appearance.get(id);if(original?.uv&&original.uv.length===count*6)shape.setAttribute('uv',new THREE.BufferAttribute(original.uv,2));
                const object = new THREE.Mesh(shape, material);object.userData.originalColor=original?.color;object.userData.originalTexture=original?.texture;
                object.name = label;
                object.userData.entityId = id;
                object.userData.groupPath = entity?.groupPath;
                object.userData.xraySurface = true;
                object.userData.materialName = materialName;
                group!.add(object);
                surfaceMeshes.current.set(id, object);
                surfaceRoles.current.set(id, nativeSurfaceHint(label, materialName, shape, modelBox));
                const edge = new THREE.LineSegments(new THREE.EdgesGeometry(shape, 20), new THREE.LineBasicMaterial({ color: '#7f95a5', transparent: true, opacity: .6, depthWrite: false }));
                edge.userData.entityId = id;
                edge.userData.nativeEdge = true;
                edge.userData.lineMode = 'contour';
                group!.add(edge);
                const wire = new THREE.LineSegments(new THREE.WireframeGeometry(shape), new THREE.LineBasicMaterial({ color: '#7f95a5', transparent: true, opacity: .5, depthWrite: false }));
                wire.userData.entityId = id;
                wire.userData.nativeEdge = true;
                wire.userData.lineMode = 'all';
                group!.add(wire);
            };
            for (const span of g.surfaces) {
                const start = span.firstTriangle, end = start + span.triangleCount;
                if (start < covered || end > triangles.length / 3)
                    throw Error('Native surface correspondence is invalid');
                if (start > covered)
                    addSurface('unassigned-' + covered, 'Unassigned geometry', covered, start - covered);
                addSurface(span.entity.entityId, project.entities.find(e => e.ref.entityId === span.entity.entityId)?.label || span.entity.entityId, start, span.triangleCount);
                covered = end;
            }
            if (covered < triangles.length / 3)
                addSurface('unassigned-' + covered, 'Unassigned geometry', covered, triangles.length / 3 - covered);
            engine.scene.add(group);
            setReady(v => v + 1);
            const box = new THREE.Box3().setFromObject(nativeMesh), min = box.min.toArray() as [
                number,
                number,
                number
            ], size = box.getSize(new THREE.Vector3()).toArray() as [
                number,
                number,
                number
            ], scaffold = blankProject(project.context.projectId);
            scaffold.origin = min;
            scaffold.dimensions = size.map(v => Math.max(v, .1)) as [
                number,
                number,
                number
            ];
            scaffoldRef.current = scaffold;
            setSection(defaultSection(scaffold));
            engine.sync(scaffold, [], { profile: 'cad', filter: 'all', tool: 'select', style: 'wire', grid: true, snap: false, dark: false, showAim: false, colorBy: 'group', issueEdges: diagnosticEdges as any, reviewIds: [], selectionCycling: false });
            engine.fit();
            onReady?.(engine);
        })().catch(e => {
            if (!cancelled)
                setError(String(e));
        });
        return () => {
            cancelled = true;
            if (nativeMesh) {
                nativeMesh.geometry.dispose();
                (nativeMesh.material as THREE.Material).dispose();
            }
            if (mesh.current === nativeMesh) {
                mesh.current = null;
            }
            sourceTextures.forEach(texture=>texture.dispose());
            surfaceMeshes.current.clear();
            surfaceRoles.current.clear();
            nativeGroupRef.current = null;
            if (group) {
                engine.scene.remove(group);
                group.traverse(o => {
                    const m = o as THREE.Mesh;
                    m.geometry?.dispose();
                    if (m.material)
                        (Array.isArray(m.material) ? m.material : [m.material]).forEach(x => x.dispose());
                });
            }
        };
    }, [client, engine, project.geometry?.geometryHash,project.geometry?.appearanceHash]);
    useEffect(() => {
        if (!engine || !scaffoldRef.current)
            return;
        engine.sync(scaffoldRef.current, [], { profile: 'cad', filter: 'all', tool: display.tool, style: 'wire', grid: display.grid, snap: false, dark: false, showAim: false, colorBy: display.colorBy==='original'?'material':display.colorBy, issueEdges: diagnosticEdges as any, reviewIds: [], selectionCycling: false, ...(section ? { section } : {}) });
        const sign = section?.keep === 'below' ? -1 : 1, plane = new THREE.Plane(new THREE.Vector3(...sectionNormal(section?.axis || 'z')).multiplyScalar(sign), -(section?.position || 0) * sign), planes = section?.enabled ? [plane] : [];
        for (const root of [nativeGroupRef.current, markers.current, overlayRef.current])
            root?.traverse(object => {
                const m = (object as THREE.Mesh).material;
                if (m)
                    for (const material of Array.isArray(m) ? m : [m]) {
                        const changed = (material.clippingPlanes?.length || 0) !== planes.length;
                        material.clippingPlanes = planes;
                        if (changed)
                            material.needsUpdate = true;
                    }
            });
        const selected = new Set(project.selection.map(r => r.entityId));
        for (const [id, object] of surfaceMeshes.current) {
            const material = object.material, entity = project.entities.find(e => e.ref.entityId === id), materialId = entity?.properties.find(p => p.spec.key === 'idmat')?.value, materialName = project.entities.find(e => e.ref.entityId === materialId)?.label || String(object.userData.materialName || '');
            const visible = !display.hiddenIds.includes(id) && display.faceSide !== 'none', isSelected = selected.has(id), presentation = surfacePresentation({ role: surfaceRoles.current.get(id), style: display.style, selected: isSelected, visible });
            object.visible = visible;
            object.userData.xrayEnabled = display.style === 'xray';
            material.color.set(display.colorBy === 'group' ? (project.groupColors?.find(g=>g.path===(project.entities.find(e => e.ref.entityId === id)?.groupPath || object.name))?.color||nativeGroupColor(project.entities.find(e => e.ref.entityId === id)?.groupPath || object.name)) : nativeMaterialColor(materialName));
            if(display.colorBy==='original'&&object.userData.originalColor){const c=object.userData.originalColor;material.color.setRGB(c[0],c[1],c[2],THREE.SRGBColorSpace)}
            const map=display.colorBy==='original'?object.userData.originalTexture||null:null;if(material.map!==map){material.map=map;material.needsUpdate=true}
            if (display.colorBy === 'material') {
                const m = project.entities.find(e => e.ref.entityId === materialId), channels = ['r', 'g', 'b'].map(c => m?.properties.find(p => p.spec.key.startsWith('display.') && p.spec.key.endsWith('.' + c))?.value);
                if (channels.every(v => typeof v === 'number'))
                    material.color.setRGB(Number(channels[0]) / 255, Number(channels[1]) / 255, Number(channels[2]) / 255, THREE.SRGBColorSpace);
            }
            if (isSelected)
                material.color.lerp(new THREE.Color('#237bd0'), .5);
            material.opacity = entity?.properties.some(p => p.spec.key === 'geometry.enabled' && p.value === false) ? Math.min(.045, presentation.opacity) : presentation.opacity;
            material.depthWrite = presentation.depthWrite;
            material.transparent = true;
            material.wireframe = false;
            material.side = display.faceSide === 'front' ? THREE.FrontSide : display.faceSide === 'back' ? THREE.BackSide : THREE.DoubleSide;
        }
        nativeGroupRef.current?.children.forEach(object => {
            if (!object.userData.nativeEdge)
                return;
            object.visible = !display.hiddenIds.includes(object.userData.entityId) && display.lines !== 'none' && (object.userData.lineMode === (display.lines || 'contour'));
            const line = object as THREE.LineSegments<THREE.EdgesGeometry, THREE.LineBasicMaterial>;
            line.material.color.set(selected.has(object.userData.entityId) ? '#237bd0' : '#7f95a5');
            line.material.opacity = selected.has(object.userData.entityId) ? 1 : .6;
        });
        if (!display.chooseBehind)
            setHitChoices(old => old.length ? [] : old);
        engine.requestRender();
    }, [engine, ready, display, project.entities, project.selection, project.geometry, section, diagnosticEdges]);
    useEffect(() => {
        if (!engine)
            return;
        const group = new THREE.Group();
        group.name = 'Native diagnostic display';
        if (display.showNormals)
            for (const id of project.selection.map(r => r.entityId)) {
                const object = surfaceMeshes.current.get(id);
                if (!object)
                    continue;
                const pos = object.geometry.getAttribute('position'), index = object.geometry.index, count = index?.count || pos.count, step = Math.max(1, Math.ceil(count / 3 / 80));
                for (let i = 0; i < count / 3; i += step) {
                    const ps = [0, 1, 2].map(j => new THREE.Vector3().fromBufferAttribute(pos, index ? index.getX(i * 3 + j) : i * 3 + j)), normal = ps[1].clone().sub(ps[0]).cross(ps[2].clone().sub(ps[0]));
                    if (normal.length() < 1e-10)
                        continue;
                    const size = Math.min(.65, Math.max(.15, Math.sqrt(normal.length() / 2) * .22));
                    const centre = ps[0].clone().add(ps[1]).add(ps[2]).multiplyScalar(1 / 3);
                    group.add(new THREE.ArrowHelper(normal.normalize(), centre, size, 0x3c7fac, size * .25, size * .12));
                }
            }
        const size = Math.max(...(scaffoldRef.current?.dimensions || [10, 10, 3])) * 1.5;
        if (display.gridXZ) {
            const g = new THREE.GridHelper(size, Math.min(100, Math.ceil(size)), 0x91a7b5, 0xd3dfe7);
            group.add(g);
        }
        if (display.gridYZ) {
            const g = new THREE.GridHelper(size, Math.min(100, Math.ceil(size)), 0x91a7b5, 0xd3dfe7);
            g.rotation.z = Math.PI / 2;
            group.add(g);
        }
        engine.scene.add(group);
        return () => {
            engine.scene.remove(group);
            group.traverse(o => {
                const m = o as THREE.Mesh;
                m.geometry?.dispose();
                if (m.material)
                    (Array.isArray(m.material) ? m.material : [m.material]).forEach(x => x.dispose());
            });
        };
    }, [engine, ready, display.showNormals, display.gridXZ, display.gridYZ, project.selection]);
    useEffect(() => {
        if (!engine || !overlay || selectedSample < 0)
            return;
        const selected=overlay.samples?.[selectedSample],edges=new Map<string,{count:number;points:number[]}>();
        for(let face=0;face<overlay.triangles.length/3;face++){
            const sample=overlay.samples?.[face];
            if(selected?sample?.datasetId!==selected.datasetId||sample.cellIndex!==selected.cellIndex:face!==selectedSample)continue;
            const tri=overlay.triangles.slice(face*3,face*3+3).map(i=>overlay.positions.slice(i*3,i*3+3));
            for(let j=0;j<3;j++){const a=tri[j],b=tri[(j+1)%3],key=[a,b].map(p=>p.map(x=>x.toFixed(7)).join(',')).sort().join('|');const old=edges.get(key);if(old)old.count++;else edges.set(key,{count:1,points:[...a,...b]});}
        }
        const points=[...edges.values()].filter(e=>e.count===1).flatMap(e=>e.points);
        const shape=new THREE.BufferGeometry();shape.setAttribute('position',new THREE.Float32BufferAttribute(points,3));
        const line = new THREE.LineSegments(shape, new THREE.LineBasicMaterial({ color: '#173a55', depthTest: false }));
        line.renderOrder = 50;
        engine.scene.add(line);
        return () => { engine.scene.remove(line); shape.dispose(); line.material.dispose(); };
    }, [engine, overlay, selectedSample]);
    const pickAt = (e: React.PointerEvent<HTMLDivElement>) => {
        const start = down.current;
        down.current = null;
        if (engine?.isNavigationDragging())return;
        if (engine && placement && start && !start.drag && e.button === 0) {
            const r = host.current!.getBoundingClientRect(), ray = new THREE.Raycaster();
            ray.setFromCamera(new THREE.Vector2((e.clientX - r.left) / r.width * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1), engine.camera);
            const p = ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 0, 1), -placement.z), new THREE.Vector3());
            if (p && display.snap)
                p.set(Math.round(p.x / .25) * .25, Math.round(p.y / .25) * .25, p.z);
            if (p)
                placement.onPick(p.toArray() as [
                    number,
                    number,
                    number
                ]);
            return;
        }
        if (engine && start?.drag && e.button === 0 && !e.altKey && display.tool === 'select' && onFrame) {
            const rect = host.current!.getBoundingClientRect(), box: Rect2 = [Math.min(start.x, e.clientX) - rect.left, Math.min(start.y, e.clientY) - rect.top, Math.max(start.x, e.clientX) - rect.left, Math.max(start.y, e.clientY) - rect.top], crossing = e.clientX < start.x, ids: string[] = [];
            const projectPoint = (p: THREE.Vector3): Point2 => { p.project(engine.camera); return [(p.x + 1) * rect.width / 2, (1 - p.y) * rect.height / 2]; };
            for (const [id, obj] of surfaceMeshes.current) {
                if (display.hiddenIds.includes(id) || !['all', 'surface'].includes(display.filter))
                    continue;
                const pos = obj.geometry.getAttribute('position'), index = obj.geometry.index, n = index?.count || pos.count;
                let found = false, all = true;
                for (let i = 0; i < n; i += 3) {
                    let ps = [0, 1, 2].map(j => new THREE.Vector3().fromBufferAttribute(pos, index ? index.getX(i + j) : i + j).applyMatrix4(obj.matrixWorld).toArray() as [
                        number,
                        number,
                        number
                    ]);
                    if (section?.enabled)
                        ps = clipSectionPolygon(ps, section);
                    if (!ps.length)
                        continue;
                    const hit = polygonInFrame(ps.map(p => projectPoint(new THREE.Vector3(...p))), box, crossing);
                    found ||= hit;
                    all &&= hit;
                }
                if (crossing ? found : all && found)
                    ids.push(id);
            }
            for (const actor of project.entities.filter(a => ['source', 'point_receiver'].includes(a.ref.kind))) {
                if (display.filter === 'source' && actor.ref.kind !== 'source' || display.filter === 'receiver' && actor.ref.kind !== 'point_receiver' || display.hiddenIds.includes(actor.ref.entityId) || display.filter === 'surface' || display.filter === 'mapping' || display.filter === 'volume')
                    continue;
                const p = ['x', 'y', 'z'].map(a => Number(actor.properties.find(p => p.spec.key === 'position.' + a)?.value));
                if (p.every(Number.isFinite) && (!section?.enabled || sectionContains(p as [
                    number,
                    number,
                    number
                ], section)) && polygonInFrame([projectPoint(new THREE.Vector3(...p as [
                        number,
                        number,
                        number
                    ]))], box, crossing))
                    ids.push(actor.ref.entityId);
            }
            onFrame(ids, selectionIntent(e, true));
            return;
        }
        if (!engine || !mesh.current || !project.geometry || !start || start.drag || (display.tool !== 'select' && e.button !== 2))
            return;
        const r = engine.renderer.domElement.getBoundingClientRect(), ray = new THREE.Raycaster();
        ray.setFromCamera(new THREE.Vector2((e.clientX - r.left) / r.width * 2 - 1, -(e.clientY - r.top) / r.height * 2 + 1), engine.camera);
        if (e.button === 0 && display.tool === 'select' && onMeasure && e.shiftKey && e.altKey) {
            const hit = ray.intersectObject(mesh.current)[0];
            if (hit) {
                onMeasure(hit.point.toArray() as [
                    number,
                    number,
                    number
                ]);
                return;
            }
        }
        if (e.button === 0 && onSamplePick && overlayRef.current) {
            const hit = ray.intersectObject(overlayRef.current).find(h => !section?.enabled || sectionContains(h.point.toArray() as [
                number,
                number,
                number
            ], section));
            if (hit?.faceIndex !== undefined && hit.faceIndex !== null) {
                onSamplePick(hit.faceIndex);
                return;
            }
        }
        const allowed = (id: string) => {
            if (display.hiddenIds.includes(id))
                return false;
            const kind = project.entities.find(e => e.ref.entityId === id)?.ref.kind;
            if (display.filter === 'volume')
                return kind === 'volume' || kind === 'fitting_zone';
            return display.filter === 'all' || kind === ({ surface: 'surface', source: 'source', receiver: 'point_receiver', mapping: 'surface_receiver' } as Record<string, string>)[display.filter];
        };
        const kinds=new Map(project.entities.map(entity=>[entity.ref.entityId,entity.ref.kind]));
        const markerHits:NativePickHit[] = markers.current ? ray.intersectObjects(markers.current.children, true).filter(h => !section?.enabled || sectionContains(h.point.toArray() as [
            number,
            number,
            number
        ], section)).flatMap(h=>{const id=h.object.userData.entityId;return typeof id==='string'&&allowed(id)?[{entityId:id,kind:kinds.get(id)||'other',distance:h.distance}]:[]}) : [];
        const pickMaterials=Array.isArray(mesh.current.material)?mesh.current.material:[mesh.current.material];
        for(const material of pickMaterials)material.side=display.faceSide==='front'?THREE.FrontSide:display.faceSide==='back'?THREE.BackSide:THREE.DoubleSide;
        const surfaceHits:NativePickHit[] = ray.intersectObject(mesh.current).flatMap(hit => {
            if (section?.enabled && !sectionContains(hit.point.toArray() as [
                number,
                number,
                number
            ], section))
                return [];
            const face = hit.faceIndex;
            if (face === undefined || face === null)
                return [];
            const span = project.geometry!.surfaces.find(s => face >= s.firstTriangle && face < s.firstTriangle + s.triangleCount);
            return span && allowed(span.entity.entityId) ? [{entityId:span.entity.entityId,kind:'surface',distance:hit.distance}] : [];
        });
        const ids = nativePickOrder([...markerHits,...surfaceHits]);
        if (e.button === 2) {
            onContext?.(e.clientX, e.clientY, ids);
            return;
        }
        if(e.button!==0)return;
        if (display.chooseBehind && ids.length > 1) {
            setHitChoices(ids);
            return;
        }
        setHitChoices([]);
        if (ids[0])
            pick.current(ids[0], selectionIntent(e));
        else if(selectionIntent(e)==='replace')
            onFrame?.([], 'replace');
    };
    return <div className="model-viewport native-model-viewport">{sectionOpen && section && scaffoldRef.current && <SectionControls project={scaffoldRef.current} section={section} onChange={setSection} onClose={() => setSectionOpen(false)}/>}<div className="native-scene" data-native-ready={ready > 0}>{project.geometry && ready === 0 && <div className="native-geometry-loading" role="status">{t("Loading geometry\u2026")}</div>}<div className="viewport-label"><span>{t("3D view")}</span><span>{display.style === 'xray' ? 'X-ray' : display.style === 'wire' ? 'Wireframe' : 'Shaded'} {t("\u00B7 World XYZ")}</span>{section && <Button className="section-toggle" active={section.enabled} aria-expanded={sectionOpen} onClick={() => {
                setSectionOpen(v => !v);
                if (!sectionOpen && !section.enabled)
                    setSection({ ...section, enabled: true });
            }}>{t("Section")}</Button>}</div><div ref={host} className="native-scene-host webgl-host" onPointerDownCapture={e => { down.current = { x: e.clientX, y: e.clientY, drag: e.altKey, button: e.button }; }} onPointerMoveCapture={e => {
            if (down.current && Math.hypot(e.clientX - down.current.x, e.clientY - down.current.y) > 5)
                down.current.drag = true;
        }} onPointerUpCapture={pickAt}/>{engine && <NavigationCube engine={engine}/>}<div className="viewport-bottom-note"><span>{project.selection.length} {t("selected")}</span><span>{t(desktop()?"Mouse wheel: zoom · Trackpad: pan/pinch · Right-drag: orbit":"Two fingers: pan · Pinch: zoom · Right-drag: orbit")}</span></div>{display.chooseBehind && hitChoices.length > 1 && <div className="native-behind-picker"><strong>{t("Choose behind")}</strong>{hitChoices.map(id => <button key={id} onClick={() => { pick.current(id, 'replace'); setHitChoices([]); }}>{project.entities.find(e => e.ref.entityId === id)?.label || id}</button>)}</div>}{!project.geometry && <p role="status">{project.geometryUnavailableReason}</p>}{error && <p role="alert">{error}</p>}</div></div>;
}
