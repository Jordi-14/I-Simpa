import type {ReflectionDataset} from './reflection-data';
import {validateCameraPose,type NamedView} from './camera-views';
import {validateNativeDesign,type NativeDesign} from './native-design';
import {validateAcousticLinks,synchronizeBindings,bindingProblem,receiverDirection,type ReceiverDefinition,type SceneBinding} from './acoustic-links';
import {validateFitting,type FittingAcoustics} from './fitting-model';
import type {AdvancedInputs,AdvancedPreview} from './advanced-model';
import type {CalculationRecord} from './calculation-jobs';
import type {ReportDefinition} from './study-report';
import {validateRequestStructure,usesRoomEnergy,usesRoomMaterials,needsBandedFrequencies,closedRoomMethods,captureCalculationPlan,CalculationRequest,CapturedCalculation} from './calculation-plan';
import easeMaterials from './data/ease-materials.json';
import easeBindings from './data/ease-material-bindings.json';
import { THIRD_OCTAVE_BANDS, LEGACY_DEMO_BANDS, Spectrum, exampleSpectrum, migrateSpectrum, legacyCurve } from './bands';
import { createDemoProject } from './demo';
import { mappingWorldSamples, mappingWorldCells, mappingCellCount, regenerateMapping, analyseMappingPolygon, MAX_MAPPING_SAMPLES } from './mapping';
import { Euler, Quaternion, Vector3, MathUtils } from 'three';
import { polygonArea, analyseGeometry, geometryKey, geometryProtected, worldPoints, setWorldPoints, polygonNormal, GeometryReport, GEOMETRY_TOLERANCE } from './geometry';
import { SourceAcoustics, SourceModel, SourceSpectrum, sourceData, sourceTotals, normaliseSourceSpectrum, validateSource, sourceProblems, uniqueSourceName } from './source-model';
import {createStudy,studyInputs,studyProject,replaceActiveInput,newIdentity,now,assertStudyStructure,type Study,type StudyInputs,type StudyAsset} from './study-model';
export type Vec3 = [
    number,
    number,
    number
];
export type Kind = 'surface' | 'source' | 'receiver' | 'mapping' | 'volume';
export type Profile = 'cad' | 'ease';
export type Workspace = 'model' | 'calculate' | 'results';
export type Tool = 'select' | 'move' | 'rotate' | 'measure' | 'pan' | 'orbit' | 'zoom' | 'pick-point';
export type Metric = 'total' | 'direct' | 't20' | 'c50';
export interface Entity {
    id: string;
    name: string;
    kind: Kind;
    position: Vec3;
    rotation: Vec3;
    visible: boolean;
    enabled: boolean;
    locked: boolean;
    layer: string;
    polygon?: Vec3[];
    role?: string;
    material?: string;
    rearMaterial?:string;
    easeFaces?:string[];
    cutout?: boolean;
    axis?: 'x' | 'y' | 'z';
    size?: Vec3;
    fitting?: FittingAcoustics;
    receiver?:ReceiverDefinition;
    binding?:SceneBinding;
    zoneHull?:Vec3[][];
    area?: number;
    power?: number;
    source?: SourceAcoustics;
    geometryProtected?: boolean;
    geometryRole?: 'boundary' | 'panel';
    locallyEdited?: boolean;
    cadColorIndex?: number;
    noise?: Spectrum;
    resolution?: number;
    receiverHeight?: number;
    samplingPoints?: Vec3[];
    samplingSource?: string;
    samplingGrid?: 'xy' | 'plane';
    mappingHoles?:Vec3[][];
    floorReference?: string;
    cad?: {sourceId:string;key:string;layer:string;revision:string;entityType:string;parentEntityIds?:string[]};
    legacy?: {nativeId:string;description?:string};
}
export interface Material {
    id: string;
    name: string;
    color: string;
    type: string;
    alpha: Spectrum;
    scatter: Spectrum;
    frequencies?: number[];
    spectrumNote?: string;
    reference: string;
    revision?: number;
    description?: string;
    transmissionLoss?: Spectrum;
    transmission?: boolean;
    reflectionLaw?: string;
    side?: 'both' | 'one';
}
export interface SelectionSet {
    id: string;
    name: string;
    ids: string[];
}
export interface Project {
    designInputs?:AdvancedInputs;
    schema: 2;
    projectId?:string;
    scenarioId?:string;
    cadSources?:{id:string;name:string;assetId:string;sha256:string;units:string;version:string;importedAt:string;offset?:Vec3;axisUp?:'z'|'y'}[];
    geometryUpdates?:{id:string;at:string;filename:string;assetId:string;summary:Record<string,number>;details:unknown[];previousGeometry:Entity[]}[];
    unresolvedReferences?:{id:string;message:string;ids:string[];type?:'selection'|'mapping'|'space'|'legacy'|'binding';targetId?:string;missingIds?:string[];legacyKind?:'fitting'|'volume';nativeXml?:string}[];
    receiverModelVersion?: number;
    name: string;
    scenario: string;
    dimensions: Vec3;
    origin?: Vec3;
    entities: Entity[];
    sets: SelectionSet[];
    capturedMaterials?:Material[];
    customMaterials?: Material[];
    materialColors?: Record<string,string>;
    sourceModels?: SourceModel[];
    excludedLibraryMaterials?:string[];
    sourceSpectra?: SourceSpectrum[];
    legacyReconciliations?:{referenceId:string;targetId:string;targetKind:string;at:string;referenceDescription?:string;nativeXml?:string}[];
    geometryImports?:{assetId:string;format:string;units:number;up:string;offset:Vec3;faceIds:string[];at:string}[];
    namedViews?:NamedView[];
    nativeDesign?:NativeDesign;
    groupDefinitions?:{path:string;kind:Kind}[];
    groupColors?: Record<string, string>;
    room?: { noise: Spectrum; spaces: Record<string, { name?: string; noise?: Spectrum }> };
    settings: {
        request?: CalculationRequest;
        method: string;
        particles: number;
        duration: number;
        bands: number[];
        temperature: number;
        humidity: number;
        pressure?: number;
    };
}
export interface Snapshot {
    project: Project;
    study: Study;
    selection: string[];
    revision: number;
    undoLabel: string;
    redoLabel: string;
    persisted: boolean;
    recoveryNotice?: string;
    pendingImpact?: GeometryImpact;
}
export interface GeometryImpact { label: string; before: GeometryReport; after: GeometryReport; ids: string[] }
export const BANDS = THIRD_OCTAVE_BANDS;
export const MATERIALS: Material[] = [
    { id: 'plaster', name: 'Painted plaster', color: '#d5d1c7', type: 'Wall finish', alpha: [.04, .05, .06, .08, .09, .1], scatter: [.1, .1, .1, .1, .1, .1], reference: 'Illustrative library · no laboratory data' },
    { id: 'concrete', name: 'Smooth concrete', color: '#a7a8a4', type: 'Hard surface', alpha: [.02, .02, .03, .03, .04, .05], scatter: [.1, .1, .1, .1, .1, .1], reference: 'Illustrative library · no laboratory data' },
    { id: 'panel', name: 'Acoustic ceiling panel', color: '#a5afa0', type: 'Porous absorber', alpha: [.22, .42, .72, .86, .91, .88], scatter: [.15, .2, .25, .3, .35, .35], reference: 'Illustrative library · no laboratory data' },
    { id: 'carpet', name: 'Carpet on concrete', color: '#a5a891', type: 'Floor finish', alpha: [.03, .08, .18, .32, .46, .55], scatter: [.1, .1, .15, .2, .2, .2], reference: 'Illustrative library · no laboratory data' },
    { id: 'wood', name: 'Stage timber', color: '#b7a184', type: 'Timber finish', alpha: [.12, .10, .08, .07, .07, .08], scatter: [.1, .1, .15, .2, .25, .25], reference: 'Illustrative library · no laboratory data' },
    { id: 'glass', name: 'Double glazing', color: '#8ac2dc', type: 'Glazing', alpha: [.15, .06, .04, .03, .02, .02], scatter: [.05, .05, .05, .05, .05, .05], reference: 'Illustrative library · no laboratory data' }
].map(m => ({...m,alpha:exampleSpectrum(m.alpha as number[]),scatter:exampleSpectrum(m.scatter as number[]),frequencies:[...BANDS],spectrumNote:'Illustrative demo coefficients interpolated in log frequency; end bands held constant. Not measured material data.'}));
// Absorption from the user's supplied EASE project export. End-band extension
// and scattering remain explicit assumptions, not additional measured data.
const easeAliases:Record<string,string>={plaster:'GYP 12.5MM',concrete:'CONCRETE S',panel:'ROCKWOOL 3',carpet:'PUBLIC TNC',wood:'WOOFLR HWD'};
for(const curve of easeMaterials){
 const alias=Object.keys(easeAliases).find(id=>easeAliases[id]===curve.name);
 const id=alias||'ease-'+curve.name.toLowerCase().replace(/[^a-z0-9]+/g,'-');
 const existing=MATERIALS.find(m=>m.id===id);
 const alpha=BANDS.map(f=>{if(f<=curve.frequencies_hz[0])return curve.alpha[0];if(f>=curve.frequencies_hz.at(-1)!)return curve.alpha.at(-1)!;return curve.alpha[curve.frequencies_hz.indexOf(f)];});
 const value:Material={id,name:curve.name,color:existing?.color||'#b8b6a8',type:'EASE project material',alpha,scatter:BANDS.map(()=>.1),frequencies:[...BANDS],reference:'Laboratori EASE project · '+curve.file+' · SHA-256 '+curve.sha256,description:curve.description,spectrumNote:'Absorption: original 21-band EASE project values, 100 Hz–10 kHz. Outside that range the nearest value is held. Scattering 0.10 is an assumed demo input, not supplied measured data. Project reference curves are not independently laboratory-verified here.'};
 if(existing)Object.assign(existing,value);else MATERIALS.push(value);
}
let activeProject: Project | undefined;
export const UNASSIGNED:Material={id:'unassigned',name:'Unassigned',color:'#bbc3cc',type:'Assignment required',alpha:BANDS.map(()=>null),scatter:BANDS.map(()=>null),reference:'No acoustic material assigned.'};
export const materials = (p: Project | undefined = activeProject) => {const snapshots=p?.capturedMaterials||[],ids=new Set(snapshots.map(m=>m.id));return [UNASSIGNED,...snapshots.filter(m=>m.id!==UNASSIGNED.id),...MATERIALS.filter(m=>!ids.has(m.id)),...(p?.customMaterials||[]).filter(m=>!ids.has(m.id))]};
export function captureProjectInputs(project:Project):Project {const captured=structuredClone(project),used=new Set(project.entities.filter(e=>e.kind==='surface').flatMap(e=>[e.material,e.rearMaterial]).filter(Boolean));captured.capturedMaterials=structuredClone(materials(project).filter(m=>used.has(m.id)&&m.id!==UNASSIGNED.id));return captured;}
export const mat = (id?: string, p: Project | undefined = activeProject) => materials(p).find(m => m.id === id) || UNASSIGNED;
export const clone = <T,>(value: T): T => structuredClone(value);
export const uid = (prefix = 'e') => prefix + '-' + (globalThis.crypto?.randomUUID?.() || Date.now().toString(36) + Math.random().toString(36).slice(2, 8));
const entity = (id: string, name: string, kind: Kind, position: Vec3, extra: Partial<Entity> = {}): Entity => ({ id, name, kind, position, rotation: [0, 0, 0], visible: true, enabled: true, locked: false, layer: kind === 'surface' ? 'Architecture' : kind === 'source' ? 'Sound system' : kind === 'receiver' ? 'Listening positions' : 'Acoustic volumes', ...extra });
export function initialProject(): Project { return createDemoProject(); }
export function upgradeProject(p: Project): Project {
    p.customMaterials ||= [];
    p.sourceModels ||= []; p.sourceSpectra ||= [];
    p.entities.filter(e=>e.kind==='source').forEach(e=>{e.source ||= sourceData(e);});
    try { const catalog = JSON.parse(localStorage.getItem('isimpa-lab-v2-custom-materials') || '[]') as Material[]; for (const m of catalog) if (m.id && !p.excludedLibraryMaterials?.includes(m.id) && !p.customMaterials.some(existing => existing.id === m.id) && !MATERIALS.some(existing => existing.id === m.id)) p.customMaterials.push(clone(m)); } catch {}
    p.groupColors ||= {}; p.materialColors ||= {};
    for(const material of p.customMaterials){const legacy=material.alpha.length===6;const frequencies=material.frequencies;material.alpha=migrateSpectrum(material.alpha,frequencies);material.scatter=migrateSpectrum(material.scatter,frequencies);if(material.transmissionLoss)material.transmissionLoss=migrateSpectrum(material.transmissionLoss,frequencies);material.frequencies=[...BANDS];if(legacy)material.spectrumNote='Imported six-band values retained at their original frequencies; other bands are missing.';}
    p.room ||= { noise: exampleSpectrum([35,35,30,28,25,23]), spaces: {} };
    p.room.noise=migrateSpectrum(p.room.noise);Object.values(p.room.spaces).forEach(space=>{if(space.noise)space.noise=migrateSpectrum(space.noise)});p.entities.forEach(e=>{if(e.noise)e.noise=migrateSpectrum(e.noise)});
    p.settings.pressure ??= 101325;
    const baseline = initialProject();
    const imported = new Map(baseline.entities.map(e => [e.id, e]));
    if ((p.name === baseline.name || p.name === 'Laboratori · AE Theatre') && p.receiverModelVersion !== 2) {
        for (const receiver of baseline.entities.filter(e => e.kind === 'mapping')) if (!p.entities.some(e => e.id === receiver.id)) p.entities.push(clone(receiver));
        for (const e of p.entities.filter(e => e.kind === 'receiver')) { const correct = imported.get(e.id); if (correct && Math.abs(e.position[0]-correct.position[0])<1e-5 && Math.abs(e.position[1]-correct.position[1])<1e-5 && Math.abs(e.position[2]-(correct.position[2]-.9))<1e-5) e.position = clone(correct.position); }
        p.receiverModelVersion = 2;
    }
    p.entities.forEach(e => { if (e.kind === 'surface') { e.cadColorIndex ??= imported.get(e.id)?.cadColorIndex; e.geometryProtected ??= true; e.geometryRole ||= e.role === 'treatment' ? 'panel' : 'boundary'; } });
    syncSpaceNames(p, analyseGeometry(p));
    return p;
}
function syncSpaceNames(p: Project, report: GeometryReport) {
    if (report.status !== 'closed' || report.spaces.length < 2) return;
    const entries = (p.room ||= { noise: exampleSpectrum([35,35,30,28,25,23]), spaces: {} }).spaces;
    let next = Math.max(0, ...Object.values(entries).map(s => Number(s.name?.match(/^Space (\d+)$/)?.[1] || 0))) + 1;
    for (const space of report.spaces) if (!entries[space.id]?.name) entries[space.id] = { ...entries[space.id], name: 'Space ' + next++ };
}
function assertStudyShape(p: Project) {
    if (p?.schema !== 2 || typeof p.name !== 'string' || !Array.isArray(p.entities) || !Array.isArray(p.sets) || !p.settings)
        throw Error('This is not a supported prototype input study (schema 2). Native .proj files need the planned compatibility importer.');
}
function replaceStudy(target: Project, incoming: Project) {
    // Omitted optional fields belong to the opened study, not the prior one.
    for (const key of Object.keys(target)) delete (target as unknown as Record<string, unknown>)[key];
    Object.assign(target, clone(incoming));
}
export function validateProject(p: Project) {
    if (p?.schema !== 2 || typeof p.name !== 'string' || !Array.isArray(p.entities) || p.entities.length > 5000 || !Array.isArray(p.sets) || !p.settings)
        throw Error('This is not a supported prototype study.');
    if(p.designInputs){const d=p.designInputs;if(!['coherent','decay','sti','paths','directional','wave'].includes(d.kind)||typeof d.signal!=='string'||typeof d.hrtf!=='string'||!['energy','binaural'].includes(d.channels)||typeof d.invert!=='boolean'||['delayMs','gainDb','fitStart','fitEnd','noiseFloor','speechDb','panelWidth','frequency','yaw','upperFrequency','meshSize','memoryLimit'].some(k=>!Number.isFinite((d as unknown as Record<string,unknown>)[k]))||d.noiseDb!==null&&!Number.isFinite(d.noiseDb))throw Error('Invalid advanced design-example inputs.');}
    if(p.sourceModels!==undefined&&!Array.isArray(p.sourceModels)||p.sourceSpectra!==undefined&&!Array.isArray(p.sourceSpectra))throw Error('Source libraries must be lists.');
    if(p.namedViews){if(!Array.isArray(p.namedViews)||p.namedViews.length>100||p.namedViews.some(v=>!v.id||!v.name?.trim()))throw Error('Invalid named views.');p.namedViews.forEach(v=>validateCameraPose(v.pose));}
    if(p.groupDefinitions&&(!Array.isArray(p.groupDefinitions)||p.groupDefinitions.length>1000||p.groupDefinitions.some(g=>typeof g.path!=='string'||!g.path.trim()||!['surface','source','receiver','mapping','volume'].includes(g.kind))))throw Error('Invalid object group definitions.');
    validateNativeDesign(p.nativeDesign);
    if(p.settings.request)validateRequestStructure(p.settings.request);
    const modelIds=new Set<string>();
    for(const model of p.sourceModels||[]){
        if(!model.id||modelIds.has(model.id)||!model.name?.trim()||typeof model.filename!=='string'||!['xhn','spk','gll'].includes(model.format)||!['decoded','needs-reader'].includes(model.status)||typeof model.dataBase64!=='string'||model.dataBase64.length>12*1024*1024||(!model.dataBase64.length||model.dataBase64.length%4!==0||!/^[A-Za-z0-9+/]*={0,2}$/.test(model.dataBase64))||! /^[a-f0-9]{64}$/.test(model.sha256))throw Error('Invalid source model file or duplicate identity.');
        modelIds.add(model.id);
        if(model.status==='decoded'&&(model.format!=='xhn'||!model.balloon||!Array.isArray(model.balloon.frequencies)||!model.balloon.frequencies.length||model.balloon.frequencies.some(f=>!Number.isFinite(f)||f<=0)||!Array.isArray(model.balloon.rows)||model.balloon.rows.length>8000||model.balloon.rows.some(row=>!Number.isFinite(row.frequency)||!Number.isFinite(row.phi)||!Array.isArray(row.values)||row.values.length!==37||row.values.some(v=>!Number.isFinite(v)))))throw Error('Invalid decoded directivity data.');
    }
    const spectrumIds=new Set<string>();
    for(const spectrum of p.sourceSpectra||[]){if(!spectrum.id||spectrumIds.has(spectrum.id)||!spectrum.name?.trim()||typeof spectrum.reference!=='string')throw Error('Source spectra need unique identities, names and references.');spectrumIds.add(spectrum.id);validateSource({...sourceData({power:0} as Entity),power:spectrum.values});}
    if (p.origin && (p.origin.length !== 3 || p.origin.some(v => !Number.isFinite(v))))
        throw Error('Invalid model origin.');
    if(p.capturedMaterials&&(!Array.isArray(p.capturedMaterials)||p.capturedMaterials.some(m=>!m.id||typeof m.name!=='string'||typeof m.color!=='string'||![m.alpha,m.scatter].every(v=>Array.isArray(v)&&v.length===27&&v.every(n=>n===null||Number.isFinite(n)&&n>=0&&n<=1)))))throw Error('Invalid captured material definitions.');
    const ids = new Set<string>();
    for (const m of p.customMaterials || []) {
        if (m.id===UNASSIGNED.id || ['__proto__','constructor','prototype'].includes(m.id) || MATERIALS.some(v => v.id === m.id) || !m.id || !m.name.trim() || !/^#[a-f\d]{6}$/i.test(m.color) || ![m.alpha, m.scatter].every(values => values?.length === BANDS.length && values.every(v => v === null || Number.isFinite(v) && v >= 0 && v <= 1)))
            throw Error('Materials need a name, color and coefficients from 0 to 1 in every band.');
    }
    for (const m of p.customMaterials || []) if (m.transmission && (!m.transmissionLoss || m.transmissionLoss.length !== BANDS.length || m.transmissionLoss.some((loss, i) => loss !== null && (!Number.isFinite(loss) || loss < 0 || m.alpha[i] !== null && Math.pow(10, -loss / 10) > m.alpha[i]! + 1e-9)))) throw Error('Transmission must not exceed absorption. Increase transmission loss or revise the absorption data.');
    if (new Set((p.customMaterials || []).map(m => m.id)).size !== (p.customMaterials || []).length) throw Error('Material identities must be unique.');
    for (const e of p.entities) {
        if (typeof e.id!=='string'||!e.id||['__proto__','constructor','prototype'].includes(e.id)||ids.has(e.id) || !['surface', 'source', 'receiver', 'mapping', 'volume'].includes(e.kind) || typeof e.name !== 'string' || !e.name.trim())
            throw Error('Objects need unique IDs and a name.');
        ids.add(e.id);
        for (const field of ['position', 'rotation'] as const)
            if (!Array.isArray(e[field]) || e[field].length !== 3 || e[field].some(v => !Number.isFinite(v) || Math.abs(v) > 100000))
                throw Error('Coordinates and angles must be finite numbers.');
        if(e.zoneHull&&(!Array.isArray(e.zoneHull)||e.zoneHull.flat().length>20000||e.zoneHull.some(face=>!Array.isArray(face)||face.length<3||face.some(v=>!Array.isArray(v)||v.length!==3||!v.every(Number.isFinite)))))throw Error('Invalid retained region geometry.');
        validateAcousticLinks(e);
        if(e.fitting)validateFitting(e.fitting);
        if (e.size && (!Array.isArray(e.size) || e.size.length !== 3 || e.size.some(v => !Number.isFinite(v) || v <= 0)))
            throw Error('Dimensions must be positive.');
        if (e.kind === 'surface' && !materials(p).some(m => m.id === e.material))
            throw Error('Choose an available material.');
        if(e.rearMaterial&&!materials(p).some(m=>m.id===e.rearMaterial))throw Error('Choose an available rear material.');
        if (e.noise && (e.noise.length !== BANDS.length || e.noise.some(v => v !== null && (!Number.isFinite(v) || v < -40 || v > 160)))) throw Error('Noise levels must be between −40 and 160 dB.');
        if (e.polygon && (e.polygon.length < 3 || e.polygon.some(v => v.length !== 3 || v.some(x => !Number.isFinite(x))))) throw Error('Surface corners need finite XYZ coordinates.');
        if (e.kind === 'surface' && e.geometryRole === 'panel' && e.enabled && e.polygon) { const points = worldPoints(e), normal = polygonNormal(points); if (normal.length() < 1e-8) throw Error('A two-sided panel must have a non-zero area.'); normal.normalize(); if (points.some(point => Math.abs(normal.dot(new Vector3(...point).sub(new Vector3(...points[0])))) > GEOMETRY_TOLERANCE)) throw Error('A two-sided panel must remain planar. Keep the corner in its plane or move the whole panel.'); }
        if(e.samplingGrid!==undefined&&!['xy','plane'].includes(e.samplingGrid))throw Error('Unknown mapping grid convention.');
        if (e.kind === 'mapping' && e.polygon)analyseMappingPolygon(worldPoints(e));
        if(e.kind==='source'&&e.source)validateSource(e.source);
        if (e.kind === 'source' && !e.source && (!Number.isFinite(e.power) || e.power! < 0 || e.power! > 160))
            throw Error('Source power must be between 0 and 160 dB.');
    }
    for (const e of p.entities.filter(e => e.kind === 'mapping')) if (!e.polygon || !e.samplingPoints || !Number.isFinite(e.resolution) || e.resolution! < .1 || e.resolution! > 5 || e.samplingPoints.some(point => point.length !== 3 || point.some(v => !Number.isFinite(v)))) throw Error('Mapping surfaces need a polygon, finite samples and 0.1–5 m spacing.');
    if (p.entities.reduce((n,e)=>n+(e.samplingPoints?.length||0),0)>MAX_MAPPING_SAMPLES) throw Error('The demo supports at most 20,000 mapping samples. Increase spacing.');
    if (!Array.isArray(p.dimensions) || p.dimensions.length !== 3 || !p.dimensions.every(v => Number.isFinite(v) && v > 0) || !Array.isArray(p.settings.bands) || new Set(p.settings.bands).size !== p.settings.bands.length || p.settings.bands.some(v => !BANDS.includes(v)))
        throw Error('Invalid dimensions or frequency bands.');
    if (!Number.isFinite(p.settings.temperature) || p.settings.temperature < -40 || p.settings.temperature > 60 || !Number.isFinite(p.settings.humidity) || p.settings.humidity < 0 || p.settings.humidity > 100)
        throw Error('Use a temperature between −40 and 60 °C and humidity between 0 and 100%.');
    if (!['SPPS', 'Classical theory'].includes(p.settings.method))
        throw Error('Choose a supported prototype method.');
    if (!Number.isInteger(p.settings.particles) || p.settings.particles < 100 || p.settings.particles > 10000000 || !Number.isFinite(p.settings.duration) || p.settings.duration <= 0 || p.settings.duration > 60)
        throw Error('Use 100–10,000,000 particles and a duration between 0 and 60 s.');
    if (p.settings.pressure !== undefined && (!Number.isFinite(p.settings.pressure) || p.settings.pressure < 20000 || p.settings.pressure > 120000)) throw Error('Pressure must be between 20,000 and 120,000 Pa.');
    if (p.room && [p.room.noise, ...Object.values(p.room.spaces).map(s => s.noise).filter(Boolean)].some(values => values!.length !== BANDS.length || values!.some(v => v !== null && (!Number.isFinite(v) || v < -40 || v > 160)))) throw Error('Noise spectra need a finite level from −40 to 160 dB in each band.');
}
interface History {
    label: string;
    before: Project;
    after: Project;
    beforeSelection: string[];
    afterSelection: string[];
    beforeInputs?:StudyInputs;
    afterInputs?:StudyInputs;
}
export class DocumentStore {
    private listeners = new Set<() => void>();
    private past: History[] = [];
    private future: History[] = [];
    private current: Snapshot;
    private recoveryOriginal?: string;
    private recoveryNotice?: string;
    private pending?: { after: Project; before: string; selection: string[]; impact: GeometryImpact };
    constructor() {
        let p = upgradeProject(initialProject()), persisted = true, original: string | null = null;
        try {
            original = localStorage.getItem('isimpa-lab-v2-project');
            if (original !== null) {
                const saved = JSON.parse(original);
                assertStudyShape(saved); upgradeProject(saved); validateProject(saved);
                p = saved;
            }
        } catch {
            persisted = false;
            if (original !== null) {
                this.recoveryOriginal = original;
                this.recoveryNotice = 'The locally saved prototype inputs could not be restored. Their original bytes are preserved. Current edits stay in this session; export inputs to keep your work.';
            } else this.recoveryNotice = 'This browser did not allow local recovery storage. Export prototype inputs to keep your work.';
        }
        const study=original===null?exampleStudy(p):createStudy(p);p=studyProject(study);
        activeProject = p;
        this.current = { project: p, study, selection: [], revision: 0, undoLabel: '', redoLabel: '', persisted, recoveryNotice: this.recoveryNotice };
    }
    getRecoveryOriginal = () => this.recoveryOriginal;
    getSnapshot = () => this.current;
    subscribe = (fn: () => void) => { this.listeners.add(fn); return () => { this.listeners.delete(fn); }; };
    private publish(p: Project, selection: string[], save = false, inputs?:StudyInputs, assets:StudyAsset[] = []) {
    let study=this.current.study;
    if(save||inputs){const state=inputs||replaceActiveInput(study,p);study={...study,...state,modifiedAt:now(),revision:study.revision+1,assets:[...study.assets,...assets.filter(a=>!study.assets.some(old=>old.id===a.id))]};p=studyProject(study);}
    let persisted = this.current.persisted; if (save && this.recoveryOriginal === undefined) {
        try {
            localStorage.setItem('isimpa-lab-v2-project', JSON.stringify(p));
            persisted = true;
        }
        catch {
            persisted = false;
        }
    } activeProject = p; this.current = { project: p, study, selection: [...new Set(selection)].filter(id => p.entities.some(e => e.id === id)), revision: this.current.revision + 1, undoLabel: this.past.at(-1)?.label || '', redoLabel: this.future.at(-1)?.label || '', persisted, recoveryNotice: this.recoveryNotice, pendingImpact: this.pending?.impact }; this.listeners.forEach(fn => fn()); }
    select = (ids: string[], mode: 'replace' | 'add' | 'toggle' | 'remove' = 'replace') => { const old = this.current.selection; const next = mode === 'replace' ? ids : mode === 'add' ? [...old, ...ids] : mode === 'remove' ? old.filter(id => !ids.includes(id)) : [...old.filter(id => !ids.includes(id)), ...ids.filter(id => !old.includes(id))]; this.publish(this.current.project, next); };
    commit(label: string, mutate: (p: Project) => void, selection?: string[], options: { accepted?: boolean; replace?: boolean; assets?:StudyAsset[] } = {}) { if (this.pending && !options.accepted && !options.replace) throw Error('Apply or cancel the pending geometry review before making another edit.'); const before = this.current.project; const after = clone(before); mutate(after);synchronizeBindings(after);after.unresolvedReferences=after.unresolvedReferences?.filter(r=>{const target=after.entities.find(e=>e.id===r.targetId);return !(r.type==='binding'&&target&&!bindingProblem(target,after)||r.type==='mapping'&&target?.binding&&!bindingProblem(target,after))});
    for(const e of after.entities.filter(e=>e.kind==='source')){
        const old=before.entities.find(old=>old.id===e.id);
        if(!options.replace&&e.source&&old?.source&&e.power!==old.power&&JSON.stringify(e.source)===JSON.stringify(old.source))e.source.power=normaliseSourceSpectrum(e.source.power,e.power!);
        e.source ||= sourceData(e);validateSource(e.source);e.power=sourceTotals(e.source).nominal??undefined;
    }
    for (const e of after.entities.filter(e => e.kind === 'mapping')) { const old = before.entities.find(old=>old.id===e.id); if (!Array.isArray(e.samplingPoints) || old && (old.resolution !== e.resolution || JSON.stringify(old.polygon)!==JSON.stringify(e.polygon)||JSON.stringify(old.mappingHoles)!==JSON.stringify(e.mappingHoles))) regenerateMapping(e); } validateProject(after); const next = selection || this.current.selection;
    if (!options.replace) for (const old of before.entities.filter(e => e.kind === 'surface')) {
        const e = after.entities.find(e => e.id === old.id);
        const changed = !e || JSON.stringify([old.position, old.rotation, old.polygon]) !== JSON.stringify([e.position, e.rotation, e.polygon]);
        if (changed && geometryProtected(old)) throw Error('Protect geometry is on. Turn it off for every selected surface before editing its shape or position.');
        if (changed && e) e.locallyEdited = true;
    }
    if (!options.replace && !options.accepted && geometryKey(before) !== geometryKey(after)) {
        const was = analyseGeometry(before), will = analyseGeometry(after);
        syncSpaceNames(after, will);
        if (will.status === 'closed') { after.origin = [0,1,2].map(i => Math.min(...will.spaces.map(s => s.min[i]))) as Vec3; after.dimensions = [0,1,2].map(i => Math.max(...will.spaces.map(s => s.max[i])) - after.origin![i]) as Vec3; }
        if ((was.status === 'closed' && (will.status !== 'closed' || was.spaces.length !== will.spaces.length)) || will.openEdges.length > was.openEdges.length) {
            const ids = after.entities.filter(e => e.kind === 'surface' && JSON.stringify(e) !== JSON.stringify(before.entities.find(old => old.id === e.id))).map(e => e.id);
            this.pending = { after, before: JSON.stringify(before), selection: next, impact: { label, before: was, after: will, ids } };
            this.publish(clone(before), this.current.selection); return false;
        }
    }
    if (JSON.stringify(before) === JSON.stringify(after)) {
        if (selection)
            this.select(selection);
        return;
    } this.pending = undefined;const afterInputs=replaceActiveInput(this.current.study,after);this.past.push({ label, before, after:afterInputs.scenarios.find(s=>s.id===afterInputs.activeScenarioId)!.project, beforeSelection: this.current.selection, afterSelection: next,beforeInputs:studyInputs(this.current.study),afterInputs }); if (this.past.length > 100)
        this.past.shift(); this.future = []; this.publish(after, next, true,afterInputs,options.assets); }
    confirmGeometryChange = () => { const pending = this.pending; if (!pending) return; if (JSON.stringify(this.current.project) !== pending.before) { this.cancelGeometryChange(); throw Error('The model changed. Review this operation again.'); } this.pending = undefined; this.commit(pending.impact.label, p => Object.assign(p, pending.after), pending.selection, { accepted: true }); };
    cancelGeometryChange = () => { this.pending = undefined; this.publish(clone(this.current.project), this.current.selection); };
    undo = () => { if (this.pending) { this.cancelGeometryChange(); return; } const h = this.past.pop(); if (!h)
        return; this.future.push(h); this.publish(h.before, h.beforeSelection, true,h.beforeInputs); };
    redo = () => { this.pending = undefined; const h = this.future.pop(); if (!h)
        return; this.past.push(h); this.publish(h.after, h.afterSelection, true,h.afterInputs); };
    openStudy(study:Study){
        assertStudyStructure(study);const next=clone(study);next.scenarios.forEach(s=>validateProject(s.project));
        this.pending=undefined;this.past=[];this.future=[];activeProject=studyProject(next);this.current={project:activeProject,study:next,selection:[],revision:this.current.revision+1,undoLabel:'',redoLabel:'',persisted:false,recoveryNotice:this.recoveryNotice};this.listeners.forEach(fn=>fn());
    }
    addRun(run:Run){
        if(run.project.projectId!==this.current.study.id)throw Error('The captured run belongs to another project.');
        if(this.current.study.runs.some(r=>r.id===run.id))throw Error('This run is already stored.');
        const study={...this.current.study,runs:[...this.current.study.runs,clone(run)],modifiedAt:now(),revision:this.current.study.revision+1};this.current={...this.current,study,revision:this.current.revision+1};this.listeners.forEach(fn=>fn());
    }
    adoptCalculationRun(run:Run,calculations:CalculationRecord[]){
        if(run.project.projectId!==this.current.study.id)throw Error('The captured result belongs to another project.');
        if(this.current.study.runs.some(r=>r.id===run.id))throw Error('This result is already stored.');
        const study={...this.current.study,runs:[...this.current.study.runs,clone(run)],calculations:clone(calculations),modifiedAt:now(),revision:this.current.study.revision+1};assertStudyStructure(study);this.current={...this.current,study,revision:this.current.revision+1};this.listeners.forEach(fn=>fn());
    }
    updateStudyRecords(patch:Partial<Pick<Study,'calculations'|'reportDefinitions'|'runPresentation'|'references'|'nativeResults'|'parameterStudies'|'extensions'|'derivedTables'|'analysisRequests'|'runs'|'assets'>>){
        const study={...this.current.study,...clone(patch),modifiedAt:now(),revision:this.current.study.revision+1};assertStudyStructure(study);this.current={...this.current,study,revision:this.current.revision+1};this.listeners.forEach(fn=>fn());
    }
    addAssets(assets:StudyAsset[]){this.current={...this.current,study:{...this.current.study,assets:[...this.current.study.assets,...assets.filter(a=>!this.current.study.assets.some(old=>old.id===a.id))],modifiedAt:now(),revision:this.current.study.revision+1},revision:this.current.revision+1};this.listeners.forEach(fn=>fn());}
    acknowledgeRecovery(){this.recoveryNotice=undefined;this.current={...this.current,recoveryNotice:undefined};this.listeners.forEach(fn=>fn());}
    activateScenario(id:string){const study=this.current.study,scenario=study.scenarios.find(s=>s.id===id);if(!scenario)throw Error('Scenario is unavailable.');if(this.pending)throw Error('Finish the geometry review first.');this.publish(scenario.project,this.current.selection,true,{...studyInputs(study),activeScenarioId:id});}
    private changeInputs(label:string,inputs:StudyInputs){
        if(this.pending)throw Error('Finish the geometry review first.');const project=inputs.scenarios.find(s=>s.id===inputs.activeScenarioId)!.project;
        assertStudyStructure({...this.current.study,...inputs});inputs.scenarios.forEach(s=>validateProject(s.project));
        this.past.push({label,before:this.current.project,after:project,beforeSelection:this.current.selection,afterSelection:[],beforeInputs:studyInputs(this.current.study),afterInputs:inputs});this.future=[];this.publish(project,[],true,inputs);
    }
    createScenario(name:string){const study=this.current.study,id=newIdentity('scenario');name=name.trim();if(!name||study.scenarios.some(s=>s.name.toLowerCase()===name.toLowerCase()))throw Error('Enter a unique scenario name.');const project={...clone(this.current.project),scenario:name,scenarioId:id};this.changeInputs('Create scenario '+name,{...studyInputs(study),activeScenarioId:id,scenarios:[...study.scenarios,{id,name,project,createdAt:now(),parentId:study.activeScenarioId}]});return id;}
    createSourceVariants(name:string,targetId:string,parameter:'trim'|'delay',values:number[]){
        const study=this.current.study,base=this.current.project,created=now();if(!values.length||values.length>16||study.scenarios.length+values.length>100)throw Error('Use at most 16 variants and 100 total scenarios.');
        const source=base.entities.find(e=>e.id===targetId&&e.kind==='source');if(!source)throw Error('Choose an existing sound source.');
        const used=new Set(study.scenarios.map(s=>s.name.toLowerCase())),newScenarios=values.map(value=>{if(!Number.isFinite(value)||parameter==='delay'&&value<0)throw Error('Invalid parameter value.');const id=newIdentity('scenario'),project=clone(base);let label=name+' · '+value+(parameter==='trim'?' dB':' ms'),n=2;while(used.has(label.toLowerCase()))label=name+' · '+value+' ('+n+++')';used.add(label.toLowerCase());project.scenario=label;project.scenarioId=id;const e=project.entities.find(e=>e.id===targetId)!;e.source=clone(sourceData(e));if(parameter==='trim')e.source.trimDb=value;else e.source.delayMs=value;validateProject(project);return{id,name:label,project,createdAt:created,parentId:study.activeScenarioId}});
        this.changeInputs('Create parameter-study scenarios',{...studyInputs(study),scenarios:[...study.scenarios,...newScenarios]});return newScenarios.map(s=>s.id);
    }
    renameScenario(id:string,name:string){const study=this.current.study;name=name.trim();this.changeInputs('Rename scenario',{...studyInputs(study),scenarios:study.scenarios.map(s=>s.id===id?{...s,name,project:{...s.project,scenario:name}}:s)});}
    deleteScenario(id:string){const study=this.current.study;if(study.scenarios.length===1)throw Error('Keep at least one editable scenario.');const scenarios=study.scenarios.filter(s=>s.id!==id);this.changeInputs('Remove editable scenario',{...studyInputs(study),scenarios,activeScenarioId:study.activeScenarioId===id?scenarios[0].id:study.activeScenarioId});}
    renameProject(name:string){this.commit('Rename project',p=>p.name=name.trim());}
    patch(ids: string[], patch: Partial<Entity>, label = 'Edit properties') { this.commit(label, p => { const objects = ids.map(id => p.entities.find(e => e.id === id)); if (objects.some(e => !e || e.locked))
        throw Error('Unlock every selected object before editing.'); objects.forEach(e => Object.assign(e!, clone(patch))); }); }
    transform(ids: string[], delta: Vec3, rotation = false) { this.commit((rotation ? 'Rotate' : 'Move') + ' ' + ids.length + ' object' + (ids.length === 1 ? '' : 's'), p => { const objects = ids.map(id => p.entities.find(e => e.id === id)); if (objects.some(e => !e || e.locked))
        throw Error('Unlock every selected object before editing.');if(objects.some(e=>e?.binding))throw Error('Detach scene-bound objects before transforming, or edit the binding offset.'); const center = new Vector3(); objects.forEach(e => center.add(new Vector3(...e!.position))); center.divideScalar(Math.max(1, objects.length)); const change = new Quaternion().setFromEuler(new Euler(...delta.map(MathUtils.degToRad) as Vec3)); objects.forEach(obj => { const e = obj!; if (rotation) {
        e.position = new Vector3(...e.position).sub(center).applyQuaternion(change).add(center).toArray().map(v => Math.round(v * 10000) / 10000) as Vec3;
        const order = e.kind === 'source' ? 'ZXY' : 'XYZ';
        const old = new Quaternion().setFromEuler(new Euler(...e.rotation.map(MathUtils.degToRad) as Vec3, order));
        const result = new Euler().setFromQuaternion(change.clone().multiply(old), order);
        e.rotation = [result.x, result.y, result.z].map(v => Math.round(MathUtils.radToDeg(v) * 10000) / 10000) as Vec3;
    }
    else
        e.position = e.position.map((v, i) => v + delta[i]) as Vec3; }); }); }
    duplicate(ids: string[], delta: Vec3 = [.5, 0, 0]) { const newIds: string[] = []; this.commit('Copy ' + ids.length + ' object' + (ids.length === 1 ? '' : 's'), p => { ids.forEach(id => { const src = p.entities.find(e => e.id === id); if (!src || src.locked)
        throw Error('Unlock every selected object before copying.');if(src.binding)throw Error('Detach the scene binding before making an offset copy.'); if (geometryProtected(src)) throw Error('Turn off Protect geometry before copying surfaces.'); const e = clone(src); if (e.kind === 'surface')
        e.cutout = !!src.cutout || src.id === 'north'; e.id = uid(e.kind); newIds.push(e.id); e.name = src.name + ' copy'; e.position = e.position.map((v, i) => v + delta[i]) as Vec3; p.entities.push(e); }); }, newIds); return newIds; }
    setVisibility(ids: string[], visible: boolean) { this.commit(visible ? 'Show objects' : 'Hide objects', p => p.entities.forEach(e => { if (ids.includes(e.id))
        e.visible = visible; })); }
    isolate(ids: string[]) { this.commit('Isolate selection', p => p.entities.forEach(e => e.visible = ids.includes(e.id))); }
    showAll = () => this.commit('Show all objects', p => p.entities.forEach(e => e.visible = true));
    saveSet(name: string, ids: string[]) { if (!name.trim() || !ids.length)
        throw Error('Name the set and select at least one object.'); this.commit('Store selection set', p => p.sets.push({ id: uid('set'), name: name.trim(), ids: [...ids] })); }
    reset = () => this.commit('Reset demo project', p => {const fresh=upgradeProject(initialProject());fresh.scenario=this.current.project.scenario;replaceStudy(p,fresh);}, [], { replace: true });
    applyEaseMaterials(){let count=0;this.commit('Apply EASE front and rear materials',p=>{for(const e of p.entities.filter(e=>e.kind==='surface')){const binding=(easeBindings.bindings as Record<string,{front:string;rear:string;easeFaces:string[]}>)[e.id];if(binding){e.material=binding.front;e.rearMaterial=binding.rear;e.easeFaces=[...binding.easeFaces];count++;}}if(!count)throw Error('No original EASE faces were found in this study.');});return count;}
    load(input: Project) { assertStudyShape(input); const p = upgradeProject(clone(input)); validateProject(p); this.commit('Open prototype study', next => replaceStudy(next, p), [], { replace: true }); }
    reverseNormals(ids:string[]){
        if(!ids.length)throw Error('Select one or more surfaces.');
        this.commit('Reverse surface normals',p=>{const faces=ids.map(id=>p.entities.find(e=>e.id===id));if(faces.some(e=>!e||e.kind!=='surface'||e.locked))throw Error('Select only unlocked surfaces.');for(const face of faces)setWorldPoints(face!,worldPoints(face!).reverse());},ids);
    }
    addPointReceiver(name:string,position:Vec3) { const id=uid('receiver');this.commit('Create point receiver',p=>p.entities.push(entity(id,name,'receiver',position,{layer:'Listening areas / New receivers'})),[id]);return id; }
    addMappingSurface(name:string,points:Vec3[],resolution:number) { analyseMappingPolygon(points);const id=uid('mapping'),e=entity(id,name,'mapping',[0,0,0],{layer:'Mapping surfaces / New surfaces',resolution,samplingSource:'Created in prototype'});setWorldPoints(e,points);regenerateMapping(e);this.commit('Create mapping surface',p=>p.entities.push(e),[id]);return id; }
    setSurfaceEnabled(ids: string[], enabled: boolean) { this.commit(enabled ? 'Enable surfaces' : 'Disable surfaces', p => {
        const surfaces = ids.map(id => p.entities.find(e => e.id === id));
        if (surfaces.some(e => !e || e.kind !== 'surface' || e.locked)) throw Error('Unlock every selected surface before changing its acoustic state.');
        surfaces.forEach(e => e!.enabled = enabled);
    }); }
    editCorner(id: string, corner: number, axis: number, value: number) {
        this.commit('Edit joined surface corner', p => {
            const face = p.entities.find(e => e.id === id); if (!face || face.locked) throw Error('Unlock this object before editing corners.'); if (geometryProtected(face)) throw Error('Turn off Protect geometry to edit corners.');
            if(face.kind==='mapping'){const points=worldPoints(face);points[corner][axis]=value;setWorldPoints(face,points);return;}
            const old = worldPoints(face)[corner]; if (!old) throw Error('Corner is no longer available.');
            p.entities.filter(e => e.kind === 'surface' && (e.id === id || (e.enabled && face.enabled && e.geometryRole !== 'panel' && face.geometryRole !== 'panel'))).forEach(e => {
                const points = worldPoints(e), shared = points.map((point, i) => Math.hypot(...point.map((v, j) => v - old[j])) < GEOMETRY_TOLERANCE ? i : -1).filter(i => i >= 0);
                if (!shared.length) return;
                if (e.locked) throw Error('This corner joins a locked surface. Unlock every affected boundary face before editing it.');
                if (geometryProtected(e)) throw Error('This corner joins protected surfaces. Unprotect the connected boundary faces before editing it.');
                shared.forEach(i => points[i][axis] = value); setWorldPoints(e, points);
            });
        });
    }
    private saveCatalogMaterial(material: Material) { try { const catalog = JSON.parse(localStorage.getItem('isimpa-lab-v2-custom-materials') || '[]') as Material[]; localStorage.setItem('isimpa-lab-v2-custom-materials', JSON.stringify([...catalog.filter(m => m.id !== material.id), clone(material)])); } catch {} }
    addMaterial(material: Material) { this.commit('Create custom material', p => { (p.customMaterials ||= []).push(clone(material)); }); this.saveCatalogMaterial(material); }
    editMaterial(id: string, changes: Partial<Material>) { this.commit('Edit custom material', p => { const m = p.customMaterials?.find(m => m.id === id); if (!m) throw Error('Duplicate a Library material to Custom before editing it.'); Object.assign(m, clone(changes), { id, revision: (m.revision || 1) + 1 }); }); this.saveCatalogMaterial(this.current.project.customMaterials!.find(m => m.id === id)!); }
    addSources(sources:Entity[],models:SourceModel[]=[]) {
        if(!sources.length||sources.length>200)throw Error('Add between 1 and 200 sources at a time.');
        const ids=sources.map(()=>uid('source'));
        this.commit('Add '+sources.length+' sound sources',p=>{
            const names:string[]=[];
            sources.forEach((input,i)=>{if(input.kind!=='source')throw Error('Only sound sources can be added here.');const name=uniqueSourceName(input.name,p,names);names.push(name);p.entities.push({...clone(input),id:ids[i],name});});
            for(const model of models){const existing=p.sourceModels?.find(m=>m.id===model.id);if(existing&&(existing.sha256!==model.sha256||existing.dataBase64!==model.dataBase64||existing.format!==model.format))throw Error('A model identity already belongs to a different file. Nothing was imported.');if(!existing)(p.sourceModels||=[]).push(clone(model));}
        },ids);return ids;
    }
    saveSourceSpectrum(spectrum:SourceSpectrum) { this.commit('Save custom source spectrum',p=>{if(!spectrum.name.trim())throw Error('Name the spectrum.');validateSource({...sourceData({power:0} as Entity),power:spectrum.values});(p.sourceSpectra||=[]).push(clone(spectrum));}); }
    addSourceModel(model:SourceModel) {this.commit('Import loudspeaker / directivity file',p=>(p.sourceModels||=[]).push(clone(model)));}
    delete(ids: string[]) { this.commit('Delete ' + ids.length + ' objects', p => { if (p.entities.some(e => ids.includes(e.id) && e.locked))
        throw Error('Unlock selected objects before deleting.'); p.entities = p.entities.filter(e => !ids.includes(e.id)); p.sets.forEach(s => s.ids = s.ids.filter(id => !ids.includes(id))); }, []); }
    array(rows: number, columns: number, dx: number, dy: number, height: number, origin: Vec3 = [6, 10, 0]) { if (![rows, columns].every(v => Number.isInteger(v) && v > 0) || rows * columns > 200 || ![dx, dy].every(v => Number.isFinite(v) && v > 0) || !Number.isFinite(height))
        throw Error('Use positive spacing and at most 200 receiver positions.'); const ids: string[] = []; this.commit('Create ' + rows * columns + ' receiver array', p => { const n = Math.max(0, ...p.entities.filter(e => e.kind === 'receiver').map(e => Number(e.name.match(/Receiver (\d+)/)?.[1] || 0))); for (let row = 0; row < rows; row++)
        for (let col = 0; col < columns; col++) {
            const id = uid('receiver');
            ids.push(id);
            p.entities.push(entity(id, 'Receiver ' + String(n + ids.length).padStart(2, '0'), 'receiver', [origin[0] + col * dx, origin[1] + row * dy, height]));
        } }, ids); return ids; }
}
export function parseNumber(text: string, unit = ''): number { let v = text.trim().replace(',', '.'); let scale = 1; if (unit === 'm') {
    if (/cm$/i.test(v)) {
        scale = .01;
        v = v.slice(0, -2);
    }
    else if (/mm$/i.test(v)) {
        scale = .001;
        v = v.slice(0, -2);
    }
    else
        v = v.replace(/m$/i, '');
}
else if (unit === '°')
    v = v.replace(/°|deg$/gi, ''); const n = Number(v) * scale; if (!v.trim() || !Number.isFinite(n))
    throw Error('Enter a finite number' + (unit ? ' in ' + unit : '') + '.'); return n; }
export function shared<T>(values: T[]): {
    mixed: boolean;
    value: T | undefined;
} { return { mixed: values.some(v => JSON.stringify(v) !== JSON.stringify(values[0])), value: values[0] }; }
export const bandLabel = (v: number) => v >= 1000 ? v / 1000 + 'k' : String(v);
export interface ResultSample {
    id: string;
    name: string;
    position: Vec3;
    area?: string;
    total: number[];
    direct: number[];
    t20: number[];
    c50: number[];
    mappingId?: string;
    availableBands?: number[];
    cell?: Vec3[][];
    cellArea?: number;
    boundaryCell?: boolean;
}
export interface Run {
    reflections?:ReflectionDataset;
    advancedPreview?:AdvancedPreview;
    id: string;
    name: string;
    scenario: string;
    project: Project;
    samples: ResultSample[];
    mappingSamples?: ResultSample[];
    timeData?: boolean;
    mappingSamplingVersion?: 2;
    calculationPlan?: CapturedCalculation[];
    time: string;
    status: 'complete' | 'cancelled';
}
export function syntheticRun(project: Project, name: string): Run {
 const p=captureProjectInputs(project);const capturedPlan=captureCalculationPlan(p);if(capturedPlan.length)p.settings.bands=[...new Set(capturedPlan.flatMap(g=>g.bands))].sort((a,b)=>a-b);const treated=p.entities.some(e=>p.sets.find(s=>s.id==='ceiling-treatment')?.ids.includes(e.id)&&e.material==='panel');
 const make=(id:string,name:string,position:Vec3,area:string,index:number,mappingId?:string):ResultSample=>({id,name,position:clone(position),area,mappingId,availableBands:[...p.settings.bands],
 total:BANDS.map((frequency,b)=>+(69.4+legacyCurve([-2,1,3,2.6,.8,-2.5],frequency)+Math.sin(position[0]*.21+position[1]*.16)*1.7-(treated?legacyCurve([1.1,2.2,3.8,4.6,4.9,4.5],frequency):0)).toFixed(2)),
 direct:BANDS.map((frequency,b)=>+(68+legacyCurve([-1,1,2,1.5,0,-3],frequency)-Math.hypot(position[0],position[1])*.35).toFixed(2)),
 t20:BANDS.map((frequency,b)=>+(1.45-Math.log2(frequency/125)*.06+(index%3)*.015-(treated?legacyCurve([.24,.32,.43,.48,.46,.41],frequency):0)).toFixed(3)),
 c50:BANDS.map((frequency,b)=>+(2.4+Math.log2(frequency/125)*.45+Math.sin(position[0]*.18+position[1]*.15)*1.7+(treated?2:0)).toFixed(2))});
 const samples=p.entities.filter(e=>e.kind==='receiver'&&e.enabled&&(!p.settings.request||p.settings.request.receivers.includes(e.id))).map((e,i)=>make(e.id,e.name,e.position,e.layer,i));
 const spatialOutputs=!p.settings.request||p.settings.request.outputs.some(output=>['direct','total','t20','c50'].includes(output));
 const mappingSamples=spatialOutputs?p.entities.filter(e=>e.kind==='mapping'&&e.enabled&&(!p.settings.request||p.settings.request.receivers.includes(e.id))).flatMap(e=>mappingWorldCells(e).map((cell,i)=>({...make(cell.originalIndex!==undefined?e.id+'-p'+(cell.originalIndex+1):e.id+'-cell-'+cell.key,e.name+' · '+(i+1),cell.sample,e.layer,i,e.id),cell:cell.pieces,cellArea:cell.area,boundaryCell:cell.boundary}))):[];
 if(mappingSamples.length>MAX_MAPPING_SAMPLES)throw Error('The coverage grid exceeds 20,000 samples. Increase spacing.');
 return {id:uid('run'),name,scenario:p.scenario,project:p,samples,mappingSamples,mappingSamplingVersion:2,calculationPlan:captureCalculationPlan(p),timeData:usesRoomEnergy(p)&&(!p.settings.request||p.settings.request.outputs.some(o=>['echogram','t20','c50'].includes(o))),time:new Date().toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'}),status:'complete'};
}
export function seedRuns() { const base = initialProject(), treatment = clone(base); treatment.scenario = 'Ceiling treatment'; treatment.entities.filter(e => treatment.sets.find(s => s.id === 'ceiling-treatment')?.ids.includes(e.id)).forEach(e => e.material = 'panel'); return [syntheticRun(base, 'Run 01'), syntheticRun(treatment, 'Run 02')]; }
export function exampleStudy(input:Project=upgradeProject(initialProject()),samples=true):Study {
    const study=createStudy(input);
    if(samples&&['Example Theatre','Laboratori · AE Theatre'].includes(input.name)){
        const base=studyProject(study),id=newIdentity('scenario'),project=clone(base);project.scenario='Ceiling treatment';project.scenarioId=id;
        project.entities.filter(e=>project.sets.find(s=>s.id==='ceiling-treatment')?.ids.includes(e.id)).forEach(e=>e.material='panel');
        study.scenarios.push({id,name:project.scenario,project,createdAt:now(),parentId:study.activeScenarioId});study.runs=[syntheticRun(base,'Run 01'),syntheticRun(project,'Run 02')];
    }
    return study;
}
export function issues(p: Project) { const energyRequired=usesRoomEnergy(p),materialsRequired=usesRoomMaterials(p);const list: {
    id: string;
    level: 'error' | 'warning' | 'info';
    text: string;
    ids: string[];
}[] = []; if (!p.entities.some(e => e.kind === 'source' && e.enabled))
    list.push({ id: 'source', level: 'error', text: 'At least one sound source must be included.', ids: p.entities.filter(e => e.kind === 'source').map(e => e.id) }); if (!p.entities.some(e => ['receiver','mapping'].includes(e.kind) && e.enabled))
    list.push({ id: 'receiver', level: 'error', text: 'Include a point receiver or mapping surface to record results.', ids: [] }); if (needsBandedFrequencies(p)&&!p.settings.bands.length)
    list.push({ id: 'bands', level: 'error', text: 'Select at least one frequency band.', ids: [] }); const outside = p.entities.filter(e => ['source', 'receiver'].includes(e.kind) && e.enabled && e.position.some((v, i) => v < (p.origin?.[i] || 0) - 1e-6 || v > (p.origin?.[i] || 0) + p.dimensions[i] + 1e-6)); if (outside.length)
    for(const bus of p.nativeDesign?.buses||[])if(bus.sourceIds.some(id=>!p.entities.some(e=>e.id===id&&e.kind==='source')))list.push({id:'bus-'+bus.id,level:'error',text:bus.name+': signal bus contains missing source references. Review Signal routing.',ids:[]});
    if(Object.keys(p.nativeDesign?.processing||{}).some(id=>!p.entities.some(e=>e.id===id&&e.kind==='source')))list.push({id:'processing-links',level:'error',text:'Processing chains refer to missing sources. Reassign or remove them in Signal routing.',ids:[]});
    for(const entity of p.entities.filter(e=>e.enabled)){
        const problem=bindingProblem(entity,p);if(problem)list.push({id:'binding-'+entity.id,level:'error',text:entity.name+': '+problem,ids:[entity.id]});
        if(entity.kind==='receiver'&&entity.receiver&&!receiverDirection(entity,p))list.push({id:'receiver-link-'+entity.id,level:'error',text:entity.name+': orientation is missing or points to the receiver itself. Reassign the target or enter a non-zero direction.',ids:[entity.id]});
    }
    list.push({ id: 'outside', level: 'warning', text: outside.length + ' acoustic objects are outside the room bounds.', ids: outside.map(e => e.id) }); const missing=p.entities.filter(e=>materialsRequired&&e.kind==='surface'&&e.enabled).filter(e=>{const finishes=e.geometryRole==='panel'?[e.material,e.rearMaterial||e.material]:[e.material];return finishes.some(id=>{const m=mat(id,p);return p.settings.bands.some(f=>{const i=BANDS.indexOf(f);return m.alpha[i]===null||(energyRequired&&m.scatter[i]===null)||(m.transmission&&m.transmissionLoss?.[i]==null)})})});if(missing.length)list.push({id:'missing-bands',level:'error',text:'Assigned materials have missing data in selected calculation bands. Fill the values or deselect those bands.',ids:missing.map(e=>e.id)}); const sourceErrors=p.entities.filter(e=>e.kind==='source'&&e.enabled&&(!p.settings.request||p.settings.request.sources.includes(e.id))).filter(e=>sourceProblems(e,p).length);if(sourceErrors.length)list.push({id:'source-data',level:'error',text:'Resolve source data before calculating: '+sourceProblems(sourceErrors[0],p).join('; ')+'.',ids:sourceErrors.map(e=>e.id)}); try{const count=p.entities.filter(e=>e.kind==='mapping'&&e.enabled&&(!p.settings.request||p.settings.request.receivers.includes(e.id))).reduce((sum,e)=>sum+mappingCellCount(e),0);if(count>MAX_MAPPING_SAMPLES)list.push({id:'mapping-budget',level:'error',text:'The complete mapping grid exceeds 20,000 samples. Increase spacing.',ids:[]});}catch(error){list.push({id:'mapping-budget',level:'error',text:error instanceof Error?error.message:'Mapping grid cannot be prepared.',ids:[]});} const geometry=analyseGeometry(p);if(geometry.status!=='closed'){const methods=closedRoomMethods(p);if(methods.length)list.push({id:'enclosure',level:'error',text:(geometry.status==='open'?'The enclosure is open. ':'Room-boundary validation failed. ')+methods.join(', ')+' requires a valid closed room. Close its boundaries or choose only a compatible free-field approach.',ids:geometry.issueIds});else list.push({id:'geometry-scope',level:'warning',text:'The scene has no validated closed room. The selected coordinate/surface approach does not require enclosure. Closed-room estimates remain unavailable; native obstruction validation is not connected to this preview.',ids:geometry.issueIds});} if(p.unresolvedReferences?.length)list.push({id:'unresolved-references',level:'error',text:p.unresolvedReferences.length+' geometry-dependent references need review after the CAD update.',ids:[...new Set(p.unresolvedReferences.flatMap(r=>r.ids))]}); list.push({ id: 'scope', level: 'info', text: 'Planar boundary checks are available. Meshing and solver results remain demonstrations.', ids: [] }); return list; }
export function changedInputs(a: Project, b: Project) {
    const changes: string[] = [];
    const finishKey=(p:Project)=>{const used=new Set(p.entities.filter(e=>e.kind==='surface').flatMap(e=>[e.material,e.rearMaterial]));return materials(p).filter(m=>used.has(m.id)).map(m=>[m.id,m.alpha,m.scatter,m.transmission,m.transmissionLoss,m.reflectionLaw,m.side]).sort((a,b)=>String(a[0]).localeCompare(String(b[0])))};if(JSON.stringify(finishKey(a))!==JSON.stringify(finishKey(b)))changes.push('Used material coefficient definitions changed');
    if(JSON.stringify(a.nativeDesign)!==JSON.stringify(b.nativeDesign))changes.push('Native method, signal or propagation request changed');
    // Property order is not an input change after a file has been serialized.
    const canonical = (value: unknown): string => JSON.stringify(value, (_key, item) => item && typeof item === 'object' && !Array.isArray(item) ? Object.fromEntries(Object.entries(item).sort(([x], [y]) => x.localeCompare(y))) : item);
    const changed = (x: unknown, y: unknown) => canonical(x) !== canonical(y);
    const previous = new Map(a.entities.map(e => [e.id, e]));
    for (const e of b.entities) {
        const old = previous.get(e.id);
        if (!old) { changes.push(e.name + ' added'); continue; }
        previous.delete(e.id);
        if (old.kind !== e.kind) changes.push(e.name + ': object type changed');
        if (old.material !== e.material) changes.push(e.name + ': ' + mat(old.material, a).name + ' → ' + mat(e.material, b).name);
        if (old.rearMaterial !== e.rearMaterial) changes.push(e.name + ': rear material changed');
        if (changed(old.position, e.position)) changes.push(e.name + ': position changed');
        if (changed(old.rotation, e.rotation)) changes.push(e.name + ': orientation changed');
        if (changed(old.receiver,e.receiver)) changes.push(e.name+': receiver orientation/directivity changed');
        if (changed(old.binding,e.binding)) changes.push(e.name+': scene binding changed');
        if (changed(old.fitting,e.fitting)) changes.push(e.name+': fitting-zone acoustic parameters changed');
        if (changed([old.polygon, old.size, old.geometryRole, old.axis, old.cutout], [e.polygon, e.size, e.geometryRole, e.axis, e.cutout])) changes.push(e.name + ': geometry changed');
        if (e.kind === 'mapping' && changed([old.resolution, old.samplingPoints, old.samplingGrid, old.receiverHeight, old.floorReference,old.mappingHoles], [e.resolution, e.samplingPoints, e.samplingGrid, e.receiverHeight, e.floorReference,e.mappingHoles])) changes.push(e.name + ': sampling definition changed');
        if (e.kind === 'source' && changed(sourceData(old), sourceData(e))) changes.push(e.name + ': acoustic source data changed');
        if (changed(old.noise, e.noise)) changes.push(e.name + ': background noise changed');
        if (old.enabled !== e.enabled) changes.push(e.name + ': calculation inclusion changed');
        if (old.layer !== e.layer) changes.push(e.name + ': group changed');
    }
    for (const e of previous.values()) changes.push(e.name + ' removed');
    if (changed([a.settings.temperature, a.settings.humidity, a.settings.pressure ?? 101325], [b.settings.temperature, b.settings.humidity, b.settings.pressure ?? 101325])) changes.push('Environment: temperature, humidity or pressure changed');
    if (changed([...a.settings.bands].sort((x,y)=>x-y), [...b.settings.bands].sort((x,y)=>x-y))) changes.push('Calculation frequency bands changed');
    if (changed(a.settings.request, b.settings.request)) changes.push('Calculation outputs, scope or saved approach settings changed');
    if (changed([a.settings.method, a.settings.particles, a.settings.duration], [b.settings.method, b.settings.particles, b.settings.duration])) changes.push('Legacy calculation defaults changed');
    const noise = (p: Project) => ({project: p.room?.noise, spaces: Object.fromEntries(Object.entries(p.room?.spaces || {}).map(([id, space]) => [id, space.noise]).filter(([, values]) => values !== undefined))});
    if (changed(noise(a), noise(b))) changes.push('Room / Space background noise changed');
    const library = (p: Project) => [...(p.customMaterials || [])].sort((x,y)=>x.id.localeCompare(y.id)).map(({color: _color, revision: _revision, ...definition}) => definition);
    if (changed(library(a), library(b))) changes.push('Custom material definitions changed');
    if (changed(a.sourceModels || [], b.sourceModels || [])) changes.push('Source model assets or their provenance changed');
    if (changed(a.sourceSpectra || [], b.sourceSpectra || [])) changes.push('Source spectrum definitions changed');
    if (changed(a.origin || [0,0,0], b.origin || [0,0,0]) || changed(a.dimensions, b.dimensions)) changes.push('Model coordinate bounds changed');
    return changes;
}
export function receiverComparisonProblem(a: ResultSample, b?: ResultSample): string | null {
    if (!b || a.id !== b.id) return 'Receiver identity is missing or different';
    if (a.mappingId !== b.mappingId) return 'Sampling domains differ';
    if (!a.position.every((v, i) => Number.isFinite(v) && Number.isFinite(b.position[i]) && Math.abs(v - b.position[i]) < 1e-6)) return 'Receiver position changed';
    if (a.mappingId) {
        if (!!a.cell !== !!b.cell) return 'Captured cell correspondence is unavailable';
        if (a.cell && b.cell && (a.cell.length !== b.cell.length || a.cell.some((piece,i) => piece.length !== b.cell![i].length || piece.some((point,j) => point.some((v,k) => Math.abs(v - b.cell![i][j][k]) >= 1e-6))))) return 'Captured cell footprints differ';
        if (a.cellArea !== undefined && b.cellArea !== undefined && Math.abs(a.cellArea - b.cellArea) > 1e-8) return 'Captured sampling areas differ';
    }
    return null;
}
export function receiverCompatible(a: ResultSample, b?: ResultSample) { return receiverComparisonProblem(a, b) === null; }
export const doc = new DocumentStore();
